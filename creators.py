"""
Criadores de conteúdo para aprender a jogar com um campeão.

A lista de especialistas é curta e feita à mão (jogadores conhecidos por jogar quase só aquele
campeão). Para os outros campeões, o app mostra buscas prontas de guias em português e em inglês.
"""
import urllib.parse

# campeão -> [(nome, onde, observação)]
SPECIALISTS = {
    "Sion": [("Thebausffs", "Twitch e YouTube", "famoso pelo Sion de estilo agressivo")],
    "Draven": [("Tyler1", "Twitch e YouTube", "um dos Dravens mais conhecidos")],
    "Teemo": [("Foggedftw2", "Twitch e YouTube", "especialista em Teemo")],
    "Katarina": [("Katevolved", "Twitch e YouTube", "especialista em Katarina, com guias")],
    "Shaco": [("Pink Ward", "Twitch e YouTube", "especialista em Shaco")],
    "Zed": [("LL Stylish", "Twitch e YouTube", "especialista em Zed")],
    "Master Yi": [("Tarzaned", "Twitch e YouTube", "joga muito de Master Yi na selva")],
    "Gangplank": [("Solarbacca", "Twitch e YouTube", "especialista em Gangplank")],
    "Riven": [("Adrian Riven", "Twitch e YouTube", "especialista em Riven")],
    "Yasuo": [("Dzukill", "Twitch e YouTube", "conhecido pelo Yasuo e Yone")],
    "Yone": [("Dzukill", "Twitch e YouTube", "conhecido pelo Yasuo e Yone")],
    "Irelia": [("Irelking", "Twitch e YouTube", "especialista em Irelia")],
    "Jax": [("Hashinshin", "Twitch e YouTube", "conhecido pelo Jax na rota do topo")],
}

# brasileiros (lista curta; o resto vem pela busca de "mono")
BR_SPECIALISTS = {
    "Irelia": [("Guiven", "YouTube e Twitch", "mono Irelia brasileiro")],
}

# canais que ensinam o jogo em geral
GENERAL = [
    ("Skill Capped", "YouTube", "guias curtos de campeões, rotas e fundamentos (em inglês)"),
    ("Coach Curtis", "YouTube", "análises de partidas e dicas para subir de elo (em inglês)"),
]


def _yt(q):
    return "https://www.youtube.com/results?search_query=" + urllib.parse.quote(q)


def _tw(q):
    return "https://www.twitch.tv/search?term=" + urllib.parse.quote(q)


def for_champion(name):
    """Especialistas conhecidos (se houver) e buscas prontas de guias do campeão."""
    mk = lambda rows: [{"name": n, "where": w, "note": o, "url": _yt(f"{n} {name}"), "live": _tw(n)} for n, w, o in rows]
    people, br = mk(SPECIALISTS.get(name, [])), mk(BR_SPECIALISTS.get(name, []))
    searches = [
        {"label": f"Como jogar de {name} (guias em português)", "url": _yt(f"como jogar de {name} guia lol")},
        {"label": f"{name} guide (guias em inglês)", "url": _yt(f"{name} guide league of legends")},
        {"label": f"Partidas de quem só joga de {name} (OTP)", "url": _yt(f"{name} OTP gameplay high elo")},
        {"label": f"Ao vivo jogando de {name} agora", "url": _tw(f"{name} league of legends")},
    ]
    br_search = [{"label": f"Monos de {name} brasileiros (YouTube)", "url": _yt(f"mono {name} lol pt-br")},
                 {"label": f"Mono {name} ao vivo (Twitch)", "url": _tw(f"mono {name}")},
                 {"label": f"Guia de {name} em português", "url": _yt(f"guia {name} lol português")}]
    intl_search = [{"label": f"{name} one trick (YouTube)", "url": _yt(f"{name} one trick league of legends")},
                   {"label": f"{name} OTP ao vivo (Twitch)", "url": _tw(f"{name} OTP")},
                   {"label": f"{name} guide (inglês)", "url": _yt(f"{name} guide league of legends season")}]
    return {"people": people, "br": br, "searches": searches, "brSearch": br_search, "intlSearch": intl_search,
            "general": [{"name": n, "where": w, "note": o, "url": _yt(n + " league of legends")} for n, w, o in GENERAL]}
