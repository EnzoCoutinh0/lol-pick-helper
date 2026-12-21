"""Builds feitas pelo jogador e salvas no PC, com a situação em que cada uma vale.

Na partida, o programa escolhe sozinho a build que combina com o confronto (contra quem, contra que tipo de
dano) e mostra na janelinha; o jogador pode trocar por outra a qualquer momento. A escolha usa só o que já
se sabe na seleção de campeões (quem está no time inimigo), nunca o andamento da partida.
"""
import time
import uuid

import community
import core
import gamebuild

TAGS = {"ap": "Contra dano mágico", "ad": "Contra dano físico", "tank": "Contra tanques", "snowball": "Para acelerar o jogo"}


def _ints(v, n):
    out = []
    for x in v or []:
        try:
            x = int(x)
        except (TypeError, ValueError):
            continue
        if 0 < x < 1000000 and x not in out:
            out.append(x)
    return out[:n]


def pick_build(builds, champ, opp=None, enemies=(), dmg_of=None, tank_of=None):
    """A build salva que mais combina com a partida, ou None.

    Prioridade: contra o adversário da rota > contra alguém do time inimigo > a situação (dano mágico,
    físico ou tanques no time inimigo) > a build geral do campeão. Empate: a mais recente.
    "Para acelerar o jogo" nunca é escolhida sozinha: é o jogador quem decide usar.
    """
    dmg_of, tank_of = dmg_of or {}, tank_of or {}
    norm = core.norm
    mine = [b for b in builds or [] if norm(b.get("champion", "")) == norm(champ or "")]
    if not mine:
        return None
    enemies = [e for e in enemies or [] if e]
    ap = sum(1 for e in enemies if dmg_of.get(e) == "AP")
    ad = sum(1 for e in enemies if dmg_of.get(e) == "AD")
    tanks = sum(1 for e in enemies if tank_of.get(e))

    def score(b):
        vs = {norm(x) for x in b.get("vs") or []}
        tags = set(b.get("tags") or [])
        if "snowball" in tags and not vs:
            return -1
        s = 10 if not vs and not tags else 0
        if opp and norm(opp) in vs:
            s = max(s, 100)
        elif vs & {norm(e) for e in enemies}:
            s = max(s, 60)
        if ("ap" in tags and ap >= 3) or ("ad" in tags and ad >= 4) or ("tank" in tags and tanks >= 2):
            s = max(s, 30)
        return s
    best = max(mine, key=lambda b: (score(b), b.get("updated", 0)))
    return best if score(best) > 0 else None


class MinhasBuildsMixin:
    def _my_builds(self):
        return list(self._cfg.get("my_builds") or [])

    def my_builds(self, champ=None):
        rows = self._my_builds()
        if champ:
            rows = [b for b in rows if core.norm(b.get("champion", "")) == core.norm(champ)]
        rows.sort(key=lambda b: -b.get("updated", 0))
        for b in rows:
            b["alias"] = self._alias(b.get("champion") or "") or ""
        return {"ok": True, "data": rows, "tags": TAGS}

    def my_build_save(self, b):
        b = dict(b or {})
        champ = self._canon(str(b.get("champion") or "").strip())
        if self._id(champ) is None:
            return {"ok": False, "msg": "Escolha um campeão da lista."}
        title = str(b.get("title") or "").strip()[:80]
        if not title:
            return {"ok": False, "msg": "Dê um nome para a build."}
        items = _ints(b.get("items"), 6)
        if not items:
            return {"ok": False, "msg": "Escolha pelo menos um item."}
        vs = []
        for n in b.get("vs") or []:
            c = self._canon(str(n).strip())
            if self._id(c) is not None and c not in vs:
                vs.append(c)
        row = {"id": str(b.get("id") or "") or uuid.uuid4().hex[:12], "champion": champ, "title": title,
               "role": str(b.get("role") or "")[:10], "items": items, "starter": _ints(b.get("starter"), 4),
               "spells": _ints(b.get("spells"), 2), "runes": community.clean_runes(b.get("runes")),
               "skill_order": str(b.get("skill_order") or "")[:40], "description": str(b.get("description") or "")[:2000],
               "vs": vs[:5], "tags": [t for t in b.get("tags") or [] if t in TAGS], "updated": int(time.time())}
        with self._lock:
            rows = [x for x in self._cfg.get("my_builds") or [] if x.get("id") != row["id"]]
            rows.append(row)
            self._cfg["my_builds"] = rows[-300:]
            self._save()
        return {"ok": True, "build": row}

    def my_build_delete(self, bid):
        with self._lock:
            self._cfg["my_builds"] = [x for x in self._cfg.get("my_builds") or [] if x.get("id") != bid]
            self._save()
        if getattr(self, "_game_build", None) == bid:
            self._game_build = None
        return {"ok": True}

    def set_game_build(self, bid):
        """Troca a build mostrada na partida atual ("" volta para a escolha automática; "opgg" usa a do OP.GG)."""
        self._game_build = bid or None
        self._assist_last = None  # a próxima leitura já mostra a build nova
        return True

    def _game_build_for(self, champ, opp, enemies, opgg_build=None):
        """A build da partida: a escolhida pelo jogador, senão a automática, senão a do OP.GG."""
        rows = self._my_builds()
        names = (opgg_build or {}).get("names") or {}
        info = self._items_info() or {}
        mine = [b for b in rows if core.norm(b.get("champion", "")) == core.norm(champ or "")]
        options = [{"id": b["id"], "title": b["title"]} for b in mine]
        chosen = getattr(self, "_game_build", None)
        pick, auto = None, False
        if chosen and chosen != "opgg":
            pick = next((b for b in mine if b["id"] == chosen), None)
        if pick is None and chosen != "opgg":
            ids = {e: self._id(e) for e in enemies}
            pick = pick_build(mine, champ, opp, enemies,
                              {e: self._dmg(i) for e, i in ids.items() if i is not None},
                              {e: self._is_tank(i) for e, i in ids.items() if i is not None})
            auto = pick is not None
        if pick:
            why = ("contra " + opp) if opp and opp in (pick.get("vs") or []) else \
                ", ".join(TAGS[t] for t in pick.get("tags") or [] if t in TAGS).lower() or "sua build geral"
            return {"id": pick["id"], "title": pick["title"], "auto": auto, "why": why, "options": options,
                    "items": [{"id": i, "name": info.get(i, str(i))} for i in pick["items"]]}
        if opgg_build and opgg_build.get("core"):
            ids = list(opgg_build["core"]) + [i for g in opgg_build.get("next") or [] for i in g[:1]]
            seen = []
            for i in ids:
                if i not in seen:
                    seen.append(i)
            # troca os itens depois dos principais pelo que o time inimigo pede (corte de cura, resistência...)
            why, items = "a mais comum do campeão", seen[:6]
            try:
                cid = self._id(champ or "")
                prof = self._profiles() or {}
                me = prof.get(cid) or {}
                cls = next((t for t in me.get("tags") or [] if t in gamebuild.NEED_ITEMS["mr"]), "Fighter")
                prof_of = lambda n: prof.get(self._id(n)) if self._id(n) is not None else None
                squishy = not me.get("frontline") and cls in ("Marksman", "Mage", "Assassin", "Support")
                need_list = gamebuild.needs([self._canon(e) for e in enemies or [] if e], prof_of, {"cls": cls, "squishy": squishy})
                if need_list:
                    path = gamebuild.adapt_items(list(opgg_build["core"]), [i for g in opgg_build.get("next") or [] for i in g],
                                                 need_list, cls, self._item_tree() or {})
                    if any(p["swap"] for p in path):
                        items = [p["id"] for p in path]
                        why = "a mais comum, com itens contra o time inimigo"
            except Exception:
                core.log_swallowed()
            return {"id": "opgg", "title": "Build do OP.GG", "auto": True, "why": why, "options": options,
                    "items": [{"id": i, "name": names.get(i) or info.get(i, str(i))} for i in items]}
        return {"id": None, "title": "", "items": [], "options": options}
