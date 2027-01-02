"""Propuestas 2 del fondo «Pulsar»: un círculo de neón con imperfecciones suaves en el centro y una línea
diagonal que pasa por detrás. Rosado con degradado a morado, mismo estilo de líneas brillantes que «Onda».
  python3 opciones2.py  → 2a-anillo.png, 2b-eclipse.png, 2c-trazo.png, 2d-halo.png y hoja2.png"""
import math
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).parent
W, H = 1920, 1080
# rosado → magenta → morado
STOPS = [(0.00, (0xFF, 0xB3, 0xD9)), (0.30, (0xFF, 0x6F, 0xB5)), (0.62, (0xD9, 0x5C, 0xFF)), (1.00, (0x7B, 0x4D, 0xFF))]
y = np.linspace(0, 1, H, dtype=np.float32)[:, None]
x = np.linspace(0, 1, W, dtype=np.float32)[None, :]
PX, PY = (x - 0.5) * W, (y - 0.5) * H          # píxeles desde el centro
R0 = 250.0                                      # radio del círculo
ANG = math.radians(-28)                         # la diagonal


def ramp(u):
    u = np.clip(u, 0, 1)
    out = np.zeros(np.shape(u) + (3,), np.float32)
    for (a, ca), (b, cb) in zip(STOPS, STOPS[1:]):
        m = (u >= a) & (u <= b)
        k = ((u[m] - a) / (b - a))[..., None]
        out[m] = (np.array(ca) * (1 - k) + np.array(cb) * k) / 255
    return out


def base():
    top, bot = np.array([0x0C, 0x05, 0x14]) / 255, np.array([0x1A, 0x09, 0x27]) / 255
    img = np.broadcast_to(top * (1 - y[..., None]) + bot * y[..., None], (H, W, 3)).astype(np.float32).copy()
    img += np.exp(-((PX / 820) ** 2 + (PY / 520) ** 2))[..., None] * np.array([0.10, 0.03, 0.12], np.float32)
    return img


def glow(d, k=1.0, thin=1.6):
    core = np.exp(-(d / thin) ** 2)
    g = np.exp(-(d / 9) ** 2) * 0.55 + np.exp(-(d / 38) ** 2) * 0.22
    return core * 1.25 * k, g * k, core * 0.35 * k


def add(img, d, col, k=1.0, thin=1.6):
    c, g, white = glow(d, k, thin)
    img += col * (c + g)[..., None] + white[..., None]


def ring_dist(seed=0.0, amp=1.0, scale=1.0):
    th = np.arctan2(PY, PX)
    r = np.sqrt(PX ** 2 + PY ** 2)
    rr = R0 * scale * (1 + amp * (0.022 * np.sin(3 * th + 1.0 + seed) + 0.013 * np.sin(5 * th + 2.3 + seed * 1.7)
                                  + 0.007 * np.sin(8 * th + 0.4 + seed * 2.9)))
    return np.abs(r - rr), r, rr, th


def line_dist():
    ux, uy = math.cos(ANG), math.sin(ANG)
    along = PX * ux + PY * uy
    perp = np.abs(-PX * uy + PY * ux)
    return perp, along


def line_color(along):
    return ramp(np.clip((along + 1000) / 2000, 0, 1))[..., :]


def ring_color(th):
    return ramp(0.15 + 0.5 * (0.5 + 0.5 * np.sin(th - 0.9)))


def finish(img, name):
    vig = 1 - 0.38 * (((x - 0.5) * 1.1) ** 2 + ((y - 0.5) * 1.3) ** 2)
    img *= vig[..., None]
    img += np.random.default_rng(5).normal(0, 0.6 / 255, img.shape).astype(np.float32)
    Image.fromarray((np.clip(img, 0, 1) * 255).astype(np.uint8)).save(HERE / name, optimize=True)


def anillo():
    """A: el anillo encima; la línea pasa por detrás (se corta un poco donde lo cruza) y se ve por dentro."""
    img = base()
    dr, r, rr, th = ring_dist()
    perp, along = line_dist()
    gap = 1 - 0.92 * np.exp(-(dr / 14) ** 2)
    add(img, perp, line_color(along) * 1.0, 0.9 * gap)
    add(img, dr, ring_color(th), 1.0)
    finish(img, "2a-anillo.png")


def eclipse():
    """B: un disco oscuro con el borde encendido, delante de la línea (la tapa por dentro), como un eclipse."""
    img = base()
    dr, r, rr, th = ring_dist()
    perp, along = line_dist()
    inside = np.clip((rr - r) / 3, 0, 1)
    add(img, perp, line_color(along), 0.95 * (1 - inside))
    img *= (1 - 0.75 * inside)[..., None]                       # el disco tapa el fondo
    img += (inside * np.exp(-((rr - r) / 60) ** 2) * 0.10)[..., None] * np.array([1.0, 0.35, 0.8], np.float32)   # brillo interior del borde
    add(img, dr, ring_color(th), 1.1)
    finish(img, "2b-eclipse.png")


def trazo():
    """C: el círculo dibujado con tres trazos finos que no coinciden del todo, como neón hecho a mano."""
    img = base()
    perp, along = line_dist()
    dr0, r, rr, th = ring_dist()
    gap = 1 - 0.9 * np.exp(-(dr0 / 18) ** 2)
    add(img, perp, line_color(along), 0.85 * gap)
    for seed, amp, sc, k in ((0.0, 1.0, 1.0, 1.0), (1.9, 1.4, 1.012, 0.55), (4.1, 1.8, 0.99, 0.4)):
        dr, _, _, th = ring_dist(seed, amp, sc)
        add(img, dr, ring_color(th + seed * 0.3), k, thin=1.3)
    finish(img, "2c-trazo.png")


def halo():
    """D: el anillo más grueso y con un halo suave de color por dentro; la línea por detrás, que brilla al salir."""
    img = base()
    dr, r, rr, th = ring_dist(amp=1.2)
    perp, along = line_dist()
    inside = np.clip((rr - r) / 3, 0, 1)
    add(img, perp, line_color(along), 1.0 * (1 - 0.65 * inside) * (1 - 0.9 * np.exp(-(dr / 16) ** 2)))
    img += (np.exp(-((rr - r).clip(0) / 120) ** 2) * inside)[..., None] * ramp(np.full(r.shape, 0.45)) * 0.16
    add(img, dr, ring_color(th), 1.25, thin=2.6)
    finish(img, "2d-halo.png")


if __name__ == "__main__":
    anillo(); eclipse(); trazo(); halo()
    names = [("2a-anillo", "A · Anillo"), ("2b-eclipse", "B · Eclipse"), ("2c-trazo", "C · Trazo a mano"), ("2d-halo", "D · Halo")]
    F = ImageFont.truetype("/usr/share/fonts/inter/Inter.ttc", 34)
    sheet = Image.new("RGB", (2 * 960 + 60, 2 * 600 + 40), "#15101a")
    dd = ImageDraw.Draw(sheet)
    for i, (n, t) in enumerate(names):
        im = Image.open(HERE / f"{n}.png").resize((940, 529))
        X, Y = 20 + (i % 2) * 960, 20 + (i // 2) * 600
        sheet.paste(im, (X, Y))
        dd.text((X + 10, Y + 540), t, font=F, fill="#f0e6f0")
    sheet.save(HERE / "hoja2.png")
    print("listo")
