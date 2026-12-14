"""
Runa principal para uma partida específica, olhando os dois times (na seleção de campeões).

Parte das páginas que realmente vencem com o campeão (OP.GG) e ajusta pela composição: tanques no time
inimigo, assassinos, alcance do adversário da rota e linha de frente do seu time. A explicação diz o que
melhora e o que piora (ex.: a rota fica mais difícil, mas as lutas em equipe ficam melhores).
"""

CONQ, LETHAL, PTA, FLEET = 8010, 8008, 8005, 8021
ELEC, HARVEST, HAIL = 8112, 8128, 9923
AERY, COMET, PHASE = 8214, 8229, 8230
GRASP, AFTERSHOCK, GUARDIAN = 8437, 8439, 8465
FIRST, SPELLBOOK = 8369, 8360

# o que cada pedra fundamental faz melhor: rota (lane) e lutas em equipe (team), de -2 a +2
PROFILE = {
    CONQ: (1, 2), LETHAL: (0, 2), PTA: (1, 0), FLEET: (1, 0), ELEC: (2, -1), HARVEST: (1, 0), HAIL: (2, -1),
    AERY: (2, -1), COMET: (2, 0), PHASE: (1, 1), GRASP: (2, -1), AFTERSHOCK: (0, 2), GUARDIAN: (0, 2),
    FIRST: (1, -1), SPELLBOOK: (0, 0),
}


def _adjust(k, ctx):
    """Bônus da pedra fundamental para esta composição, com os motivos."""
    pts, why = 0.0, []
    tanks, assassins, burst = ctx["enemy_tanks"], ctx["enemy_assassins"], ctx["enemy_burst"]
    if tanks >= 2:
        if k in (CONQ, LETHAL):
            pts += 3
            why.append(f"o time inimigo tem {tanks} tanques: as lutas vão ser longas, e {ctx['name'](k)} ganha força com o tempo")
        elif k in (GRASP, PTA):
            pts += 1
        elif k in (ELEC, HARVEST, FIRST, HAIL):
            pts -= 2
            why.append(f"o dano de explosão de {ctx['name'](k)} rende pouco contra {tanks} tanques")
    if assassins + burst >= 2:
        if k == PHASE:
            pts += 2
            why.append("o time inimigo tem bastante dano explosivo: o Ímpeto Gradual ajuda a escapar das investidas")
        elif k == AFTERSHOCK and ctx["me_frontline"]:
            pts += 2
            why.append("contra dano explosivo, o Pós-Choque segura você na hora em que eles entram")
    if ctx["opp_ranged"] and not ctx["me_ranged"]:
        if k in (GRASP, FLEET, PHASE):
            pts += 1.5
            why.append(f"o adversário da rota ({ctx['opp']}) tem mais alcance: {ctx['name'](k)} deixa a rota mais tranquila")
    elif ctx["me_ranged"] and ctx["opp"] and not ctx["opp_ranged"]:
        if k in (COMET, AERY, PHASE):
            pts += 1
            why.append(f"você tem mais alcance que {ctx['opp']}: {ctx['name'](k)} pune cada vez que ele chegar perto")
    if ctx["ally_frontline"] <= 1 and ctx["me_frontline"]:
        if k in (AFTERSHOCK, GUARDIAN):
            pts += 2
            why.append("o seu time quase não tem linha de frente: com essa runa você segura as lutas")
    return pts, why


def choose(pages, ctx):
    """A melhor página para esta partida e a explicação.

    pages: páginas do OP.GG (keystone, play, win...). ctx: composição (ver backend.game_runes).
    """
    pages = [p for p in pages or [] if (p.get("keystone") or {}).get("id") and p.get("play")]
    if not pages:
        return None
    top = max(p["play"] for p in pages)
    common = max(pages, key=lambda p: p["play"])

    def base(p):  # vitória suavizada: poucas partidas puxam para 50%
        return (p["win"] + 0.5 * 150) / (p["play"] + 150) * 100
    scored = []
    for p in pages:
        if p["play"] < max(30, 0.05 * top):
            continue
        adj, why = _adjust(p["keystone"]["id"], ctx)
        scored.append((base(p) + adj * 1.2, adj, why, p))
    if not scored:
        return None
    total, adj, why, best = max(scored, key=lambda x: x[0])
    k = best["keystone"]["id"]
    lane, team = PROFILE.get(k, (0, 0))
    trade = None
    if best is not common:
        cl, ct = PROFILE.get(common["keystone"]["id"], (0, 0))
        if lane < cl and team > ct:
            trade = f"A rota pode ficar um pouco mais difícil do que com {common['keystone']['name']}, mas as lutas em equipe ficam melhores."
        elif lane > cl and team < ct:
            trade = f"A rota fica mais forte do que com {common['keystone']['name']}, em troca de um pouco menos nas lutas em equipe."
    if not why:
        why = [f"nada na composição muda a escolha: fica a página que mais vence com {ctx.get('me', 'o campeão')} ({round(best['win'] / best['play'] * 100, 1)}% em {best['play']} partidas)"]
    return {"page": best, "why": why, "trade": trade, "common": best is common,
            "lane": lane, "team": team, "winrate": round(best["win"] / best["play"] * 100, 1)}
