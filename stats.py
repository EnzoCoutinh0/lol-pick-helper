"""
Estatísticas de matchups do LoL Pick Helper.

Fontes:
  * API oficial da Riot (precisa de chave): partidas ranqueadas de elo alto
    e o seu histórico.
  * Cliente do LoL (sem chave): o seu histórico recente, como alternativa.

Tudo fica num banco SQLite em %APPDATA%\\LoLPickHelper\\stats.sqlite3.

Os "pontos" calculados aqui equivalem a pontos percentuais de chance de
vitória acima (+) ou abaixo (-) de 50%.
"""
import json
import os
import random
import sqlite3
import time
import urllib.error
import urllib.parse
import urllib.request
from collections import deque

import core

REGIONAL = {
    "br1": "americas", "la1": "americas", "la2": "americas", "na1": "americas",
    "euw1": "europe", "eun1": "europe", "tr1": "europe", "ru": "europe", "me1": "europe",
    "kr": "asia", "jp1": "asia",
    "oc1": "sea", "sg2": "sea", "tw2": "sea", "vn2": "sea",
}
REGIONS = list(REGIONAL)
SR_QUEUES = core.SR_QUEUES
POS_API = {"top": "TOP", "jungle": "JUNGLE", "middle": "MIDDLE", "bottom": "BOTTOM", "utility": "UTILITY"}
SAMPLES = {
    "Challenger + Grão-Mestre": ["challenger", "grandmaster"],
    "Mestre ou acima": ["challenger", "grandmaster", "master"],
}
DEV_KEY_LIMITS = ((20, 1), (100, 120))  # limites de uma chave de desenvolvimento

# Suavização: com poucos jogos, a estimativa fica perto da média.
K_BASE, K_MATCHUP, K_ME = 50, 15, 10
LANE_WEIGHT, TEAM_WEIGHT, ME_WEIGHT = 1.0, 0.35, 0.5

SCHEMA = """
CREATE TABLE IF NOT EXISTS matches(id TEXT PRIMARY KEY, version TEXT, queue INT, ts INT, source TEXT);
CREATE TABLE IF NOT EXISTS picks(match_id TEXT, champ INT, pos TEXT, team INT, win INT, is_me INT DEFAULT 0);
CREATE TABLE IF NOT EXISTS champs(id INT PRIMARY KEY, name TEXT);
CREATE INDEX IF NOT EXISTS picks_champ ON picks(champ, pos);
CREATE INDEX IF NOT EXISTS picks_match ON picks(match_id);
CREATE INDEX IF NOT EXISTS picks_me ON picks(is_me);
"""


class ApiKeyError(Exception):
    pass


class Stopped(Exception):
    pass


# --------------------------------------------------------------------------
# Banco de dados
# --------------------------------------------------------------------------
class StatsDB:
    def __init__(self, path=None, shared=False):
        self.path = path or os.path.join(core.data_dir(), "stats.sqlite3")
        # shared=True: a mesma conexão é usada por várias threads (sempre com trava externa)
        self.db = sqlite3.connect(self.path, timeout=30, check_same_thread=not shared)
        self.db.execute("PRAGMA journal_mode=WAL")
        self.db.executescript(SCHEMA)

    def close(self):
        self.db.close()

    def known_ids(self):
        return {r[0] for r in self.db.execute("SELECT id FROM matches")}

    def add_match(self, mid, version, queue, ts, source, picks, champ_names=None):
        with self.db:
            cur = self.db.execute("INSERT OR IGNORE INTO matches VALUES (?,?,?,?,?)",
                                  (mid, version, queue, ts, source))
            added = cur.rowcount > 0
            if added:
                self.db.executemany("INSERT INTO picks VALUES (?,?,?,?,?,?)",
                                    [(mid, c, p, t, w, me) for c, p, t, w, me in picks])
            if champ_names:
                self.db.executemany("INSERT OR IGNORE INTO champs VALUES (?,?)",
                                    [(i, n) for i, n in champ_names.items() if n])
        return added

    def mark_me(self, mid, champ, team):
        with self.db:
            self.db.execute("UPDATE picks SET is_me=1 WHERE match_id=? AND champ=? AND team=?",
                            (mid, champ, team))

    def clear(self):
        with self.db:
            self.db.execute("DELETE FROM picks")
            self.db.execute("DELETE FROM matches")

    def champ_names(self):
        return dict(self.db.execute("SELECT id, name FROM champs"))

    def summary(self):
        total = self.db.execute("SELECT COUNT(*) FROM matches WHERE source='api'").fetchone()[0]
        mine = self.db.execute("SELECT COUNT(DISTINCT match_id) FROM picks WHERE is_me=1").fetchone()[0]
        return {"total": total, "mine": mine, "versions": self.recent_versions() or []}

    # ---- consultas -------------------------------------------------------
    def recent_versions(self):
        """Os 2 patches mais recentes, se tiverem dados suficientes; senão None (usa tudo)."""
        rows = self.db.execute(
            "SELECT version, COUNT(*) FROM matches WHERE source='api' "
            "GROUP BY version ORDER BY MAX(ts) DESC LIMIT 2").fetchall()
        if rows and sum(n for _, n in rows) >= 500:
            return [v for v, _ in rows]
        return None

    def _vfilter(self, alias="m"):
        versions = self.recent_versions()
        if not versions:
            return "", []
        return f" AND {alias}.version IN ({','.join('?' * len(versions))})", versions

    def role_counts(self, champ):
        rows = self.db.execute(
            "SELECT p.pos, COUNT(*) FROM picks p JOIN matches m ON m.id=p.match_id "
            "WHERE m.source='api' AND p.champ=? AND p.pos!='' GROUP BY p.pos", (champ,))
        return dict(rows)

    def main_position(self, champ):
        counts = self.role_counts(champ)
        return max(counts, key=counts.get) if counts else None

    def base(self, champ, pos):
        vf, vp = self._vfilter()
        g, w = self.db.execute(
            "SELECT COUNT(*), COALESCE(SUM(p.win),0) FROM picks p JOIN matches m ON m.id=p.match_id "
            f"WHERE m.source='api' AND p.champ=? AND p.pos=?{vf}", [champ, pos] + vp).fetchone()
        return g, w

    def vs(self, champ, enemy, pos, same_lane):
        vf, vp = self._vfilter()
        lane = " AND b.pos=a.pos" if same_lane else ""
        g, w = self.db.execute(
            "SELECT COUNT(*), COALESCE(SUM(a.win),0) FROM picks a "
            "JOIN picks b ON b.match_id=a.match_id AND b.team!=a.team "
            "JOIN matches m ON m.id=a.match_id "
            f"WHERE m.source='api' AND a.champ=? AND b.champ=? AND a.pos=?{lane}{vf}",
            [champ, enemy, pos] + vp).fetchone()
        return g, w

    def my_champ(self, champ):
        return self.db.execute(
            "SELECT COUNT(*), COALESCE(SUM(win),0) FROM picks WHERE is_me=1 AND champ=?", (champ,)).fetchone()

    def my_vs(self, champ, enemy):
        return self.db.execute(
            "SELECT COUNT(*), COALESCE(SUM(a.win),0) FROM picks a "
            "JOIN picks b ON b.match_id=a.match_id AND b.team!=a.team "
            "WHERE a.is_me=1 AND a.champ=? AND b.champ=?", (champ, enemy)).fetchone()


# --------------------------------------------------------------------------
# Cálculo
# --------------------------------------------------------------------------
def guess_lane_opponent(db, enemy_ids, pos):
    """Inimigo que mais provavelmente joga na sua rota (pela posição em que costuma ser jogado)."""
    best, best_share = None, 0.30
    for e in enemy_ids:
        counts = db.role_counts(e)
        total = sum(counts.values())
        if total < 10:
            continue
        share = counts.get(pos, 0) / total
        if share > best_share:
            best, best_share = e, share
    return best


def _pct(x):
    return f"{x * 100:.0f}%"


def evaluate(db, champ_id, position, enemy_ids, names):
    """
    Retorna (pontos, motivos, jogos_de_base, partes).
    pontos ≈ quantos pontos percentuais de chance de vitória acima/abaixo de 50%.
    partes = {"base", "lane", "team", "me"} em pontos, mais "lane_id" (adversário de rota).
    """
    parts = {"base": 0.0, "lane": 0.0, "team": 0.0, "me": 0.0, "lane_id": None}
    pos = POS_API.get(position) or db.main_position(champ_id)
    if not pos:
        return 0.0, [], 0, parts
    g, w = db.base(champ_id, pos)
    base_wr = (w + 0.5 * K_BASE) / (g + K_BASE)
    parts["base"] = (base_wr - 0.5) * 100
    reasons = [f"geral {_pct(w / g)} em {g}" if g else "sem partidas de base"]

    lane = guess_lane_opponent(db, enemy_ids, pos)
    parts["lane_id"] = lane
    for e in enemy_ids:
        same = e == lane
        g2, w2 = db.vs(champ_id, e, pos, same)
        if not g2:
            continue
        wr = (w2 + base_wr * K_MATCHUP) / (g2 + K_MATCHUP)
        effect = (wr - base_wr) * 100 * (LANE_WEIGHT if same else TEAM_WEIGHT)
        parts["lane" if same else "team"] += effect
        reasons.append(f"vs {names.get(e, e)}{' (rota)' if same else ''} {_pct(w2 / g2)} em {g2}")

    gm, wm = db.my_champ(champ_id)
    if gm:
        wr = (wm + base_wr * K_ME) / (gm + K_ME)
        parts["me"] += (wr - base_wr) * 100 * ME_WEIGHT
        reasons.append(f"você {_pct(wm / gm)} em {gm}")
    if lane:
        gl, wl = db.my_vs(champ_id, lane)
        if gl:
            wr = (wl + base_wr * K_ME) / (gl + K_ME)
            parts["me"] += (wr - base_wr) * 100 * ME_WEIGHT
            reasons.append(f"você vs {names.get(lane, lane)} {wl}V/{gl - wl}D")
    pts = parts["base"] + parts["lane"] + parts["team"] + parts["me"]
    return pts, reasons, g, parts


# --------------------------------------------------------------------------
# API da Riot
# --------------------------------------------------------------------------
class RiotAPI:
    def __init__(self, key, limits=DEV_KEY_LIMITS, stop=None):
        self.key = key.strip()
        self.limits = [tuple(l) for l in limits]
        self.stop = stop
        self.calls = deque()

    def url(self, host, path):
        return f"https://{host}.api.riotgames.com{path}"

    def _sleep(self, seconds):
        if self.stop is not None:
            if self.stop.wait(seconds):
                raise Stopped()
        else:
            time.sleep(seconds)

    def _wait_turn(self):
        while True:
            if self.stop is not None and self.stop.is_set():
                raise Stopped()
            now = time.time()
            longest = max(win for _, win in self.limits)
            while self.calls and now - self.calls[0] > longest:
                self.calls.popleft()
            delay = 0.0
            for n, win in self.limits:
                recent = [t for t in self.calls if now - t < win]
                if len(recent) >= n:
                    delay = max(delay, win - (now - recent[-n]) + 0.05)
            if delay <= 0:
                self.calls.append(now)
                return
            self._sleep(delay)

    def get(self, host, path):
        for attempt in range(5):
            self._wait_turn()
            req = urllib.request.Request(self.url(host, path), headers={
                "X-Riot-Token": self.key,
                "User-Agent": f"LoLPickHelper/{core.APP_VERSION}",
            })
            try:
                with urllib.request.urlopen(req, timeout=20) as r:
                    return json.loads(r.read().decode("utf-8"))
            except urllib.error.HTTPError as e:
                if e.code == 404:
                    return None
                if e.code in (401, 403):
                    raise ApiKeyError("A chave da API da Riot é inválida ou expirou. Chaves de "
                                      "desenvolvimento valem 24 horas: gere outra em developer.riotgames.com.")
                if e.code == 429:
                    self._sleep(float(e.headers.get("Retry-After") or 10))
                    continue
                if e.code >= 500:
                    self._sleep(2 * (attempt + 1))
                    continue
                raise
        core.log.warning("Riot API: desisti depois de 5 tentativas em %s", path.split("?")[0])
        return None


def store_api_match(db, m, source, my_puuid=None):
    """Guarda uma partida da match-v5. Retorna True se ela era nova
    (ou, no seu histórico, se a sua participação foi registrada)."""
    info = (m or {}).get("info") or {}
    mid = ((m or {}).get("metadata") or {}).get("matchId")
    parts = info.get("participants") or []
    if not mid or info.get("queueId") not in SR_QUEUES or len(parts) != 10:
        return False
    if info.get("gameDuration", 0) < 300:  # remake
        return False
    picks, names, mine = [], {}, None
    for p in parts:
        pos = p.get("teamPosition") or ""
        if source == "api" and not pos:
            return False
        is_me = 1 if my_puuid and p.get("puuid") == my_puuid else 0
        if is_me:
            mine = (p["championId"], p["teamId"])
        picks.append((p["championId"], pos, p["teamId"], 1 if p.get("win") else 0, is_me))
        names[p["championId"]] = p.get("championName", "")
    version = ".".join(str(info.get("gameVersion", "")).split(".")[:2])
    added = db.add_match(mid, version, info.get("queueId"), int(info.get("gameCreation", 0) // 1000),
                         source, picks, names)
    if not added and mine:
        db.mark_me(mid, *mine)
    return added or (my_puuid is not None and mine is not None)


def _eta(done, target, started):
    elapsed = time.time() - started
    if done < 3 or elapsed < 5:
        return ""
    left = (target - done) * elapsed / done
    return f" · faltam ~{max(1, round(left / 60))} min"


def collect_high_elo(q, stop, key, platform, tiers, target, limits=DEV_KEY_LIMITS):
    """Thread: baixa partidas ranqueadas de jogadores de elo alto."""
    db = StatsDB()
    new = 0
    try:
        api = RiotAPI(key, limits, stop)
        regional = REGIONAL[platform]
        q.put(("stats_progress", (0, target, "Buscando jogadores do ranking…")))
        players = []
        for tier in tiers:
            data = api.get(platform, f"/lol/league/v4/{tier}leagues/by-queue/RANKED_SOLO_5x5") or {}
            for e in data.get("entries", []):
                if e.get("puuid"):
                    players.append(e["puuid"])
                elif e.get("summonerId"):
                    players.append(("summoner", e["summonerId"]))
        if not players:
            q.put(("stats_error", "Não encontrei jogadores no ranking dessa região."))
            return
        random.shuffle(players)
        known = db.known_ids()
        started = time.time()
        for player in players:
            if new >= target:
                break
            if isinstance(player, tuple):
                s = api.get(platform, f"/lol/summoner/v4/summoners/{player[1]}") or {}
                player = s.get("puuid")
                if not player:
                    continue
            ids = api.get(regional, f"/lol/match/v5/matches/by-puuid/{player}/ids"
                                    "?queue=420&type=ranked&start=0&count=20") or []
            for mid in ids:
                if new >= target:
                    break
                if mid in known:
                    continue
                known.add(mid)
                if store_api_match(db, api.get(regional, f"/lol/match/v5/matches/{mid}"), "api"):
                    new += 1
                    q.put(("stats_progress", (new, target, f"{new} de {target} partidas{_eta(new, target, started)}")))
        q.put(("stats_done", f"Coleta concluída: {new} partidas novas."))
    except Stopped:
        q.put(("stats_done", f"Coleta interrompida: {new} partidas novas salvas."))
    except ApiKeyError as e:
        q.put(("stats_error", str(e)))
    except (urllib.error.URLError, OSError, ValueError) as e:
        q.put(("stats_error", f"Erro de conexão com a Riot: {e}"))
    except Exception:  # dado inesperado: avisa a tela em vez de deixar a barra presa em "ocupado"
        core.log_error("coleta de elo alto")
        q.put(("stats_error", "Algo deu errado ao ler as partidas. O erro foi salvo no log."))
    finally:
        db.close()


def _lcu_position(timeline):
    lane = (timeline or {}).get("lane", "")
    role = (timeline or {}).get("role", "")
    if lane == "TOP":
        return "TOP"
    if lane == "JUNGLE":
        return "JUNGLE"
    if lane in ("MIDDLE", "MID"):
        return "MIDDLE"
    if lane in ("BOTTOM", "BOT"):
        return "UTILITY" if role in ("DUO_SUPPORT", "SUPPORT") else "BOTTOM"
    return ""


def store_lcu_game(db, g, my_puuid):
    if not g or g.get("queueId") not in SR_QUEUES or g.get("gameDuration", 0) < 300:
        return False
    puuid_of = {pi.get("participantId"): (pi.get("player") or {}).get("puuid")
                for pi in g.get("participantIdentities", [])}
    parts = g.get("participants") or []
    if len(parts) != 10:
        return False
    picks, mine = [], None
    for p in parts:
        is_me = 1 if puuid_of.get(p.get("participantId")) == my_puuid else 0
        if is_me:
            mine = (p["championId"], p["teamId"])
        win = 1 if (p.get("stats") or {}).get("win") else 0
        picks.append((p["championId"], _lcu_position(p.get("timeline")), p["teamId"], win, is_me))
    if not mine:
        return False
    mid = f"{g.get('platformId', '')}_{g['gameId']}"
    version = ".".join(str(g.get("gameVersion", "")).split(".")[:2])
    added = db.add_match(mid, version, g.get("queueId"), int(g.get("gameCreation", 0) // 1000), "me", picks)
    if not added:
        db.mark_me(mid, *mine)
    return True


def import_my_history(q, stop, key, platform, riot_id, install_dir, limits=DEV_KEY_LIMITS):
    """Thread: importa as suas partidas recentes (pela API se tiver chave, senão pelo cliente)."""
    db = StatsDB()
    count = 0
    try:
        lcu = None
        creds = core.find_credentials(install_dir)
        if creds:
            lcu = core.LCU(*creds)

        if key:
            api = RiotAPI(key, limits, stop)
            puuid = None
            if riot_id and "#" in riot_id:
                name, tag = riot_id.rsplit("#", 1)
                account_host = "asia" if REGIONAL[platform] == "sea" else REGIONAL[platform]
                acc = api.get(account_host, "/riot/account/v1/accounts/by-riot-id/"
                                            f"{urllib.parse.quote(name.strip())}/{urllib.parse.quote(tag.strip())}")
                puuid = (acc or {}).get("puuid")
                if not puuid:
                    q.put(("stats_error", f"Não encontrei o Riot ID '{riot_id}'."))
                    return
            elif lcu:
                puuid = (lcu.get("/lol-summoner/v1/current-summoner") or {}).get("puuid")
            if not puuid:
                q.put(("stats_error", "Preencha o seu Riot ID (ex.: Nome#BR1) ou abra o cliente do LoL."))
                return
            regional = REGIONAL[platform]
            ids = api.get(regional, f"/lol/match/v5/matches/by-puuid/{puuid}/ids?start=0&count=100") or []
            for i, mid in enumerate(ids, 1):
                q.put(("stats_progress", (i, len(ids), f"Importando suas partidas: {i} de {len(ids)}")))
                if store_api_match(db, api.get(regional, f"/lol/match/v5/matches/{mid}"), "me", puuid):
                    count += 1
        else:
            if not lcu:
                q.put(("stats_error", "Sem chave da API, o histórico vem do cliente: abra o LoL e tente de novo."))
                return
            me = lcu.get("/lol-summoner/v1/current-summoner") or {}
            puuid = me.get("puuid")
            games, seen = [], set()
            for beg in range(0, 100, 20):
                d = lcu.get("/lol-match-history/v1/products/lol/current-summoner/matches"
                            f"?begIndex={beg}&endIndex={beg + 20}") or {}
                page = (d.get("games") or {}).get("games") or []
                fresh = [g for g in page if g.get("gameId") not in seen]
                if not fresh:
                    break
                for g in fresh:
                    seen.add(g.get("gameId"))
                games += fresh
            games = [g for g in games if g.get("queueId") in SR_QUEUES]
            for i, g in enumerate(games, 1):
                if stop.is_set():
                    raise Stopped()
                q.put(("stats_progress", (i, len(games), f"Importando suas partidas: {i} de {len(games)}")))
                if store_lcu_game(db, lcu.get(f"/lol-match-history/v1/games/{g['gameId']}"), puuid):
                    count += 1
        q.put(("stats_done", f"Histórico importado: {count} partidas suas."))
    except Stopped:
        q.put(("stats_done", f"Importação interrompida: {count} partidas salvas."))
    except ApiKeyError as e:
        q.put(("stats_error", str(e)))
    except (urllib.error.URLError, OSError, ValueError) as e:
        q.put(("stats_error", f"Erro de conexão: {e}"))
    except Exception:  # dado inesperado: avisa a tela em vez de deixar a barra presa em "ocupado"
        core.log_error("importar histórico")
        q.put(("stats_error", "Algo deu errado ao ler as partidas. O erro foi salvo no log."))
    finally:
        db.close()


# --------------------------------------------------------------------------
# Arena e ARAM: Caos (aprimoramentos, itens e duplas a partir de partidas reais)
# --------------------------------------------------------------------------
MODE_QUEUES = {"arena": (1700, 1710), "mayhem": (2400,)}
MODE_SCHEMA = """
CREATE TABLE IF NOT EXISTS mmatch(id TEXT PRIMARY KEY, mode TEXT, version TEXT, ts INT);
CREATE TABLE IF NOT EXISTS mpick(match_id TEXT, mode TEXT, champ INT, team INT, place INT, win INT, augs TEXT, items TEXT);
CREATE TABLE IF NOT EXISTS mseen(puuid TEXT PRIMARY KEY, ts INT);
CREATE INDEX IF NOT EXISTS mpick_mode ON mpick(mode, champ);
"""
K_AUG_GLOBAL, K_AUG_CHAMP, K_ITEM_CHAMP, K_DUO, K_CHAMP = 30, 12, 12, 20, 25


class ModeDB(StatsDB):
    def __init__(self, path=None, shared=False):
        super().__init__(path, shared)
        self.db.executescript(MODE_SCHEMA)

    def mode_ids(self):
        return {r[0] for r in self.db.execute("SELECT id FROM mmatch")}

    def add_mode_match(self, mid, mode, version, ts, rows):
        with self.db:
            cur = self.db.execute("INSERT OR IGNORE INTO mmatch VALUES (?,?,?,?)", (mid, mode, version, ts))
            if cur.rowcount > 0:
                self.db.executemany("INSERT INTO mpick VALUES (?,?,?,?,?,?,?,?)",
                                    [(mid, mode, c, t, p, w, json.dumps(a), json.dumps(i)) for c, t, p, w, a, i in rows])
                return True
        return False

    def mode_summary(self):
        out = {}
        for mode, n, last, ver in self.db.execute(
                "SELECT mode, COUNT(*), MAX(ts), MAX(version) FROM mmatch GROUP BY mode"):
            out[mode] = {"matches": n, "last": last, "version": ver}
        return out

    def _rows(self, mode, versions=2):
        vs = [r[0] for r in self.db.execute(
            "SELECT version FROM mmatch WHERE mode=? GROUP BY version ORDER BY MAX(ts) DESC LIMIT ?", (mode, versions))]
        if not vs:
            return []
        q = ",".join("?" * len(vs))
        return list(self.db.execute(
            f"SELECT p.match_id, p.champ, p.team, p.place, p.win, p.augs, p.items FROM mpick p JOIN mmatch m ON m.id=p.match_id "
            f"WHERE p.mode=? AND m.version IN ({q})", (mode, *vs)))


def _y(mode, place, win):
    """Nota de uma partida de -1 a 1: na Arena pela colocação (1º = 1, 8º = -1), no ARAM pela vitória."""
    if mode == "arena":
        return (4.5 - (place or 4.5)) / 3.5
    return 1.0 if win else -1.0


def aggregate_rows(rows, mode):
    """Totais anônimos de um modo (sem ids de partida nem de jogador), no formato publicado pela coleta:
    champs {campeão: [jogos, soma_nota, 1ºs_ou_vitórias, soma_colocação]}, aug/item {id: jogos},
    caug/citem {"campeão:id": jogos}, duo {"a:b": [jogos, soma_nota]}, matches."""
    agg = {"champs": {}, "aug": {}, "caug": {}, "item": {}, "citem": {}, "duo": {}, "matches": 0}
    matches, teams = set(), {}
    for m, c, t, place, win, a, i in rows:
        matches.add(m)
        y = _y(mode, place, win)
        r = agg["champs"].setdefault(str(c), [0, 0.0, 0, 0])
        r[0] += 1
        r[1] = round(r[1] + y, 4)
        r[2] += 1 if (place == 1 if mode == "arena" else win) else 0
        r[3] += place or 0
        for aug in set(json.loads(a) if isinstance(a, str) else (a or [])):
            agg["aug"][str(aug)] = agg["aug"].get(str(aug), 0) + 1
            k = f"{c}:{aug}"
            agg["caug"][k] = agg["caug"].get(k, 0) + 1
        for it in set(json.loads(i) if isinstance(i, str) else (i or [])):
            agg["item"][str(it)] = agg["item"].get(str(it), 0) + 1
            k = f"{c}:{it}"
            agg["citem"][k] = agg["citem"].get(k, 0) + 1
        if mode == "arena":
            teams.setdefault((m, t), []).append((c, place))
    for members in teams.values():
        if len(members) != 2:
            continue
        (a, pa), (b, _pb) = sorted(members)
        d = agg["duo"].setdefault(f"{a}:{b}", [0, 0.0])
        d[0] += 1
        d[1] = round(d[1] + _y(mode, pa, None), 4)
    agg["matches"] = len(matches)
    return agg


def merge_agg(a, b):
    """Soma dois totais (mesmo modo e patch)."""
    out = json.loads(json.dumps(a or {"champs": {}, "aug": {}, "caug": {}, "item": {}, "citem": {}, "duo": {}, "matches": 0}))
    for k, v in (b or {}).get("champs", {}).items():
        r = out["champs"].setdefault(k, [0, 0.0, 0, 0])
        for j in range(4):
            r[j] = round(r[j] + v[j], 4)
    for key in ("aug", "caug", "item", "citem"):
        for k, v in (b or {}).get(key, {}).items():
            out.setdefault(key, {})[k] = out.get(key, {}).get(k, 0) + v
    for k, v in (b or {}).get("duo", {}).items():
        d = out["duo"].setdefault(k, [0, 0.0])
        d[0] += v[0]
        d[1] = round(d[1] + v[1], 4)
    out["matches"] = out.get("matches", 0) + (b or {}).get("matches", 0)
    return out


def report_from_agg(agg, mode):
    """Relatório da tela a partir dos totais. Campeões e duplas pelo resultado; aprimoramentos e itens
    só pela popularidade (quantas vezes são escolhidos), sem taxa de vitória, como pede a política da Riot."""
    champs_raw = {int(k): v for k, v in (agg or {}).get("champs", {}).items()}
    total = sum(v[0] for v in champs_raw.values()) or 1
    allmean = sum(v[1] for v in champs_raw.values()) / total
    mean = {c: v[1] / v[0] for c, v in champs_raw.items() if v[0]}
    champs = []
    for c, (n, ysum, first, psum) in champs_raw.items():
        if not n:
            continue
        champs.append({"id": c, "games": n, "score": (ysum + K_CHAMP * allmean) / (n + K_CHAMP), "pick": n / total,
                       "first": first / n, "avg_place": psum / n if mode == "arena" else None,
                       "win_rate": first / n if mode != "arena" else None})
    champs.sort(key=lambda r: -r["score"])
    ranked = [r for r in champs if r["games"] >= 8] or champs
    for i, r in enumerate(ranked):
        f = i / max(1, len(ranked) - 1)
        r["tier"] = "S+" if f < .06 else "S" if f < .2 else "A" if f < .45 else "B" if f < .75 else "C"
    for r in champs:
        r.setdefault("tier", "?")
    duos = []
    for k, (n, ysum) in (agg or {}).get("duo", {}).items():
        a, b = (int(x) for x in k.split(":"))
        prior = (mean.get(a, 0) + mean.get(b, 0)) / 2
        duos.append({"a": a, "b": b, "games": n, "score": (ysum + K_DUO * prior) / (n + K_DUO)})
    duos.sort(key=lambda d: -d["score"])
    duos = [d for d in duos if d["games"] >= 3][:40]

    def split(m):
        out = {}
        for k, n in m.items():
            c, x = k.split(":")
            out[(int(c), int(x))] = n
        return out
    g_aug_n = {int(k): v for k, v in (agg or {}).get("aug", {}).items()}
    g_it_n = {int(k): v for k, v in (agg or {}).get("item", {}).items()}
    return {"champs": champs, "duos": duos, "games": total, "matches": (agg or {}).get("matches", 0),
            "gaug": {a: n / total for a, n in g_aug_n.items()}, "gaug_n": g_aug_n,
            "git": {i: n / total for i, n in g_it_n.items()}, "git_n": g_it_n,
            "c_aug_n": split((agg or {}).get("caug", {})), "c_it_n": split((agg or {}).get("citem", {})),
            "c_games": {c: v[0] for c, v in champs_raw.items()}}


def mode_report(db, mode):
    """Tudo que a tela precisa de um modo, a partir das partidas guardadas neste PC."""
    return report_from_agg(aggregate_rows(db._rows(mode), mode), mode)


def champ_rankings(rep, champ):
    """Aprimoramentos e itens do campeão, dos mais escolhidos com ele para os menos
    (com poucos jogos, puxa para a popularidade geral). Não usa vitória nem colocação."""
    games = (rep.get("c_games") or {}).get(champ, 0)

    def rank(cn, gshare, gn, k):
        keys = set(gshare) | {x for (c, x) in cn if c == champ}
        out = []
        for x in keys:
            n = cn.get((champ, x), 0)
            val = (n + k * gshare.get(x, 0.0)) / (games + k)
            out.append({"id": x, "score": val, "games": n, "all_games": gn.get(x, 0),
                        "pick": round(n / games * 100) if games else None})
        out.sort(key=lambda r: -r["score"])
        return out
    return {"augments": rank(rep["c_aug_n"], rep["gaug"], rep["gaug_n"], K_AUG_CHAMP),
            "items": rank(rep["c_it_n"], rep["git"], rep["git_n"], K_ITEM_CHAMP)}


def store_mode_match(db, m):
    info = (m or {}).get("info") or {}
    mid = ((m or {}).get("metadata") or {}).get("matchId")
    qid = info.get("queueId")
    mode = next((k for k, qs in MODE_QUEUES.items() if qid in qs), None)
    parts = info.get("participants") or []
    if not mid or not mode or len(parts) < 10 or info.get("gameDuration", 0) < 300:
        return False, []
    rows = []
    for p in parts:
        augs = [p[k] for k in sorted(p) if k.startswith("playerAugment") and p.get(k)]
        items = [p.get(f"item{i}") for i in range(7) if p.get(f"item{i}")]
        team = p.get("playerSubteamId") if mode == "arena" else p.get("teamId")
        place = p.get("placement") or p.get("subteamPlacement") if mode == "arena" else None
        rows.append((p.get("championId"), team, place, 1 if p.get("win") else 0, augs, items))
    version = ".".join(str(info.get("gameVersion", "")).split(".")[:2])
    added = db.add_mode_match(mid, mode, version, int(info.get("gameCreation", 0) // 1000), rows)
    return added, [p.get("puuid") for p in parts if p.get("puuid")]


def collect_modes(report, stop, key, platform, riot_id, install_dir, modes, target, limits=DEV_KEY_LIMITS):
    """Thread: baixa partidas de Arena e ARAM: Caos, começando pelas suas e seguindo pelos jogadores delas."""
    db = ModeDB()
    new = 0
    try:
        api = RiotAPI(key, limits, stop)
        regional = REGIONAL[platform]
        puuid = None
        if riot_id and "#" in riot_id:
            name, tag = riot_id.rsplit("#", 1)
            account_host = "asia" if regional == "sea" else regional
            acc = api.get(account_host, "/riot/account/v1/accounts/by-riot-id/"
                                        f"{urllib.parse.quote(name.strip())}/{urllib.parse.quote(tag.strip())}")
            puuid = (acc or {}).get("puuid")
        if not puuid:
            creds = core.find_credentials(install_dir)
            if creds:
                puuid = (core.LCU(*creds).get("/lol-summoner/v1/current-summoner") or {}).get("puuid")
        if not puuid:
            report(error="Preencha o seu Riot ID (ex.: Nome#BR1) ou abra o cliente do LoL.")
            return
        queue, seen_q = deque([puuid]), {puuid}
        known = db.mode_ids()
        started = time.time()
        report(progress=(0, target), msg="Procurando partidas…")
        idle = 0
        while queue and new < target:
            player = queue.popleft()
            got = 0
            for mode in modes:
                for qid in MODE_QUEUES[mode]:
                    ids = api.get(regional, f"/lol/match/v5/matches/by-puuid/{player}/ids?queue={qid}&start=0&count=15") or []
                    for mid in ids:
                        if new >= target:
                            break
                        if mid in known:
                            continue
                        known.add(mid)
                        added, players = store_mode_match(db, api.get(regional, f"/lol/match/v5/matches/{mid}"))
                        if added:
                            new += 1; got += 1
                            report(progress=(new, target), msg=f"{new} de {target} partidas{_eta(new, target, started)}")
                        for pu in players:
                            if pu not in seen_q and len(queue) < 3000:
                                seen_q.add(pu); queue.append(pu)
            idle = 0 if got else idle + 1
            if idle > 60:
                break
        report(done=f"Coleta concluída: {new} partidas novas.")
    except Stopped:
        report(done=f"Coleta interrompida: {new} partidas novas salvas.")
    except ApiKeyError as e:
        report(error=str(e))
    except (urllib.error.URLError, OSError, ValueError) as e:
        report(error=f"Erro de conexão com a Riot: {e}")
    except Exception:
        core.log_error("coleta dos modos")
        report(error="Algo deu errado na coleta. O erro foi salvo no log.")
    finally:
        db.close()
