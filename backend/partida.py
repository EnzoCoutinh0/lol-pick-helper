"""Assistente durante a partida e janelas por cima do jogo."""
import os
import threading
import time
import urllib.error
import urllib.request
import urllib.parse

import webview

import core
import opgg
import livegame
import stats


class PartidaMixin:
    # ---- assistente durante a partida (Summoner's Rift) -----------------------------
    def _assist_on_start(self):
        for _ in range(60):  # a API do jogo só responde quando a partida carrega
            if livegame.fetch():
                self.open_assist()
                return
            time.sleep(3)

    def _assist_build(self, champ_name, position):
        cid = self._id(champ_name)
        pos = {"TOP": "top", "JUNGLE": "jungle", "MIDDLE": "middle", "BOTTOM": "bottom", "UTILITY": "utility"}.get(str(position).upper())
        key = (cid, pos)
        cache = getattr(self, "_assist_bcache", {})
        self._assist_bcache = cache
        hit = cache.get(key)
        if hit is not None and (hit[0] is not None or time.time() - hit[1] < 60):
            return hit[0]  # falha do OP.GG não fica guardada para sempre: tenta de novo depois de 1 minuto
        build = None
        if cid is not None and pos:
            try:
                d = self._opgg.champion_page(cid, pos)
                core_ = (d.get("core_list") or [{}])[0].get("items") or []
                nxt = [[i["id"] for i in (e.get("items") or [])] for k in ("fourth_list", "fifth_list", "sixth_list") for e in (d.get(k) or [])[:2]]
                names = {i["id"]: i["name"] for k in ("core_list", "fourth_list", "fifth_list", "sixth_list") for e in (d.get(k) or []) for i in e.get("items") or []}
                boots = ((d.get("boots_list") or [{}])[0].get("items") or [{}])[0].get("id")
                build = {"core": [i["id"] for i in core_], "next": nxt, "names": names, "boots": boots}
            except (opgg.OPGGError, urllib.error.URLError, OSError, ValueError, KeyError, IndexError):
                build = None
        cache[key] = (build, time.time())
        return build

    API_POS = {"top": "TOP", "jungle": "JUNGLE", "middle": "MIDDLE", "bottom": "BOTTOM", "utility": "UTILITY"}

    def _fill_positions(self, d):
        """Partidas contra bots, personalizadas e às cegas chegam sem rota nos jogadores. Preenche:
        a sua com a rota da seleção (ou a principal do campeão) e a dos outros pela rota mais jogada
        de cada campeão, sem repetir rota no mesmo time. Devolve True se alguma rota foi estimada."""
        players = d.get("allPlayers") or []
        if all(p.get("position") for p in players):
            return False
        act = livegame._name(d.get("activePlayer") or {})
        me = next((p for p in players if livegame._name(p) == act), None)
        mine = str((getattr(self, "_ingame", None) or {}).get("position") or "").lower()
        if me is not None and not me.get("position"):
            cid = self._id(me.get("championName") or "")
            guess = mine or ((self._roles(cid) or [""])[0] if cid is not None else "")
            me["position"] = self.API_POS.get(guess, "")
        for team in {p.get("team") for p in players}:
            side = [p for p in players if p.get("team") == team]
            taken = {p["position"] for p in side if p.get("position")}
            todo = [p for p in side if not p.get("position")]
            prefs = {}
            for p in todo:
                cid = self._id(p.get("championName") or "")
                prefs[id(p)] = [self.API_POS[r] for r in (self._roles(cid) if cid is not None else []) if r in self.API_POS]
            todo.sort(key=lambda p: len(prefs[id(p)]) or 9)  # quem só joga numa rota escolhe primeiro
            for rank in range(5):
                for p in todo:
                    if p.get("position"):
                        continue
                    pr = prefs[id(p)]
                    if rank < len(pr) and pr[rank] not in taken:
                        p["position"] = pr[rank]
                        taken.add(pr[rank])
            for p in todo:  # sobrou alguém: a primeira rota livre
                if not p.get("position"):
                    free = [r for r in self.API_POS.values() if r not in taken]
                    if free:
                        p["position"] = free[0]
                        taken.add(free[0])
        return True

    def _boots_vs(self, enemy_names, default=None):
        """Bota recomendada contra esses campeões, com o nome do item e o motivo."""
        prof = self._profiles() or {}
        rows = []
        for n in enemy_names:
            cid = self._id(n or "")
            if cid is None:
                continue
            spells = (prof.get(cid) or {}).get("spells") or []
            rows.append({"name": self._canon(n), "dmg": self._dmg(cid),
                         "marksman": "Marksman" in ((self._champs.get(cid) or {}).get("tags") or []),
                         "cc": sum(1 for sp in spells if sp.get("hard") and sp.get("key") != "R")})
        pick = livegame.boots_choice(rows, default)
        if pick:
            pick["name"] = (self._items_info() or {}).get(pick["id"], str(pick["id"]))
        return pick

    def assist_state(self):
        """Estado do assistente da partida (chamado pela janelinha e pela janela grande a cada 2 s).
        As duas janelas dividem a mesma leitura: um pedido até 1,5 s depois do anterior reaproveita o resultado."""
        last = getattr(self, "_assist_last", None)
        if last and time.time() - last[0] < 1.5:
            return last[1]
        with self.__dict__.setdefault("_assist_lock", threading.Lock()):
            last = getattr(self, "_assist_last", None)
            if last and time.time() - last[0] < 1.5:
                return last[1]
            return self._assist_read(last)

    def _assist_read(self, last):
        d = livegame.fetch(timeout=2.5)
        if not d:
            # o jogo às vezes demora a responder (carregando, travadinha): segura o último estado por alguns segundos
            if last and time.time() - last[0] < 10:
                return last[1]
            return {"ok": False, "msg": "Esperando uma partida de Summoner's Rift começar."}
        guessed = self._fill_positions(d)
        act = d.get("activePlayer") or {}
        me = next((p for p in d.get("allPlayers") or [] if livegame._name(p) == livegame._name(act)), {})
        build = self._assist_build(me.get("championName"), me.get("position"))
        cid = self._id(me.get("championName") or "")
        tags = (self._champs.get(cid) or {}).get("tags") or ["Fighter"]
        cls = next((t for t in tags if t in self.COUNTER_ITEMS["AP"]), "Fighter")
        names = self._items_info()
        counter = {"AP": self.COUNTER_ITEMS["AP"][cls], "AD": self.COUNTER_ITEMS["AD"][cls], "names": names,
                   "dmg_of": {p.get("championName"): self._dmg(self._id(p.get("championName") or "")) for p in d.get("allPlayers") or []}}
        st = livegame.compute(d, build, counter, self._item_tree())
        if not st:
            if last and time.time() - last[0] < 10:
                return last[1]
            return {"ok": False, "msg": "Lendo a partida…"}
        for side in ("allies", "enemies"):
            for p in st[side]:
                p["alias"] = self._alias(p["champ"]) or ""
        st["boots"] = self._boots_vs([p["champ"] for p in st["enemies"]], (build or {}).get("boots"))
        try:
            gpos = {"TOP": "top", "JUNGLE": "jungle", "MIDDLE": "middle", "BOTTOM": "bottom", "UTILITY": "utility"}.get(str(me.get("position")).upper())
            st["mybuild"] = self._game_build_for(me.get("championName"), (st.get("lane") or {}).get("opp"),
                                                 [p["champ"] for p in st["enemies"]], build, gpos,
                                                 [p["champ"] for p in st["allies"] if not p.get("me")])
        except Exception:
            core.log_swallowed()
        # a previsão do confronto antes da partida (taxa de vitória do OP.GG) para comparar com o que está acontecendo
        if st.get("lane"):
            pos = {"TOP": "top", "JUNGLE": "jungle", "MIDDLE": "middle", "BOTTOM": "bottom", "UTILITY": "utility"}.get(str(st.get("position")).upper())
            oid = self._id(st["lane"]["opp"] or "")
            try:
                with self._opgg._lock:
                    entry = self._opgg.cache["matchups"].get(f"{cid}:{pos}") or {}
                vs = (entry.get("vs") or {}).get(str(oid)) or (entry.get("vs") or {}).get(oid)
                if vs and vs[0] >= 100:
                    st["lane"]["pred"] = round(vs[1] / vs[0] * 100, 1)
                    st["lane"]["predGames"] = vs[0]
            except Exception:
                core.log_swallowed()
        out = {"ok": True, **st, "posGuess": guessed, "theme": self._cfg.get("theme", "padrao"),
                "palette": {k: v for k, v in (self._cfg.get("skin_palette") or {}).items() if k.startswith("--")}
                if self._cfg.get("theme") == "skin" else None, "imgBase": self._images.base,
                "auto": bool(self._cfg.get("assist_auto", True)),
                "sections": self._cfg.get("assist_sections") or list(self.ASSIST_SECTIONS),
                "compact": bool(self._cfg.get("assist_compact"))}
        self._assist_last = (time.time(), out)
        return out

    def tab_down(self):
        """Tab apertado com o jogo em primeiro plano (para mostrar o placar de ouro na janelinha)."""
        if os.name != "nt":
            return False
        try:
            import ctypes
            u = ctypes.windll.user32
            if not (u.GetAsyncKeyState(0x09) & 0x8000):
                return False
            hwnd = u.GetForegroundWindow()
            buf = ctypes.create_unicode_buffer(256)
            u.GetWindowTextW(hwnd, buf, 256)
            return buf.value.startswith("League of Legends (TM)")
        except Exception:
            core.log_swallowed()
            return False

    ASSIST_SECTIONS = ("obj", "lane", "gold", "plan", "items", "players")

    def set_assist_view(self, sections, compact=False):
        """O que a janelinha mostra (e se fica estreita, só com o essencial)."""
        secs = [x for x in (sections or []) if x in self.ASSIST_SECTIONS] or ["items"]
        with self._lock:
            self._cfg["assist_sections"] = secs
            self._cfg["assist_compact"] = bool(compact)
            self._save()
        self._assist_last = None
        self._assist_w = 300 if compact else 460
        win = getattr(self, "_assist_win", None)
        if win is not None:
            try:
                win.resize(self._assist_w, getattr(self, "_assist_h", 400))
            except Exception:
                core.log_swallowed()
        return True

    def set_assist_auto(self, on):
        with self._lock:
            self._cfg["assist_auto"] = bool(on)
            self._save()
        return True

    def open_assist(self):
        """Janelinha do assistente, por cima do jogo."""
        win = getattr(self, "_assist_win", None)
        if win is not None:
            try:
                win.show(); win.restore()
                return True
            except Exception:
                core.log_swallowed()
                self._assist_win = None
        try:
            import ctypes
            sw = ctypes.windll.user32.GetSystemMetrics(0) if os.name == "nt" else 1920
        except Exception:
            core.log_swallowed()
            sw = 1920
        # abre onde você deixou da última vez (se ainda couber na tela)
        g = self._cfg.get("assist_geom") or {}
        x, y = g.get("x", sw - 490), g.get("y", 60)
        x = x if isinstance(x, int) and 0 <= x < sw - 80 else max(0, sw - 490)
        y = y if isinstance(y, int) and 0 <= y < 2000 else 60
        h = g.get("h") if isinstance(g.get("h"), int) and 110 <= g.get("h") <= 2000 else 760
        win = webview.create_window("LoL Pick Helper - Partida", url=core.resource_path(os.path.join("ui", "assist.html")), js_api=self,
                                    width=460, height=h, x=x, y=y, on_top=True, frameless=True, easy_drag=True,
                                    min_size=(260, 110), background_color="#050E1A")
        self._assist_w, self._assist_h = (300 if self._cfg.get("assist_compact") else 460), h
        win.events.closed += lambda: setattr(self, "_assist_win", None)
        try:
            win.events.moved += lambda *a: self._assist_geom(a, "move")
            win.events.resized += lambda *a: self._assist_geom(a, "size")
        except AttributeError:  # pywebview antigo, sem esses eventos
            pass
        self._assist_win = win
        return True

    def _assist_geom(self, args, kind):
        """Guarda posição e altura da janelinha (gravado no máximo a cada 2 s, não a cada pixel)."""
        if len(args) < 2 or not all(isinstance(v, (int, float)) for v in args[:2]):
            return
        g = dict(self._cfg.get("assist_geom") or {})
        if kind == "move":
            g["x"], g["y"] = int(args[0]), int(args[1])
        else:
            g["h"] = int(args[1])
        self._cfg["assist_geom"] = g
        t = getattr(self, "_geom_timer", None)
        if t:
            t.cancel()
        self._geom_timer = threading.Timer(2.0, lambda: core.save_config(self._cfg))
        self._geom_timer.daemon = True
        self._geom_timer.start()

    def close_assist(self):
        win = getattr(self, "_assist_win", None)
        if win is not None:
            try:
                win.destroy()
            except Exception:
                core.log_swallowed()
            self._assist_win = None
        return True

    def minimize_assist(self):
        win = getattr(self, "_assist_win", None)
        if win is not None:
            try:
                win.minimize()
            except Exception:
                core.log_swallowed()
        return True

    def open_tft_overlay(self):
        """Abre a janela pequena da comp, sempre por cima do jogo."""
        try:
            self._opgg.tft_meta()
        except Exception:
            core.log_swallowed()
        if self._overlay_win is not None:
            try:
                self._overlay_win.show()
                self._overlay_win.restore()
                return True
            except Exception:
                core.log_swallowed()
                self._overlay_win = None
        try:
            import ctypes
            sw = ctypes.windll.user32.GetSystemMetrics(0) if os.name == "nt" else 1920
        except Exception:
            core.log_swallowed()
            sw = 1920
        win = webview.create_window(
            "LoL Pick Helper - TFT", url=core.resource_path(os.path.join("ui", "overlay.html")), js_api=self,
            width=360, height=640, x=max(0, sw - 390), y=70, on_top=True, frameless=True, easy_drag=True,
            min_size=(300, 360), background_color="#050E1A")
        win.events.closed += lambda: setattr(self, "_overlay_win", None)
        self._overlay_win = win
        return True

    def tft_overlay_size(self, detailed):
        """Janela do TFT compacta ou detalhada (com os tabuleiros de cada nível)."""
        win = self._overlay_win
        if win is None:
            return False
        try:
            import ctypes
            sw = ctypes.windll.user32.GetSystemMetrics(0) if os.name == "nt" else 1920
        except Exception:
            core.log_swallowed()
            sw = 1920
        wdt, hgt = (1040, 760) if detailed else (360, 640)
        try:
            win.move(max(0, sw - wdt - 30), 70)
            win.resize(wdt, hgt)
        except Exception:
            core.log_swallowed()
            return False

        def nudge():
            # o WebView2 às vezes não redesenha depois de encolher a janela: um ajuste de 1 px força o redesenho
            time.sleep(0.15)
            try:
                win.resize(wdt + 1, hgt)
                time.sleep(0.06)
                win.resize(wdt, hgt)
                win.evaluate_js("window.__relayout && window.__relayout()")
            except Exception:
                core.log_swallowed()
        threading.Thread(target=nudge, daemon=True).start()
        return True

    def minimize_tft_overlay(self):
        if self._overlay_win is not None:
            try:
                self._overlay_win.minimize()
                return True
            except Exception:
                core.log_swallowed()
                return False
        return False

    def close_tft_overlay(self):
        if self._overlay_win is not None:
            try:
                self._overlay_win.destroy()
            except Exception:
                core.log_swallowed()
            self._overlay_win = None
        return True

    def refresh_opgg(self):
        self._opgg.expire()
        self._prefetch()
        return True

    def start_stats(self, kind):
        with self._lock:
            if self._stats_thread and self._stats_thread.is_alive():
                return {"ok": False, "msg": "Já existe uma coleta em andamento."}
            cfg = self._cfg
            if kind == "collect" and not cfg.get("api_key"):
                return {"ok": False, "msg": "Para baixar partidas você precisa de uma chave da API da Riot."}
            self._stats_stop = threading.Event()
            limits = cfg.get("rate_limits") or stats.DEV_KEY_LIMITS
            if kind == "collect":
                fn = stats.collect_high_elo
                args = (self._q, self._stats_stop, cfg["api_key"], cfg["region"],
                        stats.SAMPLES.get(cfg["sample"], ["challenger", "grandmaster"]),
                        cfg["collect_target"], limits)
            else:
                fn = stats.import_my_history
                args = (self._q, self._stats_stop, cfg.get("api_key", ""), cfg["region"], cfg.get("riot_id", ""),
                        cfg.get("install_dir", ""), limits)
            self._stats_state.update(busy=True, progress=0.0, msg="Começando…", error=None)
            self._stats_rev += 1
            self._stats_thread = threading.Thread(target=fn, args=args, daemon=True)
            self._stats_thread.start()
            return {"ok": True}

    def stop_stats(self):
        self._stats_stop.set()
        return True

    def clear_stats(self):
        with self._lock:
            if self._stats_thread and self._stats_thread.is_alive():
                return {"ok": False, "msg": "Pare a coleta antes de apagar."}
            self._db.clear()
            self._stats_rev += 1
            return {"ok": True}

    def browse_folder(self):
        if self._window is None:
            return None
        result = self._window.create_file_dialog(webview.FOLDER_DIALOG)
        return os.path.normpath(result[0]) if result else None

    def copy_text(self, text):
        """Copia um texto para a área de transferência do Windows."""
        text = str(text or "")
        if os.name != "nt":
            return False  # fora do Windows (não usamos o tkinter aqui: ele derruba o programa se for apagado em outra thread)
        try:
            return _set_clipboard(text)
        except Exception:
            core.log_swallowed()
            return False

    def tft_team_code(self, deck_id=None):
        """Código do Planejador de Time do TFT para a comp (para colar no jogo)."""
        deck, meta = self._tft_deck()
        if deck_id:
            deck = next((d for d in (meta or {}).get("decks", []) if d.get("id") == deck_id), deck)
        code = (deck or {}).get("teamCode")
        if not code:
            return {"ok": False, "msg": "O OP.GG não mandou o código dessa comp."}
        return {"ok": self.copy_text(code), "code": code}


def _set_clipboard(text):
    """Põe o texto na área de transferência pela API do Windows (CF_UNICODETEXT), sem depender do clip.exe."""
    import ctypes
    from ctypes import wintypes
    u32, k32 = ctypes.windll.user32, ctypes.windll.kernel32
    k32.GlobalAlloc.argtypes, k32.GlobalAlloc.restype = [wintypes.UINT, ctypes.c_size_t], wintypes.HGLOBAL
    k32.GlobalLock.argtypes, k32.GlobalLock.restype = [wintypes.HGLOBAL], wintypes.LPVOID
    k32.GlobalUnlock.argtypes = [wintypes.HGLOBAL]
    k32.GlobalFree.argtypes = [wintypes.HGLOBAL]
    u32.SetClipboardData.argtypes, u32.SetClipboardData.restype = [wintypes.UINT, wintypes.HANDLE], wintypes.HANDLE
    data = ctypes.create_unicode_buffer(text)
    size = ctypes.sizeof(data)
    for _ in range(5):  # outro programa pode estar com a área de transferência aberta
        if u32.OpenClipboard(None):
            break
        time.sleep(0.05)
    else:
        return False
    try:
        u32.EmptyClipboard()
        h = k32.GlobalAlloc(0x0002, size)  # GMEM_MOVEABLE
        if not h:
            return False
        ptr = k32.GlobalLock(h)
        ctypes.memmove(ptr, data, size)
        k32.GlobalUnlock(h)
        if not u32.SetClipboardData(13, h):  # CF_UNICODETEXT; o Windows fica dono da memória
            k32.GlobalFree(h)
            return False
        return True
    finally:
        u32.CloseClipboard()
