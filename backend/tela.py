"""Cálculo do estado da tela (seleção e partida em andamento)."""
import copy
import time

import core
import opgg
import stats


class TelaMixin:
    def _compute_ingame(self):
        """Tela do meio da partida de ARAM / ARAM: Caos: seu campeão com a build de ARAM."""
        g = self._ingame
        champ = self._canon(g["champion"])
        cid = g["champion_id"]
        entry = self._opgg.aram_entry(cid)
        if entry is None or not entry.get("t") or time.time() - entry["t"] > 6 * 3600 or \
                (not entry.get("missing") and "options" not in entry):  # guardado por versão antiga: busca de novo
            self._opgg.want_aram([cid])
        build = None
        if entry and not entry.get("missing"):
            build = self._decorate({k: entry.get(k) for k in ("rune_page", "spells", "core", "starter", "boots", "options", "skills")})
            build.update({"win_rate": entry.get("win_rate"), "play": entry.get("play"), "tier": entry.get("tier")})
        mode = g["mode"]
        return {"mode": mode, "modeLabel": self.MODE_LABEL[mode], "position": "", "posLabel": self.MODE_LABEL[mode],
                "posHasPool": True, "enemies": [], "allies": [self._champ_obj(self._canon(a)) for a in g.get("allies", [])],
                "banned": [], "notOwned": [], "lane": None, "hasStats": True, "bans": [], "phase": "GAME",
                "myAction": None, "source": "opgg", "statsLoading": entry is None, "results": [], "inGame": True,
                "ingameChamp": {**self._champ_obj(champ), "build": build, "missing": bool(entry and entry.get("missing"))}}

    def _compute_live(self):
        s = self._session
        if not s and self._ingame and self._ingame.get("mode") in ("aram", "mayhem") and self._ingame.get("champion"):
            return self._compute_ingame()
        if not s and self._ingame and self._ingame.get("mode") == "sr" and self._ingame.get("champion"):
            g = self._ingame
            pos = g.get("position") or (self._roles(g["champion_id"]) or [""])[0]
            return {"mode": "sr", "inGame": True, "queueKind": g.get("queue"),
                    "ingameSR": {**self._champ_obj(self._canon(g["champion"])), "pos": pos, "queue": g.get("queue"),
                                 "friends": [{"name": f.get("name") or "Seu amigo",
                                              "champ": self._champ_obj(self._canon(f["champion"])),
                                              "pos": f.get("position") or (self._roles(self._id(f["champion"])) or [""])[0]
                                              if self._id(f["champion"]) is not None else ""}
                                             for f in g.get("friends") or [] if f.get("champion")]},
                    "results": [], "enemies": [], "allies": [], "banned": [], "position": pos}
        if not s and self._arena_last and time.time() - self._arena_last["ts"] < 90 * 60:
            a = self._arena_last
            return {"mode": "arena", "modeLabel": "Arena", "position": "", "posLabel": "Arena", "posHasPool": True,
                    "enemies": [], "allies": [self._champ_obj(n) for n in a["allies"]], "banned": [], "notOwned": [],
                    "lane": None, "hasStats": False, "bans": [], "phase": "GAME", "myAction": None, "source": "own",
                    "statsLoading": False, "results": [], "duo": self._champ_obj(a["allies"][0]) if a["allies"] else None,
                    "arenaPicked": self._arena_picked(a["champ"], a["allies"]), "arenaMeta": [], "inGame": True}
        if not s:
            return None
        return self._compute_session(s)

    def simulate_draft(self, position, allies=(), enemies=(), banned=()):
        """Simulador de draft: a mesma recomendação da seleção, com os times montados à mão (fora da fila)."""
        known = lambda names: [n for n in (self._canon(x) for x in (names or [])[:5]) if self._id(n) is not None]
        allies, enemies, banned = known(allies), known(enemies), known(list(banned or [])[:10])
        s = {"phase": "SIMULADOR", "my_champion": "", "bench": [], "my_locked": False, "my_action": None,
             "position": position if position in core.POS_LABEL else "", "enemies": enemies, "allies": allies,
             "ally_locked": allies, "ally_positions": {}, "banned": banned, "ally_ban_hovers": [], "mode": "sr", "queue": None,
             "team_picks": [{"champ": a, "position": "", "me": False, "locked": True} for a in allies]}
        try:
            r = self._compute_session(s)
        except Exception as e:  # noqa: BLE001 - o simulador mostra o erro em vez de quebrar a tela
            core.log_swallowed()
            return {"ok": False, "msg": f"Não consegui calcular ({e.__class__.__name__})."}
        return {"ok": True, **r}

    def _compute_session(self, s):
        source = self._source()
        summary = self._stats_summary()
        has_stats = source == "opgg" or summary["total"] > 0 or summary["mine"] > 0

        # tudo convertido para o mesmo nome (o do seu cliente), comparando por id
        cfg = copy.deepcopy(self._cfg)
        for pos, champs in cfg["pool"].items():
            for c in champs:
                c["champ"] = self._canon(c["champ"])
        cfg["matchups"] = {self._canon(me): {self._canon(e): v for e, v in t.items()}
                           for me, t in cfg["matchups"].items()}
        enemies = [self._canon(n) for n in s["enemies"]]
        allies = [self._canon(n) for n in s["allies"]]
        for tp in s.get("team_picks") or []:  # o que os aliados marcaram também entra (combina com o seu duo)
            n = self._canon(tp.get("champ") or "")
            if n and not tp.get("me") and core.norm(n) not in {core.norm(a) for a in allies}:
                allies.append(n)
        banned = [self._canon(n) for n in s["banned"]]
        position = s["position"]

        # aliado que só marcou (sem travar) não tira o campeão de você
        locked = [self._canon(n) for n in s.get("ally_locked", s["allies"])]
        unavailable = {core.norm(n) for n in enemies + locked + banned}
        not_owned = []
        if s.get("owned"):
            owned = {self._id(n) for n in s["owned"]}
            for c in core.pool_champs(cfg, position):
                if self._id(c["champ"]) not in owned:
                    unavailable.add(core.norm(c["champ"]))
                    not_owned.append(c["champ"])

        names = {**self._db.champ_names(), **{i: c["name"] for i, c in self._champs.items()}}
        ally_ids = [i for i in (self._id(n) for n in allies) if i is not None]
        excluded_ids = {i for i in (self._id(n) for n in allies + banned) if i is not None}
        mode = s.get("mode") or "sr"
        if mode in ("other", "tft"):  # modos especiais no mapa do SR: a recomendação de SR ainda ajuda
            mode = "sr"
        if mode in ("aram", "mayhem"):
            return self._compute_aram(s, cfg, mode, allies, ally_ids, names)
        if mode == "arena":
            return self._compute_arena(s, cfg, allies, ally_ids, banned + enemies)
        stats_fn = None
        if source == "opgg":
            if position not in self._cfg["pool"] or not self._cfg["pool"].get(position):
                self._opgg.want({position: [self._id(c["champ"]) for c in core.pool_champs(cfg, position)]},
                                self._cfg.get("riot_id", ""), self._cfg.get("region", "br1"))

            def stats_fn(champ, pos, enemy_names):
                cid = self._id(champ)
                if cid is None:
                    return 0.0, [], {}
                eids = [self._id(e) for e in enemy_names if self._id(e) is not None]
                pts, why, _g, parts = self._opgg.evaluate(cid, pos, eids, names, self._riot_key(),
                                                          ally_ids=ally_ids, excluded=excluded_ids)
                cp, cwhy = self._comp_effect(cid, ally_ids)
                if cp:
                    parts["comp"] = cp
                    pts += cp
                    why = why + cwhy
                return pts, why, parts
        elif has_stats:
            def stats_fn(champ, pos, enemy_names):
                cid = self._id(champ)
                if cid is None:
                    return 0.0, [], {}
                eids = [self._id(e) for e in enemy_names if self._id(e) is not None]
                pts, why, _g, parts = stats.evaluate(self._db, cid, pos, eids, names)
                return pts, why, parts

        results = core.recommend(cfg, position, enemies, unavailable, stats_fn)
        lane_id = results[0][4].get("lane_id") if results else None
        if lane_id is None and position in opgg.POS_OPGG:
            # sem lista nessa rota: acha o inimigo que mais joga na sua rota
            for n in enemies:
                i = self._id(n)
                if i is not None and self._roles(i)[:1] == [position]:
                    lane_id = i
                    break
        lane_counters = None
        if source == "opgg" and lane_id is not None and position in opgg.POS_OPGG:
            pool_ids = {self._id(c["champ"]) for c in core.pool_champs(cfg, position)}
            taken = {i for i in (self._id(x) for x in enemies + allies + banned) if i is not None}
            rows, loading = self._opgg.lane_counters(lane_id, position, exclude=taken)
            owned_ids = {self._id(n) for n in s.get("owned") or []} - {None}
            lane_counters = {"vs": self._champ_obj(self._canon(names.get(lane_id) or self._champs.get(lane_id, {}).get("name", ""))),
                             "loading": loading,
                             "list": [{**self._champ_obj(self._canon(names.get(c) or self._champs.get(c, {}).get("name", str(c)))),
                                       "wr": round(wr * 100, 1), "games": games, "inPool": c in pool_ids,
                                       "owned": c in owned_ids if owned_ids else True}
                                      for c, wr, games in rows]}
        bans, bans_for = [], []
        team_picks = [tp for tp in (s.get("team_picks") or []) if self._id(tp.get("champ") or "") is not None]
        if source == "opgg" and (position in opgg.POS_OPGG or team_picks):
            taken = {i for i in (self._id(n) for n in enemies + allies + banned) if i is not None}
            merged = {}  # inimigo -> {"t": ameaça, "vs": [(campeão do seu time, taxa)]}

            def add(pool, pos, weight):
                for e, threat, det in self._opgg.ban_suggestions(pool, pos, taken | {i for i, _ in pool}, names, limit=8):
                    m = merged.setdefault(e, {"t": 0.0, "vs": []})
                    m["t"] += threat * weight
                    m["vs"] += det[:2]
            # picks marcados ou travados pelo seu time: banir quem mais atrapalha essas escolhas
            my_pick = next((tp for tp in team_picks if tp.get("me")), None)
            duo_pos = self.DUO_OF.get(position)
            for tp in team_picks:
                pos = core.POS_ALIASES.get(tp.get("position"), tp.get("position"))
                if pos not in opgg.POS_OPGG:
                    pos = (self._roles(self._id(tp["champ"])) or [""])[0]
                if pos not in opgg.POS_OPGG:
                    continue
                cid = self._id(tp["champ"])
                self._opgg.want({pos: [cid]}, urgent=True)
                taken.discard(cid)
                w = 1.4 if tp.get("me") else 1.15 if pos == duo_pos else 0.8
                add([(cid, 5.0 if tp.get("me") else 4.0)], pos, w)
                bans_for.append({"name": self._canon(tp["champ"]), "me": bool(tp.get("me")), "pos": pos,
                                 "posLabel": core.POS_LABEL.get(pos, pos)})
            # sem pick seu marcado: também pesa a sua lista da posição
            if my_pick is None and position in opgg.POS_OPGG:
                pool_ids = [(self._id(c["champ"]), float(c.get("comfort", 3))) for c in core.pool_champs(cfg, position)]
                pool_ids = [(i, cmf) for i, cmf in pool_ids if i is not None]
                if pool_ids:
                    add(pool_ids, position, 1.0)
            # seu histórico: contra quem você mais perde nessa rota
            personal = {}
            if position in opgg.POS_OPGG:
                for g in self._opgg.my_games(self._riot_key()):
                    if g.get("pos") == position and g.get("opp") is not None and g["opp"] not in taken:
                        r = personal.setdefault(g["opp"], [0, 0])
                        r[0] += 1
                        r[1] += 0 if g.get("win") else 1
            for e, m in merged.items():
                ename = self._canon(names.get(e, str(e)))
                pg, pl = personal.pop(e, [0, 0])
                seen, vs = set(), []
                for c, wr in sorted(m["vs"], key=lambda r: r[1]):
                    if c not in seen:
                        seen.add(c)
                        vs.append((c, wr))
                bans.append({**self._champ_obj(ename), "threat": round(m["t"] + (pl * 2.5 if pg >= 2 else 0), 1),
                             "reason": ", ".join(f"{self._canon(names.get(c, str(c)))} {wr * 100:.0f}%" for c, wr in vs[:3]),
                             "personal": f"Você perdeu {pl} de {pg} contra ele" if pg >= 2 and pl else ""})
            for e, (pg, pl) in personal.items():
                if pg >= 2 and pl / pg >= 0.6:
                    ename = self._canon(names.get(e, self._champs.get(e, {}).get("name", str(e))))
                    bans.append({**self._champ_obj(ename), "threat": round(pl * 2.5, 1), "reason": "",
                                 "personal": f"Você perdeu {pl} de {pg} contra ele"})
            # o que um aliado já está marcando para banir não precisa aparecer de novo
            hovered = {core.norm(n) for n in s.get("ally_ban_hovers") or []}
            bans = sorted((b for b in bans if core.norm(b["name"]) not in hovered), key=lambda b: -b["threat"])[:3]
        my_games = self._my_champ_games()
        return {
            "position": position,
            "posLabel": core.POS_LABEL.get(position, "Posição não definida"),
            "posHasPool": bool(cfg["pool"].get(position)),
            "enemies": [self._champ_obj(n) for n in enemies],
            "allies": [self._champ_obj(n) for n in allies],
            "teamPicks": [{**self._champ_obj(self._canon(tp["champ"])), "position": tp.get("position") or "", "me": bool(tp.get("me")),
                           "locked": bool(tp.get("locked"))} for tp in (s.get("team_picks") or []) if tp.get("champ") and self._id(tp.get("champ")) is not None],
            "banned": [self._champ_obj(n) for n in banned],
            "notOwned": [self._champ_obj(n) for n in not_owned],
            "lane": names.get(lane_id) and self._canon(names[lane_id]),
            "laneCounters": lane_counters,
            "comp": self._comp_report(self._id(s.get("my_champion") or "") if s.get("my_champion") else None,
                                      [self._id(a) for a in allies], [self._id(e) for e in enemies], position, cfg,
                                      {i for i in (self._id(n) for n in enemies + allies + banned) if i is not None}),
            "lost": self._safe(lambda: self._lost_picks(cfg, position, enemies, allies, banned, s)),
            "compPick": self._safe(lambda: self._comp_pick(
                position, [self._id(e) for e in enemies], [self._id(a) for a in allies],
                {i for i in (self._id(n) for n in enemies + allies + banned) if i is not None},
                ({self._id(n) for n in s["owned"]} - {None}) if s.get("owned") else set(), cfg,
                duo=self._duo_partner(s, position), ranked=[(c, sc) for sc, c, _cm, _r, _p in results])),
            "queueKind": s.get("queue"),
            "friends": self._safe(lambda: self._friends(s, cfg, enemies, allies, banned)) or [],
            "duo": next(({"partner": self._champ_obj(self._canon(n)), "pos": core.POS_ALIASES.get(p, p)}
                         for n, p in (s.get("ally_positions") or {}).items()
                         if core.POS_ALIASES.get(p, p) == self.DUO_OF.get(position)), None),
            "myChampion": ({**self._champ_obj(self._canon(s["my_champion"])), "locked": bool(s.get("my_locked"))}
                           if s.get("my_champion") else None),
            "hasStats": has_stats,
            "bans": bans,
            "bansFor": bans_for,
            "phase": s.get("phase", ""),
            "myAction": s.get("my_action"),
            "source": source,
            "statsLoading": source == "opgg" and self._opgg.status()["loading"],
            "results": [{
                "champ": champ, "alias": self._alias(champ), "score": round(score, 2),
                "comfort": comfort, "reasons": reasons,
                "parts": {k: round(v, 2) for k, v in parts.items() if k != "lane_id"},
                "myGames": my_games.get(self._id(champ), 0),
            } for score, champ, comfort, reasons, parts in results],
            "teamBanHover": [self._champ_obj(self._canon(n)) for n in s.get("ally_ban_hovers") or []],
        }

    def _my_champ_games(self):
        """Quantas partidas suas com cada campeão (OP.GG + partidas guardadas pelo cliente). Guardado por 1 min."""
        c = getattr(self, "_mcg_cache", None)
        if c and time.time() - c[0] < 60:
            return c[1]
        out = {}
        try:
            for g in list(self._opgg.my_games(self._riot_key())) + list(self._mm.games()):
                cid = g.get("champ")
                if isinstance(cid, int):
                    out[cid] = out.get(cid, 0) + 1
        except Exception:  # noqa: BLE001 - contagem é só um aviso; nunca derruba a seleção
            core.log_swallowed()
        self._mcg_cache = (time.time(), out)
        return out
