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
