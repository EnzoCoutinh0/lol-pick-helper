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
