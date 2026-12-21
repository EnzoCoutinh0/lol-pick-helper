"""
Suas partidas de Summoner's Rift, lidas do próprio cliente do LoL (sem chave da Riot):
KDA, farm, ouro, dano, visão, adversário de rota e a linha do tempo de cada jogo.
Tudo fica guardado em %APPDATA%\\LoLPickHelper\\my_matches.json.

Com isso o programa monta:
  * a análise de evolução (melhores campeões, piores confrontos, vitória por rota, KDA e farm por semana);
  * a análise de cada partida e o detector de padrões de derrota (com a linha do tempo).
"""
import json
import os
import threading
import time

import core

SR_QUEUES = core.SR_QUEUES
MAX_GAMES = 200


def lane_of(timeline):
    lane = (timeline or {}).get("lane", "")
    role = (timeline or {}).get("role", "")
    if lane == "TOP":
        return "top"
    if lane == "JUNGLE":
        return "jungle"
    if lane in ("MIDDLE", "MID"):
        return "middle"
    if lane in ("BOTTOM", "BOT"):
        return "utility" if role in ("DUO_SUPPORT", "SUPPORT") else "bottom"
    return ""


SUPPORT_ITEMS = {3865, 3866, 3867, 3869, 3870, 3871, 3876, 3877}


def _guess_pos(p, role_guess=None):
    """Rota quando o cliente não marca (partidas curtas vêm com rota "NONE"): Golpear = selva,
    item de suporte = suporte; senão, a rota mais comum do campeão."""
    st = p.get("stats") or {}
    if 11 in (p.get("spell1Id"), p.get("spell2Id")):
        return "jungle"
    if any(st.get(f"item{i}") in SUPPORT_ITEMS for i in range(7)):
        return "utility"
    if role_guess:
        try:
            return role_guess(p.get("championId")) or ""
        except Exception:
            core.log_swallowed()
            return ""
    return ""


def summarize(g, my_puuid, role_guess=None):
    """Resumo de uma partida (formato do histórico do cliente) do seu ponto de vista."""
    if not g or g.get("queueId") not in SR_QUEUES or (g.get("gameDuration") or 0) < 300:
        return None
    ids = {pi.get("participantId"): (pi.get("player") or {}).get("puuid") for pi in g.get("participantIdentities") or []}
    parts = g.get("participants") or []
    me = next((p for p in parts if ids.get(p.get("participantId")) == my_puuid), None)
    if me is None or len(parts) != 10:
        return None
    st = me.get("stats") or {}
    if st.get("gameEndedInEarlySurrender") or any((p.get("stats") or {}).get("gameEndedInEarlySurrender") for p in parts):
        return None  # remake: não conta como vitória nem derrota
    pos = lane_of(me.get("timeline")) or _guess_pos(me, role_guess)
    team = [p for p in parts if p.get("teamId") == me.get("teamId")]
    enemy = [p for p in parts if p.get("teamId") != me.get("teamId")]
    opp = next((p for p in enemy if (lane_of(p.get("timeline")) or _guess_pos(p, role_guess)) == pos), None) if pos else None
    team_kills = sum((p.get("stats") or {}).get("kills", 0) for p in team) or 1
    dur = g.get("gameDuration") or 1
    if dur > 10000:  # algumas versões mandam em milissegundos
        dur //= 1000
    return {
        "id": g.get("gameId"), "ts": int((g.get("gameCreation") or 0) // 1000), "queue": g.get("queueId"),
        "champ": me.get("championId"), "pos": pos, "win": bool(st.get("win")),
        "k": st.get("kills", 0), "d": st.get("deaths", 0), "a": st.get("assists", 0),
        "cs": (st.get("totalMinionsKilled") or 0) + (st.get("neutralMinionsKilled") or 0),
        "gold": st.get("goldEarned", 0), "dmg": st.get("totalDamageDealtToChampions", 0),
        "vision": st.get("visionScore", 0), "dur": dur, "pid": me.get("participantId"),
        "kp": round((st.get("kills", 0) + st.get("assists", 0)) / team_kills, 3),
        "opp": opp.get("championId") if opp else None, "oppPid": opp.get("participantId") if opp else None,
        "teamGold": sum((p.get("stats") or {}).get("goldEarned", 0) for p in team),
        "enemyGold": sum((p.get("stats") or {}).get("goldEarned", 0) for p in enemy),
        "allies": [p.get("championId") for p in team if p is not me],
        "enemies": [p.get("championId") for p in enemy],
        # colegas de time (para as estatísticas de duo): Riot ID como o cliente mostra
        "mates": [{"puuid": ids.get(p.get("participantId")), "name": _riot_name(g, p.get("participantId"))}
                  for p in team if p is not me and ids.get(p.get("participantId"))],
        "bans": [b.get("championId") for t in g.get("teams") or [] for b in (t.get("bans") or []) if (b.get("championId") or 0) > 0],
        "v": 3,
    }


def _riot_name(g, pid):
    for pi in g.get("participantIdentities") or []:
        if pi.get("participantId") == pid:
            pl = pi.get("player") or {}
            name = pl.get("gameName") or pl.get("summonerName") or ""
            return f"{name}#{pl['tagLine']}" if pl.get("tagLine") and name else name
    return ""


class MyMatches:
    def __init__(self, path=None):
        self.path = path or os.path.join(core.data_dir(), "my_matches.json")
        self.lock = threading.Lock()
        self.busy = False
        self.data = {"puuid": None, "games": {}, "timelines": {}, "t": 0}
        self.role_guess = None  # campeão -> rota mais comum (o programa preenche)
        try:
            with open(self.path, encoding="utf-8") as f:
                self.data.update(json.load(f))
        except (OSError, ValueError):
            pass

    def save(self):
        core._write_json(self.path, self.data)

    def games(self):
        with self.lock:
            return sorted(self.data["games"].values(), key=lambda g: g["ts"], reverse=True)

    def sync(self, lcu, pages=10):
        """Busca as partidas novas no cliente do LoL (até 100 mais recentes)."""
        if self.busy:
            return 0
        self.busy = True
        added = 0
        try:
            me = lcu.get("/lol-summoner/v1/current-summoner") or {}
            puuid = me.get("puuid")
            if not puuid:
                return 0
            with self.lock:
                if self.data.get("puuid") != puuid:  # outra conta: guarda a atual e abre a da outra
                    self.data = core.switch_account(self.path, self.data, puuid,
                                                    {"games": {}, "timelines": {}, "t": 0, "mastery": {}})
            try:  # maestria dos campeões (para Seus campeões: quem você joga muito, mesmo fora da ranqueada)
                ms = lcu.get("/lol-champion-mastery/v1/local-player/champion-mastery") or []
                if isinstance(ms, list) and ms:
                    with self.lock:
                        self.data["mastery"] = {str(m.get("championId")): {"level": m.get("championLevel") or 0,
                                                                         "points": m.get("championPoints") or 0}
                                                for m in ms if isinstance(m, dict) and m.get("championId")}
            except Exception:
                core.log_swallowed()
            seen = set()
            for i in range(pages):
                d = lcu.get(f"/lol-match-history/v1/products/lol/current-summoner/matches?begIndex={i * 20}&endIndex={i * 20 + 20}") or {}
                page = (d.get("games") or {}).get("games") or []
                fresh = [g for g in page if g.get("gameId") not in seen]
                if not fresh:
                    break
                for g in fresh:
                    seen.add(g.get("gameId"))
                    gid = str(g.get("gameId"))
                    old = self.data["games"].get(gid)
                    if g.get("queueId") not in SR_QUEUES or (old and old.get("v", 1) >= 3):
                        continue
                    full = lcu.get(f"/lol-match-history/v1/games/{g['gameId']}")
                    s = summarize(full, puuid, self.role_guess)
                    with self.lock:
                        if s:
                            if not old:
                                added += 1
                            self.data["games"][gid] = s
                        elif old:  # era um remake guardado por engano
                            self.data["games"].pop(gid, None)
            with self.lock:
                keep = sorted(self.data["games"].items(), key=lambda kv: kv[1]["ts"], reverse=True)[:MAX_GAMES]
                self.data["games"] = dict(keep)
                self.data["timelines"] = {k: v for k, v in self.data["timelines"].items() if k in self.data["games"]}
                self.data["t"] = time.time()
                self.save()
        except (OSError, ValueError):
            pass
        finally:
            self.busy = False
        return added

    def timeline(self, lcu, gid):
        """Linha do tempo de uma partida sua (posições, ouro, farm e eventos por minuto), guardada depois da 1ª vez."""
        gid = str(gid)
        with self.lock:
            if gid in self.data["timelines"]:
                return self.data["timelines"][gid]
        if lcu is None:
            return None
        t = lcu.get(f"/lol-match-history/v1/game-timelines/{gid}")
        if not t or not t.get("frames"):
            return None
        slim = {"frames": [{"t": f.get("timestamp", 0),
                            "p": {str(k): {"x": (v.get("position") or {}).get("x"), "y": (v.get("position") or {}).get("y"),
                                           "g": v.get("totalGold", 0), "cs": (v.get("minionsKilled") or 0) + (v.get("jungleMinionsKilled") or 0),
                                           "xp": v.get("xp", 0), "lv": v.get("level", 0)}
                                  for k, v in (f.get("participantFrames") or {}).items()},
                            "e": [{k: e.get(k) for k in ("type", "timestamp", "killerId", "victimId", "assistingParticipantIds",
                                                          "position", "monsterType", "buildingType", "teamId", "participantId",
                                                          "itemId", "wardType", "creatorId", "laneType")}
                                  for e in (f.get("events") or [])
                                  if e.get("type") in ("CHAMPION_KILL", "ELITE_MONSTER_KILL", "BUILDING_KILL", "WARD_PLACED", "ITEM_PURCHASED")]}
                           for f in t["frames"]]}
        with self.lock:
            self.data["timelines"][gid] = slim
            try:
                self.save()
            except OSError:
                pass
        return slim


def evolution(games, champ_name, pool_ids=(), meta_tier=None):
    """Análise individual: melhores campeões, piores confrontos, vitória por rota, KDA e farm por semana, para treinar."""
    import datetime as _dt
    if not games:
        return {"games": 0}
    name = champ_name
    by = {}
    for g in games:
        c = by.setdefault(g["champ"], {"games": 0, "wins": 0, "k": 0, "d": 0, "a": 0, "cs": 0, "min": 0})
        c["games"] += 1; c["wins"] += 1 if g["win"] else 0
        c["k"] += g["k"]; c["d"] += g["d"]; c["a"] += g["a"]; c["cs"] += g["cs"]; c["min"] += g["dur"] / 60
    def kda(c):
        return round((c["k"] + c["a"]) / max(1, c["d"]), 2)
    best = []
    for cid, c in by.items():
        if c["games"] >= 2:
            score = (c["wins"] + 2) / (c["games"] + 4)  # puxa para 50% com poucos jogos
            best.append({"id": cid, "name": name(cid), "games": c["games"], "wr": round(c["wins"] / c["games"] * 100),
                         "kda": kda(c), "csmin": round(c["cs"] / max(1, c["min"]), 1), "score": score})
    best.sort(key=lambda x: -x["score"])
    opp = {}
    for g in games:
        if g.get("opp"):
            o = opp.setdefault(g["opp"], {"games": 0, "losses": 0})
            o["games"] += 1; o["losses"] += 0 if g["win"] else 1
    worst = [{"id": k, "name": name(k), "games": v["games"], "losses": v["losses"],
              "wr": round((v["games"] - v["losses"]) / v["games"] * 100)}
             for k, v in opp.items() if v["games"] >= 2 and v["losses"] > v["games"] / 2]
    worst.sort(key=lambda x: (x["wr"], -x["games"]))
    roles = {}
    for g in games:
        if g["pos"]:
            r = roles.setdefault(g["pos"], {"games": 0, "wins": 0})
            r["games"] += 1; r["wins"] += 1 if g["win"] else 0
    role_rows = [{"pos": k, "label": core.POS_LABEL.get(k, k), "games": v["games"], "wr": round(v["wins"] / v["games"] * 100)}
                 for k, v in sorted(roles.items(), key=lambda kv: -kv[1]["games"])]
    weeks = {}
    for g in games:
        d = _dt.date.fromtimestamp(g["ts"])
        monday = (d - _dt.timedelta(days=d.weekday())).isoformat()
        w = weeks.setdefault(monday, {"week": monday[8:10] + "/" + monday[5:7], "games": 0, "wins": 0, "k": 0, "d": 0, "a": 0, "cs": 0, "min": 0})
        w["games"] += 1; w["wins"] += 1 if g["win"] else 0
        w["k"] += g["k"]; w["d"] += g["d"]; w["a"] += g["a"]; w["cs"] += g["cs"]; w["min"] += g["dur"] / 60
    trend = [{"week": w["week"], "games": w["games"], "wr": round(w["wins"] / w["games"] * 100), "kda": kda(w),
              "csmin": round(w["cs"] / max(1, w["min"]), 1)} for _k, w in sorted(weeks.items())][-12:]
    train = []
    for b in best:
        if b["wr"] >= 60 and b["games"] <= 6:
            train.append({"id": b["id"], "name": b["name"], "why": f"{b['wr']}% de vitória em {b['games']} jogos: vale jogar mais."})
    for cid in pool_ids:
        t = (meta_tier or {}).get(cid)
        if cid not in by and t is not None and t <= 2:
            train.append({"id": cid, "name": name(cid), "why": "Está na sua lista e está forte no patch, mas você não jogou nas últimas partidas."})
    for b in best:
        if b["games"] >= 5 and b["wr"] < 45:
            train.append({"id": b["id"], "name": b["name"], "why": f"Você joga bastante ({b['games']} jogos) mas vence {b['wr']}%: revise a build e os confrontos."})
    return {"games": len(games), "best": [b for b in best if b["wr"] >= 50][:5], "worst": worst[:5], "roles": role_rows,
            "trend": trend, "train": train[:6], "champs": sorted({name(g["champ"]) for g in games if name(g["champ"])}),
            "bestRole": next((r for r in sorted(role_rows, key=lambda r: -(r["wr"] - 50) * min(1, r["games"] / 10))
                              if r["games"] >= 5), None),
            "hours": by_hour(games), "duo": duo_split(games), "week": week_summary(games)}


QUEUE_GROUPS = {"ranked": {420, 440}, "normal": {400, 430, 490}, "swiftplay": {480}}


def filter_queue(games, kind):
    """Só as partidas de um tipo de fila: "ranked", "normal" ou "swiftplay" (None = todas)."""
    q = QUEUE_GROUPS.get(kind)
    return [g for g in games if g.get("queue") in q] if q else list(games)


HOUR_BLOCKS = (("Madrugada", 0, 6), ("Manhã", 6, 12), ("Tarde", 12, 18), ("Noite", 18, 24))


def by_hour(games):
    """Vitória por período do dia (hora local do PC): onde você rende mais."""
    import datetime as _dt
    out = []
    for label, a, b in HOUR_BLOCKS:
        gs = [g for g in games if a <= _dt.datetime.fromtimestamp(g["ts"]).hour < b]
        if gs:
            w = sum(1 for g in gs if g["win"])
            out.append({"label": label, "games": len(gs), "wr": round(w / len(gs) * 100)})
    return out


def duo_split(games, min_games=3):
    """Vitória com e sem o seu duo de costume (quem esteve no seu time em 3 ou mais partidas)."""
    count = {}
    for g in games:
        for m in g.get("mates") or []:
            if m.get("puuid"):
                c = count.setdefault(m["puuid"], {"name": m.get("name") or "", "games": 0})
                c["games"] += 1
    duos = {k for k, v in count.items() if v["games"] >= min_games}
    if not duos:
        return None
    withd = [g for g in games if any(m.get("puuid") in duos for m in g.get("mates") or [])]
    solo = [g for g in games if g not in withd]
    wr = lambda gs: round(sum(1 for g in gs if g["win"]) / len(gs) * 100) if gs else None
    names = [count[k]["name"].split("#")[0] for k in sorted(duos, key=lambda k: -count[k]["games"]) if count[k]["name"]][:3]
    return {"with": {"games": len(withd), "wr": wr(withd)}, "solo": {"games": len(solo), "wr": wr(solo)}, "names": names}


def week_summary(games, now=None):
    """Esta semana contra a passada: partidas, vitória, KDA e farm por minuto."""
    import datetime as _dt
    today = _dt.date.fromtimestamp(now or time.time())
    monday = today - _dt.timedelta(days=today.weekday())
    start = time.mktime(monday.timetuple())
    prev = start - 7 * 86400

    def agg(gs):
        if not gs:
            return {"games": 0}
        k = sum(g["k"] for g in gs); d = sum(g["d"] for g in gs); a = sum(g["a"] for g in gs)
        mins = sum(g["dur"] for g in gs) / 60 or 1
        return {"games": len(gs), "wr": round(sum(1 for g in gs if g["win"]) / len(gs) * 100),
                "kda": round((k + a) / max(1, d), 2), "csmin": round(sum(g["cs"] for g in gs) / mins, 1)}
    return {"this": agg([g for g in games if g["ts"] >= start]), "last": agg([g for g in games if prev <= g["ts"] < start])}


def calendar(stamps, now=None, days=182):
    """Calendário de dias jogados: partidas, vitórias e minutos por dia, mais as sequências.

    stamps: [(ts, win: bool|None, minutos)] de todas as partidas (cliente do LoL + histórico do programa).
    """
    import datetime as _dt
    now = now or time.time()
    today = _dt.date.fromtimestamp(now)
    start = today - _dt.timedelta(days=days - 1)
    per = {}
    for ts, win, mins in stamps:
        if not ts:
            continue
        d = _dt.date.fromtimestamp(ts)
        if d < start or d > today:
            continue
        e = per.setdefault(d.isoformat(), {"g": 0, "w": 0, "m": 0})
        e["g"] += 1
        e["w"] += 1 if win else 0
        e["m"] += int(mins or 0)
    played = sorted(per)
    # sequência atual (conta hoje ou ontem como "ainda valendo") e a maior sequência
    cur, best, run, prev = 0, 0, 0, None
    for k in played:
        d = _dt.date.fromisoformat(k)
        run = run + 1 if prev and (d - prev).days == 1 else 1
        best, prev = max(best, run), d
    if prev and (today - prev).days <= 1:
        cur = run
    week = [0] * 7
    for k, e in per.items():
        week[_dt.date.fromisoformat(k).weekday()] += e["g"]
    last30 = [k for k in played if (today - _dt.date.fromisoformat(k)).days < 30]
    total = sum(e["g"] for e in per.values())
    return {"start": start.isoformat(), "today": today.isoformat(), "days": per, "streak": cur, "bestStreak": best,
            "daysPlayed": len(played), "days30": len(last30), "games": total,
            "perDay": round(total / len(played), 1) if played else 0, "weekday": week,
            "topWeekday": max(range(7), key=lambda i: week[i]) if total else None}
