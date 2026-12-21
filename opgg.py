"""
Estatísticas do OP.GG, sem chave da API.

Usa o servidor público de dados do OP.GG (https://mcp-api.op.gg/mcp), que o
próprio OP.GG publica para outros apps consultarem. Ele pede só que cada
chamada diga o nome do app (client_app).

O que vem de lá:
  * matchups de cada campeão na rota (partidas e vitórias contra cada adversário)
  * taxa de vitória geral do campeão na rota
  * em que posição cada campeão costuma ser jogado (para achar o adversário de rota)
  * o seu desempenho na temporada com cada campeão, pelo Riot ID
"""
import json
import os
import re
import threading
import time
import urllib.error
import urllib.request

import core

ENDPOINT = "https://mcp-api.op.gg/mcp"
CLIENT_APP = f"LoLPickHelper/{core.APP_VERSION}"

POS_OPGG = {"top": "top", "jungle": "jungle", "middle": "mid", "bottom": "adc", "utility": "support"}
REGION_OPGG = {"br1": "BR", "na1": "NA", "la1": "LAN", "la2": "LAS", "euw1": "EUW", "eun1": "EUNE",
               "tr1": "TR", "ru": "RU", "me1": "ME", "kr": "KR", "jp1": "JP", "oc1": "OCE",
               "sg2": "SG", "tw2": "TW", "vn2": "VN"}

TTL_CHAMPIONS = 7 * 24 * 3600
TTL_META = 12 * 3600
TTL_MATCHUPS = 12 * 3600
TTL_PROFILE = 3600
TTL_HISTORY = 30 * 60
MAX_GAMES = 300  # partidas suas guardadas (as mais recentes)

# posição como vem nas partidas do OP.GG -> posição do programa
POS_FROM_GAME = {"TOP": "top", "JUNGLE": "jungle", "MID": "middle", "ADC": "bottom", "SUPPORT": "utility"}
SKIP_GAME_TYPES = ("ARAM", "ARENA", "URF", "NEXUS", "ONEFORALL", "TUTORIAL", "BOT", "CHERRY", "STRAWBERRY")


def comfort_from(games, wins):
    """
    Domínio de 1 a 5 a partir das suas partidas:
      experiência: 8+ jogos = +1, 25+ = +2, 60+ = +3
      desempenho:  vitórias (suavizadas) >= 55% = +1, <= 46% = -1
    """
    exp = 3 if games >= 60 else 2 if games >= 25 else 1 if games >= 8 else 0
    wr = (wins + 5) / (games + 10)
    perf = 1 if wr >= 0.55 else -1 if wr <= 0.46 else 0
    return max(1, min(5, 1 + exp + perf))

# mesmos critérios de suavização da coleta própria
K_BASE, K_MATCHUP, K_ME = 50, 15, 10
LANE_WEIGHT, ME_WEIGHT = 1.0, 0.5


def counter_floor(rows, want=8):
    """Tira os confrontos com poucas partidas, sem esvaziar a lista.

    O mínimo começa em 80 partidas (ou 0,4% do total) e vai baixando até 15 enquanto sobrarem menos de
    `want` confrontos. Campeões pouco jogados, ou fora da rota principal, ficavam sem counters nenhum.
    """
    if not rows:
        return []
    total = sum(r[2] for r in rows)
    kept = rows
    for floor in (max(80, int(total * 0.004)), 50, 30, 15):
        kept = [r for r in rows if r[2] >= floor]
        if len(kept) >= want:
            return kept
    return kept


class OPGGError(Exception):
    pass


FRIENDLY = {
    "summoner not found": "Riot ID não encontrado no OP.GG. Confira o nome, a tag (depois do #) e a região.",
    "invalid position or champion specified": "O OP.GG não tem dados de um dos seus campeões nessa posição.",
}


def _friendly(msg):
    return FRIENDLY.get(str(msg).strip().lower(), f"OP.GG: {msg}")


# --------------------------------------------------------------------------
# Formato compacto do OP.GG
#   class Counter: champion_id,champion_name,play,win
#   ...
#   Raiz(Data([Counter(800,"Mel",36208,17195), ...]))
# --------------------------------------------------------------------------
class _Parser:
    def __init__(self, text, classes):
        self.s, self.i, self.classes = text, 0, classes

    def _ws(self):
        while self.i < len(self.s) and self.s[self.i] in " \t\r\n":
            self.i += 1

    def value(self):
        self._ws()
        c = self.s[self.i]
        if c == '"':
            return self._string()
        if c == "[":
            return self._list("[", "]")
        if c == "-" or c.isdigit():
            m = re.compile(r"-?\d+(\.\d+)?([eE][-+]?\d+)?").match(self.s, self.i)
            self.i = m.end()
            return float(m.group()) if (m.group(1) or m.group(2)) else int(m.group())
        m = re.compile(r"[A-Za-z_][A-Za-z0-9_]*").match(self.s, self.i)
        if not m:
            raise OPGGError(f"formato inesperado perto de: {self.s[self.i:self.i + 30]!r}")
        name = m.group()
        self.i = m.end()
        self._ws()
        if self.i < len(self.s) and self.s[self.i] == "(":
            args = self._list("(", ")")
            fields = self.classes.get(name, [])
            obj = {f: v for f, v in zip(fields, args)}
            for k, v in enumerate(args[len(fields):], start=len(fields)):
                obj[f"_{k}"] = v
            return obj
        return {"None": None, "null": None, "True": True, "true": True, "False": False, "false": False}.get(name, name)

    def _string(self):
        j = self.i + 1
        while True:
            k = self.s.index('"', j)
            backslashes = 0
            while self.s[k - 1 - backslashes] == "\\":
                backslashes += 1
            if backslashes % 2 == 0:
                break
            j = k + 1
        raw = self.s[self.i:k + 1]
        self.i = k + 1
        try:
            return json.loads(raw)
        except ValueError:
            return raw[1:-1]

    def _list(self, open_, close):
        self.i += 1
        items = []
        self._ws()
        if self.s[self.i] == close:
            self.i += 1
            return items
        while True:
            items.append(self.value())
            self._ws()
            c = self.s[self.i]
            self.i += 1
            if c == close:
                return items
            if c != ",":
                raise OPGGError(f"esperava ',' ou '{close}', veio {c!r}")


def parse_response_text(text):
    """Converte o texto devolvido pelo OP.GG (JSON ou formato compacto) em dict/list."""
    text = text.strip()
    if text.startswith("{") or text.startswith("["):
        try:
            return json.loads(text)
        except ValueError:  # JSON seguido de uma linha extra (ex.: "OP.GG page: ...")
            end = text.rfind("}" if text.startswith("{") else "]")
            return json.loads(text[:end + 1])
    classes = {}
    lines = text.split("\n")
    i = 0
    while i < len(lines) and lines[i].startswith("class "):
        name, _, fields = lines[i][6:].partition(":")
        classes[name.strip()] = [f.strip() for f in fields.split(",") if f.strip()]
        i += 1
    expr = "\n".join(lines[i:]).strip()
    if not expr:
        return {}
    return _Parser(expr, classes).value()


def _L(x):
    """O OP.GG manda alguns campos ora como lista, ora como objeto único: normaliza para lista."""
    if isinstance(x, list):
        return [e for e in x if isinstance(e, dict)]
    return [x] if isinstance(x, dict) else []


def opgg_name(english_name):
    """'Lee Sin' -> LEE_SIN, "Kha'Zix" -> KHAZIX, 'Nunu & Willump' -> NUNU_WILLUMP"""
    cleaned = re.sub(r"[^A-Za-z0-9 ]", "", str(english_name).replace("&", " "))
    return "_".join(cleaned.upper().split())


# --------------------------------------------------------------------------
# Cliente do protocolo (JSON-RPC por HTTP)
# --------------------------------------------------------------------------
class Client:
    def __init__(self, endpoint=ENDPOINT, timeout=25, send_client_app=True):
        self.endpoint = endpoint
        self.send_client_app = send_client_app
        self.timeout = timeout
        self.session_id = None
        self._next_id = 0
        self._lock = threading.Lock()

    def _post(self, payload):
        headers = {"Content-Type": "application/json", "Accept": "application/json, text/event-stream",
                   "User-Agent": CLIENT_APP}
        if self.session_id:
            headers["Mcp-Session-Id"] = self.session_id
        req = urllib.request.Request(self.endpoint, data=json.dumps(payload).encode("utf-8"), headers=headers)
        with urllib.request.urlopen(req, timeout=self.timeout) as r:
            sid = r.headers.get("Mcp-Session-Id")
            if sid:
                self.session_id = sid
            body = r.read().decode("utf-8")
            ctype = r.headers.get("Content-Type", "")
        if not body.strip():
            return None
        if "text/event-stream" in ctype:
            # pega a última mensagem JSON-RPC da resposta em stream
            data = [ln[5:].strip() for ln in body.splitlines() if ln.startswith("data:")]
            body = data[-1] if data else "{}"
        return json.loads(body)

    def _rpc(self, method, params=None, notify=False):
        payload = {"jsonrpc": "2.0", "method": method}
        if params is not None:
            payload["params"] = params
        if not notify:
            self._next_id += 1
            payload["id"] = self._next_id
        return self._post(payload)

    def _initialize(self):
        self.session_id = None
        resp = self._rpc("initialize", {"protocolVersion": "2025-06-18", "capabilities": {},
                                        "clientInfo": {"name": "LoLPickHelper", "version": core.APP_VERSION}})
        if not resp or "result" not in resp:
            raise OPGGError("O OP.GG não aceitou a conexão.")
        try:
            self._rpc("notifications/initialized", notify=True)
        except urllib.error.HTTPError:
            pass

    def tool_schema(self, tool):
        """Parâmetros aceitos por uma ferramenta (para usar recursos novos só quando existem)."""
        with self._lock:
            for attempt in range(2):
                try:
                    if not self.session_id:
                        self._initialize()
                    resp = self._rpc("tools/list", {})
                except urllib.error.HTTPError as e:
                    if e.code in (400, 404) and attempt == 0:
                        self.session_id = None
                        continue
                    raise OPGGError(f"O OP.GG respondeu com erro {e.code}.")
                for t in ((resp or {}).get("result") or {}).get("tools") or []:
                    if t.get("name") == tool:
                        return t.get("inputSchema") or {}
                return None
        return None

    def call(self, tool, arguments):
        """Chama uma ferramenta e devolve os dados já convertidos."""
        args = dict(arguments, client_app=CLIENT_APP) if self.send_client_app else dict(arguments)
        with self._lock:
            for attempt in range(2):
                try:
                    if not self.session_id:
                        self._initialize()
                    resp = self._rpc("tools/call", {"name": tool, "arguments": args})
                except urllib.error.HTTPError as e:
                    if e.code in (400, 404) and attempt == 0:  # sessão expirou
                        self.session_id = None
                        continue
                    if e.code == 429:
                        raise OPGGError("O OP.GG pediu para esperar um pouco (muitas consultas).")
                    raise OPGGError(f"O OP.GG respondeu com erro {e.code}.")
                if resp is None:
                    raise OPGGError("Resposta vazia do OP.GG.")
                if "error" in resp:
                    msg = str(resp["error"].get("message", "erro"))
                    if "session" in msg.lower() and attempt == 0:
                        self.session_id = None
                        continue
                    raise OPGGError(_friendly(msg))
                result = resp.get("result") or {}
                if result.get("structuredContent") and not result.get("isError"):
                    return result["structuredContent"]
                texts = [c.get("text", "") for c in result.get("content", []) if c.get("type") == "text"]
                if result.get("isError"):
                    raise OPGGError(_friendly(texts[0] if texts else "erro"))
                if not texts:
                    return {}
                return parse_response_text(texts[0])
        raise OPGGError("Não consegui falar com o OP.GG.")


# --------------------------------------------------------------------------
# Provedor com cache e busca em segundo plano
# --------------------------------------------------------------------------
class Provider:
    def __init__(self, on_update=None, client=None, cache_path=None):
        self.client = client or Client()
        self.cache_path = cache_path or os.path.join(core.data_dir(), "opgg_cache.json")
        self.on_update = on_update
        self._lock = threading.RLock()
        self._tasks = []
        self._worker = None
        self.error = None
        self.loading = False
        self.rev = 0
        self.cache = self._load()
        if not self.cache["meta_stats"].get("data") and self.cache["meta"].get("data"):
            self.cache["meta"]["t"] = 0  # versão antiga sem tier/vitória do meta: busca de novo
        self._compare_cache = {}
        self._compare_client = None

    # ---- cache --------------------------------------------------------------
    def _load(self):
        try:
            with open(self.cache_path, encoding="utf-8") as f:
                c = json.load(f)
        except (OSError, ValueError):
            c = {}
        c.setdefault("champions", {"t": 0, "data": {}})
        c.setdefault("meta", {"t": 0, "data": {}})
        c.setdefault("matchups", {})
        c.setdefault("profile", {"t": 0, "key": "", "data": {}})
        c.setdefault("games", {"t": 0, "key": "", "items": {}})
        c.setdefault("synergy", {})
        c.setdefault("aram", {})
        c.setdefault("meta_stats", {"t": 0, "data": {}})
        return c

    def _save(self):
        try:
            tmp = self.cache_path + ".tmp"
            with open(tmp, "w", encoding="utf-8") as f:
                json.dump(self.cache, f, ensure_ascii=False)
            os.replace(tmp, self.cache_path)
        except OSError:
            pass

    def _fresh(self, entry, ttl):
        return entry and time.time() - entry.get("t", 0) < ttl

    def expire(self):
        """Força baixar tudo de novo na próxima vez."""
        with self._lock:
            for k in ("champions", "meta", "profile", "games"):
                self.cache[k]["t"] = 0
            for v in self.cache["matchups"].values():
                v["t"] = 0

    # ---- pedidos ------------------------------------------------------------
    def want(self, champ_ids_by_pos, riot_id="", region="br1", urgent=False):
        """
        champ_ids_by_pos: {"middle": [103, 90], ...} (posições no formato do programa)
        Agenda o que estiver faltando ou velho e baixa em segundo plano.
        """
        with self._lock:
            tasks = []
            if not self._fresh(self.cache["champions"], TTL_CHAMPIONS):
                tasks.append(("champions",))
            if not self._fresh(self.cache["meta"], TTL_META):
                tasks.append(("meta",))
            key = f"{riot_id}|{region}"
            if riot_id and "#" in riot_id and (self.cache["profile"].get("key") != key
                                               or not self._fresh(self.cache["profile"], TTL_PROFILE)):
                tasks.append(("profile", riot_id, region))
            if riot_id and "#" in riot_id and (self.cache["games"].get("key") != key
                                               or not self._fresh(self.cache["games"], TTL_HISTORY)):
                tasks.append(("history", riot_id, region))
            for pos, ids in champ_ids_by_pos.items():
                if pos not in POS_OPGG:
                    continue
                for cid in ids:
                    if cid is None:
                        continue
                    if not self._fresh(self.cache["matchups"].get(f"{cid}:{pos}"), TTL_MATCHUPS):
                        tasks.append(("matchups", int(cid), pos))
                    if not self._fresh(self.cache["synergy"].get(f"{cid}:{pos}"), TTL_MATCHUPS):
                        tasks.append(("synergy", int(cid), pos))
            for t in tasks:
                if t in self._tasks:
                    if not urgent:
                        continue
                    self._tasks.remove(t)
                if t[0] in ("profile", "history"):  # conta nova ou atualizar perfil: antes dos matchups
                    pos = 1 if (self._worker and self._worker.is_alive() and self._tasks) else 0
                    self._tasks.insert(pos, t)
                elif urgent and t[0] in ("matchups", "synergy", "meta", "champions"):
                    pos = 1 if (self._worker and self._worker.is_alive() and self._tasks) else 0
                    self._tasks.insert(pos, t)
                else:
                    self._tasks.append(t)
            if self._tasks and not (self._worker and self._worker.is_alive()):
                self._worker = threading.Thread(target=self._run, daemon=True)
                self._worker.start()

    def reset_account(self):
        """Esquece o perfil e as partidas da conta anterior (troca de Riot ID)."""
        with self._lock:
            self.cache["profile"] = {"t": 0, "key": "", "data": {}}
            self.cache["games"] = {"t": 0, "key": "", "items": {}}
            self._tasks = [t for t in self._tasks if t[0] not in ("profile", "history", "opponents")]

    def _run(self):
        while True:
            with self._lock:
                if not self._tasks:
                    self.loading = False
                    return
                self.loading = True
                task = self._tasks[0]
            try:
                getattr(self, "_fetch_" + task[0])(*task[1:])
                self.error = None
            except OPGGError as e:
                self.error = str(e)
            except (urllib.error.URLError, OSError) as e:
                self.error = f"Sem conexão com o OP.GG ({e.__class__.__name__})."
            except (ValueError, KeyError, TypeError, IndexError):
                core.log_swallowed()
                self.error = "O OP.GG mandou dados num formato inesperado. Tento de novo mais tarde."
            with self._lock:
                if self._tasks and self._tasks[0] == task:
                    self._tasks.pop(0)
                self.rev += 1
                # o cache inteiro vai para o disco no máximo a cada 5 s (e sempre no fim da fila)
                if not self._tasks or time.time() - getattr(self, "_saved_at", 0) > 5:
                    self._save()
                    self._saved_at = time.time()
            if self.on_update:
                try:
                    self.on_update()
                except Exception:
                    core.log_swallowed()
            time.sleep(0.25)  # sem pressa: o servidor é compartilhado

    # ---- buscas -------------------------------------------------------------
    def _fetch_champions(self):
        d = self.client.call("lol_list_champions", {
            "lang": "en_US", "desired_output_fields": ["data.champions[].{champion_id,key,name}"]})
        champs = {}
        for c in ((d.get("data") or {}).get("champions") or []):
            if core.is_real_champion(c.get("champion_id")):
                champs[str(int(c["champion_id"]))] = {"name": c.get("name"), "key": c.get("key")}
        if champs:
            with self._lock:
                self.cache["champions"] = {"t": time.time(), "data": champs}

    def _en_index(self):
        return {core.norm(v["name"]): int(k) for k, v in self.cache["champions"]["data"].items() if v.get("name")}

    def _fetch_meta(self):
        if not self.cache["champions"]["data"]:
            self._fetch_champions()
        fields = [f"data.positions.{p}[].{{champion,play,role_rate,tier,win_rate}}" for p in ("top", "jungle", "mid", "adc", "support")]
        d = self.client.call("lol_list_lane_meta_champions", {"position": "all", "desired_output_fields": fields})
        positions = (d.get("data") or {}).get("positions") or {}
        idx = self._en_index()
        meta, stats = {}, {}
        for p, rows in positions.items():
            for row in rows or []:
                cid = idx.get(core.norm(row.get("champion")))
                if cid is not None:
                    meta.setdefault(str(cid), {})[p] = float(row.get("role_rate") or 0)
                    stats.setdefault(str(cid), {})[p] = {"tier": row.get("tier"), "wr": row.get("win_rate"), "play": row.get("play")}
        if meta:
            with self._lock:
                self.cache["meta"] = {"t": time.time(), "data": meta}
                self.cache["meta_stats"] = {"t": time.time(), "data": stats}

    def _fetch_matchups(self, cid, pos):
        if not self.cache["champions"]["data"]:
            self._fetch_champions()
        info = self.cache["champions"]["data"].get(str(cid))
        if not info:
            return
        name = opgg_name(info["name"])
        try:
            d = self.client.call("lol_get_lane_matchup_guide", {
                "position": POS_OPGG[pos], "my_champion": name, "opponent_champion": name})
        except OPGGError as e:
            if str(e) != FRIENDLY["invalid position or champion specified"]:
                raise
            # campeão quase nunca jogado nessa posição: guarda para não perguntar de novo
            with self._lock:
                self.cache["matchups"][f"{cid}:{pos}"] = {"t": time.time(), "play": 0, "win_rate": 0.5,
                                                          "vs": {}, "missing": True}
            return
        data = d.get("data") or {}
        play, win_rate = 0, 0.5
        for p in ((data.get("summary") or {}).get("positions") or []):
            if str(p.get("name", "")).lower() == POS_OPGG[pos]:
                play = int((p.get("stats") or {}).get("play") or 0)
                win_rate = float((p.get("stats") or {}).get("win_rate") or 0.5)
        vs = {}
        for c in data.get("counters") or []:
            if c.get("champion_id") is not None and c.get("play"):
                vs[str(int(c["champion_id"]))] = [int(c["play"]), int(c.get("win") or 0)]
        with self._lock:
            self.cache["matchups"][f"{cid}:{pos}"] = {"t": time.time(), "play": play, "win_rate": win_rate, "vs": vs}

    def _fetch_synergy(self, cid, pos):
        """Como o campeão vai junto com cada aliado (OP.GG): {aliado: [jogos, vitórias]}."""
        if not self.cache["champions"]["data"]:
            self._fetch_champions()
        info = self.cache["champions"]["data"].get(str(cid))
        if not info:
            return
        try:
            d = self.client.call("lol_get_champion_analysis", {
                "game_mode": "ranked", "champion": opgg_name(info["name"]), "position": POS_OPGG[pos],
                "desired_output_fields": [f"data.synergies.{p}[].{{synergy_champion_id,play,win}}"
                                          for p in ("adc", "jungle", "mid", "support")]})
        except OPGGError:
            with self._lock:
                self.cache["synergy"][f"{cid}:{pos}"] = {"t": time.time(), "with": {}}
            return
        syn = ((d.get("data") or {}).get("synergies") or {})
        found = {}
        for rows in syn.values():
            for r in rows or []:
                sid = r.get("synergy_champion_id")
                if sid is not None and r.get("play"):
                    cur = found.setdefault(str(int(sid)), [0, 0])
                    cur[0] += int(r["play"])
                    cur[1] += int(r.get("win") or 0)
        with self._lock:
            self.cache["synergy"][f"{cid}:{pos}"] = {"t": time.time(), "with": found}

    def _fetch_profile(self, riot_id, region):
        name, tag = riot_id.rsplit("#", 1)
        d = self.client.call("lol_get_summoner_profile", {
            "game_name": name.strip(), "tag_line": tag.strip(), "region": REGION_OPGG.get(region, "BR"),
            "desired_output_fields": ["data.summoner.{game_name,tagline}",
                                      "data.summoner.ranked_most_champions.my_champion_stats[].{id,play,win,lose,champion_name}"]})
        summ = (d.get("data") or {}).get("summoner") or {}
        stats = {}
        for s in ((summ.get("ranked_most_champions") or {}).get("my_champion_stats") or []):
            if s.get("id") is not None:
                stats[str(int(s["id"]))] = [int(s.get("play") or 0), int(s.get("win") or 0)]
        with self._lock:
            self.cache["profile"] = {"t": time.time(), "key": f"{riot_id}|{region}", "data": stats,
                                     "name": f"{summ.get('game_name', name)}#{summ.get('tagline', tag)}"}

    def _fetch_history(self, riot_id, region):
        """Suas últimas partidas, com o adversário de rota de cada uma."""
        key = f"{riot_id}|{region}"
        name, tag = riot_id.rsplit("#", 1)
        reg = REGION_OPGG.get(region, "BR")
        d = self.client.call("lol_list_summoner_matches", {
            "game_name": name.strip(), "tag_line": tag.strip(), "region": reg, "limit": 20,
            "desired_output_fields": ["data.game_history[].{id,created_at,game_type}",
                                      "data.game_history[].participants[].{champion_id,position,team_key}",
                                      "data.game_history[].participants[].stats.result"]})
        with self._lock:
            if self.cache["games"].get("key") != key:
                self.cache["games"] = {"t": 0, "key": key, "items": {}}
            items = self.cache["games"]["items"]
        for g in ((d.get("data") or {}).get("game_history") or []):
            gid = g.get("id")
            if not gid or gid in items:
                continue
            parts = g.get("participants") or []
            me = parts[0] if parts else {}
            pos = POS_FROM_GAME.get(str(me.get("position") or "").upper())
            gtype = str(g.get("game_type") or "").upper()
            result = str((me.get("stats") or {}).get("result", "")).upper()
            if not pos or any(x in gtype for x in SKIP_GAME_TYPES) or me.get("champion_id") is None \
                    or result not in ("WIN", "LOSE", "LOSS"):  # remake ou resultado desconhecido: fora da conta
                with self._lock:
                    items[gid] = {"skip": True, "ts": g.get("created_at", "")}
                continue
            entry = {"ts": g.get("created_at", ""), "type": gtype, "champ": int(me["champion_id"]), "pos": pos,
                     "win": str((me.get("stats") or {}).get("result", "")).upper() == "WIN", "opp": None,
                     "need_opp": True, "created_at": g.get("created_at", "")}
            with self._lock:
                items[gid] = entry
        with self._lock:
            real = sorted(((k, v) for k, v in items.items()), key=lambda kv: kv[1].get("ts", ""), reverse=True)
            self.cache["games"]["items"] = dict(real[:MAX_GAMES])
            self.cache["games"]["t"] = time.time()
            # os adversários de rota vêm depois, aos poucos: Seus campeões já aparecem com a lista acima
            if any(v.get("need_opp") for v in self.cache["games"]["items"].values()):
                t = ("opponents", riot_id, region)
                if t not in self._tasks:
                    self._tasks.insert(min(1, len(self._tasks)), t)

    def _fetch_opponents(self, riot_id, region, batch=4):
        """Descobre o adversário de rota de algumas partidas por vez (cada uma é uma consulta)."""
        key = f"{riot_id}|{region}"
        reg = REGION_OPGG.get(region, "BR")
        with self._lock:
            if self.cache["games"].get("key") != key:
                return
            todo = [(gid, v) for gid, v in self.cache["games"]["items"].items() if v.get("need_opp")][:batch]
        for gid, entry in todo:
            try:
                det = self.client.call("lol_get_summoner_game_detail", {
                    "region": reg, "game_id": gid, "created_at": entry.get("created_at") or entry.get("ts", ""), "focus_riot_id": riot_id,
                    "desired_output_fields": ["data.game_detail.teams[].participants[].{champion_id,position,team_key,is_target}"]})
                players = [p for t in (((det.get("data") or {}).get("game_detail") or {}).get("teams") or [])
                           for p in (t.get("participants") or [])]
                target = next((p for p in players if p.get("is_target")), None) or \
                    next((p for p in players if p.get("champion_id") == entry["champ"]), None)
                if target:
                    opp = next((p for p in players if p.get("team_key") != target.get("team_key")
                                and str(p.get("position", "")).upper() == str(target.get("position", "")).upper()), None)
                    if opp and opp.get("champion_id") is not None:
                        with self._lock:
                            entry["opp"] = int(opp["champion_id"])
            except OPGGError:
                pass  # sem o adversário, a partida ainda conta para o campeão
            with self._lock:
                entry.pop("need_opp", None)
            time.sleep(0.15)
        with self._lock:
            if self.cache["games"].get("key") == key and any(v.get("need_opp") for v in self.cache["games"]["items"].values()):
                t = ("opponents", riot_id, region)
                if t not in self._tasks[1:]:
                    self._tasks.append(t)  # o resto depois dos matchups mais urgentes

    # ---- seus dados ---------------------------------------------------------
    def my_games(self, riot_key=None):
        with self._lock:
            g = self.cache["games"]
            if riot_key and g.get("key") != riot_key:
                return []
            return [v for v in g.get("items", {}).values() if not v.get("skip")]

    def my_champions(self, riot_key, local_games=(), ranked_only=False, mastery=None, roles_fn=None):
        """
        Seus campeões a partir da temporada ranqueada + últimas partidas (OP.GG) + partidas guardadas pelo
        cliente do LoL (normais e ranqueadas) + maestria dos campeões:
        [{"id", "games", "wins", "recent", "recent_wins", "positions": [pos...], "comfort", "mastery"}]
        ranked_only: conta só filas ranqueadas (a temporada ranqueada sempre entra).
        """
        import datetime as _dt
        with self._lock:
            prof = self.cache["profile"]
            season = prof.get("data", {}) if riot_key and prof.get("key") == riot_key else {}
            meta = self.cache["meta"]["data"]
        games = self.my_games(riot_key) if riot_key else []
        if ranked_only:
            games = [g for g in games if "RANK" in str(g.get("type") or "").upper()]

        def epoch(ts):
            try:
                return _dt.datetime.fromisoformat(str(ts).replace("Z", "+00:00")).timestamp()
            except ValueError:
                return 0
        seen = [(g["champ"], epoch(g.get("ts"))) for g in games]
        merged = list(games)
        for g in local_games or ():
            if ranked_only and g.get("queue") not in (420, 440):
                continue
            if g.get("champ") is None:
                continue
            t = g.get("ts") or 0
            if any(c == g["champ"] and abs(t - t2) < 1800 for c, t2 in seen):
                continue  # a mesma partida já veio do OP.GG
            merged.append({"champ": int(g["champ"]), "pos": g.get("pos") or "", "win": bool(g.get("win")), "local": True})
        recs = {}
        for cid, (play, win) in season.items():
            recs[int(cid)] = {"id": int(cid), "games": int(play), "wins": int(win), "recent": 0, "recent_wins": 0, "pos": {}}
        for g in merged:
            r = recs.setdefault(g["champ"], {"id": g["champ"], "games": 0, "wins": 0, "recent": 0, "recent_wins": 0, "pos": {}})
            r["recent"] += 1
            r["recent_wins"] += 1 if g["win"] else 0
            if g.get("pos"):
                r["pos"][g["pos"]] = r["pos"].get(g["pos"], 0) + 1
            if str(g["champ"]) not in season:
                r["games"] += 1
                r["wins"] += 1 if g["win"] else 0
        mastery = {int(k): v for k, v in (mastery or {}).items()}

        def m_comfort(cid):
            m = mastery.get(cid) or {}
            lv, pts = int(m.get("level") or 0), int(m.get("points") or 0)
            return 4 if lv >= 10 or pts >= 200000 else 3 if lv >= 6 or pts >= 60000 else 0
        for cid in mastery:
            if m_comfort(cid) and cid not in recs:
                recs[cid] = {"id": cid, "games": 0, "wins": 0, "recent": 0, "recent_wins": 0, "pos": {}}
        inv = {v: k for k, v in POS_OPGG.items()}

        def main_role(cid):
            roles = meta.get(str(cid)) or {}
            if roles:
                best = max(roles, key=roles.get)
                return inv.get(best)
            if roles_fn:  # fora do meta do OP.GG: rota pela classe do campeão
                try:
                    return (roles_fn(cid) or [None])[0]
                except Exception:
                    core.log_swallowed()
                    return None
            return None
        out = []
        for r in recs.values():
            mc = m_comfort(r["id"])
            if r["games"] < 3 and r["recent"] < 2 and not mc:
                continue
            total = sum(r["pos"].values())
            positions = [p for p, n in r["pos"].items() if n >= max(1, 0.25 * total)]
            # muitas partidas fora das recentes (temporada ou maestria alta): a rota principal do campeão também entra
            if r["games"] - r["recent"] >= 8 or mc >= 4 or not positions:
                mr = main_role(r["id"])
                if mr and mr not in positions:
                    positions.append(mr)
            if not positions:
                continue
            r["positions"] = positions
            r["comfort"] = max(comfort_from(r["games"], r["wins"]) if r["games"] else 1, mc)
            m = mastery.get(r["id"])
            r["mastery"] = {"level": int(m.get("level") or 0), "points": int(m.get("points") or 0)} if m else None
            out.append(r)
        out.sort(key=lambda r: (r["comfort"], r["games"]), reverse=True)
        return out

    TIER_GROUPS = [("silver", "Prata"), ("emerald", "Esmeralda"), ("master_plus", "Mestre+")]

    def meta_by_tier(self, position, top=10):
        """Vitória dos campeões mais jogados de uma rota em três faixas de elo (filtro `tier` da análise
        do OP.GG): {"ok", "tiers": [{"tier", "label", "rows": [{id, wr, play}]}]}."""
        key = ("tiermeta", position)
        hit = self._compare_cache.get(key)
        if hit and time.time() - hit[0] < 12 * 3600:
            return hit[1]
        op = POS_OPGG.get(position)
        if not op:
            return {"ok": False, "msg": "Escolha uma rota."}
        if not self.cache["champions"]["data"]:
            self._fetch_champions()
        with self._lock:
            stats = dict((self.cache.get("meta_stats") or {}).get("data") or {})
            names = dict(self.cache["champions"]["data"])
        cands = sorted(((v.get(op) or {}).get("play") or 0, int(k)) for k, v in stats.items() if (v.get(op) or {}).get("play"))
        cands = [cid for _p, cid in reversed(cands)][:top]
        if not cands:
            return {"ok": False, "msg": "Ainda carregando o meta da rota. Tente de novo em instantes."}
        if self._compare_client is None:
            self._compare_client = Client(endpoint=self.client.endpoint)
        cl = self._compare_client
        want = {"top": "TOP", "jungle": "JUNGLE", "mid": "MID", "adc": "ADC", "support": "SUPPORT"}[op]

        def one(cid, tier):
            info = names.get(str(cid))
            if not info:
                return None
            try:
                d = cl.call("lol_get_champion_analysis", {
                    "game_mode": "ranked", "champion": opgg_name(info["name"]), "position": op, "tier": tier,
                    "desired_output_fields": ["data.summary.positions[].name",
                                              "data.summary.positions[].roles[].stats.{play,win}"]})
            except OPGGError:
                return None
            for p in (((d.get("data") or {}).get("summary") or {}).get("positions") or []):
                if str(p.get("name") or "").upper() == want:
                    play = sum((r.get("stats") or {}).get("play") or 0 for r in p.get("roles") or [])
                    win = sum((r.get("stats") or {}).get("win") or 0 for r in p.get("roles") or [])
                    if play:
                        return {"id": cid, "wr": win / play, "play": play}
            return None
        from concurrent.futures import ThreadPoolExecutor
        jobs = [(cid, t) for t, _l in self.TIER_GROUPS for cid in cands]
        with ThreadPoolExecutor(max_workers=4) as ex:
            res = list(ex.map(lambda a: (a[1], one(*a)), jobs))
        tiers = []
        for t, label in self.TIER_GROUPS:
            rows = [r for tt, r in res if tt == t and r]
            if rows:
                tiers.append({"tier": t, "label": label, "rows": rows})
        out = {"ok": len(tiers) >= 2, "tiers": tiers} if len(tiers) >= 2 else {"ok": False, "msg": "O OP.GG não respondeu agora. Tente de novo em instantes."}
        if out["ok"]:
            self._compare_cache[key] = (time.time(), out)
        return out

    def skill_combos(self, cid, pos=None):
        """Combos de habilidades do OP.GG (nome e vídeo) para o campeão."""
        key = ("combos", cid)
        hit = self._compare_cache.get(key)
        if hit and time.time() - hit[0] < 24 * 3600:
            return hit[1]
        if not self.cache["champions"]["data"]:
            self._fetch_champions()
        info = self.cache["champions"]["data"].get(str(cid))
        if not info:
            return []
        if self._compare_client is None:
            self._compare_client = Client(endpoint=self.client.endpoint)
        args = {"game_mode": "ranked", "champion": opgg_name(info["name"]), "desired_output_fields": ["data.skill_combos"]}
        if pos in POS_OPGG:
            args["position"] = POS_OPGG[pos]
        d = self._compare_client.call("lol_get_champion_analysis", args)
        rows = [{"name": c.get("name"), "video": c.get("video_url")} for c in ((d.get("data") or {}).get("skill_combos") or [])
                if c.get("name")]
        self._compare_cache[key] = (time.time(), rows)
        return rows

    def tft_recent(self, puuid, region):
        """Últimas partidas de TFT de um jogador (OP.GG). Lista de partidas no formato do Riot."""
        if self._compare_client is None:
            self._compare_client = Client(endpoint=self.client.endpoint)
        reg = re.sub(r"\d+$", "", str(region or "br").lower()) or "br"
        d = self._compare_client.call("tft_get_play_style", {"region": reg, "puuid": puuid})
        items = (d.get("items") or {}).get("data") if isinstance(d, dict) else None
        return items or []

    def recent_of(self, riot_id, region, limit=20):
        """Últimas partidas de outra conta (todas as filas): [{"id","play","win"}] por campeão."""
        name, tag = riot_id.rsplit("#", 1)
        if self._compare_client is None:
            self._compare_client = Client(endpoint=self.client.endpoint)
        d = self._compare_client.call("lol_list_summoner_matches", {
            "game_name": name.strip(), "tag_line": tag.strip(), "region": REGION_OPGG.get(region, "BR"), "limit": limit,
            "desired_output_fields": ["data.game_history[].{id,game_type}",
                                      "data.game_history[].participants[].{champion_id}",
                                      "data.game_history[].participants[].stats.result"]})
        by = {}
        for g in ((d.get("data") or {}).get("game_history") or []):
            gtype = str(g.get("game_type") or "").upper()
            parts = g.get("participants") or []
            me = parts[0] if parts else {}
            if any(x in gtype for x in SKIP_GAME_TYPES) or me.get("champion_id") is None:
                continue
            r = by.setdefault(int(me["champion_id"]), [0, 0])
            r[0] += 1
            r[1] += 1 if str((me.get("stats") or {}).get("result", "")).upper() == "WIN" else 0
        return [{"id": k, "play": v[0], "win": v[1]} for k, v in sorted(by.items(), key=lambda kv: -kv[1][0])]

    def my_record_vs(self, cid, pos, enemy_id, riot_key=None):
        g = w = 0
        for game in self.my_games(riot_key):
            if game["champ"] == cid and game["pos"] == pos and game.get("opp") == enemy_id:
                g += 1
                w += 1 if game["win"] else 0
        return g, w

    def insights(self, cid, pos, riot_key=None):
        """Seus confrontos registrados e os melhores/piores matchups do OP.GG para um campeão."""
        mine = {}
        for game in self.my_games(riot_key):
            if game["champ"] == cid and game["pos"] == pos and game.get("opp") is not None:
                r = mine.setdefault(game["opp"], [0, 0])
                r[0] += 1
                r[1] += 1 if game["win"] else 0
        with self._lock:
            entry = self.cache["matchups"].get(f"{cid}:{pos}") or {}
        rows = [(int(e), p, w) for e, (p, w) in (entry.get("vs") or {}).items() if p >= 200]
        rows.sort(key=lambda r: r[2] / r[1], reverse=True)
        return {
            "mine": sorted(([e, g, w] for e, (g, w) in mine.items()), key=lambda r: -r[1]),
            "best": [[e, p, w] for e, p, w in rows[:min(5, len(rows) // 2)]],
            "worst": [[e, p, w] for e, p, w in rows[::-1][:min(5, len(rows) // 2)]],
            "base": entry.get("win_rate"),
        }

    # ---- comparar dois campeões ---------------------------------------------
    @staticmethod
    def _skill_priority(order):
        """Ordem de maximizar as habilidades a partir da sequência mais usada."""
        counts, done = {}, []
        for k in order or []:
            if k not in ("Q", "W", "E"):
                continue
            counts[k] = counts.get(k, 0) + 1
            if counts[k] == 5:
                done.append(k)
        rest = [k for k in ("Q", "W", "E") if k not in done]
        rest.sort(key=lambda k: -counts.get(k, 0))
        return done + rest

    @staticmethod
    def _page(b):
        """Uma página de runas completa (ids e nomes)."""
        return {
            "keystone": {"id": ((b.get("primary_rune_ids") or [None])[0] if len(b.get("primary_rune_ids") or []) >= 4
                                else b.get("id")), "name": (b.get("primary_rune_names") or [None])[0]},
            "primary": {"id": b.get("primary_page_id"), "name": b.get("primary_page_name")},
            "secondary": {"id": b.get("secondary_page_id"), "name": b.get("secondary_page_name")},
            "primary_runes": [{"id": i, "name": n} for i, n in zip((b.get("primary_rune_ids") or [])[1:],
                                                                   (b.get("primary_rune_names") or [])[1:])],
            "secondary_runes": [{"id": i, "name": n} for i, n in zip(b.get("secondary_rune_ids") or [],
                                                                     b.get("secondary_rune_names") or [])],
            "shards": [i for i in (b.get("stat_mod_ids") or []) if isinstance(i, int)],
            "play": b.get("play") or 0, "win": b.get("win") or 0,
        }

    @staticmethod
    def _best_by_winrate(rows, key_play="play", key_win="win"):
        """A opção com melhor taxa de vitória entre as que têm amostra razoável."""
        rows = [r for r in rows if (r.get(key_play) or 0) > 0]
        if not rows:
            return None
        top = max(r[key_play] for r in rows)
        ok = [r for r in rows if r[key_play] >= max(50, 0.25 * top)] or rows
        return max(ok, key=lambda r: (r[key_win] + 5) / (r[key_play] + 10))

    def _side(self, guide, pos, opp_id):
        data = guide.get("data") or {}
        stats = {}
        for p in ((data.get("summary") or {}).get("positions") or []):
            if str(p.get("name", "")).lower() == POS_OPGG[pos]:
                st = p.get("stats") or {}
                tier = st.get("tier_data") or {}
                stats = {"play": st.get("play"), "win_rate": st.get("win_rate"), "pick_rate": st.get("pick_rate"),
                         "ban_rate": st.get("ban_rate"), "kda": st.get("kda"), "role_rate": st.get("role_rate"),
                         "tier": tier.get("tier"), "rank": tier.get("rank")}
        vs = next((c for c in data.get("counters") or [] if c.get("champion_id") == opp_id), None)
        first = lambda key: (_L(data.get(key)) or [None])[0]
        items = lambda e: [{"id": i, "name": n} for i, n in zip(e.get("ids") or [], e.get("ids_names") or [])] if e else []
        rune = first("runes") or {}
        core_build = first("core_items")
        spells = first("summoner_spells")
        skills = first("skills") or {}
        pages = [self._page(b) for b in _L(data.get("runes"))]
        best_page = self._best_by_winrate(pages)
        total_pages = sum(p["play"] for p in pages) or 1
        if best_page:
            best_page = {**best_page, "share": best_page["play"] / total_pages,
                         "most_used": best_page["play"] == max(p["play"] for p in pages)}
        spells_all = [{"ids": e.get("ids") or [], "names": e.get("ids_names") or [], "play": e.get("play") or 0,
                       "win": e.get("win") or 0} for e in _L(data.get("summoner_spells"))]
        best_spells = self._best_by_winrate(spells_all)
        cores = [{"items": items(e), "play": e.get("play") or 0, "win": e.get("win") or 0} for e in _L(data.get("core_items"))[:6]]
        return {
            "rune_page": best_page,
            "rune_pages": pages[:5],
            "spells_best": best_spells,
            "spells_list": spells_all[:4],
            "core_list": cores[:3],
            "stats": stats,
            "vs": {"play": vs.get("play", 0), "win": vs.get("win", 0)} if vs else None,
            "game_lengths": [{"min": g.get("game_length"), "rate": g.get("rate")} for g in data.get("game_lengths") or []],
            "style": data.get("recommended_play_style"),
            "tip": data.get("opponent_champion_tip"),
            "starter": items(first("starter_items")),
            "boots": items(first("boots")),
            "core": items(core_build),
            "core_stats": {"play": core_build.get("play"), "win": core_build.get("win")} if core_build else None,
            "runes": {"keystone": (rune.get("primary_rune_names") or [None])[0],
                      "primary": rune.get("primary_page_name"), "secondary": rune.get("secondary_page_name"),
                      "primary_runes": rune.get("primary_rune_names") or [],
                      "secondary_runes": rune.get("secondary_rune_names") or []} if rune else None,
            "spells": spells.get("ids_names") if spells else [],
            "skills": self._skill_priority(skills.get("order")),
        }

    def compare(self, a, b, pos):
        """Confronto direto entre dois campeões na mesma rota (dados globais do OP.GG)."""
        if pos not in POS_OPGG:
            raise OPGGError("Escolha uma posição.")
        key = f"{a}:{b}:{pos}"
        hit = self._compare_cache.get(key)
        if hit and time.time() - hit[0] < 6 * 3600:
            return hit[1]
        if self._compare_client is None:
            self._compare_client = Client(endpoint=self.client.endpoint)
        cl = self._compare_client
        if not self.cache["champions"]["data"]:
            d = cl.call("lol_list_champions", {"lang": "en_US", "desired_output_fields": ["data.champions[].{champion_id,key,name}"]})
            champs = {str(int(c["champion_id"])): {"name": c.get("name"), "key": c.get("key")}
                      for c in ((d.get("data") or {}).get("champions") or []) if c.get("champion_id") is not None}
            with self._lock:
                self.cache["champions"] = {"t": time.time(), "data": champs}
        info = self.cache["champions"]["data"]
        if str(a) not in info or str(b) not in info:
            raise OPGGError("Campeão desconhecido para o OP.GG.")
        na, nb = opgg_name(info[str(a)]["name"]), opgg_name(info[str(b)]["name"])
        guides = {}
        for me, opp, name in ((na, nb, a), (nb, na, b)):
            try:
                guides[name] = cl.call("lol_get_lane_matchup_guide", {
                    "position": POS_OPGG[pos], "my_champion": me, "opponent_champion": opp, "lang": "pt_BR"})
            except OPGGError as e:
                if str(e) == FRIENDLY["invalid position or champion specified"]:
                    raise OPGGError(f"no_data:{name}")
                raise
        ga, gb = guides[a], guides[b]
        result = {
            "a": self._side(ga, pos, b), "b": self._side(gb, pos, a),
            "lane_adv": (ga.get("data") or {}).get("lane_advantage_champion"),
            "solo_adv": (ga.get("data") or {}).get("lane_solo_kill_advantage_champion"),
        }
        # aproveita para atualizar os matchups guardados
        for cid, g in ((a, ga), (b, gb)):
            vs = {str(int(c["champion_id"])): [int(c["play"]), int(c.get("win") or 0)]
                  for c in ((g.get("data") or {}).get("counters") or []) if c.get("champion_id") is not None and c.get("play")}
            side = result["a"] if cid == a else result["b"]
            if vs:
                with self._lock:
                    self.cache["matchups"][f"{cid}:{pos}"] = {"t": time.time(), "play": side["stats"].get("play") or 0,
                                                              "win_rate": side["stats"].get("win_rate") or 0.5, "vs": vs}
        self._compare_cache[key] = (time.time(), result)
        return result

    def _guide(self, a, b, pos):
        """Guia de matchup a contra b (cache de 12 h em memória)."""
        key = ("g", a, b, pos)
        hit = self._compare_cache.get(key)
        if hit and time.time() - hit[0] < 12 * 3600:
            return hit[1]
        if self._compare_client is None:
            self._compare_client = Client(endpoint=self.client.endpoint)
        info = self.cache["champions"]["data"]
        if str(a) not in info or str(b) not in info:
            raise OPGGError("Campeão desconhecido para o OP.GG.")
        try:
            g = self._compare_client.call("lol_get_lane_matchup_guide", {
                "position": POS_OPGG[pos], "my_champion": opgg_name(info[str(a)]["name"]),
                "opponent_champion": opgg_name(info[str(b)]["name"]), "lang": "pt_BR"})
        except OPGGError as e:
            if str(e) == FRIENDLY["invalid position or champion specified"]:
                raise OPGGError(f"no_data:{a}")
            raise
        self._compare_cache[key] = (time.time(), g)
        return g

    def _analysis(self, cid, pos):
        """Análise geral do campeão na rota (build, runas, feitiços, habilidades). Cache de 6 h em memória."""
        key = ("a", cid, pos)
        hit = self._compare_cache.get(key)
        if hit and time.time() - hit[0] < 6 * 3600:
            return hit[1]
        if self._compare_client is None:
            self._compare_client = Client(endpoint=self.client.endpoint)
        info = self.cache["champions"]["data"]
        if str(cid) not in info:
            raise OPGGError("Campeão desconhecido para o OP.GG.")
        try:
            g = self._compare_client.call("lol_get_champion_analysis", {
                "champion": opgg_name(info[str(cid)]["name"]), "position": POS_OPGG[pos],
                "game_mode": "ranked", "lang": "pt_BR"})
        except OPGGError as e:
            if str(e) == FRIENDLY["invalid position or champion specified"]:
                raise OPGGError(f"no_data:{cid}")
            raise
        d = g.get("data") or {}
        if not (d.get("runes") or d.get("core_items")):
            raise OPGGError(f"no_data:{cid}")  # rota em que quase ninguém joga com ele
        self._compare_cache[key] = (time.time(), g)
        return g

    def _ensure_champions(self):
        if self.cache["champions"]["data"]:
            return
        if self._compare_client is None:
            self._compare_client = Client(endpoint=self.client.endpoint)
        d = self._compare_client.call("lol_list_champions", {"lang": "en_US", "desired_output_fields": ["data.champions[].{champion_id,key,name}"]})
        champs = {str(int(c["champion_id"])): {"name": c.get("name"), "key": c.get("key")}
                  for c in ((d.get("data") or {}).get("champions") or []) if c.get("champion_id") is not None}
        with self._lock:
            self.cache["champions"] = {"t": time.time(), "data": champs}

    def matchup_detail(self, a, b, pos):
        """Runas, feitiços e itens de a contra b na rota."""
        self._ensure_champions()
        return self._side(self._guide(a, b, pos), pos, b)

    def champion_page(self, cid, pos):
        """Página do campeão na rota: estatísticas, runas, feitiços, habilidades, itens e counters (OP.GG)."""
        self._ensure_champions()
        guide = self._analysis(cid, pos)
        data = guide.get("data") or {}
        side = self._side(guide, pos, None)
        lst = lambda key, n: [{"items": [{"id": i, "name": nm} for i, nm in zip(e.get("ids") or [], e.get("ids_names") or [])],
                               "play": e.get("play") or 0, "win": e.get("win") or 0} for e in _L(data.get(key))[:n]]
        skills = (_L(data.get("skills")) or [{}])[0]
        positions = []
        for p in ((data.get("summary") or {}).get("positions") or []):
            name = str(p.get("name", "")).lower()
            prog = next((k for k, v in POS_OPGG.items() if v == name), None)
            if prog:
                positions.append({"pos": prog, "role_rate": (p.get("stats") or {}).get("role_rate") or 0})
        rows, seen = [], set()
        # listas próprias do OP.GG (com a taxa de vitória do SEU campeão no confronto) vêm primeiro
        for c in _L(data.get("strong_counters")) + _L(data.get("weak_counters")):
            cid_, play = c.get("champion_id"), c.get("play") or 0
            if cid_ is None or not play or int(cid_) in seen:
                continue
            wr = c.get("my_win_rate")
            wr = (wr / 100 if wr and wr > 1 else wr) if wr is not None else (c.get("win") or 0) / play
            rows.append((int(cid_), wr, play)); seen.add(int(cid_))
        pos_entry = next((p for p in ((data.get("summary") or {}).get("positions") or [])
                          if str(p.get("name", "")).lower() == POS_OPGG[pos]), {}) or {}
        for c in pos_entry.get("counters") or data.get("counters") or []:
            play, win = c.get("play") or 0, c.get("win") or 0
            if c.get("champion_id") is not None and play and int(c["champion_id"]) not in seen:
                rows.append((int(c["champion_id"]), win / play, play)); seen.add(int(c["champion_id"]))
        # guia contra o adversário mais comum: todos os confrontos da rota e mais páginas de runas
        extra_pages, extra_spells = [], []
        common = sorted(rows, key=lambda r: -r[2])
        if common:
            try:
                g = self._guide(cid, common[0][0], pos)
                gd = g.get("data") or {}
                full = [(int(c["champion_id"]), (c.get("win") or 0) / c["play"], c["play"])
                        for c in gd.get("counters") or [] if c.get("champion_id") is not None and c.get("play")]
                if len(full) > len(rows):
                    rows = full
                extra_pages = [self._page(b) for b in _L(gd.get("runes"))]
                extra_spells = [{"ids": e.get("ids") or [], "names": e.get("ids_names") or [], "play": e.get("play") or 0,
                                 "win": e.get("win") or 0} for e in _L(gd.get("summoner_spells"))]
            except (OPGGError, OSError, ValueError, KeyError):
                pass
        rows = counter_floor(rows)
        adj = lambda r: (r[1] * r[2] + 0.5 * 200) / (r[2] + 200)
        pages = list(side.get("rune_pages") or [])
        for p in extra_pages:  # junta as páginas do guia sem repetir
            sig = (p["keystone"].get("id"), tuple(r["id"] for r in p["primary_runes"]), tuple(r["id"] for r in p["secondary_runes"]))
            if all(sig != (q["keystone"].get("id"), tuple(r["id"] for r in q["primary_runes"]), tuple(r["id"] for r in q["secondary_runes"])) for q in pages):
                pages.append(p)
        spells = list(side.get("spells_list") or [])
        for s in extra_spells:
            if sorted(s["ids"]) not in [sorted(x["ids"]) for x in spells]:
                spells.append(s)
        side = {**side, "rune_pages": pages[:5], "spells_list": spells[:4]}
        return {**side,
                "positions": positions,
                "starter_list": lst("starter_items", 2), "boots_list": lst("boots", 3),
                "core_list": lst("core_items", 4), "last_list": lst("last_items", 8),
                "fourth_list": lst("fourth_items", 3), "fifth_list": lst("fifth_items", 3), "sixth_list": lst("sixth_items", 3),
                "skill_order": [k for k in (skills.get("order") or []) if k in ("Q", "W", "E", "R")][:18],
                "skill_stats": {"play": skills.get("play"), "win": skills.get("win")},
                "strong": [(c, round(w * 100, 1), p) for c, w, p in sorted(rows, key=lambda r: -adj(r))[:6] if w > 0.5],
                "weak": [(c, round(w * 100, 1), p) for c, w, p in sorted(rows, key=adj)[:6] if w < 0.5]}

    def playstyles(self, cid, pos, n=6):
        """
        Formas de jogar o campeão na rota, juntando os confrontos mais comuns:
        cada estilo = runa principal + árvore secundária, com vitória, uso e a página mais usada.
        """
        self._ensure_champions()
        key = ("styles", cid, pos)
        hit = self._compare_cache.get(key)
        if hit and time.time() - hit[0] < 12 * 3600:
            return hit[1]
        entry = self.cache["matchups"].get(f"{cid}:{pos}")
        if not entry or entry.get("missing"):
            self._fetch_matchups(cid, pos)
            entry = self.cache["matchups"].get(f"{cid}:{pos}")
        if not entry or entry.get("missing") or not entry.get("vs"):
            raise OPGGError(f"no_data:{cid}")
        opps = [int(e) for e, _ in sorted(entry["vs"].items(), key=lambda kv: -kv[1][0])[:n]]
        groups, spells, cores, total, used = {}, {}, {}, 0, []
        for opp in opps:
            try:
                data = self._guide(cid, opp, pos).get("data") or {}
            except OPGGError:
                continue
            used.append(opp)
            for b in data.get("runes") or []:
                p = self._page(b)
                gkey = (p["keystone"]["id"], p["secondary"]["id"])
                g = groups.setdefault(gkey, {"play": 0, "win": 0, "pages": {}})
                g["play"] += p["play"]
                g["win"] += p["win"]
                sig = tuple(r["id"] for r in p["primary_runes"] + p["secondary_runes"]) + tuple(p["shards"])
                pg = g["pages"].setdefault(sig, {**p, "play": 0, "win": 0})
                pg["play"] += p["play"]
                pg["win"] += p["win"]
                total += p["play"]
            for e in data.get("summoner_spells") or []:
                k = tuple(e.get("ids") or [])
                r = spells.setdefault(k, {"ids": e.get("ids") or [], "names": e.get("ids_names") or [], "play": 0, "win": 0})
                r["play"] += e.get("play") or 0
                r["win"] += e.get("win") or 0
            for e in data.get("core_items") or []:
                k = tuple(e.get("ids") or [])
                r = cores.setdefault(k, {"items": [{"id": i, "name": nm} for i, nm in zip(e.get("ids") or [], e.get("ids_names") or [])],
                                         "play": 0, "win": 0})
                r["play"] += e.get("play") or 0
                r["win"] += e.get("win") or 0
        if not total:
            raise OPGGError(f"no_data:{cid}")
        styles = []
        for (ks, sec), g in sorted(groups.items(), key=lambda kv: -kv[1]["play"]):
            share = g["play"] / total
            if share < 0.02 and len(styles) >= 3:
                continue
            page = max(g["pages"].values(), key=lambda p: p["play"])
            styles.append({"play": g["play"], "win": g["win"], "share": share, "page": page})
        result = {
            "styles": styles[:6],
            "spells": sorted(spells.values(), key=lambda r: -r["play"])[:4],
            "core": sorted(cores.values(), key=lambda r: -r["play"])[:4],
            "games": total,
            "opponents": used,
        }
        self._compare_cache[key] = (time.time(), result)
        return result

    # ---- leitura ------------------------------------------------------------
    def status(self):
        with self._lock:
            mu = {k: v for k, v in self.cache["matchups"].items() if not v.get("missing")}
            champs = self.cache["champions"]["data"]
            missing = []
            for k, v in self.cache["matchups"].items():
                if v.get("missing"):
                    cid, pos = k.split(":")
                    missing.append({"champ": (champs.get(cid) or {}).get("name", cid), "pos": pos})
            prof = self.cache["profile"]
            times = [v.get("t", 0) for v in mu.values() if v.get("t")]
            return {
                "loading": self.loading or bool(self._tasks),
                "pending": len(self._tasks),
                "error": self.error,
                "matchups": len(mu),
                "missing": missing,
                "updated": max(times) if times else 0,
                "profile": {"name": prof.get("name", ""), "champions": len(prof.get("data", {})),
                            "updated": prof.get("t", 0)} if prof.get("t") else None,
                "history": {"games": len([v for v in self.cache["games"].get("items", {}).values() if not v.get("skip")]),
                            "updated": self.cache["games"].get("t", 0)},
            }

    def ban_suggestions(self, pool, pos, excluded, names, limit=3):
        """
        Campeões que mais atrapalham a sua lista na rota.
        pool: [(id, conforto)]. Devolve [(id, ameaça, [(seu_campeão, taxa)])].
        """
        threat, detail, plays = {}, {}, {}
        weight_total = 0.0
        with self._lock:
            entries = {cid: self.cache["matchups"].get(f"{cid}:{pos}") for cid, _ in pool}
        for cid, comfort in pool:
            entry = entries.get(cid)
            if not entry or entry.get("missing") or not entry.get("vs"):
                continue
            wgt = 0.5 + comfort / 5
            weight_total += wgt
            base = entry["win_rate"]
            for e, (p, w) in entry["vs"].items():
                e = int(e)
                if p < 300 or e in excluded:
                    continue
                wr = (w + base * K_MATCHUP) / (p + K_MATCHUP)
                threat[e] = threat.get(e, 0.0) + wgt * (base - wr) * 100
                plays[e] = plays.get(e, 0) + p
                if wr < base - 0.01:
                    detail.setdefault(e, []).append((cid, w / p))
        if not threat:
            return []
        top_play = max(plays.values())
        scored = []
        for e, t in threat.items():
            if t <= 0:
                continue
            popularity = 0.5 + 0.5 * (plays[e] / top_play)
            scored.append((e, t / max(weight_total, 1) * popularity, sorted(detail.get(e, []), key=lambda r: r[1])))
        scored.sort(key=lambda r: -r[1])
        return scored[:limit]

    # ---- ARAM / ARAM: Caos ---------------------------------------------------
    def lane_counters(self, opp_id, pos, exclude=(), n=6, min_games=120):
        """Campeões que mais vencem o oponente de rota (dados globais do OP.GG).
        Devolve (lista, carregando): [(campeão_id, taxa_de_vitória_contra, jogos)]."""
        key = f"{opp_id}:{pos}"
        entry = self.cache["matchups"].get(key)
        if entry is None or not self._fresh(entry, TTL_MATCHUPS):
            self.want({pos: [opp_id]}, urgent=True)
            if entry is None:
                return [], True
        vs = entry.get("vs") or {}
        total = sum(p for p, _w in vs.values()) or 1
        floor = max(min_games, int(total * 0.004))
        rows = []
        for cid, (play, win) in vs.items():
            cid = int(cid)
            if cid in exclude or play < floor or win / play > 0.5:  # só quem vence o oponente
                continue
            rows.append((cid, 1 - win / play, play))
        # taxa ajustada pelo número de jogos, para poucas partidas não dominarem a lista
        rows.sort(key=lambda r: -((r[1] * r[2] + 0.5 * 200) / (r[2] + 200)))
        return rows[:n], False

    def want_aram(self, champ_ids):
        with self._lock:
            for cid in champ_ids:
                if cid is None:
                    continue
                if not self._fresh(self.cache["aram"].get(str(cid)), TTL_MATCHUPS) and ("aram", int(cid)) not in self._tasks:
                    # prioridade: a seleção de campeões está acontecendo agora
                    pos = 1 if (self._worker and self._worker.is_alive() and self._tasks) else 0
                    self._tasks.insert(pos, ("aram", int(cid)))
            if self._tasks and not (self._worker and self._worker.is_alive()):
                self._worker = threading.Thread(target=self._run, daemon=True)
                self._worker.start()

    def _aram_call(self, client, cid):
        if not self.cache["champions"]["data"]:
            self._fetch_champions()
        info = self.cache["champions"]["data"].get(str(cid))
        if not info:
            raise OPGGError(f"no_data:{cid}")
        try:
            return client.call("lol_get_champion_analysis", {
                "game_mode": "aram", "champion": opgg_name(info["name"]), "position": "mid", "lang": "pt_BR",
                "desired_output_fields": [
                    "data.summary.average_stats.{play,win_rate,pick_rate,tier,rank}",
                    "data.runes.{id,primary_page_id,primary_page_name,primary_rune_ids[],primary_rune_names[],"
                    "secondary_page_id,secondary_page_name,secondary_rune_ids[],secondary_rune_names[],stat_mod_ids[],play,win}",
                    "data.summoner_spells.{ids[],ids_names[],play,win}",
                    "data.core_items.{ids[],ids_names[],play,win}",
                    "data.starter_items.{ids[],ids_names[],play,win}",
                    "data.boots.{ids[],ids_names[],play,win}",
                    "data.last_items[].{ids[],ids_names[],play,win}",
                    "data.fourth_items[].{ids[],ids_names[],play,win}",
                    "data.fifth_items[].{ids[],ids_names[],play,win}",
                    "data.sixth_items[].{ids[],ids_names[],play,win}",
                    "data.skills.{order[],play,win}"]})
        except OPGGError as e:
            if str(e) == FRIENDLY["invalid position or champion specified"]:
                raise OPGGError(f"no_data:{cid}")
            raise

    def _fetch_aram(self, cid):
        try:
            d = self._aram_call(self.client, cid)
        except OPGGError as e:
            if str(e).startswith("no_data:"):
                with self._lock:
                    self.cache["aram"][str(cid)] = {"t": time.time(), "missing": True}
                return
            raise
        data = d.get("data") or {}
        st = (data.get("summary") or {}).get("average_stats") or {}
        items = lambda e: [{"id": i, "name": n} for i, n in zip((e or {}).get("ids") or [], (e or {}).get("ids_names") or [])]
        rune = data.get("runes") or {}
        spells = data.get("summoner_spells") or {}
        with self._lock:
            self.cache["aram"][str(cid)] = {
                "t": time.time(), "play": st.get("play") or 0, "win_rate": st.get("win_rate") or 0.5,
                "tier": st.get("tier"), "rank": st.get("rank"),
                "rune_page": self._page(rune) if rune.get("id") else None,
                "spells": {"ids": spells.get("ids") or [], "names": spells.get("ids_names") or [],
                           "play": spells.get("play") or 0, "win": spells.get("win") or 0} if spells else None,
                "core": {"items": items(data.get("core_items")), "play": (data.get("core_items") or {}).get("play") or 0,
                         "win": (data.get("core_items") or {}).get("win") or 0} if data.get("core_items") else None,
                "starter": items(data.get("starter_items")), "boots": items(data.get("boots")),
                "options": {k: [{"items": items(e), "play": e.get("play") or 0, "win": e.get("win") or 0} for e in _L(data.get(k))[:3]]
                            for k in ("last_items", "fourth_items", "fifth_items", "sixth_items")},
                "skills": self._skill_priority(((_L(data.get("skills")) or [{}])[0]).get("order")),
            }

    def aram_entry(self, cid):
        with self._lock:
            return self.cache["aram"].get(str(cid))

    def aram_augments(self, cid):
        """Melhores aprimoramentos de ARAM (usados no ARAM: Caos) para o campeão."""
        key = ("aug", cid)
        hit = self._compare_cache.get(key)
        if hit and time.time() - hit[0] < 12 * 3600:
            return hit[1]
        if self._compare_client is None:
            self._compare_client = Client(endpoint=self.client.endpoint)
        d = self._compare_client.call("lol_list_aram_augments", {
            "champion_id": int(cid), "lang": "pt_BR",
            "desired_output_fields": ["data.augments[].{id,name,desc,tier,performance,popular}"]})
        rows = [a for a in ((d.get("data") or {}).get("augments") or [])
                if str(a.get("name") or "").strip() and 0 < (a.get("performance") or 0) <= 100]
        # só pela popularidade (os mais escolhidos com o campeão): a política da Riot não permite
        # mostrar nem ordenar por taxa de vitória ou nota de desempenho de aprimoramentos
        solid, rest = sorted(rows, key=lambda a: -(a.get("popular") or 0)), []
        def clean(t):
            t = re.sub(r"<font[^>]*>\s*\?\s*</font>", "[valor]", str(t or ""))
            t = re.sub(r"<br\s*/?>", " ", t)
            t = re.sub(r"<[^>]+>", "", t)
            t = re.sub(r"(?<=\s)\?(?=\s)", "[valor]", t)
            return re.sub(r"\s+", " ", t).strip()
        result = [{"id": a.get("id"), "name": a.get("name"), "desc": clean(a.get("desc")),
                   "tier": a.get("tier"), "performance": None,
                   "popular": round((a.get("popular") or 0) * 100), "rank": i + 1} for i, a in enumerate(solid + rest)]
        self._compare_cache[key] = (time.time(), result)
        return result

    # ---- Arena (MetaBot.GG) ---------------------------------------------------
    METABOT = "https://metabot.gg/api/mcp"

    def arena_meta(self):
        return self.mode_meta("arena")

    EMPTY_MODE_META = {"rows": [], "url": None, "patch": None}

    def mode_meta_nowait(self, mode):
        """Como mode_meta, mas nunca espera a rede: devolve o que já tem e busca em segundo plano.
        Uma falha fica guardada por 10 minutos para não tentar de novo a cada segundo."""
        hit = self._compare_cache.get((mode,))
        if hit and time.time() - hit[0] < 6 * 3600:
            return hit[1]
        fails = self.__dict__.setdefault("_mode_fail", {})
        busy = self.__dict__.setdefault("_mode_busy", set())
        if mode not in busy and time.time() - fails.get(mode, 0) > 600:
            busy.add(mode)

            def run():
                try:
                    self.mode_meta(mode)
                    self.rev += 1
                    if self.on_update:
                        self.on_update()
                except Exception:
                    fails[mode] = time.time()
                    core.log_swallowed()
                finally:
                    busy.discard(mode)
            threading.Thread(target=run, daemon=True).start()
        return hit[1] if hit else dict(self.EMPTY_MODE_META)

    ARAM_TIER = {1: "S+", 2: "S", 3: "A", 4: "B", 5: "C"}

    def aram_tiers_state(self):
        """Ranking completo do ARAM pelo OP.GG: {"rows", "t", "running", "done", "total"}."""
        st = getattr(self, "_aram_tiers", None)
        if st is None:
            saved = self.cache.get("aram_tiers") or {}
            st = self._aram_tiers = {"rows": saved.get("rows") or [], "t": saved.get("t", 0),
                                     "running": False, "done": 0, "total": 0}
        if not st["running"] and time.time() - st["t"] > 12 * 3600:
            st["running"], st["done"] = True, 0
            threading.Thread(target=self._build_aram_tiers, daemon=True).start()
        return {k: st[k] for k in ("rows", "t", "running", "done", "total")}

    def _build_aram_tiers(self):
        st = self._aram_tiers
        try:
            if not self.cache["champions"]["data"]:
                self._fetch_champions()
            champs = list(self.cache["champions"]["data"].items())
            st["total"] = len(champs)
            rows, lock = [], threading.Lock()
            todo = list(champs)

            def worker():
                cl = Client(endpoint=self.client.endpoint)
                while True:
                    with lock:
                        if not todo:
                            return
                        cid, info = todo.pop(0)
                    try:
                        d = cl.call("lol_get_champion_analysis", {
                            "game_mode": "aram", "champion": opgg_name(info["name"]), "position": "mid", "lang": "pt_BR",
                            "desired_output_fields": ["data.summary.average_stats.{play,win_rate,pick_rate,tier,rank}"]})
                        s = ((d.get("data") or {}).get("summary") or {}).get("average_stats") or {}
                        if s.get("tier") and s.get("play"):
                            with lock:
                                rows.append({"id": int(cid), "name": info["name"], "tier_n": int(s["tier"]),
                                             "rank": s.get("rank") or 999, "win_rate": s.get("win_rate"),
                                             "pick_rate": s.get("pick_rate"), "play": s.get("play")})
                    except Exception:
                        core.log_swallowed()
                    with lock:
                        st["done"] += 1

            ths = [threading.Thread(target=worker, daemon=True) for _ in range(6)]
            for t in ths:
                t.start()
            for t in ths:
                t.join()
            if len(rows) >= 20:
                rows.sort(key=lambda r: (r["tier_n"], r["rank"]))
                st["rows"], st["t"] = rows, time.time()
                with self._lock:
                    self.cache["aram_tiers"] = {"t": st["t"], "rows": rows}
                    self._save()
            else:
                st["t"] = time.time() - 11 * 3600  # tenta de novo em 1 h
        finally:
            st["running"] = False

    def mode_meta(self, mode):
        """Ranking de campeões da Arena ou do ARAM agora (MetaBot.GG, que pede crédito com link)."""
        hit = self._compare_cache.get((mode,))
        if hit and time.time() - hit[0] < 6 * 3600:
            return hit[1]
        if getattr(self, "_metabot", None) is None:
            self._metabot = Client(endpoint=self.METABOT, send_client_app=False)
        sc = self._metabot.call("get_game_meta", {"game": "league", "mode": mode, "lang": "pt_BR"})
        def num(v):
            try:
                return float(str(v).replace("%", "").replace(",", ".")) / 100
            except ValueError:
                return None
        rows = []
        for e in sc.get("entries") or []:
            st = {x.get("label", "").lower(): x.get("value") for x in e.get("stats") or []}
            rows.append({"name": e.get("name"), "tier": e.get("tier"), "url": e.get("url"),
                         "win_rate": num(st.get("win rate") or st.get("taxa de vitória")),
                         "pick_rate": num(st.get("pick rate") or st.get("taxa de escolha"))})
        result = {"rows": rows, "patch": sc.get("patch"), "url": (sc.get("cta") or {}).get("url")
                  or f"https://metabot.gg/pt_BR/league/{mode}/tier-list"}
        self._compare_cache[(mode,)] = (time.time(), result)
        return result

    # ---- TFT ------------------------------------------------------------------
    def _tft_client(self):
        if self._compare_client is None:
            self._compare_client = Client(endpoint=self.client.endpoint)
        return self._compare_client

    TFT_META_TTL = 3 * 3600

    def _tft_meta_path(self):
        return os.path.join(core.data_dir(), "tft_meta.json")

    def tft_meta(self):
        """Comps do meta de TFT, com nomes de itens em português.
        Responde na hora com a última cópia (memória ou disco) e atualiza por trás a cada 3 h."""
        hit = self._compare_cache.get(("tft",))
        if hit is None:
            try:
                with open(self._tft_meta_path(), encoding="utf-8") as f:
                    disk = json.load(f)
                hit = (disk["t"], disk["data"])
                self._compare_cache[("tft",)] = hit
            except (OSError, ValueError, KeyError):
                hit = None
        if hit and time.time() - hit[0] < self.TFT_META_TTL:
            return hit[1]
        if hit:
            if not getattr(self, "_tft_meta_busy", False):
                self._tft_meta_busy = True

                def bg():
                    try:
                        self._fetch_tft_meta()
                    except Exception:
                        core.log_swallowed()
                    finally:
                        self._tft_meta_busy = False
                threading.Thread(target=bg, daemon=True).start()
            return hit[1]
        return self._fetch_tft_meta()

    def _fetch_tft_meta(self):
        cl = self._tft_client()
        decks = cl.call("tft_list_meta_decks", {})
        try:
            items = cl.call("tft_list_item_combinations", {"lang": "pt_BR"})
            rows = items.get("data") or []
            item_names = {i.get("apiName"): i.get("name") for i in rows}
            tft_set = items.get("set")
            components = {i["apiName"]: i.get("name") for i in rows if i.get("category") == "component" and i.get("apiName")}
            by_name = {n: k for k, n in components.items()}
            recipes = {}
            for i in rows:  # item pronto = dois componentes
                comp = [by_name.get(n) for n in (i.get("composition") or [])]
                if i.get("category") in ("core", "emblem") and len(comp) == 2 and all(comp):
                    recipes[i["apiName"]] = comp
        except OPGGError:
            item_names, tft_set, components, recipes = {}, None, {}, {}
        result = {"decks": decks.get("data") or [], "meta": decks.get("metadata") or {}, "items": item_names, "set": tft_set,
                  "components": components, "recipes": recipes}
        self._compare_cache[("tft",)] = (time.time(), result)
        try:
            core._write_json(self._tft_meta_path(), {"t": time.time(), "data": result})
        except OSError:
            pass
        return result

    def synergy_list(self, cid, my_pos, syn_pos):
        """Aliados que mais combinam com o campeão (OP.GG), de uma posição: [{id, tier, win_rate, play}]."""
        key = ("syn", cid, my_pos, syn_pos)
        hit = self._compare_cache.get(key)
        if hit and time.time() - hit[0] < 12 * 3600:
            return hit[1]
        if not self.cache["champions"]["data"]:
            self._fetch_champions()
        info = self.cache["champions"]["data"].get(str(cid))
        if not info:
            return []
        if self._compare_client is None:
            self._compare_client = Client(endpoint=self.client.endpoint)
        d = self._compare_client.call("lol_get_champion_synergies", {
            "champion": opgg_name(info["name"]), "my_position": POS_OPGG[my_pos], "synergy_position": POS_OPGG[syn_pos],
            "lang": "pt_BR", "desired_output_fields": [
                "data.synergies[].{synergy_champion_id,play,win,win_rate}", "data.synergies[].synergy_tier_data.{tier}"]})
        rows = []
        for r in _L((d.get("data") or {}).get("synergies")):
            sid = r.get("synergy_champion_id")
            if sid is None or not r.get("play"):
                continue
            rows.append({"id": int(sid), "play": int(r["play"]), "win_rate": r.get("win_rate"),
                         "tier": ((r.get("synergy_tier_data") or {}).get("tier"))})
        self._compare_cache[key] = (time.time(), rows)
        return rows

    def puuid_of(self, riot_id, region):
        """PUUID de uma conta pelo Riot ID (perfil do OP.GG)."""
        if "#" not in str(riot_id):
            return None
        name, tag = riot_id.rsplit("#", 1)
        if self._compare_client is None:
            self._compare_client = Client(endpoint=self.client.endpoint)
        d = self._compare_client.call("lol_get_summoner_profile", {
            "game_name": name.strip(), "tag_line": tag.strip(), "region": REGION_OPGG.get(region, "BR"),
            "desired_output_fields": ["data.summoner.{puuid}"]})
        return ((d.get("data") or {}).get("summoner") or {}).get("puuid")

    def profile_of(self, riot_id, region):
        """Campeões mais jogados de outra conta: [{"id","play","win"}] (não mexe no seu cache)."""
        name, tag = riot_id.rsplit("#", 1)
        if self._compare_client is None:
            self._compare_client = Client(endpoint=self.client.endpoint)
        d = self._compare_client.call("lol_get_summoner_profile", {
            "game_name": name.strip(), "tag_line": tag.strip(), "region": REGION_OPGG.get(region, "BR"),
            "desired_output_fields": ["data.summoner.ranked_most_champions.my_champion_stats[].{id,play,win,lose}"]})
        summ = (d.get("data") or {}).get("summoner") or {}
        return [{"id": int(s["id"]), "play": s.get("play") or 0, "win": s.get("win") or 0}
                for s in ((summ.get("ranked_most_champions") or {}).get("my_champion_stats") or []) if s.get("id") is not None]

    def tft_items(self):
        """Todos os itens do TFT com descrição, categoria e receita (cache de 12 h)."""
        hit = self._compare_cache.get(("tftitems",))
        if hit and time.time() - hit[0] < 12 * 3600:
            return hit[1]
        d = self._tft_client().call("tft_list_item_combinations", {"lang": "pt_BR"})
        rows = [{"key": i.get("apiName"), "name": i.get("name") or "", "cat": i.get("category") or "outros",
                 "desc": i.get("desc") or "", "comp": i.get("composition") or [], "unique": bool(i.get("unique")),
                 "traits": i.get("associatedTraits") or []} for i in d.get("data") or [] if i.get("apiName") and i.get("name")]
        result = {"set": d.get("set"), "items": rows}
        self._compare_cache[("tftitems",)] = (time.time(), result)
        return result

    def tft_augments(self):
        """Todos os aumentos do TFT (nome, descrição, nível e imagem), cache de 12 h."""
        hit = self._compare_cache.get(("tftaug",))
        if hit and time.time() - hit[0] < 12 * 3600:
            return hit[1]
        d = self._tft_client().call("tft_list_augments", {"lang": "pt_BR"})
        heads = d.get("headers") or []
        rows = [dict(zip(heads, r)) for r in d.get("rows") or []]
        self._compare_cache[("tftaug",)] = (time.time(), rows)
        return rows

    def tft_unit_items(self, unit):
        key = ("tftu", unit)
        hit = self._compare_cache.get(key)
        if hit and time.time() - hit[0] < 3 * 3600:
            return hit[1]
        d = self._tft_client().call("tft_get_champion_item_build", {"champion_id": unit})
        rows = (d.get("data") or [])[:6]
        self._compare_cache[key] = (time.time(), rows)
        return rows

    def guess_lane_opponent(self, enemy_ids, pos):
        meta = self.cache["meta"]["data"]
        target = POS_OPGG.get(pos)
        best, best_share = None, 0.30
        for e in enemy_ids:
            share = (meta.get(str(e)) or {}).get(target, 0.0)
            if share > best_share:
                best, best_share = e, share
        return best

    def evaluate(self, cid, pos, enemy_ids, names, riot_key=None, ally_ids=(), excluded=()):
        """(pontos, motivos, jogos_de_base, partes), no mesmo formato da coleta própria."""
        parts = {"base": 0.0, "lane": 0.0, "team": 0.0, "me": 0.0, "lane_id": None}
        with self._lock:
            entry = self.cache["matchups"].get(f"{cid}:{pos}")
            profile = self.cache["profile"].get("data", {})
            lane = self.guess_lane_opponent(enemy_ids, pos)
        parts["lane_id"] = lane
        if not entry:
            return 0.0, ["buscando dados do OP.GG…" if pos in POS_OPGG else "posição sem dados no OP.GG"], 0, parts
        if entry.get("missing"):
            return 0.0, ["o OP.GG não tem dados desse campeão nessa posição"], 0, parts
        g = entry["play"]
        w = entry["win_rate"] * g
        base_wr = (w + 0.5 * K_BASE) / (g + K_BASE)
        parts["base"] = (base_wr - 0.5) * 100
        reasons = [f"geral {entry['win_rate'] * 100:.0f}% em {g:,} (OP.GG)".replace(",", ".")]
        if lane is not None:
            rec = entry["vs"].get(str(lane))
            if rec and rec[0]:
                g2, w2 = rec
                wr = (w2 + base_wr * K_MATCHUP) / (g2 + K_MATCHUP)
                parts["lane"] = (wr - base_wr) * 100 * LANE_WEIGHT
                reasons.append(f"vs {names.get(lane, lane)} (rota) {w2 / g2 * 100:.0f}% em {g2:,}".replace(",", "."))
            else:
                reasons.append(f"vs {names.get(lane, lane)} (rota): sem partidas suficientes")
        mine = profile.get(str(cid))
        if not (mine and mine[0]):
            recent = [g for g in self.my_games(riot_key) if g["champ"] == cid]
            if recent:
                mine = [len(recent), sum(1 for g in recent if g["win"])]
        if mine and mine[0]:
            gm, wm = mine
            wr = (wm + base_wr * K_ME) / (gm + K_ME)
            parts["me"] = (wr - base_wr) * 100 * ME_WEIGHT
            reasons.append(f"você {wm / gm * 100:.0f}% em {gm} partidas")
        if lane is not None:
            gl, wl = self.my_record_vs(cid, pos, lane, riot_key)
            if gl:
                wr = (wl + base_wr * K_ME) / (gl + K_ME)
                parts["me"] += (wr - base_wr) * 100 * ME_WEIGHT
                reasons.append(f"você vs {names.get(lane, lane)} {wl}V/{gl - wl}D")
        # pick às cegas: sem adversário de rota conhecido, pesa o pior caso entre os mais comuns
        if lane is None and entry.get("vs"):
            rows = [(int(e), p, w) for e, (p, w) in entry["vs"].items()
                    if p >= 200 and int(e) not in excluded and int(e) not in enemy_ids]
            rows.sort(key=lambda r: -r[1])
            rows = rows[:10]
            total = sum(p for _, p, _ in rows)
            if rows and total:
                eff = [(e, (w + base_wr * K_MATCHUP) / (p + K_MATCHUP) - base_wr, p, w) for e, p, w in rows]
                expected = sum(d * p for _, d, p, _ in eff) / total
                worst = min(eff, key=lambda r: r[1])
                parts["blind"] = (0.5 * expected + 0.35 * min(0.0, worst[1])) * 100
                reasons.append(f"pick às cegas: pior matchup comum {names.get(worst[0], worst[0])} "
                               f"{worst[3] / worst[2] * 100:.0f}%")
        # sinergia com os aliados já escolhidos
        with self._lock:
            syn = (self.cache["synergy"].get(f"{cid}:{pos}") or {}).get("with", {})
        for a in ally_ids:
            rec = syn.get(str(a))
            if rec and rec[0] >= 100:
                ga, wa = rec
                wr = (wa + base_wr * 50) / (ga + 50)
                parts["synergy"] = parts.get("synergy", 0.0) + (wr - base_wr) * 100 * 0.6
                reasons.append(f"com {names.get(a, a)} {wa / ga * 100:.0f}% em {ga:,}".replace(",", "."))
        pts = sum(v for k, v in parts.items() if k != "lane_id")
        return pts, reasons, g, parts
