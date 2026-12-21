import threading

import webapp


def test_restaurar_padrao_mantem_lista_e_chaves():
    b = webapp.Backend.__new__(webapp.Backend)  # sem __init__: nada de rede nem threads
    b._lock = threading.RLock()
    b._cfg = {"theme": "neon", "fx": "min", "hotkey": "Ctrl+K", "streamer": True, "weights": {"wr": 2},
              "assist_compact": True, "pool": {"top": ["Garen"]}, "api_key": "x", "riot_id": "a#b", "lang": "en"}
    saved, hk = [], []
    b._save = lambda: saved.append(dict(b._cfg))
    b._start_hotkey = lambda: hk.append(1)
    assert b.prefs_reset() == {"ok": True}
    assert b._cfg == {"pool": {"top": ["Garen"]}, "api_key": "x", "riot_id": "a#b", "lang": "en"}
    assert saved and hk
