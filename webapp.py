"""
LoL Pick Helper - interface nova (HTML dentro de uma janela do Windows, via pywebview).

A página ui/index.html chama os métodos da classe Backend por
window.pywebview.api.<método>(). Só sugere: nunca escolhe ou trava campeões.
"""
import copy
import html
import http.server
import json
import os
import re
import queue
import subprocess
import sys
import threading
import time
import urllib.error
import urllib.request
import urllib.parse
import webbrowser

import webview

import core
import opgg
import profiles
import mymatches
import analysis
import diary
import tftmatches
import relations
import tftset
import community
import curated
import runeguide
import lore
import loredata
import livegame
import shop
import sources
import stats

log = core.log


class ImageCache:
    """
    Artes dos campeões guardadas no seu PC (pasta de dados/images).
    Cada imagem é baixada uma vez do Data Dragon da Riot; se falhar, vem do
    cliente do LoL (quando aberto). A página pega as imagens por um servidor
    local em 127.0.0.1, só acessível do seu próprio computador.
    """
    DD = "https://ddragon.leagueoflegends.com/cdn"
    LCU_PATHS = {
        "icon": "/lol-game-data/assets/v1/champion-icons/{id}.png",
        "tiles": "/lol-game-data/assets/v1/champion-tiles/{id}/{id}000.jpg",
        "loading": "/lol-game-data/assets/v1/champion-tiles/{id}/{id}000.jpg",
        "splash": "/lol-game-data/assets/v1/champion-splashes/{id}/{id}000.jpg",
    }

    def __init__(self, backend):
        self.backend = backend
        self.dir = os.path.join(core.data_dir(), "images")
        os.makedirs(self.dir, exist_ok=True)
        self._locks = {}
        self._guard = threading.Lock()
        self._slots = threading.Semaphore(4)  # no máximo 4 downloads ao mesmo tempo
        cache = self

        class Handler(http.server.BaseHTTPRequestHandler):
            def log_message(self, *a):
                pass

            def do_GET(self):
                if self.path.startswith("/auth/callback"):
                    q = urllib.parse.parse_qs(urllib.parse.urlparse(self.path).query)
                    code, err = (q.get("code") or [""])[0], (q.get("error_description") or q.get("error") or [""])[0]
                    ok, msg = False, err or "O login não voltou com um código."
                    if code:
                        try:
                            u = cache.backend._community.finish_login(code)
                            ok, msg = True, f"Você entrou como {u['name']}."
                        except community.CommunityError as e:
                            msg = str(e)
                    body = (f"<!doctype html><meta charset=utf-8><title>LoL Pick Helper</title>"
                            f"<body style='font:16px system-ui;background:#0b1220;color:#e8eefc;display:grid;place-items:center;height:90vh'>"
                            f"<div style='text-align:center'><h2>{'Pronto!' if ok else 'Não deu certo'}</h2><p>{html.escape(msg)}</p>"
                            f"<p style='opacity:.7'>Pode fechar esta aba e voltar ao programa.</p></div>").encode("utf-8")
                    self.send_response(200)
                    self.send_header("Content-Type", "text/html; charset=utf-8")
                    self.end_headers()
                    self.wfile.write(body)
                    return
                t = re.fullmatch(r"/tftimg/(set/\d{1,3}/(?:tft-champion/tiles|tft-item|tft-trait)/[A-Za-z0-9_.-]{1,80}\.(?:jpg|png|svg))",
                                 self.path.split("?")[0])
                if t:
                    data = cache.tft_image(t.group(1))
                    if not data:
                        self.send_response(404)
                        self.send_header("Cache-Control", "max-age=3600")
                        self.end_headers()
                        return
                    ext = t.group(1).rsplit(".", 1)[1]
                    self.send_response(200)
                    self.send_header("Content-Type", {"svg": "image/svg+xml", "png": "image/png"}.get(ext, "image/jpeg"))
                    self.send_header("Cache-Control", "max-age=2592000")
                    self.end_headers()
                    self.wfile.write(data)
                    return
                m = re.fullmatch(r"/img/(icon|tiles|loading|splash|item|rune|spell|skinsplash|skinload)/([A-Za-z0-9_]{1,48})", self.path.split("?")[0])
                data = cache.get_fast(m.group(1), m.group(2)) if m else None
                temporary = False
                if not data and m and m.group(1) in ("tiles", "loading", "splash", "icon"):
                    data = cache.local_icon(m.group(2))  # enquanto a arte não baixa, mostra o ícone
                    temporary = data is not None
                if not data:
                    self.send_response(404)
                    self.send_header("Cache-Control", "no-store")
                    self.end_headers()
                    return
                self.send_response(200)
                self.send_header("Content-Type", "image/png" if data[:4] == b"\x89PNG" else "image/jpeg")
                self.send_header("Cache-Control", "no-store" if temporary else "max-age=604800")
                self.send_header("Access-Control-Allow-Origin", "*")
                self.end_headers()
                self.wfile.write(data)

        self.server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        self.base = f"http://127.0.0.1:{self.server.server_address[1]}"
        threading.Thread(target=self.server.serve_forever, daemon=True).start()

    def _download(self, url):
        req = urllib.request.Request(url, headers={"User-Agent": f"LoLPickHelper/{core.APP_VERSION}"})
        with self._slots:
            with urllib.request.urlopen(req, timeout=25) as r:
                return r.read()

    TFT_IMG = "https://c-tft-api.op.gg/img/"

    def tft_image(self, rel):
        """Imagem do TFT (unidade, item ou trait) guardada em disco; baixa na primeira vez.
        Imagens que não existem ficam marcadas por 1 dia para não tentar de novo a cada tela."""
        path = os.path.join(self.dir, "tft", *rel.split("/"))
        if os.path.isfile(path):
            if os.path.getsize(path) > 0:
                with open(path, "rb") as f:
                    return f.read()
            if time.time() - os.path.getmtime(path) < 86400:
                return None
        with self._guard:
            lock = self._locks.setdefault(("tft", rel), threading.Lock())
        with lock:
            if os.path.isfile(path) and os.path.getsize(path) > 0:
                with open(path, "rb") as f:
                    return f.read()
            os.makedirs(os.path.dirname(path), exist_ok=True)
            try:
                data = self._download(self.TFT_IMG + rel)
            except urllib.error.HTTPError as e:
                data = b"" if e.code == 404 else None
            except (urllib.error.URLError, OSError):
                data = None
            if data is not None:
                with open(path, "wb") as f:
                    f.write(data)
            return data or None

    def local_icon(self, alias, only_client=False):
        """Ícone salvo do cliente do LoL (pasta icons), usado como substituto temporário."""
        cid = self.backend._id(alias)
        if cid is None:
            return None
        paths = [os.path.join(core.icons_dir(), f"{cid}.png")]
        if not only_client:
            paths.insert(0, os.path.join(self.dir, "icon", alias + ".png"))
        for path in paths:
            if os.path.isfile(path) and os.path.getsize(path) > 0:
                with open(path, "rb") as f:
                    return f.read()
        return None

    def _skin_from_lcu(self, kind, alias):
        """Arte de uma skin direto do cliente do LoL (instantâneo, sem internet)."""
        name, _, num = alias.rpartition("_")
        cid = self.backend._id(name)
        creds = core.find_credentials(self.backend._cfg.get("install_dir", ""), scan_process=False)
        if cid is None or not creds or not num.isdigit():
            return None
        sid = cid * 1000 + int(num)
        path = (f"/lol-game-data/assets/v1/champion-splashes/{cid}/{sid}.jpg" if kind == "skinsplash"
                else f"/lol-game-data/assets/v1/champion-tiles/{cid}/{sid}.jpg")
        return core.LCU(*creds).get_bytes(path)

    def get_fast(self, kind, alias, wait=2.5):
        """Responde em no máximo `wait` segundos; se a arte ainda não chegou, continua baixando por trás."""
        path = os.path.join(self.dir, kind, alias + (".png" if kind in ("icon", "item", "rune", "spell") else ".jpg"))
        if os.path.isfile(path) and os.path.getsize(path) > 0:
            with open(path, "rb") as f:
                return f.read()
        t = threading.Thread(target=self.get, args=(kind, alias), daemon=True)
        t.start()
        t.join(wait)
        if os.path.isfile(path) and os.path.getsize(path) > 0:
            with open(path, "rb") as f:
                return f.read()
        return None

    def prewarm(self, aliases):
        """Baixa em segundo plano as artes dos seus campeões, uma de cada vez."""
        def run():
            for a in aliases:
                for kind in ("icon", "tiles"):
                    try:
                        self.get(kind, a)
                    except Exception:
                        core.log_swallowed()
        threading.Thread(target=run, daemon=True).start()

    def _rune_urls(self, rid):
        info = self.backend._extras["runes"].get(int(rid)) if rid.isdigit() else None
        return [f"{self.DD}/img/{info['icon']}"] if info and info.get("icon") else []

    def _spell_urls(self, sid, version):
        info = self.backend._extras["spells"].get(int(sid)) if sid.isdigit() else None
        return [f"{self.DD}/{version}/img/spell/{info['image']}"] if info and version else []

    def _from_lcu(self, kind, alias):
        cid = self.backend._id(alias)
        creds = core.find_credentials(self.backend._cfg.get("install_dir", ""), scan_process=False)
        if cid is None or not creds:
            return None
        return core.LCU(*creds).get_bytes(self.LCU_PATHS[kind].format(id=cid))

    def get(self, kind, alias):
        path = os.path.join(self.dir, kind, alias + (".png" if kind in ("icon", "item", "rune", "spell") else ".jpg"))
        if os.path.isfile(path) and os.path.getsize(path) > 0:
            with open(path, "rb") as f:
                return f.read()
        with self._guard:
            lock = self._locks.setdefault((kind, alias), threading.Lock())
        with lock:  # evita baixar a mesma imagem duas vezes ao mesmo tempo
            if os.path.isfile(path) and os.path.getsize(path) > 0:
                with open(path, "rb") as f:
                    return f.read()
            version = self.backend._dd_version
            urls = {
                "icon": [f"{self.DD}/{version}/img/champion/{alias}.png"] if version else [],
                "tiles": [f"{self.DD}/img/champion/tiles/{alias}_0.jpg",
                          f"{self.DD}/img/champion/loading/{alias}_0.jpg"],
                "loading": [f"{self.DD}/img/champion/loading/{alias}_0.jpg"],
                "splash": [f"{self.DD}/img/champion/splash/{alias}_0.jpg"],
                "item": [f"{self.DD}/{version}/img/item/{alias}.png"] if version else [],
                "rune": self._rune_urls(alias),
                "spell": self._spell_urls(alias, version),
                "skinsplash": [f"{self.DD}/img/champion/splash/{alias}.jpg"],
                "skinload": [f"{self.DD}/img/champion/loading/{alias}.jpg"],
            }[kind]
            if kind == "icon":
                urls.append(f"{self.DD}/img/champion/tiles/{alias}_0.jpg")
            data = None
            if kind == "icon":  # ícones já salvos do cliente do LoL
                data = self.local_icon(alias, only_client=True)
            if not data and kind == "skinsplash":
                try:
                    data = self._skin_from_lcu(kind, alias)
                except (urllib.error.URLError, OSError, ValueError):
                    data = None
            if not data and kind in self.LCU_PATHS:  # cliente aberto: arte local, sem internet
                try:
                    data = self._from_lcu(kind, alias)
                except (urllib.error.URLError, OSError, ValueError):
                    data = None
            for url in ([] if data else urls):
                for attempt in range(2):
                    try:
                        data = self._download(url)
                        break
                    except urllib.error.HTTPError as e:
                        if e.code == 404:
                            break
                    except (urllib.error.URLError, OSError):
                        pass
                if data:
                    break
            if data:
                os.makedirs(os.path.dirname(path), exist_ok=True)
                tmp = path + ".tmp"
                with open(tmp, "wb") as f:
                    f.write(data)
                os.replace(tmp, path)
            return data


def palette_from_image(data):
    """Tema escuro com as cores fortes de uma imagem (contraste de leitura garantido)."""
    import colorsys
    import io
    from PIL import Image
    im = Image.open(io.BytesIO(data)).convert("RGB")
    im.thumbnail((96, 96))
    q = im.quantize(colors=10, method=Image.Quantize.MEDIANCUT)
    pal = q.getpalette()[:30]
    counts = sorted(q.getcolors() or [], reverse=True)
    total = sum(c for c, _ in counts) or 1
    cols = []
    for n, idx in counts:
        r, g, b = pal[idx * 3:idx * 3 + 3]
        h, s, v = colorsys.rgb_to_hsv(r / 255, g / 255, b / 255)
        cols.append({"h": h, "s": s, "v": v, "share": n / total})

    def lum(rgb):
        f = lambda c: c / 12.92 if c <= .03928 else ((c + .055) / 1.055) ** 2.4
        r, g, b = (f(x) for x in rgb)
        return .2126 * r + .7152 * g + .0722 * b

    def hexc(h, s, v):
        r, g, b = colorsys.hsv_to_rgb(h % 1, max(0, min(1, s)), max(0, min(1, v)))
        return "#%02X%02X%02X" % (round(r * 255), round(g * 255), round(b * 255)), (r, g, b)

    vivid = sorted(cols, key=lambda c: -(c["s"] * c["v"] * (0.35 + c["share"])))
    acc = vivid[0] if vivid and vivid[0]["s"] > .25 else {"h": 0.11, "s": .55, "v": .78}
    second = next((c for c in vivid[1:] if min(abs(c["h"] - acc["h"]), 1 - abs(c["h"] - acc["h"])) > .12 and c["s"] > .25), None)
    dom = max(cols, key=lambda c: c["share"]) if cols else acc
    base_h, base_s = (dom["h"], min(.55, dom["s"] + .15)) if dom["s"] > .12 else (acc["h"], .45)
    abyss, abyss_rgb = hexc(base_h, base_s, .055)
    # destaque claro o bastante para leitura sobre o fundo (contraste >= 4,5)
    s, v = max(.45, acc["s"]), max(.7, acc["v"])
    while True:
        gold, rgb = hexc(acc["h"], s, v)
        if (lum(rgb) + .05) / (lum(abyss_rgb) + .05) >= 4.5 or v >= 1 and s <= .3:
            break
        v, s = min(1, v + .04), (s - .04 if v >= 1 else s)
    good_h = second["h"] if second else (acc["h"] + .45) % 1
    return {
        "--gold": gold, "--gold-dim": hexc(acc["h"], min(1, s + .1), .42)[0],
        "--good": hexc(good_h, .55, .92)[0], "--bad": "#FF7A85",
        "--abyss": abyss, "--deep": hexc(base_h, base_s, .1)[0], "--deep2": hexc(base_h, base_s, .14)[0],
        "--line": hexc(base_h, base_s * .8, .26)[0], "--parch": hexc(acc["h"], .07, .96)[0],
        "--muted": hexc(base_h, .16, .72)[0],
    }



ITEM_STAT_KEYS = [  # (chave, como aparece na descrição em pt-BR)
    ("ad", "dano de ataque"), ("ap", "poder de habilidade"), ("critdmg", "dano de acerto crítico"), ("hp", "vida"), ("armor", "armadura"),
    ("mr", "resistência mágica"), ("as", "velocidade de ataque"), ("crit", "chance de acerto crítico"),
    ("haste", "aceleração de habilidade"), ("lethality", "letalidade"), ("armorpen", "penetração de armadura"),
    ("magicpen", "penetração mágica"), ("mana", "mana"), ("ms", "velocidade de movimento"),
    ("lifesteal", "roubo de vida"), ("omnivamp", "omnivampirismo"), ("hpregen", "regeneração de vida base"),
    ("manaregen", "regeneração de mana base"), ("heal", "poder de cura e escudo"), ("heal", "cura e resistência do escudo"),
    ("tenacity", "tenacidade"), ("hpregen", "regeneração de vida"), ("manaregen", "regeneração de mana"), ("lifesteal", "vampirismo"),
]


def _item_stats(desc):
    """Atributos do bloco <stats> da descrição do item: {chave: valor} (porcentagens como número)."""
    m = re.search(r"<stats>(.*?)</stats>", desc or "", re.S | re.I)
    out = {}
    if not m:
        return out
    for line in re.split(r"<br\s*/?>", m.group(1)):
        txt = re.sub(r"<[^>]+>", "", line).strip().lower()
        n = re.match(r"([\d.,]+)\s*(%?)\s*(?:de\s+)?(.*)", txt)
        if not n:
            continue
        try:
            val = float(n.group(1).replace(",", "."))
        except ValueError:
            continue
        label = n.group(3).strip()
        for key, name in ITEM_STAT_KEYS:
            if label.startswith(name):
                out[key] = out.get(key, 0) + val
                break
    return out


def _item_text(desc):
    """Descrição do item sem o bloco de atributos, em texto simples (efeitos passivos e ativos)."""
    d = re.sub(r"<stats>.*?</stats>", "", desc or "", flags=re.S | re.I)
    d = re.sub(r"<br\s*/?>", "\n", d)
    d = re.sub(r"<(passive|active)>(.*?)</\1>", lambda m: m.group(2) + ":", d)
    d = re.sub(r"<[^>]+>", "", d)
    return re.sub(r"\n{2,}", "\n", d).strip()[:900]

class Backend:
    def __init__(self):
        self._lock = threading.RLock()
        self._window = None
        self._cfg = core.load_config()
        self._stop = threading.Event()
        self._q = queue.Queue()

        # campeões: id -> {"name", "alias"} ; names_index: nome normalizado -> id
        self._dd_version, self._champs = core.load_ddragon_cache()
        self._champs = {k: v for k, v in self._champs.items() if core.is_real_champion(k)}
        self._extras = core.load_extras_cache()
        for cid, name in core.load_champion_cache().items():
            self._champs.setdefault(cid, {"name": name, "alias": core.guess_alias(name)})
        self._names_index = {}
        self._reindex()
        self._champs_rev = 1

        self._status = {"text": "Iniciando…", "level": "warn"}
        self._session = None
        self._cfg_rev = 0
        self._db = stats.StatsDB(shared=True)
        self._stats_stop = threading.Event()
        self._stats_thread = None
        self._stats_state = {"busy": False, "progress": 0.0, "msg": "", "error": None, "event_id": 0}
        self._stats_rev = 0
        self._memo_key = None
        self._memo = None
        self._drafts_path = os.path.join(core.data_dir(), "drafts.json")
        self._drafts = self._load_drafts()
        self._draft_open = None   # seleção em andamento
        self._last_game = None
        self._update = None
        self._overlay_win = None
        self._arena_last = None       # seu campeão na Arena depois que a seleção acaba
        self._arena_opened = None     # campeão cuja build da Arena já foi aberta nesta partida
        self._tft_owned = set()
        self._tft_in_game = False
        self._phase = None
        self._game_found = False
        self._ingame = None           # partida em andamento: modo e o seu campeão
        self._dodge_at, self._dodge_requeue = 0, False
        self._shop = shop.ShopReader(self._shop_targets)
        self._shop.offset_y = float(self._cfg.get("shop_offset", 0.0))
        self._shop.mark_game = bool(self._cfg.get("tft_mark_game", True))
        self._shop.on_buy = self._tft_bought
        threading.Thread(target=self._tft_watch, daemon=True).start()
        self._summary_rev = -1
        self._summary = None

        self._images = ImageCache(self)
        self._community = community.Community()
        self._mm = mymatches.MyMatches()
        self._mm.role_guess = lambda cid: (self._roles(cid) or [""])[0] if cid is not None else ""
        self._diary = diary.Diary()
        self._tftm = tftmatches.TFTMatches()
        self._sync_matches(delay=15)
        self._opgg = opgg.Provider(on_update=self._opgg_updated)
        self._apply_auto_pool()
        self._prefetch()
        self._prewarm_art()

        threading.Thread(target=core.watch_client,
                         args=(self._q, lambda: self._cfg.get("install_dir", ""), self._stop), daemon=True).start()
        threading.Thread(target=self._pump, daemon=True).start()
        threading.Thread(target=self._load_ddragon, daemon=True).start()
        threading.Thread(target=self._watch_patch, daemon=True).start()
        threading.Thread(target=self._check_update, daemon=True).start()

    # ------------------------------------------------------------ internos
    def _reindex(self):
        idx = {}
        for cid, c in sorted(self._champs.items(), reverse=True):  # ids menores ganham em caso de nome repetido
            if not core.is_real_champion(cid):
                continue
            for n in (c.get("name"), c.get("alias"), *c.get("other_names", [])):
                if n:
                    idx[core.norm(n)] = cid
        self._names_index = idx

    def _id(self, name):
        return self._names_index.get(core.norm(name))

    def _canon(self, name):
        cid = self._id(name)
        return self._champs[cid]["name"] if cid in self._champs else name

    def _alias(self, name):
        cid = self._id(name)
        if cid in self._champs and self._champs[cid].get("alias"):
            return self._champs[cid]["alias"]
        return core.guess_alias(name)

    def _champ_obj(self, name):
        return {"name": self._canon(name), "alias": self._alias(name)}

    def _prewarm_art(self):
        aliases = []
        for champs in self._cfg["pool"].values():
            for c in champs:
                a = self._alias(c["champ"])
                if a not in aliases:
                    aliases.append(a)
        self._images.prewarm(aliases)

    # ---- histórico de seleções e resultados -------------------------------
    def _load_drafts(self):
        try:
            with open(self._drafts_path, encoding="utf-8") as f:
                d = json.load(f)
            return d if isinstance(d, list) else []
        except (OSError, ValueError):
            return []

    def _save_drafts(self):
        try:
            tmp = self._drafts_path + ".tmp"
            with open(tmp, "w", encoding="utf-8") as f:
                json.dump(self._drafts[-300:], f, ensure_ascii=False)
            os.replace(tmp, self._drafts_path)
        except OSError:
            pass

    def _track_draft(self, live):
        """Anota a recomendação enquanto você ainda não travou o campeão."""
        s = self._session
        if not s or not live:
            return
        d = self._draft_open or {"ts": time.time(), "position": s.get("position", "")}
        if not s.get("my_locked") and live["results"]:
            d["recommended"] = live["results"][0]["champ"]
            d["score"] = live["results"][0]["score"]
        if s.get("my_champion"):
            d["picked"] = self._canon(s["my_champion"])
        if live.get("lane"):
            d["lane"] = live["lane"]
        d["enemies"] = [e["name"] for e in live["enemies"]]
        self._draft_open = d

    def _close_draft(self):
        d = self._draft_open
        self._draft_open = None
        if d and d.get("picked"):
            d["result"] = None
            self._drafts.append(d)
            self._save_drafts()

    def _sync_matches(self, delay=0):
        """Atualiza as suas partidas guardadas, lendo do cliente do LoL, em segundo plano."""
        def run():
            if delay:
                time.sleep(delay)
            lcu = self._lcu()
            if lcu:
                self._mm.sync(lcu)
                with self._lock:
                    changed = self._apply_auto_pool()
                    games = self._mm.games()
                    lg = self._last_game or {}
                    if games and lg.get("result") in ("win", "loss") and games[0]["ts"] >= (lg.get("ts") or 0) - 4 * 3600 \
                            and getattr(self, "_report_seen", None) != games[0]["id"]:
                        self._report_ready = {"id": games[0]["id"], "champ": self._champ_obj(
                            (self._champs.get(games[0]["champ"]) or {}).get("name") or ""), "win": games[0]["win"]}
                    self._stats_rev += 1
                if changed:
                    self._prefetch()
        threading.Thread(target=run, daemon=True).start()

    def _game_ended(self, g):
        self._sync_matches(delay=20)
        champ = self._canon(g.get("champion") or "")
        entry = next((d for d in reversed(self._drafts)
                      if d.get("result") is None and d.get("picked") and core.norm(d["picked"]) == core.norm(champ)
                      and time.time() - d.get("ts", 0) < 4 * 3600), None)
        if entry is None:  # partida sem seleção registrada (ex.: programa aberto depois)
            entry = {"ts": g.get("ts", time.time()), "position": "", "picked": champ}
            self._drafts.append(entry)
        entry["result"] = "remake" if g.get("remake") else "win" if g.get("win") else "loss"
        entry["length"] = g.get("length", 0)
        if g.get("remake"):  # remake não conta no histórico nem gera relatório
            self._save_drafts()
            self._last_game = dict(entry)
            return
        for k in ("kda", "cs", "damage", "items"):
            if g.get(k) is not None:
                entry[k] = g[k]
        threading.Thread(target=self._post_game, args=(entry,), daemon=True).start()
        self._save_drafts()
        self._last_game = dict(entry)

    def _post_game(self, entry):
        """Resumo pós-jogo: comparou a build com a recomendada e com a média do campeão."""
        try:
            champ, pos = entry.get("picked"), entry.get("position") or None
            page = self.champion_page(champ, pos) if champ else {"ok": False}
            if page.get("ok"):
                core_ids = [it["id"] for it in ((page.get("core_list") or [{}])[0].get("items") or [])]
                made = set(entry.get("items") or [])
                entry["build"] = {"recommended": [{"id": i, "name": n} for i, n in
                                                  ((it["id"], it["name"]) for it in ((page.get("core_list") or [{}])[0].get("items") or []))],
                                  "hit": sum(1 for i in core_ids if i in made), "of": len(core_ids)}
                st = page.get("stats") or {}
                entry["champWr"] = st.get("win_rate")
                entry["champKda"] = st.get("kda")
            with self._lock:
                self._save_drafts()
                if self._last_game and self._last_game.get("ts") == entry.get("ts"):
                    self._last_game = dict(entry)
            self._stats_rev += 1
        except Exception:
            core.log_swallowed()

    # ---- atualização automática ----------------------------------------
    @staticmethod
    def _version_tuple(v):
        return tuple(int(x) for x in re.findall(r"\d+", str(v))[:3]) or (0,)

    def _check_update(self):
        """Procura uma versão nova publicada no GitHub (uma vez ao abrir e a cada 6 horas)."""
        while not self._stop.is_set():
            if self._cfg.get("update_notify", True):
                self._check_update_once()
            self._stop.wait(6 * 3600)

    def _check_update_once(self):
        try:
            req = urllib.request.Request(f"https://api.github.com/repos/{core.UPDATE_REPO}/releases/latest",
                                         headers={"Accept": "application/vnd.github+json",
                                                  "User-Agent": f"LoLPickHelper/{core.APP_VERSION}"})
            with urllib.request.urlopen(req, timeout=15) as r:
                rel = json.loads(r.read().decode("utf-8"))
            assets = rel.get("assets", [])
            asset = next((a for a in assets if a.get("name", "").lower().endswith(".exe")), None)
            sums = next((a for a in assets if a.get("name", "").upper() == "SHA256SUMS.TXT"), None)
            if asset and self._version_tuple(rel.get("tag_name")) > self._version_tuple(core.APP_VERSION):
                self._update = {"version": str(rel.get("tag_name", "")).lstrip("v"), "url": asset["browser_download_url"],
                                "name": asset.get("name", ""), "sums_url": (sums or {}).get("browser_download_url"),
                                "notes": (rel.get("body") or "")[:600], "size": asset.get("size", 0), "state": "available"}
        except (urllib.error.URLError, OSError, ValueError, KeyError):
            pass

    @staticmethod
    def _update_url_ok(url):
        """Só baixa atualização de uma release deste repositório no GitHub."""
        u = urllib.parse.urlparse(str(url or ""))
        return u.scheme == "https" and u.hostname == "github.com" and \
            u.path.startswith(f"/{core.UPDATE_REPO}/releases/download/")

    @staticmethod
    def _expected_sha256(text, name):
        """Acha o SHA-256 do arquivo `name` num SHA256SUMS ("<hash>  <arquivo>", um por linha)."""
        for line in str(text).splitlines():
            m = re.fullmatch(r"\s*([0-9a-fA-F]{64})\s+\*?(.+?)\s*", line)
            if m and name and m.group(2).lower() == name.lower():
                return m.group(1).lower()
        return None

    def install_update(self):
        """Baixa o instalador da versão nova, abre e fecha o programa para ele atualizar."""
        up = self._update
        if not up:
            return {"ok": False, "msg": "Nenhuma atualização disponível."}
        import hashlib
        import tempfile
        manual = f"Baixe a versão {up['version']} pelo site: {core.SITE_URL}"
        if not self._update_url_ok(up.get("url")) or not self._update_url_ok(up.get("sums_url")):
            return {"ok": False, "msg": f"Essa versão não tem a soma de verificação do instalador. {manual}"}
        up["state"] = "downloading"
        path = os.path.join(tempfile.gettempdir(), f"LoLPickHelper-Setup-{up['version']}.exe")
        try:
            req = urllib.request.Request(up["sums_url"], headers={"User-Agent": f"LoLPickHelper/{core.APP_VERSION}"})
            with urllib.request.urlopen(req, timeout=30) as r:
                expected = self._expected_sha256(r.read(64 * 1024).decode("utf-8", "replace"), up.get("name", ""))
            if not expected:
                up["state"] = "available"
                return {"ok": False, "msg": f"A soma de verificação do instalador não foi encontrada. {manual}"}
            digest = hashlib.sha256()
            req = urllib.request.Request(up["url"], headers={"User-Agent": f"LoLPickHelper/{core.APP_VERSION}"})
            with urllib.request.urlopen(req, timeout=120) as r, open(path + ".part", "wb") as f:
                while True:
                    chunk = r.read(256 * 1024)
                    if not chunk:
                        break
                    digest.update(chunk)
                    f.write(chunk)
            if digest.hexdigest() != expected:
                os.remove(path + ".part")
                up["state"] = "available"
                log.warning("Atualização %s: SHA-256 não confere (esperado %s, veio %s)", up["version"], expected, digest.hexdigest())
                return {"ok": False, "msg": f"O instalador baixado não confere com a soma de verificação e foi apagado. {manual}"}
            os.replace(path + ".part", path)
        except (urllib.error.URLError, OSError) as e:
            up["state"] = "available"
            log.warning("Atualização %s: falha no download: %r", up.get("version"), e)
            return {"ok": False, "msg": f"Não consegui baixar a atualização ({e.__class__.__name__})."}
        up["state"] = "installing"
        if os.name == "nt":
            subprocess.Popen([path, "/SILENT", "/SP-", "/NORESTART", "/CLOSEAPPLICATIONS"], close_fds=True)
            threading.Timer(1.5, lambda: self._window and self._window.destroy()).start()
        return {"ok": True, "msg": f"Instalando a versão {up['version']}…"}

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

    MODE_LABEL = {"aram": "ARAM", "mayhem": "ARAM: Caos", "arena": "Arena", "sr": "Summoner's Rift"}

    # campeões com controle de grupo forte e confiável (atordoar, prender, arremessar...)
    CC_ALIASES = set("""Leona Nautilus Thresh Blitzcrank Alistar Rell Amumu Malphite Sejuani Zac Rakan Maokai Ornn Sion
        Lissandra Annie Morgana Lux Veigar Ashe Varus Leblanc Ahri Galio TwistedFate Taric Braum Nami Zyra Seraphine Neeko
        Vi JarvanIV Rammus Skarner Poppy Warwick XinZhao Hecarim Diana Kennen Orianna Syndra Swain Pantheon Renekton
        Gragas Nunu Volibear Shen Gnar KSante TahmKench Bard Pyke Fiddlesticks Xerath Zoe Vex Hwei Aurora Sett Nasus
        Jax Irelia Riven Cassiopeia Karma Lulu Janna Milio Renata Yuumi Elise Rengar Zeri Jinx Caitlyn Sona Ivern Briar""".split())

    # itens contra time cheio de dano mágico (AP) ou físico (AD), por classe do seu campeão
    COUNTER_ITEMS = {
        "AP": {"Marksman": [3139, 3091, 3156, 3111], "Fighter": [3156, 3065, 3091, 3111], "Tank": [4401, 2504, 3065, 3111],
               "Mage": [3102, 3111], "Assassin": [3156, 3814, 3111], "Support": [3222, 3190, 3111]},
        "AD": {"Marksman": [3026, 6333, 3047], "Fighter": [6333, 3143, 3053, 3047], "Tank": [3143, 3110, 3075, 3047],
               "Mage": [3157, 3047], "Assassin": [3026, 6333, 3047], "Support": [3109, 3047]},
    }

    def _items_info(self):
        """Nomes dos itens em português (Data Dragon), para conferir que o item ainda existe."""
        if getattr(self, "_items_cache", None) is not None:
            return self._items_cache
        path = os.path.join(core.data_dir(), "items.json")
        try:
            d = json.load(open(path, encoding="utf-8"))
            if d.get("v") == self._dd_version:
                self._items_cache = {int(k): v for k, v in d["items"].items()}
                return self._items_cache
        except (OSError, ValueError, KeyError):
            pass
        try:
            data = sources.http_get(f"{core.DDRAGON}/cdn/{self._dd_version}/data/pt_BR/item.json", timeout=10).get("data") or {}
            items = {int(k): v.get("name") for k, v in data.items() if k.isdigit() and (v.get("gold") or {}).get("purchasable", True)}
            json.dump({"v": self._dd_version, "items": items}, open(path, "w", encoding="utf-8"))
            self._items_cache = items
        except (urllib.error.URLError, OSError, ValueError):
            self._items_cache = {}
        return self._items_cache

    def _item_all(self):
        """Todos os itens do Data Dragon (todos os mapas e modos), com atributos, preço, receita e mapas."""
        st = getattr(self, "_itree", None)
        if st is None:
            st = self._itree = {"v": None, "data": {}, "loading": False}
            try:
                with open(os.path.join(core.data_dir(), "items_tree.json"), encoding="utf-8") as f:
                    disk = json.load(f)
                st["v"] = disk.get("v") if disk.get("fmt") == 3 else None
                if disk.get("fmt") == 3:
                    st["data"] = {int(k): v for k, v in (disk.get("data") or {}).items()}
            except (OSError, ValueError):
                pass
        if self._dd_version and st["v"] != self._dd_version and not st["loading"]:
            st["loading"] = True

            def load(ver=self._dd_version):
                try:
                    raw = sources.http_get(f"{core.DDRAGON}/cdn/{ver}/data/pt_BR/item.json", timeout=20).get("data") or {}
                    data = {}
                    for k, v in raw.items():
                        if not k.isdigit():
                            continue
                        g = v.get("gold") or {}
                        desc = v.get("description") or ""
                        maps = v.get("maps") or {}
                        data[int(k)] = {"name": v.get("name"), "total": g.get("total", 0),
                                        "from": [int(x) for x in v.get("from") or [] if str(x).isdigit()],
                                        "into": [int(x) for x in v.get("into") or [] if str(x).isdigit()],
                                        "tags": v.get("tags") or [], "stats": _item_stats(desc),
                                        "text": _item_text(desc), "plain": v.get("plaintext") or "",
                                        "buy": bool(g.get("purchasable", True)), "depth": v.get("depth") or 1,
                                        "maps": [m for m in ("11", "12", "30") if maps.get(m)],
                                        "store": v.get("inStore", True) is not False and not v.get("requiredAlly") and not v.get("hideFromAll"),
                                        "img": (v.get("image") or {}).get("full") or f"{k}.png"}
                    if data:
                        st["v"], st["data"] = ver, data
                        with open(os.path.join(core.data_dir(), "items_tree.json"), "w", encoding="utf-8") as f:
                            json.dump({"v": ver, "fmt": 3, "data": data}, f, ensure_ascii=False)
                except (urllib.error.URLError, OSError, ValueError):
                    pass
                finally:
                    st["loading"] = False
            threading.Thread(target=load, daemon=True).start()
        return st["data"]

    @staticmethod
    def _sr_ids(data):
        """Itens do Summoner's Rift de verdade: compráveis na loja, sem as cópias de outros modos (IDs de 6 dígitos)."""
        best = {}
        for i, it in data.items():
            if i >= 100000 or ("maps" in it and "11" not in (it.get("maps") or [])) or not it.get("store", True):
                continue
            if not it.get("buy", True) and not it.get("from"):
                continue
            nm = it.get("name")
            if nm not in best or i < best[nm]:
                best[nm] = i
        return set(best.values())

    def _item_tree(self):
        """Receitas dos itens do Summoner's Rift (Data Dragon): nome, preço total, de que é feito e no que vira."""
        data = self._item_all()
        ids = self._sr_ids(data)
        return {i: data[i] for i in ids}

    @staticmethod
    def item_class(it):
        """Classe do item como na loja do jogo: atirador, assassino, lutador, mago, tanque, suporte."""
        s, tags = it.get("stats") or {}, set(it.get("tags") or [])
        if "Boots" in tags:
            return "botas"
        if "Consumable" in tags or (it.get("total", 0) <= 500 and not it.get("from") and it.get("depth", 1) == 1 and "Trinket" in tags):
            return "consumivel"
        if "Jungle" in tags or "Lane" in tags or (not it.get("from") and not it.get("into") and it.get("total", 0) <= 500):
            return "inicial"
        if it.get("into") and it.get("depth", 1) < 3:
            return "componente"
        if s.get("heal") or "GoldPer" in tags or (s.get("manaregen") and not s.get("ad") and not s.get("lethality")):
            return "suporte"
        if s.get("crit") or (s.get("as") and s.get("ad") and not s.get("hp")):
            return "atirador"
        if s.get("lethality") and not s.get("hp"):
            return "assassino"
        if s.get("ad") or (s.get("as") and s.get("hp")):
            return "lutador"
        if s.get("ap"):
            return "mago"
        if s.get("hp") or s.get("armor") or s.get("mr"):
            return "tanque"
        return "outros"

    def item_library(self):
        """Itens por modo: Summoner's Rift (por classe), só da Arena e só do ARAM/ARAM: Caos."""
        data = self._item_all()
        if not data:
            return {"ok": False, "loading": True, "msg": "Baixando a lista de itens do patch…"}
        sr = self._sr_ids(data)
        sr_names = {data[i]["name"] for i in sr}

        def pack(i, mode):
            it = data[i]
            return {"id": i, "name": it["name"], "cost": it["total"], "stats": it.get("stats") or {}, "img": it.get("img") or f"{i}.png",
                    "tags": it.get("tags") or [], "text": it.get("text") or "", "plain": it.get("plain") or "",
                    "from": [x for x in it.get("from") or [] if x in data], "into": [x for x in it.get("into") or [] if x in data and (mode != "sr" or x in sr)],
                    "depth": it.get("depth") or 1, "mode": mode, "cls": self.item_class(it)}

        def only(mapk, skip=lambda i: False):
            best = {}
            for i, it in data.items():
                if mapk not in (it.get("maps") or []) or "11" in (it.get("maps") or []) or not it.get("store", True) or not it.get("buy", True):
                    continue
                if it["name"] in sr_names or skip(i) or not it.get("total"):
                    continue
                if it["name"] not in best or i < best[it["name"]]:
                    best[it["name"]] = i
            return best.values()
        items = [pack(i, "sr") for i in sr if data[i].get("total")]
        items += [pack(i, "arena") for i in only("30")]
        items += [pack(i, "aram") for i in only("12", lambda i: 770000 <= i < 780000)]
        items.sort(key=lambda x: (-x["depth"], x["name"]))
        return {"ok": True, "version": self._dd_version, "items": items}

    def intro_look(self):
        """Tema salvo, para a abertura já sair com as cores certas."""
        th = self._cfg.get("theme", "padrao")
        pal = {k: v for k, v in (self._cfg.get("skin_palette") or {}).items() if str(k).startswith("--")} if th == "skin" else None
        return {"theme": th, "palette": pal}

    def fit_assist(self, height, inner=None):
        """A janelinha da partida cresce ou diminui para caber tudo, sem barra de rolagem."""
        win = getattr(self, "_assist_win", None)
        if win is None:
            return False
        try:
            import ctypes
            sh = ctypes.windll.user32.GetSystemMetrics(1) if os.name == "nt" else 1080
        except Exception:
            core.log_swallowed()
            sh = 1080
        cur = getattr(self, "_assist_h", 760)
        want = cur + (int(height) - int(inner)) if inner else int(height)  # corrige a diferença medida dentro da janela
        h = int(max(300, min(want, sh - 60)))
        if abs(h - cur) < 6:
            return True
        self._assist_h = h
        try:
            win.resize(getattr(self, "_assist_w", 460), h)
        except Exception:
            core.log_swallowed()
            return False
        return True

    def _has_cc(self, cid):
        return ((self._champs.get(cid) or {}).get("alias") or "") in self.CC_ALIASES

    def _profiles(self):
        """Perfis dos campeões do patch atual (lidos do Data Dragon uma vez por patch, em segundo plano)."""
        st = getattr(self, "_prof", None)
        if st is None:
            st = self._prof = {"v": None, "data": {}, "loading": False}
            try:
                with open(os.path.join(core.data_dir(), "champ_profiles.json"), encoding="utf-8") as f:
                    disk = json.load(f)
                st["v"], st["data"] = disk.get("v"), {int(k): v for k, v in (disk.get("data") or {}).items()}
            except (OSError, ValueError):
                pass
        if self._dd_version and st["v"] != self._dd_version and not st["loading"]:
            st["loading"] = True

            def build(ver=self._dd_version):
                try:
                    req = urllib.request.Request(f"{core.DDRAGON}/cdn/{ver}/data/pt_BR/championFull.json",
                                                 headers={"User-Agent": f"LoLPickHelper/{core.APP_VERSION}"})
                    with urllib.request.urlopen(req, timeout=60) as r:
                        full = json.loads(r.read().decode("utf-8")).get("data") or {}
                    data = profiles.build_profiles(full)
                    try:  # textos para a explicação do campeão (habilidades e dicas do próprio jogo)
                        det = profiles.build_details(full)
                        with open(os.path.join(core.data_dir(), "champ_details.json"), "w", encoding="utf-8") as f:
                            json.dump({"v": ver, "data": det}, f, ensure_ascii=False)
                        self._details = {"v": ver, "data": det}
                    except Exception:
                        core.log_error("detalhes dos campeões")
                    if data:
                        st["v"], st["data"] = ver, data
                        with open(os.path.join(core.data_dir(), "champ_profiles.json"), "w", encoding="utf-8") as f:
                            json.dump({"v": ver, "data": data}, f, ensure_ascii=False)
                except (urllib.error.URLError, OSError, ValueError):
                    pass
                finally:
                    st["loading"] = False
            threading.Thread(target=build, daemon=True).start()
        return st["data"]

    def _champ_details(self):
        d = getattr(self, "_details", None)
        if d is None:
            try:
                with open(os.path.join(core.data_dir(), "champ_details.json"), encoding="utf-8") as f:
                    d = json.load(f)
            except (OSError, ValueError):
                d = {"v": None, "data": {}}
            self._details = d
        stale = d.get("v") != self._dd_version or (d.get("data") and not any("skins" in v and "img" in (v.get("passive") or {}) for v in list(d["data"].values())[:3]))
        if stale and getattr(self, "_prof", None) and not self._prof.get("loading"):
            self._prof["v"] = None  # refaz perfis e detalhes no patch novo
            self._profiles()
        return d.get("data") or {}

    def champion_combos(self, name, pos=None):
        """Combos do OP.GG para o campeão (nome e vídeo)."""
        cid = self._id(self._canon(name))
        if cid is None:
            return {"ok": False, "combos": []}
        try:
            return {"ok": True, "combos": self._opgg.skill_combos(cid, pos)}
        except opgg.OPGGError as e:
            return {"ok": False, "combos": [], "msg": str(e)}

    def rune_guide(self):
        """Todas as árvores de runas com as descrições oficiais e explicações para iniciantes (cache de 1 patch)."""
        path = os.path.join(core.data_dir(), "runes_full.json")
        try:
            with open(path, encoding="utf-8") as f:
                disk = json.load(f)
        except (OSError, ValueError):
            disk = None
        if not disk or (self._dd_version and disk.get("v") != self._dd_version):
            try:
                trees = sources.http_get(f"{core.DDRAGON}/cdn/{self._dd_version}/data/pt_BR/runesReforged.json", timeout=20)
                disk = {"v": self._dd_version, "trees": trees}
                with open(path, "w", encoding="utf-8") as f:
                    json.dump(disk, f, ensure_ascii=False)
            except (urllib.error.URLError, OSError, ValueError) as e:
                if not disk:
                    return {"ok": False, "msg": f"Não consegui baixar as runas ({e})."}

        def clean(t):
            t = re.sub(r"<br\s*/?>", "\n", str(t or ""))
            return re.sub(r"\n{3,}", "\n\n", re.sub(r"<[^>]+>", "", t)).strip()
        out = []
        for t in disk["trees"]:
            info = runeguide.TREES.get(int(t["id"]), {})
            slots = []
            for i, slot in enumerate(t.get("slots") or []):
                runes = []
                for rn in slot.get("runes") or []:
                    ex = runeguide.explain(rn["id"]) if i == 0 else None
                    runes.append({"id": rn["id"], "name": rn["name"], "icon": rn["icon"], "short": clean(rn.get("shortDesc")),
                                  "long": clean(rn.get("longDesc"))[:1200], "guide": ex})
                slots.append(runes)
            out.append({"id": t["id"], "name": t["name"], "icon": t["icon"], "short": info.get("short", ""), "who": info.get("who", ""),
                        "examples": [self._champ_obj(n) for n in info.get("examples", []) if self._id(self._canon(n)) is not None], "slots": slots})
        return {"ok": True, "version": disk.get("v"), "trees": out, "how": runeguide.HOW,
                "shards": [{"title": a, "text": b} for a, b in runeguide.SHARDS],
                "general": curated.creators_for("")["general"]}

    # ---- vídeos do YouTube (API oficial com a chave da própria pessoa) -------
    def set_youtube_key(self, key):
        with self._lock:
            self._cfg["youtube_key"] = str(key or "").strip()[:80]
            self._save()
        return True

    def video_pick(self, query):
        """O vídeo mais assistido e mais bem avaliado para uma busca (YouTube Data API), guardado por 7 dias."""
        q = str(query or "").strip()[:150]
        key = self._cfg.get("youtube_key") or ""
        if not q:
            return {"ok": False}
        if not key:
            return {"ok": False, "needKey": True}
        path = os.path.join(core.data_dir(), "videos.json")
        with self._lock:
            try:
                with open(path, encoding="utf-8") as f:
                    cache = json.load(f)
            except (OSError, ValueError):
                cache = {}
        hit = cache.get(q)
        if hit and time.time() - hit.get("t", 0) < 7 * 86400:
            return {"ok": True, **hit}
        api_ = "https://www.googleapis.com/youtube/v3/"
        enc = urllib.parse.urlencode

        get = lambda url: sources.http_get(url, timeout=15)
        try:
            found = get(api_ + "search?" + enc({"part": "snippet", "type": "video", "maxResults": 15, "q": q, "key": key,
                                                 "order": "relevance", "safeSearch": "moderate", "videoEmbeddable": "true"}))
            ids = [it["id"]["videoId"] for it in found.get("items") or [] if (it.get("id") or {}).get("videoId")]
            if not ids:
                return {"ok": False, "msg": "Nenhum vídeo encontrado."}
            stats_ = get(api_ + "videos?" + enc({"part": "statistics,snippet", "id": ",".join(ids), "key": key}))
        except urllib.error.HTTPError as e:
            return {"ok": False, "msg": "A chave do YouTube foi recusada ou passou do limite do dia." if e.code in (400, 403) else f"Erro do YouTube ({e.code})."}
        except (urllib.error.URLError, OSError, ValueError) as e:
            return {"ok": False, "msg": f"Não consegui falar com o YouTube ({e})."}
        best, best_score = None, -1
        for v in stats_.get("items") or []:
            st = v.get("statistics") or {}
            views, likes = int(st.get("viewCount") or 0), int(st.get("likeCount") or 0)
            ratio = likes / views if views else 0
            # muitas visualizações, mas penaliza vídeos com poucas curtidas para o tamanho (a média boa fica perto de 3%)
            score = views * min(1.0, ratio / 0.03) if views else 0
            if score > best_score:
                best_score = score
                best = {"id": v["id"], "title": (v.get("snippet") or {}).get("title") or "", "channel": (v.get("snippet") or {}).get("channelTitle") or "",
                        "views": views, "likes": likes, "url": f"https://www.youtube.com/watch?v={v['id']}"}
        if not best:
            return {"ok": False, "msg": "Nenhum vídeo encontrado."}
        best["t"] = time.time()
        with self._lock:
            cache[q] = best
            try:
                with open(path, "w", encoding="utf-8") as f:
                    json.dump(cache, f, ensure_ascii=False)
            except OSError:
                pass
        return {"ok": True, **best}

    def champion_index(self):
        """Todos os campeões com a região deles, para a aba Campeões."""
        champs = sorted(({**self._champ_obj(c["name"]), "region": lore.REGION_OF.get(c["name"]) or "",
                          "species": (loredata.CHAMPS.get(c["name"]) or ("", ""))[0], "tags": c.get("tags") or []} for c in self._champs.values()),
                        key=lambda c: c["name"])
        return {"ok": True, "champs": champs, "regions": [{"key": k, "name": v[0], "desc": v[1]} for k, v in lore.REGIONS.items()],
                "species": [{"key": k, "name": v[0], "desc": v[1]} for k, v in loredata.SPECIES.items()],
                "roles": [{"key": k, "name": v} for k, v in (("Assassin", "Assassino"), ("Fighter", "Lutador"), ("Mage", "Mago"),
                                                             ("Marksman", "Atirador"), ("Support", "Suporte"), ("Tank", "Tanque"))]}

    def champion_creators(self, name):
        cid = self._id(self._canon(name))
        nm = self._champs[cid]["name"] if cid is not None else str(name)
        return {"ok": True, "name": nm, **curated.creators_for(nm, self._roles(cid) if cid is not None else []), **curated.videos_for(nm), "auto": self._auto_videos(nm), "linked": curated.linked_pros(nm)}

    def _shared_videos(self):
        """Vídeos escolhidos automaticamente (publicados no site do projeto)."""
        if getattr(self, "_shv", None) is None:
            self._shv = sources.SharedData("videos")
        return ((self._shv.get() or {}).get("champs") or {})

    def _auto_videos(self, name):
        got = self._shared_videos().get(name) or {}
        return {k: {"id": v["id"], "title": v.get("title") or "", "channel": v.get("channel") or "", "views": v.get("views") or 0,
                    "url": f"https://www.youtube.com/watch?v={v['id']}"} for k, v in got.items() if v.get("id")}

    def pro_videos(self):
        """Todos os vídeos escolhidos de profissionais e monos, para a aba Vídeos."""
        rows = []
        for v in curated.all_pro_videos():
            if self._id(self._canon(v["champ"])) is not None:
                rows.append({**v, **{k: x for k, x in self._champ_obj(self._canon(v["champ"])).items() if k != "name"}})
            else:
                rows.append(v)
        return {"ok": True, "videos": rows}

    def champion_profile(self, name):
        """Perfil do campeão: título, história oficial, relações conhecidas e vídeos."""
        cid = self._id(self._canon(name))
        if cid is None:
            return {"ok": False, "msg": "Campeão não encontrado."}
        nm = self._champs[cid]["name"]
        det = self._champ_details().get(str(cid)) or self._champ_details().get(cid) or {}
        rel = [{**r, **self._champ_obj(r["name"])} for r in relations.of(nm) if self._id(self._canon(r["name"])) is not None]
        q = urllib.parse.quote
        videos = [{"label": f"Apresentação de {nm} (canal oficial)", "q": f"{nm} champion spotlight league of legends",
                   "url": f"https://www.youtube.com/results?search_query={q('League of Legends ' + nm + ' champion spotlight')}"},
                  {"label": f"Como jogar de {nm} (guia em português)", "q": f"como jogar de {nm} guia lol",
                   "url": f"https://www.youtube.com/results?search_query={q('como jogar de ' + nm + ' guia lol')}"}]
        lq = urllib.parse.quote
        yq = lambda q: {"q": q, "url": f"https://www.youtube.com/results?search_query={lq(q)}"}
        lore_links = [{"label": f"A história de {nm} explicada (português)", **yq(f"história {nm} lore league of legends")},
                      {"label": f"{nm} lore explained (inglês)", **yq(f"{nm} lore explained league of legends")},
                      {"label": f"Teorias e curiosidades sobre {nm}", **yq(f"{nm} teorias curiosidades lore league of legends")},
                      {"label": f"{nm} na wiki da comunidade (história, relações e aparições)", "url": f"https://wiki.leagueoflegends.com/en-us/{lq(nm.replace(' ', '_'))}"}]
        loc = self._localized_lore(cid)
        if loc:
            det = {**det, **loc}
        return {"ok": True, **self._champ_obj(nm), "title": det.get("title") or "", "tags": det.get("tags") or [], "creators": {**curated.creators_for(nm, self._roles(cid)), **curated.videos_for(nm), "auto": self._auto_videos(nm), "linked": curated.linked_pros(nm)},
                "region": lore.region_of(nm), "npcs": lore.npcs_of(nm), "loreLinks": lore_links, "bio": loredata.of(nm),
                "skins": det.get("skins") or [], "ddVer": self._dd_version,
                "hasYtKey": bool(self._cfg.get("youtube_key")),
                "sameRegion": [self._champ_obj(c["name"]) for c in sorted(self._champs.values(), key=lambda c: c["name"])
                               if c["name"] != nm and lore.REGION_OF.get(c["name"]) and lore.REGION_OF.get(c["name"]) == lore.REGION_OF.get(nm)][:24],
                "lore": det.get("lore") or det.get("blurb") or "", "loading": not det, "relations": rel, "videos": videos,
                "universe": f"https://universe.leagueoflegends.com/{self.LANGS.get(self._cfg.get('lang', 'pt'), 'pt_BR')}/champion/{(self._champs[cid].get('alias') or nm).lower()}/"}

    def _localized_lore(self, cid):
        """Título e história oficiais no idioma escolhido (Data Dragon), quando não é português."""
        code = self.LANGS.get(self._cfg.get("lang", "pt"))
        if not code or code == "pt_BR" or not self._dd_version:
            return None
        cache = self.__dict__.setdefault("_lore_loc", {})
        key = (code, cid)
        if key not in cache:
            alias = self._champs[cid].get("alias")
            try:
                d = sources.http_get(f"{core.DDRAGON}/cdn/{self._dd_version}/data/{code}/champion/{alias}.json")["data"][alias]
                cache[key] = {"title": d.get("title") or "", "lore": d.get("lore") or d.get("blurb") or ""}
            except (urllib.error.URLError, OSError, ValueError, KeyError):
                return None
        return cache[key]

    def champion_explain(self, name):
        """Explicação do campeão: função, habilidades, pontos fortes e fracos, como jogar contra e combos."""
        cid = self._id(self._canon(name))
        if cid is None:
            return {"ok": False, "msg": "Campeão não encontrado."}
        prof = (self._profiles() or {}).get(cid) or {}
        det = self._champ_details().get(str(cid)) or self._champ_details().get(cid) or {}
        if not prof and not det:
            return {"ok": False, "msg": "Os dados do campeão ainda estão sendo baixados. Tente de novo em instantes."}
        return {"ok": True, **profiles.explain(self._champs[cid]["name"], self._champs[cid].get("alias") or "", prof, det)}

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
                items = {"heavy": heavy, "count": e_ap if heavy == "AP" else e_ad, "of": len(enemy), "cls": cls,
                         "items": [{"id": i, "name": names.get(i, str(i))} for i in ids]}
        prof = self._profiles()
        teams = None
        if prof and (len(team) >= 2 or len([i for i in enemy_ids if i is not None]) >= 2):
            teams = {"mine": profiles.team_analysis([prof.get(i) for i in team]),
                     "enemy": profiles.team_analysis([prof.get(i) for i in enemy_ids if i is not None])}
        return {"warnings": warn, "suggest": suggest, "items": items, "teams": teams}

    # quem inicia lutas de forma confiável (complementa o perfil lido dos textos do jogo)
    ENGAGE_ALIASES = set("""Leona Nautilus Malphite Amumu Sejuani Zac Rell Alistar Rakan JarvanIV Vi Hecarim Ornn Sion
        Gragas Maokai MonkeyKing Diana Kennen Galio Lissandra Sett Gnar Shen Rammus Skarner Volibear Thresh Blitzcrank
        Kled Annie Seraphine Orianna Nocturne Wukong Poppy Ksante KSante Braum TahmKench Pyke Nunu Warwick XinZhao Rengar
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
            sim = self.similar_champs(cid, position, exclude=out_ids | ({cid} if True else set()),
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
            i = int(k)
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
        hit = cache.get(key)
        if hit is not None:
            return hit or None
        cache[key] = {}

        def run():
            try:
                rows = self._opgg.synergy_list(pid, ppos, pos)
                cache[key] = {r["id"]: (float(r["win_rate"] or 0), int(r["play"] or 0)) for r in rows if r.get("win_rate")}
            except Exception:
                cache[key] = {}
                core.log_error("sinergia do duo")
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
            last = self.patch_history()["patches"][0]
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
        games = sorted(self._opgg.my_games(self._riot_key()), key=lambda g: g.get("ts", ""), reverse=True)
        if not games:
            return None
        def when(g):
            try:
                return _dt.datetime.fromisoformat(str(g.get("ts", "")).replace("Z", "+00:00")).astimezone()
            except ValueError:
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
        wk = [g for g in games if g["champ"] == main and (when(g) or now) >= monday]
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
        taken = {self._id(n) for n in allies + banned}
        duo = ally_ids[:1]
        try:
            meta = self._opgg.arena_meta()
        except Exception:
            core.log_swallowed()
            meta = {"rows": [], "url": None, "patch": None}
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
            if cid in taken:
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
            "enemies": [], "allies": [self._champ_obj(n) for n in allies], "banned": [self._champ_obj(n) for n in banned],
            "notOwned": [], "lane": None, "hasStats": False, "bans": [], "phase": s.get("phase", ""),
            "myAction": s.get("my_action"), "source": "own", "statsLoading": False, "results": results[:8],
            "duo": self._champ_obj(allies[0]) if allies else None,
            "arenaMeta": arena_meta, "arenaUrl": meta.get("url"), "arenaPatch": meta.get("patch"),
            "arenaPicked": self._arena_picked(self._canon(s["my_champion"]), allies) if s.get("my_champion") else None,
        }

    def _watch_patch(self):
        """Confere a cada 3 h se saiu patch novo e recarrega campeões, itens, perfis e o histórico de patches."""
        while not self._stop.wait(3 * 3600):
            try:
                latest = sources.http_get(f"{core.DDRAGON}/api/versions.json", timeout=15)[0]
            except Exception:
                core.log_swallowed()
                continue
            if latest and latest != self._dd_version:
                old = self._dd_version
                self._load_ddragon()
                self._items_cache = None  # nomes dos itens do patch novo
                try:
                    self.patch_notes_index(refresh=True)
                except Exception:
                    core.log_swallowed()
                with self._lock:
                    self._new_patch = {"from": old, "to": self._dd_version, "t": time.time()}
                    self._stats_rev += 1
                    self._champs_rev += 1

    def _load_ddragon(self):
        try:
            version, champs = core.fetch_ddragon()
        except Exception:
            core.log_swallowed()
            return  # sem internet: fica com o que já está salvo
        with self._lock:
            self._dd_version = version
            for cid, c in champs.items():
                cur = self._champs.get(cid)
                if cur and cur.get("from_client"):
                    cur["alias"] = c["alias"]
                    cur["tags"], cur["info"] = c.get("tags", []), c.get("info", {})
                    cur.setdefault("other_names", []).append(c["name"])
                else:
                    self._champs[cid] = c
            self._reindex()
            self._champs_rev += 1
            core.save_ddragon_cache(version, {k: {"name": v["name"], "alias": v["alias"], "tags": v.get("tags", []),
                                                  "info": v.get("info", {})}
                                              for k, v in self._champs.items() if core.is_real_champion(k)})
        self._prewarm_art()
        if self._extras.get("version") != version or not self._extras.get("spells"):
            try:
                extras = core.fetch_ddragon_extras(version)
                self._extras = extras
                core.save_extras_cache(extras)
            except Exception:
                core.log_swallowed()

    def _pump(self):
        while not self._stop.is_set():
            try:
                kind, data = self._q.get(timeout=0.5)
            except queue.Empty:
                continue
            try:
                self._handle_event(kind, data)
            except Exception:
                core.log_error(f"evento {kind}")

    def _handle_event(self, kind, data):
        if True:
            with self._lock:
                if kind == "status":
                    level = "good" if data.startswith(("Conectado", "Seleção")) else \
                        "bad" if data.startswith("Sem") else "warn"
                    self._status = {"text": data, "level": level}
                elif kind == "champions":
                    # nomes no idioma do seu cliente têm prioridade
                    data = {k: v for k, v in data.items() if core.is_real_champion(k)}
                    for cid, name in data.items():
                        cur = self._champs.setdefault(cid, {"name": name, "alias": core.guess_alias(name)})
                        if cur["name"] != name:
                            cur.setdefault("other_names", []).append(cur["name"])
                            cur["name"] = name
                        cur["from_client"] = True
                    core.save_champion_cache(data)
                    self._reindex()
                    self._champs_rev += 1
                    self._sync_matches(delay=8)  # cliente conectado: lê as suas partidas e a maestria
                elif kind == "aliases":
                    for cid, alias in data.items():
                        if cid in self._champs and core.is_real_champion(cid):
                            self._champs[cid]["alias"] = alias
                    self._reindex()
                    self._champs_rev += 1
                elif kind == "session":
                    if data and not self._session:
                        self._prefetch(urgent_pos=data.get("position") or None)
                        self._last_game = None
                        threading.Thread(target=self._bring_front, daemon=True).start()
                    if not data and self._session:
                        self._close_draft()
                    self._session = data
                    if data and data.get("mode") == "arena" and data.get("my_champion"):
                        self._arena_last = {"champ": self._canon(data["my_champion"]),
                                            "allies": [self._canon(a) for a in data.get("allies", [])],
                                            "ts": time.time()}
                        if data.get("my_locked") and self._cfg.get("arena_auto_build", True) \
                                and self._arena_opened != self._arena_last["champ"]:
                            self._arena_opened = self._arena_last["champ"]
                            threading.Thread(target=self.open_arena_build, args=(self._arena_last["champ"],),
                                             daemon=True).start()
                    elif data and data.get("mode") != "arena":
                        self._arena_last = None
                elif kind == "phase":
                    if data == "ChampSelect" and self._phase != "ChampSelect" and self._cfg.get("focus_on_select", True):
                        self._bring_front()
                    self._phase = data
                elif kind == "dodge":
                    self._dodge_at = time.time()
                    self._dodge_requeue = data == "Matchmaking"
                elif kind == "ingame":
                    self._ingame = data
                    if data and data.get("mode") in ("aram", "mayhem") and data.get("champion_id"):
                        self._opgg.want_aram([data["champion_id"]])
                    if data and data.get("mode") == "arena" and data.get("champion"):
                        champ = self._canon(data["champion"])
                        self._arena_last = {"champ": champ, "allies": [self._canon(a) for a in data.get("allies", [])],
                                            "ts": time.time()}
                        if self._cfg.get("arena_auto_build", True) and self._arena_opened != champ:
                            self._arena_opened = champ
                            threading.Thread(target=self.open_arena_build, args=(champ,), daemon=True).start()
                elif kind == "game_start":
                    if data == "sr" and self._cfg.get("assist_auto", True):
                        threading.Thread(target=self._assist_on_start, daemon=True).start()
                    if data == "tft":
                        self._tft_in_game = True
                        self._tft_owned = set()
                        threading.Thread(target=self._on_tft_start, daemon=True).start()
                elif kind == "game_stop":
                    self._arena_last, self._arena_opened, self._ingame = None, None, None
                    if self._tft_in_game:
                        self._tft_in_game = False
                        self._shop.stop()
                elif kind == "game_end":
                    self._game_ended(data)
                    self._stats_rev += 1
                elif kind == "stats_progress":
                    done, total, text = data
                    self._stats_state.update(progress=done / max(1, total), msg=text)
                    self._stats_rev += 1
                elif kind in ("stats_done", "stats_error"):
                    self._stats_state.update(busy=False, msg=data,
                                            error=data if kind == "stats_error" else None,
                                            progress=1.0 if kind == "stats_done" else self._stats_state["progress"])
                    self._stats_state["event_id"] += 1
                    self._stats_rev += 1

    def _save(self):
        core.save_config(self._cfg)
        self._cfg_rev += 1

    def _stats_summary(self):
        if self._summary_rev != self._stats_rev:
            self._summary = self._db.summary()
            self._summary_rev = self._stats_rev
        return self._summary

    def _arena_picked(self, champ, allies):
        return {**self._champ_obj(champ),
                "duo": self._champ_obj(allies[0]) if allies else None,
                "auto": bool(self._cfg.get("arena_auto_build", True))}

    def open_arena_build(self, champ):
        """Mostra os aprimoramentos e itens prismáticos do campeão na tela de Arena do programa."""
        n = (getattr(self, "_arena_focus", None) or {}).get("n", 0) + 1
        self._arena_focus = {"champ": self._canon(champ), "n": n}
        self._bring_front()
        return True

    def _bring_front(self):
        """Mostra a janela se ela estiver minimizada. Não mexe no tamanho: janela maximizada continua maximizada."""
        win = self._window
        if win is None or getattr(self, "_win_state", "normal") != "minimized":
            return
        try:
            win.restore()
            self._win_state = getattr(self, "_win_before_min", "normal")
            if self._win_state == "maximized":
                win.maximize()
        except Exception:
            core.log_error("trazer a janela para frente")

    # ---- atalho global para mostrar/esconder a janela ---------------------------
    HK_MODS = {"CTRL": 0x2, "ALT": 0x1, "SHIFT": 0x4, "WIN": 0x8}

    @classmethod
    def _parse_hotkey(cls, text):
        parts = [p.strip().upper() for p in str(text or "").split("+") if p.strip()]
        mods, vk = 0, None
        for p in parts:
            if p in cls.HK_MODS:
                mods |= cls.HK_MODS[p]
            elif len(p) == 1 and p.isalnum():
                vk = ord(p)
            elif p.startswith("F") and p[1:].isdigit() and 1 <= int(p[1:]) <= 12:
                vk = 0x6F + int(p[1:])
            else:
                return None
        return (mods, vk) if vk and (mods or 0x70 <= vk <= 0x7B) else None

    def _start_hotkey(self):
        if sys.platform != "win32":
            return
        import ctypes
        from ctypes import wintypes
        old = getattr(self, "_hk_thread_id", None)
        if old:
            ctypes.windll.user32.PostThreadMessageW(old, 0x0012, 0, 0)  # WM_QUIT
            self._hk_thread_id = None
        text = self._cfg.get("hotkey", "Ctrl+Shift+L")
        parsed = self._parse_hotkey(text) if self._cfg.get("hotkey_on", True) else None
        self._hk_error = None
        if not parsed:
            return

        def loop():
            u32 = ctypes.windll.user32
            self._hk_thread_id = ctypes.windll.kernel32.GetCurrentThreadId()
            if not u32.RegisterHotKey(None, 1, parsed[0] | 0x4000, parsed[1]):  # MOD_NOREPEAT
                self._hk_error = f"O atalho {text} já está sendo usado por outro programa."
                self._hk_thread_id = None
                return
            msg = wintypes.MSG()
            while u32.GetMessageW(ctypes.byref(msg), None, 0, 0) > 0:
                if msg.message == 0x0312:  # WM_HOTKEY
                    self._toggle_window()
            u32.UnregisterHotKey(None, 1)

        threading.Thread(target=loop, daemon=True).start()

    def _toggle_window(self):
        import ctypes
        win = self._window
        if win is None:
            return
        u32 = ctypes.windll.user32
        hwnd = u32.FindWindowW(None, core.APP_NAME)
        try:
            if getattr(self, "_win_state", "normal") != "minimized" and hwnd and u32.GetForegroundWindow() == hwnd:
                win.minimize()
                return
            if getattr(self, "_win_state", "normal") == "minimized":
                self._bring_front()
            if hwnd:
                u32.ShowWindow(hwnd, 5)
                u32.SetForegroundWindow(hwnd)
        except Exception:
            core.log_error("atalho da janela")

    def set_hotkey(self, text, on=True):
        if on and not self._parse_hotkey(text):
            return {"ok": False, "msg": "Use uma combinação como Ctrl+Shift+L (com Ctrl, Alt ou Shift e uma letra, número ou F1–F12)."}
        with self._lock:
            self._cfg["hotkey"] = text
            self._cfg["hotkey_on"] = bool(on)
            self._save()
        self._start_hotkey()
        time.sleep(0.3)
        return {"ok": not self._hk_error, "msg": self._hk_error or ""}

    def _safe(self, fn):
        try:
            return fn()
        except Exception:
            core.log_error("cálculo da seleção")
            return None

    def set_look(self, opts):
        """Tema de cores, arte de fundo e volume dos sons."""
        with self._lock:
            if "theme" in opts:
                self._cfg["theme"] = opts["theme"] if opts["theme"] in ("padrao", "arcane", "shadow", "noxus", "freljord", "piltover", "ionia", "neon", "skin") else "padrao"
            if "bg" in opts:
                self._cfg["bg_champ"] = self._canon(opts["bg"]) if opts["bg"] else ""
                self._cfg["bg_skin"] = 0
                self._cfg["bg_skin_name"] = ""
            if "skin" in opts:
                try:
                    self._cfg["bg_skin"] = max(0, int(opts["skin"]))
                except (TypeError, ValueError):
                    self._cfg["bg_skin"] = 0
                self._cfg["bg_skin_name"] = str(opts.get("skinName") or "")[:80] if self._cfg["bg_skin"] else ""
            if "volume" in opts:
                self._cfg["sound_vol"] = max(0, min(100, int(opts["volume"])))
            self._save()
        if self._cfg.get("theme") == "skin" and ({"theme", "bg", "skin"} & set(opts)):
            threading.Thread(target=self._refresh_palette, daemon=True).start()
        return True

    def _refresh_palette(self):
        pal = self.skin_palette()
        if pal is None and not self._cfg.get("bg_champ"):
            with self._lock:
                self._cfg["skin_palette"] = None

    # ---- idioma da interface ------------------------------------------------
    LANGS = {"pt": "pt_BR", "en": "en_US", "es": "es_ES"}

    def set_lang(self, lang):
        with self._lock:
            self._cfg["lang"] = lang if lang in self.LANGS else "pt"
            self._save()
        return True

    def i18n_names(self, lang):
        """Nomes oficiais de campeões, itens, runas e feitiços: {nome em português: nome no idioma}.
        Os dados do programa continuam em português; a tela troca os nomes por estes."""
        code = self.LANGS.get(lang)
        if not code or lang == "pt" or not self._dd_version:
            return {}
        path = os.path.join(core.data_dir(), f"i18n_names_{lang}.json")
        try:
            with open(path, encoding="utf-8") as f:
                disk = json.load(f)
            if disk.get("v") == self._dd_version:
                return disk["names"]
        except (OSError, ValueError, KeyError):
            pass
        base = f"{core.DDRAGON}/cdn/{self._dd_version}/data"
        names = {}
        try:
            for file, pick in (("champion.json", lambda d: {k: v["name"] for k, v in d["data"].items()}),
                               ("item.json", lambda d: {k: v["name"] for k, v in d["data"].items()}),
                               ("summoner.json", lambda d: {k: v["name"] for k, v in d["data"].items()})):
                a, b = pick(sources.http_get(f"{base}/pt_BR/{file}")), pick(sources.http_get(f"{base}/{code}/{file}"))
                names.update({a[k]: b[k] for k in a if k in b and a[k] != b[k]})
            flat = lambda trees: {str(t["id"]): t["name"] for t in trees} | {str(r["id"]): r["name"] for t in trees
                                                                           for sl in t["slots"] for r in sl["runes"]}
            a, b = flat(sources.http_get(f"{base}/pt_BR/runesReforged.json")), flat(sources.http_get(f"{base}/{code}/runesReforged.json"))
            names.update({a[k]: b[k] for k in a if k in b and a[k] != b[k]})
            core._write_json(path, {"v": self._dd_version, "names": names})
        except (urllib.error.URLError, OSError, ValueError, KeyError):
            core.log_error("i18n_names")
        return names

    def set_fx(self, level):
        with self._lock:
            self._cfg["fx"] = "lite" if level == "lite" else "full"
            self._save()
        return True

    def set_arena_auto(self, enabled):
        with self._lock:
            self._cfg["arena_auto_build"] = bool(enabled)
            self._save()
        return True

    def _compute_ingame(self):
        """Tela do meio da partida de ARAM / ARAM: Caos: seu campeão com a build de ARAM."""
        g = self._ingame
        champ = self._canon(g["champion"])
        cid = g["champion_id"]
        entry = self._opgg.aram_entry(cid)
        if entry is None or not entry.get("t") or time.time() - entry["t"] > 6 * 3600 or \
                (not entry.get("missing") and "options" not in entry):  # guardado por versão antiga: busca de novo
            self._opgg.want_aram([cid])
        build = None
        if entry and not entry.get("missing"):
            build = self._decorate({k: entry.get(k) for k in ("rune_page", "spells", "core", "starter", "boots", "options", "skills")})
            build.update({"win_rate": entry.get("win_rate"), "play": entry.get("play"), "tier": entry.get("tier")})
        mode = g["mode"]
        return {"mode": mode, "modeLabel": self.MODE_LABEL[mode], "position": "", "posLabel": self.MODE_LABEL[mode],
                "posHasPool": True, "enemies": [], "allies": [self._champ_obj(self._canon(a)) for a in g.get("allies", [])],
                "banned": [], "notOwned": [], "lane": None, "hasStats": True, "bans": [], "phase": "GAME",
                "myAction": None, "source": "opgg", "statsLoading": entry is None, "results": [], "inGame": True,
                "ingameChamp": {**self._champ_obj(champ), "build": build, "missing": bool(entry and entry.get("missing"))}}

    def _compute_live(self):
        s = self._session
        if not s and self._ingame and self._ingame.get("mode") in ("aram", "mayhem") and self._ingame.get("champion"):
            return self._compute_ingame()
        if not s and self._ingame and self._ingame.get("mode") == "sr" and self._ingame.get("champion"):
            g = self._ingame
            pos = g.get("position") or (self._roles(g["champion_id"]) or [""])[0]
            return {"mode": "sr", "inGame": True, "queueKind": g.get("queue"),
                    "ingameSR": {**self._champ_obj(self._canon(g["champion"])), "pos": pos, "queue": g.get("queue")},
                    "results": [], "enemies": [], "allies": [], "banned": [], "position": pos}
        if not s and self._arena_last and time.time() - self._arena_last["ts"] < 90 * 60:
            a = self._arena_last
            return {"mode": "arena", "modeLabel": "Arena", "position": "", "posLabel": "Arena", "posHasPool": True,
                    "enemies": [], "allies": [self._champ_obj(n) for n in a["allies"]], "banned": [], "notOwned": [],
                    "lane": None, "hasStats": False, "bans": [], "phase": "GAME", "myAction": None, "source": "own",
                    "statsLoading": False, "results": [], "duo": self._champ_obj(a["allies"][0]) if a["allies"] else None,
                    "arenaPicked": self._arena_picked(a["champ"], a["allies"]), "arenaMeta": [], "inGame": True}
        if not s:
            return None
        source = self._source()
        summary = self._stats_summary()
        has_stats = source == "opgg" or summary["total"] > 0 or summary["mine"] > 0

        # tudo convertido para o mesmo nome (o do seu cliente), comparando por id
        cfg = copy.deepcopy(self._cfg)
        for pos, champs in cfg["pool"].items():
            for c in champs:
                c["champ"] = self._canon(c["champ"])
        cfg["matchups"] = {self._canon(me): {self._canon(e): v for e, v in t.items()}
                           for me, t in cfg["matchups"].items()}
        enemies = [self._canon(n) for n in s["enemies"]]
        allies = [self._canon(n) for n in s["allies"]]
        for tp in s.get("team_picks") or []:  # o que os aliados marcaram também entra (combina com o seu duo)
            n = self._canon(tp.get("champ") or "")
            if n and not tp.get("me") and core.norm(n) not in {core.norm(a) for a in allies}:
                allies.append(n)
        banned = [self._canon(n) for n in s["banned"]]
        position = s["position"]

        unavailable = {core.norm(n) for n in enemies + allies + banned}
        not_owned = []
        if s.get("owned"):
            owned = {self._id(n) for n in s["owned"]}
            for c in core.pool_champs(cfg, position):
                if self._id(c["champ"]) not in owned:
                    unavailable.add(core.norm(c["champ"]))
                    not_owned.append(c["champ"])

        names = {**self._db.champ_names(), **{i: c["name"] for i, c in self._champs.items()}}
        ally_ids = [i for i in (self._id(n) for n in allies) if i is not None]
        excluded_ids = {i for i in (self._id(n) for n in allies + banned) if i is not None}
        mode = s.get("mode") or "sr"
        if mode in ("aram", "mayhem"):
            return self._compute_aram(s, cfg, mode, allies, ally_ids, names)
        if mode == "arena":
            return self._compute_arena(s, cfg, allies, ally_ids, banned)
        stats_fn = None
        if source == "opgg":
            if position not in self._cfg["pool"] or not self._cfg["pool"].get(position):
                self._opgg.want({position: [self._id(c["champ"]) for c in core.pool_champs(cfg, position)]},
                                self._cfg.get("riot_id", ""), self._cfg.get("region", "br1"))

            def stats_fn(champ, pos, enemy_names):
                cid = self._id(champ)
                if cid is None:
                    return 0.0, [], {}
                eids = [self._id(e) for e in enemy_names if self._id(e) is not None]
                pts, why, _g, parts = self._opgg.evaluate(cid, pos, eids, names, self._riot_key(),
                                                          ally_ids=ally_ids, excluded=excluded_ids)
                cp, cwhy = self._comp_effect(cid, ally_ids)
                if cp:
                    parts["comp"] = cp
                    pts += cp
                    why = why + cwhy
                return pts, why, parts
        elif has_stats:
            def stats_fn(champ, pos, enemy_names):
                cid = self._id(champ)
                if cid is None:
                    return 0.0, [], {}
                eids = [self._id(e) for e in enemy_names if self._id(e) is not None]
                pts, why, _g, parts = stats.evaluate(self._db, cid, pos, eids, names)
                return pts, why, parts

        results = core.recommend(cfg, position, enemies, unavailable, stats_fn)
        lane_id = results[0][4].get("lane_id") if results else None
        if lane_id is None and position in opgg.POS_OPGG:
            # sem lista nessa rota: acha o inimigo que mais joga na sua rota
            for n in enemies:
                i = self._id(n)
                if i is not None and self._roles(i)[:1] == [position]:
                    lane_id = i
                    break
        lane_counters = None
        if source == "opgg" and lane_id is not None and position in opgg.POS_OPGG:
            pool_ids = {self._id(c["champ"]) for c in core.pool_champs(cfg, position)}
            taken = {i for i in (self._id(x) for x in enemies + allies + banned) if i is not None}
            rows, loading = self._opgg.lane_counters(lane_id, position, exclude=taken)
            owned_ids = {self._id(n) for n in s.get("owned") or []} - {None}
            lane_counters = {"vs": self._champ_obj(self._canon(names.get(lane_id) or self._champs.get(lane_id, {}).get("name", ""))),
                             "loading": loading,
                             "list": [{**self._champ_obj(self._canon(names.get(c) or self._champs.get(c, {}).get("name", str(c)))),
                                       "wr": round(wr * 100, 1), "games": games, "inPool": c in pool_ids,
                                       "owned": c in owned_ids if owned_ids else True}
                                      for c, wr, games in rows]}
        bans, bans_for = [], []
        team_picks = [tp for tp in (s.get("team_picks") or []) if self._id(tp.get("champ") or "") is not None]
        if source == "opgg" and (position in opgg.POS_OPGG or team_picks):
            taken = {i for i in (self._id(n) for n in enemies + allies + banned) if i is not None}
            merged = {}  # inimigo -> {"t": ameaça, "vs": [(campeão do seu time, taxa)]}

            def add(pool, pos, weight):
                for e, threat, det in self._opgg.ban_suggestions(pool, pos, taken | {i for i, _ in pool}, names, limit=8):
                    m = merged.setdefault(e, {"t": 0.0, "vs": []})
                    m["t"] += threat * weight
                    m["vs"] += det[:2]
            # picks marcados ou travados pelo seu time: banir quem mais atrapalha essas escolhas
            my_pick = next((tp for tp in team_picks if tp.get("me")), None)
            duo_pos = self.DUO_OF.get(position)
            for tp in team_picks:
                pos = core.POS_ALIASES.get(tp.get("position"), tp.get("position"))
                if pos not in opgg.POS_OPGG:
                    pos = (self._roles(self._id(tp["champ"])) or [""])[0]
                if pos not in opgg.POS_OPGG:
                    continue
                cid = self._id(tp["champ"])
                self._opgg.want({pos: [cid]}, urgent=True)
                taken.discard(cid)
                w = 1.4 if tp.get("me") else 1.15 if pos == duo_pos else 0.8
                add([(cid, 5.0 if tp.get("me") else 4.0)], pos, w)
                bans_for.append({"name": self._canon(tp["champ"]), "me": bool(tp.get("me")), "pos": pos,
                                 "posLabel": core.POS_LABEL.get(pos, pos)})
            # sem pick seu marcado: também pesa a sua lista da posição
            if my_pick is None and position in opgg.POS_OPGG:
                pool_ids = [(self._id(c["champ"]), float(c.get("comfort", 3))) for c in core.pool_champs(cfg, position)]
                pool_ids = [(i, cmf) for i, cmf in pool_ids if i is not None]
                if pool_ids:
                    add(pool_ids, position, 1.0)
            # seu histórico: contra quem você mais perde nessa rota
            personal = {}
            if position in opgg.POS_OPGG:
                for g in self._opgg.my_games(self._riot_key()):
                    if g.get("pos") == position and g.get("opp") is not None and g["opp"] not in taken:
                        r = personal.setdefault(g["opp"], [0, 0])
                        r[0] += 1
                        r[1] += 0 if g.get("win") else 1
            for e, m in merged.items():
                ename = self._canon(names.get(e, str(e)))
                pg, pl = personal.pop(e, [0, 0])
                seen, vs = set(), []
                for c, wr in sorted(m["vs"], key=lambda r: r[1]):
                    if c not in seen:
                        seen.add(c)
                        vs.append((c, wr))
                bans.append({**self._champ_obj(ename), "threat": round(m["t"] + (pl * 2.5 if pg >= 2 else 0), 1),
                             "reason": ", ".join(f"{self._canon(names.get(c, str(c)))} {wr * 100:.0f}%" for c, wr in vs[:3]),
                             "personal": f"você perdeu {pl} de {pg} contra ele" if pg >= 2 and pl else ""})
            for e, (pg, pl) in personal.items():
                if pg >= 2 and pl / pg >= 0.6:
                    ename = self._canon(names.get(e, self._champs.get(e, {}).get("name", str(e))))
                    bans.append({**self._champ_obj(ename), "threat": round(pl * 2.5, 1), "reason": "",
                                 "personal": f"você perdeu {pl} de {pg} contra ele"})
            bans = sorted(bans, key=lambda b: -b["threat"])[:3]
        return {
            "position": position,
            "posLabel": core.POS_LABEL.get(position, "Posição não definida"),
            "posHasPool": bool(cfg["pool"].get(position)),
            "enemies": [self._champ_obj(n) for n in enemies],
            "allies": [self._champ_obj(n) for n in allies],
            "teamPicks": [{**self._champ_obj(self._canon(tp["champ"])), "position": tp.get("position") or "", "me": bool(tp.get("me")),
                           "locked": bool(tp.get("locked"))} for tp in (s.get("team_picks") or []) if tp.get("champ") and self._id(tp.get("champ")) is not None],
            "banned": [self._champ_obj(n) for n in banned],
            "notOwned": [self._champ_obj(n) for n in not_owned],
            "lane": names.get(lane_id) and self._canon(names[lane_id]),
            "laneCounters": lane_counters,
            "comp": self._comp_report(self._id(s.get("my_champion") or "") if s.get("my_champion") else None,
                                      [self._id(a) for a in allies], [self._id(e) for e in enemies], position, cfg,
                                      {i for i in (self._id(n) for n in enemies + allies + banned) if i is not None}),
            "lost": self._safe(lambda: self._lost_picks(cfg, position, enemies, allies, banned, s)),
            "compPick": self._safe(lambda: self._comp_pick(
                position, [self._id(e) for e in enemies], [self._id(a) for a in allies],
                {i for i in (self._id(n) for n in enemies + allies + banned) if i is not None},
                ({self._id(n) for n in s["owned"]} - {None}) if s.get("owned") else set(), cfg,
                duo=self._duo_partner(s, position), ranked=[(c, sc) for sc, c, _cm, _r, _p in results])),
            "queueKind": s.get("queue"),
            "duo": next(({"partner": self._champ_obj(self._canon(n)), "pos": core.POS_ALIASES.get(p, p)}
                         for n, p in (s.get("ally_positions") or {}).items()
                         if core.POS_ALIASES.get(p, p) == self.DUO_OF.get(position)), None),
            "myChampion": ({**self._champ_obj(self._canon(s["my_champion"])), "locked": bool(s.get("my_locked"))}
                           if s.get("my_champion") else None),
            "hasStats": has_stats,
            "bans": bans,
            "bansFor": bans_for,
            "phase": s.get("phase", ""),
            "myAction": s.get("my_action"),
            "source": source,
            "statsLoading": source == "opgg" and self._opgg.status()["loading"],
            "results": [{
                "champ": champ, "alias": self._alias(champ), "score": round(score, 2),
                "comfort": comfort, "reasons": reasons,
                "parts": {k: round(v, 2) for k, v in parts.items() if k != "lane_id"},
            } for score, champ, comfort, reasons, parts in results],
        }

    # ------------------------------------------------- métodos para o JS
    def get_state(self):
        with self._lock:
            key = (json.dumps(self._session, sort_keys=True), self._cfg_rev, self._stats_rev, self._champs_rev,
                   json.dumps(self._arena_last, sort_keys=True), json.dumps(self._ingame, sort_keys=True))
            if key != self._memo_key:
                try:
                    self._memo = self._compute_live()
                    if self._session:
                        self._track_draft(self._memo)
                except Exception as e:  # nunca derruba a interface
                    core.log_error("cálculo da tela")
                    self._memo = None
                    self._status = {"text": f"Erro ao calcular: {e}", "level": "bad"}
                self._memo_key = key
            summary = self._stats_summary()
            return {
                "arenaFocus": getattr(self, "_arena_focus", None),
                "version": core.APP_VERSION,
                "update": self._update,
                "imgBase": self._images.base,
                "status": ({**self._status, "text": f"Partida em andamento ({self.MODE_LABEL.get(self._ingame.get('mode'), '')})."}
                           if self._ingame else self._status),
                "champsRev": self._champs_rev,
                "live": self._memo,
                "pool": self._cfg["pool"],
                "matchups": self._cfg["matchups"],
                "compact": bool(self._cfg.get("compact", False)),
                "fx": self._cfg.get("fx", "full"),
                "lang": self._cfg.get("lang", "pt"),
                "startView": self._cfg.get("start_view", "live"),
                "look": {"theme": self._cfg.get("theme", "padrao"), "bg": self._cfg.get("bg_champ", ""),
                         "bgAlias": self._alias(self._cfg.get("bg_champ")) if self._cfg.get("bg_champ") else "",
                         "bgSkin": int(self._cfg.get("bg_skin", 0) or 0),
                         "bgSkinName": self._cfg.get("bg_skin_name", ""),
                         "palette": {k: v for k, v in (self._cfg.get("skin_palette") or {}).items() if k.startswith("--")}
                         if self._cfg.get("theme") == "skin" else None,
                         "volume": int(self._cfg.get("sound_vol", 40))},
                "dodge": {"at": self._dodge_at, "requeue": self._dodge_requeue},
                "me": self._me_summary_cached(),
                "patchMine": self._patch_mine(),
                "tftDeck": self._cfg.get("tft_deck"),
                "tftInGame": self._tft_in_game,
                "settings": {
                    "weights": self._cfg.get("weights", {}),
                    "install_dir": self._cfg.get("install_dir", ""),
                    "always_on_top": bool(self._cfg.get("always_on_top", True)),
                    "assist_auto": bool(self._cfg.get("assist_auto", True)),
                },
                "account": {k: self._cfg.get(k) for k in ("api_key", "region", "riot_id", "sample", "collect_target")},
                "stats": {**summary, **self._stats_state},
                "source": self._source(),
                "autoPool": bool(self._cfg.get("auto_pool", True)),
                "newPatch": getattr(self, "_new_patch", None),
                "reportReady": getattr(self, "_report_ready", None),
                "countNormals": bool(self._cfg.get("count_normals", True)),
                "hiddenCount": len(self._cfg.get("hidden_auto", [])),
                "opgg": self._opgg.status(),
                "regions": [r.upper() for r in stats.REGIONS],
                "lastGame": self._last_game and self._history_row(self._last_game),
                "samples": list(stats.SAMPLES),
            }

    def _roles(self, cid):
        """Rotas em que o campeão é jogado (OP.GG); sem dados, usa a classe oficial do campeão."""
        back = {v: k for k, v in opgg.POS_OPGG.items()}
        meta = (self._opgg.cache.get("meta") or {}).get("data", {}).get(str(cid)) or {}
        roles = [back[p] for p, rate in sorted(meta.items(), key=lambda kv: -kv[1]) if p in back and rate >= 0.08]
        if roles:
            return roles
        tags = (self._champs.get(cid) or {}).get("tags") or []
        guess = {"Marksman": "bottom", "Support": "utility", "Mage": "middle", "Assassin": "middle",
                 "Fighter": "top", "Tank": "top"}
        return list(dict.fromkeys(guess[t] for t in tags if t in guess))

    def get_champions(self):
        with self._lock:
            champs = [{"id": cid, "name": c["name"], "alias": c.get("alias") or core.guess_alias(c["name"]),
                       "roles": self._roles(cid)}
                      for cid, c in self._champs.items() if core.is_real_champion(cid)]
            return {"version": self._dd_version, "champions": sorted(champs, key=lambda c: core.norm(c["name"]))}

    def set_pool(self, pos, champ, comfort, adjusted=False):
        with self._lock:
            pos = core.POS_ALIASES.get(pos, pos)
            name = self._canon(champ)
            comfort = max(1, min(5, int(comfort)))
            pool = self._cfg["pool"].setdefault(pos, [])
            for c in pool:
                if core.norm(self._canon(c["champ"])) == core.norm(name):
                    c["champ"], c["comfort"], c["auto"] = name, comfort, False
                    if adjusted:
                        c["adjusted"] = True
                    break
            else:
                pool.append({"champ": name, "comfort": comfort, "auto": False, "adjusted": bool(adjusted)})
            self._apply_auto_pool()  # se você já jogou com ele, as estrelas vêm do seu histórico
            hid = f"{core.norm(name)}|{pos}"
            if hid in self._cfg.get("hidden_auto", []):
                self._cfg["hidden_auto"].remove(hid)
            self._save()
        self._prefetch(pos)
        return True

    def remove_pool(self, pos, champ):
        with self._lock:
            pos = core.POS_ALIASES.get(pos, pos)
            target = core.norm(self._canon(champ))
            removed = [c for c in self._cfg["pool"].get(pos, []) if core.norm(self._canon(c["champ"])) == target]
            self._cfg["pool"][pos] = [c for c in self._cfg["pool"].get(pos, [])
                                     if core.norm(self._canon(c["champ"])) != target]
            if self._riot_key():  # não volta sozinho na próxima atualização
                hidden = self._cfg.setdefault("hidden_auto", [])
                if f"{target}|{pos}" not in hidden and removed:
                    hidden.append(f"{target}|{pos}")
            self._save()
            return True

    def set_matchup(self, me, enemy, value):
        with self._lock:
            me, enemy = self._canon(me), self._canon(enemy)
            key, table = core.find_matchups(self._cfg, me)
            if key is None:
                key, table = me, {}
                self._cfg["matchups"][key] = table
            for existing in list(table):
                if core.norm(self._canon(existing)) == core.norm(enemy):
                    del table[existing]
            value = max(-3, min(3, int(value)))
            if value:
                table[enemy] = value
            self._save()
            return True

    def save_settings(self, settings):
        with self._lock:
            w = settings.get("weights") or {}
            self._cfg["weights"] = {"comfort": max(0.0, float(w.get("comfort", 1.0))),
                                   "matchup": max(0.0, float(w.get("matchup", 1.0)))}
            self._cfg["install_dir"] = str(settings.get("install_dir", "")).strip()
            self._cfg["always_on_top"] = bool(settings.get("always_on_top", True))
            self._save()
        if self._window is not None:
            try:
                self._window.on_top = self._cfg["always_on_top"]
            except Exception:
                core.log_swallowed()
        return True

    def save_account(self, account):
        with self._lock:
            self._cfg["api_key"] = str(account.get("api_key", "")).strip()
            region = str(account.get("region", "br1")).lower()
            old_region = str(self._cfg.get("region", "br1")).lower()
            self._cfg["region"] = region if region in stats.REGIONAL else "br1"
            new_id = re.sub(r"\s*#\s*", "#", str(account.get("riot_id", "")).strip())
            changed = new_id.lower() != str(self._cfg.get("riot_id", "")).lower() or \
                region != old_region
            if changed:
                self._cfg["hidden_auto"] = []
                self._opgg.reset_account()
                # tira os campeões automáticos da conta anterior (os que você ajustou ficam)
                for pos in list(self._cfg.get("pool", {})):
                    self._cfg["pool"][pos] = [e for e in self._cfg["pool"][pos] if not e.get("auto")]
            self._cfg["riot_id"] = new_id
            self._cfg["sample"] = account.get("sample") if account.get("sample") in stats.SAMPLES \
                else "Challenger + Grão-Mestre"
            try:
                self._cfg["collect_target"] = max(10, int(float(account.get("collect_target", 1000))))
            except (TypeError, ValueError):
                self._cfg["collect_target"] = 1000
            self._save()
        self._prefetch()
        return True

    def set_source(self, source):
        with self._lock:
            self._cfg["stats_source"] = "riot" if source == "riot" else "opgg"
            self._save()
        self._prefetch()
        return True

    def set_count_normals(self, enabled):
        """Contar (ou não) partidas normais em Seus campeões e na comparação com amigos."""
        with self._lock:
            self._cfg["count_normals"] = bool(enabled)
            self._save()
            self._apply_auto_pool()
            self._stats_rev += 1
        return True

    def set_auto_pool(self, enabled):
        with self._lock:
            self._cfg["auto_pool"] = bool(enabled)
            self._save()
            if enabled:
                self._apply_auto_pool()
        self._prefetch()
        return True

    def restore_hidden(self):
        with self._lock:
            self._cfg["hidden_auto"] = []
            self._save()
            self._apply_auto_pool()
        self._prefetch()
        return True

    def sync_account(self):
        """Baixa de novo o seu perfil e as suas partidas."""
        with self._lock:
            self._opgg.cache["profile"]["t"] = 0
            self._opgg.cache["games"]["t"] = 0
        self._prefetch()
        return True

    def champ_insights(self, champ, pos):
        with self._lock:
            cid = self._id(champ)
            if cid is None:
                return None
            pos = core.POS_ALIASES.get(pos, pos)
            data = self._opgg.insights(cid, pos, self._riot_key())
            obj = lambda e: self._champ_obj(self._champs.get(e, {}).get("name") or
                                            self._opgg.cache["champions"]["data"].get(str(e), {}).get("name") or str(e))
            conv = lambda rows: [{**obj(e), "games": g, "wins": w} for e, g, w in rows]
            return {"mine": conv(data["mine"]), "best": conv(data["best"]), "worst": conv(data["worst"]),
                    "base": data["base"]}

    def compare(self, champ_a, champ_b, pos):
        """Confronto entre dois campeões na mesma rota, com dados globais do OP.GG."""
        a, b = self._id(champ_a), self._id(champ_b)
        pos = core.POS_ALIASES.get(pos, pos)
        if a is None or b is None:
            return {"ok": False, "msg": "Escolha os dois campeões."}
        if a == b:
            return {"ok": False, "msg": "Escolha dois campeões diferentes."}
        try:
            r = self._opgg.compare(a, b, pos)
        except opgg.OPGGError as e:
            msg = str(e)
            if msg.startswith("no_data:"):
                who = self._canon(champ_a if msg.endswith(str(a)) else champ_b)
                msg = f"O OP.GG não tem partidas de {who} no {core.POS_LABEL.get(pos, pos)}."
            return {"ok": False, "msg": msg}
        except (urllib.error.URLError, OSError, ValueError) as e:
            return {"ok": False, "msg": f"Sem conexão com o OP.GG ({e.__class__.__name__})."}
        r = self._decorate(r)
        return {"ok": True, "a": {**self._champ_obj(champ_a), **r["a"]}, "b": {**self._champ_obj(champ_b), **r["b"]},
                "lane_adv": r["lane_adv"], "solo_adv": r["solo_adv"], "pos": pos,
                "posLabel": core.POS_LABEL.get(pos, pos)}

    def _decorate(self, obj):
        """Completa runas de atributo (shards) e feitiços com nomes para a página."""
        if isinstance(obj, dict):
            out = {}
            for k, v in obj.items():
                if k == "shards" and isinstance(v, list):
                    out[k] = [{"id": i, "name": self._extras["runes"].get(i, {}).get("name", str(i))} for i in v]
                elif k == "names" and isinstance(v, list) and any(isinstance(n, int) for n in v):
                    # feitiços que o OP.GG manda só com o número: usa o nome em português
                    out[k] = [self._extras["spells"].get(n, {}).get("name", str(n)) if isinstance(n, int) else n for n in v]
                else:
                    out[k] = self._decorate(v)
            return out
        if isinstance(obj, list):
            return [self._decorate(v) for v in obj]
        return obj

    def matchup_build(self, champ, opp, pos):
        """Runas, feitiços e itens recomendados de champ contra opp."""
        a, b = self._id(champ), self._id(opp)
        pos = core.POS_ALIASES.get(pos, pos)
        if a is None or b is None or a == b:
            return {"ok": False, "msg": "Confronto inválido."}
        try:
            side = self._opgg.matchup_detail(a, b, pos)
        except opgg.OPGGError as e:
            msg = str(e)
            if msg.startswith("no_data:"):
                msg = f"O OP.GG não tem dados desse confronto no {core.POS_LABEL.get(pos, pos)}."
            return {"ok": False, "msg": msg}
        except (urllib.error.URLError, OSError, ValueError) as e:
            return {"ok": False, "msg": f"Sem conexão com o OP.GG ({e.__class__.__name__})."}
        return {"ok": True, **self._decorate(side)}

    def champion_skins(self, champ):
        """Todas as skins do campeão (Data Dragon), sem os cromas, com o nome em português."""
        alias = self._alias(champ)
        if not alias:
            return {"ok": False, "msg": "Campeão desconhecido."}
        cache = getattr(self, "_skin_cache", None)
        if cache is None:
            cache = self._skin_cache = {}
        if alias not in cache:
            try:
                url = f"{core.DDRAGON}/cdn/{self._dd_version}/data/pt_BR/champion/{alias}.json"
                c = (sources.http_get(url, timeout=10).get("data") or {}).get(alias) or {}
            except (urllib.error.URLError, OSError, ValueError) as e:
                return {"ok": False, "msg": f"Não consegui buscar as skins ({e})."}
            # "parentSkin" marca as variações de cor de uma skin: elas não têm arte própria
            skins = [{"num": s.get("num", 0), "name": "Padrão" if s.get("num") == 0 else s.get("name")}
                     for s in c.get("skins") or [] if s.get("parentSkin") is None]

            def has_art(s):
                # algumas skins não têm arte no Data Dragon (ex.: 3 do Fiddlesticks); só fica quem tem
                if s["num"] == 0 or os.path.isfile(os.path.join(self._images.dir, "skinsplash", f"{alias}_{s['num']}.jpg")):
                    return True
                req = urllib.request.Request(f"{core.DDRAGON}/cdn/img/champion/splash/{alias}_{s['num']}.jpg", method="HEAD",
                                             headers={"User-Agent": f"LoLPickHelper/{core.APP_VERSION}"})
                try:
                    with urllib.request.urlopen(req, timeout=8) as r:
                        return r.status == 200
                except urllib.error.HTTPError:
                    return False
                except (urllib.error.URLError, OSError):
                    return True  # sem internet agora: não esconde
            from concurrent.futures import ThreadPoolExecutor
            with ThreadPoolExecutor(8) as ex:
                ok = list(ex.map(has_art, skins))
            cache[alias] = [s for s, k in zip(skins, ok) if k]
        return {"ok": True, "champ": self._canon(champ), "alias": alias, "skins": cache[alias],
                "current": int(self._cfg.get("bg_skin", 0) or 0) if self._canon(champ) == self._cfg.get("bg_champ") else None}

    def skin_palette(self, alias=None, num=None):
        """Cores fortes da arte da skin do fundo, prontas para virar o tema do programa."""
        alias = alias or self._alias(self._cfg.get("bg_champ")) if self._cfg.get("bg_champ") else alias
        if not alias:
            return None
        num = int(self._cfg.get("bg_skin", 0) or 0) if num is None else int(num)
        key = f"{alias}_{num}"
        cached = self._cfg.get("skin_palette") or {}
        if cached.get("key") == key and cached.get("v") == 2:
            return cached
        data = self._images.get("skinsplash", key)
        if not data:
            return None
        try:
            pal = palette_from_image(data)
        except Exception:
            core.log_swallowed()
            return None
        pal.update(key=key, v=2)
        with self._lock:
            self._cfg["skin_palette"] = pal
            self._save()
        return pal

    def _abilities(self, alias):
        """Nome e imagem da passiva e de Q, W, E, R (Data Dragon), guardados em disco."""
        cache = getattr(self, "_abil_cache", None)
        if cache is None:
            cache = self._abil_cache = {}
        if alias in cache:
            return cache[alias]
        path = os.path.join(core.data_dir(), "abilities.json")
        try:
            disk = json.load(open(path, encoding="utf-8"))
        except (OSError, ValueError):
            disk = {}
        key = f"{self._dd_version}:{alias}"
        if key in disk:
            cache[alias] = disk[key]
            return disk[key]
        out = {}
        try:
            url = f"{core.DDRAGON}/cdn/{self._dd_version}/data/pt_BR/champion/{alias}.json"
            c = (sources.http_get(url, timeout=10).get("data") or {}).get(alias) or {}
            for k, s in zip("QWER", c.get("spells") or []):
                out[k] = {"name": s.get("name"), "img": f"{core.DDRAGON}/cdn/{self._dd_version}/img/spell/{s['image']['full']}"}
            pas = c.get("passive") or {}
            if pas.get("image"):
                out["P"] = {"name": pas.get("name"), "img": f"{core.DDRAGON}/cdn/{self._dd_version}/img/passive/{pas['image']['full']}"}
            disk[key] = out
            try:
                json.dump(disk, open(path, "w", encoding="utf-8"))
            except OSError:
                pass
        except (urllib.error.URLError, OSError, ValueError, KeyError):
            pass
        cache[alias] = out
        return out

    def champion_page(self, champ, pos=None):
        """Página do campeão: melhores runas, feitiços, habilidades, itens e counters na rota."""
        cid = self._id(champ)
        if cid is None:
            return {"ok": False, "msg": "Campeão desconhecido."}
        pos = core.POS_ALIASES.get(pos, pos)
        tries = ([pos] if pos in opgg.POS_OPGG else []) + [r for r in self._roles(cid) if r != pos]
        tries += [p for p in opgg.POS_OPGG if p not in tries]
        last = "O OP.GG não tem dados desse campeão agora."
        for p in tries[:3]:
            try:
                d = self._opgg.champion_page(cid, p)
            except opgg.OPGGError as e:
                last = str(e)
                if last.startswith("no_data:"):
                    last = f"O OP.GG não tem dados de {self._champs[cid]['name']} nessa rota."
                    continue
                return {"ok": False, "msg": last}
            except (urllib.error.URLError, OSError, ValueError) as e:
                return {"ok": False, "msg": f"Sem conexão com o OP.GG ({e.__class__.__name__})."}
            name = lambda e: self._champs.get(e, {}).get("name") or self._opgg.cache["champions"]["data"].get(str(e), {}).get("name") or str(e)
            conv = lambda rows: [{**self._champ_obj(self._canon(name(c))), "wr": wr, "games": g} for c, wr, g in rows]
            d = self._decorate(d)
            d["strong"], d["weak"] = conv(d["strong"]), conv(d["weak"])
            d["positions"] = [{**x, "label": core.POS_LABEL.get(x["pos"], x["pos"])} for x in d["positions"] if x["role_rate"] >= 0.03]
            mine = next((e for e in self._cfg["pool"].get(p, []) if self._id(e["champ"]) == cid), None)
            d["abilities"] = self._abilities(self._champs[cid].get("alias") or core.guess_alias(self._champs[cid]["name"]))
            return {"ok": True, "champ": self._champ_obj(self._champs[cid]["name"]), "pos": p,
                    "posLabel": core.POS_LABEL.get(p, p), "mine": mine, **d}
        return {"ok": False, "msg": last}

    def playstyles(self, champ, pos):
        """Formas de jogar o campeão na rota (vários estilos de runas, feitiços e itens)."""
        cid = self._id(champ)
        pos = core.POS_ALIASES.get(pos, pos)
        if cid is None:
            return {"ok": False, "msg": "Campeão desconhecido."}
        try:
            r = self._opgg.playstyles(cid, pos)
        except opgg.OPGGError as e:
            msg = str(e)
            if msg.startswith("no_data:"):
                msg = f"O OP.GG não tem dados de {self._canon(champ)} no {core.POS_LABEL.get(pos, pos)}."
            return {"ok": False, "msg": msg}
        except (urllib.error.URLError, OSError, ValueError) as e:
            return {"ok": False, "msg": f"Sem conexão com o OP.GG ({e.__class__.__name__})."}
        names = lambda e: self._champs.get(e, {}).get("name") or str(e)
        return {"ok": True, **self._decorate(r), "opponents": [names(e) for e in r["opponents"]],
                "posLabel": core.POS_LABEL.get(pos, pos)}

    # ---- ações no cliente (sempre por clique seu) ---------------------------
    def _lcu(self):
        creds = core.find_credentials(self._cfg.get("install_dir", ""))
        return core.LCU(*creds) if creds else None

    def apply_runes(self, page, champ=""):
        """Cria ou atualiza a página de runas 'LoL Pick Helper' no cliente e a deixa selecionada."""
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
        try:
            pages = lcu.get("/lol-perks/v1/pages") or []
            editable = [p for p in pages if p.get("isDeletable", p.get("isEditable", True)) and not p.get("isTemporary")]
            own = next((p for p in editable if str(p.get("name", "")).startswith("LoL Pick Helper")), None)
            inv = lcu.get("/lol-perks/v1/inventory") or {}
            limit = inv.get("ownedPageCount")
            target = own
            if target is None and limit is not None and len(editable) >= limit:
                # sem espaço: usa a página selecionada (se for sua) ou a primeira que você pode editar
                current = next((p for p in editable if p.get("current")), None)
                target = current or (editable[0] if editable else None)
                if target is None:
                    return {"ok": False, "msg": "Você não tem página de runas editável. Crie uma no cliente e tente de novo."}
            if target is not None:
                try:
                    lcu.request("DELETE", f"/lol-perks/v1/pages/{target['id']}")
                except urllib.error.HTTPError:
                    pass
            try:
                created = lcu.request("POST", "/lol-perks/v1/pages", body) or {}
            except urllib.error.HTTPError as e:
                if e.code != 400 or target is not None or not editable:
                    raise
                # o cliente não informou o limite e não há espaço: troca a página selecionada
                victim = next((p for p in editable if p.get("current")), editable[0])
                lcu.request("DELETE", f"/lol-perks/v1/pages/{victim['id']}")
                created = lcu.request("POST", "/lol-perks/v1/pages", body) or {}
            if created.get("id") is not None:
                try:
                    lcu.request("PUT", "/lol-perks/v1/currentpage", created["id"])
                except urllib.error.HTTPError:
                    pass
        except urllib.error.HTTPError as e:
            detail = ""
            try:
                detail = json.loads(e.read().decode("utf-8")).get("message", "")
            except Exception:
                core.log_swallowed()
            if e.code == 400 and "max" in detail.lower():
                return {"ok": False, "msg": "Todas as suas páginas de runas estão ocupadas. Apague uma no cliente e tente de novo."}
            return {"ok": False, "msg": f"O cliente recusou a página de runas (erro {e.code}{': ' + detail if detail else ''})."}
        except (urllib.error.URLError, OSError, ValueError):
            return {"ok": False, "msg": "Não consegui falar com o cliente do LoL."}
        return {"ok": True, "msg": f"Runas aplicadas: {page['keystone'].get('name', '')} com {page['secondary'].get('name', '')}."}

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
            rows = [self._history_row(d) for d in reversed(self._drafts)][:60]
            done = [r for r in (self._history_row(d) for d in self._drafts) if r["result"] in ("win", "loss") and r["recommended"]]
            agg = lambda rs: {"games": len(rs), "wins": sum(1 for r in rs if r["result"] == "win")}
            return {"rows": rows, "followed": agg([r for r in done if r["followed"]]),
                    "other": agg([r for r in done if not r["followed"]])}

    def my_evolution(self, champ=None, pos=None, refresh=False):
        """Análise individual das suas partidas (lidas do cliente do LoL)."""
        games = self._mm.games()
        if refresh or (not games and not self._mm.busy) or time.time() - self._mm.data.get("t", 0) > 1800:
            self._sync_matches()
        name = lambda cid: (self._champs.get(cid) or {}).get("name") or str(cid)
        if champ:
            games = [g for g in games if name(g["champ"]) == champ]
        if pos:
            games = [g for g in games if g["pos"] == pos]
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
        items = [{**m, "time": m.get("time")} for m in a.get("moments") or [] if m.get("sev", 0) >= 1] +                 [{**n, "time": None} for n in a.get("notes") or []]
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

    # ---- tela do jogador ---------------------------------------------------
    def player_overview(self):
        """Resumo do jogador: forma recente, rotas, campeão favorito, favoritos, duos, bans, diário e missões."""
        games = self._mm.games()
        name = lambda cid: (self._champs.get(cid) or {}).get("name") or ""
        wr = lambda rows: round(sum(1 for g in rows if g["win"]) / len(rows) * 100) if rows else None
        roles = {}
        for g in games:
            roles.setdefault(g.get("pos") or "", []).append(g)
        role_rows = [{"pos": p, "label": core.POS_LABEL.get(p, "Outra"), "games": len(r), "wr": wr(r)}
                     for p, r in sorted(roles.items(), key=lambda kv: -len(kv[1])) if p]
        mine = self._my_champs()
        by_local = {}
        for g in games:
            by_local.setdefault(g["champ"], []).append(g)
        favs = []
        for r in mine:
            loc = by_local.get(r["id"], [])
            score = r["games"] * 0.5 + r["recent"] * 3 + len(loc) * 2 + (r.get("comfort") or 0) * 2
            favs.append((score, r, loc))
        favs.sort(key=lambda x: -x[0])

        def champ_card(r, loc):
            n = name(r["id"])
            if not n:
                return None
            pm = [diary.per_min(g) for g in loc]
            avg = (lambda k: round(sum(x[k] for x in pm) / len(pm), 1) if pm else None)
            return {**self._champ_obj(n), "games": r["games"], "wr": round(r["wins"] / r["games"] * 100) if r["games"] else None,
                    "recent": r["recent"], "mastery": r.get("mastery"), "comfort": r.get("comfort"),
                    "local": len(loc), "localWr": wr(loc), "kda": avg("kda"), "cs": avg("cs"),
                    "positions": [core.POS_LABEL.get(p, p) for p in r.get("positions") or []]}
        cards = [c for c in (champ_card(r, loc) for _s, r, loc in favs[:8]) if c]
        duos = {}
        for g in games:
            for m in g.get("mates") or []:
                if not m.get("puuid"):
                    continue
                d = duos.setdefault(m["puuid"], {"name": m.get("name") or "", "games": 0, "wins": 0, "champs": {}})
                d["games"] += 1
                d["wins"] += 1 if g["win"] else 0
                d["name"] = m.get("name") or d["name"]
        duo_rows = sorted(({"name": d["name"], "games": d["games"], "wr": round(d["wins"] / d["games"] * 100)}
                           for d in duos.values() if d["games"] >= 2), key=lambda x: (-x["games"], -x["wr"]))[:10]
        bans, with_bans = {}, 0
        for g in games:
            if g.get("bans"):
                with_bans += 1
                for b in set(g["bans"]):
                    bans[b] = bans.get(b, 0) + 1
        ban_rows = [{**self._champ_obj(name(b)), "n": n, "pct": round(n / with_bans * 100)}
                    for b, n in sorted(bans.items(), key=lambda kv: -kv[1])[:10] if name(b)]
        pm_all = [diary.per_min(g) for g in games[:20]]
        avg_all = {k: round(sum(x[k] for x in pm_all) / len(pm_all), 1) for k in ("kda", "cs", "vision", "kp", "deaths")} if pm_all else {}
        with self._diary.lock:
            entries = list(self._diary.data["entries"][:50])
            goal_keys = [g["key"] for g in self._diary.data["goals"]]
        return {"ok": True, "riotId": self._cfg.get("riot_id") or "", "region": self._cfg.get("region") or "",
                "games": len(games), "wr": wr(games), "form": [bool(g["win"]) for g in games[:20]],
                "avg": avg_all, "roles": role_rows, "favorite": cards[0] if cards else None, "favorites": cards[1:7],
                "duos": duo_rows, "bans": ban_rows, "bansGames": with_bans,
                "entries": entries, "goals": self._diary.goals_view(games), "goalKeys": goal_keys,
                "goalCatalog": [{"key": k, "label": v["label"]} for k, v in diary.GOALS.items()],
                "missions": self._diary.missions(games),
                "lastGames": [{"id": g["id"], "label": f"{name(g['champ'])} · {'Vitória' if g['win'] else 'Derrota'}"} for g in games[:10]]}

    def tft_history(self, refresh=False):
        """Suas partidas de TFT (histórico do cliente) e o resumo delas."""
        if (refresh or time.time() - self._tftm.data.get("t", 0) > 900) and not self._tftm.busy:
            lcu = self._lcu()
            region = self._cfg.get("region") or "br1"

            def run():
                puuid = None
                if lcu is None:  # sem cliente aberto: descobre o PUUID pelo Riot ID no OP.GG
                    try:
                        puuid = self._opgg.puuid_of(self._cfg.get("riot_id") or "", region)
                    except Exception:
                        core.log_swallowed()
                        puuid = None
                self._tftm.sync(lcu, puuid, opgg_fetch=lambda p: self._opgg.tft_recent(p, region))
                with self._lock:
                    self._stats_rev += 1
            threading.Thread(target=run, daemon=True).start()
            time.sleep(0.05)  # a thread já marca "lendo" antes de a tela receber a resposta
        return {"ok": True, "syncing": self._tftm.busy, "error": self._tftm.error,
                "hasClient": self._lcu() is not None, **tftmatches.report(self._tftm.games())}

    def meta_by_tier(self, position):
        """Meta da rota em faixas de elo diferentes (OP.GG), com quem melhora ou piora no elo alto."""
        try:
            r = self._opgg.meta_by_tier(position)
        except opgg.OPGGError as e:
            return {"ok": False, "msg": str(e)}
        if not r.get("ok"):
            return r
        name = lambda cid: (self._champs.get(cid) or {}).get("name")
        tiers = []
        for t in r["tiers"]:
            rows = sorted((x for x in t["rows"] if x["play"] >= 200 and name(x["id"])), key=lambda x: -x["wr"])
            tiers.append({"label": t["label"], "top": [{**self._champ_obj(name(x["id"])), "wr": round(x["wr"] * 100 if x["wr"] <= 1 else x["wr"], 1)}
                                                       for x in rows[:6]]})
        low, high = r["tiers"][0], r["tiers"][-1]
        lo = {x["id"]: x["wr"] for x in low["rows"] if x["play"] >= 200}
        hi = {x["id"]: x["wr"] for x in high["rows"] if x["play"] >= 200}
        scale = 100 if max(list(lo.values()) + [0]) <= 1 else 1
        diff = sorted(((hi[c] - lo[c]) * scale, c) for c in set(lo) & set(hi) if name(c))
        mk = lambda d, c: {**self._champ_obj(name(c)), "diff": round(d, 1), "low": round(lo[c] * scale, 1), "high": round(hi[c] * scale, 1)}
        return {"ok": True, "low": low["label"], "high": high["label"], "tiers": tiers,
                "rise": [mk(d, c) for d, c in reversed(diff[-5:]) if d > 0], "fall": [mk(d, c) for d, c in diff[:5] if d < 0]}

    def diary_add(self, text, gid=None):
        e = self._diary.add(text, gid)
        return {"ok": bool(e)}

    def diary_remove(self, eid):
        self._diary.remove(eid)
        return True

    def diary_goal(self, key, on):
        self._diary.set_goal(key, bool(on))
        return True

    def diary_target(self, key, target):
        try:
            self._diary.set_target(key, None if target in (None, "") else float(str(target).replace(",", ".")))
        except ValueError:
            return {"ok": False, "msg": "A meta precisa ser um número."}
        return {"ok": True}

    # ---- você contra a média do seu elo ----------------------------------------
    TIERS = ["IRON", "BRONZE", "SILVER", "GOLD", "PLATINUM", "EMERALD", "DIAMOND", "MASTER", "GRANDMASTER", "CHALLENGER"]
    TIER_LABEL = {"IRON": "Ferro", "BRONZE": "Bronze", "SILVER": "Prata", "GOLD": "Ouro", "PLATINUM": "Platina",
                  "EMERALD": "Esmeralda", "DIAMOND": "Diamante", "MASTER": "Mestre", "GRANDMASTER": "Grão-Mestre",
                  "CHALLENGER": "Desafiante"}
    # valores de referência aproximados de partidas ranqueadas, por elo (do Ferro ao Desafiante)
    ELO_REF = {"cs": [4.6, 5.1, 5.6, 6.0, 6.4, 6.7, 7.1, 7.5, 7.7, 8.0],
               "vision": [0.55, 0.62, 0.70, 0.78, 0.86, 0.93, 1.02, 1.12, 1.18, 1.25],
               "deaths": [7.2, 6.8, 6.4, 6.0, 5.7, 5.4, 5.1, 4.8, 4.6, 4.4],
               "kp": [45, 47, 49, 51, 53, 54, 56, 57, 58, 59]}

    def _my_tier(self):
        lcu = self._lcu()
        if lcu:
            try:
                st = lcu.get("/lol-ranked/v1/current-ranked-stats") or {}
                solo = (st.get("queueMap") or {}).get("RANKED_SOLO_5x5") or {}
                tier = solo.get("tier") or solo.get("previousSeasonEndTier")
                if tier in self.TIERS:
                    if self._cfg.get("last_tier") != tier:
                        with self._lock:
                            self._cfg["last_tier"] = tier
                            self._save()
                    return tier
            except Exception:
                core.log_error("elo do jogador")
        return self._cfg.get("last_tier")

    def elo_compare(self, tier=None):
        """Suas médias das últimas 20 partidas contra a referência do elo (o seu ou o escolhido)."""
        tier = tier if tier in self.TIERS else self._my_tier() or "SILVER"
        games = [g for g in self._mm.games()[:20]]
        if len(games) < 3:
            return {"ok": False, "msg": "Jogue pelo menos 3 partidas de Summoner's Rift com o programa aberto para comparar."}
        i = self.TIERS.index(tier)
        sup = sum(1 for g in games if g.get("pos") == "utility") > len(games) / 2
        pm = [diary.per_min(g) for g in games]
        avg = lambda k: sum(x[k] for x in pm) / len(pm)
        rows = []
        for key, label, unit, higher in (("cs", "Farm", "por min", True), ("vision", "Visão", "por min", True),
                                         ("deaths", "Mortes", "por partida", False), ("kp", "Participação em abates", "%", True)):
            if key == "cs" and sup:
                continue
            ref = self.ELO_REF[key][i] * (2.0 if key == "vision" and sup else 1)
            me = avg(key)
            diff = (me - ref) / ref if ref else 0
            better = diff > 0.05 if higher else diff < -0.05
            worse = diff < -0.05 if higher else diff > 0.05
            rows.append({"key": key, "label": label, "unit": unit, "me": round(me, 2), "ref": round(ref, 2),
                         "state": "good" if better else "bad" if worse else "same"})
        return {"ok": True, "tier": tier, "tierLabel": self.TIER_LABEL[tier], "games": len(games), "support": sup, "rows": rows,
                "tiers": [{"k": t, "label": self.TIER_LABEL[t]} for t in self.TIERS], "detected": tier == self._cfg.get("last_tier")}

    def report_seen(self, gid):
        self._report_seen = gid
        self._report_ready = None
        return True

    def game_patterns(self):
        """Padrões nas suas partidas: tipo de composição inimiga, duração, confrontos e campeões."""
        name = lambda cid: (self._champs.get(cid) or {}).get("name") or str(cid)
        return {"ok": True, **analysis.game_patterns(self._mm.games(), self._profiles(), name)}

    def loss_patterns(self):
        """O que se repete nas suas últimas derrotas. Busca as linhas do tempo em segundo plano."""
        st = getattr(self, "_lp", None)
        if st is None:
            st = self._lp = {"running": False, "done": 0, "total": 0, "result": None, "key": None}
        losses = [g for g in self._mm.games() if not g["win"]][:15]
        key = tuple(g["id"] for g in losses)
        if st["key"] != key and not st["running"]:
            st.update(running=True, done=0, total=len(losses), key=key)

            def run():
                try:
                    lcu = self._lcu()
                    out = []
                    for g in losses:
                        tl = self._mm.timeline(lcu, g["id"])
                        a = analysis.analyze(g, tl) if tl else None
                        if a:
                            out.append({**a, "win": False})
                        st["done"] += 1
                    st["result"] = analysis.loss_patterns(out)
                finally:
                    st["running"] = False
            threading.Thread(target=run, daemon=True).start()
        return {"ok": True, "running": st["running"], "done": st["done"], "total": st["total"],
                **(st["result"] or {"of": 0, "patterns": []})}

    def get_evolution(self, champ=None, pos=None):
        """Desempenho por semana (histórico do programa + últimas partidas do OP.GG)."""
        import datetime as _dt
        games = {}
        for d in self._drafts:
            if d.get("result") in ("win", "loss") and d.get("picked"):
                games[("d", d.get("ts"))] = {"ts": float(d.get("ts") or 0), "champ": self._canon(d["picked"]),
                                             "pos": d.get("position") or "", "win": d["result"] == "win"}
        for g in self._opgg.my_games(self._riot_key()):
            try:
                t = _dt.datetime.fromisoformat(str(g.get("ts", "")).replace("Z", "+00:00")).timestamp()
            except ValueError:
                continue
            name = self._champs.get(g["champ"], {}).get("name")
            if name and not any(abs(v["ts"] - t) < 1800 and v["champ"] == name for v in games.values()):
                games[("o", t)] = {"ts": t, "champ": name, "pos": g.get("pos") or "", "win": bool(g.get("win"))}
        rows = sorted(games.values(), key=lambda g: g["ts"])
        champs = sorted({g["champ"] for g in rows})
        if champ:
            rows = [g for g in rows if g["champ"] == champ]
        if pos:
            rows = [g for g in rows if g["pos"] == pos]
        weeks = {}
        for g in rows:
            d = _dt.date.fromtimestamp(g["ts"])
            monday = d - _dt.timedelta(days=d.weekday())
            wk = weeks.setdefault(monday.isoformat(), {"week": monday.strftime("%d/%m"), "games": 0, "wins": 0})
            wk["games"] += 1
            wk["wins"] += 1 if g["win"] else 0
        return {"weeks": [weeks[k] for k in sorted(weeks)][-12:], "champions": champs, "total": len(rows)}

    def friend_compare(self, riot_id, region=None):
        """Compara os seus campeões com os de outra pessoa (perfil público do OP.GG)."""
        riot_id = re.sub(r"\s*#\s*", "#", str(riot_id or "").strip())
        if "#" not in riot_id:
            return {"ok": False, "msg": "Digite o Riot ID completo, com a tag (ex.: Nome#BR1)."}
        region = region or self._cfg.get("region", "br1")
        try:
            friend = self._opgg.profile_of(riot_id, region)
        except opgg.OPGGError as e:
            friend, err = [], str(e)  # sem ranqueada o OP.GG pode dar erro: ainda tenta as últimas partidas
        except (urllib.error.URLError, OSError, ValueError):
            return {"ok": False, "msg": "Sem conexão com o OP.GG."}
        mine = {c["id"]: {"id": c["id"], "play": c["games"], "win": c["wins"]} for c in self._my_champs()}
        note = ""
        if not friend or self._cfg.get("count_normals", True):
            try:  # sem ranqueada (ou contando normais): usa as últimas partidas da pessoa, de todas as filas
                recent = self._opgg.recent_of(riot_id, region)
            except Exception:
                core.log_swallowed()
                recent = []
            have = {e["id"]: e for e in friend}
            for e in recent:
                if e["id"] in have:
                    continue
                friend.append(e)
            if recent and not have:
                note = "Essa conta não tem ranqueada nesta temporada: usei as últimas partidas dela, de todas as filas."
            friend.sort(key=lambda e: -(e.get("play") or 0))
        rows, both = [], []
        for e in friend[:12]:
            cid = e["id"]
            if cid not in self._champs:
                continue
            m = mine.get(cid)
            row = {**self._champ_obj(self._champs[cid]["name"]), "fGames": e["play"], "fWr": round(e["win"] / e["play"] * 100) if e["play"] else 0}
            if m and m.get("play"):
                row.update(mGames=m["play"], mWr=round((m.get("win") or 0) / m["play"] * 100))
                both.append(row)
            rows.append(row)
        my_top = sorted(mine.values(), key=lambda e: -(e.get("play") or 0))[:3]
        roles = lambda cid: self._roles(cid)[:1]
        duo = []
        for a in my_top:
            for b in friend[:5]:
                ra, rb = roles(a["id"]), roles(b["id"])
                pair = {tuple(ra), tuple(rb)}
                good = pair in ({("bottom",), ("utility",)}, {("jungle",), ("middle",)}, {("jungle",), ("top",)})
                if good and a["id"] in self._champs and b["id"] in self._champs:
                    duo.append({"me": self._champ_obj(self._champs[a["id"]]["name"]), "friend": self._champ_obj(self._champs[b["id"]]["name"]),
                                "why": f"{core.POS_LABEL.get(ra[0], '')} + {core.POS_LABEL.get(rb[0], '')}"})
        if not rows:
            return {"ok": False, "msg": locals().get("err") or "Não encontrei partidas dessa conta no OP.GG (nem ranqueadas, nem recentes)."}
        return {"ok": True, "friend": riot_id, "rows": rows, "both": both, "duo": duo[:3], "note": note}

    PATCH_STAT_LABEL = {"hp": "Vida", "hpperlevel": "Vida por nível", "mp": "Mana", "mpperlevel": "Mana por nível",
                        "armor": "Armadura", "armorperlevel": "Armadura por nível", "spellblock": "Resistência mágica",
                        "spellblockperlevel": "Resist. mágica por nível", "attackdamage": "Dano de ataque",
                        "attackdamageperlevel": "Dano de ataque por nível", "attackspeed": "Velocidade de ataque",
                        "attackspeedperlevel": "Vel. de ataque por nível", "movespeed": "Velocidade de movimento",
                        "attackrange": "Alcance de ataque", "hpregen": "Regeneração de vida",
                        "hpregenperlevel": "Regen. de vida por nível", "mpregen": "Regeneração de mana",
                        "mpregenperlevel": "Regen. de mana por nível"}

    @staticmethod
    def _nums(burn):
        try:
            return [float(x) for x in str(burn).split("/")]
        except ValueError:
            return None

    def _diff_champ(self, a, b):
        """Mudanças de um campeão entre dois patches (atributos, recargas, custos, alcances e descrições)."""
        out = []
        sa, sb = a.get("stats") or {}, b.get("stats") or {}
        for k, lbl in self.PATCH_STAT_LABEL.items():
            x, y = sa.get(k), sb.get(k)
            if x is not None and y is not None and abs(x - y) > 1e-9:
                out.append({"what": lbl, "from": x, "to": y, "kind": "buff" if y > x else "nerf"})
        for key, pa, pb in zip("QWER", a.get("spells") or [], b.get("spells") or []):
            nm = pb.get("name") or ""
            for fld, lbl, better_low in (("cooldownBurn", "Recarga", True), ("costBurn", "Custo", True), ("rangeBurn", "Alcance", False)):
                x, y = pa.get(fld), pb.get(fld)
                if x != y and x is not None and y is not None:
                    nx, ny = self._nums(x), self._nums(y)
                    kind = "ajuste"
                    if nx and ny:
                        d = sum(ny) / len(ny) - sum(nx) / len(nx)
                        kind = "ajuste" if abs(d) < 1e-9 else ("buff" if (d < 0) == better_low else "nerf")
                    out.append({"what": f"{lbl} do {key} ({nm})", "from": x, "to": y, "kind": kind})
            if (pa.get("tooltip") or "") != (pb.get("tooltip") or "") or pa.get("name") != pb.get("name"):
                out.append({"what": f"Descrição do {key} ({nm}) mudou", "from": None, "to": None, "kind": "ajuste"})
        if (a.get("passive") or {}).get("description") != (b.get("passive") or {}).get("description"):
            out.append({"what": f"Passiva ({(b.get('passive') or {}).get('name', '')}) mudou", "from": None, "to": None, "kind": "ajuste"})
        return out

    # ---- notas oficiais do patch (site do League of Legends) -----------------
    PN_SITE = "https://www.leagueoflegends.com"

    def _pn_get(self, path):
        req = urllib.request.Request(self.PN_SITE + path, headers={"User-Agent": f"Mozilla/5.0 LoLPickHelper/{core.APP_VERSION}",
                                                                  "Accept-Language": "pt-BR,pt;q=0.9"})
        with urllib.request.urlopen(req, timeout=25) as r:
            return r.read().decode("utf-8", "replace")

    @staticmethod
    def _pn_container(html):
        """Recorta o bloco das notas (div#patch-notes-container) contando as divs abertas e fechadas."""
        i = html.find('<div id="patch-notes-container"')
        if i < 0:
            return ""
        depth, pos = 0, i
        tag = re.compile(r"<(/?)div\b[^>]*>", re.I)
        for m in tag.finditer(html, i):
            depth += -1 if m.group(1) else 1
            if depth == 0:
                return html[i:m.end()]
            pos = m.end()
        return html[i:pos]

    def patch_notes_index(self, refresh=False):
        """Lista das notas de atualização oficiais (mais nova primeiro), cache de 3 h."""
        path = os.path.join(core.data_dir(), "patchnotes_index.json")
        try:
            with open(path, encoding="utf-8") as f:
                cached = json.load(f)
        except (OSError, ValueError):
            cached = None
        if cached and not refresh and time.time() - cached.get("t", 0) < 3 * 3600:
            return {"ok": True, **cached}
        try:
            html = self._pn_get("/pt-br/news/tags/patch-notes/")
            seen, out = set(), []
            for m in re.finditer(r'href="(/pt-br/news/game-updates/[^"]*?patch-(\d+)-(\d+)[^"]*?-notes/?)"', html):
                v = f"{int(m.group(2))}.{int(m.group(3))}"
                if v not in seen and "tft" not in m.group(1) and "teamfight" not in m.group(1):
                    seen.add(v)
                    out.append({"v": v, "path": m.group(1)})
            if not out:
                raise ValueError("lista vazia")
            data = {"t": time.time(), "patches": out}
            with open(path, "w", encoding="utf-8") as f:
                json.dump(data, f, ensure_ascii=False)
            return {"ok": True, **data}
        except (urllib.error.URLError, OSError, ValueError) as e:
            if cached:
                return {"ok": True, **cached, "stale": True}
            return {"ok": False, "msg": f"Não consegui abrir as notas de atualização da Riot ({e})."}

    def patch_notes(self, version):
        """HTML das notas oficiais de um patch (recortado), guardado em disco. A tela lê e organiza."""
        idx = self.patch_notes_index()
        if not idx.get("ok"):
            return idx
        hit = next((p for p in idx["patches"] if p["v"] == str(version)), None) or (idx["patches"][0] if not version else None)
        if hit is None:
            return {"ok": False, "msg": "Patch não encontrado."}
        folder = os.path.join(core.data_dir(), "patchnotes")
        os.makedirs(folder, exist_ok=True)
        path = os.path.join(folder, hit["v"].replace(".", "_") + ".json")
        latest = hit["v"] == idx["patches"][0]["v"]
        try:
            with open(path, encoding="utf-8") as f:
                cached = json.load(f)
            if not latest or time.time() - cached.get("t", 0) < 6 * 3600:
                return {"ok": True, **cached}
        except (OSError, ValueError):
            cached = None
        try:
            page = self._pn_get(hit["path"])
            html = self._pn_container(page)
            if not html:
                raise ValueError("formato da página mudou")
            date = (re.search(r'<time datetime="([^"]+)"', page) or re.search(r'"datePublished":"([^"]+)"', page))
            data = {"t": time.time(), "v": hit["v"], "url": self.PN_SITE + hit["path"], "date": date.group(1) if date else "", "html": html}
            with open(path, "w", encoding="utf-8") as f:
                json.dump(data, f, ensure_ascii=False)
            return {"ok": True, **data}
        except (urllib.error.URLError, OSError, ValueError) as e:
            if cached:
                return {"ok": True, **cached, "stale": True}
            return {"ok": False, "msg": f"Não consegui baixar as notas do patch {hit['v']} ({e})."}

    def patch_verdicts(self, version, img_url, names):
        """Lê a imagem de resumo do patch (a da Riot, com NERFS, BUFFS e AJUSTES) e diz em qual grupo cada campeão está.

        Usa o OCR do Windows na imagem; se não conseguir, a tela fica com a classificação pelos números."""
        if not str(img_url).startswith("https://") or not isinstance(names, list):
            return {"ok": False}
        folder = os.path.join(core.data_dir(), "patchnotes")
        os.makedirs(folder, exist_ok=True)
        path = os.path.join(folder, str(version).replace(".", "_") + "_verdicts.json")
        try:
            with open(path, encoding="utf-8") as f:
                cached = json.load(f)
            if cached.get("img") == img_url:
                return {"ok": True, "verdicts": cached["verdicts"]}
        except (OSError, ValueError):
            pass
        try:
            import io
            from PIL import Image
            req = urllib.request.Request(img_url, headers={"User-Agent": f"LoLPickHelper/{core.APP_VERSION}"})
            with urllib.request.urlopen(req, timeout=25) as r:
                img = Image.open(io.BytesIO(r.read())).convert("RGB")
            w, h = img.size
            scale = 2 if w <= 2000 else 1
            big = img.resize((w * scale, h * scale), Image.LANCZOS) if scale > 1 else img
            words = [(t, x / scale, y / scale, ww / scale, hh / scale) for t, x, y, ww, hh in shop.ocr_words(big)]
        except Exception as e:
            core.log_swallowed()
            return {"ok": False, "msg": str(e)}
        verdicts = self._verdicts_from_words(words, w, names)
        try:
            with open(path, "w", encoding="utf-8") as f:
                json.dump({"img": img_url, "verdicts": verdicts}, f, ensure_ascii=False)
        except OSError:
            pass
        return {"ok": True, "verdicts": verdicts}

    @staticmethod
    def _verdicts_from_words(words, width, names):
        """Grupos da imagem: o título (NERFS/BUFFS/AJUSTES) acima de cada nome decide o grupo."""
        import unicodedata

        def nrm(t):
            t = unicodedata.normalize("NFKD", str(t)).encode("ascii", "ignore").decode().upper()
            return re.sub(r"[^A-Z0-9]", "", t)
        heads = []
        for t, x, y, ww, hh in words:
            n = nrm(t)
            kind = "nerf" if n.startswith("NERF") else "buff" if n.startswith("BUFF") else "ajuste" if n.startswith(("AJUSTE", "ADJUST")) else None
            if kind and x < width * 0.47:
                heads.append((y, x, kind))
        heads.sort()
        if not heads:
            return {}
        out = {}
        for name in names:
            toks = [nrm(p) for p in str(name).split() if nrm(p) and nrm(p) not in ("E", "DE", "DA", "DO")]
            if not toks:
                continue
            first = toks[0]
            best = None
            for t, x, y, ww, hh in words:
                n = nrm(t)
                if not n or x > width * 0.47:
                    continue
                ok = n == first or (len(first) >= 5 and (n.startswith(first[:5]) or first.startswith(n) and len(n) >= 4))
                if ok and (best is None or y < best[1]):
                    best = (x, y)
            if best is None:
                continue
            above = [hd for hd in heads if hd[0] < best[1]]
            if above:
                out[name] = above[-1][2]
        return out

    def patch_history(self):
        """Histórico de mudanças de todos os campeões nos últimos patches. Monta em segundo plano na primeira vez."""
        st = getattr(self, "_ph", None)
        if st is None:
            st = self._ph = {"running": False, "done": 0, "total": 0, "error": None, "data": None}
            try:
                with open(os.path.join(core.data_dir(), "patch_history.json"), encoding="utf-8") as f:
                    st["data"] = json.load(f)
            except (OSError, ValueError):
                pass
        age = time.time() - (st["data"] or {}).get("t", 0)
        fresh = st["data"] and ((st["data"].get("latest") == self._dd_version and age < 7 * 86400) or age < 12 * 3600)
        if not fresh and not st["running"]:
            st.update(running=True, done=0, error=None)
            threading.Thread(target=self._build_patch_history, daemon=True).start()
        data = st["data"] or {}
        mine = {self._canon(c["champ"]) for l in self._cfg["pool"].values() for c in l}
        patches = []
        for p in data.get("patches") or []:
            champs = []
            for cid, ch in p["champs"].items():
                name = (self._champs.get(int(cid)) or {}).get("name") if cid.isdigit() else None
                if not name:
                    continue
                kinds = {c["kind"] for c in ch}
                verdict = "novo" if any(c.get("kind") == "novo" for c in ch) else "buff" if kinds == {"buff"} else "nerf" if kinds == {"nerf"} \
                    else "buff" if "buff" in kinds and "nerf" not in kinds else "nerf" if "nerf" in kinds and "buff" not in kinds else "ajuste"
                champs.append({**self._champ_obj(name), "verdict": verdict, "mine": name in mine, "changes": ch})
            champs.sort(key=lambda c: ({"novo": 0, "buff": 1, "nerf": 2, "ajuste": 3}[c["verdict"]], c["name"]))
            patches.append({"v": p["v"], "from": p["from"], "to": p["to"], "champs": champs})
        return {"ok": True, "running": st["running"], "done": st["done"], "total": st["total"], "error": st["error"],
                "patches": patches}

    def _build_patch_history(self, depth=24):
        st = self._ph
        try:
            get = lambda url: sources.http_get(url, timeout=60)
            versions = get(f"{core.DDRAGON}/api/versions.json")
            majors = []
            for v in versions:
                mm = ".".join(v.split(".")[:2])
                if not any(m[0] == mm for m in majors):
                    majors.append((mm, v))
                if len(majors) > depth:
                    break
            old = st["data"] or {}
            have = {p["to"]: p for p in old.get("patches") or []}
            st["total"] = len(majors) - 1
            patches, newer = [], None
            for i, (mm, v) in enumerate(majors[:-1]):
                prev = majors[i + 1][1]
                if v in have and have[v].get("from") == prev:
                    patches.append(have[v]); st["done"] += 1; newer = None
                    continue
                a = (get(f"{core.DDRAGON}/cdn/{prev}/data/pt_BR/championFull.json").get("data") or {})
                b = newer if newer is not None else (get(f"{core.DDRAGON}/cdn/{v}/data/pt_BR/championFull.json").get("data") or {})
                champs = {}
                for cid_key, cb in b.items():
                    ca = a.get(cid_key)
                    key = str(cb.get("key"))
                    if ca is None:
                        champs[key] = [{"what": "Campeão novo", "from": None, "to": None, "kind": "novo"}]
                        continue
                    ch = self._diff_champ(ca, cb)
                    if ch:
                        champs[key] = ch
                patches.append({"v": mm, "from": prev, "to": v, "champs": champs})
                newer = a  # o patch anterior serve de "novo" na próxima comparação
                st["done"] += 1
            data = {"t": time.time(), "latest": majors[0][1], "patches": patches}
            st["data"] = data
            with open(os.path.join(core.data_dir(), "patch_history.json"), "w", encoding="utf-8") as f:
                json.dump(data, f, ensure_ascii=False)
        except (urllib.error.URLError, OSError, ValueError) as e:
            st["error"] = f"Não consegui baixar o histórico de patches ({e})."
        finally:
            st["running"] = False

    def clear_history(self):
        with self._lock:
            self._drafts = []
            self._save_drafts()
            return True

    def set_compact(self, on):
        """Janela pequena só com a recomendação (ou de volta ao tamanho normal)."""
        with self._lock:
            self._cfg["compact"] = bool(on)
            self._save()
        win = self._window
        if win is None:
            return True
        wdt, hgt = (420, 680) if on else (1080, 760)
        try:
            import ctypes
            sw, sh = (ctypes.windll.user32.GetSystemMetrics(0), ctypes.windll.user32.GetSystemMetrics(1)) if os.name == "nt" else (1920, 1080)
        except Exception:
            core.log_swallowed()
            sw, sh = 1920, 1080
        try:
            x, y = getattr(win, "x", None), getattr(win, "y", None)
            if x is not None and y is not None:
                nx, ny = min(max(0, x), max(0, sw - wdt - 10)), min(max(0, y), max(0, sh - hgt - 50))
                if (nx, ny) != (x, y):
                    win.move(nx, ny)
            win.resize(wdt, hgt)
        except Exception:
            core.log_swallowed()
            return True

        def nudge():
            # o WebView2 às vezes não redesenha depois de mudar o tamanho: um ajuste de 1 px força o redesenho
            time.sleep(0.15)
            try:
                win.resize(wdt + 1, hgt)
                time.sleep(0.06)
                win.resize(wdt, hgt)
                win.evaluate_js("window.__relayout && window.__relayout()")
            except Exception:
                core.log_swallowed()
        threading.Thread(target=nudge, daemon=True).start()
        return True

    def mayhem_augments(self, champ):
        cid = self._id(champ)
        if cid is None:
            return {"ok": False, "msg": "Campeão desconhecido."}
        mine = self.mode_champ("mayhem", champ)
        if mine.get("ok") and mine.get("matches", 0) >= 50:
            return {"ok": True, "source": "riot", "games": mine["games"], "matches": mine["matches"],
                    "augments": [{"rank": a["rank"], "name": a["name"], "desc": a["desc"], "tier": a["tier"], "icon": a["icon"],
                                  "games": a["games"], "performance": None, "popular": a.get("pick")} for a in mine["augments"]]}
        try:
            augs = self._opgg.aram_augments(cid)
        except (opgg.OPGGError, urllib.error.URLError, OSError, ValueError) as e:
            return {"ok": False, "msg": f"Não consegui buscar os aprimoramentos ({e})."}
        style = self._damage_style(cid)
        keep = [a for a in augs if self._aug_fits(a, style)]
        for i, a in enumerate(keep):
            a = dict(a)
            keep[i] = {**a, "rank": i + 1}
        return {"ok": True, "augments": keep, "style": style, "hidden": len(augs) - len(keep)}

    AD_MARKS = ("dano físico", "velocidade de ataque", "acerto crítico", "letalidade", "dano de ataque",
                "ao contato", "seus ataques", "ataques básicos", "ataque básico", "penetração de armadura")

    def _damage_style(self, cid):
        """"ap", "ad" ou "tank", pelo perfil do campeão no Data Dragon."""
        c = self._champs.get(cid) or {}
        info, tags = c.get("info") or {}, set(c.get("tags") or [])
        atk, mag = info.get("attack", 0), info.get("magic", 0)
        if "Tank" in tags and info.get("defense", 0) >= 8:
            return "tank"
        return "ap" if mag > atk or ("Mage" in tags and "Marksman" not in tags and mag >= atk) else "ad"

    def _aug_fits(self, a, style):
        """Tira os aprimoramentos do tipo de dano errado (ex.: de ataque físico num mago como o Brand)."""
        t = f"{a.get('name', '')} {a.get('desc', '')}".lower()
        ad = any(m in t for m in self.AD_MARKS)
        if style == "ap":
            return not ad
        if style == "ad":
            return not ("poder de habilidade" in t and not ad)
        return True

    def modes_meta(self, mode):
        """Ranking de campeões do ARAM ou da Arena (MetaBot.GG)."""
        if mode not in ("aram", "arena"):
            return {"ok": False, "msg": "Modo desconhecido."}
        full = self._opgg.aram_tiers_state() if mode == "aram" else None
        if full and full["rows"]:
            rows = []
            for r in full["rows"]:
                cid = r["id"]
                if cid not in self._champs:
                    continue
                name = self._champs[cid]["name"]
                rows.append({**self._champ_obj(name), "tier": self._opgg.ARAM_TIER.get(r["tier_n"], "C"),
                             "win_rate": r.get("win_rate"), "pick_rate": r.get("pick_rate"),
                             "style": self._damage_style(cid), "tags": self._champs[cid].get("tags") or []})
            return {"ok": True, "mode": mode, "rows": rows, "source": "opgg", "url": "https://op.gg/pt/lol/modes/aram",
                    "progress": {"running": full["running"], "done": full["done"], "total": full["total"]},
                    "stamp": full["t"]}
        try:
            m = self._opgg.mode_meta(mode)
        except (opgg.OPGGError, urllib.error.URLError, OSError, ValueError) as e:
            return {"ok": False, "msg": f"Não consegui buscar o ranking ({e})."}
        rows = []
        for r in m.get("rows") or []:
            cid = self._id(r["name"])
            if cid is None:
                continue
            rows.append({**self._champ_obj(r["name"]), "tier": r.get("tier"), "win_rate": r.get("win_rate"),
                         "pick_rate": r.get("pick_rate"), "style": self._damage_style(cid),
                         "tags": (self._champs.get(cid) or {}).get("tags") or []})
        return {"ok": True, "mode": mode, "rows": rows, "patch": m.get("patch"), "url": m.get("url"), "source": "metabot",
                "progress": {"running": full["running"], "done": full["done"], "total": full["total"]} if full else None}

    # ---- Arena e ARAM: Caos com dados de partidas reais ----------------------
    CDRAGON = "https://raw.communitydragon.org/latest/plugins/rcp-be-lol-game-data/global"

    def _game_files(self):
        """Aprimoramentos (Arena e ARAM: Caos) e itens, direto dos arquivos do jogo (Community Dragon), cache de 1 dia."""
        gf = getattr(self, "_gf", None)
        if gf and time.time() - gf["t"] < 24 * 3600:
            return gf
        path = os.path.join(core.data_dir(), "game_files.json")
        try:
            with open(path, encoding="utf-8") as f:
                disk = json.load(f)
            if time.time() - disk.get("t", 0) < 24 * 3600:
                self._gf = disk
                return disk
        except (OSError, ValueError):
            disk = None

        get = lambda url: sources.http_get(url, timeout=25)
        try:
            augs = get(f"{self.CDRAGON}/pt_br/v1/cherry-augments.json")
            items = get(f"{self.CDRAGON}/pt_br/v1/items.json")
            try:
                arena_desc = {a.get("id"): a for a in (get("https://raw.communitydragon.org/latest/cdragon/arena/pt_br.json").get("augments") or [])}
            except (urllib.error.URLError, OSError, ValueError):
                arena_desc = {}
        except (urllib.error.URLError, OSError, ValueError):
            if disk:
                self._gf = disk
                return disk
            return {"t": 0, "augs": {}, "items": {}}
        icon = lambda p: (f"{self.CDRAGON}/default/" + p.split("/lol-game-data/assets/", 1)[1].lower()) if p and "/lol-game-data/assets/" in p else ""
        rar = {"kSilver": "Prata", "kGold": "Ouro", "kPrismatic": "Prismático"}
        A = {}
        for a in augs:
            nid = a.get("augmentNameId") or ""
            if a.get("rarity") not in rar or not (a.get("nameTRA") or "").strip():
                continue
            mode = "mayhem" if nid.startswith("ARAM_") else "arena"
            d = arena_desc.get(a["id"]) or {}
            desc = re.sub(r"<[^>]+>", " ", (d.get("desc") or a.get("summaryDescription") or "").replace("<br>", " "))
            desc = re.sub(r"@[^@]+@", "[valor]", re.sub(r"\s+", " ", desc)).strip()
            A[str(a["id"])] = {"name": a["nameTRA"], "mode": mode, "tier": rar[a["rarity"]], "icon": icon(a.get("augmentLargeIconPath")),
                               "desc": desc}
        I = {}
        for it in items:
            iid = it.get("id") or 0
            if not it.get("name"):
                continue
            I[str(iid)] = {"name": it["name"], "icon": icon(it.get("iconPath")), "prismatic": 443000 <= iid < 444000 or 447000 <= iid < 448000,
                           "price": it.get("priceTotal") or 0}
        gf = {"t": time.time(), "augs": A, "items": I}
        try:
            with open(path, "w", encoding="utf-8") as f:
                json.dump(gf, f, ensure_ascii=False)
        except OSError:
            pass
        self._gf = gf
        return gf

    def _shared_modes(self):
        """Dados de Arena e ARAM: Caos coletados pelo projeto (site do programa).
        Só são usados quando o arquivo vem marcado como liberado (chave aprovada pela Riot)."""
        if getattr(self, "_shm", None) is None:
            def bump():
                with self._lock:
                    self._stats_rev += 1
            self._shm = sources.SharedData("modes", on_update=bump)
        return self._shm.get(require_public=True)

    def _shared_agg(self, mode):
        """(totais, patch, atualizado) do modo nos dados publicados, ou None."""
        d = self._shared_modes()
        m = ((d or {}).get("modes") or {}).get(mode) or {}
        patches = m.get("patches") or {}
        if not patches:
            return None
        order = sorted(patches, key=lambda v: [int(x) for x in v.split(".") if x.isdigit()], reverse=True)
        agg = patches[order[0]]
        if agg.get("matches", 0) < 300 and len(order) > 1:  # começo de patch: soma o anterior
            agg = stats.merge_agg(agg, patches[order[1]])
        return agg, order[0], d.get("updated")

    def _mode_rep(self, mode):
        """Relatório do modo: dados publicados pelo projeto ou, no modo desenvolvedor, as partidas deste PC."""
        cache = getattr(self, "_mrep", None)
        if cache is None:
            cache = self._mrep = {}
        shared = self._shared_agg(mode)
        if shared:
            agg, patch, updated = shared
            hit = cache.get(("shared", mode))
            if hit and hit[0] == updated:
                return hit[1], hit[1]["matches"]
            rep = stats.report_from_agg(agg, mode)
            rep["source"], rep["patch"], rep["updated"] = "shared", patch, updated
            cache[("shared", mode)] = (updated, rep)
            return rep, rep["matches"]
        if not self._cfg.get("dev_mode"):
            return stats.report_from_agg({}, mode), 0
        db = stats.ModeDB()
        try:
            n = (db.mode_summary().get(mode) or {}).get("matches", 0)
            hit = cache.get(mode)
            if hit and hit[0] == n:
                return hit[1], n
            rep = stats.mode_report(db, mode)
        finally:
            db.close()
        cache[mode] = (n, rep)
        return rep, n

    def mode_board(self, mode):
        """Ranking de campeões (e duplas, na Arena) a partir das partidas coletadas."""
        if mode not in stats.MODE_QUEUES:
            return {"ok": False, "msg": "Modo desconhecido."}
        rep, n = self._mode_rep(mode)
        name = lambda cid: (self._champs.get(cid) or {}).get("name") or str(cid)
        champs = [{**self._champ_obj(name(r["id"])), "tier": r["tier"], "games": r["games"], "pick": r["pick"],
                   "first": r["first"], "avg_place": r["avg_place"], "win_rate": r["win_rate"],
                   "tags": (self._champs.get(r["id"]) or {}).get("tags") or []}
                  for r in rep["champs"] if r["id"] in self._champs]
        duos = [{"a": self._champ_obj(name(d["a"])), "b": self._champ_obj(name(d["b"])), "games": d["games"],
                 "score": round(d["score"], 3)} for d in rep["duos"] if d["a"] in self._champs and d["b"] in self._champs]
        gf = self._game_files()
        top_augs = sorted(((a, s) for a, s in rep["gaug"].items() if str(a) in gf["augs"] and rep["gaug_n"].get(a, 0) >= 20),
                          key=lambda x: -x[1])[:12]
        return {"ok": True, "mode": mode, "matches": n, "games": rep["games"], "champs": champs, "duos": duos,
                "topAugs": [{**gf["augs"][str(a)], "id": a, "games": rep["gaug_n"].get(a, 0)} for a, _s in top_augs],
                "collect": self._mstate_view(), "hasKey": bool(self._cfg.get("api_key")),
                "devMode": bool(self._cfg.get("dev_mode")),
                "shared": {"ok": rep.get("source") == "shared", "patch": rep.get("patch"), "updated": rep.get("updated")}}

    def mode_champ(self, mode, champ):
        """Todos os aprimoramentos do modo e os itens, do melhor para o pior para esse campeão."""
        cid = self._id(champ)
        if cid is None or mode not in stats.MODE_QUEUES:
            return {"ok": False, "msg": "Campeão desconhecido."}
        rep, n = self._mode_rep(mode)
        gf = self._game_files()
        r = stats.champ_rankings(rep, cid)
        style = self._damage_style(cid)
        games = next((c["games"] for c in rep["champs"] if c["id"] == cid), 0)
        seen, augs = set(), []
        for x in r["augments"]:
            meta = gf["augs"].get(str(x["id"]))
            if not meta or meta["mode"] != mode:
                continue
            seen.add(str(x["id"]))
            augs.append({**meta, "id": x["id"], "games": x["games"], "all_games": x["all_games"], "score": round(x["score"], 3),
                         "pick": x.get("pick")})
        # os que ainda não apareceram nas partidas vão no fim, para a lista ficar completa
        rest = [{**m, "id": int(k), "games": 0, "all_games": 0, "score": None} for k, m in gf["augs"].items()
                if m["mode"] == mode and k not in seen]
        rest.sort(key=lambda a: (not self._aug_fits(a, style), {"Prismático": 0, "Ouro": 1, "Prata": 2}.get(a["tier"], 3), a["name"]))
        augs += rest
        for i, a in enumerate(augs):
            a["rank"] = i + 1
        items = []
        for x in r["items"]:
            meta = gf["items"].get(str(x["id"]))
            if not meta or meta["price"] < 900 and not meta["prismatic"]:
                continue
            if x["games"] < 2 and x["all_games"] < 20:
                continue
            items.append({**meta, "id": x["id"], "games": x["games"], "score": round(x["score"], 3), "pick": x.get("pick")})
        return {"ok": True, "mode": mode, "champ": self._champ_obj(champ), "games": games, "matches": n,
                "augments": augs, "prismatic": [i for i in items if i["prismatic"]][:12],
                "items": [i for i in items if not i["prismatic"]][:12]}

    def _mstate_view(self):
        st = getattr(self, "_mstate", None) or {"busy": False, "done": 0, "target": 0, "msg": "", "error": None}
        return dict(st)

    def start_mode_collect(self, modes, target):
        """Modo desenvolvedor: baixa partidas de Arena e/ou ARAM: Caos com a sua chave, só neste PC (teste)."""
        if not self._cfg.get("dev_mode"):
            return {"ok": False, "msg": "A coleta com chave própria é só para testes (modo desenvolvedor)."}
        key = self._cfg.get("api_key")
        if not key:
            return {"ok": False, "msg": "Coloque a sua chave da API da Riot em Estatísticas para baixar partidas."}
        if getattr(self, "_mthread", None) and self._mthread.is_alive():
            return {"ok": False, "msg": "Já existe uma coleta em andamento."}
        modes = [m for m in (modes or []) if m in stats.MODE_QUEUES] or ["arena", "mayhem"]
        target = max(50, min(20000, int(target or 1000)))
        self._mstate = {"busy": True, "done": 0, "target": target, "msg": "Começando…", "error": None, "modes": modes}
        self._mstop = threading.Event()

        def report(progress=None, msg=None, done=None, error=None):
            st = self._mstate
            if progress:
                st["done"], st["target"] = progress
            if msg:
                st["msg"] = msg
            if done:
                st.update(busy=False, msg=done)
            if error:
                st.update(busy=False, error=error, msg=error)
        cfg = self._cfg
        self._mthread = threading.Thread(target=stats.collect_modes, daemon=True, args=(
            report, self._mstop, key, cfg.get("region", "br1"), cfg.get("riot_id", ""), cfg.get("install_dir", ""),
            modes, target, cfg.get("rate_limits") or stats.DEV_KEY_LIMITS))
        self._mthread.start()
        return {"ok": True}

    def stop_mode_collect(self):
        if getattr(self, "_mstop", None):
            self._mstop.set()
        return True

    def mode_collect_state(self):
        return self._mstate_view()

    def aram_build(self, champ):
        """Build principal do campeão no ARAM (OP.GG)."""
        cid = self._id(champ)
        if cid is None:
            return {"ok": False, "msg": "Campeão desconhecido."}
        e = self._opgg.aram_entry(cid)
        if not e or time.time() - e.get("t", 0) > 12 * 3600:
            try:
                self._opgg._fetch_aram(cid)
            except (opgg.OPGGError, urllib.error.URLError, OSError, ValueError) as ex:
                return {"ok": False, "msg": f"Não consegui buscar a build ({ex})."}
            e = self._opgg.aram_entry(cid)
        if not e or e.get("missing"):
            return {"ok": False, "msg": "O OP.GG não tem build de ARAM desse campeão agora."}
        return {"ok": True, "core": (e.get("core") or {}).get("items") or [], "boots": e.get("boots") or [],
                "starter": e.get("starter") or [], "spells": e.get("spells"), "skills": e.get("skills"),
                "win_rate": e.get("win_rate"), "play": e.get("play")}

    def aram_strong_items(self, top=10):
        """Itens que mais aparecem nas builds principais (OP.GG, ARAM) dos campeões mais fortes do ARAM."""
        meta = self.modes_meta("aram")
        if not meta.get("ok"):
            return meta
        count, users, seen = {}, {}, 0
        for r in meta["rows"][:top]:
            cid = self._id(r["name"])
            e = self._opgg.aram_entry(cid)
            if not e or time.time() - e.get("t", 0) > 12 * 3600:
                try:
                    self._opgg._fetch_aram(cid)
                except (opgg.OPGGError, urllib.error.URLError, OSError, ValueError):
                    continue
                e = self._opgg.aram_entry(cid)
            if not e or e.get("missing"):
                continue
            seen += 1
            its = [i for i in ((e.get("core") or {}).get("items") or [])] + [i for i in (e.get("boots") or [])][:1]
            for i in its:
                count[i["id"]] = count.get(i["id"], 0) + 1
                users.setdefault(i["id"], {"name": i["name"], "champs": []})["champs"].append(self._champ_obj(r["name"]))
        items = sorted(count, key=lambda k: -count[k])[:10]
        return {"ok": True, "seen": seen, "items": [{"id": k, "name": users[k]["name"], "n": count[k],
                                                      "champs": users[k]["champs"][:5]} for k in items]}

    def tft_meta(self):
        try:
            return {"ok": True, **self._opgg.tft_meta()}
        except (opgg.OPGGError, urllib.error.URLError, OSError, ValueError) as e:
            return {"ok": False, "msg": f"Não consegui buscar as comps de TFT ({e})."}

    # ---- TFT: dados do set e montador de comps -----------------------------
    def tft_set(self):
        """Unidades e traits do set atual (para explorar e montar comps)."""
        try:
            meta = self._opgg.tft_meta()
        except (opgg.OPGGError, urllib.error.URLError, OSError, ValueError) as e:
            return {"ok": False, "msg": f"Não consegui buscar as comps de TFT ({e})."}
        n = meta.get("set")
        if not n:
            m = re.search(r"TFTSet(\d+)", str((meta.get("decks") or [{}])[0].get("teamCode") or ""))
            n = int(m.group(1)) if m else None
        if not n:
            return {"ok": False, "msg": "Não consegui descobrir o set atual do TFT."}
        if not hasattr(self, "_tftset"):
            self._tftset, self._tftset_busy = tftset.TFTSet(), False
        have = self._tftset.cached(n)
        lcu = self._lcu()
        retry = have is not None and have.get("source") == "estimado" and lcu is not None and time.time() - getattr(self, "_tftset_try", 0) > 600
        if (have is None or retry) and not self._tftset_busy:
            self._tftset_busy, self._tftset_try = True, time.time()

            def run():
                try:
                    get = lambda url: sources.http_get(url, timeout=30)
                    dd = {}
                    try:
                        dd = get(f"https://ddragon.leagueoflegends.com/cdn/{self._dd_version}/data/pt_BR/tft-champion.json").get("data") or {}
                    except Exception:
                        core.log_swallowed()
                    self._tftset.build(n, meta.get("decks"), lcu=lcu, http_get=get, ddragon=dd)
                except Exception:
                    core.log_error("tft_set")
                finally:
                    self._tftset_busy = False
            threading.Thread(target=run, daemon=True).start()
        if have is None:
            return {"ok": True, "loading": True, "set": n}
        return {"ok": True, "loading": False, **have}

    # ---- builds por estilo (AD, AP, tanque...), do coletor do projeto -----------------
    STYLE_POS = {"top": "top", "jungle": "jungle", "mid": "middle", "adc": "bottom", "support": "utility"}

    def build_styles(self, champ, pos=None):
        """Builds do campeão separadas por estilo, com as diferentes da principal (ex.: Akali AD, Ezreal AP)."""
        cid = self._id(champ)
        if cid is None:
            return {"ok": False, "msg": "Campeão desconhecido."}
        d = self._shared("builds")
        if d is None:
            return {"ok": True, "rows": [], "pending": True}
        entry = (d.get("champions") or {}).get(str(cid)) or {}
        names = self._items_info()
        runes, spells = self._extras.get("runes", {}), self._extras.get("spells", {})
        pos = core.POS_ALIASES.get(pos, pos) if pos else None
        rows = []
        for b in entry.get("builds") or []:
            bpos = self.STYLE_POS.get(b.get("pos"), b.get("pos"))
            if b.get("games", 0) < 8:
                continue
            item = lambda i: {"id": i, "name": names.get(i) or str(i)}
            rk = runes.get(b.get("rune")) or {}
            rows.append({"pos": bpos, "posLabel": core.POS_LABEL.get(bpos, bpos), "style": b["style"], "main": b.get("main"),
                         "games": b["games"], "win": b["win"], "share": b.get("share", 0),
                         "items": [item(i) for i in b.get("items") or [] if i in names],
                         "boots": item(b["boots"]) if b.get("boots") in names else None,
                         "rune": {"id": b.get("rune"), "name": rk.get("name", ""), "icon": rk.get("icon", "")} if b.get("rune") else None,
                         "spells": [{"id": x, "name": (spells.get(x) or {}).get("name", "")} for x in b.get("spells") or []]})
        if pos:
            rows.sort(key=lambda r: (r["pos"] != pos, not r["main"], -r["games"]))
        return {"ok": True, "rows": rows, "updated": d.get("updated"), "patch": d.get("patch")}

    # ---- TFT: sets antigos e Duplas (coletados pelo projeto, publicados no site) --------
    SET_NAMES = {"2": "Rise of the Elements", "3": "Galaxies", "3.5": "Return to the Stars", "4": "Fates",
                 "4.5": "Festival of Beasts", "5": "Reckoning", "5.5": "Dawn of Heroes", "6": "Gizmos & Gadgets",
                 "6.5": "Neon Nights", "7": "Dragonlands", "7.5": "Uncharted Realms", "8": "Monsters Attack!",
                 "8.5": "Glitched Out!", "9": "Runeterra Reforged", "9.5": "Horizonbound", "10": "Remix Rumble",
                 "11": "Inkborn Fables", "12": "Magic n' Mayhem", "13": "Into the Arcane", "14": "Cyber City"}  # nomes oficiais

    def _shared(self, name):
        attr = "_sh_" + name
        if getattr(self, attr, None) is None:
            setattr(self, attr, sources.SharedData(name))
        return getattr(self, attr).get(require_public=True)

    def tft_archive_sets(self):
        """Sets que podem ser abertos: o atual e os antigos guardados no arquivo do projeto."""
        a = self._shared("tft_archive") or {}
        rows = []
        for label, st in (a.get("sets") or {}).items():
            if not st.get("units"):
                continue
            c = st.get("comps") or {}
            rows.append({"set": label, "name": self.SET_NAMES.get(label) or (st.get("name") if not str(st.get("name", "")).startswith("Set") else ""),
                         "units": len(st["units"]), "comps": bool(c.get("ranked") or c.get("ranked_matches") or c.get("doubles"))})
        rows.sort(key=lambda r: float(r["set"]), reverse=True)
        return {"ok": True, "current": a.get("current"), "sets": rows, "loading": a == {}}

    def tft_archive_set(self, label):
        a = self._shared("tft_archive") or {}
        st = (a.get("sets") or {}).get(str(label))
        if not st or not st.get("units"):
            return {"ok": False, "msg": "Esse set ainda não está no arquivo. Tente de novo mais tarde."}
        return {"ok": True, "archived": True, "set": st["set"], "name": self.SET_NAMES.get(str(label), ""),
                "source": "arquivo", "units": st["units"], "traits": st["traits"], "comps": st.get("comps") or {}}

    def tft_doubles(self):
        """Comps do modo Duplas do set atual, somadas das partidas seguidas pelo coletor."""
        d = self._shared("tft_doubles")
        if d is None:
            return {"ok": True, "rows": [], "pending": True}
        sets = d.get("sets") or {}
        try:
            cur = str(self._opgg.tft_meta().get("set") or "")
        except Exception:
            core.log_swallowed()
            cur = ""
        key = cur if cur in sets else (max(sets, key=lambda x: float(x)) if sets else None)
        return {"ok": True, "set": key, "rows": sets.get(key) or [], "updated": d.get("updated")}

    def tft_item_library(self):
        """Itens do TFT separados por categoria, com o que cada um faz."""
        try:
            r = self._opgg.tft_items()
        except (opgg.OPGGError, urllib.error.URLError, OSError, ValueError) as e:
            return {"ok": False, "msg": f"Não consegui buscar os itens do TFT ({e})."}
        return {"ok": True, **r}

    def tft_augment_list(self):
        """Aprimoramentos do TFT com descrição (sem taxas de vitória, só o que cada um faz)."""
        try:
            rows = self._opgg.tft_augments()
        except (opgg.OPGGError, urllib.error.URLError, OSError, ValueError) as e:
            return {"ok": False, "msg": f"Não consegui buscar os aprimoramentos ({e})."}
        tiers = {"silver": "Prata", "gold": "Ouro", "prism": "Prismático", "prismatic": "Prismático"}
        out = [{"key": r.get("apiName"), "name": r.get("name") or "", "desc": r.get("desc") or "", "tier": tiers.get(str(r.get("tier")).lower(), ""),
                "img": r.get("imageUrl") or ""} for r in rows if r.get("apiName") and r.get("name")]
        return {"ok": True, "augments": sorted(out, key=lambda a: a["name"])}

    def tft_custom_code(self, keys):
        """Código do Planejador de Time para uma comp montada no app."""
        data = getattr(self, "_tftset", None) and self._tftset.data
        if not data:
            return {"ok": False, "msg": "Os dados do set ainda estão carregando."}
        codes = {u["key"]: u.get("code") for u in data["units"]}
        got = [codes.get(k) for k in list(keys or [])[:10]]
        if not any(got):
            return {"ok": False, "msg": "Não tenho o código dessas unidades ainda. Abra o cliente do LoL e tente de novo."}
        code = tftset.team_code(got, data["set"])
        missing = sum(1 for c in got if not c)
        return {"ok": self.copy_text(code), "code": code, "missing": missing}

    def tft_saved(self):
        return list(self._cfg.get("tft_saved") or [])

    def tft_save_comp(self, comp):
        """Guarda uma comp montada (nome, unidades com itens e estrelas, aprimoramentos)."""
        if not isinstance(comp, dict):
            return False
        clean = {"id": str(comp.get("id") or int(time.time() * 1000))[:40], "name": str(comp.get("name") or "Minha comp")[:60],
                 "units": [{"key": str(u.get("key"))[:60], "stars": int(u.get("stars") or 1) if str(u.get("stars") or 1).isdigit() else 1,
                            "items": [str(i)[:60] for i in (u.get("items") or [])][:3]} for u in (comp.get("units") or [])[:20] if isinstance(u, dict)],
                 "augments": [str(a)[:60] for a in (comp.get("augments") or [])][:3], "set": comp.get("set"),
                 "bonus": max(0, min(10, int(comp.get("bonus") or 0))) if str(comp.get("bonus") or 0).isdigit() else 0}
        with self._lock:
            saved = [c for c in (self._cfg.get("tft_saved") or []) if c.get("id") != clean["id"]]
            self._cfg["tft_saved"] = ([clean] + saved)[:40]
            self._save()
        return clean

    def tft_delete_comp(self, comp_id):
        with self._lock:
            self._cfg["tft_saved"] = [c for c in (self._cfg.get("tft_saved") or []) if c.get("id") != comp_id]
            self._save()
        return True

    def tft_use_custom(self, comp):
        """Usa uma comp montada no app na janela de TFT durante a partida."""
        if not isinstance(comp, dict) or not comp.get("units"):
            return False
        deck = {"id": "custom:" + str(comp.get("id") or int(time.time()))[:40], "name": {"pt_BR": str(comp.get("name") or "Minha comp")[:60]},
                "units": [{"key": str(u.get("key")), "items": [str(i) for i in (u.get("items") or [])][:3], "tier": int(u.get("stars") or 1),
                           "isCore": bool(u.get("items")), "priority": None, "cell": None} for u in comp["units"][:20]],
                "traits": comp.get("traits") or [], "teamCode": comp.get("teamCode") or "", "badge": [], "stat": {}}
        with self._lock:
            self._cfg["tft_custom_deck"] = deck
        self.tft_select(deck["id"])
        return True

    def tft_unit_items(self, unit):
        if not re.fullmatch(r"[A-Za-z0-9_]{2,60}", str(unit)):
            return {"ok": False, "msg": "Unidade inválida."}
        try:
            return {"ok": True, "builds": self._opgg.tft_unit_items(unit)}
        except (opgg.OPGGError, urllib.error.URLError, OSError, ValueError) as e:
            return {"ok": False, "msg": f"Não consegui buscar os itens ({e})."}

    # ---- TFT: janela por cima do jogo e leitura da loja -------------------
    def _tft_deck(self):
        deck_id = self._cfg.get("tft_deck")
        hit = self._opgg._compare_cache.get(("tft",))
        if deck_id and str(deck_id).startswith("custom:"):
            return self._cfg.get("tft_custom_deck"), hit[1] if hit else None
        if not deck_id or not hit:
            return None, hit[1] if hit else None
        meta = hit[1]
        return next((d for d in meta["decks"] if d.get("id") == deck_id), None), meta

    def tft_unit_name(self, key):
        core_ = re.sub(r"^DA_\d+_", "", str(key))
        core_ = re.sub(r"^DA_|^TFT\d+_", "", core_)
        core_ = re.sub(r"\d+", "", core_).strip("_")
        base = core_.split("_")[0]
        cid = self._id(base)
        if cid is not None:
            return self._champs[cid]["name"]
        for n, i in sorted(self._names_index.items(), key=lambda kv: -len(kv[0])):
            if len(n) >= 3 and core.norm(base).startswith(n):
                return self._champs[i]["name"]
        return re.sub(r"([a-z])([A-Z])", r"\1 \2", core_.replace("_", " "))

    def _tft_all_units(self):
        """Todas as unidades que aparecem nas comps do meta: {chave: nome}."""
        hit = self._opgg._compare_cache.get(("tft",))
        if not hit:
            return {}
        if getattr(self, "_tft_units_cache", (None,))[0] is not hit:
            keys = set()
            for d in hit[1].get("decks", []):
                keys |= {u.get("key") for u in d.get("units", [])}
                for phase in ("early", "middle"):
                    keys |= {u.get("characterId") for u in (d.get(phase) or {}).get("units", [])}
            self._tft_units_cache = (hit, {k: self.tft_unit_name(k) for k in keys if k})
        return self._tft_units_cache[1]

    def _same_unit(self, a, b):
        return core.norm(self.tft_unit_name(a)) == core.norm(self.tft_unit_name(b))

    def _shop_targets(self):
        deck, _ = self._tft_deck()
        units = dict(self._tft_all_units())
        # todos os nomes de campeões entram na comparação: uma unidade fora da comp (ex.: Senna)
        # é reconhecida como ela mesma, em vez de virar a mais parecida da comp (Leona)
        for u in (deck or {}).get("units", []):  # as da comp primeiro: elas ficam com a chave do TFT
            units.setdefault(u["key"], self.tft_unit_name(u["key"]))
        names_in = {core.norm(n) for n in units.values()}
        for cid, c in self._champs.items():
            if core.norm(c["name"]) not in names_in:
                units[f"LOL:{cid}"] = c["name"]
        if not deck:
            return {"units": units, "wanted": set(), "owned": set()}
        owned_names = {core.norm(self.tft_unit_name(k)) for k in self._tft_owned}
        comp_names = {core.norm(self.tft_unit_name(u["key"])) for u in deck.get("units", [])}
        # unidades da comp continuam marcadas mesmo depois de compradas: mais cópias sobem a estrela
        wanted = {k for k, n in units.items() if core.norm(n) in comp_names}
        owned = {k for k in wanted if core.norm(units[k]) in owned_names}
        return {"units": units, "wanted": wanted, "owned": owned}

    def _tft_bought(self, key):
        """Leitor da loja viu uma compra: a unidade passa a contar como sua."""
        if str(key).startswith("LOL:"):  # unidade fora das comps: guarda num formato que o nome entende
            try:
                c = self._champs.get(int(str(key)[4:])) or {}
            except ValueError:
                c = {}
            if not c:
                return
            key = "TFT_" + (c.get("alias") or re.sub(r"[^A-Za-z]", "", c.get("name", "")))
        self._tft_owned.add(key)

    def _tft_suggest(self, n=3):
        """Comps que mais aproveitam as unidades que você já tem."""
        hit = self._opgg._compare_cache.get(("tft",))
        if not hit or not self._tft_owned:
            return []
        mine = {core.norm(self.tft_unit_name(k)) for k in self._tft_owned}
        rows = []
        for d in hit[1].get("decks", []):
            units = d.get("units", [])
            got = [u for u in units if core.norm(self.tft_unit_name(u["key"])) in mine]
            if not got:
                continue
            score = sum(1.5 if u.get("isCore") else 1 for u in got)
            tier = {"OP": 4, "S": 3, "A": 2, "B": 1}.get((d.get("stat") or {}).get("opTier"), 0)
            rows.append((score + tier * 0.3, d, got))
        rows.sort(key=lambda r: -r[0])
        return [{"id": d.get("id"), "name": (d.get("name") or {}).get("pt_BR") or (d.get("name") or {}).get("en_US"),
                 "tier": (d.get("stat") or {}).get("opTier"), "have": len(got), "total": len(d.get("units", [])),
                 "haveNames": [self.tft_unit_name(u["key"]) for u in got]} for _s, d, got in rows[:n]]

    def _tft_watch(self):
        """A cada 2 s: liga a leitura da loja enquanto a janela do TFT estiver aberta (ou a partida rodando)
        com uma comp escolhida; desliga quando os dois acabam."""
        while not self._stop.is_set():
            try:
                win = shop.game_window()
                self._game_found = bool(win)
                playing = bool(win) or self._phase in ("InProgress", "GameStart", "Reconnect")
                overlay_open = self._overlay_win is not None
                if playing and (overlay_open or self._tft_in_game):
                    self._tft_in_game = True
                elif not playing and self._tft_in_game and not overlay_open:
                    self._tft_in_game = False
                # a loja só existe com a janela do jogo aberta: sem ela, não tira imagens da tela à toa
                run = (self._cfg.get("tft_shop_reader", True) and self._cfg.get("tft_deck")
                       and bool(win) and (overlay_open or self._tft_in_game))
                if run:
                    self._shop.start()      # não faz nada se já estiver lendo
                elif self._shop.state.get("running"):
                    self._shop.stop()
            except Exception as e:
                core.log_swallowed()
                self._shop.state["error"] = f"Erro ao procurar o jogo: {e}"
            self._stop.wait(2)

    def _on_tft_start(self):
        try:
            self._opgg.tft_meta()
        except Exception:
            core.log_swallowed()
        if self._cfg.get("tft_auto_overlay", True):
            self.open_tft_overlay()
        if self._cfg.get("tft_shop_reader", True) and self._cfg.get("tft_deck"):
            self._shop.start()

    def tft_select(self, deck_id):
        with self._lock:
            self._cfg["tft_deck"] = str(deck_id)
            self._save()
        self._tft_owned = set()
        if self._tft_in_game and self._cfg.get("tft_shop_reader", True):
            self._shop.start()
        return True

    def tft_toggle_owned(self, key):
        same = {k for k in self._tft_owned if self._same_unit(k, key)}
        if same:
            self._tft_owned -= same
        else:
            self._tft_owned.add(key)
        return sorted(self._tft_owned)

    def set_tft_options(self, opts):
        with self._lock:
            for k in ("tft_auto_overlay", "tft_shop_reader", "tft_mark_game"):
                if k in opts:
                    self._cfg[k] = bool(opts[k])
            if "shop_offset" in opts:
                self._cfg["shop_offset"] = max(-0.1, min(0.1, float(opts["shop_offset"])))
                self._shop.offset_y = self._cfg["shop_offset"]
            self._save()
        if "tft_mark_game" in opts:
            self._shop.set_mark_game(self._cfg["tft_mark_game"])
        if not self._cfg.get("tft_shop_reader", True):
            self._shop.stop()
        elif self._tft_in_game and self._cfg.get("tft_deck"):
            self._shop.start()
        return True

    def tft_shop_test(self):
        """Lê a loja agora (para testar com o jogo aberto) e salva uma imagem da faixa lida."""
        if not self._shop.available():
            return {"ok": False, "msg": self._shop.state.get("error") or "Leitura da loja indisponível."}
        try:
            path = self._shop.snapshot(os.path.join(core.data_dir(), "loja.png"))
            slots, _reg = self._shop.read_once()
        except Exception as e:
            core.log_swallowed()
            return {"ok": False, "msg": f"Não consegui ler a loja: {e}"}
        found = [s["text"] or "(vazio)" for s in slots]
        return {"ok": True, "msg": "Loja lida: " + " | ".join(found), "image": path}

    def tft_craft(self, components):
        """Componentes que você tem -> itens prontos possíveis, os da sua comp primeiro, com quem deve usar."""
        _hit = self._opgg._compare_cache.get(("tft",))
        meta = _hit[1] if _hit else {}
        recipes, names = meta.get("recipes") or {}, meta.get("items") or {}
        deck, _ = self._tft_deck()
        holders = {}
        for u in (deck or {}).get("units", []):
            for it in u.get("items") or []:
                if it:
                    holders.setdefault(it, []).append(self.tft_unit_name(u["key"]))
        have = {}
        for c in components or []:
            have[c] = have.get(c, 0) + 1
        out = []
        for item, (a, b) in recipes.items():
            ok = have.get(a, 0) >= (2 if a == b else 1) and have.get(b, 0) >= 1
            if ok:
                out.append({"id": item, "name": names.get(item, item), "parts": [a, b],
                            "partNames": [names.get(a, a), names.get(b, b)], "for": holders.get(item, [])})
        out.sort(key=lambda x: (not x["for"], x["name"]))
        return {"items": out[:24], "components": [{"id": k, "name": v} for k, v in (meta.get("components") or {}).items()]}

    def tft_comp_augments(self, deck_id=None):
        """Aumentos que combinam com os traços da comp (pelo nome do traço no aumento, não por estatística)."""
        try:
            augs = self._opgg.tft_augments()
        except (opgg.OPGGError, urllib.error.URLError, OSError, ValueError) as e:
            return {"ok": False, "msg": f"Não consegui buscar os aumentos ({e})."}
        deck, _ = self._tft_deck()
        if deck_id:
            hit = self._opgg._compare_cache.get(("tft",))
            deck = next((d for d in (hit[1]["decks"] if hit else []) if d.get("id") == deck_id), deck)
        if not deck:
            return {"ok": False, "msg": "Escolha uma comp."}
        traits = []
        for t in sorted(deck.get("traits") or [], key=lambda t: -(t.get("style") or 0)):
            core_ = re.sub(r"^(TFT\d+_|DA_\d+_|DA_)", "", str(t.get("key", "")))
            core_ = re.sub(r"\d+$", "", core_)
            if core_ and (t.get("style") or 0) > 0:
                traits.append(core_.lower())
        tier_pt = {"silver": "Prata", "gold": "Ouro", "prism": "Prismático", "prismatic": "Prismático"}
        found = []
        for a in augs:
            api = str(a.get("apiName", "")).lower()
            hit_t = next((t for t in traits if t and (t in api or (len(t) > 4 and t.rstrip("s") in api))), None)
            if hit_t:
                found.append({"name": a.get("name"), "desc": re.sub(r"<[^>]+>", " ", str(a.get("desc") or "")).strip(),
                              "tier": tier_pt.get(str(a.get("tier")).lower(), a.get("tier")), "img": a.get("imageUrl"),
                              "trait": hit_t, "rank": traits.index(hit_t)})
        found.sort(key=lambda a: (a["rank"], {"Prismático": 0, "Ouro": 1, "Prata": 2}.get(a["tier"], 3)))
        return {"ok": True, "augments": found[:12]}

    def tft_overlay_state(self):
        deck, meta = self._tft_deck()
        st = self._shop.state
        names = {}
        if deck:
            for u in deck.get("units", []):
                names[u["key"]] = self.tft_unit_name(u["key"])
            for phase in ("early", "middle"):
                for u in (deck.get(phase) or {}).get("units", []):
                    names[u["characterId"]] = self.tft_unit_name(u["characterId"])
        return {
            "deck": deck, "names": names, "items": (meta or {}).get("items", {}), "set": (meta or {}).get("set"), "imgBase": self._images.base,
            "recipes": (meta or {}).get("recipes", {}), "components": (meta or {}).get("components", {}),
            "decks": [{"id": d.get("id"), "name": (d.get("name") or {}).get("pt_BR") or (d.get("name") or {}).get("en_US"),
                       "tier": (d.get("stat") or {}).get("opTier")} for d in (meta or {}).get("decks", [])],
            "owned": sorted(self._tft_owned), "inGame": self._tft_in_game, "gameFound": self._game_found,
            "ownedNames": sorted({self.tft_unit_name(k) for k in self._tft_owned}),
            "suggest": self._tft_suggest(),
            "phase": self._phase,
            "level": st.get("level"),
            "theme": self._cfg.get("theme", "padrao"),
            "palette": {k: v for k, v in (self._cfg.get("skin_palette") or {}).items() if k.startswith("--")}
            if self._cfg.get("theme") == "skin" else None,
            "shop": {"running": st.get("running"), "error": st.get("error"), "updated": st.get("updated"),
                     "slots": [{**s, "unit": None if str(s.get("unit") or "").startswith("LOL:") else s.get("unit"),
                                "name": s.get("name") or (names.get(s["unit"]) if s.get("unit") else None)}
                               for s in st.get("slots", [])]},
            "options": {"auto": bool(self._cfg.get("tft_auto_overlay", True)),
                        "shop": bool(self._cfg.get("tft_shop_reader", True)),
                        "markGame": bool(self._cfg.get("tft_mark_game", True)),
                        "offset": float(self._cfg.get("shop_offset", 0.0))},
        }

    # ---- assistente durante a partida (Summoner's Rift) -----------------------------
    def _assist_on_start(self):
        for _ in range(60):  # a API do jogo só responde quando a partida carrega
            if livegame.fetch():
                self.open_assist()
                return
            time.sleep(3)

    def _assist_build(self, champ_name, position):
        cid = self._id(champ_name)
        pos = {"TOP": "top", "JUNGLE": "jungle", "MIDDLE": "middle", "BOTTOM": "bottom", "UTILITY": "utility"}.get(str(position).upper())
        key = (cid, pos)
        cache = getattr(self, "_assist_bcache", {})
        self._assist_bcache = cache
        if key in cache:
            return cache[key]
        build = None
        if cid is not None and pos:
            try:
                d = self._opgg.champion_page(cid, pos)
                core_ = (d.get("core_list") or [{}])[0].get("items") or []
                nxt = [[i["id"] for i in (e.get("items") or [])] for k in ("fourth_list", "fifth_list", "sixth_list") for e in (d.get(k) or [])[:2]]
                names = {i["id"]: i["name"] for k in ("core_list", "fourth_list", "fifth_list", "sixth_list") for e in (d.get(k) or []) for i in e.get("items") or []}
                build = {"core": [i["id"] for i in core_], "next": nxt, "names": names}
            except (opgg.OPGGError, urllib.error.URLError, OSError, ValueError, KeyError, IndexError):
                build = None
        cache[key] = build
        return build

    def assist_state(self):
        """Estado do assistente da partida (chamado pela janelinha a cada 2 s)."""
        d = livegame.fetch()
        if not d:
            return {"ok": False, "msg": "Esperando uma partida de Summoner's Rift começar."}
        act = d.get("activePlayer") or {}
        me = next((p for p in d.get("allPlayers") or [] if livegame._name(p) == livegame._name(act)), {})
        build = self._assist_build(me.get("championName"), me.get("position"))
        cid = self._id(me.get("championName") or "")
        tags = (self._champs.get(cid) or {}).get("tags") or ["Fighter"]
        cls = next((t for t in tags if t in self.COUNTER_ITEMS["AP"]), "Fighter")
        names = self._items_info()
        counter = {"AP": self.COUNTER_ITEMS["AP"][cls], "AD": self.COUNTER_ITEMS["AD"][cls], "names": names,
                   "dmg_of": {p.get("championName"): self._dmg(self._id(p.get("championName") or "")) for p in d.get("allPlayers") or []}}
        st = livegame.compute(d, build, counter, self._item_tree())
        if not st:
            return {"ok": False, "msg": "Lendo a partida…"}
        for side in ("allies", "enemies"):
            for p in st[side]:
                p["alias"] = self._alias(p["champ"]) or ""
        # a previsão do confronto antes da partida (taxa de vitória do OP.GG) para comparar com o que está acontecendo
        if st.get("lane"):
            pos = {"TOP": "top", "JUNGLE": "jungle", "MIDDLE": "middle", "BOTTOM": "bottom", "UTILITY": "utility"}.get(str(st.get("position")).upper())
            oid = self._id(st["lane"]["opp"] or "")
            try:
                with self._opgg._lock:
                    entry = self._opgg.cache["matchups"].get(f"{cid}:{pos}") or {}
                vs = (entry.get("vs") or {}).get(str(oid)) or (entry.get("vs") or {}).get(oid)
                if vs and vs[0] >= 100:
                    st["lane"]["pred"] = round(vs[1] / vs[0] * 100, 1)
                    st["lane"]["predGames"] = vs[0]
            except Exception:
                core.log_swallowed()
        return {"ok": True, **st, "theme": self._cfg.get("theme", "padrao"),
                "palette": {k: v for k, v in (self._cfg.get("skin_palette") or {}).items() if k.startswith("--")}
                if self._cfg.get("theme") == "skin" else None, "imgBase": self._images.base,
                "auto": bool(self._cfg.get("assist_auto", True))}

    def tab_down(self):
        """Tab apertado com o jogo em primeiro plano (para mostrar o placar de ouro na janelinha)."""
        if os.name != "nt":
            return False
        try:
            import ctypes
            u = ctypes.windll.user32
            if not (u.GetAsyncKeyState(0x09) & 0x8000):
                return False
            hwnd = u.GetForegroundWindow()
            buf = ctypes.create_unicode_buffer(256)
            u.GetWindowTextW(hwnd, buf, 256)
            return buf.value.startswith("League of Legends (TM)")
        except Exception:
            core.log_swallowed()
            return False

    def set_assist_auto(self, on):
        with self._lock:
            self._cfg["assist_auto"] = bool(on)
            self._save()
        return True

    def open_assist(self):
        """Janelinha do assistente, por cima do jogo."""
        win = getattr(self, "_assist_win", None)
        if win is not None:
            try:
                win.show(); win.restore()
                return True
            except Exception:
                core.log_swallowed()
                self._assist_win = None
        try:
            import ctypes
            sw = ctypes.windll.user32.GetSystemMetrics(0) if os.name == "nt" else 1920
        except Exception:
            core.log_swallowed()
            sw = 1920
        win = webview.create_window("LoL Pick Helper - Partida", url=core.resource_path(os.path.join("ui", "assist.html")), js_api=self,
                                    width=460, height=760, x=max(0, sw - 490), y=60, on_top=True, frameless=True, easy_drag=True,
                                    min_size=(400, 300), background_color="#050E1A")
        self._assist_w, self._assist_h = 460, 760
        win.events.closed += lambda: setattr(self, "_assist_win", None)
        self._assist_win = win
        return True

    def close_assist(self):
        win = getattr(self, "_assist_win", None)
        if win is not None:
            try:
                win.destroy()
            except Exception:
                core.log_swallowed()
            self._assist_win = None
        return True

    def minimize_assist(self):
        win = getattr(self, "_assist_win", None)
        if win is not None:
            try:
                win.minimize()
            except Exception:
                core.log_swallowed()
        return True

    def open_tft_overlay(self):
        """Abre a janela pequena da comp, sempre por cima do jogo."""
        try:
            self._opgg.tft_meta()
        except Exception:
            core.log_swallowed()
        if self._overlay_win is not None:
            try:
                self._overlay_win.show()
                self._overlay_win.restore()
                return True
            except Exception:
                core.log_swallowed()
                self._overlay_win = None
        try:
            import ctypes
            sw = ctypes.windll.user32.GetSystemMetrics(0) if os.name == "nt" else 1920
        except Exception:
            core.log_swallowed()
            sw = 1920
        win = webview.create_window(
            "LoL Pick Helper - TFT", url=core.resource_path(os.path.join("ui", "overlay.html")), js_api=self,
            width=360, height=640, x=max(0, sw - 390), y=70, on_top=True, frameless=True, easy_drag=True,
            min_size=(300, 360), background_color="#050E1A")
        win.events.closed += lambda: setattr(self, "_overlay_win", None)
        self._overlay_win = win
        return True

    def tft_overlay_size(self, detailed):
        """Janela do TFT compacta ou detalhada (com os tabuleiros de cada nível)."""
        win = self._overlay_win
        if win is None:
            return False
        try:
            import ctypes
            sw = ctypes.windll.user32.GetSystemMetrics(0) if os.name == "nt" else 1920
        except Exception:
            core.log_swallowed()
            sw = 1920
        wdt, hgt = (1040, 760) if detailed else (360, 640)
        try:
            win.move(max(0, sw - wdt - 30), 70)
            win.resize(wdt, hgt)
        except Exception:
            core.log_swallowed()
            return False

        def nudge():
            # o WebView2 às vezes não redesenha depois de encolher a janela: um ajuste de 1 px força o redesenho
            time.sleep(0.15)
            try:
                win.resize(wdt + 1, hgt)
                time.sleep(0.06)
                win.resize(wdt, hgt)
                win.evaluate_js("window.__relayout && window.__relayout()")
            except Exception:
                core.log_swallowed()
        threading.Thread(target=nudge, daemon=True).start()
        return True

    def minimize_tft_overlay(self):
        if self._overlay_win is not None:
            try:
                self._overlay_win.minimize()
                return True
            except Exception:
                core.log_swallowed()
                return False
        return False

    def close_tft_overlay(self):
        if self._overlay_win is not None:
            try:
                self._overlay_win.destroy()
            except Exception:
                core.log_swallowed()
            self._overlay_win = None
        return True

    def refresh_opgg(self):
        self._opgg.expire()
        self._prefetch()
        return True

    def start_stats(self, kind):
        with self._lock:
            if self._stats_thread and self._stats_thread.is_alive():
                return {"ok": False, "msg": "Já existe uma coleta em andamento."}
            cfg = self._cfg
            if kind == "collect" and not cfg.get("api_key"):
                return {"ok": False, "msg": "Para baixar partidas você precisa de uma chave da API da Riot."}
            self._stats_stop = threading.Event()
            limits = cfg.get("rate_limits") or stats.DEV_KEY_LIMITS
            if kind == "collect":
                fn = stats.collect_high_elo
                args = (self._q, self._stats_stop, cfg["api_key"], cfg["region"],
                        stats.SAMPLES.get(cfg["sample"], ["challenger", "grandmaster"]),
                        cfg["collect_target"], limits)
            else:
                fn = stats.import_my_history
                args = (self._q, self._stats_stop, cfg.get("api_key", ""), cfg["region"], cfg.get("riot_id", ""),
                        cfg.get("install_dir", ""), limits)
            self._stats_state.update(busy=True, progress=0.0, msg="Começando…", error=None)
            self._stats_rev += 1
            self._stats_thread = threading.Thread(target=fn, args=args, daemon=True)
            self._stats_thread.start()
            return {"ok": True}

    def stop_stats(self):
        self._stats_stop.set()
        return True

    def clear_stats(self):
        with self._lock:
            if self._stats_thread and self._stats_thread.is_alive():
                return {"ok": False, "msg": "Pare a coleta antes de apagar."}
            self._db.clear()
            self._stats_rev += 1
            return {"ok": True}

    def browse_folder(self):
        if self._window is None:
            return None
        result = self._window.create_file_dialog(webview.FOLDER_DIALOG)
        return os.path.normpath(result[0]) if result else None

    def copy_text(self, text):
        """Copia um texto para a área de transferência do Windows."""
        text = str(text or "")
        try:
            if os.name == "nt":
                subprocess.run(["clip"], input=text.encode("utf-16le"), check=True,
                               creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
                return True
            return False  # fora do Windows (não usamos o tkinter aqui: ele derruba o programa se for apagado em outra thread)
        except Exception:
            core.log_swallowed()
            return False

    def tft_team_code(self, deck_id=None):
        """Código do Planejador de Time do TFT para a comp (para colar no jogo)."""
        deck, meta = self._tft_deck()
        if deck_id:
            deck = next((d for d in (meta or {}).get("decks", []) if d.get("id") == deck_id), deck)
        code = (deck or {}).get("teamCode")
        if not code:
            return {"ok": False, "msg": "O OP.GG não mandou o código dessa comp."}
        return {"ok": self.copy_text(code), "code": code}

    # ---- comunidade: feedback, login e builds -------------------------------
    def _cm(self, fn, *a):
        try:
            return {"ok": True, "data": fn(*a)}
        except community.CommunityError as e:
            return {"ok": False, "msg": str(e)}
        except Exception as e:
            core.log_error("comunidade")
            return {"ok": False, "msg": f"Erro inesperado ({e})."}

    SR_SPELLS = (4, 14, 12, 6, 7, 3, 21, 1, 11)

    def community_state(self):
        sp = self._extras.get("spells", {})
        return {"enabled": community.enabled(), "user": self._community.user(),
                "spells": [{"id": i, "name": (sp.get(i) or {}).get("name", str(i))} for i in self.SR_SPELLS]}

    def log_text(self):
        """Fim do registro de erros (log.txt), sem o nome do usuário do Windows."""
        return core.log_tail()

    def copy_log(self):
        text = core.log_tail()
        return {"ok": bool(text) and self.copy_text(text), "empty": not text}

    def feedback_send(self, kind, text, context=None, with_log=False):
        """Manda o feedback. Sem a comunidade configurada, abre o formulário do GitHub já preenchido."""
        context = dict(context or {})
        if with_log:
            # o formulário do GitHub vai pela URL, que tem limite de tamanho: lá vai só o finalzinho
            context["log"] = core.log_tail(1500 if not community.enabled() else 6000)
        if not community.enabled():
            webbrowser.open(community.github_issue_url(kind, str(text or ""), context))
            return {"ok": True, "github": True}
        return self._cm(self._community.send_feedback, kind, text, context)

    def community_login(self, provider):
        r = self._cm(self._community.login_url, provider, self._images.base + "/auth/callback")
        if r["ok"]:
            webbrowser.open(r["data"])
        return r

    def community_logout(self):
        self._community.logout()
        return {"ok": True}

    def builds_list(self, champion=None, sort="votes", mine=False):
        r = self._cm(self._community.list_builds, self._canon(champion) if champion else None, sort, 60, bool(mine))
        if r["ok"]:
            for b in r["data"]:
                b.update({k: v for k, v in self._champ_obj(b["champion"]).items() if k != "name"})
        return r

    def build_save(self, build):
        build = dict(build or {})
        build["champion"] = self._canon(build.get("champion") or "")
        build.setdefault("patch", ".".join(str(self._dd_version or "").split(".")[:2]))
        return self._cm(self._community.save_build, build)

    def build_delete(self, build_id):
        return self._cm(self._community.delete_build, str(build_id))

    def build_vote(self, build_id, value):
        return self._cm(self._community.vote, str(build_id), int(value))

    def build_report(self, build_id, reason=""):
        return self._cm(self._community.report_build, str(build_id), str(reason or ""))

    def open_url(self, url):
        if str(url).startswith("https://"):
            webbrowser.open(url)
        return True

    # ---- opções extras das Configurações ------------------------------------
    RUN_KEY = r"Software\Microsoft\Windows\CurrentVersion\Run"
    PREF_KEYS = {"focus_on_select": bool, "start_view": str, "update_notify": bool, "start_minimized": bool}

    def _startup_cmd(self):
        """Comando para abrir o programa com o Windows (só na versão instalada)."""
        if getattr(sys, "frozen", False):
            return f'"{sys.executable}" --minimized'
        return None

    def prefs_get(self):
        on = False
        if os.name == "nt":
            try:
                import winreg
                with winreg.OpenKey(winreg.HKEY_CURRENT_USER, self.RUN_KEY) as k:
                    on = bool(winreg.QueryValueEx(k, "LoLPickHelper")[0])
            except OSError:
                on = False
        return {"startWithWindows": on, "startAvailable": bool(self._startup_cmd()) and os.name == "nt",
                "focusOnSelect": self._cfg.get("focus_on_select", True), "startView": self._cfg.get("start_view", "live"),
                "updateNotify": self._cfg.get("update_notify", True), "startMinimized": self._cfg.get("start_minimized", False),
                "hotkey": self._cfg.get("hotkey", "Ctrl+Shift+L"), "hotkeyOn": self._cfg.get("hotkey_on", True),
                "hotkeyError": getattr(self, "_hk_error", None),
                "cacheMB": round(self._dir_size(os.path.join(core.data_dir(), "images")) / 1048576, 1)}

    def set_pref(self, key, value):
        kind = self.PREF_KEYS.get(key)
        if not kind:
            return False
        with self._lock:
            self._cfg[key] = kind(value)
            self._save()
        return True

    def set_start_with_windows(self, on):
        cmd = self._startup_cmd()
        if os.name != "nt" or not cmd:
            return {"ok": False, "msg": "Só funciona na versão instalada do programa."}
        import winreg
        try:
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, self.RUN_KEY, 0, winreg.KEY_SET_VALUE) as k:
                if on:
                    winreg.SetValueEx(k, "LoLPickHelper", 0, winreg.REG_SZ, cmd)
                else:
                    try:
                        winreg.DeleteValue(k, "LoLPickHelper")
                    except FileNotFoundError:
                        pass
        except OSError as e:
            return {"ok": False, "msg": f"O Windows não deixou mudar ({e.__class__.__name__})."}
        return {"ok": True}

    @staticmethod
    def _dir_size(path):
        total = 0
        for root, _, files in os.walk(path):
            for f in files:
                try:
                    total += os.path.getsize(os.path.join(root, f))
                except OSError:
                    pass
        return total

    def clear_image_cache(self):
        """Apaga as imagens guardadas (elas voltam a ser baixadas quando aparecerem)."""
        import shutil
        path = os.path.join(core.data_dir(), "images")
        before = self._dir_size(path)
        shutil.rmtree(path, ignore_errors=True)
        os.makedirs(path, exist_ok=True)
        return {"ok": True, "freedMB": round((before - self._dir_size(path)) / 1048576, 1)}

    BACKUP_KEYS = ("pool", "matchups", "weights", "riot_id", "region", "theme", "fx", "sound_vol", "bg_champ", "bg_skin",
                   "bg_skin_name", "skin_palette", "tft_saved", "hidden_auto", "auto_pool", "count_normals", "always_on_top",
                   "assist_auto", "focus_on_select", "start_view", "update_notify", "hotkey", "hotkey_on")

    def export_backup(self):
        """Salva a sua lista, os ajustes e as preferências num arquivo (sem chaves de API)."""
        res = self._window.create_file_dialog(webview.SAVE_DIALOG, save_filename="lol-pick-helper-backup.json",
                                              file_types=("Backup (*.json)",))
        if not res:
            return {"ok": False, "cancel": True}
        path = res if isinstance(res, str) else res[0]
        data = {"app": "LoLPickHelper", "version": core.APP_VERSION, "settings": {k: self._cfg[k] for k in self.BACKUP_KEYS if k in self._cfg}}
        try:
            with open(path, "w", encoding="utf-8") as f:
                json.dump(data, f, ensure_ascii=False, indent=1)
        except OSError as e:
            return {"ok": False, "msg": f"Não consegui salvar o arquivo ({e.__class__.__name__})."}
        return {"ok": True, "path": path}

    def import_backup(self):
        res = self._window.create_file_dialog(webview.OPEN_DIALOG, file_types=("Backup (*.json)",))
        if not res:
            return {"ok": False, "cancel": True}
        try:
            with open(res[0], encoding="utf-8") as f:
                data = json.load(f)
            settings = data["settings"] if data.get("app") == "LoLPickHelper" else None
        except (OSError, ValueError, KeyError, TypeError):
            settings = None
        if not isinstance(settings, dict):
            return {"ok": False, "msg": "Esse arquivo não é um backup do LoL Pick Helper."}
        with self._lock:
            self._cfg.update({k: v for k, v in settings.items() if k in self.BACKUP_KEYS})
            self._save()
        return {"ok": True}

    def check_update_now(self):
        self._check_update_once()
        u = self._update
        return {"ok": True, "available": bool(u), "version": (u or {}).get("version"), "current": core.APP_VERSION}

    def open_data_dir(self):
        path = core.data_dir()
        if os.name == "nt":
            os.startfile(path)
        else:
            subprocess.Popen(["open" if sys.platform == "darwin" else "xdg-open", path])
        return True

    def shutdown(self):
        self._stop.set()
        self._stats_stop.set()
        self._shop.stop()
        self.close_tft_overlay()
        try:
            shop.shutdown_overlay()
        except Exception:
            core.log_swallowed()


def run():
    backend = Backend()
    start_min = "--minimized" in sys.argv or bool(backend._cfg.get("start_minimized"))
    window = webview.create_window(
        core.APP_NAME, url=core.resource_path(os.path.join("ui", "index.html")), js_api=backend,
        width=420 if backend._cfg.get("compact") else 1080, height=680 if backend._cfg.get("compact") else 760,
        min_size=(380, 520), background_color="#010A13",
        on_top=bool(backend._cfg.get("always_on_top", True)),
        # aberto junto com o Windows (ou com a opção ligada): começa minimizado e vem para a frente na seleção
        minimized=start_min,
    )
    backend._window = window
    backend._start_hotkey()
    if start_min:
        backend._win_state = "minimized"
    window.events.closed += backend.shutdown

    def _state(st):
        if st == "minimized":
            backend._win_before_min = getattr(backend, "_win_state", "normal")
        backend._win_state = st
    for ev, st in (("minimized", "minimized"), ("maximized", "maximized"), ("restored", "normal")):
        try:
            getattr(window.events, ev).__iadd__(lambda st=st: _state(st))
        except AttributeError:
            pass
    webview.start(gui="edgechromium" if os.name == "nt" else None)
