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

# jogadores profissionais e streamers que jogam muito de uma rota (aparecem para todos os campeões dela)
ROLE_BR = {
    "top": [("Robo", "Twitch e YouTube", "maior campeão da história do CBLOL, jogador do topo"),
            ("Ayel", "Twitch", "jogador do topo, já foi top 1 do servidor BR")],
    "jungle": [("Revolta", "Twitch e YouTube", "lenda do CBLOL na selva"),
               ("Shini", "Twitch", "caçador campeão do CBLOL")],
    "middle": [("YoDa", "Twitch e YouTube", "um dos maiores streamers de LoL do Brasil, joga muito no meio"),
               ("Tockers", "Twitch", "considerado um dos melhores meios da história do Brasil")],
    "bottom": [("micaO", "Twitch e YouTube", "ex-atirador da INTZ, vários vídeos jogando com atiradores"),
               ("brTT", "Twitch e YouTube", "maior nome da rota inferior do Brasil")],
    "utility": [("esA", "Twitch e YouTube", "suporte da paiN, gameplays de solo queue"),
                ("Ceos", "Twitch", "um dos melhores suportes do CBLOL")],
}
ROLE_INTL = {
    "top": [("Thebausffs", "Twitch e YouTube", "estilo agressivo no topo"), ("Hashinshin", "Twitch e YouTube", "lutadores do topo")],
    "jungle": [("Tarzaned", "Twitch e YouTube", "caçador de alto elo"), ("Agurin", "Twitch e YouTube", "um dos caçadores mais altos da Europa")],
    "middle": [("Faker", "Twitch e YouTube", "o maior jogador da história, meio da T1"), ("LL Stylish", "Twitch e YouTube", "assassinos do meio")],
    "bottom": [("Doublelift", "Twitch e YouTube", "lenda dos atiradores na América do Norte"), ("Rekkles", "Twitch e YouTube", "um dos maiores atiradores da Europa")],
    "utility": [("Aphromoo", "Twitch e YouTube", "suporte campeão da LCS"), ("CoreJJ", "Twitch", "suporte campeão mundial")],
}
# streamers brasileiros que jogam de tudo
BR_ALL = [("Mylon", "Twitch e YouTube", "streamer brasileiro que joga com vários campeões e rotas")]

# canais que ensinam o jogo em geral
GENERAL = [
    ("Skill Capped", "YouTube", "guias curtos de campeões, rotas e fundamentos (em inglês)"),
    ("Coach Curtis", "YouTube", "análises de partidas e dicas para subir de elo (em inglês)"),
]


def _yt(q):
    return "https://www.youtube.com/results?search_query=" + urllib.parse.quote(q)


def _tw(q):
    return "https://www.twitch.tv/search?term=" + urllib.parse.quote(q)


def for_champion(name, roles=()):
    """Especialistas no campeão, profissionais e streamers da rota dele (brasileiros e gringos) e buscas prontas."""
    mk = lambda rows, tag="": [{"name": n, "where": w, "note": o + tag, "url": _yt(f"{n} {name}"), "live": _tw(n),
                                "q": f"{n} {name} league of legends"} for n, w, o in rows]
    lbl = {"top": " (topo)", "jungle": " (selva)", "middle": " (meio)", "bottom": " (atirador)", "utility": " (suporte)"}
    people = mk(SPECIALISTS.get(name, []))
    br = mk(BR_SPECIALISTS.get(name, []))
    seen = {p["name"] for p in people + br}
    for r in list(roles)[:2]:
        for p in mk(ROLE_BR.get(r, []), lbl.get(r, "")):
            if p["name"] not in seen:
                br.append(p); seen.add(p["name"])
        for p in mk(ROLE_INTL.get(r, []), lbl.get(r, "")):
            if p["name"] not in seen:
                people.append(p); seen.add(p["name"])
    if name:
        br += [p for p in mk(BR_ALL) if p["name"] not in seen]
    searches = [
        {"label": f"Como jogar de {name} (guias em português)", "url": _yt(f"como jogar de {name} guia lol")},
        {"label": f"{name} guide (guias em inglês)", "url": _yt(f"{name} guide league of legends")},
        {"label": f"Partidas de quem só joga de {name} (OTP)", "url": _yt(f"{name} OTP gameplay high elo")},
        {"label": f"Ao vivo jogando de {name} agora", "url": _tw(f"{name} league of legends")},
    ]
    yq = lambda label, q: {"label": label, "url": _yt(q), "q": q}
    br_search = [yq(f"Vídeo mais visto de um mono {name} brasileiro", f"mono {name} lol gameplay pt-br"),
                 yq(f"Guia de {name} em português", f"guia {name} lol português"),
                 {"label": f"Monos de {name} ao vivo agora (Twitch)", "url": _tw(f"mono {name}")}]
    intl_search = [yq(f"Vídeo mais visto de um one trick de {name}", f"{name} one trick league of legends gameplay"),
                   yq(f"{name} guide (inglês)", f"{name} guide league of legends"),
                   {"label": f"{name} OTP ao vivo agora (Twitch)", "url": _tw(f"{name} OTP")}]
    return {"people": people, "br": br, "searches": searches, "brSearch": br_search, "intlSearch": intl_search,
            "general": [{"name": n, "where": w, "note": o, "url": _yt(n + " league of legends")} for n, w, o in GENERAL]}
