"""Builds da comunidade: a página de runas vinda do banco só pode ter ids numéricos."""
import community

BOA = {
    "primary": {"id": 8000, "name": "Precisão"}, "secondary": {"id": 8400, "name": "Determinação"},
    "keystone": {"id": 8010, "name": "Conquistador", "icon": "perk-images/x.png"},
    "primary_runes": [{"id": 9111, "name": "Triunfo"}, {"id": 9104, "name": "Lenda: Espontaneidade"},
                      {"id": 8299, "name": "Até a Morte"}],
    "secondary_runes": [{"id": 8444, "name": "Ossos Revestidos"}, {"id": 8453, "name": "Revitalizar"}],
    "shards": [5008, 5008, 5011],
}


def test_pagina_boa_passa_sem_campos_extras():
    r = community.clean_runes(BOA)
    assert r["keystone"] == {"id": 8010, "name": "Conquistador"}  # "icon" fica de fora
    assert [x["id"] for x in r["primary_runes"]] == [9111, 9104, 8299]
    assert r["shards"] == [5008, 5008, 5011]


def test_ids_em_texto_numerico_viram_inteiros():
    r = community.clean_runes({**BOA, "keystone": {"id": "8010", "name": "x"}})
    assert r["keystone"]["id"] == 8010


def test_injecao_no_id_derruba_a_pagina():
    ataque = {**BOA, "keystone": {"id": '1" onerror="alert(1)', "name": "x"}}
    assert community.clean_runes(ataque) == {}


def test_injecao_em_runa_secundaria_ou_fragmento():
    assert community.clean_runes({**BOA, "secondary_runes": [{"id": 1}, {"id": "<img>"}]}) == {}
    assert community.clean_runes({**BOA, "shards": [5008, "x", 5011]}) == {}


def test_tipos_estranhos():
    for ruim in (None, [], "texto", 5, {"keystone": True}):
        assert community.clean_runes(ruim) == {}
    assert community.clean_runes({**BOA, "keystone": {"id": True}}) == {}
    assert community.clean_runes({**BOA, "keystone": {"id": -5}}) == {}
    assert community.clean_runes({**BOA, "primary_runes": BOA["primary_runes"][:2]}) == {}


def test_nome_longo_e_cortado():
    r = community.clean_runes({**BOA, "keystone": {"id": 8010, "name": "a" * 500}})
    assert len(r["keystone"]["name"]) == 40


def test_fragmentos_faltando_usam_o_padrao():
    r = community.clean_runes({k: v for k, v in BOA.items() if k != "shards"})
    assert r["shards"] == [5008, 5008, 5011]


def test_issue_do_github_leva_o_log_no_fim():
    url = community.github_issue_url("bug", "Travou na seleção", {"view": "pick", "log": "Traceback xyz"})
    assert "Traceback+xyz" in url and "Registro+de+erros" in url


class _Falso(community.Community):
    """Community sem rede: guarda o que seria enviado e devolve linhas prontas."""
    def __init__(self, linhas=()):
        self._session = {"access_token": "t", "user": {"id": "u1", "name": "Eu"}}
        self.enviado, self.linhas = [], list(linhas)

    def _req(self, method, path, body=None, auth=True, prefer=None):
        self.enviado.append((method, path, body))
        if method == "GET":
            return [dict(x) for x in self.linhas] if "/builds?" in path else []
        return [body]


def test_save_build_limpa_as_runas_antes_de_enviar():
    c = _Falso()
    c.save_build({"champion": "Ahri", "title": "Teste", "items": [3089],
                  "runes": {**BOA, "keystone": {"id": '1"><img src=x onerror=alert(1)>'}}})
    assert c.enviado[-1][2]["runes"] == {}


def test_list_builds_limpa_runas_que_ja_estao_no_banco():
    ataque = {"id": "b1", "user_id": "outra", "runes": {**BOA, "keystone": {"id": "x\" onerror=\"1"}}}
    boa = {"id": "b2", "user_id": "u1", "runes": BOA}
    rows = _Falso([ataque, boa]).list_builds()
    assert rows[0]["runes"] == {} and rows[1]["runes"]["keystone"]["id"] == 8010
    assert rows[1]["mine"] and not rows[0]["mine"]


def test_escolha_da_build_salva_para_a_partida():
    from backend.minhasbuilds import pick_build
    geral = {"id": "g", "champion": "Yone", "updated": 1}
    akali = {"id": "a", "champion": "Yone", "vs": ["Akali"], "updated": 2}
    ap = {"id": "m", "champion": "Yone", "tags": ["ap"], "updated": 3}
    bola = {"id": "s", "champion": "Yone", "tags": ["snowball"], "updated": 4}
    dmg = {"Akali": "AP", "Lux": "AP", "Syndra": "AP", "Garen": "AD"}
    todas = [geral, akali, ap, bola]
    assert pick_build(todas, "Yone", "Akali", ["Akali", "Garen"], dmg)["id"] == "a"   # contra o adversário da rota
    assert pick_build(todas, "Yone", "Zed", ["Lux", "Syndra", "Veigar"], {**dmg, "Veigar": "AP"})["id"] == "m"  # time de dano mágico
    assert pick_build(todas, "Yone", "Zed", ["Garen"], dmg)["id"] == "g"  # nada especial: a geral
    assert pick_build([bola], "Yone", "Zed", ["Garen"], dmg) is None  # "acelerar o jogo" só se o jogador escolher
    assert pick_build(todas, "Ahri", "Zed", [], dmg) is None


def test_login_da_comunidade_exige_state(monkeypatch):
    import community
    import pytest
    monkeypatch.setattr(community, "_settings", lambda: ("https://exemplo.supabase.co", "chave"))
    c = community.Community.__new__(community.Community)
    c._pending = None
    url = c.login_url(next(iter(community.PROVIDERS)), "http://127.0.0.1:5000/auth/callback")
    assert "state%3D" in url
    with pytest.raises(community.CommunityError):
        c.finish_login("codigo", "outro-state")
