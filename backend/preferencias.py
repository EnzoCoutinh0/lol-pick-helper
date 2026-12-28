"""Opções extras das Configurações, backup e encerramento."""
import json
import os
import platform
import subprocess
import sys
import tempfile
import threading
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor

import webview

import core
import opgg
import shop


def _reach(url, method="GET"):
    """True se o servidor respondeu (qualquer código HTTP conta: o que importa é a rede chegar lá)."""
    try:
        with urllib.request.urlopen(urllib.request.Request(url, method=method, headers={"User-Agent": "LoLPickHelper"}), timeout=6):
            return True, ""
    except urllib.error.HTTPError:
        return True, ""
    except (urllib.error.URLError, OSError) as e:
        return False, getattr(e, "reason", e).__class__.__name__


class PreferenciasMixin:
    def diagnose(self):
        """Diagnóstico com um clique: cliente do LoL, internet, OP.GG, Data Dragon e a pasta de dados."""
        def client():
            creds = core.find_credentials(self._cfg.get("install_dir", ""))
            return (True, "conectado") if creds else (False, "não encontrado: abra o cliente do LoL ou confira a pasta de instalação")

        def net(url, label):
            def run():
                ok, why = _reach(url)
                return (True, "respondendo") if ok else (False, f"sem resposta ({why}). {label}")
            return run

        def folder():
            try:
                with tempfile.NamedTemporaryFile(dir=core.data_dir(), prefix=".teste-", delete=True):
                    pass
                return True, core.data_dir()
            except OSError as e:
                return False, f"sem permissão para gravar ({e.__class__.__name__})"

        checks = [("Cliente do LoL", client),
                  ("Internet (Data Dragon da Riot)", net("https://ddragon.leagueoflegends.com/api/versions.json",
                                                         "Confira a internet, o firewall ou o antivírus.")),
                  ("OP.GG", net(opgg.ENDPOINT, "Sem ele, as estatísticas usam o que já está guardado.")),
                  ("Pasta de dados", folder)]
        with ThreadPoolExecutor(len(checks)) as ex:
            futs = [(name, ex.submit(fn)) for name, fn in checks]
            out = []
            for name, f in futs:
                try:
                    ok, detail = f.result(timeout=10)
                except Exception as e:  # noqa: BLE001 - diagnóstico nunca pode quebrar
                    ok, detail = False, e.__class__.__name__
                out.append({"name": name, "ok": ok, "detail": detail})
        return {"checks": out, "version": core.APP_VERSION, "system": platform.platform(), "python": platform.python_version()}

    # ---- opções extras das Configurações ------------------------------------
    RUN_KEY = r"Software\Microsoft\Windows\CurrentVersion\Run"
    PREF_KEYS = {"focus_on_select": bool, "notify_ready": bool, "streamer": bool, "start_view": str, "update_notify": bool, "start_minimized": bool}

    def _startup_cmd(self):
        """Comando para abrir o programa com o Windows (só na versão instalada)."""
        if getattr(sys, "frozen", False):
            return f'"{sys.executable}" --minimized'
        return None

    def prefs_get(self):
        on = False
        if os.name == "nt":
            try:
                import winreg
                with winreg.OpenKey(winreg.HKEY_CURRENT_USER, self.RUN_KEY) as k:
                    on = bool(winreg.QueryValueEx(k, "LoLPickHelper")[0])
            except OSError:
                on = False
        return {"startWithWindows": on, "startAvailable": bool(self._startup_cmd()) and os.name == "nt",
                "focusOnSelect": self._cfg.get("focus_on_select", False), "notifyReady": self._cfg.get("notify_ready", True), "streamer": bool(self._cfg.get("streamer")), "startView": self._cfg.get("start_view", "live"),
                "updateNotify": self._cfg.get("update_notify", True), "startMinimized": self._cfg.get("start_minimized", False),
                "hotkey": self._cfg.get("hotkey", "Ctrl+Shift+L"), "hotkeyOn": self._cfg.get("hotkey_on", True),
                "hotkeyError": getattr(self, "_hk_error", None),
                "cacheMB": round(self._dir_size(os.path.join(core.data_dir(), "images")) / 1048576, 1)}

    def set_pref(self, key, value):
        kind = self.PREF_KEYS.get(key)
        if not kind:
            return False
        with self._lock:
            self._cfg[key] = kind(value)
            self._save()
        return True

    # Aparência e comportamento que "Restaurar padrão" volta ao normal. Lista de campeões, ajustes de
    # matchup, builds, conta e chaves ficam: só o backup e o "Apagar" mexem neles.
    RESET_KEYS = ("theme", "fx", "sound_vol", "bg_champ", "bg_skin", "bg_skin_name", "skin_palette", "compact",
                  "always_on_top", "assist_sections", "assist_compact", "assist_geom", "weights", "hotkey", "hotkey_on",
                  "shop_offset") + tuple(PREF_KEYS)

    def prefs_reset(self):
        """Volta aparência, janelinha, pesos da nota, atalho e opções do programa ao padrão."""
        with self._lock:
            for k in self.RESET_KEYS:
                self._cfg.pop(k, None)
            self._save()
        try:
            self._start_hotkey()
        except Exception:
            core.log_error("atalho depois de restaurar o padrão")
        return {"ok": True}

    def set_start_with_windows(self, on):
        cmd = self._startup_cmd()
        if os.name != "nt" or not cmd:
            return {"ok": False, "msg": "Só funciona na versão instalada do programa."}
        import winreg
        try:
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, self.RUN_KEY, 0, winreg.KEY_SET_VALUE) as k:
                if on:
                    winreg.SetValueEx(k, "LoLPickHelper", 0, winreg.REG_SZ, cmd)
                else:
                    try:
                        winreg.DeleteValue(k, "LoLPickHelper")
                    except FileNotFoundError:
                        pass
        except OSError as e:
            return {"ok": False, "msg": f"O Windows não deixou mudar ({e.__class__.__name__})."}
        return {"ok": True}

    @staticmethod
    def _dir_size(path):
        total = 0
        for root, _, files in os.walk(path):
            for f in files:
                try:
                    total += os.path.getsize(os.path.join(root, f))
                except OSError:
                    pass
        return total

    def clear_image_cache(self):
        """Apaga as imagens guardadas (elas voltam a ser baixadas quando aparecerem)."""
        import shutil
        path = os.path.join(core.data_dir(), "images")
        before = self._dir_size(path)
        shutil.rmtree(path, ignore_errors=True)
        os.makedirs(path, exist_ok=True)
        return {"ok": True, "freedMB": round((before - self._dir_size(path)) / 1048576, 1)}

    BACKUP_KEYS = ("pool", "matchups", "weights", "riot_id", "region", "theme", "fx", "sound_vol", "bg_champ", "bg_skin",
                   "bg_skin_name", "skin_palette", "tft_saved", "hidden_auto", "auto_pool", "count_normals", "always_on_top",
                   "assist_auto", "focus_on_select", "notify_ready", "streamer", "start_view", "update_notify", "hotkey", "hotkey_on", "lang",
                   "tft_deck", "start_minimized", "assist_sections", "assist_compact", "arena_auto_build",
                   "tft_shop_reader", "tft_auto_overlay", "tft_mark_game", "compact")

    def export_backup(self):
        """Salva a sua lista, os ajustes e as preferências num arquivo (sem chaves de API)."""
        res = self._window.create_file_dialog(webview.SAVE_DIALOG, save_filename="lol-pick-helper-backup.json",
                                              file_types=("Backup (*.json)",))
        if not res:
            return {"ok": False, "cancel": True}
        path = res if isinstance(res, str) else res[0]
        data = {"app": "LoLPickHelper", "version": core.APP_VERSION, "settings": {k: self._cfg[k] for k in self.BACKUP_KEYS if k in self._cfg}}
        try:
            with open(path, "w", encoding="utf-8") as f:
                json.dump(data, f, ensure_ascii=False, indent=1)
        except OSError as e:
            return {"ok": False, "msg": f"Não consegui salvar o arquivo ({e.__class__.__name__})."}
        return {"ok": True, "path": path}

    def import_backup(self):
        res = self._window.create_file_dialog(webview.OPEN_DIALOG, file_types=("Backup (*.json)",))
        if not res:
            return {"ok": False, "cancel": True}
        try:
            with open(res[0], encoding="utf-8") as f:
                data = json.load(f)
            settings = data["settings"] if data.get("app") == "LoLPickHelper" else None
        except (OSError, ValueError, KeyError, TypeError):
            settings = None
        if not isinstance(settings, dict):
            return {"ok": False, "msg": "Esse arquivo não é um backup do LoL Pick Helper."}
        clean = {k: v for k, v in settings.items() if k in self.BACKUP_KEYS}
        if "pool" in clean:
            clean["pool"] = core.normalize_pool(clean["pool"])
        for k in ("matchups", "weights", "skin_palette"):
            if k in clean and not isinstance(clean[k], (dict, type(None))):
                del clean[k]
        if "hidden_auto" in clean and not isinstance(clean["hidden_auto"], list):
            del clean["hidden_auto"]
        with self._lock:
            self._cfg.update(clean)
            self._save()
        # aplica na hora o que o backup mudou
        self._start_hotkey()
        self._prefetch()
        if self._cfg.get("theme") == "skin":
            threading.Thread(target=self._refresh_palette, daemon=True).start()
        return {"ok": True}

    def check_update_now(self):
        self._check_update_once()
        u = self._update
        return {"ok": True, "available": bool(u), "version": (u or {}).get("version"), "current": core.APP_VERSION}

    def open_data_dir(self):
        path = core.data_dir()
        if os.name == "nt":
            os.startfile(path)
        else:
            subprocess.Popen(["open" if sys.platform == "darwin" else "xdg-open", path])
        return True

    def shutdown(self):
        self._stop.set()
        self._stats_stop.set()
        self._shop.stop()
        self.close_tft_overlay()
        self.close_assist()  # senão a janelinha (e o processo) continuam abertos
        try:
            shop.shutdown_overlay()
        except Exception:
            core.log_swallowed()
