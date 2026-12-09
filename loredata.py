"""
Espécie e idade estimada de cada campeão, segundo a história oficial de Runeterra.
A Riot raramente dá idades exatas: os números são estimativas a partir dos contos e da série Arcane.
"""

SPECIES = {
    "humano": ("Humano", "Pessoas comuns de Runeterra. Muitos têm treino, tecnologia ou magia, mas são mortais."),
    "mago": ("Humano mago", "Humanos que nasceram com magia. Em lugares como Demacia, são perseguidos por isso."),
    "iceborn": ("Humano Gelonato", "Humanos de Freljord que nascem imunes ao Gelo Verdadeiro e podem usá-lo."),
    "vastaya": ("Vastaya", "Povo mágico meio humano e meio animal, ligado aos espíritos de Ionia e de outras terras."),
    "yordle": ("Yordle", "Seres pequenos e mágicos de Bandópolis, que se disfarçam de pequenos animais ou crianças no mundo dos humanos."),
    "darkin": ("Darkin", "Antigos Ascendentes de Shurima corrompidos pela guerra e presos em armas. São quase imortais."),
    "ascendente": ("Ascendente", "Mortais de Shurima transformados pelo Disco Solar em seres quase divinos."),
    "aspecto": ("Aspecto (hospedeiro celestial)", "Mortais de Targon que recebem o poder de uma entidade das estrelas, como o Sol, a Lua ou a Guerra."),
    "celestial": ("Ser celestial", "Entidades das estrelas, mais antigas que o próprio mundo. É o mais próximo de um deus em Runeterra."),
    "semideus": ("Semideus", "Espíritos antigos de Freljord e de outras terras, adorados como deuses pelos mortais."),
    "espirito": ("Espírito", "Seres do Reino Espiritual ou da natureza, sem um corpo mortal comum."),
    "vazio": ("Criatura do Vazio", "Seres do nada que existe além da realidade, que querem devorar Runeterra."),
    "morto-vivo": ("Morto-vivo", "Almas presas à Névoa Negra das Ilhas das Sombras desde a Ruína."),
    "constructo": ("Constructo", "Máquinas ou corpos criados por magia ou tecnologia, com consciência própria."),
    "dragao": ("Dragão ou meio-dragão", "Dragões e seres com sangue de dragão, raros e muito poderosos."),
    "demonio": ("Demônio", "Seres que se alimentam de emoções humanas, como medo, desejo ou dor."),
    "monstro": ("Criatura", "Feras e monstros de Runeterra com inteligência própria."),
    "quimico": ("Humano transformado", "Humanos modificados por química, quimtec ou experiências, quase sempre em Zaun."),
}

# campeão -> (espécie, idade estimada)
CHAMPS = {
    "Aatrox": ("darkin", "milênios"), "Ahri": ("vastaya", "jovem para uma vastaya, idade desconhecida"),
    "Akali": ("humano", "cerca de 20 anos"), "Akshan": ("humano", "cerca de 25 anos"), "Alistar": ("monstro", "adulto (minotauro)"),
    "Ambessa": ("humano", "cerca de 50 anos"), "Amumu": ("morto-vivo", "milênios (múmia de Shurima)"), "Anivia": ("semideus", "eterna (renasce do ovo)"),
    "Annie": ("mago", "cerca de 8 anos, mas existe há séculos"), "Aphelios": ("humano", "cerca de 20 anos"), "Ashe": ("iceborn", "cerca de 25 anos"),
    "Aurelion Sol": ("celestial", "mais antigo que o mundo"), "Aurora": ("vastaya", "jovem, idade desconhecida"), "Azir": ("ascendente", "milênios"),
    "Bard": ("celestial", "eterno"), "Bel'Veth": ("vazio", "recente (nasceu do Vazio)"), "Blitzcrank": ("constructo", "algumas décadas"),
    "Brand": ("humano", "milênios (o corpo é de Kegan Rodhe, o espírito é mais antigo)"), "Braum": ("humano", "lendário, idade desconhecida"),
    "Briar": ("humano", "jovem, criada em laboratório"), "Caitlyn": ("humano", "cerca de 23 anos (Arcane)"), "Camille": ("quimico", "cerca de 70 anos, aparenta 30"),
    "Cassiopeia": ("quimico", "cerca de 25 anos"), "Cho'Gath": ("vazio", "antigo"), "Corki": ("yordle", "idade desconhecida"),
    "Darius": ("humano", "cerca de 40 anos"), "Diana": ("aspecto", "cerca de 25 anos"), "Dr. Mundo": ("quimico", "adulto"),
    "Draven": ("humano", "cerca de 35 anos"), "Ekko": ("humano", "cerca de 19 anos (Arcane)"), "Elise": ("demonio", "mais de 100 anos, aparenta 30"),
    "Evelynn": ("demonio", "milênios"), "Ezreal": ("humano", "cerca de 20 anos"), "Fiddlesticks": ("demonio", "milênios"),
    "Fiora": ("humano", "cerca de 25 anos"), "Fizz": ("vastaya", "séculos"), "Galio": ("constructo", "séculos (colosso de petricita)"),
    "Gangplank": ("humano", "cerca de 45 anos"), "Garen": ("humano", "cerca de 30 anos"), "Gnar": ("yordle", "milhares de anos (ficou congelado)"),
    "Gragas": ("humano", "adulto"), "Graves": ("humano", "cerca de 40 anos"), "Gwen": ("constructo", "boneca criada há mais de mil anos"),
    "Hecarim": ("morto-vivo", "mais de mil anos"), "Heimerdinger": ("yordle", "mais de 300 anos"), "Hwei": ("humano", "cerca de 25 anos"),
    "Illaoi": ("humano", "cerca de 45 anos"), "Irelia": ("humano", "cerca de 25 anos"), "Ivern": ("espirito", "milênios (já foi humano)"),
    "Janna": ("espirito", "eterna"), "Jarvan IV": ("humano", "cerca de 30 anos"), "Jax": ("humano", "séculos (último guerreiro de Icathia)"),
    "Jayce": ("humano", "cerca de 30 anos (Arcane)"), "Jhin": ("humano", "cerca de 40 anos"), "Jinx": ("humano", "cerca de 18 anos (Arcane)"),
    "K'Sante": ("humano", "cerca de 30 anos"), "Kai'Sa": ("vazio", "cerca de 20 anos (humana fundida ao Vazio)"), "Kalista": ("morto-vivo", "mais de mil anos"),
    "Karma": ("humano", "jovem, mas carrega almas de vidas passadas"), "Karthus": ("morto-vivo", "séculos"), "Kassadin": ("vazio", "cerca de 50 anos"),
    "Katarina": ("humano", "cerca de 22 anos"), "Kayle": ("aspecto", "mais de mil anos"), "Kayn": ("humano", "cerca de 20 anos (com o darkin Rhaast)"),
    "Kennen": ("yordle", "idade desconhecida"), "Kha'Zix": ("vazio", "antigo"), "Kindred": ("espirito", "eterno (a morte)"),
    "Kled": ("yordle", "idade desconhecida"), "Kog'Maw": ("vazio", "antigo"), "LeBlanc": ("mago", "séculos"),
    "Lee Sin": ("humano", "cerca de 30 anos"), "Leona": ("aspecto", "cerca de 25 anos"), "Lillia": ("espirito", "jovem espírito"),
    "Lissandra": ("iceborn", "milênios"), "Lucian": ("humano", "cerca de 30 anos"), "Lulu": ("yordle", "idade desconhecida"),
    "Lux": ("mago", "cerca de 20 anos"), "Malphite": ("constructo", "antigo (monólito vivo)"), "Malzahar": ("vazio", "décadas (humano tomado pelo Vazio)"),
    "Maokai": ("espirito", "séculos"), "Master Yi": ("humano", "cerca de 45 anos"), "Mel": ("mago", "cerca de 30 anos (Arcane)"),
    "Milio": ("humano", "cerca de 12 anos"), "Miss Fortune": ("humano", "cerca de 25 anos"), "Mordekaiser": ("morto-vivo", "milênios"),
    "Morgana": ("aspecto", "mais de mil anos"), "Naafiri": ("darkin", "milênios"), "Nami": ("vastaya", "jovem (Marai)"),
    "Nasus": ("ascendente", "milênios"), "Nautilus": ("morto-vivo", "séculos"), "Neeko": ("vastaya", "jovem"),
    "Nidalee": ("humano", "cerca de 25 anos"), "Nilah": ("humano", "cerca de 25 anos"), "Nocturne": ("demonio", "antigo"),
    "Nunu e Willump": ("humano", "Nunu tem cerca de 10 anos; Willump é um yeti"), "Olaf": ("humano", "cerca de 50 anos"), "Orianna": ("constructo", "alguns anos (corpo mecânico)"),
    "Ornn": ("semideus", "eterno"), "Pantheon": ("humano", "cerca de 35 anos (já foi o Aspecto da Guerra)"), "Poppy": ("yordle", "idade desconhecida"),
    "Pyke": ("morto-vivo", "morreu jovem, há anos"), "Qiyana": ("humano", "cerca de 20 anos"), "Quinn": ("humano", "cerca de 25 anos"),
    "Rakan": ("vastaya", "jovem"), "Rammus": ("monstro", "antigo (tatu misterioso)"), "Rek'Sai": ("vazio", "antiga"),
    "Rell": ("mago", "cerca de 20 anos"), "Renata Glasc": ("humano", "cerca de 30 anos"), "Renekton": ("ascendente", "milênios"),
    "Rengar": ("vastaya", "adulto"), "Riven": ("humano", "cerca de 25 anos"), "Rumble": ("yordle", "idade desconhecida"),
    "Ryze": ("mago", "mais de 10 mil anos"), "Samira": ("humano", "cerca de 25 anos"), "Sejuani": ("humano", "cerca de 25 anos"),
    "Senna": ("humano", "cerca de 30 anos (voltou da Névoa Negra)"), "Seraphine": ("humano", "cerca de 18 anos"), "Sett": ("vastaya", "cerca de 25 anos (meio vastaya)"),
    "Shaco": ("demonio", "antigo"), "Shen": ("humano", "cerca de 30 anos"), "Shyvana": ("dragao", "cerca de 25 anos (meio dragão)"),
    "Singed": ("humano", "idoso"), "Sion": ("morto-vivo", "séculos (reanimado por Noxus)"), "Sivir": ("humano", "cerca de 30 anos"),
    "Skarner": ("monstro", "milênios (brackern)"), "Smolder": ("dragao", "filhote de dragão"), "Sona": ("mago", "cerca de 25 anos"),
    "Soraka": ("celestial", "eterna (ser das estrelas)"), "Swain": ("humano", "cerca de 45 anos"), "Sylas": ("mago", "cerca de 35 anos"),
    "Syndra": ("mago", "cerca de 30 anos (parou de envelhecer por décadas)"), "Tahm Kench": ("demonio", "antigo"), "Taliyah": ("mago", "cerca de 20 anos"),
    "Talon": ("humano", "cerca de 25 anos"), "Taric": ("aspecto", "cerca de 40 anos"), "Teemo": ("yordle", "idade desconhecida"),
    "Thresh": ("morto-vivo", "mais de mil anos"), "Tristana": ("yordle", "idade desconhecida"), "Trundle": ("monstro", "adulto (trol do gelo)"),
    "Tryndamere": ("humano", "cerca de 35 anos"), "Twisted Fate": ("mago", "cerca de 40 anos"), "Twitch": ("quimico", "adulto (rato de Zaun)"),
    "Udyr": ("humano", "cerca de 35 anos"), "Urgot": ("quimico", "adulto"), "Varus": ("darkin", "milênios (com dois corpos mortais)"),
    "Vayne": ("humano", "cerca de 25 anos"), "Veigar": ("yordle", "idade desconhecida"), "Vel'Koz": ("vazio", "antigo"),
    "Vex": ("yordle", "jovem"), "Vi": ("humano", "cerca de 23 anos (Arcane)"), "Viego": ("morto-vivo", "mais de mil anos"),
    "Viktor": ("quimico", "cerca de 30 anos (Arcane)"), "Vladimir": ("mago", "séculos"), "Volibear": ("semideus", "eterno"),
    "Warwick": ("quimico", "adulto (Vander transformado, em Arcane)"), "Wukong": ("vastaya", "adulto"), "Xayah": ("vastaya", "jovem"),
    "Xerath": ("ascendente", "milênios"), "Xin Zhao": ("humano", "cerca de 45 anos"), "Yasuo": ("humano", "cerca de 30 anos"),
    "Yone": ("espirito", "morreu com cerca de 30 anos e voltou do Reino Espiritual"), "Yorick": ("morto-vivo", "mais de mil anos"), "Yuumi": ("yordle", "jovem (gata mágica)"),
    "Yunara": ("humano", "jovem"), "Zac": ("quimico", "alguns anos (criado em laboratório)"), "Zed": ("humano", "cerca de 30 anos"),
    "Zeri": ("humano", "cerca de 18 anos"), "Ziggs": ("yordle", "idade desconhecida"), "Zilean": ("mago", "milênios"),
    "Zoe": ("aspecto", "milênios, mas age como criança"), "Zyra": ("espirito", "jovem (planta viva)"),
}


def of(name):
    hit = CHAMPS.get(name)
    if not hit:
        return None
    key, age = hit
    sp, desc = SPECIES[key]
    return {"species": sp, "speciesKey": key, "speciesDesc": desc, "age": age}
