"""
Análise de uma partida sua a partir da linha do tempo do cliente do LoL (minuto a minuto):
fase de rotas, saídas da rota (roam/gank), mortes antes de objetivos, visão, participação nas lutas
e a virada do ouro. E o detector de padrões que se repetem nas suas derrotas.

É uma análise por regras (sem IA externa): aponta momentos e possíveis motivos, para você revisar.
"""
import math

MAP = 14870
LANES = {"top", "middle", "bottom", "utility"}


def lane_of_point(x, y):
    """Em que rota um ponto do mapa está ('top', 'middle', 'bottom') ou None (selva/rio)."""
    if x is None or y is None:
        return None
    if abs(x - y) / math.sqrt(2) < 1400 and 1500 < x < 13500:
        return "middle"
    if x < 2600 or y > 12300:
        return "top"
    if y < 2600 or x > 12300:
        return "bottom"
    return None


def _fmt(ms):
    s = int(ms // 1000)
    return f"{s // 60}:{s % 60:02d}"


def _team_of(pid):
    return 100 if int(pid) <= 5 else 200


def analyze(game, tl, names=None):
    """Momentos importantes e resumo de uma partida. `game` vem de mymatches.summarize; `tl` da linha do tempo."""
    names = names or {}
    frames = (tl or {}).get("frames") or []
    if len(frames) < 5:
        return None
    me, opp = str(game["pid"]), str(game.get("oppPid") or "")
    my_team = _team_of(me)
    pos = game.get("pos") or ""
    my_lane = {"utility": "bottom"}.get(pos, pos)
    moments, notes = [], []

    def at(minute, pid, key):
        f = frames[min(minute, len(frames) - 1)]
        return ((f.get("p") or {}).get(str(pid)) or {}).get(key)

    # ---- fase de rotas: diferença de farm, ouro e XP aos 10 e 14 minutos
    lane = {}
    if opp:
        for m in (10, 14):
            if len(frames) > m:
                lane[m] = {k: (at(m, me, k) or 0) - (at(m, opp, k) or 0) for k in ("cs", "g", "xp")}
        if 10 in lane:
            d = lane[10]
            if d["cs"] <= -15:
                notes.append({"k": "cs10", "sev": 2, "text": f"Aos 10 minutos você estava {abs(d['cs'])} tropas atrás do adversário de rota."})
            elif d["cs"] >= 15:
                notes.append({"k": "cs10+", "sev": 0, "text": f"Boa fase de rotas: {d['cs']} tropas à frente aos 10 minutos."})
        if 14 in lane and 10 in lane and lane[10]["g"] >= 500 and lane[14]["g"] < lane[10]["g"] - 700:
            notes.append({"k": "lostlead", "sev": 2, "text": f"Você estava {lane[10]['g']} de ouro à frente aos 10 min, mas a vantagem caiu para {lane[14]['g']} aos 14."})

    # ---- eventos
    events = [e for f in frames for e in (f.get("e") or [])]
    deaths = [e for e in events if e.get("type") == "CHAMPION_KILL" and str(e.get("victimId")) == me]
    kills = [e for e in events if e.get("type") == "CHAMPION_KILL" and str(e.get("killerId")) == me]
    assists = [e for e in events if e.get("type") == "CHAMPION_KILL" and int(me) in (e.get("assistingParticipantIds") or [])]
    objectives = [e for e in events if e.get("type") in ("ELITE_MONSTER_KILL", "BUILDING_KILL")]

    def enemy_objective(e):
        killer = e.get("killerId")
        if e.get("type") == "BUILDING_KILL":
            return e.get("teamId") == my_team  # teamId = dono da torre destruída
        return killer and _team_of(killer) != my_team

    obj_name = {"DRAGON": "dragão", "BARON_NASHOR": "Barão", "RIFTHERALD": "Arauto", "HORDE": "Vastilarvas", "ATAKHAN": "Atakhan"}
    for d in deaths:
        t = d.get("timestamp") or 0
        after = [o for o in objectives if 0 < (o.get("timestamp") or 0) - t <= 75000 and enemy_objective(o)]
        if after:
            o = after[0]
            what = obj_name.get(o.get("monsterType"), "uma torre" if o.get("type") == "BUILDING_KILL" else "um objetivo")
            moments.append({"t": t, "k": "deathobj", "sev": 3, "text": f"Você morreu e, logo depois, o time inimigo pegou {what}."})
        else:
            p = d.get("position") or {}
            where = lane_of_point(p.get("x"), p.get("y"))
            alone = not d.get("assistingParticipantIds") or len(d.get("assistingParticipantIds") or []) <= 1
            if where and where != my_lane and my_lane in ("top", "middle", "bottom") and t < 15 * 60000:
                moments.append({"t": t, "k": "deathaway", "sev": 2, "text": f"Morte fora da sua rota ({'Mid' if where == 'middle' else where.title()}) ainda na fase de rotas."})
            elif t < 15 * 60000 and alone:
                moments.append({"t": t, "k": "death1v1", "sev": 1, "text": "Morte na fase de rotas."})
            else:
                moments.append({"t": t, "k": "death", "sev": 1, "text": "Morte."})

    # ---- saídas da rota na fase de rotas (gank/roam) e o farm perdido nesse tempo
    if my_lane in ("top", "middle", "bottom") and opp:
        away_start = None
        for m in range(3, min(15, len(frames))):
            x, y = at(m, me, "x"), at(m, me, "y")
            here = lane_of_point(x, y)
            near_base = (x or 0) + (y or 0) < 3500 if my_team == 100 else (x or 0) + (y or 0) > 26000
            if here not in (my_lane, None) and not near_base:
                away_start = m if away_start is None else away_start
            elif away_start is not None:
                start, end = away_start, m
                my_cs = (at(end, me, "cs") or 0) - (at(start - 1, me, "cs") or 0)
                op_cs = (at(end, opp, "cs") or 0) - (at(start - 1, opp, "cs") or 0)
                window = [e for e in kills + assists if (start - 1) * 60000 <= (e.get("timestamp") or 0) <= (end + 0.5) * 60000]
                if window:
                    moments.append({"t": start * 60000, "k": "roamok", "sev": 0, "text": f"Saiu da rota entre {start - 1} e {end} min e conseguiu participar de {len(window)} abate(s)."})
                elif op_cs - my_cs >= 6:
                    moments.append({"t": start * 60000, "k": "roambad", "sev": 2,
                                    "text": f"Saiu da rota entre {start - 1} e {end} min sem conseguir abate e perdeu cerca de {op_cs - my_cs} tropas em relação ao adversário."})
                away_start = None

    # ---- visão e participação
    mins = max(1, game["dur"] / 60)
    wards = sum(1 for e in events if e.get("type") == "WARD_PLACED" and str(e.get("creatorId")) == me)
    if pos != "utility" and wards / mins < 0.25 and mins >= 20:
        notes.append({"k": "vision", "sev": 1, "text": f"Pouca visão: {wards} sentinelas em {round(mins)} minutos."})
    if game.get("kp") is not None and game["kp"] < 0.35 and mins >= 20:
        notes.append({"k": "kp", "sev": 2, "text": f"Participação em abates baixa ({round(game['kp'] * 100)}%): o time lutou sem você em boa parte das lutas."})

    # ---- ouro do time ao longo da partida
    curve = []
    for i, f in enumerate(frames):
        p = f.get("p") or {}
        mine = sum((v.get("g") or 0) for k, v in p.items() if _team_of(k) == my_team)
        theirs = sum((v.get("g") or 0) for k, v in p.items() if _team_of(k) != my_team)
        curve.append(mine - theirs)
    peak = max(curve) if curve else 0
    if not game["win"] and peak >= 3000:
        m = curve.index(peak)
        notes.append({"k": "throw", "sev": 3, "text": f"Seu time chegou a ter {peak} de ouro de vantagem (minuto {m}) e perdeu: a virada veio de lutas ou objetivos depois disso."})
    late_deaths = [d for d in deaths if (d.get("timestamp") or 0) > 25 * 60000]
    if not game["win"] and len(late_deaths) >= 3:
        notes.append({"k": "latedeaths", "sev": 2, "text": f"{len(late_deaths)} mortes depois dos 25 minutos, quando cada morte custa caro."})

    moments.sort(key=lambda m: m["t"])
    for m in moments:
        m["time"] = _fmt(m["t"])
    return {"lane": {str(k): v for k, v in lane.items()}, "moments": moments, "notes": notes, "gold": curve,
            "deaths": len(deaths), "wards": wards}


PATTERNS = {
    "deathobj": "Morrer pouco antes de o inimigo pegar um objetivo (dragão, Barão, torre)",
    "roambad": "Sair da rota sem conseguir abate e perder farm",
    "deathaway": "Morrer fora da sua rota na fase de rotas",
    "cs10": "Ficar atrás no farm aos 10 minutos",
    "lostlead": "Perder a vantagem de rota entre os 10 e os 14 minutos",
    "kp": "Baixa participação nas lutas",
    "vision": "Pouca visão",
    "throw": "O time perder uma vantagem grande de ouro",
    "latedeaths": "Muitas mortes no fim de jogo",
}


def loss_patterns(analyses):
    """O que se repete nas derrotas: [{k, text, count, of}] do mais comum para o menos comum."""
    losses = [a for a in analyses if a and not a.get("win")]
    if not losses:
        return {"of": 0, "patterns": []}
    count = {}
    for a in losses:
        keys = {m["k"] for m in a.get("moments", [])} | {n["k"] for n in a.get("notes", [])}
        for k in keys:
            if k in PATTERNS:
                count[k] = count.get(k, 0) + 1
    rows = [{"k": k, "text": PATTERNS[k], "count": n, "of": len(losses)} for k, n in count.items() if n >= 2 or len(losses) <= 3]
    rows.sort(key=lambda r: -r["count"])
    return {"of": len(losses), "patterns": rows[:6]}
