"""Leitura das respostas do OP.GG (JSON ou o formato compacto com classes)."""
import pytest

import opgg


def test_json_puro_e_com_linha_extra():
    assert opgg.parse_response_text('{"a": [1, 2]}') == {"a": [1, 2]}
    assert opgg.parse_response_text('[1, 2]\nOP.GG page: https://op.gg') == [1, 2]


def test_formato_compacto_com_classes():
    texto = "class Champ: id, name, win_rate\nclass Page: champs, patch\nPage([Champ(1, \"Annie\", 0.51), Champ(2, \"Olaf\", 0.49)], \"16.1\")"
    r = opgg.parse_response_text(texto)
    assert r["patch"] == "16.1"
    assert r["champs"][0] == {"id": 1, "name": "Annie", "win_rate": 0.51}
    assert r["champs"][1]["name"] == "Olaf"


def test_compacto_valores_especiais_e_campos_a_mais():
    r = opgg.parse_response_text("class X: a, b\nX(None, True, -3, 1e2, \"aspas \\\"dentro\\\"\")")
    assert r == {"a": None, "b": True, "_2": -3, "_3": 100.0, "_4": 'aspas "dentro"'}


def test_compacto_vazio_e_invalido():
    assert opgg.parse_response_text("class X: a\n") == {}
    with pytest.raises(opgg.OPGGError):
        opgg.parse_response_text("X(1 2)")


def test_opgg_name():
    assert opgg.opgg_name("Lee Sin") == "LEE_SIN"
    assert opgg.opgg_name("Kha'Zix") == "KHAZIX"
    assert opgg.opgg_name("Nunu & Willump") == "NUNU_WILLUMP"


def test_comfort_from():
    assert opgg.comfort_from(0, 0) == 1
    assert opgg.comfort_from(100, 70) == 5
    assert opgg.comfort_from(100, 30) == 3  # muita experiência, desempenho ruim
    assert 1 <= opgg.comfort_from(10, 5) <= 5
