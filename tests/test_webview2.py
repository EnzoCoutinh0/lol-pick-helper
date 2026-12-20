import os

import pytest

import webview2


def _runtime(base, versao):
    pasta = base / versao
    pasta.mkdir(parents=True)
    (pasta / webview2.EXE).write_bytes(b"")
    return str(pasta)


def test_pasta_runtime_escolhe_a_versao_mais_nova(tmp_path):
    base = tmp_path / "EdgeWebView" / "Application"
    _runtime(base, "120.0.2210.91")
    nova = _runtime(base, "131.0.2903.112")
    (base / "SetupMetrics").mkdir()  # pastas que não são versão ficam de fora
    assert webview2.pasta_runtime([str(base)]) == nova


def test_pasta_runtime_ignora_versao_antiga_demais_e_pasta_sem_exe(tmp_path):
    base = tmp_path / "Application"
    _runtime(base, "80.0.1.0")
    (base / "131.0.2903.112").mkdir()
    assert webview2.pasta_runtime([str(base), str(tmp_path / "nao-existe")]) is None


def test_pasta_runtime_versao_fixa_ao_lado_do_programa(tmp_path):
    fixa = tmp_path / "WebView2"
    fixa.mkdir()
    (fixa / webview2.EXE).write_bytes(b"")
    assert webview2.pasta_runtime([str(fixa)]) == str(fixa)


@pytest.fixture
def windows(monkeypatch):
    monkeypatch.setattr(os, "name", "nt")


def test_preparar_usa_a_pasta_quando_o_registro_foi_apagado(windows, monkeypatch, tmp_path):
    monkeypatch.setattr(webview2, "dotnet_release", lambda: 533325)
    monkeypatch.setattr(webview2, "registro_ok", lambda: False)
    monkeypatch.setattr(webview2, "pasta_runtime", lambda: str(tmp_path))
    settings = {"WEBVIEW2_RUNTIME_PATH": None}
    assert webview2.preparar(settings) == str(tmp_path)
    assert settings["WEBVIEW2_RUNTIME_PATH"] == str(tmp_path)


def test_preparar_nao_mexe_quando_o_registro_basta(windows, monkeypatch):
    monkeypatch.setattr(webview2, "dotnet_release", lambda: 533325)
    monkeypatch.setattr(webview2, "registro_ok", lambda: True)
    settings = {"WEBVIEW2_RUNTIME_PATH": None}
    assert webview2.preparar(settings) is None
    assert settings["WEBVIEW2_RUNTIME_PATH"] is None


def test_preparar_sem_webview2(windows, monkeypatch):
    monkeypatch.setattr(webview2, "dotnet_release", lambda: 533325)
    monkeypatch.setattr(webview2, "registro_ok", lambda: False)
    monkeypatch.setattr(webview2, "pasta_runtime", lambda: None)
    with pytest.raises(webview2.Falta) as e:
        webview2.preparar({"WEBVIEW2_RUNTIME_PATH": None})
    assert e.value.componente == "webview2"


def test_preparar_sem_dotnet(windows, monkeypatch):
    monkeypatch.setattr(webview2, "dotnet_release", lambda: 0)
    monkeypatch.setattr(webview2, "registro_ok", lambda: True)
    with pytest.raises(webview2.Falta) as e:
        webview2.preparar({"WEBVIEW2_RUNTIME_PATH": None})
    assert e.value.componente == "dotnet"


def test_main_tem_aviso_para_cada_falta():
    import main
    assert {"webview2", "webview2_quebrado", "dotnet", "erro"} <= set(main.AVISOS)


def test_registro_sem_os_arquivos_conta_como_quebrado(monkeypatch, tmp_path):
    monkeypatch.setattr(webview2, "versoes_no_registro", lambda: ["131.0.2903.112"])
    monkeypatch.setattr(webview2, "_bases", lambda: [str(tmp_path)])
    assert not webview2.registro_ok()
    assert webview2.registro_quebrado()
    _runtime(tmp_path, "131.0.2903.112")
    assert webview2.registro_ok()
    assert not webview2.registro_quebrado()


def test_preparar_avisa_webview2_quebrado(windows, monkeypatch):
    monkeypatch.setattr(webview2, "dotnet_release", lambda: 533325)
    monkeypatch.setattr(webview2, "versoes_no_registro", lambda: ["131.0.2903.112"])
    monkeypatch.setattr(webview2, "_bases", lambda: [])
    with pytest.raises(webview2.Falta) as e:
        webview2.preparar({"WEBVIEW2_RUNTIME_PATH": None})
    assert e.value.componente == "webview2_quebrado"


def test_modo_sem_gpu_pela_linha_de_comando_ou_pela_marca(monkeypatch, tmp_path):
    monkeypatch.setattr(webview2, "_marca_sem_gpu", lambda: str(tmp_path / "marca"))
    assert not webview2.modo_sem_gpu(["app.exe"])
    assert webview2.modo_sem_gpu(["app.exe", "--sem-gpu"])
    webview2.lembrar_sem_gpu()
    assert webview2.modo_sem_gpu(["app.exe"])


def test_aplicar_sem_gpu_mantem_os_argumentos_do_pywebview():
    env = {}
    webview2.aplicar_sem_gpu(env)
    args = env["WEBVIEW2_ADDITIONAL_BROWSER_ARGUMENTS"]
    assert "--disable-gpu" in args and "--allow-file-access-from-files" in args


def test_comando_reabrir():
    assert webview2.comando_reabrir(["C:/app/LoLPickHelper.exe", "--minimized"], "C:/app/LoLPickHelper.exe", True) == \
        ["C:/app/LoLPickHelper.exe", "--minimized", "--sem-gpu"]
    cmd = webview2.comando_reabrir(["main.py", "--sem-gpu"], "python", False)
    assert cmd[0] == "python" and cmd[1].endswith("main.py") and cmd.count("--sem-gpu") == 1
