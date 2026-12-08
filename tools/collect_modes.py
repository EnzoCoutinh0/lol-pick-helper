"""
Coleta de partidas de Arena e ARAM: Caos pela API oficial da Riot, para rodar no GitHub Actions.

A chave fica só no segredo RIOT_API_KEY do repositório; o programa no PC dos jogadores nunca tem chave.
O resultado é um arquivo de totais anônimos (sem ids de partida nem de jogador), publicado no site:
  docs/data/modes.json

Variáveis de ambiente:
  RIOT_API_KEY    chave da API (obrigatória)
  SEED_RIOT_IDS   Riot IDs para começar a busca, separados por vírgula (ex.: "Nome#BR1,Outro#BR1")
  PLATFORM        região da conta (padrão br1)
  RATE_LIMITS     limites da chave, "pedidos:segundos" separados por vírgula (padrão 20:1,100:120)
  MAX_MINUTES     tempo máximo da coleta (padrão 40)
  PUBLIC          "true" marca o arquivo como liberado para o programa usar (só com chave aprovada)
  OUT             caminho do arquivo de saída (padrão docs/data/modes.json)
  STATE           arquivo de estado entre execuções, guardado no cache do Actions (padrão .collector/state.json)
"""
import json
import os
import sys
import time
import urllib.parse
from collections import deque

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import stats  # noqa: E402

KEEP_PATCHES = 2
MAX_SEEN = 40000
MAX_FRONTIER = 3000


def load(path, default):
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return default


def save(path, data):
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, separators=(",", ":"))
    os.replace(tmp, path)


def rows_of(m):
    """(modo, patch, criação, linhas no formato de stats.aggregate_rows, puuids) de uma partida da API."""
    info = (m or {}).get("info") or {}
    mid = ((m or {}).get("metadata") or {}).get("matchId")
    qid = info.get("queueId")
    mode = next((k for k, qs in stats.MODE_QUEUES.items() if qid in qs), None)
    parts = info.get("participants") or []
    if not mid or not mode or len(parts) < 10 or info.get("gameDuration", 0) < 300:
        return None
    rows = []
    for p in parts:
        augs = [p[k] for k in sorted(p) if k.startswith("playerAugment") and p.get(k)]
        items = [p.get(f"item{i}") for i in range(7) if p.get(f"item{i}")]
        team = p.get("playerSubteamId") if mode == "arena" else p.get("teamId")
        place = (p.get("placement") or p.get("subteamPlacement")) if mode == "arena" else None
        rows.append((mid, p.get("championId"), team, place, 1 if p.get("win") else 0, augs, items))
    patch = ".".join(str(info.get("gameVersion", "")).split(".")[:2])
    return mode, patch, int(info.get("gameCreation", 0) // 1000), rows, [p.get("puuid") for p in parts if p.get("puuid")]


def main():
    key = os.environ.get("RIOT_API_KEY", "").strip()
    if not key:
        print("Sem RIOT_API_KEY: nada a fazer.")
        return 0
    platform = os.environ.get("PLATFORM", "br1").strip() or "br1"
    regional = stats.REGIONAL.get(platform, "americas")
    limits = []
    for part in (os.environ.get("RATE_LIMITS") or "20:1,100:120").split(","):
        n, w = part.split(":")
        limits.append((int(n), float(w)))
    deadline = time.time() + float(os.environ.get("MAX_MINUTES") or 40) * 60
    out_path = os.environ.get("OUT") or "docs/data/modes.json"
    state_path = os.environ.get("STATE") or ".collector/state.json"

    out = load(out_path, {})
    modes = out.get("modes") or {}
    state = load(state_path, {})
    seen = deque(state.get("seen") or [], maxlen=MAX_SEEN)
    seen_set = set(seen)
    frontier = deque(state.get("frontier") or [], maxlen=MAX_FRONTIER)

    api = stats.RiotAPI(key, limits)
    if not frontier:
        for rid in (os.environ.get("SEED_RIOT_IDS") or "").split(","):
            if "#" not in rid:
                continue
            name, tag = rid.strip().rsplit("#", 1)
            host = "asia" if regional == "sea" else regional
            acc = api.get(host, "/riot/account/v1/accounts/by-riot-id/"
                                f"{urllib.parse.quote(name.strip())}/{urllib.parse.quote(tag.strip())}")
            if acc and acc.get("puuid"):
                frontier.append(acc["puuid"])
    if not frontier:
        print("Nenhum jogador para começar: preencha SEED_RIOT_IDS.")
        return 1

    fresh = {}  # (modo, patch) -> linhas novas
    added = 0
    queued = set(frontier)
    try:
        while frontier and time.time() < deadline:
            player = frontier.popleft()
            queued.discard(player)
            for mode, qids in stats.MODE_QUEUES.items():
                for qid in qids:
                    if time.time() >= deadline:
                        break
                    ids = api.get(regional, f"/lol/match/v5/matches/by-puuid/{player}/ids?queue={qid}&start=0&count=20") or []
                    for mid in ids:
                        if mid in seen_set or time.time() >= deadline:
                            continue
                        seen.append(mid)
                        seen_set.add(mid)
                        got = rows_of(api.get(regional, f"/lol/match/v5/matches/{mid}"))
                        if not got:
                            continue
                        m_mode, patch, _ts, rows, puuids = got
                        fresh.setdefault((m_mode, patch), []).extend(rows)
                        added += 1
                        for pu in puuids:
                            if pu not in queued and len(frontier) < MAX_FRONTIER:
                                frontier.append(pu)
                                queued.add(pu)
            frontier.append(player)  # volta para o fim: as próximas execuções pegam as partidas novas dele
            queued.add(player)
    except stats.ApiKeyError as e:
        print(f"Chave recusada pela Riot: {e}")
    finally:
        seen_set = set(seen)
        save(state_path, {"seen": list(seen), "frontier": list(frontier)})

    for (mode, patch), rows in fresh.items():
        m = modes.setdefault(mode, {"patches": {}})
        m["patches"][patch] = stats.merge_agg(m["patches"].get(patch), stats.aggregate_rows(rows, mode))
    for mode, m in modes.items():  # só os patches mais recentes
        keep = sorted(m["patches"], key=lambda v: [int(x) for x in v.split(".") if x.isdigit()], reverse=True)[:KEEP_PATCHES]
        m["patches"] = {v: m["patches"][v] for v in keep}
        m["latest"] = keep[0] if keep else None
    out = {"v": 1, "updated": int(time.time()), "public": os.environ.get("PUBLIC", "").lower() == "true", "modes": modes}
    save(out_path, out)
    print(f"{added} partidas novas. " + ", ".join(
        f"{k}: {sum(p.get('matches', 0) for p in v['patches'].values())} no total" for k, v in modes.items()))
    return 0


if __name__ == "__main__":
    sys.exit(main())
