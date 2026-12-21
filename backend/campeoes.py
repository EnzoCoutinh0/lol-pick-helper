"""Perfis, detalhes e combos dos campeões; guia de runas."""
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
import profiles
import curated
import runeguide
import sources


class CampeoesMixin:
    def intro_look(self):
        """Tema salvo, para a abertura já sair com as cores certas."""
        th = self._cfg.get("theme", "padrao")
        pal = {k: v for k, v in (self._cfg.get("skin_palette") or {}).items() if str(k).startswith("--")} if th == "skin" else None
        return {"theme": th, "palette": pal}

    def fit_assist(self, height, inner=None):
        """A janelinha da partida cresce ou diminui para caber tudo, sem barra de rolagem."""
        win = getattr(self, "_assist_win", None)
        if win is None:
            return False
        try:
            import ctypes
            sh = ctypes.windll.user32.GetSystemMetrics(1) if os.name == "nt" else 1080
        except Exception:
            core.log_swallowed()
            sh = 1080
        cur = getattr(self, "_assist_h", 760)
        want = cur + (int(height) - int(inner)) if inner else int(height)  # corrige a diferença medida dentro da janela
        h = int(max(110, min(want, sh - 60)))
        if abs(h - cur) < 6:
            return True
        self._assist_h = h
        try:
            win.resize(getattr(self, "_assist_w", 460), h)
        except Exception:
            core.log_swallowed()
            return False
        return True

    def _has_cc(self, cid):
        """Controle de grupo forte: pelos textos oficiais das habilidades (perfil) ou pela lista conhecida."""
        prof = (getattr(self, "_prof", None) or {}).get("data") or {}
        if len((prof.get(cid) or {}).get("hard") or []) >= 1:
            return True
        return ((self._champs.get(cid) or {}).get("alias") or "") in self.CC_ALIASES

    def _profiles(self):
        """Perfis dos campeões do patch atual (lidos do Data Dragon uma vez por patch, em segundo plano)."""
        st = getattr(self, "_prof", None)
        if st is None:
            st = self._prof = {"v": None, "data": {}, "loading": False}
            try:
                with open(os.path.join(core.data_dir(), "champ_profiles.json"), encoding="utf-8") as f:
                    disk = json.load(f)
                st["v"], st["data"] = disk.get("v"), {int(k): v for k, v in (disk.get("data") or {}).items()}
            except (OSError, ValueError):
                pass
        if self._dd_version and st["v"] != self._dd_version and not st["loading"] \
                and time.time() - st.get("fail", 0) > 600:  # sem internet: tenta de novo em 10 min
            st["loading"] = True

            def build(ver=self._dd_version):
                try:
                    req = urllib.request.Request(f"{core.DDRAGON}/cdn/{ver}/data/pt_BR/championFull.json",
                                                 headers={"User-Agent": f"LoLPickHelper/{core.APP_VERSION}"})
                    with urllib.request.urlopen(req, timeout=60) as r:
                        full = json.loads(r.read().decode("utf-8")).get("data") or {}
                    data = profiles.build_profiles(full)
                    try:  # textos para a explicação do campeão (habilidades e dicas do próprio jogo)
                        det = profiles.build_details(full)
                        core._write_json(os.path.join(core.data_dir(), "champ_details.json"), {"v": ver, "data": det})
                        self._details = {"v": ver, "data": det}
                    except Exception:
                        core.log_error("detalhes dos campeões")
                    if data:
                        st["v"], st["data"] = ver, data
                        core._write_json(os.path.join(core.data_dir(), "champ_profiles.json"), {"v": ver, "data": data})
                except (urllib.error.URLError, OSError, ValueError):
                    st["fail"] = time.time()
                    core.log_swallowed()
                finally:
                    st["loading"] = False
            threading.Thread(target=build, daemon=True).start()
        return st["data"]

    def _champ_details(self):
        d = getattr(self, "_details", None)
        if d is None:
            try:
                with open(os.path.join(core.data_dir(), "champ_details.json"), encoding="utf-8") as f:
                    d = json.load(f)
            except (OSError, ValueError):
                d = {"v": None, "data": {}}
            self._details = d
        stale = d.get("v") != self._dd_version or (d.get("data") and not any("skins" in v and "img" in (v.get("passive") or {}) for v in list(d["data"].values())[:3]))
        if stale and getattr(self, "_prof", None) and not self._prof.get("loading"):
            self._prof["v"] = None  # refaz perfis e detalhes no patch novo
            self._profiles()
        return d.get("data") or {}

    def champion_combos(self, name, pos=None):
        """Combos do OP.GG para o campeão (nome e vídeo)."""
        cid = self._id(self._canon(name))
        if cid is None:
            return {"ok": False, "combos": []}
        try:
            return {"ok": True, "combos": self._opgg.skill_combos(cid, pos)}
        except opgg.OPGGError as e:
            return {"ok": False, "combos": [], "msg": str(e)}

    def rune_guide(self):
        """Todas as árvores de runas com as descrições oficiais e explicações para iniciantes (cache de 1 patch)."""
        path = os.path.join(core.data_dir(), "runes_full.json")
        try:
            with open(path, encoding="utf-8") as f:
                disk = json.load(f)
        except (OSError, ValueError):
            disk = None
        if not disk or (self._dd_version and disk.get("v") != self._dd_version):
            try:
                trees = sources.http_get(f"{core.DDRAGON}/cdn/{self._dd_version}/data/pt_BR/runesReforged.json", timeout=20)
                disk = {"v": self._dd_version, "trees": trees}
                with open(path, "w", encoding="utf-8") as f:
                    json.dump(disk, f, ensure_ascii=False)
            except (urllib.error.URLError, OSError, ValueError) as e:
                if not disk:
                    return {"ok": False, "msg": f"Não consegui baixar as runas ({e})."}

        def clean(t):
            t = re.sub(r"<br\s*/?>", "\n", str(t or ""))
            return re.sub(r"\n{3,}", "\n\n", re.sub(r"<[^>]+>", "", t)).strip()
        out = []
        for t in disk["trees"]:
            info = runeguide.TREES.get(int(t["id"]), {})
            slots = []
            for i, slot in enumerate(t.get("slots") or []):
                runes = []
                for rn in slot.get("runes") or []:
                    ex = runeguide.explain(rn["id"]) if i == 0 else None
                    runes.append({"id": rn["id"], "name": rn["name"], "icon": rn["icon"], "short": clean(rn.get("shortDesc")),
                                  "long": clean(rn.get("longDesc"))[:1200], "guide": ex})
                slots.append(runes)
            out.append({"id": t["id"], "name": t["name"], "icon": t["icon"], "short": info.get("short", ""), "who": info.get("who", ""),
                        "examples": [self._champ_obj(n) for n in info.get("examples", []) if self._id(self._canon(n)) is not None], "slots": slots})
        return {"ok": True, "version": disk.get("v"), "trees": out, "how": runeguide.HOW,
                "shards": [{"title": a, "text": b} for a, b in runeguide.SHARDS],
                "general": curated.creators_for("")["general"]}
