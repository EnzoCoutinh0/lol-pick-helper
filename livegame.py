"""
Assistente durante a partida (Summoner's Rift), pela API oficial do jogo no seu PC
(Live Client Data, https://127.0.0.1:2999). Mostra só o que o jogo já mostra:
placar, itens, tempo dos objetivos já anunciados, e compara o seu farm com o esperado.
Não faz nada sozinho no jogo e não avisa picos de poder do inimigo.
"""
import json
import ssl
import urllib.request

import core

URL = "https://127.0.0.1:2999/liveclientdata/allgamedata"
CS_TARGET = {"TOP": 7.0, "MIDDLE": 7.2, "BOTTOM": 7.5, "JUNGLE": 5.8, "UTILITY": None}


def expected_cs(target, t):
    """Farm esperado até o segundo t. As tropas chegam à rota por volta de 1:05; na fase de rotas (até 14 min)
    rende uns 8% menos que a média da partida e, depois, quem farma as rotas laterais rende uns 6% a mais."""
    lane = max(0.0, (min(t, 840) - 65) / 60)
    late = max(0.0, (t - 840) / 60)
    return round(target * (0.92 * lane + 1.06 * late))
# tempos do Summoner's Rift na temporada 2026 (Atakhan saiu e o Barão voltou para os 20:00)
DRAGON_FIRST, DRAGON_RESPAWN = 5 * 60, 5 * 60
ELDER_RESPAWN = 6 * 60   # depois que um time pega a alma (4 dragões), vem o Ancião a cada 6 min
BARON_FIRST, BARON_RESPAWN = 20 * 60, 6 * 60


_CTX = ssl.create_default_context()
_CTX.check_hostname = False
_CTX.verify_mode = ssl.CERT_NONE  # certificado local do jogo (só 127.0.0.1)


def fetch(timeout=1.5):
    """Dados da partida em andamento, ou None fora de partida."""
    try:
        with urllib.request.urlopen(URL, timeout=timeout, context=_CTX) as r:
            return json.loads(r.read().decode("utf-8"))
    except Exception:  # fora de partida a porta 2999 não responde: é o normal
        return None


def _name(p):
    return (p.get("riotIdGameName") or p.get("summonerName") or p.get("riotId") or "").split("#")[0]


def _fmt(sec):
    sec = max(0, int(sec))
    return f"{sec // 60}:{sec % 60:02d}"


def _tree_of(iid, tree, depth=0):
    """Todos os componentes da receita de um item (com repetição), do nível de cima para baixo."""
    out = []
    if depth > 4:
        return out
    for f in (tree.get(iid) or {}).get("from") or []:
        out.append(f)
        out += _tree_of(f, tree, depth + 1)
    return out


def _is_component(iid, tree):
    it = tree.get(iid) or {}
    return bool(it.get("into")) and not ({"Consumable", "Trinket"} & set(it.get("tags") or []))


def item_plan(have, build_ids, tree, gold):
    """O item que você está montando (pelos componentes na mochila), o que falta e o próximo depois dele."""
    if not tree:
        return None
    name = lambda i: (tree.get(i) or {}).get("name") or str(i)
    total = lambda i: int((tree.get(i) or {}).get("total") or 0)
    owned = [i for i in have if i in tree]
    comps = [i for i in owned if _is_component(i, tree)]
    todo = [i for i in build_ids if i in tree and i not in owned]

    def matched(target):
        pool, got = list(comps), []
        for f in _tree_of(target, tree):
            if f in pool:
                pool.remove(f)
                got.append(f)
        # um componente grande já cobre os menores dele: não conta duas vezes
        return [g for g in got if not any(g in _tree_of(o, tree) for o in got if o != g)]
    target, guess, got = None, False, []
    if comps:
        scored = [(sum(total(g) for g in matched(t)), -k, t) for k, t in enumerate(todo)]
        scored = [x for x in scored if x[0] > 0]
        if scored:
            target = max(scored)[2]
        else:  # componentes fora da build: o item mais provável que eles montam
            into = [j for c in comps for j in (tree.get(c) or {}).get("into") or []
                    if j in tree and not (tree.get(j) or {}).get("into") and total(j) >= 2000]
            if into:
                target, guess = max(set(into), key=into.count), True
    if target is None and todo:
        target = todo[0]
    if target is None:
        return None
    got = matched(target) if comps else []
    remaining = max(0, total(target) - sum(total(g) for g in got))
    pool = list(got)
    missing = []
    for f in (tree.get(target) or {}).get("from") or []:
        if f in pool:
            pool.remove(f)
            continue
        sub = [g for g in pool if g in _tree_of(f, tree)]
        for g in sub:
            pool.remove(g)
        missing.append({"id": f, "name": name(f), "cost": max(0, total(f) - sum(total(g) for g in sub))})
    gold = int(gold or 0)
    buy = None
    if gold >= remaining and remaining:
        buy = {"id": target, "name": name(target), "cost": remaining, "finish": True}
    else:
        aff = [m for m in missing if m["cost"] <= gold]
        if aff:
            m = max(aff, key=lambda m: m["cost"])
            buy = {**m, "finish": False}
    after = next((i for i in todo if i != target), None)
    return {"target": {"id": target, "name": name(target), "total": total(target)}, "guess": guess,
            "have": [{"id": g, "name": name(g)} for g in got], "missing": missing, "remaining": remaining,
            "gold": gold, "buy": buy, "toGo": max(0, remaining - gold),
            "after": {"id": after, "name": name(after), "total": total(after)} if after else None}


BOOTS = {"steel": 3047, "merc": 3111, "zerk": 3006, "sorc": 3020, "ionian": 3158, "swift": 3009}


def boots_choice(enemies, default=None):
    """Qual bota comprar olhando o time inimigo (antes da partida ou no começo dela).

    enemies: [{"name", "dmg": "AD"/"AP"/None, "marksman": bool, "cc": nº de habilidades básicas que travam}]
    default: id da bota da build mais comum do seu campeão (fica com ela quando o time inimigo é equilibrado).
    """
    if not enemies:
        return None
    ad = [e for e in enemies if e.get("dmg") == "AD"]
    ap = [e for e in enemies if e.get("dmg") == "AP"]
    autos = [e for e in ad if e.get("marksman")]
    cc = sum(int(e.get("cc") or 0) for e in enemies)
    names = lambda lst: ", ".join(e["name"] for e in lst[:3])
    if len(ap) >= 3 or cc >= 5:
        why = (f"{len(ap)} campeões de dano mágico ({names(ap)})" if len(ap) >= 3 else
               f"{cc} habilidades que travam no time inimigo")
        return {"id": BOOTS["merc"], "key": "merc", "why": f"Botas de Mercúrio: {why}. Elas reduzem o dano mágico e o tempo de controle."}
    if len(ad) >= 4 or (len(ad) >= 3 and autos):
        why = f"{len(ad)} campeões de dano físico" + (f", com {names(autos)} batendo com ataques básicos" if autos else "")
        return {"id": BOOTS["steel"], "key": "steel", "why": f"Botas Galvanizadas de Aço: {why}. Elas cortam o dano dos ataques básicos."}
    if default:
        return {"id": default, "key": "build", "why": "Time inimigo equilibrado: fique com a bota da build do seu campeão."}
    return None


def compute(d, build=None, counter=None, tree=None):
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
    drakes = {}  # dragões elementais por time (o Ancião não conta para a alma)
    for e in dragons:
        if str(e.get("DragonType") or "").lower() != "elder":
            k = team_of.get(str(e.get("KillerName") or "").split("#")[0])
            drakes[k] = drakes.get(k, 0) + 1
    elder = any(n >= 4 for n in drakes.values())
    next_d = DRAGON_FIRST if last_d is None else last_d + (ELDER_RESPAWN if elder else DRAGON_RESPAWN)
    last_b = max((e.get("EventTime") or 0 for e in barons), default=None)
    next_b = BARON_FIRST if last_b is None else last_b + BARON_RESPAWN
    drag_count = {"mine": 0, "theirs": 0}
    for e in dragons:
        side = "mine" if team_of.get(str(e.get("KillerName") or "").split("#")[0]) == my_team else "theirs"
        drag_count[side] += 1
    objectives = [
        {"what": "Dragão Ancião" if elder else "Dragão", "in": next_d - t, "at": _fmt(next_d), "up": next_d <= t,
         "detail": f"seu time {drag_count['mine']} × {drag_count['theirs']} inimigo"},
        {"what": "Barão", "in": next_b - t, "at": _fmt(next_b), "up": next_b <= t, "detail": ""},
    ]

    # farm
    sc = me.get("scores") or {}
    cs = sc.get("creepScore") or 0
    mins = max(1.0, t / 60)
    target = CS_TARGET.get(str(me.get("position") or "").upper()) or (None if str(me.get("position") or "").upper() == "UTILITY" else 7.0)
    farm = None
    if target:
        rate = cs / mins
        expected = expected_cs(target, t)
        farm = {"cs": cs, "rate": round(rate, 1), "target": target, "expected": expected,
                "status": "cedo" if t < 180 else "bom" if rate >= target else "baixo" if rate < target - 1.2 else "ok",
                "missing": max(0, expected - cs)}
    lane = None
    if opp:
        so = opp.get("scores") or {}
        lane = {"opp": opp.get("championName"), "cs": cs - (so.get("creepScore") or 0),
                "level": (me.get("level") or 0) - (opp.get("level") or 0),
                "kills": (sc.get("kills") or 0) - (so.get("kills") or 0), "deaths": (sc.get("deaths") or 0) - (so.get("deaths") or 0),
                "gold": value(me) - value(opp), "me": {"k": sc.get("kills", 0), "d": sc.get("deaths", 0), "a": sc.get("assists", 0), "cs": cs, "lvl": me.get("level")},
                "them": {"k": so.get("kills", 0), "d": so.get("deaths", 0), "a": so.get("assists", 0), "cs": so.get("creepScore", 0), "lvl": opp.get("level")}}
        score = lane["cs"] / 15 + lane["level"] * 1.5 + lane["gold"] / 400 + (lane["kills"] - lane["deaths"])
        lane["now"] = "frente" if score >= 1.5 else "atras" if score <= -1.5 else "igual"

    # itens: próximas opções da build (sem os que você já tem) e defesa contra quem está mais forte
    have = {i.get("itemID") for i in me.get("items") or []}
    options = []
    names = (build or {}).get("names") or {}
    for group in ([(build or {}).get("core") or []] + list((build or {}).get("next") or [])):
        for iid in group:
            if iid not in have and iid not in [o["id"] for o in options]:
                options.append({"id": iid, "name": names.get(iid, str(iid)), "why": "da build"})
        if len(options) >= 4:
            break
    build_ids = []
    for group in ([(build or {}).get("core") or []] + list((build or {}).get("next") or [])):
        for iid in group:
            if iid not in build_ids:
                build_ids.append(iid)
    try:
        plan = item_plan([i.get("itemID") for i in me.get("items") or []], build_ids, tree or {},
                         act.get("currentGold"))
    except Exception:
        core.log_swallowed()
        plan = None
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
                "value": value(p), "pos": p.get("position") or "", "me": p is me}
    return {
        "time": _fmt(t), "t": t, "champ": me.get("championName"), "position": me.get("position") or "",
        "gold": {"mine": ally_v, "theirs": enemy_v, "diff": ally_v - enemy_v,
                 "lane": (value(me) - value(opp)) if opp else None, "opp": opp.get("championName") if opp else None},
        "objectives": objectives, "farm": farm, "lane": lane, "options": [{**o, "cost": int(((tree or {}).get(o["id"]) or {}).get("total") or 0)} for o in options[:4]], "defense": defense, "plan": plan,
        "goldNow": int(act.get("currentGold") or 0),
        "allies": [row(p) for p in allies], "enemies": [row(p) for p in enemies],
    }
