"""
Assistente durante a partida (Summoner's Rift), pela API oficial do jogo no seu PC
(Live Client Data, https://127.0.0.1:2999). Mostra só o que o jogo já mostra:
placar, itens, tempo dos objetivos já anunciados, e compara o seu farm com o esperado.
Não faz nada sozinho no jogo e não avisa picos de poder do inimigo.
"""
import json
import ssl
import urllib.request

URL = "https://127.0.0.1:2999/liveclientdata/allgamedata"
CS_TARGET = {"TOP": 7.0, "MIDDLE": 7.2, "BOTTOM": 7.5, "JUNGLE": 5.8, "UTILITY": None}
DRAGON_FIRST, DRAGON_RESPAWN = 5 * 60, 5 * 60
BARON_FIRST, BARON_RESPAWN = 20 * 60, 6 * 60


def fetch(timeout=1.5):
    """Dados da partida em andamento, ou None fora de partida."""
    ctx = ssl.create_default_context()
    ctx.check_hostname = False
    ctx.verify_mode = ssl.CERT_NONE  # certificado local do jogo (só 127.0.0.1)
    try:
        with urllib.request.urlopen(URL, timeout=timeout, context=ctx) as r:
            return json.loads(r.read().decode("utf-8"))
    except Exception:
        return None


def _name(p):
    return (p.get("riotIdGameName") or p.get("summonerName") or p.get("riotId") or "").split("#")[0]


def _fmt(sec):
    sec = max(0, int(sec))
    return f"{sec // 60}:{sec % 60:02d}"


def compute(d, build=None, counter=None):
    """Estado do assistente a partir de allgamedata.
    build: {"core": [ids], "next": [[ids]...], "names": {id: nome}} do seu campeão (OP.GG).
    counter: {"AP": [ids], "AD": [ids], "names": {...}} itens defensivos para a sua classe."""
    if not d or not d.get("allPlayers"):
        return None
    gd = d.get("gameData") or {}
    t = float(gd.get("gameTime") or 0)
    act = d.get("activePlayer") or {}
    me_name = _name(act) or (act.get("summonerName") or "")
    players = d["allPlayers"]
    me = next((p for p in players if _name(p) == me_name or p.get("summonerName") == act.get("summonerName")), None)
    if me is None:
        return None
    my_team = me.get("team")
    team_of = {_name(p): p.get("team") for p in players}
    value = lambda p: sum((i.get("price") or 0) * (i.get("count") or 1) for i in p.get("items") or [])
    allies = [p for p in players if p.get("team") == my_team]
    enemies = [p for p in players if p.get("team") != my_team]
    ally_v, enemy_v = sum(value(p) for p in allies), sum(value(p) for p in enemies)
    opp = next((p for p in enemies if p.get("position") and p.get("position") == me.get("position")), None)

    # objetivos: só o que o jogo já anunciou (abates de dragão e Barão)
    ev = (d.get("events") or {}).get("Events") or []
    dragons = [e for e in ev if e.get("EventName") == "DragonKill"]
    barons = [e for e in ev if e.get("EventName") == "BaronKill"]
    last_d = max((e.get("EventTime") or 0 for e in dragons), default=None)
    next_d = DRAGON_FIRST if last_d is None else last_d + DRAGON_RESPAWN
    last_b = max((e.get("EventTime") or 0 for e in barons), default=None)
    next_b = BARON_FIRST if last_b is None else last_b + BARON_RESPAWN
    drag_count = {"mine": 0, "theirs": 0}
    for e in dragons:
        side = "mine" if team_of.get(str(e.get("KillerName") or "").split("#")[0]) == my_team else "theirs"
        drag_count[side] += 1
    objectives = [
        {"what": "Dragão", "in": next_d - t, "at": _fmt(next_d), "up": next_d <= t,
         "detail": f"seu time {drag_count['mine']} × {drag_count['theirs']} inimigo"},
        {"what": "Barão", "in": next_b - t, "at": _fmt(next_b), "up": next_b <= t, "detail": ""},
    ]

    # farm
    sc = me.get("scores") or {}
    cs = sc.get("creepScore") or 0
    mins = max(1.0, t / 60)
    target = CS_TARGET.get(str(me.get("position") or "").upper())
    farm = None
    if target and t >= 180:
        rate = cs / mins
        farm = {"cs": cs, "rate": round(rate, 1), "target": target,
                "status": "bom" if rate >= target else "baixo" if rate < target - 1.2 else "ok",
                "missing": max(0, round(target * mins - cs))}

    # itens: próximas opções da build (sem os que você já tem) e defesa contra quem está mais forte
    have = {i.get("itemID") for i in me.get("items") or []}
    options = []
    names = (build or {}).get("names") or {}
    for group in ([(build or {}).get("core") or []] + list((build or {}).get("next") or [])):
        for iid in group:
            if iid not in have and iid not in [o["id"] for o in options]:
                options.append({"id": iid, "name": names.get(iid, str(iid)), "why": "da build"})
        if len(options) >= 3:
            break
    fed = max(enemies, key=lambda p: ((p.get("scores") or {}).get("kills", 0) * 300 + value(p)), default=None)
    defense = None
    if fed and counter:
        dmg = counter.get("dmg_of", {}).get(fed.get("championName"))
        ids = (counter.get(dmg) or []) if dmg in ("AP", "AD") else []
        ids = [i for i in ids if i not in have][:2]
        if ids and (fed.get("scores") or {}).get("kills", 0) >= 4:
            cn = counter.get("names") or {}
            defense = {"vs": fed.get("championName"), "dmg": dmg,
                       "items": [{"id": i, "name": cn.get(i, str(i))} for i in ids]}

    def row(p):
        s = p.get("scores") or {}
        return {"champ": p.get("championName"), "name": _name(p), "level": p.get("level"), "dead": bool(p.get("isDead")),
                "respawn": round(p.get("respawnTimer") or 0) if p.get("isDead") else 0,
                "k": s.get("kills", 0), "d": s.get("deaths", 0), "a": s.get("assists", 0), "cs": s.get("creepScore", 0),
                "items": [{"id": i.get("itemID"), "name": i.get("displayName")} for i in p.get("items") or [] if i.get("itemID")],
                "me": p is me}
    return {
        "time": _fmt(t), "t": t, "champ": me.get("championName"), "position": me.get("position") or "",
        "gold": {"mine": ally_v, "theirs": enemy_v, "diff": ally_v - enemy_v,
                 "lane": (value(me) - value(opp)) if opp else None, "opp": opp.get("championName") if opp else None},
        "objectives": objectives, "farm": farm, "options": options[:3], "defense": defense,
        "allies": [row(p) for p in allies], "enemies": [row(p) for p in enemies],
    }
