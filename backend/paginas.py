"""Métodos gerais chamados pela página: estado, lista, configurações e páginas de campeão."""
import json
import os
import re
import time
import urllib.error
import urllib.request
import urllib.parse

import core
import opgg
import sources
import stats

from backend.comum import palette_from_image


class PaginasMixin:
    # ------------------------------------------------- métodos para o JS
    def get_state(self):
        """Estado da tela (chamado a cada 1-2 s). Fica no log quando demora: a tela trava junto."""
        t0 = time.perf_counter()
        try:
            return self._get_state()
        finally:
            ms = (time.perf_counter() - t0) * 1000
            if ms > 200:
                core.log.warning("get_state demorou %.0f ms", ms)

    def _get_state(self):
        with self._lock:
            key = (json.dumps(self._session, sort_keys=True), self._cfg_rev, self._stats_rev, self._champs_rev,
                   json.dumps(self._arena_last, sort_keys=True), json.dumps(self._ingame, sort_keys=True))
            if key != self._memo_key:
                try:
                    self._memo = self._compute_live()
                    if self._session:
                        self._track_draft(self._memo)
                except Exception:  # nunca derruba a interface; o detalhe técnico fica só no log
                    core.log_error("cálculo da tela")
                    self._memo = None
                    self._status = {"text": "Não consegui montar a recomendação agora. O erro foi salvo no log.",
                                    "level": "bad"}
                self._memo_key = key
            summary = self._stats_summary()
            return {
                "arenaFocus": getattr(self, "_arena_focus", None),
                "version": core.APP_VERSION,
                "update": self._update,
                "imgBase": self._images.base,
                "status": ({**self._status, "text": f"Partida em andamento ({self.MODE_LABEL.get(self._ingame.get('mode'), '')})."}
                           if self._ingame else self._status),
                "champsRev": self._champs_rev,
                "live": self._memo,
                "pool": self._cfg["pool"],
                "matchups": self._cfg["matchups"],
                "compact": bool(self._cfg.get("compact", False)),
                "fx": self._cfg.get("fx", "full"),
                "lang": self._cfg.get("lang", "pt"),
                "startView": self._cfg.get("start_view", "live"),
                "look": {"theme": self._cfg.get("theme", "padrao"), "bg": self._cfg.get("bg_champ", ""),
                         "bgAlias": self._alias(self._cfg.get("bg_champ")) if self._cfg.get("bg_champ") else "",
                         "bgSkin": int(self._cfg.get("bg_skin", 0) or 0),
                         "bgSkinName": self._cfg.get("bg_skin_name", ""),
                         "palette": {k: v for k, v in (self._cfg.get("skin_palette") or {}).items() if k.startswith("--")}
                         if self._cfg.get("theme") == "skin" else None,
                         "volume": int(self._cfg.get("sound_vol", 40))},
                "dodge": {"at": self._dodge_at, "requeue": self._dodge_requeue},
                "me": self._me_summary_cached(),
                "patchMine": self._patch_mine(),
                "tftDeck": self._cfg.get("tft_deck"),
                "tftInGame": self._tft_in_game,
                "settings": {
                    "weights": self._cfg.get("weights", {}),
                    "install_dir": self._cfg.get("install_dir", ""),
                    "always_on_top": bool(self._cfg.get("always_on_top", True)),
                    "assist_auto": bool(self._cfg.get("assist_auto", True)),
                },
                # a chave da Riot nunca vai para a página: só se existe
                "account": {**{k: self._cfg.get(k) for k in ("region", "riot_id", "sample", "collect_target")},
                            "hasKey": bool(self._cfg.get("api_key")),
                            "keyAgeH": round((time.time() - self._cfg["api_key_at"]) / 3600, 1)
                            if self._cfg.get("api_key") and self._cfg.get("api_key_at") else None},
                "stats": {**summary, **self._stats_state},
                "source": self._source(),
                "autoPool": bool(self._cfg.get("auto_pool", True)),
                "newPatch": getattr(self, "_new_patch", None),
                "reportReady": getattr(self, "_report_ready", None),
                "countNormals": bool(self._cfg.get("count_normals", True)),
                "hiddenCount": len(self._cfg.get("hidden_auto", [])),
                "opgg": self._opgg.status(),
                "regions": [r.upper() for r in stats.REGIONS],
                "lastGame": self._last_game and self._history_row(self._last_game),
                "samples": list(stats.SAMPLES),
            }

    def _roles(self, cid):
        """Rotas em que o campeão é jogado (OP.GG); sem dados, usa a classe oficial do campeão."""
        back = {v: k for k, v in opgg.POS_OPGG.items()}
        meta = (self._opgg.cache.get("meta") or {}).get("data", {}).get(str(cid)) or {}
        roles = [back[p] for p, rate in sorted(meta.items(), key=lambda kv: -kv[1]) if p in back and rate >= 0.08]
        if roles:
            return roles
        tags = (self._champs.get(cid) or {}).get("tags") or []
        guess = {"Marksman": "bottom", "Support": "utility", "Mage": "middle", "Assassin": "middle",
                 "Fighter": "top", "Tank": "top"}
        return list(dict.fromkeys(guess[t] for t in tags if t in guess))

    def get_champions(self):
        with self._lock:
            champs = [{"id": cid, "name": c["name"], "alias": c.get("alias") or core.guess_alias(c["name"]),
                       "roles": self._roles(cid)}
                      for cid, c in self._champs.items() if core.is_real_champion(cid)]
            return {"version": self._dd_version, "champions": sorted(champs, key=lambda c: core.norm(c["name"]))}

    def set_pool(self, pos, champ, comfort, adjusted=False):
        with self._lock:
            pos = core.POS_ALIASES.get(pos, pos)
            name = self._canon(champ)
            comfort = max(1, min(5, int(comfort)))
            pool = self._cfg["pool"].setdefault(pos, [])
            for c in pool:
                if core.norm(self._canon(c["champ"])) == core.norm(name):
                    c["champ"], c["comfort"], c["auto"] = name, comfort, False
                    if adjusted:
                        c["adjusted"] = True
                    break
            else:
                pool.append({"champ": name, "comfort": comfort, "auto": False, "adjusted": bool(adjusted)})
            self._apply_auto_pool()  # se você já jogou com ele, as estrelas vêm do seu histórico
            hid = f"{core.norm(name)}|{pos}"
            if hid in self._cfg.get("hidden_auto", []):
                self._cfg["hidden_auto"].remove(hid)
            self._save()
        self._prefetch(pos)
        return True

    def remove_pool(self, pos, champ):
        with self._lock:
            pos = core.POS_ALIASES.get(pos, pos)
            target = core.norm(self._canon(champ))
            removed = [c for c in self._cfg["pool"].get(pos, []) if core.norm(self._canon(c["champ"])) == target]
            self._cfg["pool"][pos] = [c for c in self._cfg["pool"].get(pos, [])
                                     if core.norm(self._canon(c["champ"])) != target]
            # não volta sozinho na próxima atualização (vale para a lista feita pelo Riot ID e pelo cliente)
            hidden = self._cfg.setdefault("hidden_auto", [])
            if f"{target}|{pos}" not in hidden and removed:
                hidden.append(f"{target}|{pos}")
            self._save()
            return True

    def set_matchup(self, me, enemy, value):
        with self._lock:
            me, enemy = self._canon(me), self._canon(enemy)
            key, table = core.find_matchups(self._cfg, me)
            if key is None:
                key, table = me, {}
                self._cfg["matchups"][key] = table
            for existing in list(table):
                if core.norm(self._canon(existing)) == core.norm(enemy):
                    del table[existing]
            value = max(-3, min(3, int(value)))
            if value:
                table[enemy] = value
            self._save()
            return True

    def save_settings(self, settings):
        with self._lock:
            w = settings.get("weights") or {}
            self._cfg["weights"] = {"comfort": max(0.0, float(w.get("comfort", 1.0))),
                                   "matchup": max(0.0, float(w.get("matchup", 1.0)))}
            self._cfg["install_dir"] = str(settings.get("install_dir", "")).strip()
            self._cfg["always_on_top"] = bool(settings.get("always_on_top", True))
            self._save()
        if self._window is not None:
            try:
                self._window.on_top = self._cfg["always_on_top"]
            except Exception:
                core.log_swallowed()
        return True

    def save_account(self, account):
        with self._lock:
            if account.get("api_key") is not None:  # None = o campo não foi mexido: mantém a chave salva
                new_key = str(account.get("api_key") or "").strip()
                if new_key != self._cfg.get("api_key"):
                    self._cfg["api_key_at"] = time.time() if new_key else None  # chaves de desenvolvimento valem 24 h
                self._cfg["api_key"] = new_key
            region = str(account.get("region", "br1")).lower()
            old_region = str(self._cfg.get("region", "br1")).lower()
            self._cfg["region"] = region if region in stats.REGIONAL else "br1"
            new_id = re.sub(r"\s*#\s*", "#", str(account.get("riot_id", "")).strip())
            changed = new_id.lower() != str(self._cfg.get("riot_id", "")).lower() or \
                region != old_region
            if changed:
                self._cfg["hidden_auto"] = []
                self._opgg.reset_account()
                # tira os campeões automáticos da conta anterior (os que você ajustou ficam)
                for pos in list(self._cfg.get("pool", {})):
                    self._cfg["pool"][pos] = [e for e in self._cfg["pool"][pos] if not e.get("auto")]
            self._cfg["riot_id"] = new_id
            self._cfg["sample"] = account.get("sample") if account.get("sample") in stats.SAMPLES \
                else "Challenger + Grão-Mestre"
            try:
                self._cfg["collect_target"] = max(10, int(float(account.get("collect_target", 1000))))
            except (TypeError, ValueError):
                self._cfg["collect_target"] = 1000
            self._save()
        self._prefetch()
        return True

    def set_source(self, source):
        with self._lock:
            self._cfg["stats_source"] = "riot" if source == "riot" else "opgg"
            self._save()
        self._prefetch()
        return True

    def set_count_normals(self, enabled):
        """Contar (ou não) partidas normais em Seus campeões e na comparação com amigos."""
        with self._lock:
            self._cfg["count_normals"] = bool(enabled)
            self._save()
            self._apply_auto_pool()
            self._stats_rev += 1
        return True

    def set_auto_pool(self, enabled):
        with self._lock:
            self._cfg["auto_pool"] = bool(enabled)
            self._save()
            if enabled:
                self._apply_auto_pool()
        self._prefetch()
        return True

    def restore_hidden(self):
        with self._lock:
            self._cfg["hidden_auto"] = []
            self._save()
            self._apply_auto_pool()
        self._prefetch()
        return True

    def sync_account(self):
        """Baixa de novo o seu perfil e as suas partidas."""
        with self._lock:
            self._opgg.cache["profile"]["t"] = 0
            self._opgg.cache["games"]["t"] = 0
        self._prefetch()
        return True

    def champ_insights(self, champ, pos):
        with self._lock:
            cid = self._id(champ)
            if cid is None:
                return None
            pos = core.POS_ALIASES.get(pos, pos)
            data = self._opgg.insights(cid, pos, self._riot_key())
            obj = lambda e: self._champ_obj(self._champs.get(e, {}).get("name") or
                                            self._opgg.cache["champions"]["data"].get(str(e), {}).get("name") or str(e))
            conv = lambda rows: [{**obj(e), "games": g, "wins": w} for e, g, w in rows]
            return {"mine": conv(data["mine"]), "best": conv(data["best"]), "worst": conv(data["worst"]),
                    "base": data["base"]}

    def compare(self, champ_a, champ_b, pos):
        """Confronto entre dois campeões na mesma rota, com dados globais do OP.GG."""
        a, b = self._id(champ_a), self._id(champ_b)
        pos = core.POS_ALIASES.get(pos, pos)
        if a is None or b is None:
            return {"ok": False, "msg": "Escolha os dois campeões."}
        if a == b:
            return {"ok": False, "msg": "Escolha dois campeões diferentes."}
        try:
            r = self._opgg.compare(a, b, pos)
        except opgg.OPGGError as e:
            msg = str(e)
            if msg.startswith("no_data:"):
                who = self._canon(champ_a if msg.endswith(str(a)) else champ_b)
                msg = f"O OP.GG não tem partidas de {who} no {core.POS_LABEL.get(pos, pos)}."
            return {"ok": False, "msg": msg}
        except (urllib.error.URLError, OSError, ValueError) as e:
            return {"ok": False, "msg": f"Sem conexão com o OP.GG ({e.__class__.__name__})."}
        r = self._decorate(r)
        return {"ok": True, "a": {**self._champ_obj(champ_a), **r["a"]}, "b": {**self._champ_obj(champ_b), **r["b"]},
                "lane_adv": r["lane_adv"], "solo_adv": r["solo_adv"], "pos": pos,
                "posLabel": core.POS_LABEL.get(pos, pos)}

    def _decorate(self, obj):
        """Completa runas de atributo (shards) e feitiços com nomes para a página."""
        if isinstance(obj, dict):
            out = {}
            for k, v in obj.items():
                if k == "shards" and isinstance(v, list):
                    out[k] = [{"id": i, "name": self._extras["runes"].get(i, {}).get("name", str(i))} for i in v]
                elif k == "names" and isinstance(v, list) and any(isinstance(n, int) for n in v):
                    # feitiços que o OP.GG manda só com o número: usa o nome em português
                    out[k] = [self._extras["spells"].get(n, {}).get("name", str(n)) if isinstance(n, int) else n for n in v]
                else:
                    out[k] = self._decorate(v)
            return out
        if isinstance(obj, list):
            return [self._decorate(v) for v in obj]
        return obj

    def matchup_build(self, champ, opp, pos):
        """Runas, feitiços e itens recomendados de champ contra opp."""
        a, b = self._id(champ), self._id(opp)
        pos = core.POS_ALIASES.get(pos, pos)
        if a is None or b is None or a == b:
            return {"ok": False, "msg": "Confronto inválido."}
        try:
            side = self._opgg.matchup_detail(a, b, pos)
        except opgg.OPGGError as e:
            msg = str(e)
            if msg.startswith("no_data:"):
                msg = f"O OP.GG não tem dados desse confronto no {core.POS_LABEL.get(pos, pos)}."
            return {"ok": False, "msg": msg}
        except (urllib.error.URLError, OSError, ValueError) as e:
            return {"ok": False, "msg": f"Sem conexão com o OP.GG ({e.__class__.__name__})."}
        return {"ok": True, **self._decorate(side)}

    def champion_skins(self, champ):
        """Todas as skins do campeão (Data Dragon), sem os cromas, com o nome em português."""
        alias = self._alias(champ)
        if not alias:
            return {"ok": False, "msg": "Campeão desconhecido."}
        cache = getattr(self, "_skin_cache", None)
        if cache is None:
            cache = self._skin_cache = {}
        if alias not in cache:
            try:
                url = f"{core.DDRAGON}/cdn/{self._dd_version}/data/pt_BR/champion/{alias}.json"
                c = (sources.http_get(url, timeout=10).get("data") or {}).get(alias) or {}
            except (urllib.error.URLError, OSError, ValueError) as e:
                return {"ok": False, "msg": f"Não consegui buscar as skins ({e})."}
            # "parentSkin" marca as variações de cor de uma skin: elas não têm arte própria
            skins = [{"num": s.get("num", 0), "name": "Padrão" if s.get("num") == 0 else s.get("name")}
                     for s in c.get("skins") or [] if s.get("parentSkin") is None]

            def has_art(s):
                # algumas skins não têm arte no Data Dragon (ex.: 3 do Fiddlesticks); só fica quem tem
                if s["num"] == 0 or os.path.isfile(os.path.join(self._images.dir, "skinsplash", f"{alias}_{s['num']}.jpg")):
                    return True
                req = urllib.request.Request(f"{core.DDRAGON}/cdn/img/champion/splash/{alias}_{s['num']}.jpg", method="HEAD",
                                             headers={"User-Agent": f"LoLPickHelper/{core.APP_VERSION}"})
                try:
                    with urllib.request.urlopen(req, timeout=8) as r:
                        return r.status == 200
                except urllib.error.HTTPError:
                    return False
                except (urllib.error.URLError, OSError):
                    return True  # sem internet agora: não esconde
            from concurrent.futures import ThreadPoolExecutor
            with ThreadPoolExecutor(8) as ex:
                ok = list(ex.map(has_art, skins))
            cache[alias] = [s for s, k in zip(skins, ok) if k]
        return {"ok": True, "champ": self._canon(champ), "alias": alias, "skins": cache[alias],
                "current": int(self._cfg.get("bg_skin", 0) or 0) if self._canon(champ) == self._cfg.get("bg_champ") else None}

    def skin_palette(self, alias=None, num=None):
        """Cores fortes da arte da skin do fundo, prontas para virar o tema do programa."""
        alias = alias or self._alias(self._cfg.get("bg_champ")) if self._cfg.get("bg_champ") else alias
        if not alias:
            return None
        num = int(self._cfg.get("bg_skin", 0) or 0) if num is None else int(num)
        key = f"{alias}_{num}"
        cached = self._cfg.get("skin_palette") or {}
        if cached.get("key") == key and cached.get("v") == 2:
            return cached
        data = self._images.get("skinsplash", key)
        if not data:
            return None
        try:
            pal = palette_from_image(data)
        except Exception:
            core.log_swallowed()
            return None
        pal.update(key=key, v=2)
        with self._lock:
            self._cfg["skin_palette"] = pal
            self._save()
        return pal

    def _abilities(self, alias):
        """Nome e imagem da passiva e de Q, W, E, R (Data Dragon), guardados em disco."""
        cache = getattr(self, "_abil_cache", None)
        if cache is None:
            cache = self._abil_cache = {}
        code = self.LANGS.get(self._cfg.get("lang", "pt"), "pt_BR")  # nomes das habilidades no idioma da tela
        if (code, alias) in cache:
            return cache[(code, alias)]
        path = os.path.join(core.data_dir(), "abilities.json")
        try:
            with open(path, encoding="utf-8") as f:
                disk = json.load(f)
        except (OSError, ValueError):
            disk = {}
        key = f"{self._dd_version}:{alias}" + ("" if code == "pt_BR" else f":{code}")
        disk = {k: v for k, v in disk.items() if k.startswith(f"{self._dd_version}:")}  # só o patch atual
        if key in disk:
            cache[(code, alias)] = disk[key]
            return disk[key]
        out = {}
        try:
            url = f"{core.DDRAGON}/cdn/{self._dd_version}/data/{code}/champion/{alias}.json"
            c = (sources.http_get(url, timeout=10).get("data") or {}).get(alias) or {}
            for k, s in zip("QWER", c.get("spells") or []):
                out[k] = {"name": s.get("name"), "img": f"{core.DDRAGON}/cdn/{self._dd_version}/img/spell/{s['image']['full']}"}
            pas = c.get("passive") or {}
            if pas.get("image"):
                out["P"] = {"name": pas.get("name"), "img": f"{core.DDRAGON}/cdn/{self._dd_version}/img/passive/{pas['image']['full']}"}
            disk[key] = out
            try:
                core._write_json(path, disk)
            except OSError:
                core.log_swallowed()
            cache[(code, alias)] = out
        except (urllib.error.URLError, OSError, ValueError, KeyError):
            core.log_swallowed()  # sem internet: não guarda o vazio, tenta de novo na próxima vez
        return out

    def champion_page(self, champ, pos=None):
        """Página do campeão: melhores runas, feitiços, habilidades, itens e counters na rota."""
        cid = self._id(champ)
        if cid is None:
            return {"ok": False, "msg": "Campeão desconhecido."}
        pos = core.POS_ALIASES.get(pos, pos)
        tries = ([pos] if pos in opgg.POS_OPGG else []) + [r for r in self._roles(cid) if r != pos]
        tries += [p for p in opgg.POS_OPGG if p not in tries]
        last = "O OP.GG não tem dados desse campeão agora."
        for p in tries[:3]:
            try:
                d = self._opgg.champion_page(cid, p)
            except opgg.OPGGError as e:
                last = str(e)
                if last.startswith("no_data:"):
                    last = f"O OP.GG não tem dados de {self._champs[cid]['name']} nessa rota."
                    continue
                return {"ok": False, "msg": last}
            except (urllib.error.URLError, OSError, ValueError) as e:
                return {"ok": False, "msg": f"Sem conexão com o OP.GG ({e.__class__.__name__})."}
            name = lambda e: self._champs.get(e, {}).get("name") or self._opgg.cache["champions"]["data"].get(str(e), {}).get("name") or str(e)
            conv = lambda rows: [{**self._champ_obj(self._canon(name(c))), "wr": wr, "games": g} for c, wr, g in rows]
            d = self._decorate(d)
            d["strong"], d["weak"] = conv(d["strong"]), conv(d["weak"])
            d["positions"] = [{**x, "label": core.POS_LABEL.get(x["pos"], x["pos"])} for x in d["positions"] if x["role_rate"] >= 0.03]
            mine = next((e for e in self._cfg["pool"].get(p, []) if self._id(e["champ"]) == cid), None)
            d["abilities"] = self._abilities(self._champs[cid].get("alias") or core.guess_alias(self._champs[cid]["name"]))
            return {"ok": True, "champ": self._champ_obj(self._champs[cid]["name"]), "pos": p,
                    "posLabel": core.POS_LABEL.get(p, p), "mine": mine, **d}
        return {"ok": False, "msg": last}

    def playstyles(self, champ, pos):
        """Formas de jogar o campeão na rota (vários estilos de runas, feitiços e itens)."""
        cid = self._id(champ)
        pos = core.POS_ALIASES.get(pos, pos)
        if cid is None:
            return {"ok": False, "msg": "Campeão desconhecido."}
        try:
            r = self._opgg.playstyles(cid, pos)
        except opgg.OPGGError as e:
            msg = str(e)
            if msg.startswith("no_data:"):
                msg = f"O OP.GG não tem dados de {self._canon(champ)} no {core.POS_LABEL.get(pos, pos)}."
            return {"ok": False, "msg": msg}
        except (urllib.error.URLError, OSError, ValueError) as e:
            return {"ok": False, "msg": f"Sem conexão com o OP.GG ({e.__class__.__name__})."}
        names = lambda e: self._champs.get(e, {}).get("name") or str(e)
        return {"ok": True, **self._decorate(r), "opponents": [names(e) for e in r["opponents"]],
                "posLabel": core.POS_LABEL.get(pos, pos)}
