"""Arena e ARAM: Caos com dados de partidas reais; builds do ARAM."""
import json
import os
import re
import threading
import time
import urllib.error
import urllib.request
import urllib.parse

import core
import opgg
import sources
import stats


class ModosMixin:
    # ---- Arena e ARAM: Caos com dados de partidas reais ----------------------
    CDRAGON = "https://raw.communitydragon.org/latest/plugins/rcp-be-lol-game-data/global"

    def _game_files(self):
        """Aprimoramentos (Arena e ARAM: Caos) e itens, direto dos arquivos do jogo (Community Dragon), cache de 1 dia."""
        gf = getattr(self, "_gf", None)
        if gf and time.time() - gf["t"] < 24 * 3600:
            return gf
        path = os.path.join(core.data_dir(), "game_files.json")
        try:
            with open(path, encoding="utf-8") as f:
                disk = json.load(f)
            if time.time() - disk.get("t", 0) < 24 * 3600:
                self._gf = disk
                return disk
        except (OSError, ValueError):
            disk = None

        get = lambda url: sources.http_get(url, timeout=25)
        try:
            augs = get(f"{self.CDRAGON}/pt_br/v1/cherry-augments.json")
            items = get(f"{self.CDRAGON}/pt_br/v1/items.json")
            try:
                arena_desc = {a.get("id"): a for a in (get("https://raw.communitydragon.org/latest/cdragon/arena/pt_br.json").get("augments") or [])}
            except (urllib.error.URLError, OSError, ValueError):
                arena_desc = {}
        except (urllib.error.URLError, OSError, ValueError):
            if disk:
                self._gf = disk
                return disk
            return {"t": 0, "augs": {}, "items": {}}
        icon = lambda p: (f"{self.CDRAGON}/default/" + p.split("/lol-game-data/assets/", 1)[1].lower()) if p and "/lol-game-data/assets/" in p else ""
        rar = {"kSilver": "Prata", "kGold": "Ouro", "kPrismatic": "Prismático"}
        A = {}
        for a in augs:
            nid = a.get("augmentNameId") or ""
            if a.get("rarity") not in rar or not (a.get("nameTRA") or "").strip():
                continue
            mode = "mayhem" if nid.startswith("ARAM_") else "arena"
            d = arena_desc.get(a["id"]) or {}
            desc = re.sub(r"<[^>]+>", " ", (d.get("desc") or a.get("summaryDescription") or "").replace("<br>", " "))
            desc = re.sub(r"@[^@]+@", "[valor]", re.sub(r"\s+", " ", desc)).strip()
            A[str(a["id"])] = {"name": a["nameTRA"], "mode": mode, "tier": rar[a["rarity"]], "icon": icon(a.get("augmentLargeIconPath")),
                               "desc": desc}
        I = {}
        for it in items:
            iid = it.get("id") or 0
            if not it.get("name"):
                continue
            I[str(iid)] = {"name": it["name"], "icon": icon(it.get("iconPath")), "prismatic": 443000 <= iid < 444000 or 447000 <= iid < 448000,
                           "price": it.get("priceTotal") or 0}
        gf = {"t": time.time(), "augs": A, "items": I}
        try:
            with open(path, "w", encoding="utf-8") as f:
                json.dump(gf, f, ensure_ascii=False)
        except OSError:
            pass
        self._gf = gf
        return gf

    def _shared_modes(self):
        """Dados de Arena e ARAM: Caos coletados pelo projeto (site do programa).
        Só são usados quando o arquivo vem marcado como liberado (chave aprovada pela Riot)."""
        if getattr(self, "_shm", None) is None:
            def bump():
                with self._lock:
                    self._stats_rev += 1
            self._shm = sources.SharedData("modes", on_update=bump)
        return self._shm.get(require_public=True)

    def _shared_agg(self, mode):
        """(totais, patch, atualizado) do modo nos dados publicados, ou None."""
        d = self._shared_modes()
        m = ((d or {}).get("modes") or {}).get(mode) or {}
        patches = m.get("patches") or {}
        if not patches:
            return None
        order = sorted(patches, key=lambda v: [int(x) for x in v.split(".") if x.isdigit()], reverse=True)
        agg = patches[order[0]]
        if agg.get("matches", 0) < 300 and len(order) > 1:  # começo de patch: soma o anterior
            agg = stats.merge_agg(agg, patches[order[1]])
        return agg, order[0], d.get("updated")

    def _mode_rep(self, mode):
        """Relatório do modo: dados publicados pelo projeto ou, no modo desenvolvedor, as partidas deste PC."""
        cache = getattr(self, "_mrep", None)
        if cache is None:
            cache = self._mrep = {}
        shared = self._shared_agg(mode)
        if shared:
            agg, patch, updated = shared
            hit = cache.get(("shared", mode))
            if hit and hit[0] == updated:
                return hit[1], hit[1]["matches"]
            rep = stats.report_from_agg(agg, mode)
            rep["source"], rep["patch"], rep["updated"] = "shared", patch, updated
            cache[("shared", mode)] = (updated, rep)
            return rep, rep["matches"]
        if not self._cfg.get("dev_mode"):
            return stats.report_from_agg({}, mode), 0
        db = stats.ModeDB()
        try:
            n = (db.mode_summary().get(mode) or {}).get("matches", 0)
            hit = cache.get(mode)
            if hit and hit[0] == n:
                return hit[1], n
            rep = stats.mode_report(db, mode)
        finally:
            db.close()
        cache[mode] = (n, rep)
        return rep, n

    def mode_board(self, mode):
        """Ranking de campeões (e duplas, na Arena) a partir das partidas coletadas."""
        if mode not in stats.MODE_QUEUES:
            return {"ok": False, "msg": "Modo desconhecido."}
        rep, n = self._mode_rep(mode)
        name = lambda cid: (self._champs.get(cid) or {}).get("name") or str(cid)
        champs = [{**self._champ_obj(name(r["id"])), "tier": r["tier"], "games": r["games"], "pick": r["pick"],
                   "first": r["first"], "avg_place": r["avg_place"], "win_rate": r["win_rate"],
                   "tags": (self._champs.get(r["id"]) or {}).get("tags") or []}
                  for r in rep["champs"] if r["id"] in self._champs]
        duos = [{"a": self._champ_obj(name(d["a"])), "b": self._champ_obj(name(d["b"])), "games": d["games"],
                 "score": round(d["score"], 3)} for d in rep["duos"] if d["a"] in self._champs and d["b"] in self._champs]
        gf = self._game_files()
        top_augs = sorted(((a, s) for a, s in rep["gaug"].items() if str(a) in gf["augs"] and rep["gaug_n"].get(a, 0) >= 20),
                          key=lambda x: -x[1])[:12]
        return {"ok": True, "mode": mode, "matches": n, "games": rep["games"], "champs": champs, "duos": duos,
                "topAugs": [{**gf["augs"][str(a)], "id": a, "games": rep["gaug_n"].get(a, 0)} for a, _s in top_augs],
                "collect": self._mstate_view(), "hasKey": bool(self._cfg.get("api_key")),
                "devMode": bool(self._cfg.get("dev_mode")),
                "shared": {"ok": rep.get("source") == "shared", "patch": rep.get("patch"), "updated": rep.get("updated")}}

    def mode_champ(self, mode, champ):
        """Todos os aprimoramentos do modo e os itens, do melhor para o pior para esse campeão."""
        cid = self._id(champ)
        if cid is None or mode not in stats.MODE_QUEUES:
            return {"ok": False, "msg": "Campeão desconhecido."}
        rep, n = self._mode_rep(mode)
        gf = self._game_files()
        r = stats.champ_rankings(rep, cid)
        style = self._damage_style(cid)
        games = next((c["games"] for c in rep["champs"] if c["id"] == cid), 0)
        seen, augs = set(), []
        for x in r["augments"]:
            meta = gf["augs"].get(str(x["id"]))
            if not meta or meta["mode"] != mode:
                continue
            seen.add(str(x["id"]))
            augs.append({**meta, "id": x["id"], "games": x["games"], "all_games": x["all_games"], "score": round(x["score"], 3),
                         "pick": x.get("pick")})
        # os que ainda não apareceram nas partidas vão no fim, para a lista ficar completa
        rest = [{**m, "id": int(k), "games": 0, "all_games": 0, "score": None} for k, m in gf["augs"].items()
                if m["mode"] == mode and k not in seen]
        rest.sort(key=lambda a: (not self._aug_fits(a, style), {"Prismático": 0, "Ouro": 1, "Prata": 2}.get(a["tier"], 3), a["name"]))
        augs += rest
        for i, a in enumerate(augs):
            a["rank"] = i + 1
        items = []
        for x in r["items"]:
            meta = gf["items"].get(str(x["id"]))
            if not meta or meta["price"] < 900 and not meta["prismatic"]:
                continue
            if x["games"] < 2 and x["all_games"] < 20:
                continue
            items.append({**meta, "id": x["id"], "games": x["games"], "score": round(x["score"], 3), "pick": x.get("pick")})
        return {"ok": True, "mode": mode, "champ": self._champ_obj(champ), "games": games, "matches": n,
                "augments": augs, "prismatic": [i for i in items if i["prismatic"]][:12],
                "items": [i for i in items if not i["prismatic"]][:12]}

    def _mstate_view(self):
        st = getattr(self, "_mstate", None) or {"busy": False, "done": 0, "target": 0, "msg": "", "error": None}
        return dict(st)

    def start_mode_collect(self, modes, target):
        """Modo desenvolvedor: baixa partidas de Arena e/ou ARAM: Caos com a sua chave, só neste PC (teste)."""
        if not self._cfg.get("dev_mode"):
            return {"ok": False, "msg": "A coleta com chave própria é só para testes (modo desenvolvedor)."}
        key = self._cfg.get("api_key")
        if not key:
            return {"ok": False, "msg": "Coloque a sua chave da API da Riot em Estatísticas para baixar partidas."}
        if getattr(self, "_mthread", None) and self._mthread.is_alive():
            return {"ok": False, "msg": "Já existe uma coleta em andamento."}
        modes = [m for m in (modes or []) if m in stats.MODE_QUEUES] or ["arena", "mayhem"]
        target = max(50, min(20000, int(target or 1000)))
        self._mstate = {"busy": True, "done": 0, "target": target, "msg": "Começando…", "error": None, "modes": modes}
        self._mstop = threading.Event()

        def report(progress=None, msg=None, done=None, error=None):
            st = self._mstate
            if progress:
                st["done"], st["target"] = progress
            if msg:
                st["msg"] = msg
            if done:
                st.update(busy=False, msg=done)
            if error:
                st.update(busy=False, error=error, msg=error)
        cfg = self._cfg
        self._mthread = threading.Thread(target=stats.collect_modes, daemon=True, args=(
            report, self._mstop, key, cfg.get("region", "br1"), cfg.get("riot_id", ""), cfg.get("install_dir", ""),
            modes, target, cfg.get("rate_limits") or stats.DEV_KEY_LIMITS))
        self._mthread.start()
        return {"ok": True}

    def stop_mode_collect(self):
        if getattr(self, "_mstop", None):
            self._mstop.set()
        return True

    def mode_collect_state(self):
        return self._mstate_view()

    def aram_build(self, champ):
        """Build principal do campeão no ARAM (OP.GG)."""
        cid = self._id(champ)
        if cid is None:
            return {"ok": False, "msg": "Campeão desconhecido."}
        e = self._opgg.aram_entry(cid)
        if not e or time.time() - e.get("t", 0) > 12 * 3600:
            try:
                self._opgg._fetch_aram(cid)
            except (opgg.OPGGError, urllib.error.URLError, OSError, ValueError) as ex:
                return {"ok": False, "msg": f"Não consegui buscar a build ({ex})."}
            e = self._opgg.aram_entry(cid)
        if not e or e.get("missing"):
            return {"ok": False, "msg": "O OP.GG não tem build de ARAM desse campeão agora."}
        return {"ok": True, "core": (e.get("core") or {}).get("items") or [], "boots": e.get("boots") or [],
                "starter": e.get("starter") or [], "spells": e.get("spells"), "skills": e.get("skills"),
                "win_rate": e.get("win_rate"), "play": e.get("play")}

    def aram_strong_items(self, top=10):
        """Itens que mais aparecem nas builds principais (OP.GG, ARAM) dos campeões mais fortes do ARAM."""
        meta = self.modes_meta("aram")
        if not meta.get("ok"):
            return meta
        count, users, seen = {}, {}, 0
        for r in meta["rows"][:top]:
            cid = self._id(r["name"])
            e = self._opgg.aram_entry(cid)
            if not e or time.time() - e.get("t", 0) > 12 * 3600:
                try:
                    self._opgg._fetch_aram(cid)
                except (opgg.OPGGError, urllib.error.URLError, OSError, ValueError):
                    continue
                e = self._opgg.aram_entry(cid)
            if not e or e.get("missing"):
                continue
            seen += 1
            its = [i for i in ((e.get("core") or {}).get("items") or [])] + [i for i in (e.get("boots") or [])][:1]
            for i in its:
                count[i["id"]] = count.get(i["id"], 0) + 1
                users.setdefault(i["id"], {"name": i["name"], "champs": []})["champs"].append(self._champ_obj(r["name"]))
        items = sorted(count, key=lambda k: -count[k])[:10]
        return {"ok": True, "seen": seen, "items": [{"id": k, "name": users[k]["name"], "n": count[k],
                                                      "champs": users[k]["champs"][:5]} for k in items]}

    def tft_meta(self):
        try:
            return {"ok": True, **self._opgg.tft_meta()}
        except (opgg.OPGGError, urllib.error.URLError, OSError, ValueError) as e:
            return {"ok": False, "msg": f"Não consegui buscar as comps de TFT ({e})."}
