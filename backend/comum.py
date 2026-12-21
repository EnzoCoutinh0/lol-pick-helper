"""Peças comuns do backend: cache de imagens, paleta da skin e texto dos itens."""
import html
import http.server
import os
import re
import threading
import time
import urllib.error
import urllib.request
import urllib.parse

import core
import community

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
        self._missing = {}  # (tipo, nome) -> quando falhou
        cache = self

        class Handler(http.server.BaseHTTPRequestHandler):
            def log_message(self, *a):
                pass

            def do_GET(self):
                if self.path.startswith("/auth/callback"):
                    if not getattr(cache.backend._community, "_pending", None):  # nenhum login em andamento
                        self.send_response(404)
                        self.end_headers()
                        return
                    q = urllib.parse.parse_qs(urllib.parse.urlparse(self.path).query)
                    code, err = (q.get("code") or [""])[0], (q.get("error_description") or q.get("error") or [""])[0]
                    ok, msg = False, err or "O login não voltou com um código."
                    if code:
                        try:
                            u = cache.backend._community.finish_login(code, (q.get("state") or [""])[0])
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

        threading.Thread(target=self._trim, daemon=True).start()
        self.server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        self.base = f"http://127.0.0.1:{self.server.server_address[1]}"
        threading.Thread(target=self.server.serve_forever, daemon=True).start()

    MAX_BYTES, KEEP_BYTES = 600 * 1024 * 1024, 450 * 1024 * 1024

    def _trim(self):
        """Cache de imagens com limite: passando de 600 MB, apaga as menos usadas até 450 MB."""
        try:
            files = []
            for root, _dirs, names in os.walk(self.dir):
                for n in names:
                    p = os.path.join(root, n)
                    try:
                        st = os.stat(p)
                    except OSError:
                        continue
                    files.append((st.st_atime, st.st_size, p))
            total = sum(f[1] for f in files)
            if total <= self.MAX_BYTES:
                return
            for _t, size, p in sorted(files):
                try:
                    os.remove(p)
                    total -= size
                except OSError:
                    continue
                if total <= self.KEEP_BYTES:
                    break
            log.info("cache de imagens reduzido para %d MB", total // 1048576)
        except Exception:
            core.log_swallowed()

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
        if time.time() - self._missing.get((kind, alias), 0) < 600:
            return None  # não existe em lugar nenhum: não tenta de novo por 10 min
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
            offline = False  # só lembra "não existe" quando todos os endereços responderam 404
            for url in ([] if data else urls):
                for _attempt in range(2):
                    try:
                        data = self._download(url)
                        break
                    except urllib.error.HTTPError as e:
                        if e.code == 404:
                            break
                        offline = True
                    except (urllib.error.URLError, OSError):
                        offline = True
                if data:
                    break
            if data:
                os.makedirs(os.path.dirname(path), exist_ok=True)
                tmp = path + ".tmp"
                with open(tmp, "wb") as f:
                    f.write(data)
                os.replace(tmp, path)
                self._missing.pop((kind, alias), None)
            elif not offline:
                self._missing[(kind, alias)] = time.time()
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
