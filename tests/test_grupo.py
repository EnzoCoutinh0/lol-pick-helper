"""Detecção do seu grupo (duo/squad) no lobby e na seleção de campeões."""
import core

ID2NAME = {1: "Annie", 2: "Ahri", 3: "Ashe"}


def test_membros_do_lobby_sem_voce():
    lobby = {"members": [{"puuid": "eu", "gameName": "Eu"}, {"puuid": "a", "gameName": "Amigo", "gameTag": "BR1", "summonerId": 7},
                         {"puuid": ""}]}
    assert core.party_members(lobby, "eu") == [{"puuid": "a", "sid": 7, "name": "Amigo#BR1"}]


def test_amigo_no_seu_time_com_rota_e_campeao():
    party = [{"puuid": "a", "sid": 7, "name": "Amigo#BR1"}, {"puuid": "b", "sid": 8, "name": "Outro"}]
    s = {"localPlayerCellId": 0, "myTeam": [
        {"cellId": 0, "puuid": "eu", "championId": 1},
        {"cellId": 1, "puuid": "a", "assignedPosition": "utility", "championId": 0, "championPickIntent": 2},
        {"cellId": 2, "puuid": "x", "summonerId": 8, "assignedPosition": "top", "championId": 3},
        {"cellId": 3, "puuid": "z"}]}
    out = core.party_in_session(s, party, ID2NAME)
    assert [f["name"] for f in out] == ["Amigo", "Outro"]
    assert out[0]["champ"] == "Ahri" and out[0]["locked"] is False and out[0]["position"] == "utility"
    assert out[1]["champ"] == "Ashe" and out[1]["locked"] is True


def test_sem_grupo():
    assert core.party_in_session({"myTeam": [{"cellId": 1, "puuid": "a"}]}, [], ID2NAME) == []
