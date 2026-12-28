"""Recomendação e leitura da seleção de campeões."""
import core


def test_norm():
    assert core.norm("Kai'Sa") == "kaisa"
    assert core.norm("Dr. Mundo") == "drmundo"


def test_guess_alias():
    assert core.guess_alias("Wukong") == "MonkeyKing"
    assert core.guess_alias("Lee Sin") == "LeeSin"
    assert core.guess_alias("Kha'Zix") == "KhaZix"


def _cfg():
    return {"pool": {"middle": [{"champ": "Ahri", "comfort": 3}, {"champ": "Zed", "comfort": 5},
                                {"champ": "Lux", "comfort": 1}]},
            "matchups": {"Ahri": {"Yasuo": 3}}, "weights": {"comfort": 1.0, "matchup": 1.0}}


def test_recommend_pesa_dominio_e_ajuste_manual():
    r = core.recommend(_cfg(), "middle", ["Yasuo"], set())
    nomes = [x[1] for x in r]
    assert nomes == ["Ahri", "Zed", "Lux"]  # Ahri: +3 x 2 pontos; Zed: +2 x 1,5; Lux: -2 x 1,5
    ahri = r[0]
    assert ahri[0] == 6.0 and ahri[4]["manual"] == 6.0
    assert "seu ajuste vs Yasuo +3" in ahri[3]


def test_recommend_ignora_indisponiveis_e_usa_stats():
    r = core.recommend(_cfg(), "middle", [], {"zed"},
                       stats_fn=lambda c, p, e: (10.0, ["meta"], {"lane": 10.0}) if c == "Lux" else (0.0, [], {}))
    nomes = [x[1] for x in r]
    assert "Zed" not in nomes and nomes[0] == "Lux"
    assert r[0][4]["lane"] == 10.0


def test_recommend_sem_posicao_junta_sem_repetir():
    cfg = _cfg()
    cfg["pool"]["top"] = [{"champ": "ahri", "comfort": 3}, {"champ": "Garen", "comfort": 3}]
    assert sorted(x[1] for x in core.recommend(cfg, "", [], set())) == ["Ahri", "Garen", "Lux", "Zed"]


def test_detect_mode_e_queue_kind():
    gs = lambda **q: {"gameData": {"queue": q}}
    assert core.detect_mode(gs(gameMode="ARAM")) == "aram"
    assert core.detect_mode(gs(id=1700)) == "arena"
    assert core.detect_mode(gs(gameMode="TFT")) == "tft"
    assert core.detect_mode(gs(gameMode="CLASSIC", id=420)) == "sr"
    assert core.detect_mode(None) == "sr"
    assert core.queue_kind(gs(id=420)) == "ranked"
    assert core.queue_kind(gs(id=480)) == "swiftplay"
    assert core.queue_kind(gs(id=400, description="Escolha Alternada")) == "normal"
    assert core.queue_kind("x") is None


def test_parse_session():
    names = {1: "Annie", 2: "Olaf", 3: "Galio", 4: "TwistedFate", 5: "Xin Zhao"}
    s = {
        "localPlayerCellId": 0,
        "myTeam": [{"cellId": 0, "championId": 0, "championPickIntent": 1, "assignedPosition": "middle"},
                   {"cellId": 1, "championId": 2, "assignedPosition": "top"}],
        "theirTeam": [{"cellId": 5, "championId": 3}, {"cellId": 6, "championId": 0}],
        "actions": [[{"actorCellId": 6, "type": "pick", "completed": True, "championId": 4, "isAllyAction": False},
                     {"actorCellId": 7, "type": "ban", "completed": True, "championId": 5}],
                    [{"actorCellId": 0, "type": "pick", "isInProgress": True, "completed": False, "championId": 0}]],
        "timer": {"phase": "BAN_PICK"},
    }
    r = core.parse_session(s, names)
    assert r["my_champion"] == "Annie"  # intenção marcada antes da sua vez
    assert r["my_action"] == "pick" and not r["my_locked"]
    assert r["position"] == "middle"
    assert r["enemies"] == ["Galio", "TwistedFate"]  # o segundo só aparece na ação concluída
    assert r["allies"] == ["Olaf"] and r["ally_positions"] == {"Olaf": "top"}
    assert r["banned"] == ["Xin Zhao"]
    assert r["ally_ban_hovers"] == []


def test_ban_que_o_aliado_esta_marcando():
    names = {1: "Annie", 2: "Olaf", 3: "Galio"}
    s = {"localPlayerCellId": 0, "myTeam": [{"cellId": 0}, {"cellId": 1}], "theirTeam": [{"cellId": 5}],
         "actions": [[{"actorCellId": 1, "type": "ban", "completed": False, "isInProgress": True, "championId": 3},
                      {"actorCellId": 5, "type": "ban", "completed": False, "championId": 2},
                      {"actorCellId": 0, "type": "ban", "completed": False, "championId": 1}]]}
    assert core.parse_session(s, names)["ally_ban_hovers"] == ["Galio"]  # nem o inimigo nem você contam


def test_bota_contra_o_time_inimigo():
    import livegame
    ap = [{"name": n, "dmg": "AP", "cc": 1} for n in ("Lux", "Syndra", "Veigar")] + [{"name": "Garen", "dmg": "AD"}, {"name": "Jinx", "dmg": "AD", "marksman": True}]
    assert livegame.boots_choice(ap)["key"] == "merc"
    ad = [{"name": n, "dmg": "AD"} for n in ("Darius", "Zed", "Lee Sin")] + [{"name": "Caitlyn", "dmg": "AD", "marksman": True}, {"name": "Lulu", "dmg": "AP"}]
    r = livegame.boots_choice(ad)
    assert r["key"] == "steel" and "Caitlyn" in r["why"]
    cc = [{"name": n, "dmg": "AD", "cc": 2} for n in ("Leona", "Nautilus", "Sejuani")] + [{"name": "Ahri", "dmg": "AP"}, {"name": "Ezreal", "dmg": "AD"}]
    assert livegame.boots_choice(cc)["key"] == "merc"  # 6 habilidades que travam
    mix = [{"name": "Ahri", "dmg": "AP"}, {"name": "Garen", "dmg": "AD"}, {"name": "Lux", "dmg": "AP"}, {"name": "Vi", "dmg": "AD"}, {"name": "Ezreal", "dmg": "AD"}]
    assert livegame.boots_choice(mix, default=3020)["id"] == 3020
    assert livegame.boots_choice(mix) is None and livegame.boots_choice([]) is None


def test_build_exotica():
    from backend.tft import TftMixin as T
    assert T.exotic_kind("AP", "AD", ["Marksman"]) == "AP num campeão de dano físico"          # Ezreal AP
    assert T.exotic_kind("AD", "AP", ["Assassin"]).startswith("AD num campeão de dano mágico")  # Akali AD
    assert T.exotic_kind("On-hit", "AP", ["Assassin"])                                          # Katarina on-hit
    assert T.exotic_kind("AD", "AD", ["Fighter"]) is None and T.exotic_kind("AP", "AP", ["Mage"]) is None
    assert T.exotic_kind("Tanque", "AD", ["Assassin"]) and not T.exotic_kind("Tanque", "AD", ["Fighter", "Tank"])


def test_runa_para_a_partida():
    import gamerunes as g
    nome = {g.CONQ: "Conquistador", g.ELEC: "Eletrocutar", g.GRASP: "Aperto dos Mortos-Vivos", g.AFTERSHOCK: "Pós-Choque"}.get
    page = lambda k, play, win: {"keystone": {"id": k, "name": nome(k)}, "play": play, "win": win}
    pages = [page(g.ELEC, 4000, 2040), page(g.CONQ, 1500, 760)]
    ctx = {"me": "Akali", "opp": "Yone", "name": nome, "enemy_tanks": 0, "enemy_assassins": 0, "enemy_burst": 0,
           "me_ranged": False, "opp_ranged": False, "me_frontline": False, "ally_frontline": 2}
    r = g.choose(pages, ctx)
    assert r["page"]["keystone"]["id"] == g.ELEC and r["common"]  # sem nada especial: a que mais vence
    r = g.choose(pages, {**ctx, "enemy_tanks": 3})
    assert r["page"]["keystone"]["id"] == g.CONQ and "3 tanques" in r["why"][0]
    assert r["trade"] and "lutas em equipe ficam melhores" in r["trade"]
    assert g.choose([], ctx) is None


def test_itens_assinatura_dos_melhores_jogadores():
    from backend.tft import TftMixin

    class Opgg:
        def champion_page(self, cid, pos):
            return {"core_list": [{"items": [{"id": 3078}, {"id": 6631}]}], "boots_list": [{"items": [{"id": 3047}]}]}

    class B(TftMixin):
        _champs = {6: {"name": "Urgot", "alias": "Urgot"}}
        _opgg = Opgg()
        def _shared(self, name):
            return {"champions": {"6": {"players": [
                {"region": "KR", "rank": 1, "games": 20, "win": 0.6, "pos": "top",
                 "items": [{"id": 3078, "rate": 0.9, "all": 0.8}, {"id": 3742, "rate": 0.7, "all": 0.15}]},
                {"region": "BR", "rank": 2, "games": 12, "win": 0.5, "pos": "top", "items": [{"id": 3078, "rate": 1.0, "all": 0.8}]}]}}}
        def _items_info(self):
            return {3078: "Força da Trindade", 3742: "Couraça do Defunto", 6631: "Quebra-passos", 3047: "Botas"}
        def _id(self, n):
            return 6 if n == "Urgot" else None
        def _canon(self, n):
            return n

    r = B().pro_signatures("Urgot")
    kr = next(x for x in r["rows"] if x["region"] == "KR")
    assert [s["name"] for s in kr["signature"]] == ["Couraça do Defunto"]  # fora da build comum
    assert next(x for x in r["rows"] if x["region"] == "BR")["signature"] == []
    geral = B().pro_signatures()
    assert len(geral["rows"]) == 1 and geral["rows"][0]["champ"] == "Urgot"


def test_build_para_a_partida_kayn():
    import gamebuild as gb
    P = {
        "Illaoi": {"tags": ["Fighter"], "frontline": True, "ranged": False, "dmg": "AD"},
        "Sion": {"tags": ["Tank", "Fighter"], "frontline": True, "ranged": False, "dmg": "AD"},
        "Darius": {"tags": ["Fighter"], "frontline": True, "ranged": False, "dmg": "AD"},
        "Jinx": {"tags": ["Marksman"], "ranged": True, "dmg": "AD"},
        "Lux": {"tags": ["Mage", "Support"], "ranged": True, "dmg": "AP"},
        "Xerath": {"tags": ["Mage"], "ranged": True, "dmg": "AP"},
        "Caitlyn": {"tags": ["Marksman"], "ranged": True, "dmg": "AD"},
        "Leona": {"tags": ["Tank", "Support"], "frontline": True, "ranged": False, "dmg": "AP"},
    }
    builds = [{"pos": "jungle", "style": "Letalidade", "games": 581, "win": 0.55, "share": 0.69, "items": [6699], "main": True},
              {"pos": "jungle", "style": "AD", "games": 264, "win": 0.50, "share": 0.31, "items": [3071], "main": False}]
    ctx = lambda en: gb.context(en, ["Kayn"], P.get)
    # time de lutadores e tanques (o caso da Illaoi): vermelho, mesmo não sendo o mais jogado
    r = gb.choose("Kayn", builds, ctx(["Illaoi", "Sion", "Darius", "Jinx", "Lux"]))
    assert r["key"] == "red" and r["changed"] and r["style"] == "AD"
    assert "Rhaast" in r["label"] and any("Illaoi" in w for w in r["why"])
    assert r["other"]["key"] == "blue" and "Illaoi" in r["other"]["why"]
    # time frágil e de longo alcance: azul
    r = gb.choose("Kayn", builds, ctx(["Jinx", "Lux", "Xerath", "Caitlyn", "Leona"]))
    assert r["key"] == "blue" and not r["changed"] and "Assassino das Sombras" in r["label"]
    # um estilo só: nada a escolher
    assert gb.choose("Kayn", builds[:1], ctx(["Illaoi"])) is None


def test_build_para_a_partida_generica():
    import gamebuild as gb
    P = {"Malphite": {"tags": ["Tank"], "frontline": True, "dmg": "AP"},
         "Zac": {"tags": ["Tank"], "frontline": True, "dmg": "AP"},
         "Jinx": {"tags": ["Marksman"], "ranged": True, "dmg": "AD"},
         "Ahri": {"tags": ["Mage"], "ranged": True, "dmg": "AP"},
         "Zed": {"tags": ["Assassin"], "dmg": "AD"}, "Talon": {"tags": ["Assassin"], "dmg": "AD"},
         "Garen": {"tags": ["Fighter"], "dmg": "AD"}}
    builds = [{"style": "AD", "games": 500, "win": 0.53, "items": [1], "main": True},
              {"style": "Tanque", "games": 150, "win": 0.51, "items": [2]}]
    # sem linha de frente no seu time e com assassinos do outro lado: tanque
    r = gb.choose("Garen", builds, gb.context(["Zed", "Talon", "Jinx", "Ahri"], ["Garen", "Jinx", "Ahri", "Zed"], P.get))
    assert r["style"] == "Tanque" and r["label"] == "Garen tanque"
    r = gb.choose("Garen", builds, gb.context(["Jinx"], ["Garen", "Malphite", "Zac"], P.get))
    assert r["style"] == "AD" and not r["changed"]


def test_itens_contra_o_time_inimigo():
    import gamebuild as gb
    P = {"Soraka": {"tags": ["Support", "Mage"], "ranged": True, "dmg": "AP"},
         "Aatrox": {"tags": ["Fighter"], "frontline": True, "dmg": "AD"},
         "Lux": {"tags": ["Mage"], "ranged": True, "dmg": "AP"}, "Ahri": {"tags": ["Mage", "Assassin"], "ranged": True, "dmg": "AP"},
         "Jinx": {"tags": ["Marksman"], "ranged": True, "dmg": "AD"}, "Caitlyn": {"tags": ["Marksman"], "ranged": True, "dmg": "AD"},
         "Draven": {"tags": ["Marksman"], "ranged": True, "dmg": "AD"}}
    db = {1: {"name": "Principal 1", "stats": {"ad": 40}}, 2: {"name": "Principal 2", "stats": {"ad": 40}},
          3: {"name": "Principal 3", "stats": {"ad": 40}}, 4: {"name": "Comum 4", "stats": {"ad": 50}},
          5: {"name": "Comum 5", "stats": {"ad": 50}}, 6: {"name": "Comum 6", "stats": {"ad": 50}},
          7: {"name": "Comum 7", "stats": {"ad": 50}},
          3033: {"name": "Lembrete Mortal", "stats": {"ad": 35, "armorpen": 30}, "text": "Aplica Feridas Graves"},
          3156: {"name": "Mandíbula", "stats": {"ad": 60, "mr": 40}}, 3139: {"name": "Cimitarra", "stats": {"ad": 40, "mr": 40}},
          3102: {"name": "Véu", "stats": {"ap": 100, "mr": 40}},
          3047: {"name": "Botas", "stats": {"armor": 20}, "tags": ["Boots"]}}
    me = {"cls": "Marksman", "squishy": True}
    # nada especial: o caminho mais comprado, sem trocas
    n = gb.needs(["Jinx", "Caitlyn"], P.get, me)
    path = gb.adapt_items([1, 2, 3], [4, 5, 6, 7], n, "Marksman", db)
    assert [p["id"] for p in path] == [1, 2, 3, 4, 5, 6] and not any(p["swap"] for p in path)
    # Soraka e Aatrox: corte de cura; 3 de dano mágico: resistência mágica de atirador (não o Véu, que é de mago)
    n = gb.needs(["Soraka", "Aatrox", "Lux", "Ahri", "Jinx"], P.get, me)
    assert n[0][0] == "antiheal" and "Soraka" in n[0][2] and any(k == "mr" for k, _w, _t in n)
    path = gb.adapt_items([1, 2, 3], [4, 5, 6, 7], n, "Marksman", db)
    ids = [p["id"] for p in path]
    assert ids[:3] == [1, 2, 3] and 3033 in ids and (3156 in ids or 3139 in ids) and 3102 not in ids and len(ids) == 6
    assert next(p for p in path if p["id"] == 3033)["swap"].startswith("Soraka e Aatrox")
    # se um item comum do campeão já resolve, usa ele em vez do de reserva
    path = gb.adapt_items([1, 2, 3], [4, 3139, 5], n, "Marksman", db)
    assert 3139 in [p["id"] for p in path] and 3156 not in [p["id"] for p in path]
    # bota nunca entra no lugar de item
    assert 3047 not in [p["id"] for p in gb.adapt_items([1, 2, 3], [3047, 4, 5, 6], [], "Marksman", db)]


def test_akali_nao_recebe_build_ad():
    import gamebuild as gb
    # Akali é assassina de dano mágico: itens de mago, e os itens principais (AP) nunca saem do caminho
    assert gb.item_class(["Assassin"], "AP") == "Mage" and gb.item_class(["Assassin"], "AD") == "Assassin"
    assert gb.item_class(["Fighter", "Assassin"], "AD", "Tanque") == "Tank"
    db = {10: {"stats": {"ap": 90}}, 11: {"stats": {"ap": 80}}, 12: {"stats": {"ap": 70}}, 13: {"stats": {"ap": 100}},
          20: {"stats": {"ad": 60, "lethality": 18}}, 3165: {"stats": {"ap": 75}, "text": "Feridas Graves"},
          6609: {"stats": {"ad": 45}, "text": "Feridas Graves"}}
    need = [("antiheal", 4, "Soraka se cura muito")]
    path = gb.adapt_items([10, 11, 12], [20, 13], need, gb.item_class(["Assassin"], "AP"), db)
    ids = [p["id"] for p in path]
    assert ids[:3] == [10, 11, 12] and 3165 in ids and 6609 not in ids and 20 not in ids


def test_trocar_build_da_partida():
    from backend.minhasbuilds import MinhasBuildsMixin

    class B(MinhasBuildsMixin):
        _cfg = {"my_builds": []}
        def _items_info(self):
            return {}
        def _id(self, n):
            return None
        def game_build(self, champ, pos, allies, enemies):
            return {"ok": True, "form": None, "path": [{"id": 1, "name": "A", "swap": None}, {"id": 9, "name": "Corte", "swap": "cura"}]}
    b = B()
    opgg = {"core": [1, 2, 3], "next": [[4], [5]], "names": {}}
    auto = b._game_build_for("Akali", None, ["Soraka"], opgg, "middle", [])
    assert auto["id"] == "app" and [i["id"] for i in auto["items"]] == [1, 9] and auto["selected"] == ""
    b.set_game_build("opgg")
    r = b._game_build_for("Akali", None, ["Soraka"], opgg, "middle", [])
    assert r["id"] == "opgg" and [i["id"] for i in r["items"]] == [1, 2, 3, 4, 5] and r["selected"] == "opgg"
    b.set_game_build("app")
    assert b._game_build_for("Akali", None, ["Soraka"], opgg, "middle", [])["id"] == "app"
    b.set_game_build("apagada")  # build que não existe mais: volta para a automática
    assert b._game_build_for("Akali", None, ["Soraka"], opgg, "middle", [])["selected"] == ""
