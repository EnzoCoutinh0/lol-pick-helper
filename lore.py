"""
Regiões de Runeterra, a região de cada campeão e personagens que não são jogáveis no LoL.

Mapa feito à mão a partir da história oficial. Para campeões que vivem em mais de um lugar,
fica a região mais ligada à história deles.
"""

REGIONS = {
    "demacia": ("Demacia", "Reino orgulhoso e militar que proíbe a magia e caça os magos."),
    "noxus": ("Noxus", "Império expansionista onde a força e a ambição valem mais que a origem."),
    "ionia": ("Ionia", "Terra de magia espiritual e equilíbrio, marcada pela invasão de Noxus."),
    "freljord": ("Freljord", "Terras geladas do norte, divididas entre tribos que disputam o futuro da região."),
    "piltover": ("Piltover", "Cidade do progresso e da hextec, rica e cheia de inventores."),
    "zaun": ("Zaun", "A cidade de baixo, poluída e perigosa, onde a química e a quimtec mandam."),
    "ilhas-das-sombras": ("Ilhas das Sombras", "Ilhas amaldiçoadas pela Ruína, cobertas pela Névoa Negra e por mortos-vivos."),
    "aguas-de-sentina": ("Águas de Sentina", "Cidade portuária sem lei, de piratas, caçadores de monstros e contrabandistas."),
    "shurima": ("Shurima", "Antigo império do deserto que está renascendo com o imperador Azir."),
    "targon": ("Targon", "A montanha dos Aspectos, onde mortais recebem o poder de entidades celestiais."),
    "ixtal": ("Ixtal", "Nação isolada da selva, mestres da magia elemental."),
    "vazio": ("O Vazio", "O nada que existe além da realidade e tenta devorar Runeterra."),
    "bandopolis": ("Bandópolis", "A terra dos yordles, um reino mágico escondido."),
    "runeterra": ("Runeterra", "Campeões sem uma região fixa, que vagam pelo mundo."),
}

_R = {
    "demacia": "Garen Lux Jarvan IV Xin Zhao Galio Fiora Lucian Quinn Shyvana Sona Poppy Vayne Kayle Morgana Sylas Taliyah? Morgana Galio Lux Mel?",
    "noxus": "Darius Draven Katarina Talon Swain LeBlanc Cassiopeia Vladimir Sion Riven Samira Kled Rell Briar Mordekaiser Urgot Ambessa Mel Smolder? Singed? Rumble? Sett?",
    "ionia": "Ahri Akali Irelia Jhin Karma Kennen Lee Sin Master Yi Shen Syndra Varus Wukong Xayah Rakan Yasuo Yone Zed Kayn Lillia Sett Hwei Ivern Soraka? Jax? Kai'Sa? Mohanna? Aurora?",
    "freljord": "Ashe Sejuani Lissandra Braum Tryndamere Ornn Volibear Anivia Trundle Nunu e Willump Gragas Olaf Udyr Gnar Nunu",
    "piltover": "Caitlyn Jayce Vi Ezreal Heimerdinger Camille Orianna Seraphine",
    "zaun": "Jinx Ekko Viktor Warwick Singed Twitch Urgot Dr. Mundo Janna Zac Zeri Renata Glasc Blitzcrank Ziggs",
    "ilhas-das-sombras": "Thresh Viego Kalista Hecarim Karthus Yorick Gwen Vex Maokai Elise? Evelynn?",
    "aguas-de-sentina": "Gangplank Miss Fortune Graves Twisted Fate Pyke Nautilus Illaoi Fizz Tahm Kench Nilah",
    "shurima": "Azir Nasus Renekton Xerath Sivir Amumu Rammus Skarner Taliyah Akshan K'Sante Naafiri Sivir Xerath Nasus",
    "targon": "Leona Diana Pantheon Taric Aurelion Sol Zoe Soraka Aphelios",
    "ixtal": "Qiyana Neeko Nidalee Rengar Zyra Malphite Milio",
    "vazio": "Kassadin Malzahar Kog'Maw Cho'Gath Vel'Koz Kha'Zix Rek'Sai Bel'Veth Kai'Sa",
    "bandopolis": "Teemo Tristana Lulu Veigar Kled Corki Poppy Rumble Vex Yuumi Gnar Norra",
    "runeterra": "Bard Ryze Zilean Aatrox Varus Kindred Brand Jax Evelynn Shaco Fiddlesticks Nocturne Vel'Koz Zilean Smolder Mel",
}

# campeões com nome de mais de uma palavra, na ordem para casar antes dos pedaços
_MULTI = ["Jarvan IV", "Xin Zhao", "Lee Sin", "Master Yi", "Miss Fortune", "Twisted Fate", "Tahm Kench", "Aurelion Sol", "Dr. Mundo",
          "Renata Glasc", "Nunu e Willump", "Kog'Maw", "Cho'Gath", "Vel'Koz", "Kha'Zix", "Rek'Sai", "Bel'Veth", "Kai'Sa", "K'Sante"]

# a primeira região que aparece para o campeão é a principal
_FIX = {"Kayle": "demacia", "Morgana": "demacia", "Kai'Sa": "vazio", "Jax": "runeterra", "Taliyah": "shurima", "Varus": "ionia",
        "Kled": "noxus", "Poppy": "demacia", "Urgot": "zaun", "Gnar": "freljord", "Rumble": "bandopolis", "Vex": "ilhas-das-sombras",
        "Sett": "ionia", "Mel": "noxus", "Soraka": "targon", "Evelynn": "runeterra", "Elise": "ilhas-das-sombras",
        "Singed": "zaun", "Smolder": "runeterra", "Vel'Koz": "vazio", "Aurora": "freljord", "Annie": "noxus", "Alistar": "runeterra",
        "Nami": "runeterra", "Senna": "runeterra", "Yunara": "ionia"}


def _build():
    out = {}
    for reg, txt in _R.items():
        t = txt
        for m in _MULTI:
            if m in t:
                out.setdefault(m, reg)
                t = t.replace(m, " ")
        for w in t.split():
            w = w.strip("?")
            if w:
                out.setdefault(w, reg)
    out.update(_FIX)
    return out


REGION_OF = _build()

# personagens que não são jogáveis no LoL (ou só aparecem em outros jogos e na série), ligados a campeões
NPCS = [
    ("Alune", "Aphelios", "irmã gêmea", "Fala com Aphelios pela magia da lua e cria as armas dele a partir do templo."),
    ("Vander", "Vi", "pai adotivo", "Criou Vi e Jinx em Zaun e acaba se tornando Warwick em Arcane."),
    ("Vander", "Jinx", "pai adotivo", "Criou Vi e Jinx em Zaun e acaba se tornando Warwick em Arcane."),
    ("Silco", "Jinx", "pai adotivo", "Chefão de Zaun que cria Jinx depois que ela se separa de Vi (Arcane)."),
    ("Mylo e Claggor", "Vi", "irmãos de criação", "Amigos de infância de Vi e Powder em Zaun (Arcane)."),
    ("Mihira", "Kayle", "mãe", "Guerreira celestial, mãe das gêmeas Kayle e Morgana."),
    ("Mihira", "Morgana", "mãe", "Guerreira celestial, mãe das gêmeas Kayle e Morgana."),
    ("Jarvan III", "Jarvan IV", "pai", "Rei de Demacia e pai de Jarvan IV."),
    ("Tianna Crownguard", "Lux", "tia", "Comandante da Vanguarda Destemida, tia de Garen e Lux."),
    ("Tianna Crownguard", "Garen", "tia", "Comandante da Vanguarda Destemida, tia de Garen e Lux."),
    ("Isolde", "Viego", "esposa", "A rainha cuja morte fez Viego provocar a Ruína nas Ilhas das Sombras."),
    ("Isolde", "Gwen", "criadora", "Gwen era a boneca feita por Isolde."),
    ("Grandmaster Jayce?", "Jayce", "", ""),
    ("Cassandra Kiramman", "Caitlyn", "mãe", "Conselheira de Piltover e mãe de Caitlyn (Arcane)."),
    ("Lestara Buvelle", "Sona", "mãe adotiva", "Nobre de Demacia que adotou Sona."),
    ("Kusho", "Shen", "pai", "Antigo líder da Ordem Kinkou, pai de Shen e mestre de Zed."),
    ("Kusho", "Zed", "mestre", "Antigo líder da Ordem Kinkou, pai de Shen e mestre de Zed."),
    ("Sarah Fortune", "Miss Fortune", "nome de nascimento", ""),
    ("Hyara", "Ivern", "", ""),
    ("Nami? Tidecaller", "Nami", "", ""),
    ("Diana's Lunari", "Diana", "", ""),
]
NPCS = [n for n in NPCS if n[3] and "?" not in n[0]]


def region_of(name):
    key = REGION_OF.get(name)
    if not key:
        return None
    nm, desc = REGIONS[key]
    return {"key": key, "name": nm, "desc": desc}


def npcs_of(name):
    return [{"name": n, "relation": rel, "text": txt} for n, champ, rel, txt in NPCS if champ == name]
