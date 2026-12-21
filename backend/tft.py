"""TFT: set, builds por estilo, sets antigos, Duplas, janela por cima do jogo e loja."""
import os
import re
import threading
import time
import urllib.error
import urllib.request
import urllib.parse

import core
import opgg
import tftset
import shop
import sources


class TftMixin:
    # ---- TFT: dados do set e montador de comps -----------------------------
    def tft_set(self):
        """Unidades e traits do set atual (para explorar e montar comps)."""
        try:
            meta = self._opgg.tft_meta()
        except (opgg.OPGGError, urllib.error.URLError, OSError, ValueError) as e:
            return {"ok": False, "msg": f"Não consegui buscar as comps de TFT ({e})."}
        n = meta.get("set")
        if not n:
            m = re.search(r"TFTSet(\d+)", str((meta.get("decks") or [{}])[0].get("teamCode") or ""))
            n = int(m.group(1)) if m else None
        if not n:
            return {"ok": False, "msg": "Não consegui descobrir o set atual do TFT."}
        if not hasattr(self, "_tftset"):
            self._tftset, self._tftset_busy = tftset.TFTSet(), False
        have = self._tftset.cached(n)
        lcu = self._lcu()
        retry = have is not None and have.get("source") == "estimado" and lcu is not None and time.time() - getattr(self, "_tftset_try", 0) > 600
        if (have is None or retry) and not self._tftset_busy:
            self._tftset_busy, self._tftset_try = True, time.time()

            def run():
                try:
                    get = lambda url: sources.http_get(url, timeout=30)
                    dd = {}
                    try:
                        dd = get(f"https://ddragon.leagueoflegends.com/cdn/{self._dd_version}/data/pt_BR/tft-champion.json").get("data") or {}
                    except Exception:
                        core.log_swallowed()
                    self._tftset.build(n, meta.get("decks"), lcu=lcu, http_get=get, ddragon=dd)
                except Exception:
                    core.log_error("tft_set")
                finally:
                    self._tftset_busy = False
            threading.Thread(target=run, daemon=True).start()
        if have is None:
            return {"ok": True, "loading": True, "set": n}
        return {"ok": True, "loading": False, **have}

    # ---- builds por estilo (AD, AP, tanque...), do coletor do projeto -----------------
    STYLE_POS = {"top": "top", "jungle": "jungle", "mid": "middle", "adc": "bottom", "support": "utility"}

    def build_styles(self, champ, pos=None):
        """Builds do campeão separadas por estilo, com as diferentes da principal (ex.: Akali AD, Ezreal AP)."""
        cid = self._id(champ)
        if cid is None:
            return {"ok": False, "msg": "Campeão desconhecido."}
        d = self._shared("builds")
        if d is None:
            return {"ok": True, "rows": [], "pending": True}
        entry = (d.get("champions") or {}).get(str(cid)) or {}
        names = self._items_info()
        runes, spells = self._extras.get("runes", {}), self._extras.get("spells", {})
        pos = core.POS_ALIASES.get(pos, pos) if pos else None
        rows = []
        for b in entry.get("builds") or []:
            bpos = self.STYLE_POS.get(b.get("pos"), b.get("pos"))
            if b.get("games", 0) < 8:
                continue
            item = lambda i: {"id": i, "name": names.get(i) or str(i)}
            rk = runes.get(b.get("rune")) or {}
            rows.append({"pos": bpos, "posLabel": core.POS_LABEL.get(bpos, bpos), "style": b["style"], "main": b.get("main"),
                         "games": b["games"], "win": b["win"], "share": b.get("share", 0),
                         "items": [item(i) for i in b.get("items") or [] if i in names],
                         "boots": item(b["boots"]) if b.get("boots") in names else None,
                         "rune": {"id": b.get("rune"), "name": rk.get("name", ""), "icon": rk.get("icon", "")} if b.get("rune") else None,
                         "spells": [{"id": x, "name": (spells.get(x) or {}).get("name", "")} for x in b.get("spells") or []]})
        if pos:
            rows.sort(key=lambda r: (r["pos"] != pos, not r["main"], -r["games"]))
        return {"ok": True, "rows": rows, "updated": d.get("updated"), "patch": d.get("patch")}

    AP_STYLES, AD_STYLES = {"AP"}, {"AD", "Crítico", "Letalidade", "On-hit"}

    @staticmethod
    def exotic_kind(style, dmg, tags):
        """Por que a build é exótica (ex.: "AP num campeão de dano físico"), ou None se é a forma normal."""
        if dmg == "AD" and style in ("AP",):
            return "AP num campeão de dano físico"
        if dmg == "AP" and style in ("AD", "Crítico", "Letalidade", "On-hit"):
            return f"{style} num campeão de dano mágico"
        if style == "Tanque" and not ({"Tank", "Fighter"} & set(tags or [])):
            return "tanque num campeão que não é de linha de frente"
        if style == "Crítico" and "Marksman" not in (tags or []) and dmg == "AD":
            return "crítico fora dos atiradores"
        return None

    def exotic_builds(self, min_games=8):
        """Builds fora do comum de todos os campeões (Ezreal AP, Irelia AP, Katarina AD, Akali AD...)."""
        d = self._shared("builds")
        if d is None:
            return {"ok": True, "rows": [], "pending": True}
        names = self._items_info()
        runes = self._extras.get("runes", {})
        rows = []
        for cid, entry in (d.get("champions") or {}).items():
            try:
                cid = int(cid)
            except ValueError:
                continue
            ch = self._champs.get(cid) or {}
            dmg, tags = self._dmg(cid), ch.get("tags") or []
            main_games = max((b.get("games", 0) for b in entry.get("builds") or [] if b.get("main")), default=0)
            for b in entry.get("builds") or []:
                why = self.exotic_kind(b.get("style"), dmg, tags)
                if not why or b.get("games", 0) < min_games:
                    continue
                bpos = self.STYLE_POS.get(b.get("pos"), b.get("pos"))
                rk = runes.get(b.get("rune")) or {}
                name = self._canon(ch.get("name") or "") or ch.get("name") or str(cid)
                rows.append({"champ": name, "alias": ch.get("alias") or "", "style": b["style"], "why": why,
                             "pos": bpos, "posLabel": core.POS_LABEL.get(bpos, bpos), "games": b["games"], "win": b["win"],
                             "share": b.get("share", 0), "mainGames": main_games,
                             "items": [{"id": i, "name": names.get(i) or str(i)} for i in b.get("items") or [] if i in names],
                             "boots": {"id": b["boots"], "name": names.get(b["boots"], "")} if b.get("boots") in names else None,
                             "rune": {"id": b.get("rune"), "name": rk.get("name", "")} if b.get("rune") else None})
        # vitória suavizada (poucas partidas puxam para 50%) para não premiar 3 jogos de sorte
        rows.sort(key=lambda r: -((r["win"] * r["games"] + 0.5 * 30) / (r["games"] + 30)))
        return {"ok": True, "rows": rows, "updated": d.get("updated"), "patch": d.get("patch")}

    REGION_LABEL = {"BR": "Brasil", "NA": "América do Norte", "EUW": "Europa Oeste", "KR": "Coreia", "EUNE": "Europa Nórdica", "LAN": "LAN", "LAS": "LAS"}

    def _common_items(self, cid, pos):
        """Itens da build comum do campeão na rota (OP.GG), para saber o que é diferente."""
        try:
            d = self._opgg.champion_page(cid, pos)
        except Exception:
            core.log_swallowed()
            return None
        ids = set()
        for k in ("core_list", "fourth_list", "fifth_list", "sixth_list", "last_list", "boots_list", "starter_list"):
            for e in d.get(k) or []:
                ids.update(i["id"] for i in e.get("items") or [])
        return ids

    def pro_signatures(self, champ=None, limit=60):
        """Itens "assinatura" dos melhores jogadores de cada campeão: o que eles fazem muito e quase ninguém faz.

        Com campeão: compara com a build comum do OP.GG daquela rota. Sem campeão: lista os casos mais
        marcantes de todos os campeões (item em 50%+ das partidas do jogador e em até 20% das dos outros do topo).
        """
        d = self._shared("builds")
        if d is None:
            return {"ok": True, "rows": [], "pending": True}
        names = self._items_info()
        champs = d.get("champions") or {}
        want = self._id(champ) if champ else None
        if champ and want is None:
            return {"ok": False, "msg": "Campeão desconhecido."}
        rows = []
        for cid, entry in champs.items():
            try:
                cid = int(cid)
            except ValueError:
                continue
            if want is not None and cid != want:
                continue
            ch = self._champs.get(cid) or {}
            common = {}
            for p in entry.get("players") or []:
                pos = self.STYLE_POS.get(p.get("pos"), p.get("pos")) or ""
                if want is not None and pos and pos not in common:
                    common[pos] = self._common_items(cid, pos) if pos in opgg.POS_OPGG else None
                sig = []
                for it in p.get("items") or []:
                    if it["id"] not in names:
                        continue
                    outside = common.get(pos)
                    unusual = (it["id"] not in outside) if outside else it.get("all", 1) <= 0.2
                    if it["rate"] >= (0.4 if want is not None else 0.5) and unusual:
                        sig.append({"id": it["id"], "name": names[it["id"]], "rate": it["rate"], "all": it.get("all")})
                if not sig and want is None:
                    continue
                rows.append({"champ": self._canon(ch.get("name") or "") or ch.get("name") or str(cid), "alias": ch.get("alias") or "",
                             "region": p["region"], "regionLabel": self.REGION_LABEL.get(p["region"], p["region"]), "rank": p["rank"],
                             "games": p["games"], "win": p["win"], "pos": pos, "posLabel": core.POS_LABEL.get(pos, pos),
                             "signature": sig, "items": [{"id": i["id"], "name": names.get(i["id"], ""), "rate": i["rate"]}
                                                         for i in p.get("items") or [] if i["id"] in names][:7]})
        rows.sort(key=lambda r: (-(max((x["rate"] - (x.get("all") or 0)) for x in r["signature"]) if r["signature"] else 0), r["rank"]))
        return {"ok": True, "rows": rows[:limit] if want is None else sorted(rows, key=lambda r: (r["rank"], r["region"])),
                "updated": d.get("updated"), "patch": d.get("patch")}

    # ---- TFT: sets antigos e Duplas (coletados pelo projeto, publicados no site) --------
    SET_NAMES = {"2": "Rise of the Elements", "3": "Galaxies", "3.5": "Return to the Stars", "4": "Fates",
                 "4.5": "Festival of Beasts", "5": "Reckoning", "5.5": "Dawn of Heroes", "6": "Gizmos & Gadgets",
                 "6.5": "Neon Nights", "7": "Dragonlands", "7.5": "Uncharted Realms", "8": "Monsters Attack!",
                 "8.5": "Glitched Out!", "9": "Runeterra Reforged", "9.5": "Horizonbound", "10": "Remix Rumble",
                 "11": "Inkborn Fables", "12": "Magic n' Mayhem", "13": "Into the Arcane", "14": "Cyber City"}  # nomes oficiais

    def _shared(self, name):
        attr = "_sh_" + name
        if getattr(self, attr, None) is None:
            setattr(self, attr, sources.SharedData(name))
        return getattr(self, attr).get(require_public=True)

    def tft_archive_sets(self):
        """Sets que podem ser abertos: o atual e os antigos guardados no arquivo do projeto."""
        a = self._shared("tft_archive") or {}
        rows = []
        for label, st in (a.get("sets") or {}).items():
            if not st.get("units"):
                continue
            c = st.get("comps") or {}
            rows.append({"set": label, "name": self.SET_NAMES.get(label) or (st.get("name") if not str(st.get("name", "")).startswith("Set") else ""),
                         "units": len(st["units"]), "comps": bool(c.get("ranked") or c.get("ranked_matches") or c.get("doubles"))})
        rows.sort(key=lambda r: float(r["set"]), reverse=True)
        return {"ok": True, "current": a.get("current"), "sets": rows, "loading": a == {}}

    def tft_archive_set(self, label):
        a = self._shared("tft_archive") or {}
        st = (a.get("sets") or {}).get(str(label))
        if not st or not st.get("units"):
            return {"ok": False, "msg": "Esse set ainda não está no arquivo. Tente de novo mais tarde."}
        return {"ok": True, "archived": True, "set": st["set"], "name": self.SET_NAMES.get(str(label), ""),
                "source": "arquivo", "units": st["units"], "traits": st["traits"], "comps": st.get("comps") or {}}

    def tft_doubles(self):
        """Comps do modo Duplas do set atual, somadas das partidas seguidas pelo coletor."""
        d = self._shared("tft_doubles")
        if d is None:
            return {"ok": True, "rows": [], "pending": True}
        sets = d.get("sets") or {}
        try:
            cur = str(self._opgg.tft_meta().get("set") or "")
        except Exception:
            core.log_swallowed()
            cur = ""
        key = cur if cur in sets else (max(sets, key=lambda x: float(x)) if sets else None)
        return {"ok": True, "set": key, "rows": sets.get(key) or [], "updated": d.get("updated")}

    def tft_item_library(self):
        """Itens do TFT separados por categoria, com o que cada um faz."""
        try:
            r = self._opgg.tft_items()
        except (opgg.OPGGError, urllib.error.URLError, OSError, ValueError) as e:
            return {"ok": False, "msg": f"Não consegui buscar os itens do TFT ({e})."}
        return {"ok": True, **r}

    def tft_augment_list(self):
        """Aprimoramentos do TFT com descrição (sem taxas de vitória, só o que cada um faz)."""
        try:
            rows = self._opgg.tft_augments()
        except (opgg.OPGGError, urllib.error.URLError, OSError, ValueError) as e:
            return {"ok": False, "msg": f"Não consegui buscar os aprimoramentos ({e})."}
        tiers = {"silver": "Prata", "gold": "Ouro", "prism": "Prismático", "prismatic": "Prismático"}
        out = [{"key": r.get("apiName"), "name": r.get("name") or "", "desc": r.get("desc") or "", "tier": tiers.get(str(r.get("tier")).lower(), ""),
                "img": r.get("imageUrl") or ""} for r in rows if r.get("apiName") and r.get("name")]
        return {"ok": True, "augments": sorted(out, key=lambda a: a["name"])}

    def tft_custom_code(self, keys):
        """Código do Planejador de Time para uma comp montada no app."""
        data = getattr(self, "_tftset", None) and self._tftset.data
        if not data:
            return {"ok": False, "msg": "Os dados do set ainda estão carregando."}
        codes = {u["key"]: u.get("code") for u in data["units"]}
        got = [codes.get(k) for k in list(keys or [])[:10]]
        if not any(got):
            return {"ok": False, "msg": "Não tenho o código dessas unidades ainda. Abra o cliente do LoL e tente de novo."}
        code = tftset.team_code(got, data["set"])
        missing = sum(1 for c in got if not c)
        return {"ok": self.copy_text(code), "code": code, "missing": missing}

    def tft_saved(self):
        return list(self._cfg.get("tft_saved") or [])

    def tft_save_comp(self, comp):
        """Guarda uma comp montada (nome, unidades com itens e estrelas, aprimoramentos)."""
        if not isinstance(comp, dict):
            return False
        clean = {"id": str(comp.get("id") or int(time.time() * 1000))[:40], "name": str(comp.get("name") or "Minha comp")[:60],
                 "units": [{"key": str(u.get("key"))[:60], "stars": int(u.get("stars") or 1) if str(u.get("stars") or 1).isdigit() else 1,
                            "items": [str(i)[:60] for i in (u.get("items") or [])][:3]} for u in (comp.get("units") or [])[:20] if isinstance(u, dict)],
                 "augments": [str(a)[:60] for a in (comp.get("augments") or [])][:3], "set": comp.get("set"),
                 "bonus": max(0, min(10, int(comp.get("bonus") or 0))) if str(comp.get("bonus") or 0).isdigit() else 0}
        with self._lock:
            saved = [c for c in (self._cfg.get("tft_saved") or []) if c.get("id") != clean["id"]]
            self._cfg["tft_saved"] = ([clean] + saved)[:40]
            self._save()
        return clean

    def tft_delete_comp(self, comp_id):
        with self._lock:
            self._cfg["tft_saved"] = [c for c in (self._cfg.get("tft_saved") or []) if c.get("id") != comp_id]
            self._save()
        return True

    def tft_use_custom(self, comp):
        """Usa uma comp montada no app na janela de TFT durante a partida."""
        if not isinstance(comp, dict) or not comp.get("units"):
            return False
        deck = {"id": "custom:" + str(comp.get("id") or int(time.time()))[:40], "name": {"pt_BR": str(comp.get("name") or "Minha comp")[:60]},
                "units": [{"key": str(u.get("key")), "items": [str(i) for i in (u.get("items") or [])][:3], "tier": int(u.get("stars") or 1),
                           "isCore": bool(u.get("items")), "priority": None, "cell": None} for u in comp["units"][:20]],
                "traits": comp.get("traits") or [], "teamCode": comp.get("teamCode") or "", "badge": [], "stat": {}}
        with self._lock:
            self._cfg["tft_custom_deck"] = deck
        self.tft_select(deck["id"])
        return True

    def tft_unit_items(self, unit):
        if not re.fullmatch(r"[A-Za-z0-9_]{2,60}", str(unit)):
            return {"ok": False, "msg": "Unidade inválida."}
        try:
            return {"ok": True, "builds": self._opgg.tft_unit_items(unit)}
        except (opgg.OPGGError, urllib.error.URLError, OSError, ValueError) as e:
            return {"ok": False, "msg": f"Não consegui buscar os itens ({e})."}

    # ---- TFT: janela por cima do jogo e leitura da loja -------------------
    def _tft_deck(self):
        deck_id = self._cfg.get("tft_deck")
        hit = self._opgg._compare_cache.get(("tft",))
        if deck_id and str(deck_id).startswith("custom:"):
            return self._cfg.get("tft_custom_deck"), hit[1] if hit else None
        if not deck_id or not hit:
            return None, hit[1] if hit else None
        meta = hit[1]
        return next((d for d in meta["decks"] if d.get("id") == deck_id), None), meta

    def tft_unit_name(self, key):
        core_ = re.sub(r"^DA_\d+_", "", str(key))
        core_ = re.sub(r"^DA_|^TFT\d+_", "", core_)
        core_ = re.sub(r"\d+", "", core_).strip("_")
        base = core_.split("_")[0]
        cid = self._id(base)
        if cid is not None:
            return self._champs[cid]["name"]
        for n, i in sorted(self._names_index.items(), key=lambda kv: -len(kv[0])):
            if len(n) >= 3 and core.norm(base).startswith(n):
                return self._champs[i]["name"]
        return re.sub(r"([a-z])([A-Z])", r"\1 \2", core_.replace("_", " "))

    def _tft_all_units(self):
        """Todas as unidades que aparecem nas comps do meta: {chave: nome}."""
        hit = self._opgg._compare_cache.get(("tft",))
        if not hit:
            return {}
        if getattr(self, "_tft_units_cache", (None,))[0] is not hit:
            keys = set()
            for d in hit[1].get("decks", []):
                keys |= {u.get("key") for u in d.get("units", [])}
                for phase in ("early", "middle"):
                    keys |= {u.get("characterId") for u in (d.get(phase) or {}).get("units", [])}
            self._tft_units_cache = (hit, {k: self.tft_unit_name(k) for k in keys if k})
        return self._tft_units_cache[1]

    def _same_unit(self, a, b):
        return core.norm(self.tft_unit_name(a)) == core.norm(self.tft_unit_name(b))

    def _shop_targets(self):
        deck, _ = self._tft_deck()
        units = dict(self._tft_all_units())
        # todos os nomes de campeões entram na comparação: uma unidade fora da comp (ex.: Senna)
        # é reconhecida como ela mesma, em vez de virar a mais parecida da comp (Leona)
        for u in (deck or {}).get("units", []):  # as da comp primeiro: elas ficam com a chave do TFT
            units.setdefault(u["key"], self.tft_unit_name(u["key"]))
        names_in = {core.norm(n) for n in units.values()}
        for cid, c in self._champs.items():
            if core.norm(c["name"]) not in names_in:
                units[f"LOL:{cid}"] = c["name"]
        if not deck:
            return {"units": units, "wanted": set(), "owned": set()}
        owned_names = {core.norm(self.tft_unit_name(k)) for k in self._tft_owned}
        comp_names = {core.norm(self.tft_unit_name(u["key"])) for u in deck.get("units", [])}
        # unidades da comp continuam marcadas mesmo depois de compradas: mais cópias sobem a estrela
        wanted = {k for k, n in units.items() if core.norm(n) in comp_names}
        owned = {k for k in wanted if core.norm(units[k]) in owned_names}
        return {"units": units, "wanted": wanted, "owned": owned}

    def _tft_bought(self, key):
        """Leitor da loja viu uma compra: a unidade passa a contar como sua."""
        if str(key).startswith("LOL:"):  # unidade fora das comps: guarda num formato que o nome entende
            try:
                c = self._champs.get(int(str(key)[4:])) or {}
            except ValueError:
                c = {}
            if not c:
                return
            key = "TFT_" + (c.get("alias") or re.sub(r"[^A-Za-z]", "", c.get("name", "")))
        self._tft_owned.add(key)

    def _tft_suggest(self, n=3):
        """Comps que mais aproveitam as unidades que você já tem."""
        hit = self._opgg._compare_cache.get(("tft",))
        if not hit or not self._tft_owned:
            return []
        mine = {core.norm(self.tft_unit_name(k)) for k in self._tft_owned}
        rows = []
        for d in hit[1].get("decks", []):
            units = d.get("units", [])
            got = [u for u in units if core.norm(self.tft_unit_name(u["key"])) in mine]
            if not got:
                continue
            score = sum(1.5 if u.get("isCore") else 1 for u in got)
            tier = {"OP": 4, "S": 3, "A": 2, "B": 1}.get((d.get("stat") or {}).get("opTier"), 0)
            rows.append((score + tier * 0.3, d, got))
        rows.sort(key=lambda r: -r[0])
        return [{"id": d.get("id"), "name": (d.get("name") or {}).get("pt_BR") or (d.get("name") or {}).get("en_US"),
                 "tier": (d.get("stat") or {}).get("opTier"), "have": len(got), "total": len(d.get("units", [])),
                 "haveNames": [self.tft_unit_name(u["key"]) for u in got]} for _s, d, got in rows[:n]]

    def _tft_watch(self):
        """A cada 2 s: liga a leitura da loja enquanto a janela do TFT estiver aberta (ou a partida rodando)
        com uma comp escolhida; desliga quando os dois acabam."""
        while not self._stop.is_set():
            try:
                win = shop.game_window()
                self._game_found = bool(win)
                playing = bool(win) or self._phase in ("InProgress", "GameStart", "Reconnect")
                # partida de outro modo (SR, ARAM, Arena) com a janela do TFT esquecida aberta: não lê a loja
                other = bool(self._ingame) and (self._ingame or {}).get("mode") != "tft"
                overlay_open = self._overlay_win is not None and not other
                if playing and (overlay_open or self._tft_in_game):
                    self._tft_in_game = True
                elif not playing and self._tft_in_game and not overlay_open:
                    self._tft_in_game = False
                # a loja só existe com a janela do jogo aberta: sem ela, não tira imagens da tela à toa
                run = (self._cfg.get("tft_shop_reader", True) and self._cfg.get("tft_deck")
                       and bool(win) and (overlay_open or self._tft_in_game))
                if run:
                    self._shop.start()      # não faz nada se já estiver lendo
                elif self._shop.state.get("running"):
                    self._shop.stop()
            except Exception as e:
                core.log_swallowed()
                self._shop.state["error"] = f"Erro ao procurar o jogo: {e}"
            self._stop.wait(2 if self._game_found or self._tft_in_game else 5)  # sem jogo aberto: olha menos

    def _on_tft_start(self):
        try:
            self._opgg.tft_meta()
        except Exception:
            core.log_swallowed()
        if self._cfg.get("tft_auto_overlay", True):
            self.open_tft_overlay()
        if self._cfg.get("tft_shop_reader", True) and self._cfg.get("tft_deck"):
            self._shop.start()

    def tft_select(self, deck_id):
        with self._lock:
            self._cfg["tft_deck"] = str(deck_id)
            self._save()
        self._tft_owned = set()
        if self._tft_in_game and self._cfg.get("tft_shop_reader", True):
            self._shop.start()
        return True

    def tft_toggle_owned(self, key):
        same = {k for k in self._tft_owned if self._same_unit(k, key)}
        if same:
            self._tft_owned -= same
        else:
            self._tft_owned.add(key)
        return sorted(self._tft_owned)

    def set_tft_options(self, opts):
        with self._lock:
            for k in ("tft_auto_overlay", "tft_shop_reader", "tft_mark_game"):
                if k in opts:
                    self._cfg[k] = bool(opts[k])
            if "shop_offset" in opts:
                self._cfg["shop_offset"] = max(-0.1, min(0.1, float(opts["shop_offset"])))
                self._shop.offset_y = self._cfg["shop_offset"]
            self._save()
        if "tft_mark_game" in opts:
            self._shop.set_mark_game(self._cfg["tft_mark_game"])
        if not self._cfg.get("tft_shop_reader", True):
            self._shop.stop()
        elif self._tft_in_game and self._cfg.get("tft_deck"):
            self._shop.start()
        return True

    def tft_shop_test(self):
        """Lê a loja agora (para testar com o jogo aberto) e salva uma imagem da faixa lida."""
        if not self._shop.available():
            return {"ok": False, "msg": self._shop.state.get("error") or "Leitura da loja indisponível."}
        try:
            path = self._shop.snapshot(os.path.join(core.data_dir(), "loja.png"))
            slots, _reg = self._shop.read_once()
        except Exception as e:
            core.log_swallowed()
            return {"ok": False, "msg": f"Não consegui ler a loja: {e}"}
        found = [s["text"] or "(vazio)" for s in slots]
        return {"ok": True, "msg": "Loja lida: " + " | ".join(found), "image": path}

    def tft_craft(self, components):
        """Componentes que você tem -> itens prontos possíveis, os da sua comp primeiro, com quem deve usar."""
        _hit = self._opgg._compare_cache.get(("tft",))
        meta = _hit[1] if _hit else {}
        recipes, names = meta.get("recipes") or {}, meta.get("items") or {}
        deck, _ = self._tft_deck()
        holders = {}
        for u in (deck or {}).get("units", []):
            for it in u.get("items") or []:
                if it:
                    holders.setdefault(it, []).append(self.tft_unit_name(u["key"]))
        have = {}
        for c in components or []:
            have[c] = have.get(c, 0) + 1
        out = []
        for item, (a, b) in recipes.items():
            ok = have.get(a, 0) >= (2 if a == b else 1) and have.get(b, 0) >= 1
            if ok:
                out.append({"id": item, "name": names.get(item, item), "parts": [a, b],
                            "partNames": [names.get(a, a), names.get(b, b)], "for": holders.get(item, [])})
        out.sort(key=lambda x: (not x["for"], x["name"]))
        return {"items": out[:24], "components": [{"id": k, "name": v} for k, v in (meta.get("components") or {}).items()]}

    def tft_comp_augments(self, deck_id=None):
        """Aumentos que combinam com os traços da comp (pelo nome do traço no aumento, não por estatística)."""
        try:
            augs = self._opgg.tft_augments()
        except (opgg.OPGGError, urllib.error.URLError, OSError, ValueError) as e:
            return {"ok": False, "msg": f"Não consegui buscar os aumentos ({e})."}
        deck, _ = self._tft_deck()
        if deck_id:
            hit = self._opgg._compare_cache.get(("tft",))
            deck = next((d for d in (hit[1]["decks"] if hit else []) if d.get("id") == deck_id), deck)
        if not deck:
            return {"ok": False, "msg": "Escolha uma comp."}
        traits = []
        for t in sorted(deck.get("traits") or [], key=lambda t: -(t.get("style") or 0)):
            core_ = re.sub(r"^(TFT\d+_|DA_\d+_|DA_)", "", str(t.get("key", "")))
            core_ = re.sub(r"\d+$", "", core_)
            if core_ and (t.get("style") or 0) > 0:
                traits.append(core_.lower())
        tier_pt = {"silver": "Prata", "gold": "Ouro", "prism": "Prismático", "prismatic": "Prismático"}
        found = []
        for a in augs:
            api = str(a.get("apiName", "")).lower()
            hit_t = next((t for t in traits if t and (t in api or (len(t) > 4 and t.rstrip("s") in api))), None)
            if hit_t:
                found.append({"name": a.get("name"), "desc": re.sub(r"<[^>]+>", " ", str(a.get("desc") or "")).strip(),
                              "tier": tier_pt.get(str(a.get("tier")).lower(), a.get("tier")), "img": a.get("imageUrl"),
                              "trait": hit_t, "rank": traits.index(hit_t)})
        found.sort(key=lambda a: (a["rank"], {"Prismático": 0, "Ouro": 1, "Prata": 2}.get(a["tier"], 3)))
        return {"ok": True, "augments": found[:12]}

    def tft_overlay_state(self):
        deck, meta = self._tft_deck()
        st = self._shop.state
        names = {}
        if deck:
            for u in deck.get("units", []):
                names[u["key"]] = self.tft_unit_name(u["key"])
            for phase in ("early", "middle"):
                for u in (deck.get(phase) or {}).get("units", []):
                    names[u["characterId"]] = self.tft_unit_name(u["characterId"])
        return {
            "deck": deck, "names": names, "items": (meta or {}).get("items", {}), "set": (meta or {}).get("set"), "imgBase": self._images.base,
            "recipes": (meta or {}).get("recipes", {}), "components": (meta or {}).get("components", {}),
            "decks": [{"id": d.get("id"), "name": (d.get("name") or {}).get("pt_BR") or (d.get("name") or {}).get("en_US"),
                       "tier": (d.get("stat") or {}).get("opTier")} for d in (meta or {}).get("decks", [])],
            "owned": sorted(self._tft_owned), "inGame": self._tft_in_game, "gameFound": self._game_found,
            "ownedNames": sorted({self.tft_unit_name(k) for k in self._tft_owned}),
            "suggest": self._tft_suggest(),
            "phase": self._phase,
            "level": st.get("level"),
            "theme": self._cfg.get("theme", "padrao"),
            "palette": {k: v for k, v in (self._cfg.get("skin_palette") or {}).items() if k.startswith("--")}
            if self._cfg.get("theme") == "skin" else None,
            "shop": {"running": st.get("running"), "error": st.get("error"), "updated": st.get("updated"),
                     "slots": [{**s, "unit": None if str(s.get("unit") or "").startswith("LOL:") else s.get("unit"),
                                "name": s.get("name") or (names.get(s["unit"]) if s.get("unit") else None)}
                               for s in st.get("slots", [])]},
            "options": {"auto": bool(self._cfg.get("tft_auto_overlay", True)),
                        "shop": bool(self._cfg.get("tft_shop_reader", True)),
                        "markGame": bool(self._cfg.get("tft_mark_game", True)),
                        "offset": float(self._cfg.get("shop_offset", 0.0))},
        }
