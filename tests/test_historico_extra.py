"""Sequências, adversários difíceis, marcos e exportação do histórico."""
from backend.cliente import history_csv, history_insights


def _row(result, lane="Zed", followed=False, ts=1_700_000_000):
    return {"ts": ts, "posLabel": "Mid", "result": result, "followed": followed, "length": 1800,
            "recommended": {"name": "Ahri"}, "picked": {"name": "Ahri"}, "lane": {"name": lane, "alias": lane}, "kda": [5, 2, 7], "cs": 210}


def test_sequencia_e_maior_sequencia():
    rows = [_row("win"), _row("win"), _row("win"), _row("loss"), _row("remake"), _row("loss")]
    r = history_insights(rows)
    assert r["streak"] == {"kind": "loss", "n": 2}  # remake não quebra nem conta
    assert r["bestWinStreak"] == 3


def test_adversario_que_mais_vence():
    rows = [_row("loss", "Zed"), _row("loss", "Zed"), _row("win", "Zed"), _row("loss", "Yasuo"), _row("win", "Yasuo")]
    r = history_insights(rows)
    assert [n["name"] for n in r["nemesis"]] == ["Zed"]  # Yasuo tem menos de 3 partidas


def test_marcos():
    r = history_insights([_row("win") for _ in range(10)])
    feitos = {m["label"] for m in r["milestones"] if m["done"]}
    assert {"10 partidas registradas", "10 vitórias", "3 vitórias seguidas", "10 vitórias seguidas"} <= feitos
    assert "50 partidas registradas" not in feitos


def test_csv_com_ponto_e_virgula():
    linhas = history_csv([_row("win", followed=True)]).splitlines()
    assert linhas[0].startswith("Data;Rota;Recomendado")
    assert ";Ahri;Ahri;Zed;sim;Vitória;5/2/7;210;30" in linhas[1]


def _jogo(ts, win, queue=420, mates=()):
    return {"ts": ts, "win": win, "queue": queue, "k": 5, "d": 2, "a": 5, "cs": 180, "dur": 1800, "champ": 1, "pos": "middle",
            "mates": [{"puuid": p, "name": p + "#BR1"} for p in mates]}


def test_filtro_de_fila_e_duo():
    import mymatches
    jogos = [_jogo(1, True, 420, ["amigo"]), _jogo(2, True, 420, ["amigo"]), _jogo(3, False, 480, ["amigo"]), _jogo(4, False, 400)]
    assert len(mymatches.filter_queue(jogos, "ranked")) == 2
    assert len(mymatches.filter_queue(jogos, None)) == 4
    d = mymatches.duo_split(jogos)
    assert d["with"] == {"games": 3, "wr": 67} and d["solo"] == {"games": 1, "wr": 0} and d["names"] == ["amigo"]


def test_resumo_da_semana():
    import datetime
    import time
    import mymatches
    agora = time.mktime(datetime.datetime(2026, 12, 23, 12).timetuple())  # quarta-feira
    jogos = [_jogo(agora - 3600, True), _jogo(agora - 7 * 86400, False)]
    w = mymatches.week_summary(jogos, now=agora)
    assert w["this"]["games"] == 1 and w["this"]["wr"] == 100 and w["last"]["games"] == 1 and w["last"]["wr"] == 0


def test_blocos_do_conjunto_de_itens():
    from backend.cliente import item_set_blocks
    page = {"starter_list": [{"items": [{"id": 1056}, {"id": 2003}]}], "core_list": [{"items": [{"id": 6655}, {"id": 3020}]}],
            "boots_list": [{"items": [{"id": 3020}]}], "fourth_list": [{"id": 3089}, {"id": 3135}]}
    b = item_set_blocks(page)
    assert [x["type"] for x in b] == ["Itens iniciais", "Itens principais", "Quarto item"]  # bota repetida não vira bloco
    assert b[2]["items"] == [{"id": "3089", "count": 1}, {"id": "3135", "count": 1}]
