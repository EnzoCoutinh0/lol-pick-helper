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

# Posição da loja em proporção da tela (medida em 1920x1080, 16:9).
SHOP_LEFT, SHOP_RIGHT = 0.2505, 0.7555     # faixa das 5 cartas
NAME_TOP, NAME_BOTTOM = 0.952, 0.995       # linha dos nomes
CARD_TOP = 0.862                           # topo das cartas (para as molduras)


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
        if self._thread and self._thread.is_alive():
            return
        if not self.available():
            return
        self._stop.clear()
        self.state.update(running=True, error=None)
        self._thread = threading.Thread(target=self._run, daemon=True)
        self._thread.start()
        self._overlay = Highlighter(self)
        self._overlay.start()

    def stop(self):
        self._stop.set()
        self.state.update(running=False, slots=[])
        if self._overlay:
            self._overlay.stop()
            self._overlay = None

    def _screen(self):
        import ctypes
        try:  # coordenadas em pixels reais mesmo com escala do Windows (125%, 150%...)
            ctypes.windll.shcore.SetProcessDpiAwareness(2)
        except Exception:
            pass
        u = ctypes.windll.user32
        return u.GetSystemMetrics(0), u.GetSystemMetrics(1)

    def region(self):
        w, h = self._screen()
        # telas mais largas que 16:9: a interface do TFT fica centralizada em 16:9
        ui_w = min(w, int(h * 16 / 9))
        x0 = (w - ui_w) // 2
        dy = self.offset_y * h
        return {
            "w": w, "h": h, "x0": x0, "ui_w": ui_w,
            "strip": (x0 + int(ui_w * SHOP_LEFT), int(h * NAME_TOP + dy), x0 + int(ui_w * SHOP_RIGHT), int(h * NAME_BOTTOM + dy)),
            "card_top": int(h * CARD_TOP + dy), "card_bottom": int(h * NAME_BOTTOM + dy),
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
        writer = DataWriter()
        writer.write_bytes(list(rgba.tobytes("raw", "BGRA")))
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
        img = ImageGrab.grab(bbox=(x1, y1, x2, y2), all_screens=False)
        scale = 3
        big = ImageOps.autocontrast(ImageOps.grayscale(img)).resize((img.width * scale, img.height * scale))
        words = self._ocr(big)
        slot_w = (x2 - x1) / 5
        texts = {i: [] for i in range(5)}
        for text, x, y, w, h in words:
            cx = x / scale + w / scale / 2
            i = int(cx // slot_w)
            if 0 <= i < 5 and not text.isdigit():
                texts[i].append((x, text))
        targets = self.get_targets()
        names = targets.get("units", {})
        by_norm = {_norm(v): k for k, v in names.items()}
        slots = []
        for i in range(5):
            raw = " ".join(t for _, t in sorted(texts[i]))
            n = _norm(raw)
            unit = by_norm.get(n)
            if unit is None and len(n) >= 3:  # tolera letras lidas errado / nomes cortados
                for nn, k in by_norm.items():
                    if nn and (nn.startswith(n) or n.startswith(nn) or _close(nn, n)):
                        unit = k
                        break
            slots.append({"slot": i, "unit": unit, "text": raw, "wanted": unit in targets.get("wanted", set())})
        return slots, reg

    def snapshot(self, path):
        """Salva uma imagem da faixa da loja (ajuda a calibrar a posição)."""
        from PIL import ImageGrab
        reg = self.region()
        x1, y1, x2, y2 = reg["strip"]
        ImageGrab.grab(bbox=(x1, reg["card_top"] - 10, x2, y2 + 10)).save(path)
        return path

    def _run(self):
        while not self._stop.is_set():
            try:
                slots, reg = self.read_once()
                self.state.update(slots=slots, error=None, updated=time.time(), region=reg)
                if self.on_update:
                    self.on_update()
            except Exception as e:
                self.state["error"] = f"Não consegui ler a loja ({e.__class__.__name__}: {e})"
            self._stop.wait(0.9)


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
        w, h = self.reader._screen()
        key = "#010203"
        root.overrideredirect(True)
        root.attributes("-topmost", True)
        root.geometry(f"{w}x{h}+0+0")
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
                slot_w = (x2 - x1) / 5
                for s in st.get("slots", []):
                    if not s.get("unit"):
                        continue
                    left = int(x1 + s["slot"] * slot_w) + 2
                    right = int(x1 + (s["slot"] + 1) * slot_w) - 4
                    color = "#F2C94C" if s.get("wanted") else "#7FA7D9"
                    width = 5 if s.get("wanted") else 2
                    canvas.create_rectangle(left, reg["card_top"], right, reg["card_bottom"], outline=color, width=width)
                    if s.get("wanted"):
                        canvas.create_rectangle(left, reg["card_top"] - 26, left + 112, reg["card_top"] - 2,
                                                fill="#C8AA6E", outline="")
                        canvas.create_text(left + 8, reg["card_top"] - 14, text="COMPRAR", anchor="w",
                                           fill="#0A1428", font=("Segoe UI Semibold", 11))
            root.after(250, draw)

        root.after(250, draw)
        root.mainloop()
