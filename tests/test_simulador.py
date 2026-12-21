"""Simulador de draft: a recomendação com os times montados à mão."""

def test_simulador_usa_os_times_montados(monkeypatch):
    import webapp
    b = webapp.Backend.__new__(webapp.Backend)  # sem __init__: nada de rede nem threads
    ids = {"ahri": 103, "zed": 238, "leona": 89, "yasuo": 157}
    nome = {103: "Ahri", 238: "Zed", 89: "Leona", 157: "Yasuo"}
    monkeypatch.setattr(b, "_id", lambda n: ids.get(str(n).lower()), raising=False)
    monkeypatch.setattr(b, "_canon", lambda n: nome.get(ids.get(str(n).lower()), n), raising=False)
    pedidos = []
    monkeypatch.setattr(b, "_compute_session", lambda s: pedidos.append(s) or {"results": []})
    r = b.simulate_draft("middle", ["Leona", "Ninguém"], ["zed"], ["Yasuo"])
    assert r["ok"]
    s = pedidos[0]
    assert s["position"] == "middle" and s["allies"] == ["Leona"] and s["enemies"] == ["Zed"] and s["banned"] == ["Yasuo"]
    assert s["ally_locked"] == ["Leona"]  # no simulador, aliado conta como travado
    assert b.simulate_draft("meio", [], [], [])["ok"] and pedidos[1]["position"] == ""
