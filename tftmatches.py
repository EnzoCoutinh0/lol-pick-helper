"""
Suas partidas de TFT, lidas do histórico do cliente do LoL (guardadas em tft_matches.json).

Mostra colocação média, top 4, as composições e unidades que você mais usa e a colocação média com cada
composição. Os aprimoramentos de cada partida aparecem só como lista (sem taxa de vitória, como pede a política).
"""
import json
import os
import re
import threading
import time

import core

MAX_GAMES = 200


def _clean(s):
    s = re.sub(r"^TFT\d*_|^Set\d+_", "", str(s or ""))
    s = re.sub(r"^TFT_Item_|^TFT\d+_Augment_|^TFT_Augment_", "", s)
    return re.sub(r"([a-z])([A-Z])", r"\1 \2", s.replace("_", " ")).strip()


def summarize(m, puuid):
    j = (m or {}).get("json") or m or {}
    info = j.get("info") or j
    meta = j.get("metadata") or {}
    me = next((p for p in info.get("participants") or [] if p.get("puuid") == puuid), None)
    if not me:
        return None
    traits = sorted([t for t in me.get("traits") or [] if (t.get("tier_current") or 0) > 0],
                    key=lambda t: (-(t.get("num_units") or 0), -(t.get("tier_current") or 0)))
    return {
        "id": str(meta.get("match_id") or info.get("gameId") or info.get("game_id") or ""),
        "ts": int((info.get("game_datetime") or info.get("gameCreation") or 0) // 1000),
        "queue": info.get("queue_id") or info.get("queueId"), "set": info.get("tft_set_number"),
        "place": me.get("placement"), "level": me.get("level"), "round": me.get("last_round"),
        "traits": [{"id": t.get("name"), "name": _clean(t.get("name")), "n": t.get("num_units"), "tier": t.get("tier_current")}
                   for t in traits[:6]],
        "units": [{"id": u.get("character_id"), "name": _clean(u.get("character_id")), "stars": u.get("tier"),
                   "items": [_clean(i) for i in (u.get("itemNames") or [])]} for u in me.get("units") or []],
        "augments": [_clean(a) for a in me.get("augments") or []],
    }


class TFTMatches:
    def __init__(self, path=None):
        self.path = path or os.path.join(core.data_dir(), "tft_matches.json")
        self.lock = threading.Lock()
        self.busy = False
        self.error = None
        self.data = {"puuid": None, "games": {}, "t": 0}
        try:
            with open(self.path, encoding="utf-8") as f:
                self.data.update(json.load(f))
        except (OSError, ValueError):
            pass

    def games(self):
        with self.lock:
            return sorted(self.data["games"].values(), key=lambda g: g["ts"], reverse=True)

    def sync(self, lcu):
        if self.busy or lcu is None:
            return 0
        self.busy, added = True, 0
        try:
            me = lcu.get("/lol-summoner/v1/current-summoner") or {}
            puuid = me.get("puuid")
            if not puuid:
                return 0
            with self.lock:
                if self.data.get("puuid") != puuid:
                    self.data = {"puuid": puuid, "games": {}, "t": 0}
            d = lcu.get(f"/lol-match-history/v1/products/tft/{puuid}/matches?begin=0&count=60")
            games = (d or {}).get("games") if isinstance(d, dict) else d
            if not games:
                self.error = "O cliente não devolveu partidas de TFT (abra o histórico de TFT no cliente uma vez e tente de novo)."
                return 0
            self.error = None
            for g in games:
                s = summarize(g, puuid)
                if s and s["id"] and s["place"]:
                    with self.lock:
                        if s["id"] not in self.data["games"]:
                            added += 1
                        self.data["games"][s["id"]] = s
            with self.lock:
                keep = sorted(self.data["games"].items(), key=lambda kv: kv[1]["ts"], reverse=True)[:MAX_GAMES]
                self.data["games"] = dict(keep)
                self.data["t"] = time.time()
                tmp = self.path + ".tmp"
                with open(tmp, "w", encoding="utf-8") as f:
                    json.dump(self.data, f, ensure_ascii=False)
                os.replace(tmp, self.path)
        except Exception as e:  # endpoint indisponível nesta versão do cliente
            self.error = f"Não consegui ler o histórico de TFT ({e.__class__.__name__})."
        finally:
            self.busy = False
        return added


def report(games):
    """Resumo das partidas de TFT."""
    if not games:
        return {"n": 0}
    places = [g["place"] for g in games]
    n = len(games)
    by_comp = {}
    for g in games:
        key = " + ".join(t["name"] for t in g["traits"][:2]) or "Sem traço ativo"
        by_comp.setdefault(key, []).append(g["place"])
    comps = sorted(({"name": k, "n": len(v), "avg": round(sum(v) / len(v), 2), "top4": round(sum(1 for x in v if x <= 4) / len(v) * 100)}
                    for k, v in by_comp.items()), key=lambda c: (-c["n"], c["avg"]))[:8]
    units = {}
    for g in games:
        for u in g["units"]:
            r = units.setdefault(u["name"], [0, 0])
            r[0] += 1
            r[1] += g["place"]
    top_units = sorted(({"name": k, "n": v[0], "avg": round(v[1] / v[0], 2)} for k, v in units.items()), key=lambda u: -u["n"])[:12]
    recent, before = places[:10], places[10:20]
    return {"n": n, "avg": round(sum(places) / n, 2), "top4": round(sum(1 for p in places if p <= 4) / n * 100),
            "wins": sum(1 for p in places if p == 1), "trend": list(reversed(places[:20])),
            "recentAvg": round(sum(recent) / len(recent), 2) if recent else None,
            "beforeAvg": round(sum(before) / len(before), 2) if before else None,
            "comps": comps, "units": top_units,
            "last": [{"place": g["place"], "ts": g["ts"], "traits": g["traits"][:3], "units": g["units"][:9],
                      "augments": g["augments"], "level": g["level"]} for g in games[:15]]}
