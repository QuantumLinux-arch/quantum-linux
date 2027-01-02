"""Logo con dos anillos: qué va dentro del círculo. A: nada; B: QUANTUM espaciado arriba; C: QUANTUM en arco; D: núcleo de luz.
  python3 centro.py  → c-vacio.png, c-quantum.png, c-arco.png, c-nucleo.png y hoja-centro.png"""
import math
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont
from opciones import S, x, y, ramp, add, finish
from eclipse import r, th0, RR, INSIDE, orbit_d, on_orbit
from final import PALETTES
from dosanillos import RINGS, ELEC, col

HERE = Path(__file__).parent
ST = PALETTES["equilibrado"]
FONT = "/usr/share/fonts/inter/Inter.ttc"


def spaced_mask(txt, size, spacing, cy):
    f = ImageFont.truetype(FONT, size, index=8)
    m = Image.new("L", (S, S), 0); d = ImageDraw.Draw(m)
    ws = [d.textlength(ch, font=f) for ch in txt]
    X = S / 2 - (sum(ws) + spacing * (len(txt) - 1)) / 2
    bb = d.textbbox((0, 0), txt, font=f)
    Y = S / 2 + cy - (bb[1] + bb[3]) / 2
    for ch, w in zip(txt, ws):
        d.text((X, Y), ch, font=f, fill=255); X += w + spacing
    return np.asarray(m, np.float32) / 255


def arc_mask(txt, size, radius, span):
    """letras sobre un arco (arriba, por dentro del borde), cada una girada hacia el centro."""
    f = ImageFont.truetype(FONT, size, index=8)
    m = Image.new("L", (S, S), 0)
    n = len(txt)
    for i, ch in enumerate(txt):
        a = -math.pi / 2 + (i - (n - 1) / 2) * span / (n - 1)
        g = Image.new("L", (size * 2, size * 2), 0)
        dg = ImageDraw.Draw(g)
        w = dg.textlength(ch, font=f)
        bb = dg.textbbox((0, 0), ch, font=f)
        dg.text((size - w / 2, size - (bb[1] + bb[3]) / 2), ch, font=f, fill=255)
        g = g.rotate(-math.degrees(a + math.pi / 2), resample=Image.BICUBIC)
        px, py = S / 2 + radius * math.cos(a), S / 2 + radius * math.sin(a)
        m.paste(g, (int(px - size), int(py - size)), g)
    return np.asarray(m, np.float32) / 255


def glow_text(img, mask, cy0=-110):
    tcol = ramp(np.clip(0.2 + (y - cy0 + 60) / 300 * 0.6, 0, 1), ST)
    m8 = Image.fromarray((mask * 255).astype(np.uint8))
    g1 = np.asarray(m8.filter(ImageFilter.GaussianBlur(5)), np.float32) / 255
    g2 = np.asarray(m8.filter(ImageFilter.GaussianBlur(22)), np.float32) / 255
    img += tcol * (mask * 1.0 + g1 * 0.8 + g2 * 0.45)[..., None] + (mask * 0.5)[..., None]


def render(name, inner=None):
    img = np.zeros((S, S, 3), np.float32) + np.array([0x07, 0x07, 0x1A], np.float32) / 255
    img += np.exp(-((x / 420) ** 2 + (y / 420) ** 2))[..., None] * np.array([0.03, 0.03, 0.10], np.float32)
    ds, fronts, cols = [], [], []
    for a, b, rot in RINGS:
        c, s = math.cos(rot), math.sin(rot)
        ds.append(orbit_d(a, b, rot)); fronts.append((-x * s + y * c) > 0)
        cols.append(ramp(0.15 + 0.7 * (0.5 + 0.5 * (x * c + y * s) / a), ST))
    for d, f, oc in zip(ds, fronts, cols):
        add(img, d, oc, 0.75 * np.where(f, 0.0, 1 - INSIDE))
    img *= (1 - 0.80 * INSIDE)[..., None]
    img += (INSIDE * np.exp(-((RR - r) / 70) ** 2) * 0.10)[..., None] * np.array([0.45, 0.45, 1.0], np.float32)
    if inner: inner(img)
    for d, f, oc in zip(ds, fronts, cols):
        add(img, d, oc, 0.75 * np.where(f, 1.0, 0.0))
    add(img, np.abs(r - RR), ramp(0.1 + 0.6 * (0.5 + 0.5 * np.sin(th0 - 0.9)), ST), 1.1)
    for i, ang in ELEC:
        p = on_orbit(*RINGS[i], ang)
        dd = np.sqrt((x - p[0]) ** 2 + (y - p[1]) ** 2)
        img += (np.exp(-(dd / 8) ** 2) * 2.0)[..., None] + col(0.3) * (np.exp(-(dd / 20) ** 2) + np.exp(-(dd / 60) ** 2) * 0.22)[..., None]
    finish(img, f"c-{name}.png")


def quantum(img):
    glow_text(img, spaced_mask("QUANTUM", 56, 16, -112))
    # línea fina de luz bajo el nombre, que se apaga en las puntas
    d = np.abs(y - (-66))
    k = np.exp(-(x / 150) ** 4)
    add(img, d, ramp(np.clip(0.3 + x / 600, 0, 1), ST), 0.55 * k, thin=1.2, glow=0.5)


def arco(img):
    glow_text(img, arc_mask("QUANTUM", 50, 232, math.radians(96)), cy0=-230)


def nucleo(img):
    d = np.sqrt(x ** 2 + (y + 20) ** 2)
    img += (np.exp(-(d / 10) ** 2) * 1.8)[..., None] + col(0.35) * (np.exp(-(d / 34) ** 2) * 0.9 + np.exp(-(d / 110) ** 2) * 0.25)[..., None]


if __name__ == "__main__":
    render("vacio"); render("quantum", quantum); render("arco", arco); render("nucleo", nucleo)
    F = ImageFont.truetype(FONT, 26)
    names = [("vacio", "A · Sin nada"), ("quantum", "B · QUANTUM arriba"), ("arco", "C · QUANTUM en arco"), ("nucleo", "D · Núcleo de luz")]
    sheet = Image.new("RGB", (4 * 400 + 50, 500), "#0d0d18")
    dr = ImageDraw.Draw(sheet)
    for i, (n, t) in enumerate(names):
        im = Image.open(HERE / f"c-{n}.png")
        X = 10 + i * 410
        sheet.paste(im.resize((390, 390)), (X, 10))
        sheet.paste(im.resize((56, 56), Image.LANCZOS), (X + 167, 405))
        dr.text((X + 195, 480), t, font=F, fill="#e8e8f4", anchor="mm")
    sheet.save(HERE / "hoja-centro.png")
    print("listo")
