"""Guarda contra regressão: imagens montadas com dados sempre passam por esc()."""
import os
import re

UI = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "ui")
ATTR = re.compile(r'(?:src|data-main|data-alt)="([^"]*)"')


def _arquivos():
    for nome in sorted(os.listdir(UI)):
        if nome.endswith((".html", ".js")):
            with open(os.path.join(UI, nome), encoding="utf-8") as f:
                yield nome, f.read()


def _placeholders(valor):
    """Início de cada ${...} de primeiro nível (os de dentro de um esc(`...`) já estão cobertos)."""
    i, depth = 0, 0
    while i < len(valor):
        if valor.startswith("${", i):
            if depth == 0:
                yield valor[i + 2:]
            depth += 1
            i += 2
            continue
        if valor[i] == "{" and depth:
            depth += 1
        elif valor[i] == "}" and depth:
            depth -= 1
        i += 1


def test_src_com_template_sempre_escapado():
    problemas = []
    for nome, texto in _arquivos():
        for n, linha in enumerate(texto.splitlines(), 1):
            for valor in ATTR.findall(linha):
                for depois in _placeholders(valor):
                    if not depois.startswith("esc("):
                        problemas.append(f"{nome}:{n}: {valor[:80]}")
    assert not problemas, "src/data-main sem esc():\n" + "\n".join(problemas)


def test_small_icon_codifica_o_id():
    texto = dict(_arquivos()).get("index.html") or ""
    corpo = texto[texto.index("function smallIcon"):][:600]
    assert "encodeURIComponent(id)" in corpo
