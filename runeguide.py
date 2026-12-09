"""
Explicações simples das runas para quem está começando. Os nomes e descrições oficiais vêm do
Data Dragon (runesReforged.json, em português); aqui fica só o "para que serve" e "quando usar".
"""

TREES = {
    8000: {"short": "Para quem bate muito com ataques básicos e luta por mais tempo.",
           "who": "Atiradores, lutadores e quem vive de trocas longas.",
           "examples": ["Jinx", "Darius", "Fiora", "Vayne"]},
    8100: {"short": "Para causar muito dano de uma vez e eliminar alvos rápido.",
           "who": "Assassinos e magos de explosão.",
           "examples": ["Zed", "Kha'Zix", "Annie", "Evelynn"]},
    8200: {"short": "Para habilidades mais fortes, mana e velocidade.",
           "who": "Magos, suportes encantadores e quem usa muita habilidade.",
           "examples": ["Lux", "Janna", "Ziggs", "Xerath"]},
    8400: {"short": "Para aguentar mais dano e proteger o time.",
           "who": "Tanques, suportes de engajamento e alguns lutadores.",
           "examples": ["Malphite", "Leona", "Ornn", "Sion"]},
    8300: {"short": "Para jeitos diferentes de jogar: ouro extra, feitiços trocáveis e utilidades.",
           "who": "Quem quer escalar com ouro ou ter mais opções durante a partida.",
           "examples": ["Ezreal", "Gangplank", "Jayce", "Kayle"]},
}

KEYSTONES = {
    8005: ("Pressione o Ataque", "Três ataques seguidos num campeão fazem ele receber mais dano de todo o seu time.",
           "Bom para quem acerta ataques em sequência e quer abater um alvo rápido.", ["Vayne", "Yasuo", "Jhin"]),
    8008: ("Ritmo Fatal", "Atacar um campeão aumenta sua velocidade de ataque por um tempo.",
           "Bom para atiradores e lutadores que ficam batendo por muito tempo.", ["Kog'Maw", "Jax", "Kayle"]),
    8021: ("Agilidade nos Pés", "Depois de andar e atacar, o próximo ataque cura e dá velocidade.",
           "Bom para rotas difíceis: ajuda a se manter vivo e fugir.", ["Ezreal", "Kalista", "Gangplank"]),
    8010: ("Conquistador", "Em lutas longas, você ganha força e cura parte do dano.",
           "A runa mais comum dos lutadores na rota do topo e na selva.", ["Darius", "Aatrox", "Sett"]),
    8112: ("Eletrocutar", "Acertar três ataques ou habilidades diferentes causa um dano extra.",
           "Para quem entra, causa um combo e sai.", ["Zed", "Syndra", "LeBlanc"]),
    8128: ("Colheita Sombria", "Atacar alguém com pouca vida causa dano extra e acumula força para o resto do jogo.",
           "Para quem gosta de finalizar e ficar mais forte a cada abate.", ["Evelynn", "Diana", "Brand"]),
    9923: ("Chuva de Lâminas", "Os primeiros ataques numa luta são muito mais rápidos.",
           "Para quem resolve a luta nos primeiros segundos com ataques básicos.", ["Pyke", "Kai'Sa", "Rengar"]),
    8214: ("Invocar Aery", "Uma fadinha causa dano no inimigo ou protege o aliado que você ajudar.",
           "Ótima para suportes e magos que fazem trocas curtas na rota.", ["Janna", "Lulu", "Karma"]),
    8229: ("Cometa Arcano", "Acertar uma habilidade de dano chama um cometa no inimigo.",
           "Para magos de longa distância que acertam muitas habilidades.", ["Xerath", "Lux", "Ziggs"]),
    8230: ("Ímpeto Gradual", "Três acertos seguidos dão um pico de velocidade de movimento.",
           "Para quem precisa entrar e sair rápido das lutas.", ["Kennen", "Cassiopeia", "Ryze"]),
    8437: ("Aperto dos Mortos-Vivos", "Em combate, o próximo ataque causa dano, cura e aumenta sua vida para sempre.",
           "Para tanques e lutadores que trocam bastante na rota.", ["Sion", "Ornn", "Darius"]),
    8439: ("Pós-choque", "Depois de imobilizar um inimigo, você fica muito resistente e explode em dano.",
           "Para quem inicia lutas: tanques e suportes de engajamento.", ["Leona", "Malphite", "Alistar"]),
    8465: ("Guardião", "Ficar perto de um aliado e protegê-lo dá um escudo aos dois.",
           "Para suportes que ficam do lado do atirador.", ["Braum", "Taric", "Tahm Kench"]),
    8351: ("Aprimoramento Glacial", "Seus imobilizadores ou ataques deixam o inimigo lento e criam raios congelantes.",
           "Para quem controla lutas à distância.", ["Ashe", "Lissandra", "Anivia"]),
    8360: ("Grimório Desvendado", "Você pode trocar seus feitiços de invocador durante a partida.",
           "Para quem já conhece bem os feitiços e quer adaptar o jogo.", ["Gangplank", "Kayle", "Jayce"]),
    8369: ("Primeiro Ataque", "Começar uma luta causando dano dá ouro extra e mais dano.",
           "Para quem cutuca de longe e quer ficar rico.", ["Ezreal", "Lucian", "Twisted Fate"]),
}

SHARDS = [
    ("Fragmentos de atributos", "Três escolhas pequenas no fim da página: uma de ataque (dano adaptativo, velocidade de ataque ou aceleração), uma de força ou movimento e uma de defesa (vida, tenacidade ou resistência ao lento). Para começar, dano adaptativo + dano adaptativo + vida funciona para quase todo mundo."),
]

HOW = [
    "Escolha uma árvore principal: você pega uma runa grande (a primeira linha) e mais três, uma de cada linha.",
    "Escolha uma árvore secundária diferente: pega duas runas de linhas diferentes.",
    "Por último, os três fragmentos de atributos.",
    "Na dúvida, use a página recomendada do programa (botão Aplicar runas na página do campeão) e vá mudando aos poucos.",
]


def explain(rune_id):
    k = KEYSTONES.get(int(rune_id))
    if not k:
        return None
    return {"simple": k[1], "when": k[2], "examples": k[3]}
