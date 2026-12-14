"""Vídeos, criadores, profissionais e história dos campeões."""
import json
import os
import time
import urllib.error
import urllib.request
import urllib.parse

import core
import profiles
import relations
import curated
import lore
import loredata
import sources


WRONG_GAME = ("wild rift", "wildrift", "wr skin", "[wr]", "(wr)", "| wr", "lol mobile", "legends of runeterra", " lor ", "tft", "teamfight tactics", "2xko")


def skin_video_rejected(query, title, channel):
    """Busca de vídeo de skin do LoL de PC: descarta Wild Rift, TFT, Runeterra e afins (mesmo nome de skin)."""
    q = query.lower()
    if "skin" not in q:
        return False
    t = f" {title.lower()} | {channel.lower()} "
    return any(w in t for w in WRONG_GAME if w not in q)


class VideosMixin:
    # ---- vídeos do YouTube (API oficial com a chave da própria pessoa) -------
    def set_youtube_key(self, key):
        with self._lock:
            self._cfg["youtube_key"] = str(key or "").strip()[:80]
            self._save()
        return True

    def video_pick(self, query):
        """O vídeo mais assistido e mais bem avaliado para uma busca (YouTube Data API), guardado por 7 dias."""
        q = str(query or "").strip()[:150]
        key = self._cfg.get("youtube_key") or ""
        if not q:
            return {"ok": False}
        if not key:
            return {"ok": False, "needKey": True}
        path = os.path.join(core.data_dir(), "videos.json")
        with self._lock:
            try:
                with open(path, encoding="utf-8") as f:
                    cache = json.load(f)
            except (OSError, ValueError):
                cache = {}
        hit = cache.get(q)
        if hit and time.time() - hit.get("t", 0) < 7 * 86400:
            return {"ok": True, **hit}
        api_ = "https://www.googleapis.com/youtube/v3/"
        enc = urllib.parse.urlencode

        get = lambda url: sources.http_get(url, timeout=15)
        try:
            found = get(api_ + "search?" + enc({"part": "snippet", "type": "video", "maxResults": 15, "q": q, "key": key,
                                                 "order": "relevance", "safeSearch": "moderate", "videoEmbeddable": "true"}))
            ids = [it["id"]["videoId"] for it in found.get("items") or [] if (it.get("id") or {}).get("videoId")]
            if not ids:
                return {"ok": False, "msg": "Nenhum vídeo encontrado."}
            stats_ = get(api_ + "videos?" + enc({"part": "statistics,snippet", "id": ",".join(ids), "key": key}))
        except urllib.error.HTTPError as e:
            return {"ok": False, "msg": "A chave do YouTube foi recusada ou passou do limite do dia." if e.code in (400, 403) else f"Erro do YouTube ({e.code})."}
        except (urllib.error.URLError, OSError, ValueError) as e:
            return {"ok": False, "msg": f"Não consegui falar com o YouTube ({e})."}
        best, best_score = None, -1
        for v in stats_.get("items") or []:
            st = v.get("statistics") or {}
            views, likes = int(st.get("viewCount") or 0), int(st.get("likeCount") or 0)
            ratio = likes / views if views else 0
            # muitas visualizações, mas penaliza vídeos com poucas curtidas para o tamanho (a média boa fica perto de 3%)
            score = views * min(1.0, ratio / 0.03) if views else 0
            sn = v.get("snippet") or {}
            if skin_video_rejected(q, sn.get("title") or "", sn.get("channelTitle") or ""):
                continue
            if "skin spotlight" in q.lower() and core.norm(sn.get("channelTitle") or "") == "skinspotlights":
                score *= 50  # o canal oficial dos vídeos de skin vem primeiro
            if score > best_score:
                best_score = score
                best = {"id": v["id"], "title": (v.get("snippet") or {}).get("title") or "", "channel": (v.get("snippet") or {}).get("channelTitle") or "",
                        "views": views, "likes": likes, "url": f"https://www.youtube.com/watch?v={v['id']}"}
        if not best:
            return {"ok": False, "msg": "Nenhum vídeo encontrado."}
        best["t"] = time.time()
        with self._lock:
            cache[q] = best
            try:
                with open(path, "w", encoding="utf-8") as f:
                    json.dump(cache, f, ensure_ascii=False)
            except OSError:
                pass
        return {"ok": True, **best}

    def champion_index(self):
        """Todos os campeões com a região deles, para a aba Campeões."""
        champs = sorted(({**self._champ_obj(c["name"]), "region": lore.REGION_OF.get(c["name"]) or "",
                          "species": (loredata.CHAMPS.get(c["name"]) or ("", ""))[0], "tags": c.get("tags") or []} for c in self._champs.values()),
                        key=lambda c: c["name"])
        return {"ok": True, "champs": champs, "regions": [{"key": k, "name": v[0], "desc": v[1]} for k, v in lore.REGIONS.items()],
                "species": [{"key": k, "name": v[0], "desc": v[1]} for k, v in loredata.SPECIES.items()],
                "roles": [{"key": k, "name": v} for k, v in (("Assassin", "Assassino"), ("Fighter", "Lutador"), ("Mage", "Mago"),
                                                             ("Marksman", "Atirador"), ("Support", "Suporte"), ("Tank", "Tanque"))]}

    def champion_creators(self, name):
        cid = self._id(self._canon(name))
        nm = self._champs[cid]["name"] if cid is not None else str(name)
        return {"ok": True, "name": nm, **curated.creators_for(nm, self._roles(cid) if cid is not None else []), **curated.videos_for(nm), "auto": self._auto_videos(nm), "linked": curated.linked_pros(nm)}

    def _shared_videos(self):
        """Vídeos escolhidos automaticamente (publicados no site do projeto)."""
        if getattr(self, "_shv", None) is None:
            self._shv = sources.SharedData("videos")
        return ((self._shv.get() or {}).get("champs") or {})

    def _auto_videos(self, name):
        got = self._shared_videos().get(name) or {}
        return {k: {"id": v["id"], "title": v.get("title") or "", "channel": v.get("channel") or "", "views": v.get("views") or 0,
                    "url": f"https://www.youtube.com/watch?v={v['id']}"} for k, v in got.items() if v.get("id")}

    def pro_videos(self):
        """Todos os vídeos escolhidos de profissionais e monos, para a aba Vídeos."""
        rows = []
        for v in curated.all_pro_videos():
            if self._id(self._canon(v["champ"])) is not None:
                rows.append({**v, **{k: x for k, x in self._champ_obj(self._canon(v["champ"])).items() if k != "name"}})
            else:
                rows.append(v)
        return {"ok": True, "videos": rows}

    def champion_profile(self, name):
        """Perfil do campeão: título, história oficial, relações conhecidas e vídeos."""
        cid = self._id(self._canon(name))
        if cid is None:
            return {"ok": False, "msg": "Campeão não encontrado."}
        nm = self._champs[cid]["name"]
        det = self._champ_details().get(str(cid)) or self._champ_details().get(cid) or {}
        rel = [{**r, **self._champ_obj(r["name"])} for r in relations.of(nm) if self._id(self._canon(r["name"])) is not None]
        q = urllib.parse.quote
        videos = [{"label": f"Apresentação de {nm} (canal oficial)", "q": f"{nm} champion spotlight league of legends",
                   "url": f"https://www.youtube.com/results?search_query={q('League of Legends ' + nm + ' champion spotlight')}"},
                  {"label": f"Como jogar de {nm} (guia em português)", "q": f"como jogar de {nm} guia lol",
                   "url": f"https://www.youtube.com/results?search_query={q('como jogar de ' + nm + ' guia lol')}"}]
        lq = urllib.parse.quote
        yq = lambda q: {"q": q, "url": f"https://www.youtube.com/results?search_query={lq(q)}"}
        lore_links = [{"label": f"A história de {nm} explicada (português)", **yq(f"história {nm} lore league of legends")},
                      {"label": f"{nm} lore explained (inglês)", **yq(f"{nm} lore explained league of legends")},
                      {"label": f"Teorias e curiosidades sobre {nm}", **yq(f"{nm} teorias curiosidades lore league of legends")},
                      {"label": f"{nm} na wiki da comunidade (história, relações e aparições)", "url": f"https://wiki.leagueoflegends.com/en-us/{lq(nm.replace(' ', '_'))}"}]
        loc = self._localized_lore(cid)
        if loc:
            det = {**det, **loc}
        return {"ok": True, **self._champ_obj(nm), "title": det.get("title") or "", "tags": det.get("tags") or [], "creators": {**curated.creators_for(nm, self._roles(cid)), **curated.videos_for(nm), "auto": self._auto_videos(nm), "linked": curated.linked_pros(nm)},
                "region": lore.region_of(nm), "npcs": lore.npcs_of(nm), "loreLinks": lore_links, "bio": loredata.of(nm),
                "skins": det.get("skins") or [], "ddVer": self._dd_version,
                "hasYtKey": bool(self._cfg.get("youtube_key")),
                "sameRegion": [self._champ_obj(c["name"]) for c in sorted(self._champs.values(), key=lambda c: c["name"])
                               if c["name"] != nm and lore.REGION_OF.get(c["name"]) and lore.REGION_OF.get(c["name"]) == lore.REGION_OF.get(nm)][:24],
                "lore": det.get("lore") or det.get("blurb") or "", "loading": not det, "relations": rel, "videos": videos,
                "universe": f"https://universe.leagueoflegends.com/{self.LANGS.get(self._cfg.get('lang', 'pt'), 'pt_BR')}/champion/{(self._champs[cid].get('alias') or nm).lower()}/"}

    def _localized_lore(self, cid):
        """Título e história oficiais no idioma escolhido (Data Dragon), quando não é português."""
        code = self.LANGS.get(self._cfg.get("lang", "pt"))
        if not code or code == "pt_BR" or not self._dd_version:
            return None
        cache = self.__dict__.setdefault("_lore_loc", {})
        key = (code, cid)
        if key not in cache:
            alias = self._champs[cid].get("alias")
            try:
                d = sources.http_get(f"{core.DDRAGON}/cdn/{self._dd_version}/data/{code}/champion/{alias}.json")["data"][alias]
                cache[key] = {"title": d.get("title") or "", "lore": d.get("lore") or d.get("blurb") or ""}
            except (urllib.error.URLError, OSError, ValueError, KeyError):
                return None
        return cache[key]

    def champion_explain(self, name):
        """Explicação do campeão: função, habilidades, pontos fortes e fracos, como jogar contra e combos."""
        cid = self._id(self._canon(name))
        if cid is None:
            return {"ok": False, "msg": "Campeão não encontrado."}
        prof = (self._profiles() or {}).get(cid) or {}
        det = self._champ_details().get(str(cid)) or self._champ_details().get(cid) or {}
        if not prof and not det:
            return {"ok": False, "msg": "Os dados do campeão ainda estão sendo baixados. Tente de novo em instantes."}
        return {"ok": True, **profiles.explain(self._champs[cid]["name"], self._champs[cid].get("alias") or "", prof, det)}
