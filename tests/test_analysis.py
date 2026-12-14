"""Análise das partidas: posição no mapa, padrões nas derrotas e comparação com a média."""
import analysis


def test_lane_of_point():
    assert analysis.lane_of_point(7400, 7400) == "middle"
    assert analysis.lane_of_point(1000, 9000) == "top"
    assert analysis.lane_of_point(9000, 1000) == "bottom"
    assert analysis.lane_of_point(4000, 9500) is None  # selva
    assert analysis.lane_of_point(None, 5) is None


def test_loss_patterns_conta_so_derrotas_e_repetidos():
    jogos = [{"win": False, "moments": [{"k": "deathobj"}], "notes": [{"k": "cs10"}]},
             {"win": False, "moments": [{"k": "deathobj"}, {"k": "deathobj"}], "notes": []},
             {"win": False, "moments": [{"k": "roambad"}], "notes": []},
             {"win": False, "moments": [], "notes": []},
             {"win": True, "moments": [{"k": "cs10"}], "notes": []}, None]
    r = analysis.loss_patterns(jogos)
    assert r["of"] == 4
    assert [p["k"] for p in r["patterns"]] == ["deathobj"]  # só o que se repete (2+) com mais de 3 derrotas
    assert r["patterns"][0]["count"] == 2
    assert analysis.loss_patterns([{"win": True}]) == {"of": 0, "patterns": []}


def test_compare_com_a_media():
    hist = [{"id": i, "pos": "middle", "champ": "Ahri", "win": i % 2 == 0, "dur": 1800, "k": 5, "d": 5, "a": 5,
             "cs": 180, "gold": 9000, "dmg": 18000, "vision": 18, "kp": 0.5} for i in range(1, 7)]
    jogo = {**hist[0], "id": 99, "cs": 270, "d": 1}
    r = analysis.compare(jogo, hist)
    rows = {x["k"]: x for x in r["rows"]}
    assert rows["cs"]["value"] == 9.0 and rows["cs"]["avg"] == 6.0 and rows["cs"]["trend"] == "good"
    assert rows["deaths"]["trend"] == "good"  # menos mortes é melhor
    assert rows["gold"]["trend"] == "same"
    assert r["n"] == 6 and r["nChamp"] == 6 and r["champWr"] == 50


def test_calendario_de_dias_jogados():
    import datetime as dt
    import mymatches
    hoje = dt.datetime(2026, 12, 13, 20, 0).timestamp()
    dia = lambda n, h=20: (dt.datetime(2026, 12, 13, h, 0) - dt.timedelta(days=n)).timestamp()
    jogos = [(dia(0), True, 30), (dia(0, 21), False, 25), (dia(1), True, 32), (dia(2), True, 28),
             (dia(5), False, 35), (dia(6), True, 30), (dia(7), True, 30), (dia(8), True, 30), (dia(400), True, 30)]
    c = mymatches.calendar(jogos, now=hoje, days=182)
    assert c["games"] == 8 and c["daysPlayed"] == 7
    assert c["streak"] == 3 and c["bestStreak"] == 4   # hoje, ontem e anteontem; antes 4 dias seguidos
    assert c["days"]["2026-12-13"] == {"g": 2, "w": 1, "m": 55}
    assert c["perDay"] == round(8 / 7, 1)
