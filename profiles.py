"""
Perfil de cada campeão (controle de grupo, mobilidade, dano, linha de frente, alcance)
lido dos textos e números do Data Dragon da Riot, e as análises feitas com ele:
  * composição dos dois times (engage, linha de frente, dano AD/AP, controle, condições de vitória);
  * guia de como jogar contra o adversário da rota.

Tudo é calculado antes ou fora da partida, com informação pública do jogo.
"""
import re

HARD_CC = ("atordo", "imobiliz", "puxa todos", "puxa inimigos", "puxando-o", "enraiz", "enraíz", "ao ar", "encant", "provoc", "suprim", "silenci",
           "aterroriz", "amedront", "adormec", "empurr", "para trás", "puxa em sua direção", "se prende e",
           "prende um inimigo", "deslocando inimigos", "prisão", "polimorf", "petrific", "congela", "derruba")
SOFT_CC = ("lentidão", "reduz a velocidade", "reduzindo a velocidade", "reduzindo sua velocidade",
           "redução de velocidade", "roubando velocidade", "reduz a velocidade de movimento")
DASH = ("avança", "salta", "investe", "investida", "se arremessa", "se lança", "teleporta", "teletransporta",
        "pula ", "mergulha", "atravessa o inimigo", "dá uma cambalhota", "troca de posição")
CC_KIND = (("atordo", "atordoa"), ("ao ar", "arremessa ao ar"), ("imobiliz", "imobiliza"), ("enraiz", "enraíza"),
           ("enraíz", "enraíza"), ("encant", "encanta"), ("provoc", "provoca"), ("suprim", "suprime"),
           ("silenci", "silencia"), ("aterroriz", "aterroriza"), ("adormec", "faz dormir"), ("puxa", "puxa"),
           ("prende", "prende"), ("empurr", "empurra"), ("para trás", "empurra"), ("deslocando", "desloca"),
           ("prisão", "prende"))


def _clean(t):
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", str(t or ""))).strip()


def _num(burn, pick=0):
    try:
        vals = [float(x) for x in str(burn).split("/")]
        return vals[min(pick, len(vals) - 1)]
    except ValueError:
        return None


def profile(c):
    """Perfil de um campeão a partir do JSON completo do Data Dragon (championFull)."""
    tags = c.get("tags") or []
    info = c.get("info") or {}
    atk, mag, dfn = info.get("attack", 0), info.get("magic", 0), info.get("defense", 0)
    ranged = (c.get("stats") or {}).get("attackrange", 0) >= 300
    spells = []
    hard, soft, dash = [], [], []
    for key, s in zip("QWER", c.get("spells") or []):
        d = _clean(s.get("description")).lower()
        rng = _num(s.get("rangeBurn"))
        cd = _num(s.get("cooldownBurn"))
        kind = next((lbl for k, lbl in CC_KIND if k in d), None) if any(k in d for k in HARD_CC) else None
        is_dash = any(k in d for k in DASH) and "esfera" not in d.split("avança")[0][-30:]
        sp = {"key": key, "name": s.get("name"), "cd": cd, "cdBurn": s.get("cooldownBurn"),
              "range": rng if rng and rng < 20000 else None, "hard": bool(kind), "cc": kind,
              "slow": any(k in d for k in SOFT_CC), "dash": is_dash}
        spells.append(sp)
        if sp["hard"]:
            hard.append(key)
        if sp["slow"]:
            soft.append(key)
        if sp["dash"]:
            dash.append(key)
    pas = _clean((c.get("passive") or {}).get("description")).lower()
    if any(k in pas for k in HARD_CC):
        hard.append("P")
    dmg = "AP" if mag >= atk + 2 else "AD" if atk >= mag + 2 else ("AD" if "Marksman" in tags else "AP" if "Mage" in tags else "misto")
    frontline = "Tank" in tags or ("Fighter" in tags and dfn >= 6)
    melee_role = not ranged and any(t in tags for t in ("Tank", "Fighter", "Support"))
    engage = melee_role and (len(hard) >= 2 or (hard and dash)) and ("Tank" in tags or dfn >= 5 or "Support" in tags)
    long_hard = [s for s in spells if s["hard"] and s["key"] != "R" and (s["range"] or 0) >= 850]
    poke = ranged and any(s["key"] != "R" and (s["range"] or 0) >= 900 for s in spells) and any(t in tags for t in ("Mage", "Marksman"))
    return {"name": c.get("name"), "id": int(c.get("key", 0)), "tags": tags, "dmg": dmg, "ranged": ranged,
            "frontline": frontline, "engage": bool(engage), "hard": hard, "soft": soft, "dash": dash,
            "pick": bool(long_hard), "poke": bool(poke),
            "dive": "Assassin" in tags and bool(dash),
            "split": "Fighter" in tags and not ranged and atk >= 7 and "Tank" not in tags,
            "carry": "Marksman" in tags,
            "peel": "Support" in tags and "Tank" not in tags and ranged,
            "defense": dfn, "spells": spells}


def build_profiles(full):
    """{id: perfil} para todos os campeões do championFull."""
    out = {}
    for c in (full or {}).values():
        try:
            p = profile(c)
            out[p["id"]] = p
        except (TypeError, ValueError, KeyError):
            continue
    return out


def _names(ps):
    return ", ".join(p["name"] for p in ps[:3])


def team_analysis(ps):
    """Pontos fortes, fraquezas e condições de vitória de um time (lista de perfis)."""
    ps = [p for p in ps if p]
    if not ps:
        return None
    n = len(ps)
    eng = [p for p in ps if p["engage"]]
    front = [p for p in ps if p["frontline"]]
    cc = [p for p in ps if p["hard"]]
    poke = [p for p in ps if p["poke"]]
    pick = [p for p in ps if p["pick"]]
    dive = [p for p in ps if p["dive"]]
    split = [p for p in ps if p["split"]]
    carry = [p for p in ps if p["carry"]]
    peel = [p for p in ps if p["peel"]]
    ad = sum(1 for p in ps if p["dmg"] == "AD") + 0.5 * sum(1 for p in ps if p["dmg"] == "misto")
    ap = n - ad
    wins, weak = [], []
    if eng and front:
        wins.append(f"Lutas 5x5: iniciar perto dos objetivos com {_names(eng)}.")
    if len(poke) >= 2:
        wins.append(f"Poke: desgastar com {_names(poke)} antes de lutar por dragão ou Barão.")
    if len(pick) >= 2 or (pick and dive):
        wins.append(f"Pegar alvos isolados com controle de longa distância ({_names(pick or dive)}).")
    if len(dive) >= 2:
        wins.append(f"Mergulhar nos atiradores e magos inimigos com {_names(dive)}.")
    if split:
        wins.append(f"Pressão numa rota lateral (split push) com {_names(split)}, enquanto o time segura o outro lado.")
    if carry and (peel or front):
        wins.append(f"Proteger {_names(carry)} e levar a partida até o fim de jogo.")
    if not wins:
        wins.append("Jogar pelos objetivos aproveitando vantagens de rota.")
    if n >= 3:
        if not eng:
            weak.append("Falta de engage: o time depende de o inimigo começar a luta.")
        if not front:
            weak.append("Falta de linha de frente: quem causa dano fica exposto.")
        if ad / n >= 0.8:
            weak.append(f"Dano quase todo físico ({round(ad / n * 100)}%): o inimigo resolve com armadura.")
        elif ap / n >= 0.8:
            weak.append(f"Dano quase todo mágico ({round(ap / n * 100)}%): o inimigo resolve com resistência mágica.")
        if len(cc) <= 1:
            weak.append("Pouco controle de grupo: difícil travar alvos nas lutas.")
        if carry and not peel and not front:
            weak.append(f"{_names(carry)} sem proteção: vulnerável a mergulho.")
    return {"n": n, "engage": [p["name"] for p in eng], "frontline": [p["name"] for p in front],
            "cc": [p["name"] for p in cc], "ad": round(ad / n * 100), "ap": round(ap / n * 100),
            "wins": wins[:4], "weak": weak}


def matchup_guide(me, opp):
    """Como jogar contra o adversário da rota: níveis iniciais, trocas, o que respeitar, quando chamar o jungler."""
    if not me or not opp:
        return None
    o, m = opp["name"], me["name"]
    respect = []
    for s in opp["spells"]:
        if s["hard"] or (s["dash"] and s["key"] != "R") or (s["key"] == "R" and (s["hard"] or s["dash"])):
            what = s["cc"] if s["hard"] else "avanço/fuga"
            cd = f"recarga de {str(s['cdBurn']).split('/')[0]}s no nível 1" if s.get("cdBurn") else ""
            respect.append({"key": s["key"], "name": s["name"], "what": what, "cd": cd})
    early = []
    if opp["ranged"] and not me["ranged"]:
        early.append(f"{o} tem mais alcance: nos níveis 1–3, fique atrás da wave e só chegue perto para farmar ou quando ele gastar uma habilidade.")
    elif me["ranged"] and not opp["ranged"]:
        early.append(f"Você tem mais alcance: use os ataques básicos para desgastar {o} quando ele chegar perto da wave para farmar.")
    else:
        early.append("Mesmo tipo de alcance: o nível 2 (primeira wave + 3 tropas da segunda) costuma decidir a primeira troca.")
    if opp["frontline"] and not me["frontline"]:
        early.append(f"{o} aguenta mais dano: prefira trocas curtas em vez de lutas longas.")
    key_cc = [s for s in opp["spells"] if s["hard"] and s["key"] != "R"]
    trade = []
    if key_cc:
        s = key_cc[0]
        trade.append(f"Troque logo depois que {o} usar o {s['key']} ({s['name']}): sem ele, ele não consegue te travar por alguns segundos.")
    dash_s = [s for s in opp["spells"] if s["dash"] and s["key"] != "R"]
    if dash_s:
        trade.append(f"Se ele usar o {dash_s[0]['key']} ({dash_s[0]['name']}) para entrar, ele fica sem fuga: é a hora de revidar.")
    if not trade:
        trade.append(f"{o} não tem controle nem avanço nas habilidades básicas: troque quando ele chegar para farmar.")
    avoid = []
    r = next((s for s in opp["spells"] if s["key"] == "R"), None)
    if r and ("Assassin" in opp["tags"] or r["dash"]):
        avoid.append(f"Depois que {o} chegar ao nível 6, evite ficar com pouca vida perto dele: o R ({r['name']}) permite abates.")
    if opp["dive"] or "Assassin" in opp["tags"]:
        avoid.append("Não fique em lutas longas sem visão: ele pode sumir da rota e voltar pelo lado.")
    if opp["frontline"] and opp["engage"]:
        avoid.append("Cuidado ao avançar sem a wave: ele inicia a luta e segura você para o jungler dele.")
    jungle = []
    if not opp["dash"]:
        jungle.append(f"{o} não tem avanço nem fuga nas habilidades: chame o jungler quando ele avançar na rota.")
    else:
        s = next((x for x in opp["spells"] if x["dash"]), None)
        jungle.append(f"{o} tem fuga ({s['key']}, {s['name']}): chame o jungler depois que ele gastar essa habilidade.")
    mine_cc = [s for s in me["spells"] if s["hard"]]
    if mine_cc:
        jungle.append(f"Seu {mine_cc[0]['key']} ({mine_cc[0]['name']}) {mine_cc[0]['cc']}: guarde para quando o jungler chegar.")
    return {"me": m, "opp": o, "respect": respect[:4], "early": early, "trade": trade, "avoid": avoid, "jungle": jungle}
