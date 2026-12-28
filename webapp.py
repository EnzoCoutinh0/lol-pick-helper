"""
LoL Pick Helper - interface nova (HTML dentro de uma janela do Windows, via pywebview).

A página ui/index.html chama os métodos da classe Backend por
window.pywebview.api.<método>(). Só sugere: nunca escolhe ou trava campeões.
"""
import os
import queue
import sys
import threading

import webview

import core
import opgg
import mymatches
import diary
import tftmatches
import community
import shop
import stats

from backend.comum import ImageCache, palette_from_image  # noqa: F401  (usados por quem importa webapp)
from backend.historico import HistoricoMixin
from backend.atualizacao import AtualizacaoMixin
from backend.selecao import SelecaoMixin
from backend.itens import ItensMixin
from backend.campeoes import CampeoesMixin
from backend.videos import VideosMixin
from backend.recomendacao import RecomendacaoMixin
from backend.eventos import EventosMixin
from backend.janela import JanelaMixin
from backend.topo import TopoMixin
from backend.tela import TelaMixin
from backend.paginas import PaginasMixin
from backend.cliente import ClienteMixin
from backend.jogador import JogadorMixin
from backend.patch import PatchMixin
from backend.modos import ModosMixin
from backend.tft import TftMixin
from backend.partida import PartidaMixin
from backend.comunidade import ComunidadeMixin
from backend.minhasbuilds import MinhasBuildsMixin
from backend.preferencias import PreferenciasMixin

log = core.log


class Backend(
    HistoricoMixin,
    AtualizacaoMixin,
    SelecaoMixin,
    ItensMixin,
    CampeoesMixin,
    VideosMixin,
    RecomendacaoMixin,
    EventosMixin,
    JanelaMixin,
    TopoMixin,
    TelaMixin,
    PaginasMixin,
    ClienteMixin,
    JogadorMixin,
    PatchMixin,
    ModosMixin,
    TftMixin,
    PartidaMixin,
    ComunidadeMixin,
    MinhasBuildsMixin,
    PreferenciasMixin,
):
    """Tudo o que a página chama por window.pywebview.api. Os métodos ficam nos módulos de backend/."""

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


def run():
    import webview2
    pasta = webview2.preparar(webview.settings)  # sem WebView2 ou .NET: levanta webview2.Falta antes de abrir nada
    sem_gpu = webview2.modo_sem_gpu(sys.argv)
    if sem_gpu:
        webview2.aplicar_sem_gpu(os.environ)
    log.info("WebView2: %s%s", pasta or "pelo registro", ", sem aceleração de vídeo" if sem_gpu else "")
    backend = Backend()
    start_min = "--minimized" in sys.argv or bool(backend._cfg.get("start_minimized"))
    window = webview.create_window(
        core.APP_NAME, url=core.resource_path(os.path.join("ui", "index.html")), js_api=backend,
        width=420 if backend._cfg.get("compact") else 1080, height=680 if backend._cfg.get("compact") else 760,
        min_size=(380, 520), background_color="#010A13",
        # aberto junto com o Windows (ou com a opção ligada): começa minimizado e vem para a frente na seleção
        minimized=start_min,
    )
    backend._window = window
    backend._start_hotkey()
    backend._start_topo()
    if start_min:
        backend._win_state = "minimized"
    window.events.closed += backend.shutdown

    def _relayout():
        try:
            window.evaluate_js("window.__relayout && window.__relayout()")
        except Exception:
            core.log_swallowed()

    def _state(st):
        if st == "minimized":
            backend._win_before_min = getattr(backend, "_win_state", "normal")
        elif st != getattr(backend, "_win_state", None):
            # maximizou ou voltou: o WebView2 às vezes não redesenha a área nova (a tela fica "cortada")
            t = threading.Timer(0.2, _relayout)
            t.daemon = True
            t.start()
        backend._win_state = st
    for ev, st in (("minimized", "minimized"), ("maximized", "maximized"), ("restored", "normal")):
        try:
            getattr(window.events, ev).__iadd__(lambda st=st: _state(st))
        except AttributeError:
            pass
    carregou = threading.Event()
    window.events.loaded += carregou.set
    webview.start(lambda: _vigiar_pagina(window, carregou, sem_gpu),
                  gui="edgechromium" if os.name == "nt" else None)


def _vigiar_pagina(window, carregou, sem_gpu):
    """A janela abriu mas a página não carregou (tela escura): reabre sem aceleração de vídeo, ou avisa."""
    import webview2
    if carregou.wait(webview2.ESPERA_PAGINA):
        return
    if not sem_gpu:
        log.warning("a página não carregou em %ss; reabrindo sem aceleração de vídeo", webview2.ESPERA_PAGINA)
        webview2.lembrar_sem_gpu()
        try:
            import subprocess
            subprocess.Popen(webview2.comando_reabrir(sys.argv, sys.executable, getattr(sys, "frozen", False)),
                             close_fds=True)
        except Exception:
            core.log_error("reabrir sem aceleração")
            return
        window.destroy()
        return
    log.error("a página não carregou nem sem aceleração de vídeo")
    if os.name == "nt":
        import ctypes
        ctypes.windll.user32.MessageBoxW(
            None, "A janela do LoL Pick Helper abriu, mas a página não carregou.\n\n"
            "Mande para o desenvolvedor os arquivos log.txt e travamento.log da pasta "
            "%APPDATA%\\LoLPickHelper.", core.APP_NAME, 0x30)
