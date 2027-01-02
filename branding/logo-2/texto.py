"""Logo equilibrado (azul → morado) con algo dentro del círculo: una Q o el nombre QUANTUM, en Inter ExtraLight
(la letra del «QUANTUM» del video de Onda), con el mismo brillo de neón que las líneas.
  python3 texto.py  → t-q.png, t-quantum.png y hoja-texto.png"""
import math
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont
from opciones import S, x, y, ramp, add, finish
from eclipse import r, th0, RR, INSIDE, orbit_d, on_orbit
from final import PALETTES

HERE = Path(__file__).parent
ST = PALETTES["equilibrado"]
FONT = "/usr/share/fonts/inter/Inter.ttc"


def text_mask(txt, size, spacing, dy=0):
    f = ImageFont.truetype(FONT, size, index=8)            # ExtraLight
    m = Image.new("L", (S, S), 0)
    d = ImageDraw.Draw(m)
    widths = [d.textlength(ch, font=f) for ch in txt]
    total = sum(widths) + spacing * (len(txt) - 1)
    X = S / 2 - total / 2
    bb = d.textbbox((0, 0), txt, font=f)
    Y = S / 2 - (bb[1] + bb[3]) / 2 + dy
    for ch, w in zip(txt, widths):
        d.text((X, Y), ch, font=f, fill=255)
        X += w + spacing
    return np.asarray(m, np.float32) / 255


def render(name, mask):
    img = np.zeros((S, S, 3), np.float32) + np.array([0x07, 0x07, 0x1A], np.float32) / 255
    img += np.exp(-((x / 420) ** 2 + (y / 420) ** 2))[..., None] * np.array([0.03, 0.03, 0.10], np.float32)
    col = lambda u: ramp(np.full(r.shape, u), ST)
    a, b, rot = 430, 110, math.radians(-20)
    d = orbit_d(a, b, rot)
    c, s = math.cos(rot), math.sin(rot)
    front = (-x * s + y * c) > 0
    ocol = ramp(0.15 + 0.7 * (0.5 + 0.5 * (x * c + y * s) / a), ST)
    add(img, d, ocol, 0.8 * np.where(front, 1.0, 1 - INSIDE))
    img *= (1 - 0.80 * INSIDE)[..., None]
    img += (INSIDE * np.exp(-((RR - r) / 70) ** 2) * 0.10)[..., None] * np.array([0.45, 0.45, 1.0], np.float32)
    # el texto: núcleo casi blanco + brillo del color (de arriba a abajo, azul → morado)
    tcol = ramp(np.clip(0.2 + (y + 300) / 600 * 0.6, 0, 1), ST)
    g1 = np.asarray(Image.fromarray((mask * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(6)), np.float32) / 255
    g2 = np.asarray(Image.fromarray((mask * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(26)), np.float32) / 255
    img += tcol * (mask * 1.0 + g1 * 0.9 + g2 * 0.5)[..., None] + (mask * 0.45)[..., None]
    add(img, d, ocol, 0.8 * np.where(front, INSIDE, 0.0))
    add(img, np.abs(r - RR), ramp(0.1 + 0.6 * (0.5 + 0.5 * np.sin(th0 - 0.9)), ST), 1.1)
    for ang in (math.radians(60), math.radians(-150)):
        p = on_orbit(a, b, rot, ang)
        dd = np.sqrt((x - p[0]) ** 2 + (y - p[1]) ** 2)
        img += (np.exp(-(dd / 8) ** 2) * 2.0)[..., None] + col(0.3) * (np.exp(-(dd / 20) ** 2) + np.exp(-(dd / 60) ** 2) * 0.22)[..., None]
    finish(img, f"t-{name}.png")


if __name__ == "__main__":
    render("q", text_mask("Q", 330, 0, dy=-6))
    render("quantum", text_mask("QUANTUM", 60, 17, dy=-52))
    F = ImageFont.truetype(FONT, 28)
    sheet = Image.new("RGB", (2 * 520 + 40, 640), "#0d0d18")
    dr = ImageDraw.Draw(sheet)
    for i, (n, t) in enumerate((("q", "Con la Q"), ("quantum", "Con QUANTUM"))):
        im = Image.open(HERE / f"t-{n}.png")
        X = 20 + i * 520
        sheet.paste(im.resize((500, 500)), (X, 15))
        sheet.paste(im.resize((56, 56), Image.LANCZOS), (X + 222, 525))
        dr.text((X + 250, 612), t, font=F, fill="#e8e8f4", anchor="mm")
    sheet.save(HERE / "hoja-texto.png")
    print("listo")
