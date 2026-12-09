"""Itens: dados do Data Dragon, árvore e biblioteca."""
import json
import os
import threading
import urllib.error
import urllib.request
import urllib.parse

import core
import sources

from backend.comum import _item_stats, _item_text


class ItensMixin:
    def _items_info(self):
        """Nomes dos itens em português (Data Dragon), para conferir que o item ainda existe."""
        if getattr(self, "_items_cache", None) is not None:
            return self._items_cache
        path = os.path.join(core.data_dir(), "items.json")
        try:
            d = json.load(open(path, encoding="utf-8"))
            if d.get("v") == self._dd_version:
                self._items_cache = {int(k): v for k, v in d["items"].items()}
                return self._items_cache
        except (OSError, ValueError, KeyError):
            pass
        try:
            data = sources.http_get(f"{core.DDRAGON}/cdn/{self._dd_version}/data/pt_BR/item.json", timeout=10).get("data") or {}
            items = {int(k): v.get("name") for k, v in data.items() if k.isdigit() and (v.get("gold") or {}).get("purchasable", True)}
            json.dump({"v": self._dd_version, "items": items}, open(path, "w", encoding="utf-8"))
            self._items_cache = items
        except (urllib.error.URLError, OSError, ValueError):
            self._items_cache = {}
        return self._items_cache

    def _item_all(self):
        """Todos os itens do Data Dragon (todos os mapas e modos), com atributos, preço, receita e mapas."""
        st = getattr(self, "_itree", None)
        if st is None:
            st = self._itree = {"v": None, "data": {}, "loading": False}
            try:
                with open(os.path.join(core.data_dir(), "items_tree.json"), encoding="utf-8") as f:
                    disk = json.load(f)
                st["v"] = disk.get("v") if disk.get("fmt") == 3 else None
                if disk.get("fmt") == 3:
                    st["data"] = {int(k): v for k, v in (disk.get("data") or {}).items()}
            except (OSError, ValueError):
                pass
        if self._dd_version and st["v"] != self._dd_version and not st["loading"]:
            st["loading"] = True

            def load(ver=self._dd_version):
                try:
                    raw = sources.http_get(f"{core.DDRAGON}/cdn/{ver}/data/pt_BR/item.json", timeout=20).get("data") or {}
                    data = {}
                    for k, v in raw.items():
                        if not k.isdigit():
                            continue
                        g = v.get("gold") or {}
                        desc = v.get("description") or ""
                        maps = v.get("maps") or {}
                        data[int(k)] = {"name": v.get("name"), "total": g.get("total", 0),
                                        "from": [int(x) for x in v.get("from") or [] if str(x).isdigit()],
                                        "into": [int(x) for x in v.get("into") or [] if str(x).isdigit()],
                                        "tags": v.get("tags") or [], "stats": _item_stats(desc),
                                        "text": _item_text(desc), "plain": v.get("plaintext") or "",
                                        "buy": bool(g.get("purchasable", True)), "depth": v.get("depth") or 1,
                                        "maps": [m for m in ("11", "12", "30") if maps.get(m)],
                                        "store": v.get("inStore", True) is not False and not v.get("requiredAlly") and not v.get("hideFromAll"),
                                        "img": (v.get("image") or {}).get("full") or f"{k}.png"}
                    if data:
                        st["v"], st["data"] = ver, data
                        with open(os.path.join(core.data_dir(), "items_tree.json"), "w", encoding="utf-8") as f:
                            json.dump({"v": ver, "fmt": 3, "data": data}, f, ensure_ascii=False)
                except (urllib.error.URLError, OSError, ValueError):
                    pass
                finally:
                    st["loading"] = False
            threading.Thread(target=load, daemon=True).start()
        return st["data"]

    @staticmethod
    def _sr_ids(data):
        """Itens do Summoner's Rift de verdade: compráveis na loja, sem as cópias de outros modos (IDs de 6 dígitos)."""
        best = {}
        for i, it in data.items():
            if i >= 100000 or ("maps" in it and "11" not in (it.get("maps") or [])) or not it.get("store", True):
                continue
            if not it.get("buy", True) and not it.get("from"):
                continue
            nm = it.get("name")
            if nm not in best or i < best[nm]:
                best[nm] = i
        return set(best.values())

    def _item_tree(self):
        """Receitas dos itens do Summoner's Rift (Data Dragon): nome, preço total, de que é feito e no que vira."""
        data = self._item_all()
        ids = self._sr_ids(data)
        return {i: data[i] for i in ids}

    @staticmethod
    def item_class(it):
        """Classe do item como na loja do jogo: atirador, assassino, lutador, mago, tanque, suporte."""
        s, tags = it.get("stats") or {}, set(it.get("tags") or [])
        if "Boots" in tags:
            return "botas"
        if "Consumable" in tags or (it.get("total", 0) <= 500 and not it.get("from") and it.get("depth", 1) == 1 and "Trinket" in tags):
            return "consumivel"
        if "Jungle" in tags or "Lane" in tags or (not it.get("from") and not it.get("into") and it.get("total", 0) <= 500):
            return "inicial"
        if it.get("into") and it.get("depth", 1) < 3:
            return "componente"
        if s.get("heal") or "GoldPer" in tags or (s.get("manaregen") and not s.get("ad") and not s.get("lethality")):
            return "suporte"
        if s.get("crit") or (s.get("as") and s.get("ad") and not s.get("hp")):
            return "atirador"
        if s.get("lethality") and not s.get("hp"):
            return "assassino"
        if s.get("ad") or (s.get("as") and s.get("hp")):
            return "lutador"
        if s.get("ap"):
            return "mago"
        if s.get("hp") or s.get("armor") or s.get("mr"):
            return "tanque"
        return "outros"

    def item_library(self):
        """Itens por modo: Summoner's Rift (por classe), só da Arena e só do ARAM/ARAM: Caos."""
        data = self._item_all()
        if not data:
            return {"ok": False, "loading": True, "msg": "Baixando a lista de itens do patch…"}
        sr = self._sr_ids(data)
        sr_names = {data[i]["name"] for i in sr}

        def pack(i, mode):
            it = data[i]
            return {"id": i, "name": it["name"], "cost": it["total"], "stats": it.get("stats") or {}, "img": it.get("img") or f"{i}.png",
                    "tags": it.get("tags") or [], "text": it.get("text") or "", "plain": it.get("plain") or "",
                    "from": [x for x in it.get("from") or [] if x in data], "into": [x for x in it.get("into") or [] if x in data and (mode != "sr" or x in sr)],
                    "depth": it.get("depth") or 1, "mode": mode, "cls": self.item_class(it)}

        def only(mapk, skip=lambda i: False):
            best = {}
            for i, it in data.items():
                if mapk not in (it.get("maps") or []) or "11" in (it.get("maps") or []) or not it.get("store", True) or not it.get("buy", True):
                    continue
                if it["name"] in sr_names or skip(i) or not it.get("total"):
                    continue
                if it["name"] not in best or i < best[it["name"]]:
                    best[it["name"]] = i
            return best.values()
        items = [pack(i, "sr") for i in sr if data[i].get("total")]
        items += [pack(i, "arena") for i in only("30")]
        items += [pack(i, "aram") for i in only("12", lambda i: 770000 <= i < 780000)]
        items.sort(key=lambda x: (-x["depth"], x["name"]))
        return {"ok": True, "version": self._dd_version, "items": items}
