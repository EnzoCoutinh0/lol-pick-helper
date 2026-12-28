"""Recomendação na seleção: composição, duplas, ARAM e Arena."""
import threading
import time
import urllib.error
import urllib.request
import urllib.parse

import core
import gamebuild
import gamerunes
import mymatches
import opgg
import profiles


class RecomendacaoMixin:
    def _comp_report(self, my_id, ally_ids, enemy_ids, position, cfg, taken):
        """Avisos sobre o seu time (dano, linha de frente, controle) e itens contra o time inimigo."""
        team = [i for i in ally_ids + ([my_id] if my_id else []) if i is not None]
        warn, fix = [], []
        if len(team) >= 3:
            dm = [self._dmg(i) for i in team]
            ad, ap = dm.count("AD"), dm.count("AP")
            if ap == 0:
                warn.append({"k": "ad", "text": f"Seu time está só com dano físico ({ad} campeões). Fica fácil para o inimigo montar armadura."})
                fix.append("AP")
            elif ad == 0:
                warn.append({"k": "ap", "text": f"Seu time está só com dano mágico ({ap} campeões). Fica fácil para o inimigo montar resistência mágica."})
                fix.append("AD")
            if not any(self._is_tank(i) for i in team):
                warn.append({"k": "tank", "text": "Seu time ainda não tem linha de frente (um tanque para iniciar e segurar dano)."})
                fix.append("Tank")
            cc = sum(1 for i in team if self._has_cc(i))
            if cc <= 1:
                warn.append({"k": "cc", "text": f"Pouco controle de grupo no seu time ({cc}). Lutas em equipe ficam difíceis."})
                fix.append("CC")
        suggest = []
        if fix and not (my_id and len(team) == 5):
            for c in sorted(core.pool_champs(cfg, position), key=lambda c: -float(c.get("comfort", 3))):
                i = self._id(c["champ"])
                if i is None or i in taken:
                    continue
                solves = [f for f in fix if (f == "AP" and self._dmg(i) == "AP") or (f == "AD" and self._dmg(i) == "AD")
                          or (f == "Tank" and self._is_tank(i)) or (f == "CC" and self._has_cc(i))]
                if solves:
                    label = {"AP": "dano mágico", "AD": "dano físico", "Tank": "linha de frente", "CC": "controle"}
                    suggest.append({**self._champ_obj(self._champs[i]["name"]), "solves": [label[f] for f in solves]})
                if len(suggest) >= 3:
                    break
        enemy = [self._dmg(i) for i in enemy_ids if i is not None]
        items = None
        if len(enemy) >= 3:
            e_ap, e_ad = enemy.count("AP"), enemy.count("AD")
            heavy = "AP" if e_ap >= max(3, len(enemy) - 1) else "AD" if e_ad >= max(3, len(enemy) - 1) else None
            if heavy:
                ref = my_id
                tags = (self._champs.get(ref) or {}).get("tags") or ["Fighter"]
                cls = next((t for t in tags if t in self.COUNTER_ITEMS[heavy]), "Fighter")
                names = self._items_info()
                ids = [i for i in self.COUNTER_ITEMS[heavy][cls] if not names or i in names]
                if names and len(ids) < 2:  # itens da lista saíram do jogo: completa pelo atributo do item
                    ids += self._defense_items("mr" if heavy == "AP" else "armor", exclude=ids)[:3 - len(ids)]
                items = {"heavy": heavy, "count": e_ap if heavy == "AP" else e_ad, "of": len(enemy), "cls": cls,
                         "items": [{"id": i, "name": names.get(i, str(i))} for i in ids]}
        prof = self._profiles()
        teams = None
        if prof and (len(team) >= 2 or len([i for i in enemy_ids if i is not None]) >= 2):
            teams = {"mine": profiles.team_analysis([prof.get(i) for i in team]),
                     "enemy": profiles.team_analysis([prof.get(i) for i in enemy_ids if i is not None])}
        return {"warnings": warn, "suggest": suggest, "items": items, "teams": teams}

    def _defense_items(self, stat, exclude=()):
        """Itens completos do Summoner's Rift que dão `stat` (mr ou armor), do mais caro para o mais barato."""
        tree = self._item_tree() or {}
        rows = [(it.get("total", 0), i) for i, it in tree.items()
                if i not in exclude and not it.get("into") and (it.get("stats") or {}).get(stat)
                and it.get("total", 0) >= 2200 and it.get("buy", True)]
        return [i for _t, i in sorted(rows, reverse=True)]

    # quem inicia lutas de forma confiável (complementa o perfil lido dos textos do jogo)
    ENGAGE_ALIASES = set("""Leona Nautilus Malphite Amumu Sejuani Zac Rell Alistar Rakan JarvanIV Vi Hecarim Ornn Sion
        Gragas Maokai MonkeyKing Diana Kennen Galio Lissandra Sett Gnar Shen Rammus Skarner Volibear Thresh Blitzcrank
        Kled Annie Seraphine Orianna Nocturne Poppy KSante Braum TahmKench Pyke Nunu Warwick XinZhao Rengar
        Kayn Briar Belveth Aurora Ambessa Mel Yasuo Yone Lillia Neeko Fiddlesticks Zyra Camille Irelia Renekton""".split())

    NEED_LABEL = {'engage': 'inicia as lutas que o seu time não tem quem comece', 'front': 'vira a linha de frente do time', 'ap': 'traz o dano mágico que falta', 'ad': 'traz o dano físico que falta', 'cc': 'soma controle de grupo', 'antidive': 'aguenta e trava quem mergulha', 'antipoke': 'entra rápido e pune o poke', 'burst': 'explode os carregadores sem proteção', 'tankshred': 'tem dano sustentado contra os tanques', 'pick': 'pega alvos que não conseguem fugir', 'disengage': 'afasta ou pune o engage inimigo', 'armor': 'aguenta bem o dano físico'}

    def _lost_picks(self, cfg, position, enemies, allies, banned, s):
        """Campeões da sua lista que foram banidos ou escolhidos, com parecidos que ainda estão livres."""
        taken = {}
        for n in banned:
            taken[core.norm(n)] = "banido"
        for n in enemies:
            taken[core.norm(n)] = "escolhido pelo inimigo"
        for n in allies:
            taken.setdefault(core.norm(n), "escolhido por um aliado")
        if not taken:
            return []
        pool = sorted(core.pool_champs(cfg, position), key=lambda c: -float(c.get("comfort", 3)))[:6]
        owned = {self._id(n) for n in s.get("owned") or []} - {None}
        pool_ids = {self._id(c["champ"]) for c in core.pool_champs(cfg, position)} - {None}
        out_ids = {i for i in (self._id(n) for n in enemies + allies + banned) if i is not None}
        out = []
        for c in pool:
            why = taken.get(core.norm(c["champ"]))
            cid = self._id(c["champ"])
            if not why or cid is None:
                continue
            sim = self.similar_champs(cid, position, exclude=out_ids | {cid},
                                      prefer=pool_ids)
            sim = [i for i in sim if not owned or i in owned] or sim
            out.append({**self._champ_obj(self._champs[cid]["name"]), "why": why,
                        "similar": [{**self._champ_obj(self._champs[i]["name"]), "inPool": i in pool_ids} for i in sim]})
        return out[:3]

    def similar_champs(self, cid, position, exclude=(), limit=3, prefer=()):
        """Campeões parecidos (classe, tipo de dano, alcance e estilo) que jogam na mesma rota."""
        prof = self._profiles()
        base = prof.get(cid) or prof.get(str(cid))
        if not base:
            return []
        flags = ("engage", "poke", "dive", "pick", "peel", "frontline", "carry", "split")
        op = opgg.POS_OPGG.get(position)
        meta = (self._opgg.cache.get("meta") or {}).get("data") or {}
        mstats = (self._opgg.cache.get("meta_stats") or {}).get("data") or {}
        bt = set(base.get("tags") or [])
        rows = []
        for k, p in prof.items():
            try:
                i = int(k)
            except (TypeError, ValueError):
                continue
            if i == cid or i in exclude or i not in self._champs:
                continue
            if op:
                if (meta.get(str(i)) or {}).get(op, 0) < 0.08 and position not in (self._roles(i) or []):
                    continue
            t = set(p.get("tags") or [])
            sc = 2.5 * len(bt & t) / max(1, len(bt | t))
            sc += 1.2 if p.get("dmg") == base.get("dmg") else 0
            sc += 0.8 if bool(p.get("ranged")) == bool(base.get("ranged")) else -0.5
            sc += 0.5 * sum(1 for f in flags if bool(p.get(f)) == bool(base.get(f)) and base.get(f))
            st = ((mstats.get(str(i)) or {}).get(op) or {}) if op else {}
            sc += {0: 0.6, 1: 0.5, 2: 0.3, 3: 0.1}.get(st.get("tier"), 0)
            sc += 1.0 if i in prefer else 0
            rows.append((sc, i))
        rows.sort(reverse=True)
        return [i for _s, i in rows[:limit]]

    @staticmethod
    def _game_plan(allies, enemy, names):
        """Análise estratégica dos dois times (regras): como o seu time ganha e com o que tomar cuidado."""
        if len(enemy) < 3 and len(allies) < 3:
            return []
        cnt = lambda ps, k: [p for p in ps if p.get(k)]
        plan = []
        a_eng, e_eng = cnt(allies, "engage"), cnt(enemy, "engage")
        a_poke, e_poke = cnt(allies, "poke"), cnt(enemy, "poke")
        a_carry, e_carry = cnt(allies, "carry"), cnt(enemy, "carry")
        e_dive, e_split = cnt(enemy, "dive"), cnt(enemy, "split")
        a_front, e_front = cnt(allies, "frontline"), cnt(enemy, "frontline")
        if len(e_poke) >= 2 and a_eng:
            plan.append(("vantagem", f"O time deles quer lutar de longe ({names(e_poke)}). Com {names(a_eng)}, forcem lutas rápidas antes que o poke desgaste vocês."))
        if len(a_poke) >= 2 and len(e_eng) >= 2:
            plan.append(("plano", f"Vocês têm poke ({names(a_poke)}). Desgastem antes dos objetivos e recuem quando {names(e_eng)} tentar iniciar."))
        if len(e_dive) >= 2:
            plan.append(("cuidado", f"{names(e_dive)} mergulham na linha de trás: fiquem perto de quem carrega o dano e guardem controle para eles."))
        if len(a_carry) >= 2 and len(a_carry) > len(e_carry):
            plan.append(("plano", "O seu time fica mais forte com itens: evitem lutas arriscadas no começo e foquem em farm e objetivos seguros."))
        elif len(e_carry) >= 2 and len(e_carry) > len(a_carry):
            plan.append(("plano", "O time inimigo cresce com itens: aproveitem o começo do jogo para pressionar e pegar objetivos cedo."))
        if e_split:
            plan.append(("cuidado", f"{names(e_split)} pressiona sozinho nas rotas laterais: alguém precisa responder sem deixar o time em desvantagem."))
        if not a_front and len(allies) >= 3:
            plan.append(("cuidado", "Sem linha de frente no seu time: evitem lutas de frente e procurem pegar alvos isolados."))
        if not e_front and len(enemy) >= 3:
            plan.append(("vantagem", "O inimigo não tem linha de frente: qualquer iniciação boa chega direto nos carregadores deles."))
        immobile = [p for p in enemy if p.get("carry") and not p.get("dash")]
        if immobile:
            plan.append(("vantagem", f"{names(immobile)} não tem como fugir: controle de longa distância decide as lutas."))
        return [{"kind": k, "text": t} for k, t in plan[:5]]

    def _duo_partner(self, s, position):
        """(id, posição) do aliado que joga junto com você na rota (ADC + suporte, jungle + mid/top)."""
        want = self.DUO_OF.get(position)
        if not want:
            return None
        cands = [(tp.get("champ"), tp.get("position")) for tp in s.get("team_picks") or [] if not tp.get("me")]
        cands += list((s.get("ally_positions") or {}).items())
        for name, pos in cands:
            if core.POS_ALIASES.get(pos, pos) == want:
                cid = self._id(self._canon(name or ""))
                if cid is not None:
                    return cid, want
        return None

    def _duo_syn(self, pid, ppos, pos):
        """Quem combina com o parceiro de rota (OP.GG), buscado em segundo plano: {id: (vitória, jogos)} ou None."""
        cache = getattr(self, "_synx", None)
        if cache is None:
            cache = self._synx = {}
        key = (pid, ppos, pos)
        hit = cache.get(key)  # (quando, dados): vale 12 h; uma falha tenta de novo em 5 min
        if hit is not None and time.time() - hit[0] < (12 * 3600 if hit[1] else 300):
            return hit[1] or None
        cache[key] = (time.time(), {})

        def run():
            try:
                rows = self._opgg.synergy_list(pid, ppos, pos)
                cache[key] = (time.time(), {r["id"]: (float(r["win_rate"] or 0), int(r["play"] or 0))
                                            for r in rows if r.get("win_rate")})
            except Exception:
                cache[key] = (time.time(), {})
                core.log_swallowed()
            with self._lock:
                self._stats_rev += 1
        if pos in opgg.POS_OPGG and ppos in opgg.POS_OPGG:
            threading.Thread(target=run, daemon=True).start()
        return None

    def _comp_pick(self, position, enemy_ids, ally_ids, taken, owned_ids, cfg, duo=None, ranked=None):
        """Melhor campeão contra a composição inimiga e para o que falta no seu time:
        o melhor da sua lista e o melhor no geral (ideias fora da lista), com os motivos."""
        prof = self._profiles()
        enemy_ids = [i for i in enemy_ids if i is not None]
        ally_ids = [i for i in ally_ids if i is not None]
        if not prof or not (enemy_ids or ally_ids or duo):
            return None
        alias = lambda i: (self._champs.get(i) or {}).get("alias") or ""
        P = lambda i: prof.get(i) or prof.get(str(i))
        eng = lambda i: bool((P(i) or {}).get("engage")) or alias(i) in self.ENGAGE_ALIASES
        allies = [p for p in (P(i) for i in ally_ids) if p]
        enemy = [p for p in (P(i) for i in enemy_ids) if p]
        names = lambda ps: ", ".join(p["name"] for p in ps[:3])
        needs = []   # (chave, peso, texto, teste(perfil, id))
        if len(ally_ids) >= 2 and not any(eng(i) for i in ally_ids):
            needs.append(("engage", 3.0, "seu time não tem engage (ninguém para começar as lutas)",
                          lambda p, i: eng(i)))
        if len(allies) >= 2 and not any(p["frontline"] for p in allies):
            needs.append(("front", 2.5, "seu time não tem linha de frente",
                          lambda p, i: p["frontline"]))
        if len(allies) >= 3:
            ad = sum(1 for p in allies if p["dmg"] == "AD")
            ap = sum(1 for p in allies if p["dmg"] == "AP")
            if ap == 0 and ad >= 3:
                needs.append(("ap", 2.0, f"seu time tem {ad} campeões de dano físico e nenhum mágico",
                              lambda p, i: p["dmg"] in ("AP", "misto")))
            elif ad == 0 and ap >= 3:
                needs.append(("ad", 2.0, f"seu time tem {ap} campeões de dano mágico e nenhum físico",
                              lambda p, i: p["dmg"] in ("AD", "misto")))
            if sum(1 for p in allies if p["hard"]) <= 1:
                needs.append(("cc", 1.5, "seu time tem pouco controle de grupo",
                              lambda p, i: len(p["hard"]) >= 2))
        if enemy:
            dive = [p for p in enemy if p["dive"]]
            poke = [p for p in enemy if p["poke"]]
            front = [p for p in enemy if p["frontline"]]
            immobile = [p for p in enemy if p["carry"] and not p["dash"]]
            e_eng = [p for p in enemy if p["engage"]]
            if len(dive) >= 2:
                needs.append(("antidive", 1.5, f"o inimigo mergulha ({names(dive)}): controle e resistência ajudam",
                              lambda p, i: p["frontline"] or p["peel"] or len(p["hard"]) >= 2))
            if len(poke) >= 2:
                needs.append(("antipoke", 2.0, f"o inimigo tem poke ({names(poke)}): quem entra rápido na luta pune",
                              lambda p, i: eng(i) or p["dive"]))
            if len(enemy) >= 3 and not front:
                needs.append(("burst", 1.5, "o inimigo não tem linha de frente: dano explosivo e mergulho pegam os carregadores",
                              lambda p, i: p["dive"] or "Assassin" in p["tags"] or (p["dmg"] == "AP" and "Mage" in p["tags"])))
            elif len(front) >= 2:
                needs.append(("tankshred", 1.0, f"o inimigo tem {len(front)} tanques/lutadores ({names(front)}): dano sustentado vai melhor",
                              lambda p, i: p["carry"] or p["split"] or ("Fighter" in p["tags"] and not p["frontline"])))
            if immobile:
                needs.append(("pick", 1.0, f"{names(immobile)} não tem como fugir: controle de longa distância ou mergulho pega",
                              lambda p, i: p["pick"] or p["dive"]))
            if len(e_eng) >= 2:
                needs.append(("disengage", 1.0, f"o inimigo inicia lutas ({names(e_eng)}): quem afasta ou pune o engage ajuda",
                              lambda p, i: p["peel"] or p["poke"] or (p["frontline"] and len(p["hard"]) >= 2)))
            e_ad = sum(1 for p in enemy if p["dmg"] == "AD")
            if len(enemy) >= 3 and e_ad / len(enemy) >= 0.8:
                needs.append(("armor", 0.8, "o inimigo é quase todo dano físico: tanques com armadura aguentam bem",
                              lambda p, i: p["frontline"]))
        op = opgg.POS_OPGG.get(position)
        meta = (self._opgg.cache.get("meta") or {}).get("data") or {}
        mstats = (self._opgg.cache.get("meta_stats") or {}).get("data") or {}
        lane = self._opgg.guess_lane_opponent(enemy_ids, position) if op else None
        lane_vs = ((self._opgg.cache.get("matchups") or {}).get(f"{lane}:{position}") or {}).get("vs") or {} if lane else {}
        pool = {}
        for c in core.pool_champs(cfg, position):
            i = self._id(c["champ"])
            if i is not None:
                pool[i] = max(pool.get(i, 0), float(c.get("comfort", 3)))
        cands = set(pool)
        if op:
            cands |= {int(k) for k, v in meta.items() if (v or {}).get(op, 0) >= 0.15
                      and ((mstats.get(k) or {}).get(op) or {}).get("tier") in (0, 1, 2, 3)}
        lane_name = (self._champs.get(lane) or {}).get("name") if lane else None
        syn, duo_name = None, None
        if duo and op:
            syn = self._duo_syn(duo[0], duo[1], position)
            duo_name = (self._champs.get(duo[0]) or {}).get("name")
            if syn:  # os que mais combinam com o parceiro também entram como ideia
                best = sorted(((w, g, i) for i, (w, g) in syn.items() if g >= 300), reverse=True)[:8]
                cands |= {i for _w, _g, i in best if (meta.get(str(i)) or {}).get(op, 0) >= 0.08}
        rows = []
        for cid in cands:
            if cid in taken or cid not in self._champs:
                continue
            p = P(cid)
            if not p:
                continue
            parts, why = {}, []
            for key, wgt, text, test in needs:
                try:
                    ok = test(p, cid)
                except (KeyError, TypeError):
                    ok = False
                if ok:
                    parts[key] = wgt
                    why.append(self.NEED_LABEL.get(key, text))
            st = (mstats.get(str(cid)) or {}).get(op) if op else None
            if st and st.get("wr"):
                g = st.get("play") or 0
                wr = (st["wr"] * g + 0.5 * 3000) / (g + 3000)
                parts["meta"] = (wr - 0.5) * 100 * 0.8
            rec = lane_vs.get(str(cid))
            if rec and rec[0] >= 150:
                g2, w_opp = rec
                mine = 1 - w_opp / g2
                adj = (mine * g2 + 0.5 * 400) / (g2 + 400)
                parts["lane"] = (adj - 0.5) * 100 * 0.9
                if abs(mine - 0.5) >= 0.02:
                    why.append(f"{'ganha' if mine > 0.5 else 'perde'} de {lane_name} na rota ({mine * 100:.0f}% em {g2:,} jogos)".replace(",", "."))
            if syn and cid in syn and syn[cid][1] >= 100:
                w2, g2 = syn[cid]
                adj = (w2 * g2 + 0.5 * 300) / (g2 + 300)
                parts["duo"] = max(-4.0, min(4.0, (adj - 0.5) * 100 * 0.8))
                if w2 >= 0.51:
                    why.append(f"combina com {duo_name} ({w2 * 100:.0f}% de vitória juntos)")
                elif w2 <= 0.48:
                    why.append(f"combina pouco com {duo_name} ({w2 * 100:.0f}% juntos)")
            cmf = pool.get(cid, 0)
            if cmf:
                parts["comfort"] = (cmf - 3) * 0.8
            rows.append({"cid": cid, "score": round(sum(parts.values()), 2), "parts": parts, "why": why,
                         "inPool": bool(cmf), "comfort": cmf, "tier": (st or {}).get("tier"),
                         "owned": (cid in owned_ids) if owned_ids else True})
        rows.sort(key=lambda r: -r["score"])

        def out(r):
            name = self._champs[r["cid"]]["name"]
            return {**self._champ_obj(name), "score": r["score"], "why": r["why"][:4], "inPool": r["inPool"],
                    "comfort": r["comfort"], "tier": r["tier"], "owned": r["owned"],
                    "fits": len([k for k in r["parts"] if k not in ("meta", "lane", "comfort", "duo")]),
                    "duo": round(r["parts"].get("duo", 0), 1)}
        if ranked:
            # a coluna da sua lista segue a mesma ordem e a mesma nota da recomendação principal (logo abaixo),
            # com os motivos de composição de cada um: as duas partes da tela nunca discordam
            by_cid = {r["cid"]: r for r in rows}
            mine = []
            for champ, score in ranked[:3]:
                cid = self._id(champ)
                if cid is None or cid not in self._champs:
                    continue
                r = by_cid.get(cid) or {"cid": cid, "score": 0, "parts": {}, "why": [], "inPool": True,
                                        "comfort": pool.get(cid, 0), "tier": None, "owned": True}
                mine.append({**out(r), "score": round(score, 2)})
        else:
            mine = [out(r) for r in rows if r["inPool"] and r["owned"]][:3]
        overall = [out(r) for r in rows if not r["inPool"]][:4]
        if not (mine or overall):
            return None
        plan = self._game_plan(allies, enemy, names)
        return {"needs": [n[2] for n in needs], "lane": lane_name, "mine": mine, "overall": overall, "plan": plan,
                "duo": duo_name, "duoPos": core.POS_LABEL.get(duo[1], "") if duo else ""}

    def _patch_mine(self):
        """Campeões da sua lista que mudaram no patch mais recente (para o aviso na tela inicial)."""
        st = getattr(self, "_ph", None)
        if st is None:
            self.patch_history()  # carrega do disco ou monta em segundo plano
            st = self._ph
        data = st.get("data") or {}
        pool = tuple(sorted({c["champ"] for l in self._cfg["pool"].values() for c in l}))
        key = (data.get("t"), pool, self._cfg.get("patch_alert_seen"))
        if getattr(self, "_pm_key", None) == key:
            return self._pm_val
        self._pm_key, self._pm_val = key, None
        if data.get("patches"):
            hist = self.patch_history().get("patches") or []
            if not hist:
                return None
            last = hist[0]
            mine = [{"name": c["name"], "alias": c.get("alias"), "verdict": c["verdict"]} for c in last["champs"] if c["mine"]]
            if mine and self._cfg.get("patch_alert_seen") != last["v"]:
                self._pm_val = {"v": last["v"], "champs": mine}
        return self._pm_val

    def patch_alert_seen(self, v):
        with self._lock:
            self._cfg["patch_alert_seen"] = v
            self._save()
        return True

    def _me_summary_cached(self):
        key = (self._opgg.rev, self._riot_key(), time.strftime("%Y-%m-%d %H"))
        if getattr(self, "_me_key", None) != key:
            try:
                self._me_val = self._me_summary()
            except Exception:
                core.log_swallowed()
                self._me_val = None
            self._me_key = key
        return self._me_val

    def _me_summary(self):
        """Sequência de vitórias/derrotas, quem está ganhando hoje, desafio da semana e campeões para aprender."""
        import datetime as _dt
        def when(g):
            try:
                return _dt.datetime.fromisoformat(str(g.get("ts", "")).replace("Z", "+00:00")).astimezone()
            except ValueError:
                return None
        epoch = _dt.datetime(1970, 1, 1, tzinfo=_dt.timezone.utc)  # fromtimestamp(0).astimezone() dá erro no Windows
        # ordem pela data de verdade (texto em formatos diferentes ordenava errado)
        games = sorted(self._opgg.my_games(self._riot_key()), key=lambda g: when(g) or epoch, reverse=True)
        if not games:
            return None
        now = _dt.datetime.now().astimezone()
        streak_kind, streak = None, 0
        for g in games:
            k = "win" if g.get("win") else "loss"
            if streak_kind in (None, k):
                streak_kind, streak = k, streak + 1
            else:
                break
        today = {}
        for g in games:
            t = when(g)
            if t and t.date() == now.date():
                r = today.setdefault(g["champ"], [0, 0])
                r[0] += 1
                r[1] += 1 if g.get("win") else 0
        hot = [{**self._champ_obj(self._champs[c]["name"]), "games": n, "wins": w}
               for c, (n, w) in sorted(today.items(), key=lambda kv: (-kv[1][1], -kv[1][0])) if w and c in self._champs][:3]
        # desafio da semana: o seu campeão mais jogado, 5 partidas desde segunda com 55% ou mais
        counts = {}
        for g in games:
            counts[g["champ"]] = counts.get(g["champ"], 0) + 1
        main = max(counts, key=counts.get)
        monday = (now - _dt.timedelta(days=now.weekday())).replace(hour=0, minute=0, second=0, microsecond=0)
        wk = [g for g in games if g["champ"] == main and (when(g) or epoch) >= monday]
        challenge = None
        if main in self._champs:
            wins = sum(1 for g in wk if g.get("win"))
            challenge = {**self._champ_obj(self._champs[main]["name"]), "goal": 5, "target": 55, "games": len(wk), "wins": wins,
                         "wr": round(wins / len(wk) * 100) if wk else 0}
        # campeões para aprender: mesma classe e rota dos seus principais, fortes no patch, que você ainda não joga
        stats = (self._opgg.cache.get("meta_stats") or {}).get("data") or {}
        mine_ids = set(counts) | {self._id(c["champ"]) for l in self._cfg["pool"].values() for c in l}
        pos_count = {}
        for g in games:
            pos_count[g["pos"]] = pos_count.get(g["pos"], 0) + 1
        learn = []
        if stats and pos_count:
            main_pos = max(pos_count, key=pos_count.get)
            op = opgg.POS_OPGG.get(main_pos)
            tags = set((self._champs.get(main) or {}).get("tags") or [])
            cands = []
            for cid_s, per in stats.items():
                cid = int(cid_s)
                st = per.get(op) or {}
                if cid in mine_ids or cid not in self._champs or not st.get("tier") or st["tier"] > 2:
                    continue
                same = len(tags & set(self._champs[cid].get("tags") or []))
                cands.append((same, -st["tier"], st.get("wr") or 0, cid, st))
            cands.sort(reverse=True)
            for same, _t, wr, cid, st in cands[:3]:
                learn.append({**self._champ_obj(self._champs[cid]["name"]), "pos": main_pos,
                              "posLabel": core.POS_LABEL.get(main_pos, main_pos), "tier": st["tier"],
                              "wr": round((wr or 0) * 100, 1), "similar": bool(same)})
        return {"streak": {"kind": streak_kind, "n": streak}, "hot": hot, "challenge": challenge, "learn": learn,
                "mainName": self._champs.get(main, {}).get("name")}

    DUO_OF = {"bottom": "utility", "utility": "bottom", "middle": "jungle", "top": "jungle", "jungle": "middle"}

    def duo_synergy(self, champ, my_pos, syn_pos):
        """Quem combina com um campeão numa posição (OP.GG). Marca quem está na sua lista."""
        cid = self._id(champ)
        my_pos, syn_pos = core.POS_ALIASES.get(my_pos, my_pos), core.POS_ALIASES.get(syn_pos, syn_pos)
        if cid is None or my_pos not in opgg.POS_OPGG or syn_pos not in opgg.POS_OPGG:
            return {"ok": False, "msg": "Campeão ou posição desconhecidos."}
        try:
            rows = self._opgg.synergy_list(cid, my_pos, syn_pos)
        except (opgg.OPGGError, urllib.error.URLError, OSError, ValueError) as e:
            return {"ok": False, "msg": f"Não consegui buscar as duplas ({e})."}
        mine = {self._canon(c["champ"]) for c in self._cfg["pool"].get(syn_pos, [])}
        tier = {0: "OP", 1: "S", 2: "A", 3: "B", 4: "C"}
        out = []
        for r in rows:
            name = (self._champs.get(r["id"]) or {}).get("name")
            if name:
                out.append({**self._champ_obj(name), "win_rate": r["win_rate"], "play": r["play"],
                            "tier": tier.get(r["tier"], ""), "mine": name in mine})
        return {"ok": True, "champ": self._canon(champ), "rows": out[:10]}

    def matchup_insights(self, champ, opp, pos):
        """Dica do confronto e em que fase da partida cada um é mais forte (taxa de vitória por duração)."""
        a, b = self._id(champ), self._id(opp)
        pos = core.POS_ALIASES.get(pos, pos)
        if a is None or b is None:
            return {"ok": False}
        prof = self._profiles()
        guide = profiles.matchup_guide(prof.get(a), prof.get(b)) if prof else None
        if pos not in opgg.POS_OPGG:
            return {"ok": bool(guide), "guide": guide, "mine": [], "theirs": []}
        try:
            mine = self._opgg.matchup_detail(a, b, pos)
            theirs = self._opgg.matchup_detail(b, a, pos)
        except (opgg.OPGGError, urllib.error.URLError, OSError, ValueError):
            return {"ok": bool(guide), "guide": guide, "mine": [], "theirs": []}
        return {"ok": True, "tip": mine.get("tip"), "style": mine.get("style"), "guide": guide,
                "mine": mine.get("game_lengths") or [], "theirs": theirs.get("game_lengths") or []}

    def game_runes(self, champ, pos, allies=(), enemies=(), opp=None):
        """Runa principal para esta partida, olhando os dois times, com o porquê (ver gamerunes.py)."""
        a = self._id(champ)
        pos = core.POS_ALIASES.get(pos, pos)
        if a is None or pos not in opgg.POS_OPGG:
            return {"ok": False}
        b = self._id(opp) if opp else None
        try:
            side = self._opgg.matchup_detail(a, b, pos) if b is not None and b != a else self._opgg.champion_page(a, pos)
        except (opgg.OPGGError, urllib.error.URLError, OSError, ValueError):
            return {"ok": False}
        tags = lambda n: (self._champs.get(self._id(n)) or {}).get("tags") or [] if self._id(n) is not None else []
        prof = self._profiles() or {}
        ranged = lambda n: bool((prof.get(self._id(n)) or {}).get("ranged")) if self._id(n) is not None else False
        enemies = [e for e in enemies or [] if e]
        allies = [x for x in allies or [] if x and core.norm(x) != core.norm(champ)]
        kname = lambda k: (self._extras.get("runes", {}).get(k) or {}).get("name") or str(k)
        ctx = {"me": self._canon(champ), "opp": self._canon(opp) if opp else "", "name": kname,
               "enemy_tanks": sum(1 for e in enemies if "Tank" in tags(e)),
               "enemy_assassins": sum(1 for e in enemies if "Assassin" in tags(e)),
               "enemy_burst": sum(1 for e in enemies if "Mage" in tags(e)) // 2,
               "me_ranged": ranged(champ), "opp_ranged": ranged(opp) if opp else False,
               "me_frontline": bool({"Tank", "Fighter"} & set(tags(champ))),
               "ally_frontline": sum(1 for x in allies if {"Tank", "Fighter"} & set(tags(x)))}
        res = gamerunes.choose(side.get("rune_pages") or [], ctx)
        if not res:
            return {"ok": False}
        return {"ok": True, **res, "page": self._decorate(res["page"]), "enemies": len(enemies)}

    def game_build(self, champ, pos, allies=(), enemies=()):
        """Build para esta partida, olhando os dois times, com o porquê (ver gamebuild.py): o caminho certo
        quando o campeão tem mais de um (ex.: Kayn azul ou vermelho) e os itens que o time inimigo pede."""
        cid = self._id(champ)
        pos = core.POS_ALIASES.get(pos, pos)
        if cid is None:
            return {"ok": False}
        prof = self._profiles() or {}
        prof_of = lambda n: prof.get(self._id(n)) if self._id(n) is not None else None
        name = self._canon(champ)
        enemies = [self._canon(e) for e in enemies or [] if e]
        allies = [self._canon(x) for x in allies or [] if x and core.norm(x) != core.norm(champ)]
        if not enemies:
            return {"ok": False}
        # 1) o caminho (só para quem tem estilos bem diferentes nas builds dos melhores jogadores)
        d = self._shared("builds")
        rows = ((d or {}).get("champions") or {}).get(str(cid), {}).get("builds") or []
        mine = [b for b in rows if self.STYLE_POS.get(b.get("pos"), b.get("pos")) == pos]
        if not mine and pos not in opgg.POS_OPGG:  # sem rota: a rota mais jogada do campeão
            top = max(rows, key=lambda b: b.get("games", 0), default=None)
            mine = [b for b in rows if top and b.get("pos") == top.get("pos")]
        # só os estilos de verdade do campeão: nada de Akali AD ou Ezreal AP por causa de poucas partidas
        me = prof.get(cid) or {}
        mdmg, mtags = me.get("dmg") or self._dmg(cid), me.get("tags") or (self._champs.get(cid) or {}).get("tags")
        if name not in gamebuild.FORMS:
            mine = [b for b in mine if b.get("main") or (b.get("share", 0) >= 0.15 and not self.exotic_kind(b.get("style"), mdmg, mtags))]
        res = gamebuild.choose(name, mine, gamebuild.context(enemies, allies + [name], prof_of))
        # 2) os itens: os principais do caminho e, depois, o que o time inimigo pede
        page = None
        if pos in opgg.POS_OPGG:
            try:
                page = self._opgg.champion_page(cid, pos)
            except (opgg.OPGGError, urllib.error.URLError, OSError, ValueError):
                page = None
        ids = lambda lst: [i.get("id") for e in lst or [] for i in e.get("items") or [] if i.get("id")]
        core_ids = ids((page or {}).get("core_list", [])[:1])
        options = []
        for k in ("fourth_list", "fifth_list", "sixth_list", "last_list", "core_list"):
            options += [i for i in ids((page or {}).get(k)) if i not in options]
        cls = gamebuild.item_class(mtags, mdmg, res["style"] if res else None)
        if res:
            core_ids = list(res["build"].get("items") or [])[:3]
            options = [i for i in res["build"].get("items") or [] if i not in core_ids] + options
        if not core_ids and not res:
            return {"ok": False}
        squishy = not me.get("frontline") and cls in ("Marksman", "Mage", "Assassin", "Support")
        need_list = gamebuild.needs(enemies, prof_of, {"cls": cls, "squishy": squishy})
        tree = self._item_tree() or {}
        path = gamebuild.adapt_items(core_ids, options, need_list, cls, tree)
        names = self._items_info() or {}
        nm = lambda i: names.get(i) or (tree.get(i) or {}).get("name") or str(i)
        runes, spells = self._extras.get("runes", {}), self._extras.get("spells", {})
        boots = self._boots_vs(enemies, (res["build"].get("boots") if res else None))

        def view(b):
            rk = runes.get(b.get("rune")) or {}
            return {"items": [{"id": i, "name": nm(i)} for i in b.get("items") or [] if not names or i in names],
                    "rune": {"id": b["rune"], "name": rk.get("name", "")} if b.get("rune") else None,
                    "spells": [{"id": x, "name": (spells.get(x) or {}).get("name", "")} for x in b.get("spells") or []],
                    "games": b.get("games", 0), "win": round(b.get("win", 0) * 100, 1)}
        out = {"ok": True, "champ": name, "enemies": len(enemies),
               "path": [{"id": p["id"], "name": nm(p["id"]), "swap": p["swap"]} for p in path],
               "swaps": [{"id": p["id"], "name": nm(p["id"]), "why": p["swap"]} for p in path if p["swap"]],
               "boots": boots, "form": None}
        if res:
            out["form"] = {"label": res["label"], "style": res["style"], "why": res["why"], "changed": res["changed"],
                           **view(res["build"]),
                           "other": {"label": res["other"]["label"], "why": res["other"]["why"], **view(res["other"]["build"])}}
        return out

    # ---- seu grupo (duo/squad) -------------------------------------------------
    def _friend_games(self, puuid):
        """Últimas partidas de Summoner's Rift do amigo, lidas do seu cliente em segundo plano:
        {id do campeão: {"g": jogos, "w": vitórias, "pos": {rota: jogos}}} ou None enquanto carrega."""
        cache = getattr(self, "_fgames", None)
        if cache is None:
            cache = self._fgames = {}
        hit = cache.get(puuid)
        if hit and (hit["data"] is None or time.time() - hit["t"] < 1800):
            return hit["data"]
        cache[puuid] = {"data": None, "t": time.time()}

        def run():
            champs = {}
            try:
                lcu = self._lcu()
                d = lcu.get(f"/lol-match-history/v1/products/lol/{urllib.parse.quote(puuid)}/matches"
                            "?begIndex=0&endIndex=40") if lcu else None
                for g in ((d or {}).get("games") or {}).get("games") or []:
                    if g.get("queueId") not in mymatches.SR_QUEUES:
                        continue
                    p = (g.get("participants") or [{}])[0]
                    cid = p.get("championId")
                    if not cid:
                        continue
                    r = champs.setdefault(cid, {"g": 0, "w": 0, "pos": {}})
                    r["g"] += 1
                    r["w"] += 1 if (p.get("stats") or {}).get("win") else 0
                    pos = mymatches.lane_of(p.get("timeline"))
                    if pos:
                        r["pos"][pos] = r["pos"].get(pos, 0) + 1
            except Exception:
                core.log_error("partidas do amigo")
            cache[puuid] = {"data": champs, "t": time.time()}
            with self._lock:
                self._stats_rev += 1
        threading.Thread(target=run, daemon=True).start()
        return None

    def _friends(self, s, cfg, enemies, allies, banned):
        """Para cada amigo do seu grupo no seu time: o melhor campeão para ele (pelo que ele mais joga
        e pelo que falta no time), e a rota dele. As runas vêm depois, quando ele marcar o campeão."""
        out = []
        my_champ = s.get("my_champion") or ""
        for f in s.get("friends") or []:
            games = self._friend_games(f["puuid"])
            fchamp = f.get("champ") or ""
            fid = self._id(fchamp) if fchamp else None
            pos = core.POS_ALIASES.get(f.get("position"), f.get("position") or "")
            if pos not in opgg.POS_OPGG and games:  # sem rota marcada: a que ele mais joga
                tot = {}
                for r in games.values():
                    for k, v in r["pos"].items():
                        tot[k] = tot.get(k, 0) + v
                pos = max(tot, key=tot.get) if tot else ""
            if pos not in opgg.POS_OPGG and fid is not None:
                pos = (self._roles(fid) or [""])[0]
            meta = (self._opgg.cache.get("meta") or {}).get("data") or {}
            op = opgg.POS_OPGG.get(pos)
            played, pool = [], []
            for cid, r in sorted((games or {}).items(), key=lambda kv: -kv[1]["g"]):
                name = (self._champs.get(cid) or {}).get("name")
                if not name:
                    continue
                in_role = r["pos"].get(pos, 0) > 0 or (op and (meta.get(str(cid)) or {}).get(op, 0) >= 0.1)
                if not in_role:
                    continue
                cmf = 5 if r["g"] >= 8 else 4 if r["g"] >= 4 else 3.5 if r["g"] >= 2 else 3
                pool.append({"champ": name, "comfort": cmf})
                played.append({**self._champ_obj(self._canon(name)), "games": r["g"], "wins": r["w"]})
            ally_names = [a for a in allies if not fid or self._id(a) != fid] + ([my_champ] if my_champ else [])
            taken = {i for i in (self._id(n) for n in enemies + banned + ally_names) if i is not None}
            pick = None
            if pos in opgg.POS_OPGG:
                fcfg = {"pool": {pos: pool}, "matchups": {}, "weights": cfg.get("weights", {})}
                pick = self._safe(lambda: self._comp_pick(pos, [self._id(e) for e in enemies],
                                                          [self._id(a) for a in ally_names], taken, set(), fcfg,
                                                          duo=(self._id(my_champ), core.POS_ALIASES.get(s.get("position"), s.get("position")))
                                                          if my_champ and self.DUO_OF.get(pos) == core.POS_ALIASES.get(s.get("position"), s.get("position")) else None))
            out.append({"name": f.get("name") or "Seu amigo", "position": pos, "posLabel": core.POS_LABEL.get(pos, "rota ainda não definida"),
                        "champ": {**self._champ_obj(self._canon(fchamp)), "locked": bool(f.get("locked"))} if fid is not None else None,
                        "loading": games is None, "played": played[:5], "pick": pick})
        return out

    def _pool_comfort(self, cfg):
        best = {}
        for champs in cfg["pool"].values():
            for c in champs:
                cid = self._id(c["champ"])
                if cid is not None:
                    best[cid] = max(best.get(cid, 0), float(c.get("comfort", 3)))
        return best

    def _compute_aram(self, s, cfg, mode, allies, ally_ids, names):
        """ARAM e ARAM: Caos: compara o seu campeão com os do banco usando as estatísticas de ARAM."""
        current = self._canon(s.get("my_champion") or "")
        bench = [self._canon(b) for b in s.get("bench", [])]
        cands = ([current] if current else []) + [b for b in bench if core.norm(b) != core.norm(current)]
        ids = {c: self._id(c) for c in cands}
        self._opgg.want_aram([i for i in ids.values() if i is not None])
        w = cfg.get("weights", {})
        wc, wm = float(w.get("comfort", 1.0)), float(w.get("matchup", 1.0))
        comfort = self._pool_comfort(cfg)
        loading = False
        results = []
        for champ in cands:
            cid = ids[champ]
            e = self._opgg.aram_entry(cid) if cid is not None else None
            parts, reasons, stats_ = {}, [], None
            if e and not e.get("missing"):
                g = e["play"]
                wr = (e["win_rate"] * g + 0.5 * 200) / (g + 200)
                parts["base"] = wm * (wr - 0.5) * 100
                reasons.append(f"ARAM: {e['win_rate'] * 100:.1f}".replace(".", ",") + f"% de vitória em {g:,} partidas".replace(",", "."))
                stats_ = {"win_rate": e["win_rate"], "play": g, "tier": e.get("tier"), "rank": e.get("rank")}
            elif e and e.get("missing"):
                reasons.append("sem dados de ARAM no OP.GG")
            else:
                loading = True
                reasons.append("buscando dados de ARAM…")
            cp, cwhy = self._comp_effect(cid, ally_ids) if cid is not None else (0.0, [])
            if cp:
                parts["comp"] = wm * cp
                reasons += cwhy
            if cid in comfort:
                parts["comfort"] = wc * (comfort[cid] - 3) * core.COMFORT_POINTS * 0.6
                reasons.append(f"está na sua lista ({int(comfort[cid])} estrela{'s' if int(comfort[cid]) != 1 else ''})")
            results.append({"champ": champ, "alias": self._alias(champ), "score": round(sum(parts.values()), 2),
                            "comfort": comfort.get(cid, 0), "reasons": reasons,
                            "parts": {k: round(v, 2) for k, v in parts.items()},
                            "isCurrent": core.norm(champ) == core.norm(current), "isBench": champ in bench,
                            "stats": stats_})
        results.sort(key=lambda r: -r["score"])
        best = results[0] if results else None
        build = None
        if best:
            e = self._opgg.aram_entry(ids.get(best["champ"]))
            if e and not e.get("missing"):
                build = self._decorate({k: e.get(k) for k in ("rune_page", "spells", "core", "starter", "boots")})
        return {
            "mode": mode, "modeLabel": self.MODE_LABEL[mode], "position": "", "posLabel": self.MODE_LABEL[mode],
            "posHasPool": True, "enemies": [], "allies": [self._champ_obj(n) for n in allies], "banned": [],
            "notOwned": [], "lane": None, "hasStats": True, "bans": [], "phase": s.get("phase", ""),
            "myAction": s.get("my_action"), "source": "opgg", "statsLoading": loading,
            "current": current, "results": results, "build": build,
        }

    def _compute_arena(self, s, cfg, allies, ally_ids, banned):
        """Arena: o OP.GG não tem estatística de campeão; usa a sua lista e o equilíbrio com o seu duo."""
        comfort = self._pool_comfort(cfg)
        taken = {self._id(n) for n in allies + banned}  # banned aqui já inclui o que as outras duplas escolheram
        owned = {self._id(n) for n in s.get("owned") or []} - {None}
        duo = ally_ids[:1]
        meta = self._opgg.mode_meta_nowait("arena")  # nunca espera a rede: esta conta roda com a trava geral
        meta_by_id = {}
        for i, r in enumerate(meta["rows"]):
            mid = self._id(r["name"])
            if mid is not None:
                meta_by_id[mid] = (i, r)
        # campeões fortes da Arena entram na conta mesmo fora da sua lista
        cands = dict(comfort)
        for mid in meta_by_id:
            cands.setdefault(mid, 0.0)
        results = []
        for cid, cmf in sorted(cands.items(), key=lambda kv: -kv[1]):
            if cid in taken or (owned and cid not in owned):
                continue
            name = self._champs.get(cid, {}).get("name") or str(cid)
            if cmf:
                parts, reasons = {"comfort": (cmf - 3) * core.COMFORT_POINTS}, [f"{int(cmf)} estrela{'s' if int(cmf) != 1 else ''} na sua lista"]
            else:
                parts, reasons = {"comfort": -2.0}, ["fora da sua lista"]
            if cid in meta_by_id:
                rank, r = meta_by_id[cid]
                parts["meta"] = 3.0 - rank * 0.25
                reasons.insert(0, f"top {rank + 1} da Arena agora" + (f" ({r['win_rate'] * 100:.1f}% de 1º lugar)".replace(".", ",") if r.get("win_rate") else ""))
            if duo:
                d1, d2 = self._dmg(duo[0]), self._dmg(cid)
                if d1 and d2 and d1 != d2:
                    parts["comp"] = 1.5
                    reasons.append(f"equilibra o dano com o seu duo ({'mágico' if d2 == 'AP' else 'físico'})")
                if self._is_tank(cid) and not self._is_tank(duo[0]):
                    parts["comp"] = parts.get("comp", 0) + 1.0
                    reasons.append("dá linha de frente para a dupla")
            results.append({"champ": name, "alias": self._alias(name), "score": round(sum(parts.values()), 2),
                            "comfort": cmf, "reasons": reasons, "parts": {k: round(v, 2) for k, v in parts.items()},
                            "inPool": bool(cmf), "meta": cid in meta_by_id})
        results.sort(key=lambda r: -r["score"])
        arena_meta = [{**self._champ_obj(r["name"]), "tier": r["tier"], "win_rate": r["win_rate"],
                       "pick_rate": r["pick_rate"], "url": r["url"]} for r in meta["rows"]]
        return {
            "mode": "arena", "modeLabel": "Arena", "position": "", "posLabel": "Arena", "posHasPool": True,
            "enemies": [], "allies": [self._champ_obj(n) for n in allies],
            "banned": [self._champ_obj(n) for n in s.get("banned") or []],
            "notOwned": [], "lane": None, "hasStats": False, "bans": [], "phase": s.get("phase", ""),
            "myAction": s.get("my_action"), "source": "own", "statsLoading": False, "results": results[:8],
            "duo": self._champ_obj(allies[0]) if allies else None,
            "arenaMeta": arena_meta, "arenaUrl": meta.get("url"), "arenaPatch": meta.get("patch"),
            "arenaPicked": self._arena_picked(self._canon(s["my_champion"]), allies) if s.get("my_champion") else None,
        }
