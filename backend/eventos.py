"""Patch novo, Data Dragon e eventos vindos do cliente do LoL."""
import queue
import os
import threading
import time

import core
import sources


class EventosMixin:
    def _watch_patch(self):
        """Confere a cada 3 h se saiu patch novo e recarrega campeões, itens, perfis e o histórico de patches."""
        while not self._stop.wait(3 * 3600):
            try:
                latest = sources.http_get(f"{core.DDRAGON}/api/versions.json", timeout=15)[0]
            except Exception:
                core.log_swallowed()
                continue
            if latest and latest != self._dd_version:
                old = self._dd_version
                self._load_ddragon()
                try:
                    self.patch_notes_index(refresh=True)
                except Exception:
                    core.log_swallowed()
                with self._lock:
                    self._new_patch = {"from": old, "to": self._dd_version, "t": time.time()}
                    self._stats_rev += 1
                    self._champs_rev += 1

    def _load_ddragon(self):
        try:
            version, champs = core.fetch_ddragon()
        except Exception:
            core.log_swallowed()
            return  # sem internet: fica com o que já está salvo
        with self._lock:
            self._dd_version = version
            for cid, c in champs.items():
                cur = self._champs.get(cid)
                if cur and cur.get("from_client"):
                    cur["alias"] = c["alias"]
                    cur["tags"], cur["info"] = c.get("tags", []), c.get("info", {})
                    others = cur.setdefault("other_names", [])
                    if c["name"] != cur["name"] and c["name"] not in others:
                        others.append(c["name"])
                else:
                    self._champs[cid] = c
            self._reindex()
            self._champs_rev += 1
            core.save_ddragon_cache(version, {k: {"name": v["name"], "alias": v["alias"], "tags": v.get("tags", []),
                                                  "info": v.get("info", {})}
                                              for k, v in self._champs.items() if core.is_real_champion(k)})
        self._prewarm_art()
        if self._extras.get("version") != version or not self._extras.get("spells"):
            try:
                extras = core.fetch_ddragon_extras(version)
                self._extras = extras
                core.save_extras_cache(extras)
            except Exception:
                core.log_swallowed()

    def _pump(self):
        while not self._stop.is_set():
            try:
                kind, data = self._q.get(timeout=0.5)
            except queue.Empty:
                continue
            try:
                self._handle_event(kind, data)
            except Exception:
                core.log_error(f"evento {kind}")

    def _handle_event(self, kind, data):
        with self._lock:
            if kind == "status":
                level = "good" if data.startswith(("Conectado", "Seleção")) else \
                    "bad" if data.startswith("Sem") else "warn"
                self._status = {"text": data, "level": level}
            elif kind == "champions":
                # nomes no idioma do seu cliente têm prioridade
                data = {k: v for k, v in data.items() if core.is_real_champion(k)}
                for cid, name in data.items():
                    cur = self._champs.setdefault(cid, {"name": name, "alias": core.guess_alias(name)})
                    if cur["name"] != name:
                        others = cur.setdefault("other_names", [])
                        if cur["name"] not in others:
                            others.append(cur["name"])
                        cur["name"] = name
                    cur["from_client"] = True
                core.save_champion_cache(data)
                self._reindex()
                self._champs_rev += 1
                self._sync_matches(delay=8)  # cliente conectado: lê as suas partidas e a maestria
            elif kind == "aliases":
                for cid, alias in data.items():
                    if cid in self._champs and core.is_real_champion(cid):
                        self._champs[cid]["alias"] = alias
                self._reindex()
                self._champs_rev += 1
            elif kind == "session":
                if data and not self._session:
                    self._prefetch(urgent_pos=data.get("position") or None)
                    self._last_game = None
                    if self._cfg.get("focus_on_select", False):
                        threading.Thread(target=self._bring_front, daemon=True).start()
                if not data and self._session:
                    self._close_draft()
                self._session = data
                if data and data.get("mode") == "arena" and data.get("my_champion"):
                    self._arena_last = {"champ": self._canon(data["my_champion"]),
                                        "allies": [self._canon(a) for a in data.get("allies", [])],
                                        "ts": time.time()}
                    if data.get("my_locked") and self._cfg.get("arena_auto_build", True) \
                            and self._arena_opened != self._arena_last["champ"]:
                        self._arena_opened = self._arena_last["champ"]
                        threading.Thread(target=self.open_arena_build, args=(self._arena_last["champ"],),
                                         daemon=True).start()
                elif data and data.get("mode") != "arena":
                    self._arena_last = None
            elif kind == "phase":
                if data == "ChampSelect" and self._phase != "ChampSelect":
                    # sem a opção ligada só pisca na barra de tarefas: não cobre o cliente do LoL
                    abrir = self._bring_front if self._cfg.get("focus_on_select", False) else self._piscar_barra
                    threading.Thread(target=abrir, daemon=True).start()  # fora da trava geral
                if data in ("GameStart", "InProgress"):
                    self._commit_draft()
                if data == "ReadyCheck" and self._phase != "ReadyCheck" and self._cfg.get("notify_ready", True):
                    threading.Thread(target=self._notify_ready, daemon=True).start()
                self._phase = data
            elif kind == "dodge":
                self._draft_pending = None  # seleção que não virou partida: fora do histórico
                self._dodge_at = time.time()
                self._dodge_requeue = data == "Matchmaking"
            elif kind == "ingame":
                self._ingame = data
                if data and data.get("mode") in ("aram", "mayhem") and data.get("champion_id"):
                    self._opgg.want_aram([data["champion_id"]])
                if data and data.get("mode") == "arena" and data.get("champion"):
                    champ = self._canon(data["champion"])
                    self._arena_last = {"champ": champ, "allies": [self._canon(a) for a in data.get("allies", [])],
                                        "ts": time.time()}
                    if self._cfg.get("arena_auto_build", True) and self._arena_opened != champ:
                        self._arena_opened = champ
                        threading.Thread(target=self.open_arena_build, args=(champ,), daemon=True).start()
            elif kind == "game_start":
                if data == "sr" and self._cfg.get("assist_auto", True):
                    threading.Thread(target=self._assist_on_start, daemon=True).start()
                if data == "tft":
                    self._tft_in_game = True
                    self._tft_owned = set()
                    threading.Thread(target=self._on_tft_start, daemon=True).start()
            elif kind == "game_stop":
                self._arena_last, self._arena_opened, self._ingame = None, None, None
                if self._tft_in_game:
                    self._tft_in_game = False
                    self._shop.stop()
            elif kind == "game_end":
                self._game_ended(data)
                self._stats_rev += 1
            elif kind == "stats_progress":
                done, total, text = data
                self._stats_state.update(progress=done / max(1, total), msg=text)
                self._stats_rev += 1
            elif kind in ("stats_done", "stats_error"):
                self._stats_state.update(busy=False, msg=data,
                                        error=data if kind == "stats_error" else None,
                                        progress=1.0 if kind == "stats_done" else self._stats_state["progress"])
                self._stats_state["event_id"] += 1
                self._stats_rev += 1

    def _save(self):
        core.save_config(self._cfg)
        self._cfg_rev += 1

    def _stats_summary(self):
        if self._summary_rev != self._stats_rev:
            self._summary = self._db.summary()
            self._summary_rev = self._stats_rev
        return self._summary

    def _arena_picked(self, champ, allies):
        return {**self._champ_obj(champ),
                "duo": self._champ_obj(allies[0]) if allies else None,
                "auto": bool(self._cfg.get("arena_auto_build", True))}

    def open_arena_build(self, champ):
        """Mostra os aprimoramentos e itens prismáticos do campeão na tela de Arena do programa."""
        n = (getattr(self, "_arena_focus", None) or {}).get("n", 0) + 1
        self._arena_focus = {"champ": self._canon(champ), "n": n}
        if self._cfg.get("focus_on_select", False):
            self._bring_front()
        return True

    def _notify_ready(self):
        """Partida encontrada: a barra de tarefas pisca e o app toca um aviso (para quem foi fazer outra coisa)."""
        win = self._window
        if win is None:
            return
        try:
            win.evaluate_js("window.onReadyCheck && window.onReadyCheck()")
        except Exception:  # noqa: BLE001 - janela fechando
            core.log_swallowed()
        self._piscar_barra()

    def _piscar_barra(self):
        """Pisca o programa na barra de tarefas até você clicar nele, sem trazer a janela para a frente."""
        if os.name != "nt":
            return
        try:
            import ctypes
            from ctypes import wintypes

            class FLASHWINFO(ctypes.Structure):
                _fields_ = [("cbSize", wintypes.UINT), ("hwnd", wintypes.HWND), ("dwFlags", wintypes.DWORD),
                            ("uCount", wintypes.UINT), ("dwTimeout", wintypes.DWORD)]
            hwnd = ctypes.windll.user32.FindWindowW(None, core.APP_NAME)
            if hwnd and ctypes.windll.user32.GetForegroundWindow() != hwnd:
                # FLASHW_ALL | FLASHW_TIMERNOFG: pisca até você clicar na janela
                fi = FLASHWINFO(ctypes.sizeof(FLASHWINFO), hwnd, 0x3 | 0xC, 0, 0)
                ctypes.windll.user32.FlashWindowEx(ctypes.byref(fi))
        except Exception:  # noqa: BLE001 - aviso é extra: nunca atrapalha a fila
            core.log_swallowed()

    def _bring_front(self):
        """Mostra a janela se ela estiver minimizada. Não mexe no tamanho: janela maximizada continua maximizada."""
        win = self._window
        if win is None or getattr(self, "_win_state", "normal") != "minimized":
            return
        try:
            win.restore()
            self._win_state = getattr(self, "_win_before_min", "normal")
            if self._win_state == "maximized":
                win.maximize()
        except Exception:
            core.log_error("trazer a janela para frente")
