"""Registro de erros (log.txt)."""
import os

import core


def _log():
    path = os.path.join(core.data_dir(), core.LOG_FILE)
    for h in core.log.handlers:
        h.flush()
    with open(path, encoding="utf-8") as f:
        return f.read()


def test_log_swallowed_registra_uma_vez_por_lugar():
    def falha():
        try:
            raise ZeroDivisionError("teste-repetido")
        except ZeroDivisionError:
            core.log_swallowed()
    for _ in range(5):
        falha()
    assert _log().count("seguiu em frente depois de ZeroDivisionError: teste-repetido") == 1


def test_log_error_e_log_tail_sem_nome_do_usuario():
    try:
        raise ValueError(r'File "C:\Users\Fulano\AppData\Roaming\x.py"')
    except ValueError:
        core.log_error("teste do tail")
    tail = core.log_tail()
    assert "teste do tail" in tail
    assert "Fulano" not in tail and r"C:\Users\<usuario>" in tail
