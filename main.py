"""
Ponto de entrada do LoL Pick Helper.

Abre a interface nova (HTML). Se o computador não tiver o componente
necessário (Microsoft Edge WebView2), abre a interface clássica.
"""
import traceback

import core


def main():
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
    import app
    app.App().mainloop()


def _log_error():
    try:
        import os
        with open(os.path.join(core.data_dir(), "erro_interface.log"), "a", encoding="utf-8") as f:
            f.write(traceback.format_exc() + "\n")
    except OSError:
        pass


if __name__ == "__main__":
    main()
