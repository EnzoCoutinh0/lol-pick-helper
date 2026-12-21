"""Tela do jogador: visão geral, diário, elo, evolução e amigos."""
import re
import threading
import time
import urllib.error
import urllib.request
import urllib.parse

import core
import opgg
import analysis
import diary
import tftmatches


class JogadorMixin:
    # ---- tela do jogador ---------------------------------------------------
    def player_overview(self):
        """Resumo do jogador: forma recente, rotas, campeão favorito, favoritos, duos, bans, diário e missões."""
        games = self._mm.games()
        name = lambda cid: (self._champs.get(cid) or {}).get("name") or ""
        wr = lambda rows: round(sum(1 for g in rows if g["win"]) / len(rows) * 100) if rows else None
        roles = {}
        for g in games:
            roles.setdefault(g.get("pos") or "", []).append(g)
        role_rows = [{"pos": p, "label": core.POS_LABEL.get(p, "Outra"), "games": len(r), "wr": wr(r)}
                     for p, r in sorted(roles.items(), key=lambda kv: -len(kv[1])) if p]
        mine = self._my_champs()
        by_local = {}
        for g in games:
            by_local.setdefault(g["champ"], []).append(g)
        favs = []
        for r in mine:
            loc = by_local.get(r["id"], [])
            score = r["games"] * 0.5 + r["recent"] * 3 + len(loc) * 2 + (r.get("comfort") or 0) * 2
            favs.append((score, r, loc))
        favs.sort(key=lambda x: -x[0])

        def champ_card(r, loc):
            n = name(r["id"])
            if not n:
                return None
            pm = [diary.per_min(g) for g in loc]
            avg = (lambda k: round(sum(x[k] for x in pm) / len(pm), 1) if pm else None)
            return {**self._champ_obj(n), "games": r["games"], "wr": round(r["wins"] / r["games"] * 100) if r["games"] else None,
                    "recent": r["recent"], "mastery": r.get("mastery"), "comfort": r.get("comfort"),
                    "local": len(loc), "localWr": wr(loc), "kda": avg("kda"), "cs": avg("cs"),
                    "positions": [core.POS_LABEL.get(p, p) for p in r.get("positions") or []]}
        cards = [c for c in (champ_card(r, loc) for _s, r, loc in favs[:8]) if c]
        duos = {}
        for g in games:
            for m in g.get("mates") or []:
                if not m.get("puuid"):
                    continue
                d = duos.setdefault(m["puuid"], {"name": m.get("name") or "", "games": 0, "wins": 0, "champs": {}})
                d["games"] += 1
                d["wins"] += 1 if g["win"] else 0
                d["name"] = m.get("name") or d["name"]
        duo_rows = sorted(({"name": d["name"], "games": d["games"], "wr": round(d["wins"] / d["games"] * 100)}
                           for d in duos.values() if d["games"] >= 2), key=lambda x: (-x["games"], -x["wr"]))[:10]
        bans, with_bans = {}, 0
        for g in games:
            if g.get("bans"):
                with_bans += 1
                for b in set(g["bans"]):
                    bans[b] = bans.get(b, 0) + 1
        ban_rows = [{**self._champ_obj(name(b)), "n": n, "pct": round(n / with_bans * 100)}
                    for b, n in sorted(bans.items(), key=lambda kv: -kv[1])[:10] if name(b)]
        pm_all = [diary.per_min(g) for g in games[:20]]
        avg_all = {k: round(sum(x[k] for x in pm_all) / len(pm_all), 1) for k in ("kda", "cs", "vision", "kp", "deaths")} if pm_all else {}
        with self._diary.lock:
            entries = list(self._diary.data["entries"][:50])
            goal_keys = [g["key"] for g in self._diary.data["goals"]]
        return {"ok": True, "riotId": self._cfg.get("riot_id") or "", "region": self._cfg.get("region") or "",
                "games": len(games), "wr": wr(games), "form": [bool(g["win"]) for g in games[:20]],
                "avg": avg_all, "roles": role_rows, "favorite": cards[0] if cards else None, "favorites": cards[1:7],
                "duos": duo_rows, "bans": ban_rows, "bansGames": with_bans,
                "entries": entries, "goals": self._diary.goals_view(games), "goalKeys": goal_keys,
                "goalCatalog": [{"key": k, "label": v["label"]} for k, v in diary.GOALS.items()],
                "missions": self._diary.missions(games),
                "lastGames": [{"id": g["id"], "label": f"{name(g['champ'])} · {'Vitória' if g['win'] else 'Derrota'}"} for g in games[:10]]}

    def tft_history(self, refresh=False):
        """Suas partidas de TFT (histórico do cliente) e o resumo delas."""
        if (refresh or time.time() - self._tftm.data.get("t", 0) > 900) and not self._tftm.busy:
            lcu = self._lcu()
            region = self._cfg.get("region") or "br1"

            def run():
                puuid = None
                if lcu is None:  # sem cliente aberto: descobre o PUUID pelo Riot ID no OP.GG
                    try:
                        puuid = self._opgg.puuid_of(self._cfg.get("riot_id") or "", region)
                    except Exception:
                        core.log_swallowed()
                        puuid = None
                self._tftm.sync(lcu, puuid, opgg_fetch=lambda p: self._opgg.tft_recent(p, region))
                with self._lock:
                    self._stats_rev += 1
            threading.Thread(target=run, daemon=True).start()
            time.sleep(0.05)  # a thread já marca "lendo" antes de a tela receber a resposta
        return {"ok": True, "syncing": self._tftm.busy, "error": self._tftm.error,
                "hasClient": self._lcu() is not None, **tftmatches.report(self._tftm.games())}

    def meta_by_tier(self, position):
        """Meta da rota em faixas de elo diferentes (OP.GG), com quem melhora ou piora no elo alto."""
        try:
            r = self._opgg.meta_by_tier(position)
        except opgg.OPGGError as e:
            return {"ok": False, "msg": str(e)}
        except (urllib.error.URLError, OSError, ValueError):
            return {"ok": False, "msg": "Sem conexão com o OP.GG agora. Tente de novo em instantes."}
        if not r.get("ok") or not r.get("tiers"):
            return r
        name = lambda cid: (self._champs.get(cid) or {}).get("name")
        tiers = []
        for t in r["tiers"]:
            rows = sorted((x for x in t["rows"] if x["play"] >= 200 and name(x["id"])), key=lambda x: -x["wr"])
            tiers.append({"label": t["label"], "top": [{**self._champ_obj(name(x["id"])), "wr": round(x["wr"] * 100 if x["wr"] <= 1 else x["wr"], 1)}
                                                       for x in rows[:6]]})
        low, high = r["tiers"][0], r["tiers"][-1]
        lo = {x["id"]: x["wr"] for x in low["rows"] if x["play"] >= 200}
        hi = {x["id"]: x["wr"] for x in high["rows"] if x["play"] >= 200}
        scale = 100 if max(list(lo.values()) + [0]) <= 1 else 1
        diff = sorted(((hi[c] - lo[c]) * scale, c) for c in set(lo) & set(hi) if name(c))
        mk = lambda d, c: {**self._champ_obj(name(c)), "diff": round(d, 1), "low": round(lo[c] * scale, 1), "high": round(hi[c] * scale, 1)}
        return {"ok": True, "low": low["label"], "high": high["label"], "tiers": tiers,
                "rise": [mk(d, c) for d, c in reversed(diff[-5:]) if d > 0], "fall": [mk(d, c) for d, c in diff[:5] if d < 0]}

    def diary_add(self, text, gid=None):
        e = self._diary.add(text, gid)
        return {"ok": bool(e)}

    def diary_remove(self, eid):
        self._diary.remove(eid)
        return True

    def diary_goal(self, key, on):
        self._diary.set_goal(key, bool(on))
        return True

    def diary_target(self, key, target):
        try:
            self._diary.set_target(key, None if target in (None, "") else float(str(target).replace(",", ".")))
        except ValueError:
            return {"ok": False, "msg": "A meta precisa ser um número."}
        return {"ok": True}

    # ---- você contra a média do seu elo ----------------------------------------
    TIERS = ["IRON", "BRONZE", "SILVER", "GOLD", "PLATINUM", "EMERALD", "DIAMOND", "MASTER", "GRANDMASTER", "CHALLENGER"]
    TIER_LABEL = {"IRON": "Ferro", "BRONZE": "Bronze", "SILVER": "Prata", "GOLD": "Ouro", "PLATINUM": "Platina",
                  "EMERALD": "Esmeralda", "DIAMOND": "Diamante", "MASTER": "Mestre", "GRANDMASTER": "Grão-Mestre",
                  "CHALLENGER": "Desafiante"}
    # valores de referência aproximados de partidas ranqueadas, por elo (do Ferro ao Desafiante)
    ELO_REF = {"cs": [4.6, 5.1, 5.6, 6.0, 6.4, 6.7, 7.1, 7.5, 7.7, 8.0],
               "vision": [0.55, 0.62, 0.70, 0.78, 0.86, 0.93, 1.02, 1.12, 1.18, 1.25],
               "deaths": [7.2, 6.8, 6.4, 6.0, 5.7, 5.4, 5.1, 4.8, 4.6, 4.4],
               "kp": [45, 47, 49, 51, 53, 54, 56, 57, 58, 59]}

    def _my_tier(self):
        lcu = self._lcu()
        if lcu:
            try:
                st = lcu.get("/lol-ranked/v1/current-ranked-stats") or {}
                solo = (st.get("queueMap") or {}).get("RANKED_SOLO_5x5") or {}
                tier = solo.get("tier") or solo.get("previousSeasonEndTier")
                if tier in self.TIERS:
                    if self._cfg.get("last_tier") != tier:
                        with self._lock:
                            self._cfg["last_tier"] = tier
                            self._save()
                    return tier
            except Exception:
                core.log_error("elo do jogador")
        return self._cfg.get("last_tier")

    def elo_compare(self, tier=None):
        """Suas médias das últimas 20 partidas contra a referência do elo (o seu ou o escolhido)."""
        tier = tier if tier in self.TIERS else self._my_tier() or "SILVER"
        games = [g for g in self._mm.games()[:20]]
        if len(games) < 3:
            return {"ok": False, "msg": "Jogue pelo menos 3 partidas de Summoner's Rift com o programa aberto para comparar."}
        i = self.TIERS.index(tier)
        sup = sum(1 for g in games if g.get("pos") == "utility") > len(games) / 2
        pm = [diary.per_min(g) for g in games]
        avg = lambda k: sum(x[k] for x in pm) / len(pm)
        rows = []
        for key, label, unit, higher in (("cs", "Farm", "por min", True), ("vision", "Visão", "por min", True),
                                         ("deaths", "Mortes", "por partida", False), ("kp", "Participação em abates", "%", True)):
            if key == "cs" and sup:
                continue
            ref = self.ELO_REF[key][i] * (2.0 if key == "vision" and sup else 1)
            me = avg(key)
            diff = (me - ref) / ref if ref else 0
            better = diff > 0.05 if higher else diff < -0.05
            worse = diff < -0.05 if higher else diff > 0.05
            rows.append({"key": key, "label": label, "unit": unit, "me": round(me, 2), "ref": round(ref, 2),
                         "state": "good" if better else "bad" if worse else "same"})
        return {"ok": True, "tier": tier, "tierLabel": self.TIER_LABEL[tier], "games": len(games), "support": sup, "rows": rows,
                "tiers": [{"k": t, "label": self.TIER_LABEL[t]} for t in self.TIERS], "detected": tier == self._cfg.get("last_tier")}

    def report_seen(self, gid):
        self._report_seen = gid
        self._report_ready = None
        return True

    def game_patterns(self):
        """Padrões nas suas partidas: tipo de composição inimiga, duração, confrontos e campeões."""
        name = lambda cid: (self._champs.get(cid) or {}).get("name") or str(cid)
        return {"ok": True, **analysis.game_patterns(self._mm.games(), self._profiles(), name)}

    def loss_patterns(self):
        """O que se repete nas suas últimas derrotas. Busca as linhas do tempo em segundo plano."""
        st = getattr(self, "_lp", None)
        if st is None:
            st = self._lp = {"running": False, "done": 0, "total": 0, "result": None, "key": None}
        losses = [g for g in self._mm.games() if not g["win"]][:15]
        key = tuple(g["id"] for g in losses)
        if st["key"] != key and not st["running"]:
            st.update(running=True, done=0, total=len(losses), key=key)

            def run():
                try:
                    lcu = self._lcu()
                    out = []
                    for g in losses:
                        tl = self._mm.timeline(lcu, g["id"])
                        a = analysis.analyze(g, tl) if tl else None
                        if a:
                            out.append({**a, "win": False})
                        st["done"] += 1
                    st["result"] = analysis.loss_patterns(out)
                finally:
                    st["running"] = False
            threading.Thread(target=run, daemon=True).start()
        return {"ok": True, "running": st["running"], "done": st["done"], "total": st["total"],
                **(st["result"] or {"of": 0, "patterns": []})}

    def get_evolution(self, champ=None, pos=None):
        """Desempenho por semana (histórico do programa + últimas partidas do OP.GG)."""
        import datetime as _dt
        games = {}
        for d in self._drafts:
            if d.get("result") in ("win", "loss") and d.get("picked"):
                games[("d", d.get("ts"))] = {"ts": float(d.get("ts") or 0), "champ": self._canon(d["picked"]),
                                             "pos": d.get("position") or "", "win": d["result"] == "win"}
        for g in self._opgg.my_games(self._riot_key()):
            try:
                t = _dt.datetime.fromisoformat(str(g.get("ts", "")).replace("Z", "+00:00")).timestamp()
            except ValueError:
                continue
            name = self._champs.get(g["champ"], {}).get("name")
            if name and not any(abs(v["ts"] - t) < 1800 and v["champ"] == name for v in games.values()):
                games[("o", t)] = {"ts": t, "champ": name, "pos": g.get("pos") or "", "win": bool(g.get("win"))}
        rows = sorted(games.values(), key=lambda g: g["ts"])
        champs = sorted({g["champ"] for g in rows})
        if champ:
            rows = [g for g in rows if g["champ"] == champ]
        if pos:
            rows = [g for g in rows if g["pos"] == pos]
        weeks = {}
        for g in rows:
            d = _dt.date.fromtimestamp(g["ts"])
            monday = d - _dt.timedelta(days=d.weekday())
            wk = weeks.setdefault(monday.isoformat(), {"week": monday.strftime("%d/%m"), "games": 0, "wins": 0})
            wk["games"] += 1
            wk["wins"] += 1 if g["win"] else 0
        return {"weeks": [weeks[k] for k in sorted(weeks)][-12:], "champions": champs, "total": len(rows)}

    def friend_compare(self, riot_id, region=None):
        """Compara os seus campeões com os de outra pessoa (perfil público do OP.GG)."""
        riot_id = re.sub(r"\s*#\s*", "#", str(riot_id or "").strip())
        if "#" not in riot_id:
            return {"ok": False, "msg": "Digite o Riot ID completo, com a tag (ex.: Nome#BR1)."}
        region = region or self._cfg.get("region", "br1")
        try:
            friend = self._opgg.profile_of(riot_id, region)
        except opgg.OPGGError as e:
            friend, err = [], str(e)  # sem ranqueada o OP.GG pode dar erro: ainda tenta as últimas partidas
        except (urllib.error.URLError, OSError, ValueError):
            return {"ok": False, "msg": "Sem conexão com o OP.GG."}
        mine = {c["id"]: {"id": c["id"], "play": c["games"], "win": c["wins"]} for c in self._my_champs()}
        note = ""
        if not friend or self._cfg.get("count_normals", True):
            try:  # sem ranqueada (ou contando normais): usa as últimas partidas da pessoa, de todas as filas
                recent = self._opgg.recent_of(riot_id, region)
            except Exception:
                core.log_swallowed()
                recent = []
            have = {e["id"]: e for e in friend}
            for e in recent:
                if e["id"] in have:
                    continue
                friend.append(e)
            if recent and not have:
                note = "Essa conta não tem ranqueada nesta temporada: usei as últimas partidas dela, de todas as filas."
            friend.sort(key=lambda e: -(e.get("play") or 0))
        rows, both = [], []
        for e in friend[:12]:
            cid = e["id"]
            if cid not in self._champs:
                continue
            m = mine.get(cid)
            row = {**self._champ_obj(self._champs[cid]["name"]), "fGames": e["play"], "fWr": round(e["win"] / e["play"] * 100) if e["play"] else 0}
            if m and m.get("play"):
                row.update(mGames=m["play"], mWr=round((m.get("win") or 0) / m["play"] * 100))
                both.append(row)
            rows.append(row)
        my_top = sorted(mine.values(), key=lambda e: -(e.get("play") or 0))[:3]
        roles = lambda cid: self._roles(cid)[:1]
        duo = []
        for a in my_top:
            for b in friend[:5]:
                ra, rb = roles(a["id"]), roles(b["id"])
                pair = {tuple(ra), tuple(rb)}
                good = pair in ({("bottom",), ("utility",)}, {("jungle",), ("middle",)}, {("jungle",), ("top",)})
                if good and a["id"] in self._champs and b["id"] in self._champs:
                    duo.append({"me": self._champ_obj(self._champs[a["id"]]["name"]), "friend": self._champ_obj(self._champs[b["id"]]["name"]),
                                "why": f"{core.POS_LABEL.get(ra[0], '')} + {core.POS_LABEL.get(rb[0], '')}"})
        if not rows:
            return {"ok": False, "msg": locals().get("err") or "Não encontrei partidas dessa conta no OP.GG (nem ranqueadas, nem recentes)."}
        return {"ok": True, "friend": riot_id, "rows": rows, "both": both, "duo": duo[:3], "note": note}

    PATCH_STAT_LABEL = {"hp": "Vida", "hpperlevel": "Vida por nível", "mp": "Mana", "mpperlevel": "Mana por nível",
                        "armor": "Armadura", "armorperlevel": "Armadura por nível", "spellblock": "Resistência mágica",
                        "spellblockperlevel": "Resist. mágica por nível", "attackdamage": "Dano de ataque",
                        "attackdamageperlevel": "Dano de ataque por nível", "attackspeed": "Velocidade de ataque",
                        "attackspeedperlevel": "Vel. de ataque por nível", "movespeed": "Velocidade de movimento",
                        "attackrange": "Alcance de ataque", "hpregen": "Regeneração de vida",
                        "hpregenperlevel": "Regen. de vida por nível", "mpregen": "Regeneração de mana",
                        "mpregenperlevel": "Regen. de mana por nível"}

    @staticmethod
    def _nums(burn):
        try:
            return [float(x) for x in str(burn).split("/")]
        except ValueError:
            return None

    def _diff_champ(self, a, b):
        """Mudanças de um campeão entre dois patches (atributos, recargas, custos, alcances e descrições)."""
        out = []
        sa, sb = a.get("stats") or {}, b.get("stats") or {}
        for k, lbl in self.PATCH_STAT_LABEL.items():
            x, y = sa.get(k), sb.get(k)
            if x is not None and y is not None and abs(x - y) > 1e-9:
                out.append({"what": lbl, "from": x, "to": y, "kind": "buff" if y > x else "nerf"})
        for key, pa, pb in zip("QWER", a.get("spells") or [], b.get("spells") or []):
            nm = pb.get("name") or ""
            for fld, lbl, better_low in (("cooldownBurn", "Recarga", True), ("costBurn", "Custo", True), ("rangeBurn", "Alcance", False)):
                x, y = pa.get(fld), pb.get(fld)
                if x != y and x is not None and y is not None:
                    nx, ny = self._nums(x), self._nums(y)
                    kind = "ajuste"
                    if nx and ny:
                        d = sum(ny) / len(ny) - sum(nx) / len(nx)
                        kind = "ajuste" if abs(d) < 1e-9 else ("buff" if (d < 0) == better_low else "nerf")
                    out.append({"what": f"{lbl} do {key} ({nm})", "from": x, "to": y, "kind": kind})
            if (pa.get("tooltip") or "") != (pb.get("tooltip") or "") or pa.get("name") != pb.get("name"):
                out.append({"what": f"Descrição do {key} ({nm}) mudou", "from": None, "to": None, "kind": "ajuste"})
        if (a.get("passive") or {}).get("description") != (b.get("passive") or {}).get("description"):
            out.append({"what": f"Passiva ({(b.get('passive') or {}).get('name', '')}) mudou", "from": None, "to": None, "kind": "ajuste"})
        return out
