"""Atualização automática: versões, origem do download e soma de verificação."""
import os

import core
import webapp

B = webapp.Backend


def test_version_tuple():
    assert B._version_tuple("v5.10.0") > B._version_tuple("5.9.1")
    assert B._version_tuple("5.9.0") == (5, 9, 0)
    assert B._version_tuple("") == (0,)


def test_so_baixa_de_releases_deste_repositorio():
    ok = f"https://github.com/{core.UPDATE_REPO}/releases/download/v5.9.1/LoLPickHelper-Setup-5.9.1.exe"
    assert B._update_url_ok(ok)
    for ruim in (None, "", ok.replace("https:", "http:"),
                 "https://github.com/outra-pessoa/lol-pick-helper/releases/download/v1/x.exe",
                 "https://evil.example/" + core.UPDATE_REPO + "/releases/download/x.exe",
                 "https://github.com.evil.example/" + core.UPDATE_REPO + "/releases/download/x.exe"):
        assert not B._update_url_ok(ruim)


def test_sha256sums():
    h = "a" * 64
    texto = f"{'b' * 64}  outro.exe\r\n{h.upper()}  LoLPickHelper-Setup-5.9.1.exe\n"
    assert B._expected_sha256(texto, "LoLPickHelper-Setup-5.9.1.exe") == h
    assert B._expected_sha256(f"{h} *LoLPickHelper-Setup-5.9.1.exe", "lolpickhelper-setup-5.9.1.exe") == h
    assert B._expected_sha256(texto, "nao-existe.exe") is None
    assert B._expected_sha256("lixo", "x.exe") is None
    assert B._expected_sha256(f"{'a' * 63}  x.exe", "x.exe") is None


class _Resp:
    def __init__(self, data):
        self.data, self.pos = data, 0

    def read(self, n=-1):
        n = len(self.data) - self.pos if n < 0 else n
        out = self.data[self.pos:self.pos + n]
        self.pos += len(out)
        return out

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False


def _backend_com_update(monkeypatch, tmp_path, instalador, soma):
    import hashlib
    import tempfile
    import urllib.request
    base = f"https://github.com/{core.UPDATE_REPO}/releases/download/v9.9.9/"
    respostas = {base + "LoLPickHelper-Setup-9.9.9.exe": instalador,
                 base + "SHA256SUMS.txt": f"{soma or hashlib.sha256(instalador).hexdigest()}  LoLPickHelper-Setup-9.9.9.exe\n".encode()}
    monkeypatch.setattr(urllib.request, "urlopen", lambda req, timeout=0: _Resp(respostas[req.full_url]))
    monkeypatch.setattr(tempfile, "gettempdir", lambda: str(tmp_path))
    # no Windows o atualizador executa o instalador: aqui só anota o que seria executado
    import backend.atualizacao as atu
    executados = []
    monkeypatch.setattr(atu.subprocess, "Popen", lambda args, **kw: executados.append(args))
    monkeypatch.setattr(atu.threading, "Timer", lambda *a, **kw: type("T", (), {"start": lambda self: None})())
    b = B.__new__(B)  # sem __init__: só o que o atualizador usa
    b._window = None
    b._executados = executados
    b._update = {"version": "9.9.9/../x", "url": base + "LoLPickHelper-Setup-9.9.9.exe", "name": "LoLPickHelper-Setup-9.9.9.exe",
                 "sums_url": base + "SHA256SUMS.txt", "state": "available"}
    return b


def test_instalador_que_confere_e_mantido(monkeypatch, tmp_path):
    b = _backend_com_update(monkeypatch, tmp_path, b"MZ instalador de verdade", None)
    r = b.install_update()
    assert r["ok"], r
    arquivos = [p.name for p in tmp_path.iterdir()]
    assert arquivos == ["LoLPickHelper-Setup-9.9.9..x.exe"]  # versão sem barras no nome do arquivo
    if os.name == "nt":
        assert b._executados and b._executados[0][0] == str(tmp_path / arquivos[0])


def test_instalador_que_nao_confere_e_apagado(monkeypatch, tmp_path):
    b = _backend_com_update(monkeypatch, tmp_path, b"MZ instalador trocado", "0" * 64)
    r = b.install_update()
    assert not r["ok"] and "não confere" in r["msg"]
    assert list(tmp_path.iterdir()) == []
    assert b._executados == []
    assert b._update["state"] == "available"


def test_sem_soma_de_verificacao_nao_baixa(monkeypatch, tmp_path):
    b = _backend_com_update(monkeypatch, tmp_path, b"x", None)
    b._update["sums_url"] = None
    r = b.install_update()
    assert not r["ok"] and "soma de verificação" in r["msg"]
