"""Janela principal: atalho global, aparência e idioma."""
import json
import os
import sys
import threading
import time
import urllib.error
import urllib.request
import urllib.parse

import core
import sources


class JanelaMixin:
    # ---- atalho global para mostrar/esconder a janela ---------------------------
    HK_MODS = {"CTRL": 0x2, "ALT": 0x1, "SHIFT": 0x4, "WIN": 0x8}

    @classmethod
    def _parse_hotkey(cls, text):
        parts = [p.strip().upper() for p in str(text or "").split("+") if p.strip()]
        mods, vk = 0, None
        for p in parts:
            if p in cls.HK_MODS:
                mods |= cls.HK_MODS[p]
            elif len(p) == 1 and p.isalnum():
                vk = ord(p)
            elif p.startswith("F") and p[1:].isdigit() and 1 <= int(p[1:]) <= 12:
                vk = 0x6F + int(p[1:])
            else:
                return None
        return (mods, vk) if vk and (mods or 0x70 <= vk <= 0x7B) else None

    def _start_hotkey(self):
        if sys.platform != "win32":
            return
        import ctypes
        from ctypes import wintypes
        old = getattr(self, "_hk_thread_id", None)
        if old:
            ctypes.windll.user32.PostThreadMessageW(old, 0x0012, 0, 0)  # WM_QUIT
            self._hk_thread_id = None
            th = getattr(self, "_hk_thread", None)
            if th is not None:
                th.join(timeout=1)  # espera soltar o atalho antigo (senão o novo "já está em uso")
        text = self._cfg.get("hotkey", "Ctrl+Shift+L")
        parsed = self._parse_hotkey(text) if self._cfg.get("hotkey_on", True) else None
        self._hk_error = None
        if not parsed:
            return

        def loop():
            u32 = ctypes.windll.user32
            self._hk_thread_id = ctypes.windll.kernel32.GetCurrentThreadId()
            if not u32.RegisterHotKey(None, 1, parsed[0] | 0x4000, parsed[1]):  # MOD_NOREPEAT
                self._hk_error = f"O atalho {text} já está sendo usado por outro programa."
                self._hk_thread_id = None
                return
            msg = wintypes.MSG()
            while u32.GetMessageW(ctypes.byref(msg), None, 0, 0) > 0:
                if msg.message == 0x0312:  # WM_HOTKEY
                    self._toggle_window()
            u32.UnregisterHotKey(None, 1)

        self._hk_thread = threading.Thread(target=loop, daemon=True)
        self._hk_thread.start()

    def _toggle_window(self):
        import ctypes
        win = self._window
        if win is None:
            return
        u32 = ctypes.windll.user32
        hwnd = u32.FindWindowW(None, core.APP_NAME)
        try:
            if getattr(self, "_win_state", "normal") != "minimized" and hwnd and u32.GetForegroundWindow() == hwnd:
                win.minimize()
                return
            if getattr(self, "_win_state", "normal") == "minimized":
                self._bring_front()
            if hwnd:
                u32.ShowWindow(hwnd, 5)
                u32.SetForegroundWindow(hwnd)
        except Exception:
            core.log_error("atalho da janela")

    def set_hotkey(self, text, on=True):
        if on and not self._parse_hotkey(text):
            return {"ok": False, "msg": "Use uma combinação como Ctrl+Shift+L (com Ctrl, Alt ou Shift e uma letra, número ou F1–F12)."}
        with self._lock:
            self._cfg["hotkey"] = text
            self._cfg["hotkey_on"] = bool(on)
            self._save()
        self._start_hotkey()
        time.sleep(0.3)
        return {"ok": not self._hk_error, "msg": self._hk_error or ""}

    def _safe(self, fn):
        try:
            return fn()
        except Exception:
            core.log_error("cálculo da seleção")
            return None

    def set_look(self, opts):
        """Tema de cores, arte de fundo e volume dos sons."""
        with self._lock:
            if "theme" in opts:
                self._cfg["theme"] = opts["theme"] if opts["theme"] in ("padrao", "arcane", "shadow", "noxus", "freljord", "piltover", "ionia", "neon", "skin") else "padrao"
            if "bg" in opts:
                self._cfg["bg_champ"] = self._canon(opts["bg"]) if opts["bg"] else ""
                self._cfg["bg_skin"] = 0
                self._cfg["bg_skin_name"] = ""
            if "skin" in opts:
                try:
                    self._cfg["bg_skin"] = max(0, int(opts["skin"]))
                except (TypeError, ValueError):
                    self._cfg["bg_skin"] = 0
                self._cfg["bg_skin_name"] = str(opts.get("skinName") or "")[:80] if self._cfg["bg_skin"] else ""
            if "volume" in opts:
                try:
                    self._cfg["sound_vol"] = max(0, min(100, int(opts["volume"])))
                except (TypeError, ValueError):
                    pass
            self._save()
        if self._cfg.get("theme") == "skin" and ({"theme", "bg", "skin"} & set(opts)):
            threading.Thread(target=self._refresh_palette, daemon=True).start()
        return True

    def _refresh_palette(self):
        pal = self.skin_palette()
        if pal is None and not self._cfg.get("bg_champ"):
            with self._lock:
                self._cfg["skin_palette"] = None

    # ---- idioma da interface ------------------------------------------------
    LANGS = {"pt": "pt_BR", "en": "en_US", "es": "es_ES"}

    def set_lang(self, lang):
        with self._lock:
            self._cfg["lang"] = lang if lang in self.LANGS else "pt"
            self._save()
        return True

    def i18n_names(self, lang):
        """Nomes oficiais de campeões, itens, runas e feitiços: {nome em português: nome no idioma}.
        Os dados do programa continuam em português; a tela troca os nomes por estes."""
        code = self.LANGS.get(lang)
        if not code or lang == "pt" or not self._dd_version:
            return {}
        path = os.path.join(core.data_dir(), f"i18n_names_{lang}.json")
        try:
            with open(path, encoding="utf-8") as f:
                disk = json.load(f)
            if disk.get("v") == self._dd_version:
                return disk["names"]
        except (OSError, ValueError, KeyError):
            pass
        base = f"{core.DDRAGON}/cdn/{self._dd_version}/data"
        names = {}
        try:
            for file, pick in (("champion.json", lambda d: {k: v["name"] for k, v in d["data"].items()}),
                               ("item.json", lambda d: {k: v["name"] for k, v in d["data"].items()}),
                               ("summoner.json", lambda d: {k: v["name"] for k, v in d["data"].items()})):
                a, b = pick(sources.http_get(f"{base}/pt_BR/{file}")), pick(sources.http_get(f"{base}/{code}/{file}"))
                names.update({a[k]: b[k] for k in a if k in b and a[k] != b[k]})
            flat = lambda trees: {str(t["id"]): t["name"] for t in trees} | {str(r["id"]): r["name"] for t in trees
                                                                           for sl in t["slots"] for r in sl["runes"]}
            a, b = flat(sources.http_get(f"{base}/pt_BR/runesReforged.json")), flat(sources.http_get(f"{base}/{code}/runesReforged.json"))
            names.update({a[k]: b[k] for k in a if k in b and a[k] != b[k]})
            core._write_json(path, {"v": self._dd_version, "names": names})
        except (urllib.error.URLError, OSError, ValueError, KeyError):
            core.log_error("i18n_names")
        return names

    def set_fx(self, level):
        with self._lock:
            self._cfg["fx"] = level if level in ("lite", "min") else "full"
            self._save()
        return True

    def set_arena_auto(self, enabled):
        with self._lock:
            self._cfg["arena_auto_build"] = bool(enabled)
            self._save()
        return True
