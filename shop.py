"""
Leitura da loja do TFT em tempo real (beta).

Como funciona:
  * captura só a faixa da loja na tela (não lê a memória do jogo);
  * lê os nomes das unidades com o OCR que já vem no Windows (Windows.Media.Ocr);
  * avisa quais unidades da loja fazem parte da comp escolhida;
  * desenha molduras douradas em volta delas numa camada transparente,
    que deixa os cliques passarem para o jogo.

Precisa do TFT em "Tela cheia sem bordas" ou "Janela" (a tela cheia exclusiva
esconde qualquer janela por cima).
"""
import os
import re
import threading
import time

import core


# Posição da loja em proporção da área do jogo (medida numa captura real em 16:9).
SHOP_LEFT, SHOP_RIGHT = 0.2285, 0.7545     # da borda esquerda da 1ª carta à direita da 5ª
NAME_TOP, NAME_BOTTOM = 0.962, 0.996       # linha dos nomes (abaixo dos traços)
CARD_TOP = 0.859                           # topo das cartas (para as molduras)
LEVEL_BOX = (0.115, 0.818, 0.175, 0.856)   # "Nv. 7", acima de Comprar EXP


def _dpi_aware():
    if getattr(_dpi_aware, "done", False):  # vale para o processo todo: basta uma vez
        return
    _dpi_aware.done = True
    import ctypes
    try:  # coordenadas em pixels reais mesmo com escala do Windows (125%, 150%...)
        ctypes.windll.shcore.SetProcessDpiAwareness(2)
    except Exception:
        core.log_swallowed()
        try:
            ctypes.windll.user32.SetProcessDPIAware()
        except Exception:
            core.log_swallowed()


def _window_of_process(exe):
    """Janela visível principal de um processo pelo nome do executável (plano B para achar o jogo)."""
    import ctypes
    from ctypes import wintypes
    u, k = ctypes.windll.user32, ctypes.windll.kernel32
    found = []

    @ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
    def cb(hwnd, _):
        if not u.IsWindowVisible(hwnd):
            return True
        pid = wintypes.DWORD()
        u.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
        h = k.OpenProcess(0x1000, False, pid.value)  # PROCESS_QUERY_LIMITED_INFORMATION
        if h:
            buf = ctypes.create_unicode_buffer(520)
            size = wintypes.DWORD(520)
            if k.QueryFullProcessImageNameW(h, 0, buf, ctypes.byref(size)) and buf.value.lower().endswith(exe.lower()):
                rc = wintypes.RECT()
                u.GetClientRect(hwnd, ctypes.byref(rc))
                found.append((rc.right * rc.bottom, hwnd))
            k.CloseHandle(h)
        return True
    u.EnumWindows(cb, 0)
    return max(found)[1] if found else None


def game_window():
    """(x, y, largura, altura) da área do jogo (LoL/TFT) na tela, ou None se o jogo não estiver aberto."""
    if os.name != "nt":
        return None
    import ctypes
    from ctypes import wintypes
    _dpi_aware()
    u = ctypes.windll.user32
    hwnd = u.FindWindowW("RiotWindowClass", None) or u.FindWindowW(None, "League of Legends (TM) Client")
    if not hwnd and core.process_running("League of Legends.exe"):  # só varre as janelas com o jogo aberto
        hwnd = _window_of_process("League of Legends.exe")
    if not hwnd or u.IsIconic(hwnd):
        return None
    rc = wintypes.RECT()
    if not u.GetClientRect(hwnd, ctypes.byref(rc)) or rc.right < 400 or rc.bottom < 300:
        return None
    pt = wintypes.POINT(0, 0)
    u.ClientToScreen(hwnd, ctypes.byref(pt))
    return pt.x, pt.y, rc.right, rc.bottom


def _norm(s):
    return re.sub(r"[^a-z0-9]", "", str(s).lower())


class ShopReader:
    def __init__(self, get_targets, on_update=None):
        """
        get_targets() -> {"units": {chave: nome}, "wanted": set(chaves da comp que ainda faltam)}
        """
        self.get_targets = get_targets
        self.on_update = on_update
        self.state = {"running": False, "slots": [], "error": None, "updated": 0, "available": None}
        self.mark_game = True
        self.on_buy = None
        self.offset_y = 0.0
        self._stop = threading.Event()
        self._thread = None
        self._engine = None
        self._overlay = None

    # ---- disponibilidade ----------------------------------------------------
    def available(self):
        if self.state["available"] is not None:
            return self.state["available"]
        ok, why = False, None
        if os.name != "nt":
            why = "A leitura da loja só funciona no Windows."
        else:
            try:
                from PIL import ImageGrab  # noqa: F401
                from winrt.windows.media.ocr import OcrEngine  # noqa: F401
                ok = True
            except Exception as e:  # pacote ausente na instalação
                core.log_swallowed()
                why = f"OCR do Windows indisponível ({e.__class__.__name__})."
        self.state["available"] = ok
        if why:
            self.state["error"] = why
        return ok

    # ---- ciclo --------------------------------------------------------------
    def start(self):
        if self._thread and self._thread.is_alive() and not self._stop.is_set():
            return
        if self._thread and self._thread.is_alive():
            self._thread.join(timeout=2)  # a leitura anterior ainda estava terminando
        if not self.available():
            return
        self._stop.clear()
        self.state.update(running=True, error=None)
        self._thread = threading.Thread(target=self._run, daemon=True)
        self._thread.start()
        if self.mark_game:
            self._overlay = Highlighter(self)
            self._overlay.start()

    def set_mark_game(self, on):
        """Liga/desliga as marcas em cima do jogo (a janela do TFT continua mostrando a loja)."""
        self.mark_game = bool(on)
        if not self.state.get("running"):
            return
        if on and self._overlay is None:
            self._overlay = Highlighter(self)
            self._overlay.start()
        elif not on and self._overlay is not None:
            self._overlay.stop()
            self._overlay = None

    def stop(self):
        self._stop.set()
        self.state.update(running=False, slots=[])
        if self._overlay:
            self._overlay.stop()
            self._overlay = None

    def _screen(self):
        import ctypes
        _dpi_aware()
        u = ctypes.windll.user32
        return u.GetSystemMetrics(0), u.GetSystemMetrics(1)

    def region(self):
        win = game_window()
        if win:
            gx, gy, w, h = win
        else:
            gx, gy = 0, 0
            w, h = self._screen()
        # áreas mais largas que 16:9: a interface do TFT fica centralizada em 16:9
        ui_w = min(w, int(h * 16 / 9))
        x0 = gx + (w - ui_w) // 2
        dy = self.offset_y * h
        return {
            "w": w, "h": h, "x0": x0, "ui_w": ui_w, "window": bool(win),
            "strip": (x0 + int(ui_w * SHOP_LEFT), gy + int(h * NAME_TOP + dy), x0 + int(ui_w * SHOP_RIGHT), gy + int(h * NAME_BOTTOM + dy)),
            "card_top": gy + int(h * CARD_TOP + dy), "card_bottom": gy + int(h * NAME_BOTTOM + dy),
            "level": (x0 + int(ui_w * LEVEL_BOX[0]), gy + int(h * LEVEL_BOX[1] + dy),
                      x0 + int(ui_w * LEVEL_BOX[2]), gy + int(h * LEVEL_BOX[3] + dy)),
        }

    def _ocr(self, img):
        import asyncio
        from winrt.windows.globalization import Language
        from winrt.windows.graphics.imaging import BitmapAlphaMode, BitmapPixelFormat, SoftwareBitmap
        from winrt.windows.media.ocr import OcrEngine
        from winrt.windows.storage.streams import DataWriter
        if self._engine is None:
            self._engine = OcrEngine.try_create_from_language(Language("en-US")) or \
                OcrEngine.try_create_from_user_profile_languages()
            if self._engine is None:
                raise RuntimeError("nenhum idioma de OCR instalado no Windows")
        rgba = img.convert("RGBA")
        w, h = rgba.size
        data = rgba.tobytes("raw", "BGRA")
        writer = DataWriter()
        try:
            writer.write_bytes(data)  # versões novas do winrt aceitam bytes direto
        except TypeError:
            from winrt.system import Array
            writer.write_bytes(Array("B", data))
        bmp = SoftwareBitmap.create_copy_from_buffer(writer.detach_buffer(), BitmapPixelFormat.BGRA8, w, h,
                                                     BitmapAlphaMode.PREMULTIPLIED)

        async def run():
            return await self._engine.recognize_async(bmp)
        result = asyncio.run(run())
        words = []
        for line in result.lines:
            for word in line.words:
                r = word.bounding_rect
                words.append((word.text, r.x, r.y, r.width, r.height))
        return words

    def read_once(self):
        """Lê a loja uma vez: [{slot, unit, text, wanted, have}] (unit = chave da unidade reconhecida ou None).
        Uma leitura de OCR só para a faixa inteira; se a imagem não mudou desde a última, reaproveita."""
        from PIL import ImageGrab, ImageOps, ImageChops
        reg = self.region()
        x1, y1, x2, y2 = reg["strip"]
        img = ImageGrab.grab(bbox=(x1, y1, x2, y2), all_screens=True)
        targets = self.get_targets()
        tkey = (len(targets.get("units", {})), tuple(sorted(targets.get("wanted", set()))),
                tuple(sorted(targets.get("owned", set()))))
        prev = getattr(self, "_last", None)
        if prev and prev[0].size == img.size and prev[2] == tkey:
            diff = ImageChops.difference(prev[0].convert("L"), img.convert("L")).getbbox()
            if diff is None:
                return prev[1], reg
        slot_w = (x2 - x1) / 5
        scale = 2 if img.height >= 24 else 3
        names = targets.get("units", {})
        by_norm = {}
        for k, v in names.items():  # mesma pessoa com duas chaves: vale a do TFT
            n = _norm(v)
            if n and (n not in by_norm or str(by_norm[n]).startswith("LOL:")):
                by_norm[n] = k
        gray = ImageOps.autocontrast(ImageOps.grayscale(img))
        big = ImageOps.invert(gray).resize((img.width * scale, img.height * scale))
        per = [[] for _ in range(5)]
        for text, wx, _wy, ww, _wh in self._ocr(big):
            if not re.search(r"[A-Za-zÀ-ÿ]{2,}", text):
                continue
            cx = (wx + ww / 2) / scale
            i = int(cx // slot_w)
            # só a parte esquerda de cada carta tem o nome (o custo fica à direita)
            if 0 <= i < 5 and (cx - i * slot_w) < slot_w * 0.80:
                per[i].append((wx, text))
        slots = []
        for i in range(5):
            words = [t for _x, t in sorted(per[i])]
            unit = _match(words, by_norm)
            if unit is not None and str(unit).startswith("LOL:") and unit not in names:
                unit = None
            slots.append({"slot": i, "unit": unit, "text": " ".join(words)})
        for s in slots:
            s["wanted"] = s["unit"] in targets.get("wanted", set())
            s["have"] = s["unit"] in targets.get("owned", set())
            if s["unit"] is not None:
                s["name"] = names.get(s["unit"])
        self._last = (img, slots, tkey)
        now = time.time()
        if now - getattr(self, "_lv_t", 0) > 3:  # nível do jogador: muda pouco, lê a cada 3 s
            self._lv_t = now
            try:
                lv = ImageGrab.grab(bbox=reg["level"], all_screens=True)
                g = ImageOps.invert(ImageOps.autocontrast(ImageOps.grayscale(lv))).resize((lv.width * 3, lv.height * 3))
                txt = " ".join(w[0] for w in self._ocr(g))
                m = re.search(r"(?:Nv|Lv|Nivel|Level)\.?\s*(\d{1,2})", txt, re.I) or re.search(r"\b(\d{1,2})\b", txt)
                if m and 1 <= int(m.group(1)) <= 11:
                    self.state["level"] = int(m.group(1))
            except Exception:
                core.log_swallowed()
        return slots, reg

    def snapshot(self, path):
        """Salva uma imagem da faixa da loja (ajuda a calibrar a posição)."""
        from PIL import ImageGrab
        reg = self.region()
        x1, y1, x2, y2 = reg["strip"]
        ImageGrab.grab(bbox=(x1 - 20, reg["card_top"] - 10, x2 + 20, y2 + 10), all_screens=True).save(path)
        return path

    def _detect_buys(self, prev, slots):
        """Carta que some de um espaço com o resto da loja igual = você comprou."""
        if not prev or len(prev) != len(slots):
            return
        same = sum(1 for a, b in zip(prev, slots) if a.get("unit") == b.get("unit") and a.get("unit"))
        for a, b in zip(prev, slots):
            gone = a.get("unit") and not b.get("unit") and not str(b.get("text") or "").strip()
            if gone and same >= 1 and self.on_buy:
                try:
                    self.on_buy(a["unit"])
                except Exception:
                    core.log_swallowed()

    def _run(self):
        prev = None
        while not self._stop.is_set():
            try:
                slots, reg = self.read_once()
                self._detect_buys(prev, slots)
                prev = slots
                self.state.update(slots=slots, error=None, updated=time.time(), region=reg)
                if self.on_update:
                    self.on_update()
            except Exception as e:
                core.log_swallowed()
                self.state["error"] = f"Não consegui ler a loja ({e.__class__.__name__}: {e})"
            self._stop.wait(0.25)


_OCR_ENGINE = None


def ocr_words(img):
    """Lê o texto de uma imagem (PIL) com o OCR do Windows: [(texto, x, y, largura, altura)]."""
    global _OCR_ENGINE

    class _R:
        _engine = _OCR_ENGINE
    r = _R()
    out = ShopReader._ocr(r, img)
    _OCR_ENGINE = r._engine
    return out


def _match(words, by_norm):
    """Acha a unidade pelo nome lido, tolerando sujeira antes/depois e uma letra trocada.
    Na dúvida (dois nomes igualmente parecidos) não marca nada."""
    cands = []
    for i in range(len(words)):
        cands.append(_norm(words[i]))
        if i + 1 < len(words):
            cands.append(_norm(words[i] + words[i + 1]))
        if i + 2 < len(words):
            cands.append(_norm(words[i] + words[i + 1] + words[i + 2]))
    cands = [c for c in cands if len(c) >= 3]
    for c in sorted(cands, key=len, reverse=True):  # exato primeiro, nomes compostos antes
        if c in by_norm:
            return by_norm[c]
    best = None
    for c in cands:
        for nn, k in by_norm.items():
            if len(nn) >= 5 and len(c) >= 5 and (c.startswith(nn) or nn.startswith(c)):
                if best is None or len(nn) > best[0]:
                    best = (len(nn), k)
    if best:
        return best[1]
    scored = []
    for c in cands:
        for nn, k in by_norm.items():
            limit = 1 if len(nn) <= 6 else 2
            d = _dist(nn, c, limit)
            if d is not None:
                scored.append((d, k))
    if not scored:
        return None
    scored.sort(key=lambda x: x[0])
    top = [k for d, k in scored if d == scored[0][0]]
    return top[0] if len(set(top)) == 1 else None


def _dist(a, b, limit):
    """Distância de edição entre dois nomes, ou None se passar do limite."""
    if abs(len(a) - len(b)) > limit:
        return None
    prev = list(range(len(b) + 1))
    for i, ca in enumerate(a, 1):
        cur = [i]
        for j, cb in enumerate(b, 1):
            cur.append(min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + (ca != cb)))
        prev = cur
    return prev[-1] if prev[-1] <= limit else None


def _close(a, b):
    return _dist(a, b, 2) is not None


# A camada de molduras usa o tkinter numa thread própria. Objetos do Tk só podem ser criados e apagados
# na thread que criou o Tk: apagar em outra (até pelo coletor de lixo) derruba o programa
# ("Tcl_AsyncDelete", erro 0x80000003). Por isso existe uma única thread do Tk durante toda a sessão:
# parar só esconde a camada, e o Tk só é destruído no fim, dentro da própria thread.
_HL = {"thread": None, "reader": None, "quit": False, "lock": threading.Lock()}


def shutdown_overlay():
    """Fecha a camada de molduras (chame ao sair do programa)."""
    _HL["reader"] = None
    _HL["quit"] = True
    t = _HL["thread"]
    if t is not None and t.is_alive():
        t.join(timeout=2)


class Highlighter:
    """Camada transparente, sempre por cima e que deixa os cliques passarem, com molduras na loja."""

    def __init__(self, reader):
        self.reader = reader

    def start(self):
        if os.name != "nt":
            return
        with _HL["lock"]:
            _HL["reader"] = self.reader
            _HL["quit"] = False
            if _HL["thread"] is None or not _HL["thread"].is_alive():
                _HL["thread"] = threading.Thread(target=self._run, daemon=True, name="tft-overlay")
                _HL["thread"].start()

    def stop(self):
        if _HL["reader"] is self.reader:
            _HL["reader"] = None  # a thread continua viva e só esconde a camada

    def _run(self):
        """Janela pequena, só do tamanho da faixa da loja, e só com o jogo aberto: nunca cobre o cliente."""
        import ctypes
        import tkinter as tk
        try:
            root = tk.Tk()
        except Exception:
            core.log_swallowed()
            return
        u32 = ctypes.windll.user32
        key = "#010203"
        root.overrideredirect(True)
        root.attributes("-topmost", True)
        root.configure(bg=key)
        root.attributes("-transparentcolor", key)
        canvas = tk.Canvas(root, bg=key, highlightthickness=0)
        canvas.pack(fill="both", expand=True)
        root.withdraw()
        root.update_idletasks()
        state = {"geo": None, "shown": False, "styled": False}

        def click_through():
            try:  # WS_EX_LAYERED | WS_EX_TRANSPARENT | WS_EX_TOOLWINDOW | WS_EX_NOACTIVATE na janela de verdade
                hwnd = int(root.wm_frame(), 16) or u32.GetParent(root.winfo_id())
                style = u32.GetWindowLongW(hwnd, -20)
                u32.SetWindowLongW(hwnd, -20, style | 0x80000 | 0x20 | 0x80 | 0x08000000)
                state["styled"] = bool(u32.GetWindowLongW(hwnd, -20) & 0x20)
            except Exception:
                core.log_swallowed()
                state["styled"] = False

        def hide():
            if state["shown"]:
                root.withdraw()
                state["shown"] = False

        def draw():
            if _HL["quit"]:
                root.quit()
                return
            try:
                tick()
            except Exception:  # um erro de desenho não pode parar a camada
                core.log_swallowed()
                try:
                    hide()
                except Exception:
                    core.log_swallowed()
                root.after(1000, draw)

        def tick():
            reader = _HL["reader"]
            if reader is None:
                hide()
                root.after(300, draw)
                return
            st = reader.state
            reg = st.get("region")
            wanted = [s for s in st.get("slots", []) if s.get("wanted")]
            # jogo na tela: janela do jogo encontrada ou unidades de verdade lidas na faixa da loja
            game_visible = bool(reg and (reg.get("window") or sum(1 for x in st.get("slots", []) if x.get("unit")) >= 2))
            if not (reg and st.get("running") and game_visible and wanted and reader.mark_game):
                hide()
                root.after(300, draw)
                return
            x1, _y1, x2, _y2 = reg["strip"]
            top, bottom = reg["card_top"], reg["card_bottom"]
            pad = 4
            gx, gy, gw, gh = x1 - pad, top - pad, (x2 - x1) + 2 * pad, (bottom - top) + 2 * pad
            geo = f"{gw}x{gh}+{gx}+{gy}"
            if geo != state["geo"]:
                root.geometry(geo)
                canvas.config(width=gw, height=gh)
                state["geo"] = geo
            if not state["shown"]:
                root.deiconify()
                root.attributes("-topmost", True)
                root.update_idletasks()
                click_through()
                if not state["styled"]:  # sem garantia de que os cliques passam: não mostra nada
                    root.withdraw()
                    root.after(1000, draw)
                    return
                state["shown"] = True
            canvas.delete("all")
            slot_w = (x2 - x1) / 5
            for s in wanted:
                # destaque discreto: cantoneiras douradas e um fio fino, sem cobrir a carta
                l = int(pad + s["slot"] * slot_w) + 1
                r = int(pad + (s["slot"] + 1) * slot_w) - 6
                t, b = pad, gh - pad
                canvas.create_rectangle(l, t, r, b, outline="#C8AA6E", width=1)
                c = max(12, int((r - l) * 0.12))
                for (px, py, dx, dy) in ((l, t, 1, 1), (r, t, -1, 1), (l, b, 1, -1), (r, b, -1, -1)):
                    canvas.create_line(px, py, px + dx * c, py, fill="#F2D27C", width=3)
                    canvas.create_line(px, py, px, py + dy * c, fill="#F2D27C", width=3)
            root.after(250, draw)

        root.after(250, draw)
        try:
            root.mainloop()
        finally:
            # tudo do Tk é apagado aqui mesmo, na thread dele
            try:
                root.destroy()
            except Exception:
                core.log_swallowed()
            canvas = root = None
            state.clear()
            import gc
            gc.collect()
