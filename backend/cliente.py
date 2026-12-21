"""Ações no cliente (sempre por clique seu) e histórico de partidas."""
import csv
import io
import json
import time
import uuid
from datetime import datetime
import urllib.error
import urllib.request
import urllib.parse

import webview

import core
import mymatches
import analysis


class ClienteMixin:
    # ---- ações no cliente (sempre por clique seu) ---------------------------
    def _lcu(self):
        creds = core.find_credentials(self._cfg.get("install_dir", ""))
        return core.LCU(*creds) if creds else None

    def apply_runes(self, page, champ="", replace_id=None):
        """Cria ou atualiza a página de runas 'LoL Pick Helper' no cliente e a deixa selecionada.

        Nunca apaga uma página sua sem você escolher: com as páginas cheias, devolve a lista para você
        escolher qual trocar (replace_id). A página trocada fica guardada para desfazer (undo_runes).
        """
        try:
            perks = [page["keystone"]["id"]] + [r["id"] for r in page.get("primary_runes", [])][:3] + \
                    [r["id"] for r in page.get("secondary_runes", [])][:2]
            shards = [s["id"] if isinstance(s, dict) else s for s in page.get("shards", [])][:3]
            perks += shards if len(shards) == 3 else [5008, 5008, 5011]
            body = {"name": f"LoL Pick Helper {champ}".strip()[:25], "primaryStyleId": page["primary"]["id"],
                    "subStyleId": page["secondary"]["id"], "selectedPerkIds": perks, "current": True}
        except (KeyError, TypeError):
            return {"ok": False, "msg": "Página de runas incompleta."}
        if len(perks) != 9 or None in perks:
            return {"ok": False, "msg": "Página de runas incompleta."}
        lcu = self._lcu()
        if not lcu:
            return {"ok": False, "msg": "Abra o cliente do LoL para aplicar as runas."}
        done = f"Runas aplicadas: {page['keystone'].get('name', '')} com {page['secondary'].get('name', '')}."
        try:
            pages = lcu.get("/lol-perks/v1/pages") or []
            editable = [p for p in pages if p.get("isDeletable", p.get("isEditable", True)) and not p.get("isTemporary")]
            own = next((p for p in editable if str(p.get("name", "")).startswith("LoL Pick Helper")), None)
            if replace_id is not None:
                own = next((p for p in editable if str(p.get("id")) == str(replace_id)), None)
                if own is None:
                    return {"ok": False, "msg": "Essa página não existe mais no cliente. Tente de novo."}
                self._runes_undo = {k: own.get(k) for k in ("id", "name", "primaryStyleId", "subStyleId", "selectedPerkIds")}
            if own is not None:
                # edita a página no lugar: se o cliente recusar, a página antiga continua lá
                updated = lcu.request("PUT", f"/lol-perks/v1/pages/{own['id']}", {**body, "id": own["id"]}) or {}
                self._select_page(lcu, updated.get("id", own["id"]))
                return {"ok": True, "msg": done, "undo": replace_id is not None}
            inv = lcu.get("/lol-perks/v1/inventory") or {}
            limit = inv.get("ownedPageCount")
            if limit is not None and len(editable) >= limit:
                return self._choose_page(editable)
            try:
                created = lcu.request("POST", "/lol-perks/v1/pages", body) or {}
            except urllib.error.HTTPError as e:
                if e.code == 400 and editable:  # o cliente não informou o limite e não há espaço
                    return self._choose_page(editable)
                raise
            self._select_page(lcu, created.get("id"))
        except urllib.error.HTTPError as e:
            detail = ""
            try:
                detail = json.loads(e.read().decode("utf-8")).get("message", "")
            except Exception:
                core.log_swallowed()
            return {"ok": False, "msg": f"O cliente recusou a página de runas (erro {e.code}{': ' + detail if detail else ''})."}
        except (urllib.error.URLError, OSError, ValueError):
            return {"ok": False, "msg": "Não consegui falar com o cliente do LoL."}
        return {"ok": True, "msg": done}

    @staticmethod
    def _select_page(lcu, page_id):
        if page_id is None:
            return
        try:
            lcu.request("PUT", "/lol-perks/v1/currentpage", page_id)
        except urllib.error.HTTPError:
            core.log_swallowed()

    @staticmethod
    def _choose_page(editable):
        """Páginas cheias: a tela pergunta qual trocar."""
        return {"ok": False, "choose": True,
                "msg": "Suas páginas de runas estão cheias. Escolha qual página trocar.",
                "pages": [{"id": p.get("id"), "name": p.get("name") or "Sem nome", "current": bool(p.get("current"))}
                          for p in editable]}

    def undo_runes(self):
        """Volta a página que foi trocada pelo último 'Aplicar runas'."""
        old = getattr(self, "_runes_undo", None)
        if not old:
            return {"ok": False, "msg": "Nada para desfazer."}
        lcu = self._lcu()
        if not lcu:
            return {"ok": False, "msg": "Abra o cliente do LoL para desfazer."}
        try:
            lcu.request("PUT", f"/lol-perks/v1/pages/{old['id']}", {**old, "current": True})
        except (urllib.error.URLError, OSError, ValueError):
            return {"ok": False, "msg": "O cliente não aceitou desfazer."}
        self._runes_undo = None
        return {"ok": True, "msg": f"Página \"{old.get('name') or 'Sem nome'}\" restaurada."}

    def apply_spells(self, ids, names=None):
        """Troca os feitiços na seleção de campeões, mantendo o Flash na tecla em que você já usa."""
        ids = [int(i) for i in (ids or [])][:2]
        if len(ids) != 2:
            return {"ok": False, "msg": "Combinação de feitiços inválida."}
        lcu = self._lcu()
        if not lcu:
            return {"ok": False, "msg": "Abra o cliente do LoL para aplicar os feitiços."}
        try:
            session = lcu.get("/lol-champ-select/v1/session")
            if not session:
                return {"ok": False, "msg": "Os feitiços só podem ser trocados durante a seleção de campeões."}
            me = next((p for p in session.get("myTeam", []) if p.get("cellId") == session.get("localPlayerCellId")), {})
            a, b = ids
            if 4 in ids:  # Flash fica onde você já costuma usar (D ou F)
                other = b if a == 4 else a
                a, b = (4, other) if me.get("spell1Id") == 4 else (other, 4)
            lcu.request("PATCH", "/lol-champ-select/v1/session/my-selection", {"spell1Id": a, "spell2Id": b})
        except urllib.error.HTTPError as e:
            return {"ok": False, "msg": f"O cliente recusou a troca (erro {e.code})."}
        except (urllib.error.URLError, OSError, ValueError):
            return {"ok": False, "msg": "Não consegui falar com o cliente do LoL."}
        return {"ok": True, "msg": "Feitiços aplicados" + (f": {' e '.join(names)}." if names else ".")}

    def export_item_set(self, champ, pos=None):
        """Cria (ou atualiza) um conjunto de itens no cliente do LoL com a build do OP.GG: aparece na loja do jogo."""
        page = self.champion_page(champ, pos)
        if not page.get("ok"):
            return page
        blocks = item_set_blocks(page)
        if not blocks:
            return {"ok": False, "msg": "O OP.GG não mandou itens para montar o conjunto."}
        lcu = self._lcu()
        if not lcu:
            return {"ok": False, "msg": "Abra o cliente do LoL para salvar o conjunto de itens."}
        name = page["champ"]["name"]
        title = f"LoL Pick Helper: {name} {page.get('posLabel') or ''}".strip()
        try:
            me = lcu.get("/lol-summoner/v1/current-summoner") or {}
            sid = me.get("summonerId")
            if not sid:
                return {"ok": False, "msg": "Entre na sua conta no cliente do LoL antes."}
            cur = lcu.get(f"/lol-item-sets/v1/item-sets/{sid}/sets") or {}
            sets = [x for x in cur.get("itemSets") or [] if not str(x.get("title", "")).startswith(f"LoL Pick Helper: {name} ")]
            sets.append({"title": title, "associatedChampions": [self._id(name)], "associatedMaps": [11], "blocks": blocks,
                         "map": "any", "mode": "any", "preferredItemSlots": [], "sortrank": 0, "startedFrom": "blank",
                         "type": "custom", "uid": str(uuid.uuid4())})
            lcu.request("PUT", f"/lol-item-sets/v1/item-sets/{sid}/sets", {**cur, "itemSets": sets})
        except urllib.error.HTTPError as e:
            return {"ok": False, "msg": f"O cliente recusou o conjunto de itens (erro {e.code})."}
        except (urllib.error.URLError, OSError, ValueError):
            return {"ok": False, "msg": "Não consegui falar com o cliente do LoL."}
        return {"ok": True, "msg": f"Conjunto \"{title}\" salvo. Ele aparece na loja durante a partida."}

    def _history_row(self, d):
        row = {"ts": d.get("ts"), "position": d.get("position", ""),
               "posLabel": core.POS_LABEL.get(d.get("position", ""), ""), "result": d.get("result"),
               "length": d.get("length", 0), "score": d.get("score")}
        for k in ("recommended", "picked", "lane"):
            row[k] = self._champ_obj(d[k]) if d.get(k) else None
        row["followed"] = bool(d.get("recommended") and d.get("picked")
                               and core.norm(d["recommended"]) == core.norm(d["picked"]))
        for k in ("kda", "cs", "damage", "build", "champWr", "champKda"):
            if d.get(k) is not None:
                row[k] = d[k]
        return row

    def get_history(self):
        with self._lock:
            every = [self._history_row(d) for d in self._drafts]
        rows = list(reversed(every))[:60]
        done = [r for r in every if r["result"] in ("win", "loss") and r["recommended"]]
        agg = lambda rs: {"games": len(rs), "wins": sum(1 for r in rs if r["result"] == "win")}
        return {"rows": rows, "total": len(every), "followed": agg([r for r in done if r["followed"]]),
                "other": agg([r for r in done if not r["followed"]]), **history_insights(every)}

    def export_history_csv(self):
        """Salva o histórico de seleções e resultados numa planilha (CSV, abre no Excel)."""
        res = self._window.create_file_dialog(webview.SAVE_DIALOG, save_filename="lol-pick-helper-historico.csv",
                                              file_types=("Planilha CSV (*.csv)",))
        if not res:
            return {"ok": False, "cancel": True}
        path = res if isinstance(res, str) else res[0]
        with self._lock:
            every = [self._history_row(d) for d in self._drafts]
        try:
            with open(path, "w", encoding="utf-8-sig", newline="") as f:
                f.write(history_csv(every))
        except OSError as e:
            return {"ok": False, "msg": f"Não consegui salvar o arquivo ({e.__class__.__name__})."}
        return {"ok": True, "path": path, "rows": len(every)}

    def my_evolution(self, champ=None, pos=None, refresh=False, queue=None):
        """Análise individual das suas partidas (lidas do cliente do LoL). queue: "ranked", "normal" ou "swiftplay"."""
        games = self._mm.games()
        if refresh or (not games and not self._mm.busy) or time.time() - self._mm.data.get("t", 0) > 1800:
            self._sync_matches()
        name = lambda cid: (self._champs.get(cid) or {}).get("name") or str(cid)
        if champ:
            games = [g for g in games if name(g["champ"]) == champ]
        if pos:
            games = [g for g in games if g["pos"] == pos]
        games = mymatches.filter_queue(games, queue)
        pool_ids = [i for i in (self._id(c["champ"]) for l in self._cfg["pool"].values() for c in l) if i is not None]
        stats_ = (self._opgg.cache.get("meta_stats") or {}).get("data") or {}
        tiers = {}
        for cid in pool_ids:
            per = stats_.get(str(cid)) or {}
            t = [v.get("tier") for v in per.values() if isinstance(v, dict) and v.get("tier")]
            if t:
                tiers[cid] = min(t)
        r = mymatches.evolution(games, name, pool_ids, tiers)
        alias = lambda n: self._alias(n) if n else ""
        for key in ("best", "worst", "train"):
            for row in r.get(key, []):
                row["alias"] = alias(row["name"])
        r["syncing"] = self._mm.busy
        r["hasClient"] = bool(core.find_credentials(self._cfg.get("install_dir", ""), scan_process=False))
        return r

    def play_calendar(self, days=182):
        """Dias em que você jogou (partidas do cliente do LoL + seleções registradas pelo programa)."""
        games = self._mm.games()
        stamps = [(g.get("ts"), g.get("win"), (g.get("dur") or 0) / 60) for g in games]
        have = {int(g.get("ts") or 0) // 600 for g in games}
        with self._lock:
            for d in self._drafts:
                ts = d.get("ts")
                if ts and d.get("result") in ("win", "loss") and int(ts) // 600 not in have:
                    stamps.append((ts, d["result"] == "win", (d.get("length") or 0) / 60))
        return {"ok": True, **mymatches.calendar(stamps, days=int(days))}

    def match_list(self, limit=30):
        """Suas últimas partidas (do cliente do LoL), para escolher uma e ver a análise."""
        games = self._mm.games()
        if not games or time.time() - self._mm.data.get("t", 0) > 1800:
            self._sync_matches()
        name = lambda cid: (self._champs.get(cid) or {}).get("name") or ""
        out = []
        for g in games[:limit]:
            out.append({"id": g["id"], "ts": g["ts"], "win": g["win"], "pos": g["pos"], "posLabel": core.POS_LABEL.get(g["pos"], ""),
                        "champ": self._champ_obj(name(g["champ"])), "opp": self._champ_obj(name(g["opp"])) if g.get("opp") else None,
                        "k": g["k"], "d": g["d"], "a": g["a"], "cs": g["cs"], "dur": g["dur"],
                        "analyzed": str(g["id"]) in self._mm.data.get("timelines", {})})
        return {"ok": True, "games": out, "syncing": self._mm.busy,
                "hasClient": bool(core.find_credentials(self._cfg.get("install_dir", ""), scan_process=False))}

    def match_analysis(self, gid):
        """Momentos importantes de uma partida sua (linha do tempo do cliente do LoL)."""
        g = (self._mm.data.get("games") or {}).get(str(gid))
        if not g:
            return {"ok": False, "msg": "Partida não encontrada."}
        tl = self._mm.timeline(self._lcu(), gid)
        if not tl:
            return {"ok": False, "msg": "Não consegui a linha do tempo dessa partida. Abra o cliente do LoL e tente de novo."}
        a = analysis.analyze(g, tl)
        if not a:
            return {"ok": False, "msg": "A partida é curta demais para analisar."}
        name = lambda cid: (self._champs.get(cid) or {}).get("name") or ""
        report = {"compare": analysis.compare(g, self._mm.games()), "phases": analysis.phases(g, tl),
                  "k": g["k"], "d": g["d"], "a": g["a"], "cs": g["cs"], "kp": g.get("kp"), "posLabel": core.POS_LABEL.get(g.get("pos"), "")}
        return {"ok": True, "win": g["win"], "champ": self._champ_obj(name(g["champ"])),
                "opp": self._champ_obj(name(g["opp"])) if g.get("opp") else None, "dur": g["dur"], "report": report, **a}

    TRAIN = {
        "deathobj": "Antes de dragão, Barão ou torre, recue ou fique com o time: morrer ali entrega o objetivo.",
        "roambad": "Só saia da rota com a onda empurrada e um alvo claro; senão, fique farmando.",
        "deathaway": "Na fase de rotas, evite andar sozinho fora da sua rota sem visão.",
        "cs10": "Treine o last hit nos primeiros 10 minutos: a meta é 70 de farm aos 10.",
        "lostlead": "Com vantagem na rota, transforme em placas de torre ou ajude o caçador a pegar objetivos.",
        "kp": "Fique de olho no mapa e chegue às lutas do time a tempo.",
        "vision": "Compre e coloque sentinelas de controle a cada volta à base.",
        "throw": "Com vantagem, jogue junto com o time em volta dos objetivos e evite lutas sem necessidade.",
        "latedeaths": "No fim de jogo, ande com o time: uma morte pode custar o Barão ou a partida.",
        "roamok": "",
    }
    METRIC_TRAIN = {"cs": "Seu farm ficou abaixo da sua média: treine o last hit.",
                    "vision": "Sua visão ficou abaixo da sua média: coloque mais sentinelas.",
                    "deaths": "Você morreu mais que o normal: jogue mais seguro sem visão.",
                    "kp": "Você participou de menos lutas que o normal: acompanhe o mapa.",
                    "dmg": "Seu dano ficou abaixo da média: procure trocas melhores nas lutas.",
                    "gold": "Seu ouro ficou abaixo da média: farm e objetivos rendem mais que perseguir abates."}

    def post_game_summary(self, gid):
        """Cartão curto depois da partida: resultado, o momento que mais pesou e uma coisa para treinar."""
        a = self.match_analysis(gid)
        if not a.get("ok"):
            return a
        items = [{**m, "time": m.get("time")} for m in a.get("moments") or [] if m.get("sev", 0) >= 1] + \
            [{**n, "time": None} for n in a.get("notes") or []]
        items.sort(key=lambda x: -x.get("sev", 0))
        decisive = items[0] if items else None
        train = self.TRAIN.get(decisive["k"]) if decisive else ""
        if not train:
            bad = [r for r in a["report"]["compare"]["rows"] if r.get("trend") == "bad" and r["k"] in self.METRIC_TRAIN]
            train = self.METRIC_TRAIN[bad[0]["k"]] if bad else ("Boa partida. Continue com o mesmo plano na próxima." if a["win"] else
                                                                 "Reveja a linha do tempo da partida para achar onde a vantagem virou.")
        r = a["report"]
        good = [x["label"] for x in r["compare"]["rows"] if x.get("trend") == "good"][:2]
        return {"ok": True, "gid": gid, "win": a["win"], "champ": a["champ"], "opp": a.get("opp"), "dur": a["dur"],
                "kda": [r["k"], r["d"], r["a"]], "cs": r["cs"], "posLabel": r["posLabel"],
                "decisive": {"text": decisive["text"], "time": decisive.get("time")} if decisive else None,
                "train": train, "good": good}


RESULT_LABEL = {"win": "Vitória", "loss": "Derrota", "remake": "Remake"}


def history_insights(rows):
    """Sequência atual, maior sequência de vitórias, quem mais te vence na rota e os marcos alcançados.
    rows: linhas do histórico da mais antiga para a mais nova."""
    played = [r for r in rows if r.get("result") in ("win", "loss")]
    streak = {"kind": None, "n": 0}
    for r in reversed(played):
        if streak["kind"] in (None, r["result"]):
            streak = {"kind": r["result"], "n": streak["n"] + 1}
        else:
            break
    best = cur = 0
    for r in played:
        cur = cur + 1 if r["result"] == "win" else 0
        best = max(best, cur)
    foes = {}
    for r in played:
        if r.get("lane"):
            f = foes.setdefault(r["lane"]["name"], {"name": r["lane"]["name"], "alias": r["lane"].get("alias", ""), "games": 0, "wins": 0})
            f["games"] += 1
            f["wins"] += r["result"] == "win"
    nemesis = sorted((f for f in foes.values() if f["games"] >= 3 and f["wins"] * 2 < f["games"]),
                     key=lambda f: (f["wins"] / f["games"], -f["games"]))[:5]
    wins = sum(1 for r in played if r["result"] == "win")
    marks = [(len(played) >= n, f"{n} partidas registradas") for n in (10, 50, 100, 250, 500)]
    marks += [(wins >= n, f"{n} vitórias") for n in (10, 50, 100, 250)]
    marks += [(best >= n, f"{n} vitórias seguidas") for n in (3, 5, 10)]
    marks.append((sum(1 for r in played if r.get("followed") and r["result"] == "win") >= 10, "10 vitórias seguindo a recomendação"))
    return {"streak": streak, "bestWinStreak": best, "nemesis": nemesis,
            "milestones": [{"label": lbl, "done": ok} for ok, lbl in marks]}


def history_csv(rows):
    """O histórico em CSV com ponto e vírgula (o Excel em português abre direto em colunas)."""
    out = io.StringIO()
    w = csv.writer(out, delimiter=";")
    w.writerow(["Data", "Rota", "Recomendado", "Você jogou", "Adversário", "Seguiu a recomendação", "Resultado",
                "Abates/Mortes/Assistências", "Farm", "Duração (min)"])
    name = lambda c: (c or {}).get("name", "")
    for r in rows:
        when = datetime.fromtimestamp(r["ts"]).strftime("%d/%m/%Y %H:%M") if r.get("ts") else ""
        kda = "/".join(str(x) for x in r["kda"]) if isinstance(r.get("kda"), (list, tuple)) else ""
        w.writerow([when, r.get("posLabel", ""), name(r.get("recommended")), name(r.get("picked")), name(r.get("lane")),
                    "sim" if r.get("followed") else "não", RESULT_LABEL.get(r.get("result"), "sem resultado"), kda,
                    r.get("cs", ""), round(r["length"] / 60) if r.get("length") else ""])
    return out.getvalue()


ITEM_SET_BLOCKS = (("starter_list", "Itens iniciais"), ("core_list", "Itens principais"), ("boots_list", "Botas"),
                   ("fourth_list", "Quarto item"), ("fifth_list", "Quinto item"), ("sixth_list", "Sexto item"))


def item_set_blocks(page):
    """Blocos do conjunto de itens do cliente: a opção mais jogada de cada etapa da build (sem repetir item)."""
    blocks, seen = [], set()
    for key, label in ITEM_SET_BLOCKS:
        opts = page.get(key) or []
        first = opts[0] if opts else None
        if key in ("fourth_list", "fifth_list", "sixth_list"):
            first = {"items": [it for o in opts[:3] for it in (o.get("items") or [o])]}  # as 3 opções mais jogadas
        ids = []
        for it in (first or {}).get("items") or []:
            iid = it.get("id") if isinstance(it, dict) else it
            if isinstance(iid, int) and (iid not in seen or key == "starter_list"):
                seen.add(iid)
                ids.append(iid)
        if ids:
            blocks.append({"type": label, "items": [{"id": str(i), "count": 1} for i in ids]})
    return blocks
