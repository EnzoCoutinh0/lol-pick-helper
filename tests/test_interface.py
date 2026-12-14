"""Guarda contra regressão: imagens montadas com dados sempre passam por esc()."""
import os
import re

UI = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "ui")
ATTR = re.compile(r'(?:src|data-main|data-alt)="([^"]*)"')


def _arquivos():
    for pasta in (UI, os.path.join(UI, "js")):
        for nome in sorted(os.listdir(pasta)):
            if nome.endswith((".html", ".js")):
                with open(os.path.join(pasta, nome), encoding="utf-8") as f:
                    yield os.path.relpath(os.path.join(pasta, nome), UI), f.read()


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
    texto = "\n".join(t for _, t in _arquivos())
    corpo = texto[texto.index("function smallIcon"):][:600]
    assert "encodeURIComponent(id)" in corpo


def test_index_carrega_o_css_e_os_scripts_que_existem():
    with open(os.path.join(UI, "index.html"), encoding="utf-8") as f:
        html = f.read()
    refs = re.findall(r'<(?:script|link)[^>]+(?:src|href)="([^"]+)"', html)
    assert "app.css" in refs and "js/base.js" in refs
    for ref in refs:
        assert os.path.isfile(os.path.join(UI, ref)), ref


def test_ninguem_usa_scroll_into_view():
    """scrollIntoView rola também a área principal (sem barra de rolagem) e a tela trava: use scrollToEl()."""
    usos = [nome for nome, texto in _arquivos() if nome.startswith("js") and ".scrollIntoView(" in texto]
    assert not usos, usos
