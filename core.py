"""
Lógica do LoL Pick Helper: configuração, recomendação e leitura do cliente.

O programa só LÊ a seleção de campeões pela API local do cliente (LCU).
Ele nunca escolhe, declara ou trava campeões.
"""
import base64
import json
import logging
import logging.handlers
import os
import re
import shutil
import ssl
import subprocess
import sys
import threading
import time
import urllib.error
import urllib.request

APP_NAME = "LoL Pick Helper"
APP_VERSION = "6.2.5"
SITE_URL = "https://enzocoutinh0.github.io/lol-pick-helper"  # site do programa (GitHub Pages)
UPDATE_REPO = "EnzoCoutinh0/lol-pick-helper"  # onde as versões novas são publicadas

POSITIONS = [("top", "Top"), ("jungle", "Jungle"), ("middle", "Mid"), ("bottom", "ADC"), ("utility", "Suporte")]
POS_LABEL = dict(POSITIONS)
POS_ALIASES = {
    "top": "top",
    "jungle": "jungle", "jg": "jungle", "jungler": "jungle", "selva": "jungle",
    "mid": "middle", "middle": "middle", "meio": "middle",
    "adc": "bottom", "bot": "bottom", "bottom": "bottom",
    "sup": "utility", "support": "utility", "suporte": "utility", "utility": "utility",
}

DEFAULT_INSTALL_DIRS = [
    r"C:\Riot Games\League of Legends",
    r"D:\Riot Games\League of Legends",
    r"E:\Riot Games\League of Legends",
    "/Applications/League of Legends.app/Contents/LoL",
]


# filas do Summoner's Rift que contam como partida "normal" do programa:
# 400 escolha alternada, 420 solo/duo, 430 às cegas, 440 flex, 480 Escolha Rápida (Swiftplay), 490 Quickplay
SR_QUEUES = frozenset({400, 420, 430, 440, 480, 490})

MAX_CHAMPION_ID = 3000  # acima disso são versões especiais de modos de jogo (ex.: 60039 "Jade_Irelia")


def is_real_champion(cid):
    try:
        return 0 < int(cid) < MAX_CHAMPION_ID
    except (TypeError, ValueError):
        return False


def norm(name):
    """'Kai'Sa' -> 'kaisa', 'Dr. Mundo' -> 'drmundo'"""
    return re.sub(r"[^a-z0-9]", "", str(name).lower())


# --------------------------------------------------------------------------
# Arquivos do usuário (ficam em %APPDATA%\LoLPickHelper, não na pasta do programa)
# --------------------------------------------------------------------------
def data_dir():
    base = os.environ.get("APPDATA") or os.path.join(os.path.expanduser("~"), ".config")
    d = os.path.join(base, "LoLPickHelper")
    os.makedirs(d, exist_ok=True)
    return d


# --------------------------------------------------------------------------
# Registro de erros (log.txt na pasta de dados, até 3 arquivos de 1 MB)
# --------------------------------------------------------------------------
log = logging.getLogger("lolpick")
LOG_FILE = "log.txt"
_log_lock = threading.Lock()
_log_seen = {}  # (arquivo, linha, tipo do erro) -> última vez registrado
LOG_REPEAT_SECONDS = 600


def setup_logging():
    """Liga o registro em log.txt. Pode ser chamada mais de uma vez."""
    with _log_lock:
        if getattr(setup_logging, "done", False):
            return
        setup_logging.done = True
    log.setLevel(logging.INFO)
    log.propagate = False
    try:
        h = logging.handlers.RotatingFileHandler(os.path.join(data_dir(), LOG_FILE), maxBytes=1024 * 1024,
                                                 backupCount=2, encoding="utf-8", delay=True)
    except OSError:
        return
    h.setFormatter(logging.Formatter(f"%(asctime)s v{APP_VERSION} %(levelname)s %(threadName)s: %(message)s",
                                     "%Y-%m-%d %H:%M:%S"))
    log.addHandler(h)
    # erros do pywebview/WebView2 (janela em branco, falha ao iniciar): sem isto iam para um console que não existe
    pw = logging.getLogger("pywebview")
    pw.setLevel(logging.INFO)
    pw.addHandler(h)


def log_error(where=""):
    """Registra o erro que está sendo tratado agora (chame dentro de um except)."""
    setup_logging()
    try:
        log.error("%s", where or "erro", exc_info=True)
    except Exception:  # registrar nunca pode derrubar o programa
        pass


def log_swallowed():
    """Para os except que seguem em frente (sem internet, cliente fechado, dado faltando...).

    Registra o erro com o lugar onde aconteceu, mas no máximo uma vez a cada 10 minutos por lugar e
    tipo de erro, para um laço que roda toda hora não encher o arquivo.
    """
    try:
        exc = sys.exc_info()[1]
        f = sys._getframe(1)
        key = (f.f_code.co_filename, f.f_lineno, type(exc).__name__)
        now = time.time()
        with _log_lock:
            if now - _log_seen.get(key, 0) < LOG_REPEAT_SECONDS:
                return
            _log_seen[key] = now
        setup_logging()
        log.warning("%s (%s:%d) seguiu em frente depois de %s: %s", f.f_code.co_name,
                    os.path.basename(f.f_code.co_filename), f.f_lineno, type(exc).__name__, exc,
                    exc_info=exc is not None)
    except Exception:
        pass


def log_tail(max_chars=6000):
    """Fim do log.txt para mandar junto com um relato de problema, sem o nome do usuário do Windows."""
    try:
        with open(os.path.join(data_dir(), LOG_FILE), encoding="utf-8", errors="replace") as f:
            f.seek(0, os.SEEK_END)
            f.seek(max(0, f.tell() - max_chars * 2))
            text = f.read()[-max_chars:]
    except OSError:
        return ""
    home = os.path.expanduser("~")
    if home and home not in ("~", "/"):
        text = text.replace(home, "%USERPROFILE%")
    text = re.sub(r"RGAPI-[0-9a-fA-F-]{8,}", "RGAPI-<chave>", text)  # chave da Riot, se aparecer
    try:
        with open(config_path(), encoding="utf-8") as f:
            rid = str(json.load(f).get("riot_id") or "")
        if rid:
            text = text.replace(rid, "<riot id>").replace(rid.split("#")[0], "<riot id>")
    except (OSError, ValueError, AttributeError):
        pass
    return re.sub(r"(?i)([a-z]:\\users\\)[^\\\s]+", r"\1<usuario>", text)


def resource_path(name):
    base = getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__)))
    return os.path.join(base, name)


def config_path():
    return os.path.join(data_dir(), "config.json")


def _write_json(path, data, indent=None):
    """Grava JSON sem risco de deixar o arquivo pela metade (escreve num .tmp e troca)."""
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=indent)
    os.replace(tmp, path)


def switch_account(path, data, puuid, blank):
    """Troca de conta sem apagar nada: guarda `data` num arquivo da conta antiga e devolve os dados
    salvos da conta `puuid` (ou `blank`). Cada conta tem o seu arquivo ao lado de `path`."""
    base, ext = os.path.splitext(path)
    per = lambda p: f"{base}_{str(p)[:16]}{ext}"
    old = (data or {}).get("puuid")
    if old and data.get("games"):
        try:
            _write_json(per(old), data)
        except OSError:
            log_swallowed()
    fresh = dict(blank, puuid=puuid)
    try:
        with open(per(puuid), encoding="utf-8") as f:
            saved = json.load(f)
        if isinstance(saved, dict) and saved.get("puuid") == puuid:
            fresh.update(saved)
    except (OSError, ValueError):
        pass
    return fresh


def load_config():
    path = config_path()
    if not os.path.isfile(path):
        shutil.copyfile(resource_path("default_config.json"), path)
    try:
        with open(path, encoding="utf-8") as f:
            cfg = json.load(f)
    except (OSError, ValueError):
        # arquivo corrompido: guarda uma cópia e recomeça do padrão
        shutil.copyfile(path, path + ".corrompido-" + time.strftime("%Y%m%d-%H%M%S"))
        with open(resource_path("default_config.json"), encoding="utf-8") as f:
            cfg = json.load(f)

    if not isinstance(cfg, dict):  # arquivo válido, mas não é um objeto: recomeça do padrão
        with open(resource_path("default_config.json"), encoding="utf-8") as f:
            cfg = json.load(f)
    cfg["pool"] = normalize_pool(cfg.get("pool"))
    for k in SECRET_KEYS:
        cfg[k] = unprotect_secret(cfg.get(k) or "")
    cfg.setdefault("matchups", {})
    cfg.setdefault("weights", {"comfort": 1.0, "matchup": 1.0})
    cfg.setdefault("install_dir", "")
    cfg.setdefault("always_on_top", False)
    cfg.setdefault("api_key", "")
    cfg.setdefault("region", "br1")
    cfg.setdefault("riot_id", "")
    cfg.setdefault("stats_source", "opgg")
    cfg.setdefault("auto_pool", True)
    if not cfg.get("migrated_625"):
        # a opção vinha ligada nas versões antigas e ficou salva sem ninguém ter escolhido: cobria o LoL
        cfg["always_on_top"] = False
        cfg["migrated_625"] = True
    if not cfg.get("migrated_35"):
        # sem chave da Riot a fonte "Riot" não baixa nada: volta para o OP.GG e liga a lista automática
        if cfg.get("stats_source") == "riot" and not cfg.get("api_key"):
            cfg["stats_source"] = "opgg"
        cfg["auto_pool"] = True
        for entries in (cfg.get("pool") or {}).values():  # campeões do modelo padrão: saem com os seus reais
            for e in entries:
                if "auto" not in e:
                    e["auto"] = True
        cfg["migrated_35"] = True
    if cfg.get("theme") in (None, "", "hextech"):  # 5.0: tema padrão próprio, sem as cores do cliente do LoL
        cfg["theme"] = "padrao"
    cfg.setdefault("hidden_auto", [])
    cfg.setdefault("sample", "Challenger + Grão-Mestre")
    cfg.setdefault("collect_target", 1000)
    return cfg


def normalize_pool(raw):
    """Lista de campeões por rota num formato seguro: {rota: [{"champ": nome, ...}]}.
    Aceita nomes soltos e rotas com apelidos (mid, adc, sup...); ignora o que não reconhece."""
    pool = {}
    for pos, champs in (raw.items() if isinstance(raw, dict) else ()):
        key = POS_ALIASES.get(str(pos).lower())
        if not key or not isinstance(champs, list):
            continue
        for c in champs:
            e = dict(c) if isinstance(c, dict) else {"champ": c}
            if isinstance(e.get("champ"), str) and e["champ"].strip():
                try:
                    e["comfort"] = max(1, min(5, float(e.get("comfort", 3))))
                except (TypeError, ValueError):
                    e["comfort"] = 3
                pool.setdefault(key, []).append(e)
    return pool


def _dpapi(data, encrypt):
    """Protege bytes com a conta do Windows (DPAPI): só o mesmo usuário no mesmo PC consegue abrir."""
    import ctypes
    from ctypes import wintypes

    class Blob(ctypes.Structure):
        _fields_ = [("cbData", wintypes.DWORD), ("pbData", ctypes.POINTER(ctypes.c_char))]
    buf = ctypes.create_string_buffer(data, len(data))
    src, out = Blob(len(data), ctypes.cast(buf, ctypes.POINTER(ctypes.c_char))), Blob()
    fn = ctypes.windll.crypt32.CryptProtectData if encrypt else ctypes.windll.crypt32.CryptUnprotectData
    if not fn(ctypes.byref(src), None, None, None, None, 0x1, ctypes.byref(out)):  # CRYPTPROTECT_UI_FORBIDDEN
        raise OSError("DPAPI recusou")
    try:
        return ctypes.string_at(out.pbData, out.cbData)
    finally:
        ctypes.windll.kernel32.LocalFree(out.pbData)


SECRET_KEYS = ("api_key",)


def protect_secret(text):
    """Texto -> 'dpapi:...' no Windows (fora dele fica como está)."""
    if not text or os.name != "nt":
        return text
    try:
        return "dpapi:" + base64.b64encode(_dpapi(text.encode("utf-8"), True)).decode()
    except Exception:
        log_swallowed()
        return text


def unprotect_secret(text):
    if not isinstance(text, str) or not text.startswith("dpapi:"):
        return text
    try:
        return _dpapi(base64.b64decode(text[6:]), False).decode("utf-8")
    except Exception:
        log_swallowed()
        return ""


def save_config(cfg):
    """Grava a configuração; a chave da Riot vai protegida pela conta do Windows."""
    disk = dict(cfg)
    for k in SECRET_KEYS:
        disk[k] = protect_secret(disk.get(k) or "")
    _write_json(config_path(), disk, indent=2)


def load_champion_cache():
    """{id: nome} salvo da última vez que o cliente foi conectado."""
    try:
        with open(os.path.join(data_dir(), "champions.json"), encoding="utf-8") as f:
            data = json.load(f)
        return {int(k): v for k, v in data.items() if is_real_champion(k)} if isinstance(data, dict) else {}
    except (OSError, ValueError):
        return {}


def save_champion_cache(id2name):
    try:
        _write_json(os.path.join(data_dir(), "champions.json"), {str(k): v for k, v in id2name.items()})
    except OSError:
        pass


# --------------------------------------------------------------------------
# Recomendação
# --------------------------------------------------------------------------
def pool_champs(cfg, position=None):
    """Campeões da posição; sem posição (ou posição vazia), todos sem repetir."""
    if position and cfg["pool"].get(position):
        return list(cfg["pool"][position])
    seen, out = set(), []
    for champs in cfg["pool"].values():
        for c in champs:
            if norm(c["champ"]) not in seen:
                seen.add(norm(c["champ"]))
                out.append(c)
    return out


def find_matchups(cfg, champ):
    for k, table in cfg["matchups"].items():
        if norm(k) == norm(champ):
            return k, table
    return None, {}


COMFORT_POINTS = 1.5  # cada nível de domínio acima/abaixo de 3 vale 1,5 ponto
MANUAL_POINTS = 2.0   # cada ponto do ajuste manual (-3 a +3) vale 2 pontos


def recommend(cfg, position, enemies, unavailable, stats_fn=None):
    """
    Lista [(nota, campeão, conforto, [motivos], partes)] da melhor para a pior.
    A nota fica na escala de "pontos de chance de vitória": +3 = cerca de 3% a mais.
    stats_fn(campeão, posição, inimigos) -> (pontos, [motivos], partes) vem das estatísticas.
    partes = quanto cada fator somou na nota (já com os pesos).
    """
    w = cfg.get("weights", {})
    wc, wm = float(w.get("comfort", 1.0)), float(w.get("matchup", 1.0))
    results = []
    for entry in pool_champs(cfg, position):
        champ = entry["champ"]
        if norm(champ) in unavailable:
            continue
        comfort = float(entry.get("comfort", 3))
        reasons, matchup = [], 0.0
        parts = {"base": 0.0, "lane": 0.0, "team": 0.0, "me": 0.0, "manual": 0.0, "lane_id": None}
        if stats_fn:
            pts, why, sparts = stats_fn(champ, position, enemies)
            matchup += pts
            reasons += why
            for k, v in sparts.items():
                if k == "lane_id":
                    parts[k] = v
                elif isinstance(v, (int, float)):
                    parts[k] = wm * v
        table = {norm(e): v for e, v in find_matchups(cfg, champ)[1].items()}
        for enemy in enemies:
            v = table.get(norm(enemy))
            if v:
                matchup += v * MANUAL_POINTS
                parts["manual"] += wm * v * MANUAL_POINTS
                reasons.append(f"seu ajuste vs {enemy} {v:+g}")
        parts["comfort"] = wc * (comfort - 3) * COMFORT_POINTS
        score = parts["comfort"] + wm * matchup
        results.append((score, champ, comfort, reasons, parts))
    results.sort(key=lambda r: r[0], reverse=True)
    return results


# --------------------------------------------------------------------------
# Data Dragon (dados oficiais e artes dos campeões)
# --------------------------------------------------------------------------
DDRAGON = "https://ddragon.leagueoflegends.com"
ALIAS_SPECIAL = {"wukong": "MonkeyKing", "nunuwillump": "Nunu", "nunuewillump": "Nunu",
                 "renataglasc": "Renata", "drmundo": "DrMundo"}


def guess_alias(name):
    """Chave do Data Dragon a partir do nome, quando não temos a oficial."""
    n = norm(name)
    if n in ALIAS_SPECIAL:
        return ALIAS_SPECIAL[n]
    words = re.sub(r"[^A-Za-z0-9 ]", "", str(name)).split()
    return "".join(w[:1].upper() + w[1:] for w in words) or str(name)


def fetch_ddragon(lang="pt_BR"):
    """(versão, {id: {"name", "alias"}}) direto do Data Dragon da Riot."""
    with urllib.request.urlopen(f"{DDRAGON}/api/versions.json", timeout=15) as r:
        version = json.loads(r.read().decode("utf-8"))[0]
    with urllib.request.urlopen(f"{DDRAGON}/cdn/{version}/data/{lang}/champion.json", timeout=20) as r:
        data = json.loads(r.read().decode("utf-8"))["data"]
    return version, {int(c["key"]): {"name": c["name"], "alias": c["id"], "tags": c.get("tags", []),
                                     "info": c.get("info", {})}
                     for c in data.values() if is_real_champion(c["key"])}


SHARDS = {
    5008: ("Força Adaptativa", "perk-images/StatMods/StatModsAdaptiveForceIcon.png"),
    5005: ("Velocidade de Ataque", "perk-images/StatMods/StatModsAttackSpeedIcon.png"),
    5007: ("Aceleração de Habilidade", "perk-images/StatMods/StatModsCDRScalingIcon.png"),
    5001: ("Vida Escalável", "perk-images/StatMods/StatModsHealthScalingIcon.png"),
    5011: ("Vida", "perk-images/StatMods/StatModsHealthPlusIcon.png"),
    5010: ("Velocidade de Movimento", "perk-images/StatMods/StatModsMovementSpeedIcon.png"),
    5013: ("Tenacidade e Resistência a Lentidão", "perk-images/StatMods/StatModsTenacityIcon.png"),
    5002: ("Armadura", "perk-images/StatMods/StatModsArmorIcon.png"),
    5003: ("Resistência Mágica", "perk-images/StatMods/StatModsMagicResIcon.png"),
}


def fetch_ddragon_extras(version, lang="pt_BR"):
    """Runas e feitiços: {"runes": {id: {"name","icon"}}, "spells": {id: {"name","image"}}}"""
    with urllib.request.urlopen(f"{DDRAGON}/cdn/{version}/data/{lang}/runesReforged.json", timeout=20) as r:
        trees = json.loads(r.read().decode("utf-8"))
    runes = {}
    for t in trees:
        runes[int(t["id"])] = {"name": t["name"], "icon": t["icon"]}
        for slot in t.get("slots", []):
            for rn in slot.get("runes", []):
                runes[int(rn["id"])] = {"name": rn["name"], "icon": rn["icon"]}
    for sid, (name, icon) in SHARDS.items():
        runes[sid] = {"name": name, "icon": icon}
    with urllib.request.urlopen(f"{DDRAGON}/cdn/{version}/data/{lang}/summoner.json", timeout=20) as r:
        data = json.loads(r.read().decode("utf-8"))["data"]
    spells = {int(s["key"]): {"name": s["name"], "image": s["image"]["full"]} for s in data.values() if str(s.get("key", "")).isdigit()}
    return {"version": version, "runes": runes, "spells": spells}


def load_extras_cache():
    try:
        with open(os.path.join(data_dir(), "ddragon_extras.json"), encoding="utf-8") as f:
            d = json.load(f)
        return {"version": d.get("version"), "runes": {int(k): v for k, v in d.get("runes", {}).items()},
                "spells": {int(k): v for k, v in d.get("spells", {}).items()}}
    except (OSError, ValueError, AttributeError):
        return {"version": None, "runes": {int(k): {"name": n, "icon": i} for k, (n, i) in SHARDS.items()}, "spells": {}}


def save_extras_cache(extras):
    try:
        _write_json(os.path.join(data_dir(), "ddragon_extras.json"),
                    {"version": extras.get("version"),
                     "runes": {str(k): v for k, v in extras.get("runes", {}).items()},
                     "spells": {str(k): v for k, v in extras.get("spells", {}).items()}})
    except OSError:
        pass


def load_ddragon_cache():
    try:
        with open(os.path.join(data_dir(), "ddragon.json"), encoding="utf-8") as f:
            d = json.load(f)
        return d.get("version"), {int(k): v for k, v in d.get("champions", {}).items() if is_real_champion(k)}
    except (OSError, ValueError, AttributeError):
        return None, {}


def save_ddragon_cache(version, champions):
    try:
        _write_json(os.path.join(data_dir(), "ddragon.json"),
                    {"version": version, "champions": {str(k): v for k, v in champions.items()}})
    except OSError:
        pass


# --------------------------------------------------------------------------
# Cliente do LoL (somente leitura)
# --------------------------------------------------------------------------
class LCU:
    def __init__(self, port, password):
        self.base = f"https://127.0.0.1:{port}"
        token = base64.b64encode(f"riot:{password}".encode()).decode()
        self.headers = {"Authorization": f"Basic {token}", "Accept": "application/json"}
        # O cliente usa um certificado próprio em 127.0.0.1; a verificação é
        # desligada só para essa conexão local com o seu próprio cliente.
        self.ctx = ssl.create_default_context()
        self.ctx.check_hostname = False
        self.ctx.verify_mode = ssl.CERT_NONE

    def request(self, method, path, body=None):
        """Chamada que muda algo no cliente (usada só quando você clica num botão)."""
        data = json.dumps(body).encode("utf-8") if body is not None else None
        headers = dict(self.headers, **({"Content-Type": "application/json"} if data else {}))
        req = urllib.request.Request(self.base + path, data=data, headers=headers, method=method)
        with urllib.request.urlopen(req, context=self.ctx, timeout=8) as r:
            raw = r.read()
        return json.loads(raw.decode("utf-8")) if raw.strip() else None

    def get_bytes(self, path):
        req = urllib.request.Request(self.base + path, headers=self.headers)
        try:
            with urllib.request.urlopen(req, context=self.ctx, timeout=5) as r:
                return r.read()
        except urllib.error.HTTPError as e:
            if e.code == 404:  # fora da seleção de campeões
                return None
            raise

    def get(self, path):
        data = self.get_bytes(path)
        return None if data is None else json.loads(data.decode("utf-8"))


def icons_dir():
    d = os.path.join(data_dir(), "icons")
    os.makedirs(d, exist_ok=True)
    return d


def fetch_icons(lcu, champ_ids, q):
    """Baixa do cliente os ícones de campeão que ainda não estão salvos."""
    d, new = icons_dir(), 0
    for cid in champ_ids:
        path = os.path.join(d, f"{cid}.png")
        if os.path.isfile(path):
            continue
        try:
            data = lcu.get_bytes(f"/lol-game-data/assets/v1/champion-icons/{cid}.png")
        except (urllib.error.URLError, OSError):
            return
        if data:
            with open(path, "wb") as f:
                f.write(data)
            new += 1
    if new:
        q.put(("icons", new))


def _from_lockfile(install_dir):
    dirs = ([install_dir] if install_dir else []) + DEFAULT_INSTALL_DIRS
    for d in dirs:
        p = os.path.join(d, "lockfile")
        if os.path.isfile(p):
            try:
                with open(p, encoding="utf-8") as f:
                    parts = f.read().strip().split(":")
                return parts[2], parts[3]
            except (OSError, IndexError):
                pass
    return None


def process_running(exe):
    """True se há um processo com esse nome (Windows, lista rápida sem abrir o PowerShell)."""
    if os.name != "nt":
        return False
    import ctypes
    from ctypes import wintypes

    class Entry(ctypes.Structure):
        _fields_ = [("dwSize", wintypes.DWORD), ("cntUsage", wintypes.DWORD), ("th32ProcessID", wintypes.DWORD),
                    ("th32DefaultHeapID", ctypes.c_size_t), ("th32ModuleID", wintypes.DWORD),
                    ("cntThreads", wintypes.DWORD), ("th32ParentProcessID", wintypes.DWORD),
                    ("pcPriClassBase", ctypes.c_long), ("dwFlags", wintypes.DWORD), ("szExeFile", ctypes.c_wchar * 260)]
    k32 = ctypes.windll.kernel32
    k32.CreateToolhelp32Snapshot.restype = wintypes.HANDLE
    snap = k32.CreateToolhelp32Snapshot(0x2, 0)  # TH32CS_SNAPPROCESS
    if not snap or snap == wintypes.HANDLE(-1).value:
        return True  # não deu para listar: deixa o PowerShell decidir
    try:
        e = Entry()
        e.dwSize = ctypes.sizeof(Entry)
        ok = k32.Process32FirstW(snap, ctypes.byref(e))
        while ok:
            if e.szExeFile.lower() == exe.lower():
                return True
            ok = k32.Process32NextW(snap, ctypes.byref(e))
        return False
    finally:
        k32.CloseHandle(snap)


def _from_process():
    """Lê porta e senha da linha de comando do cliente (Windows)."""
    if os.name != "nt":
        return None
    try:
        if not process_running("LeagueClientUx.exe"):
            return None  # cliente fechado: não abre o PowerShell à toa
    except Exception:
        log_swallowed()
    cmd = ["powershell", "-NoProfile", "-Command",
           "Get-CimInstance Win32_Process -Filter \"name='LeagueClientUx.exe'\" | "
           "Select-Object -ExpandProperty CommandLine"]
    try:
        out = subprocess.run(cmd, capture_output=True, text=True, timeout=15,
                             creationflags=0x08000000).stdout  # CREATE_NO_WINDOW
    except (OSError, subprocess.SubprocessError):
        return None
    port = re.search(r"--app-port=(\d+)", out or "")
    token = re.search(r"--remoting-auth-token=([\w-]+)", out or "")
    return (port.group(1), token.group(1)) if port and token else None


def find_credentials(install_dir="", scan_process=True, stale=()):
    """(porta, senha) do cliente. `stale`: credenciais que já falharam (lockfile velho de um cliente que
    travou): nesse caso lê do processo em vez de insistir no arquivo."""
    creds = _from_lockfile(install_dir)
    if creds and creds not in stale:
        return creds
    return _from_process() if scan_process else None


OTHER_GAME_MODES = {"URF", "ARURF", "ONEFORALL", "NEXUSBLITZ", "ULTBOOK", "STRAWBERRY", "TUTORIAL", "PRACTICETOOL",
                    "DOOMBOTSTEEMO", "FIRSTBLOOD", "SNOWURF", "STARGUARDIAN", "ODYSSEY", "PROJECT"}
OTHER_QUEUES = {900, 1010, 1020, 1300, 1400, 1900}


def detect_mode(gameflow):
    """'sr', 'aram', 'mayhem' (ARAM: Caos), 'arena', 'tft' ou 'other' (modos especiais), pela sessão do cliente."""
    gd = (gameflow or {}).get("gameData") or {}
    q = gd.get("queue") or {}
    mode = str(q.get("gameMode") or ((gameflow or {}).get("map") or {}).get("gameMode") or "").upper()
    desc = f"{q.get('description', '')} {q.get('detailedDescription', '')} {q.get('type', '')}".lower()
    qid = q.get("id")
    if mode == "TFT" or "tft" in desc or "teamfight" in desc:
        return "tft"
    if mode == "CHERRY" or qid in (1700, 1710) or "arena" in desc:
        return "arena"
    if mode == "KIWI" or qid == 2400 or "mayhem" in desc or "caos" in desc:
        return "mayhem"
    if mode == "ARAM" or "aram" in desc:
        return "aram"
    if mode in OTHER_GAME_MODES or qid in OTHER_QUEUES or (isinstance(qid, int) and 1810 <= qid <= 1840):
        return "other"  # URF, Um por Todos, Nexus Blitz, Swarm...: sem recomendação nem assistente de SR
    return "sr"


def parse_session(s, id2name):
    me = s.get("localPlayerCellId")
    my_team = s.get("myTeam", [])
    mine = next((p for p in my_team if p.get("cellId") == me), {})
    name = lambda cid: id2name.get(cid, f"#{cid}")

    cid_of = lambda p: (p.get("championId") or 0) if isinstance(p, dict) else 0
    enemies = [name(cid_of(p)) for p in s.get("theirTeam") or [] if cid_of(p) > 0]
    # inimigo ainda sem campeão confirmado: o cliente às vezes só mostra na ação de pick concluída
    seen = {cid_of(p) for p in s.get("theirTeam") or []}
    my_cells = {p.get("cellId") for p in my_team if isinstance(p, dict)}
    for group in s.get("actions") or []:
        for a in group or []:
            c = (a.get("championId") or 0) if isinstance(a, dict) else 0
            if a.get("type") == "pick" and a.get("completed") and c > 0 and a.get("actorCellId") not in my_cells \
                    and a.get("isAllyAction") is not True and c not in seen:
                seen.add(c)
                enemies.append(name(c))
    allies = [name(cid_of(p)) for p in my_team
              if p.get("cellId") != me and cid_of(p) > 0]

    banned_ids = set()
    bans = s.get("bans") or {}
    banned_ids.update(b for b in (bans.get("myTeamBans") or []) + (bans.get("theirTeamBans") or []) if isinstance(b, int))
    for group in s.get("actions") or []:
        for a in group or []:
            if isinstance(a, dict) and a.get("type") == "ban" and a.get("completed") and (a.get("championId") or 0) > 0:
                banned_ids.add(a["championId"])
    # aliados que já travaram (ação de pick concluída): só esses tiram o campeão de você
    done_cells = {a.get("actorCellId") for group in s.get("actions") or [] for a in group or []
                  if isinstance(a, dict) and a.get("type") == "pick" and a.get("completed")}
    ally_locked = [name(cid_of(p)) for p in my_team if isinstance(p, dict) and p.get("cellId") != me
                   and cid_of(p) > 0 and p.get("cellId") in done_cells]
    my_action, my_locked, action_champ = None, False, 0
    for group in s.get("actions") or []:
        for a in group or []:
            if not isinstance(a, dict):
                continue
            if a.get("actorCellId") == me and a.get("isInProgress") and not a.get("completed"):
                my_action = a.get("type")
            if a.get("actorCellId") == me and a.get("type") == "pick":
                if a.get("completed"):
                    my_locked = True
                if (a.get("championId") or 0) > 0:
                    action_champ = a["championId"]  # o campeão que você está escolhendo agora
    # travado > escolhendo na sua vez > intenção marcada antes da sua vez
    my_champ = mine.get("championId") or action_champ or mine.get("championPickIntent") or 0
    bench_ids = [b.get("championId") if isinstance(b, dict) else b
                 for b in (s.get("benchChampions") or s.get("benchChampionIds") or [])]
    return {
        "phase": ((s.get("timer") or {}).get("phase") or ""),
        "my_champion": name(my_champ) if my_champ and my_champ > 0 else "",
        "bench": [name(b) for b in bench_ids if isinstance(b, int) and b > 0],
        "my_locked": my_locked,
        "my_action": my_action,
        "position": mine.get("assignedPosition") or "",
        "enemies": enemies,
        "allies": allies,
        "ally_locked": ally_locked,
        "ally_positions": {name(cid_of(p)): p.get("assignedPosition") or "" for p in my_team
                           if p.get("cellId") != me and cid_of(p) > 0},
        "banned": sorted(name(c) for c in banned_ids if isinstance(c, int) and c > 0),
        # aliados com o mouse num ban que ainda não confirmaram (para não sugerir o mesmo ban)
        "ally_ban_hovers": [name(a["championId"]) for group in s.get("actions") or [] for a in group or []
                            if isinstance(a, dict) and a.get("type") == "ban" and not a.get("completed")
                            and a.get("actorCellId") in my_cells and a.get("actorCellId") != me
                            and isinstance(a.get("championId"), int) and a["championId"] > 0
                            and a["championId"] not in banned_ids],
        # campeões que o seu time marcou ou travou (inclusive na fase de bans), com a posição de cada um
        "team_picks": [{"champ": name(c), "position": p.get("assignedPosition") or "", "me": p.get("cellId") == me,
                        "locked": cid_of(p) > 0}
                       for p in my_team if isinstance(p, dict)
                       for c in [cid_of(p) or (p.get("championPickIntent") or 0) or
                                 (action_champ if p.get("cellId") == me else 0)] if c and c > 0],
    }


def party_members(lobby, my_puuid):
    """Quem está no seu grupo (lobby), sem você: [{"puuid", "sid", "name"}]."""
    out = []
    for m in (lobby or {}).get("members") or []:
        if not isinstance(m, dict) or not m.get("puuid") or m.get("puuid") == my_puuid:
            continue
        name = m.get("gameName") or m.get("summonerName") or ""
        if name and m.get("gameTag"):
            name = f"{name}#{m['gameTag']}"
        out.append({"puuid": m["puuid"], "sid": m.get("summonerId") or 0, "name": name})
    return out


def premades_from_gameflow(gs, my_puuid):
    """Seu grupo pelo /lol-gameflow/v1/session: quem do seu time tem o mesmo teamParticipantId que você.
    Funciona na seleção e durante a partida, mesmo quando o app abriu depois do lobby."""
    gd = (gs or {}).get("gameData") or {} if isinstance(gs, dict) else {}
    for team in (gd.get("teamOne") or [], gd.get("teamTwo") or []):
        me = next((p for p in team if isinstance(p, dict) and my_puuid and p.get("puuid") == my_puuid), None)
        if me is None:
            continue
        tid = me.get("teamParticipantId")
        if not tid:
            return []
        return [{"puuid": p["puuid"], "sid": p.get("summonerId") or 0,
                 "name": p.get("gameName") or p.get("summonerName") or p.get("summonerInternalName") or ""}
                for p in team if isinstance(p, dict) and p is not me and p.get("puuid") and p.get("teamParticipantId") == tid]
    return []


def merge_party(*groups):
    out, seen = [], set()
    for g in groups:
        for m in g or []:
            if m.get("puuid") and m["puuid"] not in seen:
                seen.add(m["puuid"])
                out.append(m)
    return out


def party_in_session(s, party, id2name):
    """Os amigos do seu grupo que caíram no seu time na seleção, com a rota e o campeão de cada um."""
    if not party:
        return []
    by_puuid = {p["puuid"]: p for p in party}
    by_sid = {p["sid"]: p for p in party if p.get("sid")}
    me = s.get("localPlayerCellId")
    out = []
    for p in s.get("myTeam") or []:
        if not isinstance(p, dict) or p.get("cellId") == me:
            continue
        f = by_puuid.get(p.get("puuid")) or by_sid.get(p.get("summonerId"))
        if not f:
            continue
        cid = p.get("championId") or 0
        champ = cid or p.get("championPickIntent") or 0
        out.append({"puuid": f["puuid"], "name": (f.get("name") or "").split("#")[0] or "Seu amigo",
                    "position": p.get("assignedPosition") or "", "cell": p.get("cellId"),
                    "champ": id2name.get(champ, "") if champ and champ > 0 else "", "locked": cid > 0})
    return out


def _end_of_game(eog, id2name):
    """Resultado da partida que acabou: campeão, vitória e duração."""
    try:
        local = eog.get("localPlayer") or {}
        my_team = next((t for t in eog.get("teams", []) if t.get("isPlayerTeam")), None)
        if my_team is None:
            return None
        cid = local.get("championId")
        st = local.get("stats") or {}
        items = [local.get("items")[i] for i in range(len(local.get("items") or []))] if isinstance(local.get("items"), list) \
            else [st.get(f"ITEM{i}") for i in range(7)]
        length = eog.get("gameLength", 0) or 0
        remake = bool(st.get("GAME_ENDED_IN_EARLY_SURRENDER") or eog.get("gameEndedInEarlySurrender")) or 0 < length < 300
        return {"game_id": eog.get("gameId"), "champion": id2name.get(cid, ""), "champion_id": cid,
                "win": bool(my_team.get("isWinningTeam")), "length": length, "remake": remake,
                "queue": (eog.get("queueType") or eog.get("gameMode") or ""), "ts": time.time(),
                "kda": [st.get("CHAMPIONS_KILLED", 0), st.get("NUM_DEATHS", 0), st.get("ASSISTS", 0)],
                "cs": (st.get("MINIONS_KILLED", 0) or 0) + (st.get("NEUTRAL_MINIONS_KILLED", 0) or 0),
                "damage": st.get("TOTAL_DAMAGE_DEALT_TO_CHAMPIONS", 0),
                "items": [int(i) for i in items if i]}
    except (AttributeError, TypeError):
        return None


def queue_kind(gs):
    """Tipo de fila do Summoner's Rift: "ranked", "normal" (escolha alternada/às cegas) ou "swiftplay" (Dinâmico)."""
    if not isinstance(gs, dict):
        return None
    q = (gs.get("gameData") or {}).get("queue") or {}
    qid = q.get("id")
    text = " ".join(str(q.get(k) or "") for k in ("description", "detailedDescription", "gameMode", "name")).lower()
    if qid in (480, 490) or any(w in text for w in ("swift", "quickplay", "dinâm", "dinam", "rápid", "rapid")):
        return "swiftplay"
    if qid in (420, 440) or "rank" in text or bool(q.get("isRanked")):
        return "ranked"
    return "normal"


def ingame_info(gs, me, id2name, party=()):
    """Modo e campeões da partida em andamento, a partir de /lol-gameflow/v1/session."""
    if not isinstance(gs, dict):
        return None
    gd = gs.get("gameData") or {}
    puuid, internal = me or (None, "")
    teams = [gd.get("teamOne") or [], gd.get("teamTwo") or []]
    mine, my_team = None, None
    for ti, team in enumerate(teams):
        for p in team:
            if (puuid and p.get("puuid") == puuid) or (internal and str(p.get("summonerInternalName") or "").lower() == internal):
                mine, my_team = p, ti
    champ = (mine or {}).get("championId")
    if not champ:
        for sel in gd.get("playerChampionSelections") or []:
            if (puuid and sel.get("puuid") == puuid) or (internal and str(sel.get("summonerInternalName") or "").lower() == internal):
                champ = sel.get("championId")
    if not champ:
        return None
    name = lambda cid: id2name.get(int(cid)) if cid else None
    allies = [name(p.get("championId")) for p in (teams[my_team] if my_team is not None else []) if p is not mine]
    if detect_mode(gs) == "arena" and mine is not None:  # na Arena a dupla é quem tem o mesmo subtime
        sub = mine.get("playerSubteamId") or mine.get("subteamId")
        allies = [name(p.get("championId")) for t in teams for p in t
                  if p is not mine and sub and (p.get("playerSubteamId") or p.get("subteamId")) == sub]
    POS = {"TOP": "top", "JUNGLE": "jungle", "MIDDLE": "middle", "MID": "middle", "BOTTOM": "bottom",
           "ADC": "bottom", "UTILITY": "utility", "SUPPORT": "utility"}
    pos = POS.get(str((mine or {}).get("selectedPosition") or "").upper())
    # amigos do seu grupo nesta partida (lobby ou mesmo teamParticipantId)
    group = {m["puuid"] for m in merge_party(party, premades_from_gameflow(gs, puuid))}
    friends = [{"name": p.get("gameName") or p.get("summonerName") or "Seu amigo", "puuid": p.get("puuid"),
                "champion": name(p.get("championId")) or "", "position": POS.get(str(p.get("selectedPosition") or "").upper(), "")}
               for p in (teams[my_team] if my_team is not None else []) if p is not mine and p.get("puuid") in group]
    return {"mode": detect_mode(gs), "queue": queue_kind(gs), "champion": name(champ), "champion_id": int(champ),
            "allies": [a for a in allies if a], "position": pos, "friends": friends}


def _me_key(lcu):
    """(puuid, nome interno) da conta logada no cliente."""
    me = lcu.get("/lol-summoner/v1/current-summoner") or {}
    return me.get("puuid"), str(me.get("internalName") or me.get("gameName") or "").lower()


def watch_client(q, get_install_dir, stop):
    """Roda numa thread: acompanha o cliente e manda mensagens para a janela."""
    lcu, id2name, owned, last, last_phase, game_mode = None, {}, None, None, None, None
    game_queue = None
    last_process_scan = 0.0
    mode_checked = 0.0
    ingame_sent, ingame_checked, my_puuid = None, 0.0, None
    party, party_checked = [], 0.0
    stale, tried = set(), None  # credenciais de lockfile que não conectaram
    while not stop.is_set():
        try:
            if lcu is None:
                scan = time.time() - last_process_scan > 10
                if scan:
                    last_process_scan = time.time()
                creds = find_credentials(get_install_dir(), scan, stale)
                tried = creds
                if not creds:
                    q.put(("status", "Procurando o cliente do LoL… (abra o jogo)"))
                    stop.wait(3)
                    continue
                client = LCU(*creds)
                summary = client.get("/lol-game-data/assets/v1/champion-summary.json")
                if not summary:
                    raise ConnectionError("cliente ainda carregando")
                summary = [c for c in summary if is_real_champion(c.get("id"))]
                id2name = {c["id"]: c["name"] for c in summary}
                aliases = {c["id"]: c.get("alias") for c in summary if c.get("alias")}
                lcu, owned, last = client, None, None
                stale.discard(creds)
                my_puuid, party, ingame_sent = None, [], None  # pode ser outra conta: lê de novo
                q.put(("champions", id2name))
                q.put(("aliases", aliases))
                threading.Thread(target=fetch_icons, args=(client, list(id2name), q), daemon=True).start()
                q.put(("status", "Conectado. Aguardando a seleção de campeões…"))

            phase = lcu.get("/lol-gameflow/v1/gameflow-phase")
            if phase in ("PreEndOfGame", "EndOfGame") and last_phase not in ("PreEndOfGame", "EndOfGame"):
                eog = lcu.get("/lol-end-of-game/v1/eog-stats-block") or {}
                result = _end_of_game(eog, id2name)
                if result:
                    q.put(("game_end", result))
            if phase != last_phase:
                q.put(("phase", phase))
                # seleção que volta para a fila/lobby sem virar partida = alguém deu dodge
                if last_phase == "ChampSelect" and phase in ("Matchmaking", "Lobby", "ReadyCheck", "None"):
                    q.put(("dodge", phase))
            if phase == "InProgress" and last_phase != "InProgress":
                q.put(("game_start", detect_mode(lcu.get("/lol-gameflow/v1/session"))))
            elif last_phase == "InProgress" and phase != "InProgress":
                q.put(("game_stop", phase))
            last_phase = phase

            # partida em andamento: descobre o modo e o seu campeão (para a tela de ARAM e Arena no meio do jogo)
            if phase in ("GameStart", "InProgress", "Reconnect"):
                if ingame_sent is None or time.time() - ingame_checked > 20:
                    ingame_checked = time.time()
                    if my_puuid is None:
                        my_puuid = _me_key(lcu)
                    info = ingame_info(lcu.get("/lol-gameflow/v1/session"), my_puuid, id2name, party)
                    if my_puuid == (None, ""):
                        my_puuid = None  # a conta não veio: pergunta de novo na próxima volta
                    if info and info != ingame_sent:
                        ingame_sent = info
                        q.put(("ingame", info))
            elif ingame_sent is not None:
                ingame_sent = None
                q.put(("ingame", None))

            # seu grupo (duo/squad): quem está no lobby com você, lido antes da fila e durante a seleção
            if phase in ("Lobby", "Matchmaking", "ReadyCheck", "ChampSelect"):
                if time.time() - party_checked > (5 if phase == "ChampSelect" else 3):
                    party_checked = time.time()
                    if my_puuid is None:
                        my_puuid = _me_key(lcu)
                    lobby = lcu.get("/lol-lobby/v2/lobby")
                    if isinstance(lobby, dict) and lobby.get("members") is not None:
                        got = party_members(lobby, (my_puuid or (None,))[0])
                        if len(got) != len(party):
                            log.info("grupo no lobby: %d amigo(s)", len(got))
                        party = merge_party(got, party) if phase == "ChampSelect" else got
            elif phase not in ("GameStart", "InProgress", "Reconnect"):
                party = []

            # só consulta a seleção de campeões quando o cliente está nela (deixa o cliente leve no lobby e na fila)
            session = lcu.get("/lol-champ-select/v1/session") if phase == "ChampSelect" else None
            if session is None:
                game_mode = None
                if last is not None:
                    q.put(("session", None))
                    q.put(("status", "Conectado. Aguardando a seleção de campeões…"))
                owned, last = None, None
            else:
                if owned is None:
                    ids = lcu.get("/lol-champ-select/v1/pickable-champion-ids") or []
                    owned = [id2name[i] for i in ids if i in id2name] or None
                data = parse_session(session, id2name)
                data["owned"] = owned or []
                if game_mode is None or time.time() - mode_checked > 5:  # reconfere o modo durante a seleção
                    gs_ = lcu.get("/lol-gameflow/v1/session")
                    game_mode, game_queue = detect_mode(gs_), queue_kind(gs_)
                    fresh = merge_party(party, premades_from_gameflow(gs_, (my_puuid or (None,))[0]))
                    if len(fresh) != len(party):
                        log.info("grupo: %d amigo(s) na partida", len(fresh))
                    party = fresh
                    mode_checked = time.time()
                data["mode"] = game_mode
                data["queue"] = game_queue
                data["friends"] = party_in_session(session, party, id2name)
                key = json.dumps(data, sort_keys=True)
                if key != last:
                    if last is None:
                        q.put(("status", "Seleção de campeões em andamento"))
                    last = key
                    q.put(("session", data))
            stop.wait(1 if phase == "ChampSelect" else 2)
        except (urllib.error.URLError, ConnectionError, OSError, ValueError, KeyError) as e:
            if lcu is None and tried and isinstance(e, (urllib.error.URLError, ConnectionRefusedError)) \
                    and not isinstance(e, urllib.error.HTTPError):
                stale.add(tried)  # porta morta: o lockfile é de um cliente que já fechou
            if lcu is not None:
                q.put(("session", None))
            lcu, last = None, None
            q.put(("status", "Sem conexão com o cliente. Tentando de novo…"))
            stop.wait(3)
        except Exception:
            # erro inesperado ao ler a seleção: registra e continua acompanhando (antes a thread parava aqui)
            log_error("acompanhar o cliente")
            stop.wait(1)
