"""
Coleta pelas fontes abertas (OP.GG e Community Dragon), sem chave da Riot. Roda no GitHub Actions e
publica no site do programa (docs/data/), de onde o programa baixa:

  builds.json       builds de cada campeão separadas por estilo (AD, AP, tanque, crítico...), vindas das
                    partidas ranqueadas dos melhores jogadores de cada campeão. Mostra também as "fora do
                    meta" (Akali AD, Ezreal AP...) quando aparecem em partidas suficientes, e os itens
                    "assinatura" de cada um dos melhores jogadores (só a posição no ranking e a região, sem nome).
  tft_doubles.json  comps do modo Duplas (Double Up) do TFT, achadas seguindo partidas de jogador em jogador.
  tft_archive.json  unidades e traits de todos os sets do TFT, mais as comps do meta de cada set guardadas
                    enquanto ele estava no ar.

Os arquivos são totais anônimos: não guardam nome, id de partida nem de jogador.

Variáveis de ambiente:
  REGIONS       regiões do OP.GG para as builds (padrão "BR,NA,EUW,KR")
  TFT_REGIONS   regiões para o TFT (padrão "br,na,euw,kr")
  MAX_MINUTES   tempo máximo (padrão 40)
  PAUSE         pausa entre consultas ao OP.GG, em segundos (padrão 0.4)
  OUT_DIR       pasta de saída (padrão docs/data)
  STATE         estado entre execuções (padrão .collector/opgg_state.json, guardado no cache do Actions)
  ONLY          "builds", "tft" ou "archive" para rodar só uma parte
"""
import datetime
import json
import os
import random
import re
import sys
import time
import urllib.request
from collections import Counter, deque

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import opgg  # noqa: E402

DD = "https://ddragon.leagueoflegends.com"
CDRAGON = "https://raw.communitydragon.org"
UA = {"User-Agent": "LoLPickHelper-collector"}
KEEP_WEEKS = 3
MAX_SEEN = 60000
MAX_TFT_FRONTIER = 4000
DOUBLE_UP = 1160
RANKED_TFT = 1100
MIN_STYLE_GAMES = 8
MIN_DUO_COMP_GAMES = 6


def load(path, default):
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return default


def save(path, data, pretty=False):
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=1 if pretty else None, separators=None if pretty else (",", ":"))
    os.replace(tmp, path)


def get_json(url, timeout=60):
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=timeout) as r:
        return json.loads(r.read().decode("utf-8"))


def week_of(ts):
    y, w, _ = datetime.datetime.fromtimestamp(ts, datetime.timezone.utc).isocalendar()
    return f"{y}-W{w:02d}"


def recent_weeks(n=KEEP_WEEKS):
    now = time.time()
    return {week_of(now - 7 * 86400 * i) for i in range(n)}


class Polite:
    """Cliente do OP.GG com pausa entre consultas e parada no fim do tempo."""

    def __init__(self, deadline, pause):
        self.cl = opgg.Client()
        self.deadline, self.pause = deadline, pause
        self.calls = 0

    def left(self):
        return self.deadline - time.time()

    def call(self, tool, args):
        if self.left() <= 0:
            raise TimeoutError
        time.sleep(self.pause)
        self.calls += 1
        try:
            return self.cl.call(tool, args)
        except opgg.OPGGError as e:
            if "esperar" in str(e):  # 429: dá um tempo maior
                time.sleep(20)
            return None
        except Exception:
            return None


# ------------------------------------------------------------------ estilos de build
def item_table(version):
    """id -> características do item do Summoner's Rift, tiradas dos atributos e da descrição oficial."""
    data = get_json(f"{DD}/cdn/{version}/data/en_US/item.json")["data"]
    out = {}
    for iid, it in data.items():
        if not (it.get("maps") or {}).get("11", False):
            continue
        tags = set(it.get("tags") or [])
        st = it.get("stats") or {}
        desc = str(it.get("description") or "")
        gold = (it.get("gold") or {}).get("total", 0)
        ad, ap = st.get("FlatPhysicalDamageMod", 0) > 0, st.get("FlatMagicDamageMod", 0) > 0
        out[int(iid)] = {
            "gold": gold, "boots": "Boots" in tags,
            "final": not it.get("into") and gold >= 1600 and "Consumable" not in tags and "Trinket" not in tags,
            "ad": ad, "ap": ap, "crit": st.get("FlatCritChanceMod", 0) > 0,
            "as": st.get("PercentAttackSpeedMod", 0) > 0,
            "leth": "Lethality" in desc,
            "onhit": "OnHit" in tags and st.get("PercentAttackSpeedMod", 0) > 0 and "Spellblade" not in desc
                     and st.get("FlatCritChanceMod", 0) == 0,
            "tank": not ad and not ap and st.get("FlatHPPoolMod", 0) > 0
                    and (st.get("FlatArmorMod", 0) > 0 or st.get("FlatSpellBlockMod", 0) > 0 or "Armor" in tags or "SpellBlock" in tags),
            # itens de suporte: missão de ouro, cura e escudo, ou os encantadores baratos com regeneração de mana
            "sup": "GoldPer" in tags or "Heal and Shield Power" in desc
                   or ("ManaRegen" in tags and "Base Mana Regen" in desc and ap and gold <= 2300),
        }
    return out


STYLE_ORDER = ["AP", "AD", "Letalidade", "Crítico", "On-hit", "Tanque", "Híbrida", "Suporte"]


def style_of(items, table):
    """Estilo da build pelos itens prontos (sem botas)."""
    fin = [table[i] for i in items if i in table and table[i]["final"] and not table[i]["boots"]]
    if len(fin) < 2:
        return None
    n = Counter()
    for it in fin:
        for k in ("ad", "ap", "crit", "leth", "onhit", "tank", "sup"):
            n[k] += bool(it[k])
    k = len(fin)
    if n["sup"] >= 2 or (n["sup"] >= 1 and n["ad"] + n["ap"] <= 1):
        return "Suporte"
    if n["tank"] >= max(2, k / 2):
        return "Tanque"
    if n["ap"] >= 2 and n["ad"] >= 2 and abs(n["ap"] - n["ad"]) <= 1:
        return "Híbrida"
    if n["crit"] >= 2:
        return "Crítico"
    if n["ap"] > n["ad"]:
        return "AP"
    if n["leth"] >= 2:
        return "Letalidade"
    if n["onhit"] >= 2:
        return "On-hit"
    if n["ad"] >= 1:
        return "AD"
    return "Tanque" if n["tank"] else None


def collect_builds(api, state, regions, champions, table):
    """Melhores jogadores de cada campeão -> partidas ranqueadas deles -> amostras de build."""
    seen = deque(state.get("seen_lol") or [], maxlen=MAX_SEEN)
    seen_set = set(seen)
    agg = state.setdefault("builds", {})  # semana -> campeão -> "pos|estilo" -> totais
    queue = deque(state.get("lol_queue") or [])
    if not queue:
        champs = list(champions.items())
        random.shuffle(champs)
        queue.extend([key, name, reg] for key, name in champs for reg in regions)
    fields = ["data.game_history[].{id,created_at,game_type,game_length_second}",
              "data.game_history[].participants[].{champion_id,champion_name,items[],position,spells[]}",
              "data.game_history[].participants[].rune.{primary_rune_id}",
              "data.game_history[].participants[].stats.{result}"]
    samples = 0
    try:
        while queue and api.left() > 60:
            key, name, reg = queue.popleft()
            lb = api.call("lol_list_champion_leaderboard", {"region": reg, "champion": key,
                                                            "desired_output_fields": ["leaderboard[].summoner.{game_name,tagline}"]})
            rows = (lb or {}).get("leaderboard") or []
            for rank, row in enumerate(rows[:6], 1):
                s = row.get("summoner") or {}
                if not s.get("game_name") or not s.get("tagline"):
                    continue
                m = api.call("lol_list_summoner_matches", {"game_name": s["game_name"], "tag_line": s["tagline"],
                                                           "region": reg, "limit": 20, "desired_output_fields": fields})
                for g in ((m or {}).get("data") or {}).get("game_history") or []:
                    gid = g.get("id")
                    if not gid or gid in seen_set or g.get("game_type") not in ("SOLORANKED", "FLEXRANKED") \
                            or (g.get("game_length_second") or 0) < 900:
                        continue
                    seen.append(gid)
                    seen_set.add(gid)
                    p = (g.get("participants") or [None])[0]
                    if not p or not p.get("champion_id"):
                        continue
                    items = [i for i in p.get("items") or [] if i]
                    st = style_of(items, table)
                    if not st:
                        continue
                    try:
                        ts = datetime.datetime.fromisoformat(g["created_at"]).timestamp()
                    except (KeyError, ValueError):
                        ts = time.time()
                    pos = str(p.get("position") or "").lower()
                    a = agg.setdefault(week_of(ts), {}).setdefault(str(p["champion_id"]), {}).setdefault(
                        f"{pos}|{st}", {"g": 0, "w": 0, "items": {}, "rune": {}, "spells": {}})
                    a["g"] += 1
                    a["w"] += (p.get("stats") or {}).get("result") == "WIN"
                    for i in items:
                        if i in table and table[i]["final"] or (i in table and table[i]["boots"] and table[i]["gold"] > 500):
                            a["items"][str(i)] = a["items"].get(str(i), 0) + 1
                    rk = str((p.get("rune") or {}).get("primary_rune_id") or "")
                    if rk:
                        a["rune"][rk] = a["rune"].get(rk, 0) + 1
                    sp = ",".join(str(x) for x in sorted(p.get("spells") or []))
                    if sp:
                        a["spells"][sp] = a["spells"].get(sp, 0) + 1
                    # itens de cada jogador do topo (sem nome: só região e posição no ranking do campeão)
                    pl = state.setdefault("players", {}).setdefault(week_of(ts), {}).setdefault(str(p["champion_id"]), {}).setdefault(
                        f"{reg}#{rank}", {"g": 0, "w": 0, "items": {}, "pos": {}})
                    pl["g"] += 1
                    pl["w"] += (p.get("stats") or {}).get("result") == "WIN"
                    pl["pos"][pos] = pl["pos"].get(pos, 0) + 1
                    for i in set(items):
                        if i in table and (table[i]["final"] or (table[i]["boots"] and table[i]["gold"] > 500)):
                            pl["items"][str(i)] = pl["items"].get(str(i), 0) + 1
                    samples += 1
    except TimeoutError:
        pass
    keep = recent_weeks()
    state["builds"] = {w: v for w, v in agg.items() if w in keep}
    state["players"] = {w: v for w, v in (state.get("players") or {}).items() if w in keep}
    state["lol_queue"] = list(queue)
    state["seen_lol"] = list(seen)
    return samples


def builds_output(state, table, version):
    merged = {}
    for week in state.get("builds", {}).values():
        for champ, styles in week.items():
            for k, a in styles.items():
                m = merged.setdefault(champ, {}).setdefault(k, {"g": 0, "w": 0, "items": Counter(), "rune": Counter(), "spells": Counter()})
                m["g"] += a["g"]
                m["w"] += a["w"]
                for f in ("items", "rune", "spells"):
                    m[f].update(a[f])
    out = {}
    for champ, styles in merged.items():
        total = sum(a["g"] for a in styles.values())
        by_pos = Counter()
        for k, a in styles.items():
            by_pos[k.split("|")[0]] += a["g"]
        rows = []
        for k, a in styles.items():
            pos, st = k.split("|")
            if a["g"] < MIN_STYLE_GAMES:
                continue
            items = [int(i) for i, _n in a["items"].most_common(12)]
            boots = next((i for i in items if table.get(i, {}).get("boots")), None)
            core = [i for i in items if not table.get(i, {}).get("boots")][:5]
            rows.append({"pos": pos, "style": st, "games": a["g"], "win": round(a["w"] / a["g"], 4),
                         "share": round(a["g"] / max(1, by_pos[pos]), 4), "items": core, "boots": boots,
                         "rune": int(a["rune"].most_common(1)[0][0]) if a["rune"] else None,
                         "spells": [int(x) for x in a["spells"].most_common(1)[0][0].split(",")] if a["spells"] else []})
        if not rows:
            continue
        # a principal de cada rota é a mais jogada; as outras são as "diferentes"
        top = {}
        for r in rows:
            if r["pos"] not in top or r["games"] > top[r["pos"]]["games"]:
                top[r["pos"]] = r
        for r in rows:
            r["main"] = top[r["pos"]] is r
        rows.sort(key=lambda r: (-by_pos[r["pos"]], not r["main"], -r["games"]))
        out[champ] = {"games": total, "builds": rows, "players": player_signatures(state, champ, table)}
    return {"version": 1, "updated": int(time.time()), "patch": ".".join(version.split(".")[:2]),
            "source": "opgg-top-players", "public": True, "champions": out}


def player_signatures(state, champ, table, min_games=6, top=6):
    """Itens de cada um dos melhores jogadores do campeão (região + posição no ranking, sem nome).

    "rate" = em quantas partidas dele o item aparece; "all" = o mesmo entre todos os melhores jogadores.
    Um item que ele faz muito e os outros pouco (ex.: Cutelo Negro no Yone) é a "assinatura" dele.
    """
    merged, total = {}, Counter()
    for week in (state.get("players") or {}).values():
        for key, a in (week.get(champ) or {}).items():
            m = merged.setdefault(key, {"g": 0, "w": 0, "items": Counter(), "pos": Counter()})
            m["g"] += a["g"]
            m["w"] += a["w"]
            m["items"].update(a["items"])
            m["pos"].update(a.get("pos") or {})
    games = sum(m["g"] for m in merged.values())
    for m in merged.values():
        total.update(m["items"])
    out = []
    for key, m in merged.items():
        if m["g"] < min_games:
            continue
        reg, rank = key.split("#")
        items = [{"id": int(i), "rate": round(n / m["g"], 3), "all": round(total[i] / max(1, games), 3)}
                 for i, n in m["items"].most_common(10) if n / m["g"] >= 0.25]
        out.append({"region": reg, "rank": int(rank), "games": m["g"], "win": round(m["w"] / m["g"], 4),
                    "pos": m["pos"].most_common(1)[0][0] if m["pos"] else "", "items": items})
    out.sort(key=lambda r: (r["rank"], -r["games"]))
    return out[:top * 4]


# ------------------------------------------------------------------ TFT: Duplas e meta por set
def comp_key(summary):
    """Assinatura da comp: os 2 traits mais altos (por nível e unidades)."""
    tr = [t for t in summary.get("traits") or [] if (t.get("tierCurrent") or 0) > 0 and (t.get("numUnits") or 0) >= 2]
    tr.sort(key=lambda t: (-(t.get("style") or t.get("tierCurrent") or 0), -(t.get("numUnits") or 0)))
    names = sorted(t.get("name") for t in tr[:2] if t.get("name"))
    return "+".join(names) if names else None


def collect_tft(api, state, regions, seeds):
    seen = deque(state.get("seen_tft") or [], maxlen=MAX_SEEN)
    seen_set = set(seen)
    frontier = deque(state.get("tft_frontier") or [], maxlen=MAX_TFT_FRONTIER)
    queued = {tuple(x) for x in frontier}
    for s in seeds:
        if tuple(s) not in queued and len(frontier) < MAX_TFT_FRONTIER:
            frontier.append(s)
            queued.add(tuple(s))
    agg = state.setdefault("tft", {})  # semana -> fila -> set -> chave -> totais
    games = 0
    try:
        while frontier and api.left() > 30:
            puuid, reg = frontier.popleft()
            queued.discard((puuid, reg))
            d = api.call("tft_get_play_style", {"region": reg, "puuid": puuid})
            for it in ((d or {}).get("items") or {}).get("data") or []:
                info, me, meta = it.get("info") or {}, it.get("summary") or {}, it.get("metadata") or {}
                mid = str(info.get("matchId") or meta.get("matchId") or info.get("gameId") or "")
                for pu in meta.get("participants") or []:
                    pid = pu if isinstance(pu, str) else (pu or {}).get("puuid")
                    if pid and (pid, reg) not in queued and len(frontier) < MAX_TFT_FRONTIER:
                        frontier.append([pid, reg])
                        queued.add((pid, reg))
                q = info.get("queueId")
                if q not in (DOUBLE_UP, RANKED_TFT) or not me or not mid:
                    continue
                sig = f"{mid}:{me.get('puuid') or puuid}"
                if sig in seen_set:
                    continue
                seen.append(sig)
                seen_set.add(sig)
                key = comp_key(me)
                if not key:
                    continue
                place = me.get("placement") or 8
                ts = (info.get("gameDatetime") or info.get("gameCreation") or time.time() * 1000) / 1000
                a = agg.setdefault(week_of(ts), {}).setdefault(str(q), {}).setdefault(str(info.get("tftSetNumber") or ""), {}) \
                    .setdefault(key, {"g": 0, "place": 0, "top": 0, "units": {}, "items": {}, "traits": {}})
                team_place = (place + 1) // 2 if q == DOUBLE_UP else place
                a["g"] += 1
                a["place"] += team_place
                a["top"] += team_place <= (2 if q == DOUBLE_UP else 4)
                for u in me.get("units") or []:
                    cid = u.get("characterId")
                    if not cid:
                        continue
                    a["units"][cid] = a["units"].get(cid, 0) + 1
                    for i in u.get("itemNames") or []:
                        k = f"{cid}|{i}"
                        a["items"][k] = a["items"].get(k, 0) + 1
                for t in me.get("traits") or []:
                    if (t.get("tierCurrent") or 0) > 0:
                        k = f"{t.get('name')}|{t.get('numUnits')}|{t.get('style') or t.get('tierCurrent')}"
                        a["traits"][k] = a["traits"].get(k, 0) + 1
                games += 1
            frontier.append([puuid, reg])
            queued.add((puuid, reg))
    except TimeoutError:
        pass
    keep = recent_weeks()
    state["tft"] = {w: v for w, v in agg.items() if w in keep}
    state["tft_frontier"] = list(frontier)
    state["seen_tft"] = list(seen)
    return games


def tft_comps(state, queue, min_games):
    """Comps somadas das últimas semanas para uma fila: {set: [comp]}."""
    merged = {}
    for week in state.get("tft", {}).values():
        for set_n, comps in (week.get(str(queue)) or {}).items():
            for key, a in comps.items():
                m = merged.setdefault(set_n, {}).setdefault(key, {"g": 0, "place": 0, "top": 0, "units": Counter(), "items": Counter(), "traits": Counter()})
                for f in ("g", "place", "top"):
                    m[f] += a[f]
                for f in ("units", "items", "traits"):
                    m[f].update(a[f])
    out = {}
    for set_n, comps in merged.items():
        rows = []
        for key, a in comps.items():
            if a["g"] < min_games:
                continue
            units = [u for u, n in a["units"].most_common(9) if n >= a["g"] * 0.3]
            items = {}
            for k, n in a["items"].most_common():
                u, it = k.split("|", 1)
                if u in units and len(items.setdefault(u, [])) < 3 and n >= a["g"] * 0.12:
                    items[u].append(it)
            seen_t, traits = set(), []
            for k, n in a["traits"].most_common():
                name, num, style = k.split("|")
                if name in seen_t or n < a["g"] * 0.3:
                    continue
                seen_t.add(name)
                traits.append({"key": name, "numUnits": int(num), "style": int(style)})
            rows.append({"key": key, "games": a["g"], "avgPlacement": round(a["place"] / a["g"], 2),
                         "topRate": round(a["top"] / a["g"], 4), "units": [{"key": u, "items": items.get(u, [])} for u in units],
                         "traits": traits})
        rows.sort(key=lambda r: (r["avgPlacement"], -r["games"]))
        out[set_n] = rows[:40]
    return out


# ------------------------------------------------------------------ TFT: arquivo dos sets
def _icon(version, path):
    p = str(path or "").lower()
    if not p:
        return ""
    if p.endswith(".tex") or p.endswith(".dds"):
        p = p.rsplit(".", 1)[0] + ".png"
    return f"{CDRAGON}/{version}/game/{p}"


def set_from_cdragon(sd, version):
    units = []
    for c in sd.get("champions") or []:
        if not c.get("traits") or not c.get("apiName") or (c.get("cost") or 0) > 6:
            continue
        units.append({"key": c["apiName"], "name": c.get("name") or c["apiName"], "cost": c.get("cost") or 1,
                      "traits": list(c.get("traits") or []), "icon": _icon(version, c.get("squareIcon") or c.get("tileIcon") or c.get("icon"))})
    used = {t for u in units for t in u["traits"]}
    traits = []
    for t in sd.get("traits") or []:
        if t.get("name") not in used:
            continue
        breaks = [{"min": e.get("minUnits") or 1, "style": e.get("style") or 1} for e in t.get("effects") or [] if e.get("minUnits")]
        desc = re.sub(r"<[^>]+>", "", str(t.get("desc") or "")).strip()
        desc = re.sub(r"@[^@]*@", "?", desc)
        traits.append({"key": t.get("apiName") or t["name"], "name": t["name"], "breaks": breaks or [{"min": 1, "style": 3}],
                       "desc": desc[:400], "icon": _icon(version, t.get("icon"))})
    # as unidades citam o traço pelo nome: troca para a chave
    by_name = {t["name"]: t["key"] for t in traits}
    for u in units:
        u["traits"] = [by_name.get(x, x) for x in u["traits"]]
    return {"units": units, "traits": traits}


def set_label(mutator, number):
    m = str(mutator or "")
    if re.fullmatch(rf"TFTSet{number}", m):
        return str(number)
    if re.fullmatch(rf"TFTSet{number}_Stage2", m):
        return f"{number}.5"
    return None


def backfill_archive(archive, state, deadline):
    """Unidades e traits de cada set antigo, um patch de cada vez (do mais novo para o mais velho)."""
    done = set(archive.get("sets", {}).keys())
    tried = set(state.get("archive_tried") or [])
    try:
        branches = [x["name"] for x in get_json(f"{CDRAGON}/json/") if x.get("type") == "directory"
                    and re.fullmatch(r"\d+\.\d+", x["name"])]
    except Exception:
        return 0
    branches.sort(key=lambda v: [int(x) for x in v.split(".")], reverse=True)
    branches = [b for b in branches if [int(x) for x in b.split(".")] >= [9, 13]]
    added = 0
    for br in ["latest"] + branches[::2]:
        if time.time() > deadline - 120:
            break
        if br in tried and br != "latest":
            continue
        tried.add(br)
        try:
            d = get_json(f"{CDRAGON}/{br}/cdragon/tft/pt_br.json", timeout=180)
        except Exception:
            try:
                d = get_json(f"{CDRAGON}/{br}/cdragon/tft/en_us.json", timeout=180)
            except Exception:
                continue
        version = br
        for sd in d.get("setData") or []:
            label = set_label(sd.get("mutator"), sd.get("number"))
            if not label or label in done:
                continue
            s = set_from_cdragon(sd, version)
            if len(s["units"]) < 20:
                continue
            archive.setdefault("sets", {})[label] = {"set": label, "name": sd.get("name") or f"Set {label}",
                                                     "patch": br, **s, "comps": {}}
            done.add(label)
            added += 1
    state["archive_tried"] = sorted(tried)
    return added


def archive_current_meta(archive, api):
    """Guarda as comps do meta do set atual (OP.GG) no arquivo, para continuarem depois que o set acabar."""
    d = api.call("tft_list_meta_decks", {})
    decks = (d or {}).get("data") or []
    if not decks:
        return None
    m = re.search(r"TFTSet(\d+)", str(decks[0].get("teamCode") or ""))
    n = m.group(1) if m else None
    if not n:
        return None
    entry = archive.setdefault("sets", {}).setdefault(n, {"set": n, "name": f"Set {n}", "units": [], "traits": [], "comps": {}})
    entry.setdefault("comps", {})["ranked"] = {"updated": int(time.time()), "source": "opgg", "decks": decks}
    return n


# ------------------------------------------------------------------ principal
def main():
    out_dir = os.environ.get("OUT_DIR") or "docs/data"
    state_path = os.environ.get("STATE") or ".collector/opgg_state.json"
    only = (os.environ.get("ONLY") or "").strip().lower()
    deadline = time.time() + float(os.environ.get("MAX_MINUTES") or 40) * 60
    api = Polite(deadline, float(os.environ.get("PAUSE") or 0.4))
    regions = [r.strip().upper() for r in (os.environ.get("REGIONS") or "BR,NA,EUW,KR").split(",") if r.strip()]
    tft_regions = [r.strip().lower() for r in (os.environ.get("TFT_REGIONS") or "br,na,euw,kr").split(",") if r.strip()]
    state = load(state_path, {})
    version = get_json(f"{DD}/api/versions.json")[0]

    try:
        if only in ("", "archive"):
            arch_path = os.path.join(out_dir, "tft_archive.json")
            archive = load(arch_path, {"version": 1, "sets": {}})
            n_new = backfill_archive(archive, state, deadline if only else time.time() + 8 * 60)
            cur = archive_current_meta(archive, api)
            for label, ss in archive.get("sets", {}).items():
                ss.setdefault("comps", {})
            archive.update({"updated": int(time.time()), "current": cur, "public": True})
            save(arch_path, archive)
            print(f"arquivo do TFT: {n_new} sets novos, set atual {cur}")

        if only in ("", "builds"):
            table = item_table(version)
            champs = get_json(f"{DD}/cdn/{version}/data/en_US/champion.json")["data"]
            keys = {opgg.opgg_name(c["name"]): c["name"] for c in champs.values()}
            budget = deadline if only else time.time() + (deadline - time.time()) * 0.65
            sub = Polite(budget, api.pause)
            got = collect_builds(sub, state, regions, keys, table)
            api.calls += sub.calls
            save(os.path.join(out_dir, "builds.json"), builds_output(state, table, version))
            print(f"builds: {got} partidas novas")

        if only in ("", "tft"):
            seeds = []
            if not state.get("tft_frontier"):
                # começa pelos melhores jogadores de alguns campeões de LoL (muitos também jogam TFT)
                for champ in ("AHRI", "YASUO", "LUX", "JINX", "LEE_SIN"):
                    for reg in tft_regions:
                        lb = api.call("lol_list_champion_leaderboard", {"region": reg.upper(), "champion": champ,
                                                                        "desired_output_fields": ["leaderboard[].summoner.{puuid}"]})
                        seeds += [[r["summoner"]["puuid"], reg] for r in (lb or {}).get("leaderboard") or []
                                  if (r.get("summoner") or {}).get("puuid")][:10]
            got = collect_tft(api, state, tft_regions, seeds)
            doubles = tft_comps(state, DOUBLE_UP, MIN_DUO_COMP_GAMES)
            save(os.path.join(out_dir, "tft_doubles.json"), {"version": 1, "updated": int(time.time()), "public": True,
                                                             "source": "opgg-matches", "sets": doubles})
            arch_path = os.path.join(out_dir, "tft_archive.json")
            archive = load(arch_path, {"version": 1, "sets": {}})
            for set_n, rows in tft_comps(state, RANKED_TFT, 15).items():
                if set_n in archive.get("sets", {}):
                    archive["sets"][set_n].setdefault("comps", {})["ranked_matches"] = {"updated": int(time.time()), "rows": rows}
            for set_n, rows in doubles.items():
                if set_n in archive.get("sets", {}):
                    archive["sets"][set_n].setdefault("comps", {})["doubles"] = {"updated": int(time.time()), "rows": rows}
            save(arch_path, archive)
            print(f"TFT: {got} partidas novas; Duplas: {sum(len(v) for v in doubles.values())} comps")
    finally:
        save(state_path, state)
        print(f"consultas ao OP.GG: {api.calls}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
