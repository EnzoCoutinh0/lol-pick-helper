"""Notas do patch, histórico de mudanças e aprimoramentos dos modos."""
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
import shop
import sources


class PatchMixin:
    # ---- notas oficiais do patch (site do League of Legends) -----------------
    PN_SITE = "https://www.leagueoflegends.com"

    def _pn_get(self, path):
        req = urllib.request.Request(self.PN_SITE + path, headers={"User-Agent": f"Mozilla/5.0 LoLPickHelper/{core.APP_VERSION}",
                                                                  "Accept-Language": "pt-BR,pt;q=0.9"})
        with urllib.request.urlopen(req, timeout=25) as r:
            return r.read().decode("utf-8", "replace")

    @staticmethod
    def _pn_container(html):
        """Recorta o bloco das notas (div#patch-notes-container) contando as divs abertas e fechadas."""
        i = html.find('<div id="patch-notes-container"')
        if i < 0:
            return ""
        depth, pos = 0, i
        tag = re.compile(r"<(/?)div\b[^>]*>", re.I)
        for m in tag.finditer(html, i):
            depth += -1 if m.group(1) else 1
            if depth == 0:
                return html[i:m.end()]
            pos = m.end()
        return html[i:pos]

    def patch_notes_index(self, refresh=False):
        """Lista das notas de atualização oficiais (mais nova primeiro), cache de 3 h."""
        path = os.path.join(core.data_dir(), "patchnotes_index.json")
        try:
            with open(path, encoding="utf-8") as f:
                cached = json.load(f)
        except (OSError, ValueError):
            cached = None
        if cached and not refresh and time.time() - cached.get("t", 0) < 3 * 3600:
            return {"ok": True, **cached}
        try:
            html = self._pn_get("/pt-br/news/tags/patch-notes/")
            seen, out = set(), []
            for m in re.finditer(r'href="(/pt-br/news/game-updates/[^"]*?patch-(\d+)-(\d+)[^"]*?-notes/?)"', html):
                v = f"{int(m.group(2))}.{int(m.group(3))}"
                if v not in seen and "tft" not in m.group(1) and "teamfight" not in m.group(1):
                    seen.add(v)
                    out.append({"v": v, "path": m.group(1)})
            if not out:
                raise ValueError("lista vazia")
            data = {"t": time.time(), "patches": out}
            with open(path, "w", encoding="utf-8") as f:
                json.dump(data, f, ensure_ascii=False)
            return {"ok": True, **data}
        except (urllib.error.URLError, OSError, ValueError) as e:
            if cached:
                return {"ok": True, **cached, "stale": True}
            return {"ok": False, "msg": f"Não consegui abrir as notas de atualização da Riot ({e})."}

    def patch_notes(self, version):
        """HTML das notas oficiais de um patch (recortado), guardado em disco. A tela lê e organiza."""
        idx = self.patch_notes_index()
        if not idx.get("ok"):
            return idx
        hit = next((p for p in idx["patches"] if p["v"] == str(version)), None) or (idx["patches"][0] if not version else None)
        if hit is None:
            return {"ok": False, "msg": "Patch não encontrado."}
        folder = os.path.join(core.data_dir(), "patchnotes")
        os.makedirs(folder, exist_ok=True)
        path = os.path.join(folder, hit["v"].replace(".", "_") + ".json")
        latest = hit["v"] == idx["patches"][0]["v"]
        try:
            with open(path, encoding="utf-8") as f:
                cached = json.load(f)
            if not latest or time.time() - cached.get("t", 0) < 6 * 3600:
                return {"ok": True, **cached}
        except (OSError, ValueError):
            cached = None
        try:
            page = self._pn_get(hit["path"])
            html = self._pn_container(page)
            if not html:
                raise ValueError("formato da página mudou")
            date = (re.search(r'<time datetime="([^"]+)"', page) or re.search(r'"datePublished":"([^"]+)"', page))
            data = {"t": time.time(), "v": hit["v"], "url": self.PN_SITE + hit["path"], "date": date.group(1) if date else "", "html": html}
            with open(path, "w", encoding="utf-8") as f:
                json.dump(data, f, ensure_ascii=False)
            return {"ok": True, **data}
        except (urllib.error.URLError, OSError, ValueError) as e:
            if cached:
                return {"ok": True, **cached, "stale": True}
            return {"ok": False, "msg": f"Não consegui baixar as notas do patch {hit['v']} ({e})."}

    def patch_verdicts(self, version, img_url, names):
        """Lê a imagem de resumo do patch (a da Riot, com NERFS, BUFFS e AJUSTES) e diz em qual grupo cada campeão está.

        Usa o OCR do Windows na imagem; se não conseguir, a tela fica com a classificação pelos números."""
        if not str(img_url).startswith("https://") or not isinstance(names, list):
            return {"ok": False}
        folder = os.path.join(core.data_dir(), "patchnotes")
        os.makedirs(folder, exist_ok=True)
        path = os.path.join(folder, str(version).replace(".", "_") + "_verdicts.json")
        try:
            with open(path, encoding="utf-8") as f:
                cached = json.load(f)
            if cached.get("img") == img_url:
                return {"ok": True, "verdicts": cached["verdicts"]}
        except (OSError, ValueError):
            pass
        try:
            import io
            from PIL import Image
            req = urllib.request.Request(img_url, headers={"User-Agent": f"LoLPickHelper/{core.APP_VERSION}"})
            with urllib.request.urlopen(req, timeout=25) as r:
                img = Image.open(io.BytesIO(r.read())).convert("RGB")
            w, h = img.size
            scale = 2 if w <= 2000 else 1
            big = img.resize((w * scale, h * scale), Image.LANCZOS) if scale > 1 else img
            words = [(t, x / scale, y / scale, ww / scale, hh / scale) for t, x, y, ww, hh in shop.ocr_words(big)]
        except Exception as e:
            core.log_swallowed()
            return {"ok": False, "msg": str(e)}
        verdicts = self._verdicts_from_words(words, w, names)
        try:
            with open(path, "w", encoding="utf-8") as f:
                json.dump({"img": img_url, "verdicts": verdicts}, f, ensure_ascii=False)
        except OSError:
            pass
        return {"ok": True, "verdicts": verdicts}

    @staticmethod
    def _verdicts_from_words(words, width, names):
        """Grupos da imagem: o título (NERFS/BUFFS/AJUSTES) acima de cada nome decide o grupo."""
        import unicodedata

        def nrm(t):
            t = unicodedata.normalize("NFKD", str(t)).encode("ascii", "ignore").decode().upper()
            return re.sub(r"[^A-Z0-9]", "", t)
        heads = []
        for t, x, y, ww, hh in words:
            n = nrm(t)
            kind = "nerf" if n.startswith("NERF") else "buff" if n.startswith("BUFF") else "ajuste" if n.startswith(("AJUSTE", "ADJUST")) else None
            if kind and x < width * 0.47:
                heads.append((y, x, kind))
        heads.sort()
        if not heads:
            return {}
        out = {}
        for name in names:
            toks = [nrm(p) for p in str(name).split() if nrm(p) and nrm(p) not in ("E", "DE", "DA", "DO")]
            if not toks:
                continue
            first = toks[0]
            best = None
            for t, x, y, ww, hh in words:
                n = nrm(t)
                if not n or x > width * 0.47:
                    continue
                ok = n == first or (len(first) >= 5 and (n.startswith(first[:5]) or first.startswith(n) and len(n) >= 4))
                if ok and (best is None or y < best[1]):
                    best = (x, y)
            if best is None:
                continue
            above = [hd for hd in heads if hd[0] < best[1]]
            if above:
                out[name] = above[-1][2]
        return out

    def patch_history(self):
        """Histórico de mudanças de todos os campeões nos últimos patches. Monta em segundo plano na primeira vez."""
        st = getattr(self, "_ph", None)
        if st is None:
            st = self._ph = {"running": False, "done": 0, "total": 0, "error": None, "data": None}
            try:
                with open(os.path.join(core.data_dir(), "patch_history.json"), encoding="utf-8") as f:
                    st["data"] = json.load(f)
            except (OSError, ValueError):
                pass
        age = time.time() - (st["data"] or {}).get("t", 0)
        fresh = st["data"] and ((st["data"].get("latest") == self._dd_version and age < 7 * 86400) or age < 12 * 3600)
        if not fresh and not st["running"] and time.time() - st.get("fail", 0) > 600:  # falhou: espera 10 min
            st.update(running=True, done=0, error=None)
            threading.Thread(target=self._build_patch_history, daemon=True).start()
        data = st["data"] or {}
        mine = {self._canon(c["champ"]) for l in self._cfg["pool"].values() for c in l}
        patches = []
        for p in data.get("patches") or []:
            champs = []
            for cid, ch in p["champs"].items():
                name = (self._champs.get(int(cid)) or {}).get("name") if cid.isdigit() else None
                if not name:
                    continue
                kinds = {c["kind"] for c in ch}
                verdict = "novo" if any(c.get("kind") == "novo" for c in ch) else "buff" if kinds == {"buff"} else "nerf" if kinds == {"nerf"} \
                    else "buff" if "buff" in kinds and "nerf" not in kinds else "nerf" if "nerf" in kinds and "buff" not in kinds else "ajuste"
                champs.append({**self._champ_obj(name), "verdict": verdict, "mine": name in mine, "changes": ch})
            champs.sort(key=lambda c: ({"novo": 0, "buff": 1, "nerf": 2, "ajuste": 3}[c["verdict"]], c["name"]))
            patches.append({"v": p["v"], "from": p["from"], "to": p["to"], "champs": champs})
        return {"ok": True, "running": st["running"], "done": st["done"], "total": st["total"], "error": st["error"],
                "patches": patches}

    def _build_patch_history(self, depth=24):
        st = self._ph
        try:
            get = lambda url: sources.http_get(url, timeout=60)
            versions = get(f"{core.DDRAGON}/api/versions.json")
            majors = []
            for v in versions:
                mm = ".".join(v.split(".")[:2])
                if not any(m[0] == mm for m in majors):
                    majors.append((mm, v))
                if len(majors) > depth:
                    break
            old = st["data"] or {}
            have = {p["to"]: p for p in old.get("patches") or []}
            st["total"] = len(majors) - 1
            patches, newer = [], None
            for i, (mm, v) in enumerate(majors[:-1]):
                prev = majors[i + 1][1]
                if v in have and have[v].get("from") == prev:
                    patches.append(have[v]); st["done"] += 1; newer = None
                    continue
                a = (get(f"{core.DDRAGON}/cdn/{prev}/data/pt_BR/championFull.json").get("data") or {})
                b = newer if newer is not None else (get(f"{core.DDRAGON}/cdn/{v}/data/pt_BR/championFull.json").get("data") or {})
                champs = {}
                for cid_key, cb in b.items():
                    ca = a.get(cid_key)
                    key = str(cb.get("key"))
                    if ca is None:
                        champs[key] = [{"what": "Campeão novo", "from": None, "to": None, "kind": "novo"}]
                        continue
                    ch = self._diff_champ(ca, cb)
                    if ch:
                        champs[key] = ch
                patches.append({"v": mm, "from": prev, "to": v, "champs": champs})
                newer = a  # o patch anterior serve de "novo" na próxima comparação
                st["done"] += 1
            data = {"t": time.time(), "latest": majors[0][1], "patches": patches}
            st["data"] = data
            with open(os.path.join(core.data_dir(), "patch_history.json"), "w", encoding="utf-8") as f:
                json.dump(data, f, ensure_ascii=False)
        except (urllib.error.URLError, OSError, ValueError) as e:
            st["error"] = f"Não consegui baixar o histórico de patches ({e})."
            st["fail"] = time.time()
        finally:
            st["running"] = False

    def clear_history(self):
        with self._lock:
            self._drafts = []
            self._save_drafts()
            return True

    def set_compact(self, on):
        """Modo tela de toque (no tamanho das telinhas de 7"–10") ou de volta ao tamanho normal."""
        with self._lock:
            self._cfg["compact"] = bool(on)
            self._save()
        win = self._window
        if win is None:
            return True
        wdt, hgt = (1024, 600) if on else (1080, 760)
        try:
            import ctypes
            sw, sh = (ctypes.windll.user32.GetSystemMetrics(0), ctypes.windll.user32.GetSystemMetrics(1)) if os.name == "nt" else (1920, 1080)
        except Exception:
            core.log_swallowed()
            sw, sh = 1920, 1080
        try:
            x, y = getattr(win, "x", None), getattr(win, "y", None)
            if x is not None and y is not None:
                nx, ny = min(max(0, x), max(0, sw - wdt - 10)), min(max(0, y), max(0, sh - hgt - 50))
                if (nx, ny) != (x, y):
                    win.move(nx, ny)
            win.resize(wdt, hgt)
        except Exception:
            core.log_swallowed()
            return True

        def nudge():
            # o WebView2 às vezes não redesenha depois de mudar o tamanho: um ajuste de 1 px força o redesenho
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

    def mayhem_augments(self, champ):
        cid = self._id(champ)
        if cid is None:
            return {"ok": False, "msg": "Campeão desconhecido."}
        mine = self.mode_champ("mayhem", champ)
        if mine.get("ok") and mine.get("matches", 0) >= 50:
            return {"ok": True, "source": "riot", "games": mine["games"], "matches": mine["matches"],
                    "augments": [{"rank": a["rank"], "name": a["name"], "desc": a["desc"], "tier": a["tier"], "icon": a["icon"],
                                  "games": a["games"], "performance": None, "popular": a.get("pick")} for a in mine["augments"]]}
        try:
            augs = self._opgg.aram_augments(cid)
        except (opgg.OPGGError, urllib.error.URLError, OSError, ValueError) as e:
            return {"ok": False, "msg": f"Não consegui buscar os aprimoramentos ({e})."}
        style = self._damage_style(cid)
        keep = [a for a in augs if self._aug_fits(a, style)]
        for i, a in enumerate(keep):
            a = dict(a)
            keep[i] = {**a, "rank": i + 1}
        return {"ok": True, "augments": keep, "style": style, "hidden": len(augs) - len(keep)}

    AD_MARKS = ("dano físico", "velocidade de ataque", "acerto crítico", "letalidade", "dano de ataque",
                "ao contato", "seus ataques", "ataques básicos", "ataque básico", "penetração de armadura")

    def _damage_style(self, cid):
        """"ap", "ad" ou "tank", pelo perfil do campeão no Data Dragon."""
        c = self._champs.get(cid) or {}
        info, tags = c.get("info") or {}, set(c.get("tags") or [])
        atk, mag = info.get("attack", 0), info.get("magic", 0)
        if "Tank" in tags and info.get("defense", 0) >= 8:
            return "tank"
        return "ap" if mag > atk or ("Mage" in tags and "Marksman" not in tags and mag >= atk) else "ad"

    def _aug_fits(self, a, style):
        """Tira os aprimoramentos do tipo de dano errado (ex.: de ataque físico num mago como o Brand)."""
        t = f"{a.get('name', '')} {a.get('desc', '')}".lower()
        ad = any(m in t for m in self.AD_MARKS)
        if style == "ap":
            return not ad
        if style == "ad":
            return not ("poder de habilidade" in t and not ad)
        return True

    def modes_meta(self, mode):
        """Ranking de campeões do ARAM ou da Arena (MetaBot.GG)."""
        if mode not in ("aram", "arena"):
            return {"ok": False, "msg": "Modo desconhecido."}
        full = self._opgg.aram_tiers_state() if mode == "aram" else None
        if full and full["rows"]:
            rows = []
            for r in full["rows"]:
                cid = r["id"]
                if cid not in self._champs:
                    continue
                name = self._champs[cid]["name"]
                rows.append({**self._champ_obj(name), "tier": self._opgg.ARAM_TIER.get(r["tier_n"], "C"),
                             "win_rate": r.get("win_rate"), "pick_rate": r.get("pick_rate"),
                             "style": self._damage_style(cid), "tags": self._champs[cid].get("tags") or []})
            return {"ok": True, "mode": mode, "rows": rows, "source": "opgg", "url": "https://op.gg/pt/lol/modes/aram",
                    "progress": {"running": full["running"], "done": full["done"], "total": full["total"]},
                    "stamp": full["t"]}
        try:
            m = self._opgg.mode_meta(mode)
        except (opgg.OPGGError, urllib.error.URLError, OSError, ValueError) as e:
            return {"ok": False, "msg": f"Não consegui buscar o ranking ({e})."}
        rows = []
        for r in m.get("rows") or []:
            cid = self._id(r["name"])
            if cid is None:
                continue
            rows.append({**self._champ_obj(r["name"]), "tier": r.get("tier"), "win_rate": r.get("win_rate"),
                         "pick_rate": r.get("pick_rate"), "style": self._damage_style(cid),
                         "tags": (self._champs.get(cid) or {}).get("tags") or []})
        return {"ok": True, "mode": mode, "rows": rows, "patch": m.get("patch"), "url": m.get("url"), "source": "metabot",
                "progress": {"running": full["running"], "done": full["done"], "total": full["total"]} if full else None}
