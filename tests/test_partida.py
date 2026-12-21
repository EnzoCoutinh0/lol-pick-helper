"""Rotas estimadas quando a partida não informa (bots, personalizadas, às cegas)."""
import types

import webapp

ROLES = {1: ["top"], 2: ["jungle"], 3: ["middle"], 4: ["bottom"], 5: ["utility"], 6: ["middle", "top"]}


def _fake():
    b = types.SimpleNamespace(API_POS=webapp.Backend.API_POS, _ingame={"position": ""})
    ids = {"A": 1, "B": 2, "C": 3, "D": 4, "E": 5, "F": 6}
    b._id = lambda n: ids.get(n)
    b._roles = lambda cid: ROLES.get(cid, [])
    return b


def _d(champs_blue, champs_red, me="C"):
    pl = [{"championName": c, "riotIdGameName": c, "team": "ORDER", "position": ""} for c in champs_blue]
    pl += [{"championName": c, "riotIdGameName": c + "x", "team": "CHAOS", "position": ""} for c in champs_red]
    return {"activePlayer": {"riotIdGameName": me}, "allPlayers": pl}


def test_preenche_rotas_sem_repetir():
    d = _d(["A", "B", "C", "D", "E"], ["F", "C", "A", "D", "E"])
    assert webapp.Backend._fill_positions(_fake(), d) is True
    for team in ("ORDER", "CHAOS"):
        pos = [p["position"] for p in d["allPlayers"] if p["team"] == team]
        assert sorted(pos) == sorted(webapp.Backend.API_POS.values())
    red = {p["championName"]: p["position"] for p in d["allPlayers"] if p["team"] == "CHAOS"}
    assert red["C"] == "MIDDLE" and red["A"] == "TOP"  # quem só joga numa rota fica com ela


def test_usa_a_rota_da_selecao():
    b = _fake()
    b._ingame = {"position": "utility"}
    d = _d(["A", "B", "C", "D", "E"], ["A", "B", "C", "D", "E"])
    webapp.Backend._fill_positions(b, d)
    me = next(p for p in d["allPlayers"] if p["riotIdGameName"] == "C")
    assert me["position"] == "UTILITY"


def test_partida_normal_fica_como_esta():
    d = _d(["A"], ["B"])
    for p in d["allPlayers"]:
        p["position"] = "TOP"
    assert webapp.Backend._fill_positions(_fake(), d) is False


def test_farm_esperado_segue_o_tempo_de_jogo():
    import livegame
    assert livegame.expected_cs(7.0, 60) == 0           # antes das tropas
    assert livegame.expected_cs(7.0, 10 * 60) == 57     # fase de rotas: 7 * 0,92 * 8,9 min
    tarde, cedo = livegame.expected_cs(7.0, 20 * 60) - livegame.expected_cs(7.0, 15 * 60), livegame.expected_cs(7.0, 10 * 60) - livegame.expected_cs(7.0, 5 * 60)
    assert tarde > cedo  # depois dos 14 min o ritmo sobe
