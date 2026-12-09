"""Gera app.ico a partir da mesma geometria de docs/icon.svg (sem precisar de renderizador de SVG)."""
import os
from PIL import Image, ImageDraw

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
INK, BRASS, LIGHT, TEAL = "#0F1B2D", "#D4AE63", "#9AF2E6", "#2FB3A3"


def draw(size):
    k = 4  # desenha 4x maior e reduz, para suavizar as bordas
    s = size * k / 256
    im = Image.new("RGBA", (size * k, size * k), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    P = lambda pts: [(x * s, y * s) for x, y in pts]
    d.rounded_rectangle([8 * s, 8 * s, 248 * s, 248 * s], radius=56 * s, fill=INK)
    hexa = P([(128, 38), (206, 83), (206, 173), (128, 218), (50, 173), (50, 83)])
    d.line(hexa + hexa[:2], fill=BRASS, width=max(1, round(16 * s)), joint="curve")
    d.polygon(P([(128, 70), (128, 186), (86, 128)]), fill=LIGHT)
    d.polygon(P([(128, 70), (170, 128), (128, 186)]), fill=TEAL)
    return im.resize((size, size), Image.LANCZOS)


if __name__ == "__main__":
    sizes = [16, 24, 32, 48, 64, 128, 256]
    imgs = [draw(n) for n in sizes]
    imgs[-1].save(os.path.join(ROOT, "app.ico"), sizes=[(n, n) for n in sizes], append_images=imgs[:-1])
    imgs[-1].save(os.path.join(ROOT, "docs", "icon-256.png"))
    print("app.ico e docs/icon-256.png gerados")
