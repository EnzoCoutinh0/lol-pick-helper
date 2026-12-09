"""
Vídeos escolhidos a dedo para cada campeão: monos brasileiros (vídeos em português) e jogadores
profissionais (Brasil e internacionais). Cada entrada é (nome, observação, id do vídeo no YouTube, título).
Pesquisado em dezembro de 2026.
"""

MONOS_BR = {
    "Teemo": [("Arthur Lanches", "mono Teemo, já foi top 1 do BR", "q3hKCP7xpTo", "A runa mais danuda pro Teemo")],
    "Graves": [("Baracck Oganja", "inventor do Graves em todas as rotas", "hOR3_-t07UY", "Oganja, o inventor do Graves em rota")],
    "Darius": [("Dogashow", "um dos melhores Darius do Brasil", "CIhSTLRLJTE", "Shygo joga duo com o Dogashow")],
    "Lux": [("Daenerysz", "mono Lux challenger", "yY5kx2UfBWw", "Carregando de Lux no high elo")],
    "Gragas": [("Gragolandia", "mono Gragas", "xapmajTW_n8", "Essa é a build mais forte do Gragas")],
    "Bard": [("Cheed", "mono Bardo", "F2yaOsW3GN4", "Com o Cheed fica fácil")],
    "Evelynn": [("Keio", "mono Evelynn challenger", "70adnhsG9-0", "Como jogar de Evelynn (explicativa)")],
    "Rammus": [("Lord Semi", "mono Rammus", "VPcpojmGdzc", "Como jogar de Rammus: tutorial completo")],
    "Master Yi": [("MatheusBT", "top 1 Master Yi do BR", "TRcTSpjahDk", "A melhor runa e build para o Master Yi")],
    "Aurelion Sol": [("Olkaida", "mono Aurelion Sol", "aJ4TP4SSPGw", "Como realmente jogar de Aurelion e subir de elo")],
    "Talon": [("Toih", "mono Talon", "8r2dLyeI-RI", "Toih Talon montage")],
    "Janna": [("Vento Ventania", "mono Janna", "5FHK1Z456nY", "Vento Ventania nas streams")],
    "Jax": [("Nick Link", "mono Jax", "2VxgyahIO8U", "Como jogar de Jax: o melhor guia")],
    "Twitch": [("Buero", "mono Twitch", "rhb-ezZMwlw", "Como realmente o Buero joga")],
    "Vayne": [("Clovão Bengala", "mono Vayne", "PNUO2CqsamQ", "Aqui que pediram 1v9 de Vayne?"),
              ("Gut3ra", "mono Vayne, gameplays explicativas", "NPfHiDGGnDU", "Como carregar no low elo jogando de Vayne (explicativa)")],
    "Poppy": [("Filipoppy", "mono Poppy", "mdWyn2yAtsw", "A Poppy mais diferenciada do planeta (Mylon reage)")],
    "Kayn": [("Luqque", "mono Kayn", "WZ7K3NuI8K0", "Rhaast ou Kayn tanto faz pra ele")],
    "Anivia": [("Raul Mono Anivia", "mono Anivia", "eXnDBjcz73s", "Takas investiga: o segredo de Raul Mono Anivia")],
    "Ezreal": [("Ezreality", "mono Ezreal", "pJJQ2ikZUxQ", "Como acabar com um jogo de Ezreal")],
    "Riven": [("Ungtyrker", "mono Riven", "dHtSQwx-rc4", "Montage do Ungtyrker")],
    "Hecarim": [("Jugger", "mono Hecarim", "spIwWOZAiM0", "Guia definitivo de Hecarim de Eletrocutar")],
    "Katarina": [("Paradies", "mono Katarina challenger", "Mc2fG8msKKw", "Paradies Katarina montage")],
    "Vladimir": [("Kina", "mono Vladimir", "WAbzk2-ZpD8", "Esse é o Kina mono Vladimir")],
    "Taric": [("Dimilol", "mono Taric", "", "")],
    "Elise": [("Gabriel Jesus", "mono Elise", "", "")],
    "Karthus": [("Inferiores", "mono Karthus", "", "")],
    "Thresh": [("Frepz", "mono Thresh", "F0x4yfehaD8", "Frepz é muito bom de Thresh")],
    "Rengar": [("Arlon", "mono Rengar", "MgJx157qPlA", "Rengar top do lixo ao luxo")],
    "Azir": [("iMaaasTeR", "mono Azir", "S64W76CAIjk", "Assim que se carrega um jogo de Azir")],
    "Udyr": [("Joseph", "mono Udyr e Volibear", "3nFRuUM6M7o", "Como um Udyr pensa para stompar no high elo (explicativa)")],
    "Volibear": [("Joseph", "mono Udyr e Volibear", "x259tehlgQo", "Volibear AD é muito melhor do que eu pensava")],
    "Garen": [("Rei do Retorno", "mono Garen challenger", "x73I1PNP9qA", "Guia completo de Garen: dicas, builds e truques")],
    "Draven": [("DHenr1", "mono Draven", "2yMq9FBrBz8", "Faça isso no nível 1 de Draven e vença mais"),
               ("Super Xandão", "Draven com gameplay engraçada", "pzcWualaiOc", "O melhor Draven do LoL está de volta")],
    "Aatrox": [("Inefavel", "mono Aatrox", "GvkSvs6iD3M", "O que você pode aprender com o melhor Aatrox BR")],
    "Akali": [("Nagasawa", "mono Akali", "el-8cR8SUao", "Como carregar de Akali em 2026")],
}

PROS_BR = {
    "Seraphine": [("JoJo", "meio do CBLOL", "evDl0b8ZWpY", "O JoJo de Seraphine no CBLOL")],
    "Karma": [("JoJo", "magos no bot", "WSfdRLLYYyU", "JoJo e os seus maguinhos no bot")],
    "Lulu": [("JoJo", "magos no bot", "WSfdRLLYYyU", "JoJo e os seus maguinhos no bot")],
    "Kalista": [("Ceo", "atirador da LOUD", "6O9Yl2aOHhk", "Ceo dando aula de Kalista")],
    "Kai'Sa": [("Ceo", "atirador da LOUD", "VcIdV-PA6iY", "Ceo, La Víbora (LTA Sul 2025)")],
    "Skarner": [("Tatu", "caçador da FURIA", "Y7kuEVWq7RQ", "O Tatu de Skarner é o problema da divisão?")],
    "Maokai": [("CarioK", "caçador da paiN", "u0WRdDhljw0", "CarioK fala sobre o Maokai")],
    "Camille": [("Guigo", "topo do CBLOL", "d1uwXjspiZU", "Guigo solando de Camille")],
    "Sion": [("Guigo", "topo do CBLOL", "6ArcO5U5dEI", "Guigo esmaga no CBLOL")],
    "K'Sante": [("Guigo", "topo do CBLOL", "6ArcO5U5dEI", "Guigo esmaga no CBLOL")],
    "Akali": [("Tutsz", "meio da FURIA", "UY27oy3SNGs", "Inhouse clean de Akali")],
    "Sylas": [("Kaze", "meio da LOUD", "0XQWC0RySKY", "Como jogar de Sylas com o Kaze")],
    "Alistar": [("Ackerman", "suporte", "iD4Z6G9toK8", "Ackerman de Alistar se preparando para o jogo")],
    "Yunara": [("Ayu", "atirador da FURIA", "7tO_1WGuFUw", "A Yunara do Ayu está em dia")],
    "Ashe": [("Ayu", "atirador da FURIA", "zopdSlVS_gc", "Dano absurdo do Ayu, quadra kill")],
    "Miss Fortune": [("Ayu", "atirador da FURIA", "zopdSlVS_gc", "Dano absurdo do Ayu, quadra kill")],
    "Varus": [("Morttheus", "atirador do CBLOL", "Be12RqYf8e4", "O Varus do Morttheus foi forte")],
    "Riven": [("Jukes", "ex-meio do CBLOL", "HDxLLHysJGA", "Jukera, a própria Riven")],
    "Lee Sin": [("Revolta", "lenda do CBLOL na selva", "lU15quGMY48", "Lee Sin na primeira do dia funciona?")],
    "Orianna": [("Kami", "lenda do CBLOL no meio", "mIcVA4trsgc", "O jogo perfeito de Orianna")],
    "Ahri": [("Kami", "lenda do CBLOL no meio", "kw8UxyEZD3Y", "A build mais popular da Ahri tem um problema")],
    "Zilean": [("Rakin", "suporte e streamer", "xROG42ENE8o", "Meu Zilean está voltando a dar trabalho (explicativa)")],
    "Draven": [("brTT", "maior nome da rota inferior do Brasil", "sL_85cM1dVQ", "Doublelift provoca e o brTT responde pegando Draven no Mundial")],
}

PROS_INTL = {
    "Azir": [("Faker", "T1, Coreia", "ib1XETfU_8Q", "Faker e as ultimates perfeitas de Azir")],
    "Ahri": [("Faker", "T1, Coreia", "IT0mlafrYEM", "Faker de Ahri (canal oficial)")],
    "Renata Glasc": [("Keria", "T1, Coreia", "jKZ9Ab_zJcc", "Keria de Renata")],
    "Bard": [("Keria", "T1, Coreia", "KGzN8QxPO0c", "Keria e o seu Bardo icônico")],
    "Jax": [("Bin", "BLG, China", "CJ6WtPJkn8U", "Bin de Jax: 8 jogos, 8 vitórias")],
    "Fizz": [("Westdoor", "ahq, Taiwan", "bnEFxQwg_5U", "Westdoor mata o Faker duas vezes no mesmo jogo")],
    "Ambessa": [("Doran", "T1, Coreia", "OkLYvu3mnIo", "A Ambessa do Doran é insana")],
    "Gwen": [("Zeus", "HLE, Coreia", "nvzK_8-55MQ", "Zeus de Gwen")],
    "Twitch": [("Bang", "SKT, Coreia", "e7JF8Kam5jE", "Pentakill de Twitch do Bang"),
               ("Imp", "Samsung, Coreia", "5NZGZ_1VCYs", "Pentakill de Twitch do Imp no Mundial 2014")],
    "Kog'Maw": [("Genja", "Gambit Gaming, Europa", "_WuKI2YyxYs", "Pentakill do Genja de Kog'Maw no Mundial 2013")],
    "Vel'Koz": [("Crown", "Samsung e Gen.G, Coreia", "CJZYQ5vml2k", "Aula de Vel'Koz do Crown (Gen.G)")],
    "Anivia": [("Froggen", "Europa", "qVqZWW6Yw88", "Froggen ensina a usar a Anivia contra meios corpo a corpo")],
    "Zilean": [("Bjergsen", "América do Norte", "walIWh-UgkY", "Só o Bjergsen joga de Zilean assim")],
    "Pyke": [("Hylissang", "Europa", "NQrKR0Yj1VY", "Hylissang domina a G2 de Pyke")],
    "Garen": [("Adam", "Europa", "UWV2FqEg23c", "O Garen do Adam")],
    "Yasuo": [("Caps", "G2, Europa", "48HXCGdOnBI", "Caps de Yasuo vence o Ryze do Xiaohu no 1x1")],
    "Draven": [("Hans Sama", "Europa", "qGFvt6XMlj0", "Pentakill de Draven do Hans Sama na LEC"),
               ("JackeyLove", "China", "mdDZqVj5ij0", "JackeyLove de Draven pegando fogo")],
    "Kassadin": [("xPeke", "Fnatic, Europa", "XdN67NuhMW4", "O backdoor histórico do xPeke de Kassadin")],
    "Akali": [("Voyboy", "América do Norte", "g-17YBT515A", "Pentakill de Akali do Voyboy")],
    "Shyvana": [("Gryffinn", "América do Norte", "NQp1E-FhxJU", "O primeiro pentakill de Shyvana do Gryffinn")],
    "Warwick": [("Xerxe", "Europa", "tOTvthEy76A", "Xerxe de Warwick na liga")],
    "Illaoi": [("Ikssu", "Coreia", "6eBvhvyr320", "Ikssu de Illaoi no topo")],
    "Evelynn": [("Selfmade", "Europa", "UCDIGAeHi-E", "Como o Selfmade joga de Evelynn")],
    "Kayn": [("Ning", "IG, China", "wRbln2l3k2k", "Ning prova que o Kayn é forte (LPL 2019)")],
    "Veigar": [("Bdd", "KT, Coreia", "cpeQh6Nzrzo", "Bdd de Veigar contra Fizz")],
    "Aurelion Sol": [("Huhi", "CLG, América do Norte", "Fl2Eg0_IS9g", "Primeiro Aurelion Sol em um Mundial (2016)")],
    "Kayle": [("TheShy", "IG, China", "AIJS606QC4I", "TheShy de Kayle contra a FPX (2019)")],
    "Bel'Veth": [("Yike", "G2, Europa", "pno1HdttIhk", "A melhor Bel'Veth do mundo?")],
    "Viego": [("Oner", "T1, Coreia", "qxxpsnl1waM", "Oner de Viego com sequência de resets")],
    "Aphelios": [("Gumayusi", "Coreia", "_Ae4aYhi5HU", "Gumayusi está insano de Aphelios")],
    "Sona": [("Edward", "Europa", "57MO6ccFI2w", "Edward de Sona")],
    "Amumu": [("Diamondprox", "Gambit Gaming, Europa", "lA6JyYkZsMQ", "Diamondprox de Amumu na EU LCS")],
    "Urgot": [("Bwipo", "Europa", "5hUjCZ37rZ8", "Por que o Urgot do Bwipo sempre ganha a rota")],
    "Yone": [("Zeka", "HLE, Coreia", "wJtTpDNKfxw", "O Yone do Zeka mata o Faker em 2 segundos")],
    "Aurora": [("Knight", "BLG, China", "wLoeU-ymS_M", "Knight de Aurora: jogadas sem resposta")],
    "Sylas": [("Mireu", "Coreia", "3LQAMWDEcfc", "Mireu de Sylas, pentakill")],
}


def _pack(rows):
    from pros_data import BIOS
    return [{"name": n, "note": o, "bio": BIOS.get(n, ""), "id": v, "title": t, "url": f"https://www.youtube.com/watch?v={v}" if v else ""} for n, o, v, t in rows]


def for_champion(name):
    return {"monosBr": _pack(MONOS_BR.get(name, [])), "prosBr": _pack(PROS_BR.get(name, [])), "prosIntl": _pack(PROS_INTL.get(name, []))}


def all_pros():
    out = []
    for region, table in (("br", PROS_BR), ("intl", PROS_INTL), ("mono", MONOS_BR)):
        for champ, rows in table.items():
            for r in _pack(rows):
                if r["id"]:
                    out.append({**r, "champ": champ, "region": region})
    return out
