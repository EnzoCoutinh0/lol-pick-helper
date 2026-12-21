"""
Ponto de entrada do LoL Pick Helper.

Abre a interface (HTML no Microsoft Edge WebView2). Se não abrir, explica
o que falta no Windows e como resolver.
"""

import core


def _crash_logging():
    """Registra em log.txt qualquer erro não tratado; travamentos do Python vão para travamento.log."""
    import os
    import sys
    import threading
    try:
        import faulthandler
        f = open(os.path.join(core.data_dir(), "travamento.log"), "a", encoding="utf-8")
        faulthandler.enable(file=f, all_threads=True)
        _crash_logging.f = f  # mantém o arquivo aberto
    except Exception:
        pass

    def hook(exc_type, exc, tb):
        core.log.error("erro não tratado", exc_info=(exc_type, exc, tb))
    sys.excepthook = hook
    threading.excepthook = lambda a: hook(a.exc_type, a.exc_value, a.exc_traceback) \
        if a.exc_type is not SystemExit else None


def main():
    core.setup_logging()
    core.log.info("abrindo o programa")
    _crash_logging()
    import webview2
    try:
        import webapp
        webapp.run()
    except webview2.Falta as e:
        core.log.warning("a janela não abriu: %s", e)
        _avisar(e.componente)
    except Exception:
        _log_error()
        _avisar("erro")


LOG = "%APPDATA%\\LoLPickHelper\\log.txt"
AVISOS = {
    "webview2": (
        "Falta o Microsoft Edge WebView2 Runtime, que desenha a janela do programa.\n\n"
        "Windows customizados (Tiny11, Atlas, ReviOS e parecidos) costumam removê-lo junto com o Edge.\n\n"
        "Clique em OK para abrir a página de download. Baixe o \"Evergreen Standalone Installer\" x64 "
        "(o instalador completo, que não depende do Edge Update), instale e abra o programa de novo.",
        "https://developer.microsoft.com/microsoft-edge/webview2/#download"),
    "webview2_quebrado": (
        "O Microsoft Edge WebView2, que desenha a janela do programa, está quebrado neste Windows: "
        "ele aparece como instalado, mas os arquivos foram apagados (comum em Windows customizados "
        "como Tiny11, Atlas e ReviOS).\n\n"
        "Clique em OK para baixar o instalador mais novo do LoL Pick Helper. Rode ele de novo: "
        "ele limpa o registro velho e reinstala o WebView2 (o Windows vai pedir permissão de administrador).",
        "https://github.com/EnzoCoutinh0/lol-pick-helper/releases/latest"),
    "dotnet": (
        "Falta o .NET Framework 4.8, que o programa usa para abrir a janela.\n\n"
        "Windows customizados (Tiny11, Atlas, ReviOS e parecidos) às vezes o removem.\n\n"
        "Clique em OK para abrir a página de download, instale o .NET Framework 4.8.1 (Runtime) "
        "e abra o programa de novo.",
        "https://dotnet.microsoft.com/download/dotnet-framework/net481"),
    "erro": (
        "A janela do LoL Pick Helper não conseguiu abrir.\n\n"
        "Clique em OK para abrir a pasta com o registro do erro (log.txt e travamento.log) "
        "e mande esses arquivos para o desenvolvedor.",
        None),
}


def _avisar(componente):
    """A janela não abriu: diz o que falta no Windows e abre o download (ou a pasta do log)."""
    import ctypes
    import os
    import webbrowser
    texto, url = AVISOS[componente]
    msg = texto + "\n\nDetalhes: " + LOG
    if os.name != "nt":
        print(msg)
        return
    if ctypes.windll.user32.MessageBoxW(None, msg, "LoL Pick Helper", 0x31) != 1:  # OK/Cancelar, ícone de aviso
        return
    if url:
        webbrowser.open(url)
    else:
        os.startfile(core.data_dir())


def _log_error():
    core.log_error("interface")


if __name__ == "__main__":
    main()
