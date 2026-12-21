"""Lista de campeões automática, pré-carregamento e efeito na composição."""
import json

import core
import opgg


class SelecaoMixin:
    def _source(self):
        return self._cfg.get("stats_source", "opgg")

    def _riot_key(self):
        rid = self._cfg.get("riot_id", "")
        return f"{rid}|{self._cfg.get('region', 'br1')}" if rid and "#" in rid else None

    def _opgg_updated(self):
        with self._lock:
            self._stats_rev += 1
            changed = self._apply_auto_pool()
        if changed:
            self._prefetch()

    def _my_champs(self):
        """Seus campeões: temporada e partidas do OP.GG + partidas e maestria lidas do cliente do LoL."""
        try:
            local = self._mm.games()
            mastery = dict((self._mm.data or {}).get("mastery") or {})
        except Exception:
            core.log_swallowed()
            local, mastery = [], {}
        return self._opgg.my_champions(self._riot_key(), local_games=local,
                                       ranked_only=not self._cfg.get("count_normals", True), mastery=mastery,
                                       roles_fn=self._roles)

    def _apply_auto_pool(self):
        """Monta/atualiza Seus campeões a partir do seu histórico (Riot ID e cliente do LoL). Devolve True se mudou."""
        key = self._riot_key()
        if not self._cfg.get("auto_pool", True):
            return False
        mine = self._my_champs()
        if not key and not mine:
            return False
        if not mine:
            return False
        hidden = set(self._cfg.get("hidden_auto", []))
        wanted = {}  # pos -> [entries]
        for r in mine:
            cid = r["id"]
            name = self._champs.get(cid, {}).get("name") or self._opgg.cache["champions"]["data"].get(str(cid), {}).get("name")
            if not name:
                continue
            for pos in r["positions"]:
                if f"{core.norm(name)}|{pos}" in hidden:
                    continue
                wanted.setdefault(pos, []).append({"champ": name, "comfort": r["comfort"], "auto": True,
                                                   "games": r["games"], "wins": r["wins"],
                                                   "recent": r["recent"], "recent_wins": r["recent_wins"],
                                                   "mastery": r.get("mastery")})
        by_champ = {r["id"]: r for r in mine}  # números do campeão valem em qualquer rota
        before = json.dumps(self._cfg["pool"], sort_keys=True)
        for pos, _label in core.POSITIONS:
            old = self._cfg["pool"].get(pos, [])
            keep = [e for e in old if not e.get("auto")]
            keep_ids = {self._id(e["champ"]) for e in keep}
            for e in keep:  # campeões que você pôs na lista: atualiza os números e as estrelas
                st = by_champ.get(self._id(e["champ"]))
                if st:
                    e.update({k: st[k] for k in ("games", "wins", "recent", "recent_wins")})
                    e["mastery"] = st.get("mastery")
                    if not e.get("adjusted"):  # estrelas que você clicou ficam como estão
                        e["comfort"] = st["comfort"]
            autos = [e for e in wanted.get(pos, []) if self._id(e["champ"]) not in keep_ids][:8]
            if keep or autos:
                self._cfg["pool"][pos] = keep + autos
        if json.dumps(self._cfg["pool"], sort_keys=True) != before:
            self._save()
            return True
        return False

    def _prefetch(self, only_pos=None, urgent_pos=None):
        """Pede ao OP.GG os dados dos seus campeões (em segundo plano)."""
        if self._source() != "opgg":
            # sem estatísticas do OP.GG: ainda assim lê o seu perfil para montar e qualificar Seus campeões
            self._opgg.want({}, self._cfg.get("riot_id", ""), self._cfg.get("region", "br1"), urgent=True)
            return
        if urgent_pos in opgg.POS_OPGG:  # seleção começou: primeiro a rota que você vai jogar
            ids = [self._id(c["champ"]) for c in core.pool_champs(self._cfg, urgent_pos)]
            self._opgg.want({urgent_pos: ids}, urgent=True)
        by_pos = {}
        for pos, champs in self._cfg["pool"].items():
            if only_pos and pos != only_pos:
                continue
            by_pos[pos] = [self._id(c["champ"]) for c in champs]
        self._opgg.want(by_pos, self._cfg.get("riot_id", ""), self._cfg.get("region", "br1"))

    def _dmg(self, cid):
        """'AP', 'AD' ou None, pelo perfil oficial do campeão (Data Dragon)."""
        info = (self._champs.get(cid) or {}).get("info") or {}
        if not info:
            return None
        return "AP" if info.get("magic", 0) > info.get("attack", 0) else "AD"

    def _is_tank(self, cid):
        return "Tank" in ((self._champs.get(cid) or {}).get("tags") or [])

    def _comp_effect(self, cid, ally_ids):
        """Bônus ou penalidade pela composição do seu time (dano físico/mágico e linha de frente)."""
        dm = [self._dmg(a) for a in ally_ids]
        ad, ap = dm.count("AD"), dm.count("AP")
        me = self._dmg(cid)
        pts, why = 0.0, []
        if me and ad - ap >= 2:
            pts += 2.0 if me == "AP" else -1.0
            why.append(f"seu time tem {ad} de dano físico" + (": um mágico equilibra" if me == "AP" else ""))
        elif me and ap - ad >= 2:
            pts += 2.0 if me == "AD" else -1.0
            why.append(f"seu time tem {ap} de dano mágico" + (": um físico equilibra" if me == "AD" else ""))
        if len(ally_ids) >= 2 and not any(self._is_tank(a) for a in ally_ids) and self._is_tank(cid):
            pts += 1.5
            why.append("seu time ainda não tem linha de frente")
        return pts, why

    MODE_LABEL = {"aram": "ARAM", "mayhem": "ARAM: Caos", "arena": "Arena", "sr": "Summoner's Rift",
                  "other": "Modo especial", "tft": "TFT"}

    # campeões com controle de grupo forte e confiável (atordoar, prender, arremessar...)
    CC_ALIASES = set("""Leona Nautilus Thresh Blitzcrank Alistar Rell Amumu Malphite Sejuani Zac Rakan Maokai Ornn Sion
        Lissandra Annie Morgana Lux Veigar Ashe Varus Leblanc Ahri Galio TwistedFate Taric Braum Nami Zyra Seraphine Neeko
        Vi JarvanIV Rammus Skarner Poppy Warwick XinZhao Hecarim Diana Kennen Orianna Syndra Swain Pantheon Renekton
        Gragas Nunu Volibear Shen Gnar KSante TahmKench Bard Pyke Fiddlesticks Xerath Zoe Vex Hwei Aurora Sett Nasus
        Jax Irelia Riven Cassiopeia Karma Lulu Janna Milio Renata Yuumi Elise Rengar Zeri Jinx Caitlyn Sona Ivern Briar
        Ambessa Mel MonkeyKing""".split())

    # itens contra time cheio de dano mágico (AP) ou físico (AD), por classe do seu campeão
    COUNTER_ITEMS = {
        "AP": {"Marksman": [3139, 3091, 3156, 3111], "Fighter": [3156, 3065, 3091, 3111], "Tank": [4401, 2504, 3065, 3111],
               "Mage": [3102, 3111], "Assassin": [3156, 3814, 3111], "Support": [3222, 3190, 3111]},
        "AD": {"Marksman": [3026, 6333, 3047], "Fighter": [6333, 3143, 3053, 3047], "Tank": [3143, 3110, 3075, 3047],
               "Mage": [3157, 3047], "Assassin": [3026, 6333, 3047], "Support": [3109, 3047]},
    }
