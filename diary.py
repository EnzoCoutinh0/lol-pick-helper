"""
Diário de aprendizado, objetivos e missões diárias (tudo guardado só neste PC, em diary.json).

Objetivos: você escolhe o que quer melhorar; o programa acompanha a métrica nas suas partidas
(últimas 10 contra as 10 anteriores). Missões: três por dia, com metas um pouco acima da sua média.
"""
import datetime as _dt
import json
import os
import random
import threading
import time

import core

GOALS = {
    "farm": {"label": "Melhorar o farm", "metric": "cs", "unit": "cs/min", "higher": True},
    "deaths": {"label": "Morrer menos (posicionamento nas lutas)", "metric": "deaths", "unit": "mortes por partida", "higher": False},
    "vision": {"label": "Trabalhar o controle de visão", "metric": "vision", "unit": "visão por minuto", "higher": True},
    "lane": {"label": "Melhorar a fase de rotas", "metric": "gold", "unit": "ouro por minuto", "higher": True},
    "teamfight": {"label": "Participar mais das lutas", "metric": "kp", "unit": "% de participação", "higher": True},
    "damage": {"label": "Causar mais dano", "metric": "dmg", "unit": "dano por minuto", "higher": True},
}


def per_min(g):
    mins = max(1.0, (g.get("dur") or 1) / 60)
    return {"cs": g.get("cs", 0) / mins, "deaths": g.get("d", 0), "vision": g.get("vision", 0) / mins,
            "gold": g.get("gold", 0) / mins, "kp": (g.get("kp") or 0) * 100, "dmg": g.get("dmg", 0) / mins,
            "kda": (g.get("k", 0) + g.get("a", 0)) / max(1, g.get("d", 0))}


class Diary:
    def __init__(self, path=None):
        self.path = path or os.path.join(core.data_dir(), "diary.json")
        self.lock = threading.Lock()
        self.data = {"entries": [], "goals": [], "missions": {}}
        try:
            with open(self.path, encoding="utf-8") as f:
                self.data.update(json.load(f))
        except (OSError, ValueError):
            pass

    def save(self):
        tmp = self.path + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(self.data, f, ensure_ascii=False)
        os.replace(tmp, self.path)

    # ---- diário ------------------------------------------------------------
    def add(self, text, gid=None, kind="nota"):
        text = str(text or "").strip()[:1000]
        if not text:
            return None
        e = {"id": int(time.time() * 1000), "ts": time.time(), "text": text, "gid": gid, "kind": kind}
        with self.lock:
            self.data["entries"].insert(0, e)
            self.data["entries"] = self.data["entries"][:500]
            self.save()
        return e

    def remove(self, eid):
        with self.lock:
            self.data["entries"] = [e for e in self.data["entries"] if e.get("id") != eid]
            self.save()

    # ---- objetivos ---------------------------------------------------------
    def set_goal(self, key, on):
        if key not in GOALS:
            return
        with self.lock:
            goals = [g for g in self.data["goals"] if g.get("key") != key]
            if on:
                goals.append({"key": key, "since": time.time()})
            self.data["goals"] = goals
            self.save()

    def set_target(self, key, target):
        """Meta da semana para um objetivo (None tira a meta)."""
        with self.lock:
            for g in self.data["goals"]:
                if g.get("key") == key:
                    g["target"] = None if target in (None, "") else float(target)
            self.save()

    @staticmethod
    def week_start():
        today = _dt.date.today()
        monday = today - _dt.timedelta(days=today.weekday())
        return _dt.datetime.combine(monday, _dt.time()).timestamp()

    def goals_view(self, games):
        out = []
        for g in self.data["goals"]:
            meta = GOALS.get(g["key"])
            if not meta:
                continue
            vals = [per_min(x)[meta["metric"]] for x in games]  # mais recentes primeiro
            recent, before = vals[:10], vals[10:20]
            avg = lambda v: round(sum(v) / len(v), 2) if v else None
            r, b = avg(recent), avg(before)
            trend = None
            if r is not None and b:
                diff = (r - b) / b if b else 0
                trend = "same" if abs(diff) < 0.05 else "good" if (diff > 0) == meta["higher"] else "bad"
            since = [per_min(x)[meta["metric"]] for x in games if x.get("ts", 0) >= g.get("since", 0)]
            week = [per_min(x)[meta["metric"]] for x in games if x.get("ts", 0) >= self.week_start()]
            target = g.get("target")
            hit = (lambda v: v >= target) if meta["higher"] else (lambda v: v <= target)
            out.append({**meta, "key": g["key"], "recent": r, "before": b, "trend": trend, "target": target,
                        "week": {"games": len(week), "avg": avg(week), "hits": sum(1 for v in week if target is not None and hit(v))},
                        "spark": [round(v, 2) for v in list(reversed(vals[:20]))], "sinceN": len(since),
                        "sinceAvg": avg(since)})
        return out

    # ---- missões diárias ---------------------------------------------------
    def missions(self, games):
        today = _dt.date.today().isoformat()
        with self.lock:
            m = self.data["missions"]
            if m.get("day") != today:
                base = {k: (sum(per_min(g)[k] for g in games[:20]) / len(games[:20])) if games else None
                        for k in ("cs", "deaths", "vision", "kp", "kda")}
                pool = []
                cs = base["cs"] or 5.5
                pool.append({"k": "cs", "target": round(min(10, cs + 0.6), 1), "text": "Termine uma partida com {t} de farm por minuto ou mais"})
                dth = base["deaths"] or 6
                pool.append({"k": "deaths", "target": max(2, int(round(dth - 1.5))), "text": "Termine uma partida com {t} mortes ou menos", "lower": True})
                vis = base["vision"] or 0.8
                pool.append({"k": "vision", "target": round(vis + 0.25, 2), "text": "Termine uma partida com {t} de placar de visão por minuto"})
                kp = base["kp"] or 45
                pool.append({"k": "kp", "target": int(min(80, kp + 8)), "text": "Participe de {t}% dos abates do seu time numa partida"})
                kda = base["kda"] or 2.5
                pool.append({"k": "kda", "target": round(kda + 0.8, 1), "text": "Termine uma partida com KDA {t} ou mais"})
                pool.append({"k": "win", "target": 1, "text": "Vença uma partida"})
                rnd = random.Random(today)
                pick = rnd.sample(pool, 3)
                self.data["missions"] = m = {"day": today, "list": pick}
                self.save()
        start = _dt.datetime.combine(_dt.date.today(), _dt.time()).timestamp()
        todays = [g for g in games if g.get("ts", 0) >= start]
        out = []
        for x in m["list"]:
            done = False
            for g in todays:
                v = per_min(g).get(x["k"]) if x["k"] != "win" else (1 if g.get("win") else 0)
                if v is None:
                    continue
                if (v <= x["target"]) if x.get("lower") else (v >= x["target"]):
                    done = True
                    break
            t = str(x["target"]).replace(".", ",")
            out.append({"k": x["k"], "text": x["text"].replace("{t}", t), "done": done})
        return {"day": today, "list": out, "played": len(todays)}
