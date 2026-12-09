"""
Profissionais e criadores de conteúdo ligados a cada campeão, com uma mini descrição de cada um.
Listas montadas a partir das indicações do Enzo e de registros públicos do cenário competitivo.
"""

BIOS = {
    # internacionais
    "Faker": "Meio da T1 (Coreia) desde 2013. Maior vencedor da história, com vários títulos mundiais.",
    "Keria": "Suporte da T1 (Coreia), campeão mundial e famoso por escolhas criativas.",
    "Chovy": "Meio da Gen.G (Coreia), conhecido pelo farm perfeito e pela fase de rotas.",
    "Knight": "Meio da BLG e da TES (China), um dos melhores meios da LPL.",
    "ShowMaker": "Meio da DWG KIA (Coreia), campeão mundial em 2020.",
    "Canyon": "Caçador da DWG KIA e da Gen.G (Coreia), campeão mundial em 2020.",
    "Oner": "Caçador da T1 (Coreia), campeão mundial.",
    "TheShy": "Topo da Invictus Gaming (China), campeão mundial em 2018.",
    "Zeus": "Topo da T1 e da HLE (Coreia), campeão mundial.",
    "Bin": "Topo da BLG (China), famoso pela mecânica e pelos duelos.",
    "Kiin": "Topo da Gen.G e da Afreeca (Coreia), muito sólido em campeões de duelo.",
    "Kingen": "Topo da DRX (Coreia), campeão mundial em 2022.",
    "Ruler": "Atirador da Samsung, da JDG e da Gen.G, campeão mundial em 2017.",
    "Viper": "Atirador da EDG e da HLE, campeão mundial em 2021.",
    "Gumayusi": "Atirador da T1 (Coreia), campeão mundial.",
    "Deft": "Atirador da DRX (Coreia), campeão mundial em 2022.",
    "Peyz": "Atirador da Gen.G (Coreia), da nova geração da LCK.",
    "Uzi": "Atirador da RNG (China), um dos maiores atiradores da história.",
    "JackeyLove": "Atirador da IG e da TES (China), campeão mundial em 2018.",
    "Rekkles": "Atirador da Fnatic (Europa), um dos maiores da história europeia.",
    "Hans Sama": "Atirador da Rogue, da G2 e da Team Liquid (Europa e América do Norte).",
    "Bang": "Atirador da SKT (Coreia), bicampeão mundial em 2015 e 2016.",
    "Imp": "Atirador da Samsung White (Coreia), campeão mundial em 2014.",
    "Doinb": "Meio da FPX (China), campeão mundial em 2019, famoso por campeões fora do comum no meio.",
    "Rookie": "Meio da Invictus Gaming (China), campeão mundial em 2018.",
    "Crown": "Meio da Samsung Galaxy (Coreia), campeão mundial em 2017.",
    "Scout": "Meio da EDG (China), campeão mundial em 2021.",
    "Jensen": "Meio da Cloud9 e da Team Liquid (América do Norte).",
    "Caps": "Meio da G2 (Europa), vários títulos europeus e finais mundiais.",
    "Froggen": "Meio histórico da Europa (CLG.EU e Alliance), famoso pela Anivia.",
    "Bjergsen": "Meio da TSM e da Team Liquid (América do Norte), vários títulos da LCS.",
    "xPeke": "Meio da Fnatic (Europa), campeão mundial na primeira temporada.",
    "Westdoor": "Meio da ahq (Taiwan), conhecido pelo Fizz.",
    "BeryL": "Suporte da DRX e da DWG KIA (Coreia), bicampeão mundial.",
    "Ming": "Suporte da RNG (China), campeão do MSI.",
    "Meiko": "Suporte da EDG (China), campeão mundial em 2021.",
    "CoreJJ": "Suporte da Samsung e da Team Liquid, campeão mundial em 2017.",
    "Lehends": "Suporte da Gen.G e da Griffin (Coreia), conhecido por escolhas incomuns.",
    "Hylissang": "Suporte da Fnatic (Europa), estilo agressivo e iniciações arriscadas.",
    "Wolf": "Suporte da SKT (Coreia), bicampeão mundial.",
    "Missing": "Suporte da JDG (China), campeão da LPL.",
    "MadLife": "Suporte histórico da CJ Entus (Coreia), lenda dos puxões de Blitzcrank e Thresh.",
    "Peanut": "Caçador da SKT, da Gen.G e da HLE (Coreia).",
    "Kanavi": "Caçador da JDG (China), campeão da LPL e do MSI.",
    "Clearlove": "Caçador histórico da EDG (China), vários títulos na LPL.",
    "Bengi": "Caçador da SKT (Coreia), tricampeão mundial.",
    "Ambition": "Ex-meio e caçador da Samsung Galaxy, campeão mundial em 2017.",
    "Inspired": "Caçador da Rogue e da FlyQuest (Europa e América do Norte).",
    "InSec": "Caçador da KT (Coreia), criador do famoso 'insec' de Lee Sin.",
    "Meteos": "Caçador da Cloud9 (América do Norte), vários títulos da LCS.",
    "Malrang": "Caçador da Rogue e da Gen.G.",
    "Levi": "Caçador da GAM (Vietnã), o jogador mais famoso do Vietnã.",
    "Selfmade": "Caçador da Fnatic (Europa), conhecido pela Evelynn.",
    "Reignover": "Caçador da Fnatic e da Immortals.",
    "Xmithie": "Caçador da CLG e da Team Liquid (América do Norte).",
    "Wei": "Caçador da RNG (China), campeão do MSI.",
    "Pyosik": "Caçador da DRX (Coreia), campeão mundial em 2022.",
    "Kikis": "Caçador e topo europeu, conhecido por escolhas inesperadas.",
    "Shanji": "Caçador da LPL conhecido pelo Udyr.",
    "Impact": "Topo da SKT e da Team Liquid, campeão mundial em 2013.",
    "Letme": "Topo da RNG (China), referência em tanques.",
    "369": "Topo da JDG e da TES (China), campeão da LPL.",
    "Wunder": "Topo da G2 e da Fnatic (Europa).",
    "Khan": "Topo da Longzhu e da SKT (Coreia).",
    "Smeb": "Topo da ROX Tigers e da KT (Coreia).",
    "Nuguri": "Topo da DWG KIA (Coreia), campeão mundial em 2020.",
    "MaRin": "Topo da SKT (Coreia), campeão e MVP do Mundial de 2015.",
    "CuVee": "Topo da Samsung Galaxy (Coreia), campeão mundial em 2017.",
    "Looper": "Topo da Samsung White (Coreia), campeão mundial em 2014.",
    "Adam": "Topo europeu da BDS e da Fnatic, famoso pelo Garen.",
    "Bwipo": "Topo e caçador da Fnatic e da Team Liquid.",
    "Tabe": "Suporte chinês que popularizou a Annie suporte no Mundial de 2013.",
    "Likkrit": "Suporte da Albus NoX Luna (Rússia), sensação do Mundial de 2016 de Brand.",
    "Alex Ich": "Meio da Moscow Five e da Gambit Gaming (Rússia), famoso pelo Kha'Zix no meio.",
    "Genja": "Atirador da Gambit Gaming (Rússia), conhecido pelo Kog'Maw.",
    "Diamondprox": "Caçador da Gambit Gaming (Rússia).",
    "Edward": "Suporte da Gambit Gaming (Rússia), conhecido pela Sona.",
    "Gryffinn": "Caçador da América do Norte, conhecido pela Shyvana.",
    "Xerxe": "Caçador europeu da Unicorns of Love e da Splyce.",
    "Ikssu": "Topo coreano conhecido pela Illaoi.",
    "Ning": "Caçador da Invictus Gaming (China), campeão mundial em 2018.",
    "Bdd": "Meio da Gen.G e da KT (Coreia).",
    "Huhi": "Meio da CLG (América do Norte), primeiro Aurelion Sol num Mundial.",
    "Fly": "Meio coreano conhecido pelo Aurelion Sol.",
    "Yike": "Caçador da G2 (Europa).",
    "Zeka": "Meio da DRX e da HLE (Coreia), campeão mundial em 2022.",
    "Mireu": "Meio coreano conhecido pelo Sylas.",
    "Doran": "Topo da T1 (Coreia).",
    "Ghost": "Atirador da Samsung e da DWG KIA (Coreia), campeão mundial em 2020.",
    "Shy": "Jogador lembrado por jogadas com Singed e Malphite em eventos internacionais.",
    "Drututt": "Ex-profissional e streamer europeu, popularizou o Akshan.",
    "Agurin": "Caçador e streamer europeu, já foi top 1 do servidor europeu de Elise e Jarvan IV.",
    "Godly Polo": "Criador de conteúdo focado em Kindred.",
    "Harambe": "Criador da América do Norte dedicado ao Wukong.",
    "Airflash": "Criador de conteúdo de Wukong.",
    "Federals1": "Criador norte-americano especialista em Mordekaiser.",
    "Tinjus": "Criador de guias de Kha'Zix na selva.",
    "Damir": "Criador de guias de caçadores.",
    "Kronos": "Criador de conteúdo de Malzahar.",
    "Balagan": "Criador de conteúdo de Malzahar.",
    # brasileiros
    "Robo": "Topo da paiN Gaming, maior campeão da história do CBLOL, com 7 títulos.",
    "Tinowns": "Meio da paiN Gaming, hexacampeão brasileiro.",
    "Kami": "Meio histórico da paiN Gaming, ícone do LoL brasileiro.",
    "Revolta": "Caçador histórico da paiN Gaming, lenda do cenário nacional.",
    "brTT": "Atirador hexacampeão brasileiro (paiN, RED Canids, Flamengo).",
    "TitaN": "Atirador pentacampeão brasileiro, estilo agressivo.",
    "micaO": "Ex-atirador da INTZ, campeão do CBLOL e destaque no Mundial de 2016.",
    "DudsTheBoy": "Atirador do CBLOL.",
    "Netuno": "Atirador da nova geração do CBLOL.",
    "Duduhh": "Atirador da LOS, campeão em 2026.",
    "RedBert": "Suporte pentacampeão brasileiro.",
    "Ceos": "Suporte da paiN Gaming, um dos melhores suportes do CBLOL.",
    "Loop": "Suporte histórico do CBLOL.",
    "Damage": "Suporte do CBLOL.",
    "Professor": "Suporte do CBLOL.",
    "esA": "Suporte da paiN Gaming e streamer de solo queue.",
    "JoJo": "Meio e suporte do CBLOL (FURIA), conhecido pelos magos.",
    "Ackerman": "Suporte da LOS, campeão em 2026.",
    "Yang": "Topo multicampeão pela INTZ.",
    "Guigo": "Topo do CBLOL, muito sólido em tanques.",
    "fNb": "Topo do CBLOL.",
    "Tay": "Topo do CBLOL.",
    "Zest": "Topo da LOS, destaque em 2026.",
    "CarioK": "Caçador da paiN Gaming.",
    "Aegis": "Caçador do CBLOL.",
    "Yampi": "Caçador do CBLOL.",
    "Minerva": "Caçador do CBLOL.",
    "Ranger": "Caçador bicampeão do CBLOL pela KaBuM!.",
    "dyNquedo": "Meio do CBLOL, aposentado em 2025.",
    "Envy": "Meio do CBLOL.",
    "Grevthar": "Meio do CBLOL.",
    "Hauz": "Meio do CBLOL.",
    "Jukes": "Ex-meio do CBLOL e streamer, famoso pela Riven e pela Irelia.",
    "Guiven": "Criador de conteúdo brasileiro, mono Irelia.",
    "Kennzy": "Criador de conteúdo brasileiro, conhecido pelo Fiddlesticks.",
    "Berg": "Streamer brasileiro, referência na selva de Fiddlesticks.",
    "Dick LOL": "Criador brasileiro de guias de Fiddlesticks.",
    "Raazgriz": "Criador brasileiro, o mais conhecido jogando de Cho'Gath no alto elo.",
    "Ekko Mineiro": "Criador brasileiro de vídeos educativos de Ekko.",
    "Kaizer Morde": "Criador brasileiro especialista em Mordekaiser.",
    "Mestre dos Magos": "Streamer brasileiro associado ao Nocturne.",
    "Vento": "Mono Nidalee brasileiro, referência histórica na selva.",
    "Brunox": "Streamer brasileiro que joga quase só de Zac.",
    "Keio": "Criador brasileiro, mono Evelynn e Nunu, já foi desafiante.",
    "Baracck Oganja": "Criador brasileiro, especialista em Graves e Fiora.",
    "MatheusBT": "Criador brasileiro, top 1 Master Yi e referência em Singed.",
    "Dupa From Bahia": "Mono Twisted Fate brasileiro que chegou ao topo da tabela.",
    "QiyanaZedZed": "Mono Qiyana brasileiro do alto elo.",
    "Jovirone": "Streamer brasileiro de Kha'Zix e Nidalee na selva.",
    "Nicole Diretora": "Streamer brasileira associada à LeBlanc.",
    "Riyuuka": "Criadora brasileira de conteúdo de suporte, com Nami.",
}

# (campeão, nome, "br" ou "intl")
LINKS = """
Annie|Tabe|intl;Brand|Likkrit|intl;Briar|Canyon|intl;Briar|Oner|intl;Cassiopeia|Chovy|intl;Cassiopeia|Faker|intl;Cassiopeia|dyNquedo|br;Cassiopeia|Envy|br
Cho'Gath|Raazgriz|br;Cho'Gath|Letme|intl;Cho'Gath|Impact|intl;Corki|Chovy|intl;Corki|Knight|intl;Corki|Faker|intl;Dr. Mundo|Kiin|intl;Dr. Mundo|Kingen|intl
Ekko|Ekko Mineiro|br;Ekko|Jensen|intl;Ekko|Knight|intl;Elise|Minerva|br;Elise|Ranger|br;Elise|Bengi|intl;Elise|Meteos|intl;Elise|Agurin|intl
Fiddlesticks|Kennzy|br;Fiddlesticks|Berg|br;Fiddlesticks|Dick LOL|br;Fiddlesticks|Inspired|intl;Fiddlesticks|InSec|intl
Heimerdinger|BeryL|intl;Heimerdinger|Keria|intl;Hwei|Chovy|intl;Hwei|Knight|intl;Irelia|Guiven|br;Irelia|Jukes|br;Irelia|Chovy|intl;Irelia|TheShy|intl
Ivern|Malrang|intl;Ivern|Levi|intl;Jarvan IV|Revolta|br;Jarvan IV|Ambition|intl;Jarvan IV|Canyon|intl;Karthus|Canyon|intl;Karthus|Selfmade|intl
Kennen|Yang|br;Kennen|Smeb|intl;Kennen|Nuguri|intl;Kha'Zix|Jovirone|br;Kha'Zix|Minerva|br;Kha'Zix|Ambition|intl;Kha'Zix|Alex Ich|intl;Kha'Zix|Tinjus|intl
Kled|Doinb|intl;Leona|RedBert|br;Leona|Ceos|br;Leona|BeryL|intl;Leona|Ming|intl;Lillia|CarioK|br;Lillia|Canyon|intl;Lillia|Kanavi|intl
Lissandra|Tinowns|br;Lissandra|Grevthar|br;Lissandra|Faker|intl;Lissandra|ShowMaker|intl;Malphite|Impact|intl;Malphite|Shy|intl
Malzahar|Crown|intl;Malzahar|Kronos|intl;Mel|Chovy|intl;Mel|Faker|intl;Milio|Keria|intl;Milio|Missing|intl
Mordekaiser|Kaizer Morde|br;Mordekaiser|369|intl;Mordekaiser|Wunder|intl;Mordekaiser|Federals1|intl;Morgana|Professor|br;Morgana|esA|br;Morgana|CoreJJ|intl;Morgana|Keria|intl
Naafiri|Chovy|intl;Naafiri|ShowMaker|intl;Nami|Riyuuka|br;Nami|JoJo|br;Nami|Keria|intl;Nami|Meiko|intl;Nasus|Khan|intl
Nautilus|RedBert|br;Nautilus|Doinb|intl;Nautilus|Ming|intl;Neeko|ShowMaker|intl;Neeko|Faker|intl;Nilah|Netuno|br;Nilah|Gumayusi|intl;Nilah|Hans Sama|intl
Nocturne|Mestre dos Magos|br;Nocturne|Aegis|br;Nocturne|CarioK|br;Nocturne|Oner|intl;Nocturne|Levi|intl;Nunu e Willump|Keio|br;Nunu e Willump|Bengi|intl
Olaf|Robo|br;Olaf|Reignover|intl;Olaf|Adam|intl;Pantheon|BeryL|intl;Pantheon|Doinb|intl;Qiyana|QiyanaZedZed|br;Qiyana|ShowMaker|intl;Qiyana|Canyon|intl
Quinn|TheShy|intl;Quinn|Khan|intl;Rek'Sai|Clearlove|intl;Rek'Sai|Peanut|intl;Rell|Keria|intl;Rell|Ming|intl;Rumble|Yang|br;Rumble|MaRin|intl;Rumble|TheShy|intl
Samira|Duduhh|br;Samira|JackeyLove|intl;Samira|Hans Sama|intl;Sejuani|Revolta|br;Sejuani|Xmithie|intl;Sejuani|Oner|intl;Senna|DudsTheBoy|br;Senna|Rekkles|intl;Senna|Gumayusi|intl
Sett|BeryL|intl;Sett|Zeus|intl;Shaco|Kikis|intl;Shen|Guigo|br;Shen|Impact|intl;Shen|Kiin|intl;Singed|MatheusBT|br;Singed|Looper|intl;Singed|Lehends|intl
Sivir|brTT|br;Sivir|Rekkles|intl;Sivir|Bang|intl;Smolder|Chovy|intl;Smolder|Peyz|intl;Soraka|JoJo|br;Soraka|Lehends|intl;Soraka|Hylissang|intl
Swain|Bwipo|intl;Swain|Viper|intl;Tahm Kench|Loop|br;Tahm Kench|CoreJJ|intl;Tahm Kench|Meiko|intl;Taric|BeryL|intl;Taric|CoreJJ|intl
Tristana|TitaN|br;Tristana|Chovy|intl;Tristana|Ruler|intl;Trundle|Canyon|intl;Trundle|Zeus|intl;Tryndamere|Chovy|intl;Tryndamere|Adam|intl
Vex|ShowMaker|intl;Vex|Faker|intl;Wukong|Aegis|br;Wukong|Canyon|intl;Wukong|Oner|intl;Wukong|Harambe|intl;Xerath|Faker|intl;Xerath|Crown|intl
Xin Zhao|Revolta|br;Xin Zhao|Wei|intl;Xin Zhao|Oner|intl;Yorick|Bwipo|intl;Yorick|Wunder|intl;Yuumi|Ackerman|br;Yuumi|Meiko|intl;Yuumi|BeryL|intl
Zac|Brunox|br;Zac|Meteos|intl;Zac|Peanut|intl;Ziggs|Ghost|intl;Ziggs|Deft|intl;Zyra|CoreJJ|intl;Zyra|Wolf|intl
Akshan|Zeus|intl;Akshan|Drututt|intl;Blitzcrank|Professor|br;Blitzcrank|MadLife|intl;Braum|Loop|br;Braum|Keria|intl;Braum|Hylissang|intl
Caitlyn|TitaN|br;Caitlyn|Gumayusi|intl;Caitlyn|Deft|intl;Diana|Canyon|intl;Fiora|Baracck Oganja|br;Fiora|Tay|br;Fiora|TheShy|intl;Fiora|Bin|intl
Galio|Tinowns|br;Galio|Grevthar|br;Galio|Faker|intl;Gangplank|Zest|br;Gangplank|Bin|intl;Gangplank|Kiin|intl;Gnar|Robo|br;Gnar|Zeus|intl;Gnar|CuVee|intl
Jayce|Zeus|intl;Jayce|TheShy|intl;Jayce|Rookie|intl;Jhin|Ruler|intl;Jhin|Viper|intl;Jinx|brTT|br;Jinx|Deft|intl;Jinx|Gumayusi|intl
Kindred|CarioK|br;Kindred|Pyosik|intl;Kindred|Canyon|intl;Kindred|Godly Polo|intl;LeBlanc|Nicole Diretora|br;LeBlanc|Tinowns|br;LeBlanc|Faker|intl;LeBlanc|Rookie|intl
Lucian|TitaN|br;Lucian|Ruler|intl;Lucian|Viper|intl;Lucian|Uzi|intl;Nidalee|Vento|br;Nidalee|Jovirone|br;Nidalee|CarioK|br;Nidalee|Canyon|intl;Nidalee|Peanut|intl
Ornn|Guigo|br;Ornn|fNb|br;Ornn|369|intl;Ornn|Letme|intl;Rakan|RedBert|br;Rakan|Keria|intl;Rakan|BeryL|intl;Renekton|Robo|br;Renekton|369|intl;Renekton|Bin|intl
Ryze|Tinowns|br;Ryze|Faker|intl;Ryze|Doinb|intl;Syndra|Tinowns|br;Syndra|Knight|intl;Syndra|Chovy|intl;Taliyah|Tinowns|br;Taliyah|dyNquedo|br;Taliyah|ShowMaker|intl;Taliyah|Chovy|intl
Twisted Fate|Dupa From Bahia|br;Twisted Fate|Kami|br;Twisted Fate|Faker|intl;Twisted Fate|ShowMaker|intl;Twisted Fate|Doinb|intl;Vi|Aegis|br;Vi|Oner|intl;Vi|Canyon|intl
Viktor|Crown|intl;Viktor|Chovy|intl;Xayah|micaO|br;Xayah|Ruler|intl;Xayah|Viper|intl;Zed|Faker|intl;Zeri|Netuno|br;Zeri|Ruler|intl;Zeri|Peyz|intl;Zoe|dyNquedo|br;Zoe|Scout|intl;Zoe|ShowMaker|intl
Twitch|brTT|br;Kassadin|Kami|br;Zilean|Kami|br;Malzahar|Balagan|intl;Kha'Zix|Damir|intl;Wukong|Airflash|intl;Wukong|Yampi|br;Vi|Yampi|br;Nocturne|Yampi|br
"""


def links():
    out = {}
    for part in LINKS.replace("\n", ";").split(";"):
        part = part.strip()
        if not part:
            continue
        champ, name, region = part.split("|")
        out.setdefault(champ, []).append((name, region))
    return out


LINK_MAP = links()

# vídeo escolhido por campeão e jogador: (campeão, jogador) -> (id, título)
VIDEOS = {
    ("Irelia", "Guiven"): ("xcZc93HTS-0", "O guia definitivo pra você subir de elo com Irelia"),
    ("Fiddlesticks", "Kennzy"): ("kxrgXafhMs0", "Como me tornei o top 1 Fiddlesticks (sem segredos)"),
    ("Cho'Gath", "Raazgriz"): ("gVXNuHcew78", "Guia definitivo: como jogar de Cho'Gath ADC"),
    ("Zed", "Faker"): ("ZPCfoCVCx3U", "Faker com Zed contra o Zed do Ryu (final da OGN 2013)"),
    ("Blitzcrank", "MadLife"): ("5aaTaJ64wWw", "Best of MadLife"),
    ("Brand", "Likkrit"): ("3I9dDl10W1A", "Worlds Feature: Likkrit Sets Worlds On Fire"),
    ("LeBlanc", "Faker"): ("pz-rj1P3ybA", "SKT T1 Faker LeBlanc Highlights 2014"),
    ("Annie", "Tabe"): ("WR-9aFOkJKM", "Royal Club vs Fnatic, jogo 4 da semifinal do Mundial 2013 (Annie suporte)"),
    ("Twisted Fate", "Kami"): ("x0876rVLAYk", "Quando o Kami resolve jogar de TF com a build lendária"),
    ("Twisted Fate", "Dupa From Bahia"): ("Qz46XIjIihE", "Twisted Fate jogado por Dopa from Bahia, Grão-Mestre BR"),
    ("Nidalee", "Canyon"): ("KBS0tQyd6G0", "Canyon de Nidalee na selva contra Lee Sin, Challenger da Coreia"),
}


def for_champion(name):
    rows = []
    for player, region in LINK_MAP.get(name, []):
        vid = VIDEOS.get((name, player)) or ("", "")
        rows.append({"name": player, "region": region, "bio": BIOS.get(player, ""), "id": vid[0], "title": vid[1],
                     "url": f"https://www.youtube.com/watch?v={vid[0]}" if vid[0] else ""})
    return rows
