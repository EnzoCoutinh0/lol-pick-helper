"""
Dados do set atual do TFT para o montador de comps: unidades (custo, traits, código do
Planejador de Time) e traits (nome, níveis de ativação, descrição).

Fontes, em ordem:
1. o próprio cliente do LoL (LCU, /lol-game-data), que sempre tem o set em vigor;
2. a cópia do Community Dragon dos mesmos arquivos;
3. sem nenhuma das duas, os traits são deduzidos das comps do OP.GG (marcado como estimado).
O resultado fica salvo em disco, então o montador funciona mesmo com o cliente fechado.
"""
import json
import os
import re
import threading

import core

CDRAGON = "https://raw.communitydragon.org/{branch}/plugins/rcp-be-lol-game-data/global/{lang}/v1/{file}"
STYLE = {"kbronze": 1, "ksilver": 2, "kgold": 3, "kchromatic": 4, "kprismatic": 4, "kunique": 3}


def _clean_desc(text):
    t = re.sub(r"<br\s*/?>", "\n", str(text or ""))
    t = re.sub(r"<[^>]+>", "", t)
    t = re.sub(r"@[^@]*@", "?", t)
    return re.sub(r"\n{3,}", "\n\n", t).strip()


def _icon(path):
    p = str(path or "")
    if not p:
        return ""
    p = p.replace("/lol-game-data/assets/", "").lower()
    return "https://raw.communitydragon.org/latest/plugins/rcp-be-lol-game-data/global/default/" + p


def from_game_data(planner, traits, set_key):
    """Monta o set a partir dos arquivos do cliente (teamplanner + tfttraits)."""
    units = []
    for c in planner.get(set_key) or []:
        units.append({"key": c.get("character_id"), "name": c.get("display_name") or c.get("character_id"),
                      "cost": c.get("tier") or 1, "code": c.get("team_planner_code"),
                      "traits": [t.get("id") for t in c.get("traits") or [] if t.get("id")],
                      "icon": _icon(c.get("squareIconPath"))})
    used = {t for u in units for t in u["traits"]}
    out_traits = []
    for t in traits or []:
        if t.get("trait_id") not in used:
            continue
        breaks = [{"min": s.get("min_units") or 1, "style": STYLE.get(str(s.get("style_name") or "").lower(), 1)}
                  for s in t.get("conditional_trait_sets") or [] if s.get("min_units")]
        out_traits.append({"key": t["trait_id"], "name": t.get("display_name") or t["trait_id"],
                           "breaks": sorted(breaks, key=lambda b: b["min"]) or [{"min": 1, "style": 3}],
                           "desc": _clean_desc(t.get("tooltip_text"))[:900], "icon": _icon(t.get("icon_path"))})
    return {"units": [u for u in units if u["key"]], "traits": out_traits}


def boards_of(decks):
    """Tabuleiros (unidades + traits ativos) das comps do OP.GG: final, início e meio."""
    out = []
    for d in decks or []:
        if d.get("traits"):
            out.append(([u.get("key") for u in d.get("units") or []], d["traits"]))
        for ph in ("early", "middle"):
            b = d.get(ph) or {}
            if b.get("traits"):
                out.append(([u.get("characterId") for u in b.get("units") or []], b["traits"]))
    return [(list(dict.fromkeys(u for u in us if u)), ts) for us, ts in out]


def infer(decks, names=None, costs=None):
    """Deduz quais unidades têm cada trait a partir dos tabuleiros do OP.GG.

    Para cada trait, o número de unidades dela em cada tabuleiro é conhecido; propaga as
    certezas (0 = ninguém ali tem, igual ao que falta = todos têm) e completa o resto pela
    frequência com que a unidade aparece junto do trait."""
    boards = boards_of(decks)
    units = sorted({u for us, _ in boards for u in us})
    trait_keys = sorted({t["key"] for _, ts in boards for t in ts})
    member = {u: [] for u in units}
    seen_styles = {}
    for T in trait_keys:
        cons = []
        for us, ts in boards:
            hit = next((t for t in ts if t["key"] == T), None)
            cons.append((us, hit["numUnits"] if hit else 0))
            if hit and hit.get("style"):
                seen_styles.setdefault(T, {}).setdefault(hit["style"], set()).add(hit["numUnits"])
        state = {}
        changed = True
        while changed:
            changed = False
            for us, c in cons:
                unk = [u for u in us if u not in state]
                if not unk:
                    continue
                need = c - sum(1 for u in us if state.get(u))
                if need <= 0:
                    state.update({u: False for u in unk}); changed = True
                elif need >= len(unk):
                    state.update({u: True for u in unk}); changed = True
        # o que sobrou: pela frequência do trait nos tabuleiros em que a unidade aparece
        for us, c in cons:
            unk = [u for u in us if u not in state]
            need = c - sum(1 for u in us if state.get(u))
            if not unk or need <= 0:
                continue
            ratio = {u: sum(1 for b, cc in cons if u in b and cc > 0) / max(1, sum(1 for b, _ in cons if u in b)) for u in unk}
            for u in sorted(unk, key=lambda x: -ratio[x])[:need]:
                state[u] = True
        for u, v in state.items():
            if v:
                member[u].append(T)
    traits = []
    for T in trait_keys:
        st = seen_styles.get(T) or {}
        breaks = sorted(({"min": min(v), "style": s} for s, v in st.items()), key=lambda b: b["min"])
        traits.append({"key": T, "name": T, "breaks": breaks or [{"min": 1, "style": 1}], "desc": "", "icon": ""})
    return {"units": [{"key": u, "name": (names or {}).get(u) or u, "cost": (costs or {}).get(u) or 1,
                       "code": None, "traits": member[u], "icon": ""} for u in units], "traits": traits}


def codes_from_decks(decks):
    """Código do Planejador de Time de cada unidade, aprendido dos códigos das comps."""
    out = {}
    for d in decks or []:
        code = str(d.get("teamCode") or "")
        m = re.fullmatch(r"0\d((?:[0-9a-f]{3}){10})TFTSet\d+", code)
        if not m:
            continue
        parts = [p for p in re.findall(r"[0-9a-f]{3}", m.group(1)) if p != "000"]
        units = [u.get("key") for u in d.get("units") or []]
        if len(parts) == len(units):
            for u, p in zip(units, parts):
                out.setdefault(u, int(p, 16))
    return out


def team_code(codes, set_num):
    """Código para colar no Planejador de Time do TFT (até 10 unidades)."""
    parts = [f"{int(c):03x}" for c in codes if c][:10]
    return "02" + "".join(parts) + "000" * (10 - len(parts)) + f"TFTSet{set_num}"


class TFTSet:
    def __init__(self, folder=None):
        self.folder = folder or core.data_dir()
        self.lock = threading.Lock()
        self.data = None

    def _path(self, n):
        return os.path.join(self.folder, f"tft_set_{n}.json")

    def cached(self, n):
        if self.data and self.data.get("set") == n:
            return self.data
        try:
            with open(self._path(n), encoding="utf-8") as f:
                self.data = json.load(f)
                return self.data
        except (OSError, ValueError):
            return None

    def build(self, n, decks, lcu=None, http_get=None, ddragon=None):
        """Busca (ou deduz) os dados do set n e salva em disco. Devolve o dicionário do set."""
        set_key = f"TFTSet{n}"
        result, source = None, None
        tries = []
        if lcu is not None:
            tries.append(("cliente", lambda f: lcu.get(f"/lol-game-data/assets/v1/{f}")))
        if http_get is not None:
            for br in ("latest", "pbe"):
                tries.append(("cdragon", lambda f, br=br: http_get(CDRAGON.format(branch=br, lang="pt_br", file=f))))
        for name, get in tries:
            try:
                planner = get("tftchampions-teamplanner.json")
                if not (isinstance(planner, dict) and planner.get(set_key)):
                    continue
                traits = get("tfttraits.json")
                r = from_game_data(planner, traits if isinstance(traits, list) else [], set_key)
                if r["units"]:
                    result, source = r, name
                    break
            except Exception:
                core.log_swallowed()
                continue
        names, costs = {}, {}
        for c in (ddragon or {}).values():
            names[c.get("id")] = c.get("name")
            costs[c.get("id")] = c.get("cost") or c.get("tier")
        if result is None:
            result, source = infer(decks, names, costs), "estimado"
        codes = codes_from_decks(decks)
        for u in result["units"]:
            if not u.get("code") and u["key"] in codes:
                u["code"] = codes[u["key"]]
            if u["key"] in names and (u["name"] == u["key"] or not u["name"]):
                u["name"] = names[u["key"]]
        data = {"set": n, "source": source, **result}
        with self.lock:
            self.data = data
            try:
                os.makedirs(self.folder, exist_ok=True)
                tmp = self._path(n) + ".tmp"
                with open(tmp, "w", encoding="utf-8") as f:
                    json.dump(data, f, ensure_ascii=False)
                os.replace(tmp, self._path(n))
            except OSError:
                pass
        return data
