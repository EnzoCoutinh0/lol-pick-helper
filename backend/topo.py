"""Janelas por cima do jogo: só enquanto o jogo está na frente, e nunca por cima do navegador ou de outro programa."""
import os
import threading

import core

GWL_EXSTYLE, WS_EX_TOPMOST = -20, 0x8
SWP_NOSIZE, SWP_NOMOVE, SWP_NOACTIVATE, SWP_ASYNC = 0x1, 0x2, 0x10, 0x4000
HWND_TOPMOST, HWND_NOTOPMOST = -1, -2


def tipo_da_janela(titulo, classe):
    """"jogo" (a partida), "cliente" (o cliente do LoL) ou "outro"."""
    if classe == "RiotWindowClass" or titulo.startswith("League of Legends (TM)"):
        return "jogo"
    return "cliente" if classe == "RCLIENT" and titulo == "League of Legends" else "outro"


def querem_topo(frente, principal_fixa):
    """
    Quem deve ficar por cima, dada a janela em primeiro plano: (janelinhas, janela principal).
    frente: "jogo", "cliente", "principal", "janelinha", "outro" ou None (o Windows está trocando de janela).
    None na resposta = deixa como está.
    """
    if frente is None or frente == "janelinha":  # você clicou na própria janelinha: ela não pode sumir
        return None, None if principal_fixa else False
    if frente == "principal":
        return False, None if principal_fixa else False
    return frente == "jogo", principal_fixa and frente in ("jogo", "cliente")


def _user32():
    """user32 só deste módulo: os tipos daqui não mudam as chamadas dos outros."""
    import ctypes
    from ctypes import wintypes
    u = getattr(_user32, "dll", None)
    if u is None:
        u = ctypes.WinDLL("user32")
        u.GetForegroundWindow.restype = wintypes.HWND
        u.SetWindowPos.argtypes = [wintypes.HWND, wintypes.HWND] + [ctypes.c_int] * 4 + [wintypes.UINT]
        u.GetWindowLongW.argtypes = [wintypes.HWND, ctypes.c_int]
        u.GetWindowTextW.argtypes = u.GetClassNameW.argtypes = [wintypes.HWND, wintypes.LPWSTR, ctypes.c_int]
        u.IsIconic.argtypes = u.IsWindow.argtypes = u.SetForegroundWindow.argtypes = [wintypes.HWND]
        u.GetWindowRect.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.RECT)]
        u.MonitorFromRect.argtypes = [ctypes.POINTER(wintypes.RECT), wintypes.DWORD]
        u.MonitorFromRect.restype = wintypes.HANDLE
        _user32.dll = u
    return u


def _hwnd(win):
    """Identificador da janela no Windows, ou None se ela ainda não abriu ou já fechou."""
    if win is None or not win.events.shown.is_set():
        return None
    try:
        return int(win.native.Handle.ToInt64())
    except Exception:  # noqa: BLE001 - janela fechando
        return None


def _tipo(u, hwnd):
    import ctypes
    titulo, classe = ctypes.create_unicode_buffer(256), ctypes.create_unicode_buffer(256)
    u.GetWindowTextW(hwnd, titulo, 256)
    u.GetClassNameW(hwnd, classe, 256)
    return tipo_da_janela(titulo.value, classe.value)


def _no_topo(u, hwnd):
    return bool(u.GetWindowLongW(hwnd, GWL_EXSTYLE) & WS_EX_TOPMOST)


def _aplicar(u, hwnd, topo, frente):
    if topo is None or u.IsIconic(hwnd) or _no_topo(u, hwnd) == topo:
        return
    como = SWP_NOSIZE | SWP_NOMOVE | SWP_NOACTIVATE | SWP_ASYNC
    u.SetWindowPos(hwnd, HWND_TOPMOST if topo else HWND_NOTOPMOST, 0, 0, 0, 0, como)
    if not topo and hwnd != frente and not _no_topo(u, frente):
        # ao sair do topo o Windows ainda a deixa acima das janelas comuns: passa para trás da que você está usando
        u.SetWindowPos(hwnd, frente, 0, 0, 0, 0, como)


def tela_principal():
    """(largura, altura) do monitor principal, na mesma medida que o pywebview usa (sem a escala do Windows)."""
    if os.name != "nt":
        return 1920, 1080
    try:
        u, escala = _user32(), _escala()
        return int(u.GetSystemMetrics(0) / escala), int(u.GetSystemMetrics(1) / escala)
    except Exception:  # noqa: BLE001 - na dúvida, a tela mais comum
        core.log_swallowed()
        return 1920, 1080


def _escala():
    try:
        return (_user32().GetDpiForSystem() or 96) / 96
    except AttributeError:  # Windows anterior ao 10
        return 1.0


def posicao_salva(geom):
    """Onde a janelinha foi deixada, se esse lugar ainda aparece em algum monitor; senão None."""
    if not all(isinstance(geom.get(k), int) for k in ("x", "y")):
        return None
    if os.name != "nt":
        return (geom["x"], geom["y"]) if geom["x"] >= 0 and geom["y"] >= 0 else None
    try:
        from ctypes import byref, wintypes
        escala = _escala()
        # em pixels da tela quando salvo por esta versão; as antigas guardavam sem a escala
        px, py = geom.get("px", int(geom["x"] * escala)), geom.get("py", int(geom["y"] * escala))
        topo = wintypes.RECT(px + 40, py + 5, px + 160, py + 30)  # a barra por onde se arrasta
        if not _user32().MonitorFromRect(byref(topo), 0):
            return None
        return round(px / escala), round(py / escala)
    except Exception:  # noqa: BLE001 - abre no lugar padrão
        core.log_swallowed()
        return None


def posicao_na_tela(win):
    """(x, y) em pixels da tela, ou None fora do Windows ou com a janela minimizada."""
    if os.name != "nt":
        return None
    hwnd = _hwnd(win)
    if not hwnd or _user32().IsIconic(hwnd):
        return None
    from ctypes import byref, wintypes
    r = wintypes.RECT()
    return (r.left, r.top) if _user32().GetWindowRect(hwnd, byref(r)) else None


class TopoMixin:
    def _janelinhas(self):
        return [w for w in (getattr(self, "_assist_win", None), self._overlay_win) if w is not None]

    def _start_topo(self):
        if os.name == "nt":
            threading.Thread(target=self._vigiar_topo, daemon=True, name="janelas-topo").start()

    def _vigiar_topo(self):
        while not self._stop.wait(0.4):
            try:
                self._ajustar_topo()
            except Exception:  # noqa: BLE001 - uma janela fechando no meio não pode parar a vigia
                core.log_swallowed()

    def _ajustar_topo(self):
        u = _user32()
        frente = u.GetForegroundWindow()
        principal = _hwnd(self._window)
        minis = [h for h in map(_hwnd, self._janelinhas()) if h]
        if not frente:
            tipo = None
        elif frente == principal:
            tipo = "principal"
        elif frente in minis:
            tipo = "janelinha"
        else:
            tipo = _tipo(u, frente)
            if tipo == "jogo":
                self._jogo_hwnd = frente
        topo_minis, topo_principal = querem_topo(tipo, bool(self._cfg.get("always_on_top", False)))
        for h in minis:
            _aplicar(u, h, topo_minis, frente)
        if principal:
            _aplicar(u, principal, topo_principal, frente)

    def _voltar_ao_jogo(self, win, acao):
        """Fecha ou minimiza a janelinha. Se ela estava por cima do jogo, a frente volta para o jogo:
        sozinho, o Windows traria a janela grande do programa e cobriria a partida."""
        hwnd = _hwnd(win) if os.name == "nt" else None
        por_cima = bool(hwnd) and _no_topo(_user32(), hwnd)
        acao()
        jogo = getattr(self, "_jogo_hwnd", None)
        if por_cima and jogo and _user32().IsWindow(jogo):
            _user32().SetForegroundWindow(jogo)

    def _devolver_foco(self, win):
        """Se o jogo estava na frente quando a janelinha abriu, ele continua recebendo o teclado e o mouse."""
        if os.name != "nt":
            return
        u = _user32()
        jogo = u.GetForegroundWindow()
        if not jogo or _tipo(u, jogo) != "jogo":
            return

        def devolver():
            if u.GetForegroundWindow() == _hwnd(win):
                u.SetForegroundWindow(jogo)
        win.events.shown += devolver
