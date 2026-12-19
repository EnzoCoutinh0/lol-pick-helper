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


def _gs():
    return {"gameData": {"queue": {"id": 420, "gameMode": "CLASSIC"}, "teamOne": [
        {"puuid": "eu", "championId": 1, "teamParticipantId": 5, "selectedPosition": "BOTTOM"},
        {"puuid": "a", "championId": 2, "teamParticipantId": 5, "selectedPosition": "UTILITY", "gameName": "Amigo"},
        {"puuid": "c", "championId": 3, "teamParticipantId": 9}], "teamTwo": []}, "map": {"id": 11}}


def test_grupo_pelo_gameflow():
    assert [m["puuid"] for m in core.premades_from_gameflow(_gs(), "eu")] == ["a"]
    assert core.premades_from_gameflow(_gs(), "c") == []


def test_amigos_na_partida():
    info = core.ingame_info(_gs(), ("eu", ""), ID2NAME, [{"puuid": "c", "name": "Outro"}])
    assert sorted(f["champion"] for f in info["friends"]) == ["Ahri", "Ashe"]
    ahri = next(f for f in info["friends"] if f["champion"] == "Ahri")
    assert ahri["position"] == "utility" and ahri["name"] == "Amigo"
