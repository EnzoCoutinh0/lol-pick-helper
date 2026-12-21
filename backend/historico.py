"""Histórico de seleções e resultados das partidas."""
import json
import os
import threading
import time

import core


class HistoricoMixin:
    # ---- histórico de seleções e resultados -------------------------------
    def _load_drafts(self):
        try:
            with open(self._drafts_path, encoding="utf-8") as f:
                d = json.load(f)
            return d if isinstance(d, list) else []
        except (OSError, ValueError):
            return []

    def _save_drafts(self):
        try:
            tmp = self._drafts_path + ".tmp"
            with open(tmp, "w", encoding="utf-8") as f:
                json.dump(self._drafts[-300:], f, ensure_ascii=False)
            os.replace(tmp, self._drafts_path)
        except OSError:
            pass

    def _track_draft(self, live):
        """Anota a recomendação enquanto você ainda não travou o campeão."""
        s = self._session
        if not s or not live or (s.get("mode") or "sr") != "sr":
            return  # o placar "seguiu a recomendação" é só do Summoner's Rift
        d = self._draft_open or {"ts": time.time(), "position": s.get("position", "")}
        if not s.get("my_locked") and live["results"]:
            d["recommended"] = live["results"][0]["champ"]
            d["score"] = live["results"][0]["score"]
        if s.get("my_champion"):
            d["picked"] = self._canon(s["my_champion"])
        if live.get("lane"):
            d["lane"] = live["lane"]
        d["enemies"] = [e["name"] for e in live["enemies"]]
        self._draft_open = d

    def _close_draft(self):
        """A seleção acabou: a anotação espera a partida começar (dodge não entra no histórico)."""
        d = self._draft_open
        self._draft_open = None
        self._draft_pending = d if d and d.get("picked") else None
        # o aviso de fase chega antes do fim da seleção: a fase atual já diz o que aconteceu
        if self._phase in ("GameStart", "InProgress", "Reconnect"):
            self._commit_draft()
        elif self._phase in ("Lobby", "Matchmaking", "ReadyCheck", "None", None):
            self._draft_pending = None  # dodge

    def _commit_draft(self):
        """A partida começou: guarda a seleção que estava esperando."""
        d = getattr(self, "_draft_pending", None)
        self._draft_pending = None
        if d:
            d["result"] = None
            self._drafts.append(d)
            self._save_drafts()

    def _sync_matches(self, delay=0):
        """Atualiza as suas partidas guardadas, lendo do cliente do LoL, em segundo plano."""
        def run():
            if delay:
                time.sleep(delay)
            lcu = self._lcu()
            if lcu:
                self._mm.sync(lcu)
                with self._lock:
                    changed = self._apply_auto_pool()
                    games = self._mm.games()
                    lg = self._last_game or {}
                    if games and lg.get("result") in ("win", "loss") and games[0]["ts"] >= (lg.get("ts") or 0) - 4 * 3600 \
                            and getattr(self, "_report_seen", None) != games[0]["id"]:
                        self._report_ready = {"id": games[0]["id"], "champ": self._champ_obj(
                            (self._champs.get(games[0]["champ"]) or {}).get("name") or ""), "win": games[0]["win"]}
                    self._stats_rev += 1
                if changed:
                    self._prefetch()
        threading.Thread(target=run, daemon=True).start()

    def _game_ended(self, g):
        self._commit_draft()  # caso a fase "em jogo" não tenha sido vista
        self._sync_matches(delay=20)
        champ = self._canon(g.get("champion") or "")
        entry = next((d for d in reversed(self._drafts)
                      if d.get("result") is None and d.get("picked") and core.norm(d["picked"]) == core.norm(champ)
                      and time.time() - d.get("ts", 0) < 4 * 3600), None)
        if entry is None:  # partida sem seleção registrada (ex.: programa aberto depois)
            entry = {"ts": g.get("ts", time.time()), "position": "", "picked": champ}
            self._drafts.append(entry)
        entry["result"] = "remake" if g.get("remake") else "win" if g.get("win") else "loss"
        entry["length"] = g.get("length", 0)
        if g.get("remake"):  # remake não conta no histórico nem gera relatório
            self._save_drafts()
            self._last_game = dict(entry)
            return
        for k in ("kda", "cs", "damage", "items"):
            if g.get(k) is not None:
                entry[k] = g[k]
        threading.Thread(target=self._post_game, args=(entry,), daemon=True).start()
        self._save_drafts()
        self._last_game = dict(entry)

    def _post_game(self, entry):
        """Resumo pós-jogo: comparou a build com a recomendada e com a média do campeão."""
        try:
            champ, pos = entry.get("picked"), entry.get("position") or None
            page = self.champion_page(champ, pos) if champ else {"ok": False}
            if page.get("ok"):
                core_ids = [it["id"] for it in ((page.get("core_list") or [{}])[0].get("items") or [])]
                made = set(entry.get("items") or [])
                entry["build"] = {"recommended": [{"id": i, "name": n} for i, n in
                                                  ((it["id"], it["name"]) for it in ((page.get("core_list") or [{}])[0].get("items") or []))],
                                  "hit": sum(1 for i in core_ids if i in made), "of": len(core_ids)}
                st = page.get("stats") or {}
                entry["champWr"] = st.get("win_rate")
                entry["champKda"] = st.get("kda")
            with self._lock:
                self._save_drafts()
                if self._last_game and self._last_game.get("ts") == entry.get("ts"):
                    self._last_game = dict(entry)
            self._stats_rev += 1
        except Exception:
            core.log_swallowed()
