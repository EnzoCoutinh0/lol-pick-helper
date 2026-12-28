"""
Build para uma partida específica, para campeões que têm caminhos de build bem diferentes.

Exemplo: o Kayn pode virar o Assassino das Sombras (azul, letalidade) ou o Rhaast (vermelho, lutador).
Contra Illaoi, Sion e outros que aguentam muito dano e lutam de perto, o vermelho luta melhor; contra um
time de atiradores e magos frágeis, o azul mata antes de eles reagirem. O mesmo vale para qualquer campeão
com mais de um estilo forte nas builds dos melhores jogadores (lutador ou tanque, AP ou AD, letalidade...).

Usa só o que já se sabe na seleção de campeões (quem está em cada time), nunca o andamento da partida.
Parte das builds que realmente vencem (dados publicados pelo projeto, dos melhores jogadores) e ajusta pela
composição; a explicação diz o que pesou.
"""

DURABLE_STYLES = {"AD", "Tanque", "On-hit"}   # estilos que lutam bem contra quem aguenta dano
BURST_STYLES = {"Letalidade", "AP"}           # estilos que explodem alvos frágeis

# campeões com formas de verdade no jogo: o nome de cada caminho e quais estilos das builds são dele
FORMS = {
    "Kayn": {
        "blue": {"name": "Kayn azul (Assassino das Sombras)", "short": "azul", "styles": ["Letalidade"]},
        "red": {"name": "Kayn vermelho (Rhaast)", "short": "vermelho", "styles": ["AD", "Tanque", "On-hit"]},
    },
}

STYLE_NAME = {"AD": "lutador (dano físico)", "Tanque": "tanque", "On-hit": "ataque (on-hit)", "Letalidade": "letalidade",
              "AP": "dano mágico (AP)", "Crítico": "crítico", "Híbrida": "híbrida", "Suporte": "suporte"}


def _list(names):
    names = list(names)
    if len(names) <= 1:
        return "".join(names)
    return ", ".join(names[:-1]) + " e " + names[-1]


def _kinds(p):
    """(aguenta dano e luta de perto, é frágil) pelo perfil do campeão."""
    tags = set(p.get("tags") or [])
    durable = bool(p.get("frontline")) or ("Fighter" in tags and not p.get("ranged"))
    squishy = not durable and bool(tags & {"Marksman", "Mage", "Assassin"})
    return durable, squishy


def _adjust(style, ctx):
    """Bônus do estilo para esta composição, com os motivos."""
    pts, why = 0.0, []
    durable, squishy = ctx["enemy_durable"], ctx["enemy_squishy"]
    if style in DURABLE_STYLES and len(durable) >= 2:
        pts += 1.5 * (len(durable) - 1)
        why.append(f"{_list(durable)} aguentam muito dano e lutam de perto: a build de {STYLE_NAME[style]} "
                   "aguenta as lutas longas, e uma de explosão não consegue matar")
    elif style in DURABLE_STYLES and len(durable) == 1 and not squishy[2:]:
        pts += 1
        why.append(f"{durable[0]} aguenta muito dano: a build de {STYLE_NAME[style]} luta melhor contra ele")
    if style in BURST_STYLES:
        if len(squishy) >= 3:
            pts += 1.2 * (len(squishy) - 2)
            why.append(f"{_list(squishy)} são frágeis: a build de {STYLE_NAME[style]} mata antes de eles reagirem")
        if len(durable) >= 2:
            pts -= 1.5 * (len(durable) - 1)
            why.append(f"contra {_list(durable)}, a build de {STYLE_NAME[style]} gasta tudo e não derruba ninguém")
    if style == "Tanque":
        if ctx["ally_frontline"] <= 1 and ctx["allies_known"] >= 3:
            pts += 2
            why.append("o seu time quase não tem linha de frente: a build de tanque segura as lutas")
        if ctx["enemy_assassins"] >= 2:
            pts += 1
            why.append("o time inimigo tem bastante assassino: com a build de tanque eles não conseguem te explodir")
    if ctx["allies_known"] >= 3:
        if style == "AP" and ctx["ally_ap"] == 0:
            pts += 2
            why.append("o seu time está só com dano físico: a build AP traz o dano mágico que falta")
        if style in ("AD", "Letalidade", "Crítico", "On-hit") and ctx["ally_ad"] == 0:
            pts += 2
            why.append("o seu time está só com dano mágico: a build de dano físico equilibra")
    return pts, why


def _form_reason(champ, path, ctx):
    """Motivo ligado à mecânica da forma (Kayn: Rhaast vem de bater em corpo a corpo, o azul em quem tem alcance)."""
    if champ != "Kayn":
        return None
    melee, ranged = ctx["enemy_melee"], ctx["enemy_ranged"]
    if path == "red" and len(melee) >= 3:
        return f"o time inimigo tem {len(melee)} corpo a corpo ({_list(melee)}): a forma do Rhaast vem mais rápido"
    if path == "blue" and len(ranged) >= 3:
        return f"o time inimigo tem {len(ranged)} de longo alcance ({_list(ranged)}): o Assassino das Sombras vem mais rápido"
    return None


def context(enemies, allies, prof_of):
    """Composição dos dois times. enemies/allies: nomes; prof_of(nome) -> perfil do campeão ou None."""
    ctx = {"enemy_durable": [], "enemy_squishy": [], "enemy_melee": [], "enemy_ranged": [], "enemy_assassins": 0,
           "ally_frontline": 0, "ally_ap": 0, "ally_ad": 0, "allies_known": 0, "enemies_known": 0}
    for n in enemies:
        p = prof_of(n)
        if not p:
            continue
        ctx["enemies_known"] += 1
        durable, squishy = _kinds(p)
        if durable:
            ctx["enemy_durable"].append(n)
        if squishy:
            ctx["enemy_squishy"].append(n)
        ctx["enemy_ranged" if p.get("ranged") else "enemy_melee"].append(n)
        ctx["enemy_assassins"] += 1 if "Assassin" in (p.get("tags") or []) else 0
    for n in allies:
        p = prof_of(n)
        if not p:
            continue
        ctx["allies_known"] += 1
        ctx["ally_frontline"] += 1 if p.get("frontline") else 0
        ctx["ally_ap"] += 1 if p.get("dmg") == "AP" else 0
        ctx["ally_ad"] += 1 if p.get("dmg") == "AD" else 0
    return ctx


def choose(champ, builds, ctx):
    """A build para esta partida e a explicação, ou None quando o campeão não tem caminhos diferentes.

    builds: estilos do campeão na rota (style, games, win, share, main, items...), dos dados do projeto.
    ctx: composição (ver context).
    """
    builds = [b for b in builds or [] if b.get("style") and b.get("games", 0) >= 8 and b.get("items")]
    forms = FORMS.get(champ)
    if forms:
        # uma opção por forma: a build mais jogada de cada uma
        opts = []
        for key, f in forms.items():
            mine = [b for b in builds if b["style"] in f["styles"]]
            if mine:
                opts.append((key, f, max(mine, key=lambda b: b["games"])))
    else:
        opts = [(b["style"], None, b) for b in builds]
    if len(opts) < 2:
        return None

    def base(b):
        # vitória suavizada (poucas partidas puxam para 50%), pela metade: quem joga a build fora do comum já
        # escolhe as partidas em que ela vale, então a diferença crua exagera. Um empurrão para a mais jogada.
        wr = (b["win"] * b["games"] + 0.5 * 100) / (b["games"] + 100) * 100
        return 50 + (wr - 50) / 2 + (0.5 if b.get("main") else 0)
    scored = []
    for key, f, b in opts:
        adj, why = _adjust(b["style"], ctx)
        extra = _form_reason(champ, key, ctx)
        if extra:
            adj += 1.5
            why = [extra] + why
        scored.append({"key": key, "form": f, "build": b, "adj": adj, "why": why, "total": base(b) + 1.5 * adj})
    scored.sort(key=lambda s: -s["total"])
    best, other = scored[0], scored[1]
    label = lambda s: s["form"]["name"] if s["form"] else f"{champ} {STYLE_NAME.get(s['key'], s['key'])}"
    common = max(scored, key=lambda s: s["build"]["games"])
    why = [w for w in best["why"] if not w.startswith("contra ")]
    if not why:
        b = best["build"]
        why = [f"nada na composição muda a escolha: fica a build que mais vence ({round(b['win'] * 100, 1)}% em {b['games']} partidas)"]
    # quando a outra opção perderia por causa dos inimigos, diz por quê (ex.: o azul não mata a Illaoi)
    against = next((w for w in other["why"] if w.startswith("contra ")), None)
    return {"key": best["key"], "label": label(best), "style": best["build"]["style"], "build": best["build"],
            "why": why, "changed": best is not common,
            "other": {"key": other["key"], "label": label(other), "style": other["build"]["style"], "build": other["build"],
                      "why": against},
            "enemies": ctx["enemies_known"]}


# ---- itens para o time inimigo ---------------------------------------------------------------------------
# Vale para qualquer campeão: mantém os itens principais (o que faz o campeão funcionar) e troca os itens
# seguintes pelo que o time inimigo pede (corte de cura, resistência mágica, armadura, penetração...).

# quem se cura muito: um destes já pede corte de cura; os da segunda lista contam meio
HEALERS = set("""Soraka Yuumi Aatrox Vladimir DrMundo Sylas Warwick Swain Briar Illaoi Fiddlesticks Sona Nami Seraphine
    Olaf Volibear Trundle Gwen Zac Maokai Renekton Taric Milio Nasus Hecarim Udyr""".split())
HEALERS_MINOR = set("""Senna Samira Yone Yasuo Kayn Irelia Riven Darius Fiora Belveth Viego Lillia Kled Sett Kindred
    Ekko Akshan Rakan Janna Lulu Karma Renata Ambessa Naafiri""".split())

# itens de reserva por classe, quando nenhum dos mais comprados com o campeão resolve
NEED_ITEMS = {
    "antiheal": {"Marksman": [3033], "Fighter": [6609, 3033], "Assassin": [6609], "Mage": [3165], "Tank": [3075],
                 "Support": [3165, 3075]},
    "mr": {"Marksman": [3139, 3156], "Fighter": [3156, 3065, 3091], "Tank": [4401, 2504, 3065], "Mage": [3102],
           "Assassin": [3156, 3814], "Support": [3222, 3190]},
    "armor": {"Marksman": [3026, 6333], "Fighter": [6333, 3143, 3053], "Tank": [3143, 3110, 3075], "Mage": [3157],
              "Assassin": [3026, 6333], "Support": [3109]},
    "shred": {"Marksman": [3036, 3153], "Fighter": [3071, 3036], "Assassin": [6694, 3036], "Mage": [3135, 6653]},
    "antiburst": {"Marksman": [3026, 3156], "Fighter": [3053, 6333, 3156], "Assassin": [3814, 3026], "Mage": [3157, 3102],
                  "Support": [3190]},
}
ANTIBURST = {3026, 3156, 3053, 6333, 3814, 3157, 3102, 3190, 6673}
STYLE_CLASS = {"AD": "Fighter", "Tanque": "Tank", "Letalidade": "Assassin", "AP": "Mage", "Crítico": "Marksman",
               "On-hit": "Marksman", "Suporte": "Support"}


def _key(n):
    return "".join(ch for ch in str(n or "") if ch.isalnum())


def needs(enemies, prof_of, me):
    """O que o time inimigo pede de itens: [(necessidade, peso, motivo)], do mais importante para o menos.

    me: {"cls": classe, "squishy": bool}."""
    out = []
    known = [(n, prof_of(n)) for n in enemies]
    known = [(n, p) for n, p in known if p]
    heal = [n for n, _p in known if _key(n) in HEALERS]
    heal_minor = [n for n, _p in known if _key(n) in HEALERS_MINOR]
    if heal or len(heal_minor) >= 2:
        who = heal + heal_minor
        out.append(("antiheal", 3 + len(heal), f"{_list(who[:3])} se curam muito: o corte de cura tira boa parte da vida que eles recuperam"))
    ap = [n for n, p in known if p.get("dmg") == "AP"]
    ad = [n for n, p in known if p.get("dmg") == "AD"]
    if len(ap) >= 3:
        out.append(("mr", len(ap), f"{len(ap)} inimigos dão dano mágico ({_list(ap)}): resistência mágica rende mais que qualquer outro item"))
    if len(ad) >= 4:
        out.append(("armor", len(ad) - 1, f"{len(ad)} inimigos dão dano físico ({_list(ad)}): armadura rende mais que qualquer outro item"))
    durable = [n for n, p in known if _kinds(p)[0]]
    if len(durable) >= 2 and me["cls"] in NEED_ITEMS["shred"]:
        out.append(("shred", len(durable), f"{_list(durable)} aguentam muito dano: com penetração você derruba a linha de frente"))
    assassins = [n for n, p in known if "Assassin" in (p.get("tags") or [])]
    if len(assassins) >= 2 and me["squishy"]:
        out.append(("antiburst", len(assassins), f"{_list(assassins)} vão tentar te explodir: esse item segura você na hora em que eles entram"))
    out.sort(key=lambda x: -x[1])
    return out


def item_class(tags, dmg, style=None):
    """Classe usada para escolher itens: a do estilo da build, senão a do campeão, sempre no tipo de dano dele.

    Akali, Evelynn, Katarina, Diana e Ekko são assassinos de dano mágico: os itens são de mago, nunca os de
    assassino (letalidade), que davam uma build de Akali AD."""
    if style in STYLE_CLASS:
        return STYLE_CLASS[style]
    tags = list(tags or [])
    cls = next((t for t in tags if t in NEED_ITEMS["mr"]), "Fighter")
    if dmg == "AP" and cls in ("Assassin", "Fighter", "Marksman"):
        return "Mage"
    if dmg == "AD" and cls == "Mage":
        return next((t for t in tags if t in ("Assassin", "Fighter", "Marksman")), "Fighter")
    return cls


CLASS_DMG = {"Marksman": "AD", "Fighter": "AD", "Assassin": "AD", "Mage": "AP"}


def _fits(it, cls):
    """O item serve para a classe (não dá AP para quem bate com ataque e vice-versa)?"""
    s = (it or {}).get("stats") or {}
    if not s:
        return True
    dmg = CLASS_DMG.get(cls)
    if dmg == "AD" and s.get("ap") and not s.get("ad"):
        return False
    if dmg == "AP" and (s.get("ad") or s.get("crit") or s.get("lethality")) and not s.get("ap"):
        return False
    return True


def _solves(need, i, it):
    it = it or {}
    s = it.get("stats") or {}
    if need == "antiheal":
        return "ferida" in (it.get("text") or "").lower()
    if need == "mr":
        return bool(s.get("mr"))
    if need == "armor":
        return bool(s.get("armor"))
    if need == "shred":
        return bool(s.get("armorpen") or s.get("magicpen"))
    if need == "antiburst":
        return i in ANTIBURST
    return False


def adapt_items(core_ids, options, need_list, cls, db, max_swaps=2, size=6):
    """Caminho de itens para esta partida: os itens principais e, depois deles, os que o time inimigo pede.

    core_ids: itens principais (os 3 primeiros ficam). options: os itens seguintes mais comprados com o campeão.
    db: {id: {"name", "stats", "text", "tags"}} (pode faltar: então só valem os itens de reserva conhecidos).
    Devolve [{"id", "swap": motivo ou None}]."""
    def ok(i):
        it = db.get(i)
        return (not db or it is not None) and "Boots" not in ((it or {}).get("tags") or []) and _fits(it, cls)
    # os itens principais vêm das builds que vencem com o campeão: ficam sempre (só confere que existem)
    path = [{"id": i, "swap": None} for i in core_ids[:3] if not db or i in db]
    have = {p["id"] for p in path}
    swaps = 0
    for need, _w, why in need_list:
        if swaps >= max_swaps or len(path) >= size:
            break
        if any(_solves(need, p["id"], db.get(p["id"])) for p in path):
            continue  # um item principal já resolve
        pool = [i for i in options if i not in have and ok(i) and _solves(need, i, db.get(i))]
        pool += [i for i in NEED_ITEMS[need].get(cls, []) if i not in have and i not in pool and ok(i)
                 and (not db or _solves(need, i, db.get(i)) or need == "antiburst")]
        if pool:
            path.append({"id": pool[0], "swap": why})
            have.add(pool[0])
            swaps += 1
    for i in options:
        if len(path) >= size:
            break
        if i not in have and ok(i):
            path.append({"id": i, "swap": None})
            have.add(i)
    return path
