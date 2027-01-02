"""Propuestas del logo renovado de Quantum: el mismo átomo (tres órbitas, el cubo y los electrones) hecho de
líneas de luz con brillo, como los fondos «Onda» y «Pulsar».
  python3 opciones.py  → a-neon.png, b-suave.png, c-eclipse.png, d-clasico.png (1024x1024) y hoja.png"""
import math
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).parent
S = 1024
y = np.linspace(-1, 1, S, dtype=np.float32)[:, None] * (S / 2)
x = np.linspace(-1, 1, S, dtype=np.float32)[None, :] * (S / 2)
PINK = [(0.00, (0xFF, 0xB3, 0xD9)), (0.30, (0xFF, 0x6F, 0xB5)), (0.62, (0xD9, 0x5C, 0xFF)), (1.00, (0x7B, 0x4D, 0xFF))]
BRAND = [(0.00, (0x9C, 0xF0, 0xFF)), (0.30, (0x4F, 0xD8, 0xFF)), (0.65, (0x6A, 0x5C, 0xFF)), (1.00, (0xB1, 0x4D, 0xFF))]


def ramp(u, stops):
    u = np.clip(u, 0, 1)
    out = np.zeros(np.shape(u) + (3,), np.float32)
    for (a, ca), (b, cb) in zip(stops, stops[1:]):
        m = (u >= a) & (u <= b)
        k = ((u[m] - a) / (b - a))[..., None]
        out[m] = (np.array(ca) * (1 - k) + np.array(cb) * k) / 255
    return out


def base(dark=(0x12, 0x07, 0x1E)):
    img = np.zeros((S, S, 3), np.float32) + np.array(dark, np.float32) / 255
    img += np.exp(-((x / 420) ** 2 + (y / 420) ** 2))[..., None] * np.array([0.07, 0.02, 0.09], np.float32)
    return img


def add(img, d, col, k=1.0, thin=2.2, glow=1.0):
    core = np.exp(-(d / thin) ** 2)
    g = (np.exp(-(d / 12) ** 2) * 0.55 + np.exp(-(d / 46) ** 2) * 0.22) * glow
    img += col * ((core * 1.25 + g) * k)[..., None] + (core * 0.35 * k)[..., None]


def ellipse_d(rot, a=400, b=148, wob=0.0, seed=0.0):
    """distancia (px) a una órbita elíptica girada; wob = imperfección suave del trazo."""
    c, s = math.cos(rot), math.sin(rot)
    u = x * c + y * s
    v = -x * s + y * c
    th = np.arctan2(v / b, u / a)
    k = 1 + wob * (0.018 * np.sin(3 * th + seed) + 0.010 * np.sin(5 * th + 2 * seed))
    f = np.sqrt((u / (a * k)) ** 2 + (v / (b * k)) ** 2) - 1
    gx = u / (a * a * k * k) / (f + 1 + 1e-6)
    gy = v / (b * b * k * k) / (f + 1 + 1e-6)
    return np.abs(f) / (np.sqrt(gx ** 2 + gy ** 2) + 1e-6), th


def seg_d(p0, p1):
    px, py = x - p0[0], y - p0[1]
    dx, dy = p1[0] - p0[0], p1[1] - p0[1]
    t = np.clip((px * dx + py * dy) / (dx * dx + dy * dy), 0, 1)
    return np.sqrt((px - t * dx) ** 2 + (py - t * dy) ** 2)


def cube_d(size=62):
    """el cubo en perspectiva isométrica, como líneas (las aristas visibles)."""
    h = size
    c = (0.0, 4.0)
    top = (c[0], c[1] - h); rgt = (c[0] + h * 0.87, c[1] - h * 0.5); lft = (c[0] - h * 0.87, c[1] - h * 0.5)
    brt = (c[0] + h * 0.87, c[1] + h * 0.5); blt = (c[0] - h * 0.87, c[1] + h * 0.5); bot = (c[0], c[1] + h)
    edges = [(top, rgt), (top, lft), (lft, c), (rgt, c), (c, bot), (lft, blt), (rgt, brt), (blt, bot), (brt, bot)]
    return np.minimum.reduce([seg_d(a, b) for a, b in edges])


ROTS = (math.pi / 2, -math.pi / 6, math.pi / 6)
ELECTRONS = [(31.1 * 4, 59.7 * 4), (-91.1 * 4, 37.6 * 4)]      # donde estaban en el logo actual (escala 1024)


def electron(img, pos, col):
    d = np.sqrt((x - pos[0]) ** 2 + (y - pos[1]) ** 2)
    img += (np.exp(-(d / 9) ** 2) * 2.0)[..., None] + col * (np.exp(-(d / 22) ** 2) * 1.0 + np.exp(-(d / 70) ** 2) * 0.25)[..., None]


def finish(img, name):
    Image.fromarray((np.clip(img, 0, 1) * 255).astype(np.uint8)).save(HERE / name, optimize=True)


def neon():
    """A: el átomo de siempre en neón rosado→morado; el cubo, solo sus aristas."""
    img = base()
    for i, r in enumerate(ROTS):
        d, th = ellipse_d(r)
        add(img, d, ramp(0.2 + 0.6 * (0.5 + 0.5 * np.sin(th + i * 2.1)), PINK))
    add(img, cube_d(), ramp(np.full(x.shape, 0.25) * np.ones_like(y), PINK), 1.0, thin=1.8)
    for p in ELECTRONS: electron(img, p, ramp(np.full(x.shape, 0.3) * np.ones_like(y), PINK))
    finish(img, "a-neon.png")


def suave():
    """B: órbitas con imperfecciones suaves (como el círculo de Pulsar) y un núcleo de luz en vez del cubo."""
    img = base()
    for i, r in enumerate(ROTS):
        d, th = ellipse_d(r, wob=1.0, seed=i * 1.7)
        add(img, d, ramp(0.15 + 0.7 * (0.5 + 0.5 * np.sin(th + i * 2.1)), PINK), 0.95)
    d = np.sqrt(x ** 2 + y ** 2)
    img += (np.exp(-(d / 16) ** 2) * 2.2)[..., None] + ramp(np.full(x.shape, 0.3) * np.ones_like(y), PINK) * (np.exp(-(d / 50) ** 2) * 1.0 + np.exp(-(d / 150) ** 2) * 0.25)[..., None]
    for p in ELECTRONS: electron(img, p, ramp(np.full(x.shape, 0.3) * np.ones_like(y), PINK))
    finish(img, "b-suave.png")


def eclipse():
    """C: el núcleo es el disco oscuro con borde de neón de Pulsar; las órbitas pasan por detrás de él."""
    img = base()
    r = np.sqrt(x ** 2 + y ** 2)
    th0 = np.arctan2(y, x)
    rr = 112 * (1 + 0.02 * np.sin(3 * th0 + 1) + 0.012 * np.sin(5 * th0 + 2.3))
    inside = np.clip((rr - r) / 3, 0, 1)
    for i, rot in enumerate(ROTS):
        d, th = ellipse_d(rot)
        add(img, d, ramp(0.2 + 0.6 * (0.5 + 0.5 * np.sin(th + i * 2.1)), PINK), 1.0 * (1 - inside))
    img *= (1 - 0.8 * inside)[..., None]
    add(img, np.abs(r - rr), ramp(0.15 + 0.5 * (0.5 + 0.5 * np.sin(th0 - 0.9)), PINK), 1.1)
    for p in ELECTRONS: electron(img, p, ramp(np.full(x.shape, 0.3) * np.ones_like(y), PINK))
    finish(img, "c-eclipse.png")


def clasico():
    """D: igual que A, pero con los colores de siempre de Quantum (celeste → índigo → violeta)."""
    img = base((0x06, 0x08, 0x18))
    for i, r in enumerate(ROTS):
        d, th = ellipse_d(r)
        add(img, d, ramp(0.1 + 0.8 * (0.5 + 0.5 * np.sin(th + i * 2.1)), BRAND))
    add(img, cube_d(), ramp(np.full(x.shape, 0.3) * np.ones_like(y), BRAND), 1.0, thin=1.8)
    for p in ELECTRONS: electron(img, p, ramp(np.full(x.shape, 0.3) * np.ones_like(y), BRAND))
    finish(img, "d-clasico.png")


if __name__ == "__main__":
    neon(); suave(); eclipse(); clasico()
    names = [("a-neon", "A · Átomo de neón"), ("b-suave", "B · Órbitas suaves"), ("c-eclipse", "C · Átomo eclipse"), ("d-clasico", "D · Neón, colores de siempre")]
    F = ImageFont.truetype("/usr/share/fonts/inter/Inter.ttc", 30)
    sheet = Image.new("RGB", (4 * 440 + 50, 560), "#15101a")
    dr = ImageDraw.Draw(sheet)
    for i, (n, t) in enumerate(names):
        im = Image.open(HERE / f"{n}.png")
        X = 10 + i * 440
        sheet.paste(im.resize((420, 420)), (X + 10, 10))
        small = im.resize((64, 64), Image.LANCZOS)                 # cómo se ve chico (ícono de la barra)
        sheet.paste(small, (X + 188, 440))
        dr.text((X + 220, 530), t, font=F, fill="#f0e6f0", anchor="mm")
    sheet.save(HERE / "hoja.png")
    print("listo")
