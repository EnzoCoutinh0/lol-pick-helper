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


def _dpi_aware():
    import ctypes
    try:  # coordenadas em pixels reais mesmo com escala do Windows (125%, 150%...)
        ctypes.windll.shcore.SetProcessDpiAwareness(2)
    except Exception:
        try:
            ctypes.windll.user32.SetProcessDPIAware()
        except Exception:
            pass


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
    if not hwnd:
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
        """Lê a loja uma vez: [{slot, unit, text}] (unit = chave da unidade reconhecida ou None)."""
        from PIL import ImageGrab, ImageOps
        reg = self.region()
        x1, y1, x2, y2 = reg["strip"]
        img = ImageGrab.grab(bbox=(x1, y1, x2, y2), all_screens=True)
        slot_w = (x2 - x1) / 5
        scale = 3
        targets = self.get_targets()
        names = targets.get("units", {})
        by_norm = {_norm(v): k for k, v in names.items() if _norm(v)}
        slots = []
        for i in range(5):
            # cada carta separada: o nome fica à esquerda e o custo à direita
            card = img.crop((int(i * slot_w), 0, int((i + 1) * slot_w - slot_w * 0.03), img.height))
            gray = ImageOps.autocontrast(ImageOps.grayscale(card))
            big = ImageOps.invert(gray).resize((card.width * scale, card.height * scale))
            words = [w[0] for w in sorted(self._ocr(big), key=lambda w: w[1])]
            words = [w for w in words if re.search(r"[A-Za-zÀ-ÿ]{2,}", w)]
            raw = " ".join(words)
            slots.append({"slot": i, "unit": _match(words, by_norm), "text": raw})
        for s in slots:
            s["wanted"] = s["unit"] in targets.get("wanted", set())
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
                    pass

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
                self.state["error"] = f"Não consegui ler a loja ({e.__class__.__name__}: {e})"
            self._stop.wait(0.9)


def _match(words, by_norm):
    """Acha a unidade pelo nome lido, tolerando sujeira antes/depois e letras trocadas."""
    cands = []
    for i in range(len(words)):
        cands.append(_norm(words[i]))
        if i + 1 < len(words):
            cands.append(_norm(words[i] + words[i + 1]))
        if i + 2 < len(words):
            cands.append(_norm(words[i] + words[i + 1] + words[i + 2]))
    cands = [c for c in cands if len(c) >= 3]
    for c in cands:  # exato primeiro
        if c in by_norm:
            return by_norm[c]
    best = None
    for c in cands:
        for nn, k in by_norm.items():
            if len(nn) >= 4 and (c.startswith(nn) or (len(c) >= 4 and nn.startswith(c))):
                if best is None or len(nn) > best[0]:
                    best = (len(nn), k)
    if best:
        return best[1]
    for c in cands:
        for nn, k in by_norm.items():
            if len(nn) >= 4 and _close(nn, c):
                return k
    return None


def _close(a, b):
    """Distância de edição pequena (até 2 letras) entre dois nomes."""
    if abs(len(a) - len(b)) > 2:
        return False
    prev = list(range(len(b) + 1))
    for i, ca in enumerate(a, 1):
        cur = [i]
        for j, cb in enumerate(b, 1):
            cur.append(min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + (ca != cb)))
        prev = cur
    return prev[-1] <= 2


class Highlighter:
    """Camada transparente, sempre por cima e que deixa os cliques passarem, com molduras na loja."""

    def __init__(self, reader):
        self.reader = reader
        self._stop = threading.Event()
        self._thread = None

    def start(self):
        if os.name != "nt":
            return
        self._thread = threading.Thread(target=self._run, daemon=True)
        self._thread.start()

    def stop(self):
        self._stop.set()

    def _run(self):
        import ctypes
        import tkinter as tk
        try:
            root = tk.Tk()
        except Exception:
            return
        u32 = ctypes.windll.user32
        vx, vy = u32.GetSystemMetrics(76), u32.GetSystemMetrics(77)  # tela virtual (vários monitores)
        w, h = u32.GetSystemMetrics(78) or self.reader._screen()[0], u32.GetSystemMetrics(79) or self.reader._screen()[1]
        key = "#010203"
        root.overrideredirect(True)
        root.attributes("-topmost", True)
        root.geometry(f"{w}x{h}+{vx}+{vy}")
        root.configure(bg=key)
        root.attributes("-transparentcolor", key)
        canvas = tk.Canvas(root, bg=key, highlightthickness=0, width=w, height=h)
        canvas.pack(fill="both", expand=True)
        root.update_idletasks()
        try:  # cliques atravessam a camada (WS_EX_LAYERED | WS_EX_TRANSPARENT | WS_EX_TOOLWINDOW)
            hwnd = ctypes.windll.user32.GetParent(root.winfo_id())
            style = ctypes.windll.user32.GetWindowLongW(hwnd, -20)
            ctypes.windll.user32.SetWindowLongW(hwnd, -20, style | 0x80000 | 0x20 | 0x80)
        except Exception:
            pass

        def draw():
            if self._stop.is_set():
                root.destroy()
                return
            canvas.delete("all")
            st = self.reader.state
            reg = st.get("region")
            if reg and st.get("running"):
                x1, _y1, x2, _y2 = reg["strip"]
                x1, x2 = x1 - vx, x2 - vx
                reg = {**reg, "card_top": reg["card_top"] - vy, "card_bottom": reg["card_bottom"] - vy}
                slot_w = (x2 - x1) / 5
                for s in st.get("slots", []):
                    if not s.get("wanted"):
                        continue
                    # destaque discreto: cantoneiras douradas e um fio fino, sem cobrir a carta
                    l = int(x1 + s["slot"] * slot_w) + 1
                    r = int(x1 + (s["slot"] + 1) * slot_w) - 6
                    t, b = reg["card_top"], reg["card_bottom"]
                    canvas.create_rectangle(l, t, r, b, outline="#C8AA6E", width=1)
                    c = max(12, int((r - l) * 0.12))
                    for (px, py, dx, dy) in ((l, t, 1, 1), (r, t, -1, 1), (l, b, 1, -1), (r, b, -1, -1)):
                        canvas.create_line(px, py, px + dx * c, py, fill="#F2D27C", width=3)
                        canvas.create_line(px, py, px, py + dy * c, fill="#F2D27C", width=3)
            root.after(250, draw)

        root.after(250, draw)
        root.mainloop()
