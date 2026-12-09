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


# ---------------------------------------------------------------------------
# Explicação do campeão (sem IA externa: regras sobre os dados oficiais do jogo)

import re as _re

TAG_PT = {"Assassin": "assassino", "Fighter": "lutador", "Mage": "mago", "Marksman": "atirador",
          "Support": "suporte", "Tank": "tanque"}


def _clean(html):
    t = _re.sub(r"<br\s*/?>", "\n", html or "")
    t = _re.sub(r"<[^>]+>", "", t)
    return _re.sub(r"\n{2,}", "\n", t).strip()


def build_details(full):
    """Textos de cada campeão (Data Dragon): título, passiva, habilidades, dicas e notas de dificuldade."""
    out = {}
    for c in full.values():
        try:
            cid = int(c["key"])
        except (KeyError, ValueError):
            continue
        out[cid] = {
            "title": c.get("title") or "", "blurb": c.get("blurb") or "", "lore": _clean(c.get("lore"))[:4000],
            "tags": c.get("tags") or [],
            "skins": [{"num": k.get("num"), "name": k.get("name") or "", "chromas": bool(k.get("chromas"))} for k in c.get("skins") or []],
            "partype": c.get("partype") or "", "info": c.get("info") or {},
            "allytips": c.get("allytips") or [], "enemytips": c.get("enemytips") or [],
            "passive": {"name": (c.get("passive") or {}).get("name") or "",
                        "desc": _clean((c.get("passive") or {}).get("description"))[:500],
                        "img": "passive/" + (((c.get("passive") or {}).get("image") or {}).get("full") or "")},
            "spells": [{"key": "QWER"[i], "name": s.get("name") or "", "desc": _clean(s.get("description"))[:500],
                        "cd": s.get("cooldownBurn") or "", "img": "spell/" + ((s.get("image") or {}).get("full") or "")}
                       for i, s in enumerate((c.get("spells") or [])[:4])],
        }
    return out


# combos conhecidos (os mais usados); os outros saem de uma regra simples pelas habilidades
COMBOS = {
    "Lux": [("Q > AA > E > R > AA > AA > E", "Prenda com o Q, detone a passiva com ataques e feche com a ultimate.")],
    "Ahri": [("E > Q > W > R", "Encanto primeiro: com o alvo parado, o Q e o W acertam inteiros.")],
    "Syndra": [("Q > E > W > R", "Coloque a esfera e empurre com o E para atordoar; a ultimate fica mais forte com mais esferas.")],
    "Zed": [("W > E > Q", "Troca rápida: a sombra repete o E e o Q."), ("R > E > Q > AA > W", "Abate completo com a ultimate.")],
    "Veigar": [("E > Q > W > R", "Jaula primeiro; com o alvo atordoado, o W não erra.")],
    "Brand": [("E > Q > W > R", "O E deixa o alvo em chamas, e o Q atordoa quem está em chamas.")],
    "Xerath": [("E > W > Q", "Atordoe com o E; o centro do W e o Q carregado acertam fácil.")],
    "Morgana": [("Q > W > AA > R", "Prenda com o Q e coloque o W embaixo do alvo preso.")],
    "Malzahar": [("E > W > Q > R", "Aplique o E e o W antes de prender com a ultimate.")],
    "Annie": [("(4 acúmulos) Flash > R > W > Q", "Com o atordoamento pronto, a ultimate atordoa em área.")],
    "Leona": [("E > Q > AA > W > R", "Avance com o E e atordoe com o Q no mesmo instante.")],
    "Thresh": [("Q > Q > E > W", "Puxe, avance e jogue o alvo para o lado do seu time; lanterna para o aliado.")],
    "Blitzcrank": [("Q > E > R", "Puxe, levante com o E e silencie com a ultimate.")],
    "Lee Sin": [("Q > Q > E > R", "Acerte o Q, avance, desacelere com o E e chute com a ultimate.")],
    "Yasuo": [("Q > Q > Q (tornado) > R", "Junte dois Q para o tornado; com o alvo no ar, a ultimate entra.")],
    "Garen": [("Q > E > R", "Silencie com o Q, gire com o E e finalize com a ultimate.")],
    "Darius": [("E > AA > W > Q > R", "Puxe, reinicie o ataque com o W, acumule hemorragia e finalize com a ultimate.")],
    "Katarina": [("Q > E (na adaga) > W > E > R", "Salte nas adagas para causar dano; a ultimate em lutas com vários alvos.")],
    "Caitlyn": [("E > Q", "O E prende ao acertar e libera um tiro na cabeça mais longo.")],
    "Ezreal": [("W > Q", "Marque com o W e detone com o Q; use o E para reposicionar.")],
    "Jinx": [("E > W", "Armadilhas embaixo do alvo e o W para desacelerar.")],
    "Malphite": [("R > E > Q > W", "Entre com a ultimate em área e emende o E com os inimigos no ar.")],
    "Master Yi": [("Q > E > AA > R", "O Q some do mapa e reposiciona; ative E e a ultimate para os ataques.")],
    "Amumu": [("Q > E > R > W", "Puxe com o Q e prenda vários com a ultimate.")],
    "Orianna": [("Q > W", "Mova a bola e acelere/desacelere com o W."), ("E (aliado que avança) > R", "Coloque a bola num aliado que inicia e puxe todos com a ultimate.")],
}


def _auto_combo(prof):
    sp = {s["key"]: s for s in prof.get("spells") or []}
    order = []
    hard = [k for k in "QWE" if k in sp and sp[k].get("hard")]
    slow = [k for k in "QWE" if k in sp and sp[k].get("slow") and k not in hard]
    dash = [k for k in "QWE" if k in sp and sp[k].get("dash") and k not in hard + slow]
    rest = sorted([k for k in "QWE" if k in sp and k not in hard + slow + dash], key=lambda k: sp[k].get("cd") or 99)
    if dash and not prof.get("ranged"):
        order += dash  # corpo a corpo: chega primeiro
    order += hard + slow + [k for k in rest if k not in order]
    order += [k for k in dash if k not in order]
    if "R" in sp and sp["R"].get("hard") and (prof.get("engage") or not prof.get("ranged")):
        order.insert(0, "R")  # ultimate que inicia (ex.: arremesso em área)
    elif "R" in sp:
        order.insert(min(len(order), (len(hard) + len(slow)) or 1), "R") if hard or slow else order.append("R")
    seq, aa = [], False
    for k in order:
        seq.append(k)
        if not prof.get("ranged") and k in hard and not aa:
            seq.append("AA")
            aa = True
    if seq and seq[-1] != "AA":
        seq.append("AA")
    return " > ".join(seq)


def explain(name, alias, prof, det):
    """Texto de explicação a partir do perfil (regras) e das dicas oficiais do jogo."""
    tags = [TAG_PT.get(t, t) for t in (det.get("tags") or prof.get("tags") or [])]
    dmg = {"AP": "dano mágico", "AD": "dano físico", "misto": "dano misto"}.get(prof.get("dmg"), "dano")
    role = f"{name} é {' e '.join(tags) if tags else 'um campeão'} de {dmg}, {'à distância' if prof.get('ranged') else 'corpo a corpo'}."
    strong, weak = [], []
    if prof.get("engage"):
        strong.append("Começa lutas: tem como entrar e prender vários inimigos.")
    if prof.get("pick"):
        strong.append("Pega alvos isolados com controle de longa distância.")
    if prof.get("poke"):
        strong.append("Causa dano de longe antes das lutas (poke).")
    if prof.get("dive"):
        strong.append("Mergulha na linha de trás para eliminar os carregadores.")
    if prof.get("peel"):
        strong.append("Protege os aliados de quem tenta mergulhar neles.")
    if prof.get("carry"):
        strong.append("Fica muito forte com itens: carrega o fim de jogo.")
    if prof.get("split"):
        strong.append("Bom para pressionar sozinho nas rotas laterais.")
    if prof.get("frontline"):
        strong.append("Aguenta dano na linha de frente.")
    if len(prof.get("hard") or []) >= 2:
        strong.append("Tem muito controle de grupo.")
    if not prof.get("dash") and not prof.get("engage"):
        weak.append("Sem avanços ou saltos: depende de posicionamento e do Flash para fugir.")
    if (prof.get("defense") or 5) <= 3 and not prof.get("frontline"):
        weak.append("Frágil: morre rápido se for pego.")
    if not prof.get("hard"):
        weak.append("Sem controle forte (atordoar, prender, arremessar): depende do time para segurar os alvos.")
    if not prof.get("ranged") and not prof.get("frontline"):
        weak.append("Corpo a corpo: precisa chegar perto, e sofre contra quem afasta ou desacelera.")
    if prof.get("ranged") and max((s.get("range") or 0) for s in prof.get("spells") or [{}]) < 650:
        weak.append("Alcance curto para um campeão à distância.")
    info = det.get("info") or {}
    diff = info.get("difficulty")
    combos = [{"seq": a, "why": b, "known": True} for a, b in COMBOS.get(name, [])]
    if not combos and prof.get("spells"):
        combos = [{"seq": _auto_combo(prof), "why": "Ordem sugerida pelas habilidades: controle primeiro, depois o dano, e a ultimate com o alvo preso.", "known": False}]
    return {"name": name, "alias": alias, "title": det.get("title") or "", "role": role, "blurb": det.get("blurb") or "",
            "difficulty": diff, "resource": det.get("partype") or "",
            "passive": det.get("passive"), "spells": det.get("spells") or [
                {"key": s["key"], "name": s["name"], "desc": "", "cd": s.get("cdBurn") or ""} for s in prof.get("spells") or []],
            "strong": strong, "weak": weak, "allyTips": det.get("allytips") or [], "enemyTips": det.get("enemytips") or [],
            "combos": combos}
