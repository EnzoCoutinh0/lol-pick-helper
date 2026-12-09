"""
Ponto de entrada do LoL Pick Helper.

Abre a interface nova (HTML). Se o computador não tiver o componente
necessário (Microsoft Edge WebView2), abre a interface clássica.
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
        try:
            raise exc
        except BaseException:
            core.log_error("erro não tratado")
    sys.excepthook = hook
    threading.excepthook = lambda a: hook(a.exc_type, a.exc_value, a.exc_traceback) \
        if a.exc_type is not SystemExit else None


def main():
    core.setup_logging()
    core.log.info("abrindo o programa")
    _crash_logging()
    try:
        import webapp
    except Exception:
        _log_error()
        return _classic()
    try:
        webapp.run()
    except Exception:
        _log_error()
        _classic()


def _classic():
    """A janela do programa não abriu (quase sempre falta o Microsoft Edge WebView2): avisa como resolver."""
    import ctypes
    import webbrowser
    msg = ("A janela do LoL Pick Helper não conseguiu abrir.\n\n"
           "Quase sempre é porque falta o Microsoft Edge WebView2 Runtime no Windows. "
           "Clique em OK para abrir a página de download, instale e abra o programa de novo.\n\n"
           "Detalhes do erro: %APPDATA%\\LoLPickHelper\\log.txt")
    if ctypes.windll.user32.MessageBoxW(None, msg, "LoL Pick Helper", 0x31) == 1:  # OK/Cancelar, ícone de aviso
        webbrowser.open("https://developer.microsoft.com/microsoft-edge/webview2/")


def _log_error():
    core.log_error("interface")


if __name__ == "__main__":
    main()
