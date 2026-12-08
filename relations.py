"""
Relações conhecidas entre campeões na história de Runeterra (inclui a série Arcane).

Lista feita à mão com as ligações mais conhecidas. Cada par vale nos dois sentidos.
Tipos: familia, casal, aliados, mentor (o primeiro ensina o segundo), rivais, inimigos.
"""

RELATIONS = [
    # família
    ("Garen", "Lux", "familia", "irmãos, da família Crownguard de Demacia"),
    ("Darius", "Draven", "familia", "irmãos, de Noxus"),
    ("Vi", "Jinx", "familia", "irmãs criadas em Zaun (a história de Arcane)"),
    ("Kayle", "Morgana", "familia", "irmãs gêmeas, filhas de Mihira"),
    ("Yasuo", "Yone", "familia", "irmãos, de Ionia"),
    ("Nasus", "Renekton", "familia", "irmãos, Ascendentes de Shurima"),
    ("Katarina", "Cassiopeia", "familia", "irmãs, da família Du Couteau"),
    ("Talon", "Katarina", "familia", "irmãos de criação: Talon foi acolhido pelos Du Couteau"),
    ("Kai'Sa", "Kassadin", "familia", "filha e pai, separados pelo Vazio"),
    ("Ambessa", "Mel", "familia", "mãe e filha, da família Medarda (Arcane)"),
    ("Ornn", "Volibear", "familia", "irmãos semideuses de Freljord"),
    ("Ornn", "Anivia", "familia", "irmãos semideuses de Freljord"),
    ("Volibear", "Anivia", "familia", "irmãos semideuses de Freljord"),
    ("Warwick", "Vi", "familia", "Vander, o pai adotivo de Vi e Jinx, virou Warwick (Arcane)"),
    ("Warwick", "Jinx", "familia", "Vander, o pai adotivo de Vi e Jinx, virou Warwick (Arcane)"),
    ("Azir", "Sivir", "familia", "Sivir descende do imperador Azir"),
    # casais
    ("Lucian", "Senna", "casal", "casados, Sentinelas da Luz"),
    ("Ashe", "Tryndamere", "casal", "casados, unem as tribos de Freljord"),
    ("Xayah", "Rakan", "casal", "casal de vastaya rebeldes"),
    ("Caitlyn", "Vi", "casal", "parceiras e casal em Arcane"),
    ("Gangplank", "Illaoi", "casal", "ex-amantes em Águas de Sentina"),
    ("Jayce", "Mel", "casal", "relacionamento em Arcane"),
    # mentores
    ("Shen", "Akali", "mentor", "Akali treinou na Ordem Kinkou com Shen"),
    ("Zed", "Kayn", "mentor", "Kayn é o discípulo de Zed na Ordem das Sombras"),
    ("Yasuo", "Taliyah", "mentor", "Yasuo ensinou Taliyah a controlar o poder dela"),
    ("Heimerdinger", "Jayce", "mentor", "Heimerdinger foi mentor de Jayce em Piltover (Arcane)"),
    ("Heimerdinger", "Ekko", "mentor", "trabalham juntos em Arcane"),
    ("Singed", "Warwick", "mentor", "Singed transformou Vander em Warwick (Arcane)"),
    ("Xin Zhao", "Jarvan IV", "aliados", "Xin Zhao é o guarda-costas do príncipe de Demacia"),
    # aliados
    ("Shen", "Kennen", "aliados", "a Ordem Kinkou"),
    ("Jarvan IV", "Shyvana", "aliados", "Shyvana jurou proteger Jarvan IV"),
    ("Jayce", "Viktor", "aliados", "parceiros na criação da hextec que viraram rivais (Arcane)"),
    ("Ekko", "Jinx", "aliados", "amigos de infância que acabaram em lados opostos (Arcane)"),
    ("Ashe", "Braum", "aliados", "Braum apoia Ashe em Freljord"),
    ("Sylas", "Lux", "aliados", "Lux ajudou Sylas a fugir, sem saber do plano dele"),
    ("Viego", "Thresh", "aliados", "Thresh serve o Rei Destruído"),
    # rivais
    ("Shen", "Zed", "rivais", "foram criados juntos e se separaram na invasão de Ionia"),
    ("Rengar", "Kha'Zix", "rivais", "caçador e presa: Kha'Zix arrancou o olho de Rengar"),
    ("Garen", "Katarina", "rivais", "inimigos de guerra com uma atração mútua"),
    ("Leona", "Diana", "rivais", "o Sol e a Lua no Monte Targon"),
    ("Ashe", "Sejuani", "rivais", "disputam o futuro de Freljord"),
    ("Graves", "Twisted Fate", "rivais", "ex-parceiros de golpes"),
    ("Riven", "Yasuo", "rivais", "Yasuo foi acusado do crime que Riven cometeu"),
    ("Riven", "Yone", "rivais", "ligados pela morte do ancião de Ionia"),
    # inimigos
    ("Miss Fortune", "Gangplank", "inimigos", "Gangplank matou os pais de Miss Fortune"),
    ("Azir", "Xerath", "inimigos", "Xerath traiu Azir e destruiu Shurima"),
    ("Renekton", "Xerath", "inimigos", "Renekton ficou preso com Xerath por milênios"),
    ("Vayne", "Evelynn", "inimigos", "Evelynn matou a família de Vayne"),
    ("Lucian", "Thresh", "inimigos", "Thresh aprisionou a alma de Senna"),
    ("Senna", "Thresh", "inimigos", "Thresh aprisionou a alma de Senna"),
    ("Viego", "Kalista", "inimigos", "Kalista foi traída e morta pela corte de Viego"),
    ("Sylas", "Garen", "inimigos", "Sylas lidera a revolta dos magos em Demacia"),
    ("Swain", "LeBlanc", "inimigos", "disputam o controle de Noxus"),
    ("Ashe", "Lissandra", "inimigos", "Lissandra quer o gelo e a escuridão de volta a Freljord"),
    ("Shen", "Jhin", "inimigos", "Shen e Zed capturaram Jhin"),
    ("Zed", "Jhin", "inimigos", "Shen e Zed capturaram Jhin"),
    ("Aatrox", "Pantheon", "inimigos", "inimigos de guerra em Targon"),
    ("Jinx", "Caitlyn", "inimigos", "a xerife e a criminosa de Zaun (Arcane)"),
]

KIND_PT = {"familia": "Família", "casal": "Casal", "mentor": "Mentor e aprendiz", "aliados": "Aliados",
           "rivais": "Rivais", "inimigos": "Inimigos"}


def of(name):
    """Relações de um campeão: [{"name", "kind", "kindLabel", "text"}]."""
    key = name.lower()
    out = []
    for a, b, kind, text in RELATIONS:
        if a.lower() == key:
            out.append({"name": b, "kind": kind, "kindLabel": KIND_PT[kind], "text": text})
        elif b.lower() == key:
            out.append({"name": a, "kind": kind, "kindLabel": KIND_PT[kind], "text": text})
    order = list(KIND_PT)
    out.sort(key=lambda r: order.index(r["kind"]))
    return out
