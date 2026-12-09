"""Atualização automática: versões, origem do download e soma de verificação."""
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
