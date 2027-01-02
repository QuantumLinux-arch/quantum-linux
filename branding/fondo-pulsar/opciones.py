"""Propuestas del fondo «Pulsar» (Quantum 2.0), en el mismo estilo que «Onda»: líneas de luz con núcleo
nítido y resplandor, sobre un fondo noche. Un púlsar es una estrella que gira y lanza haces de luz como un faro.
  python3 opciones.py   → a-latido.png, b-faro.png, c-ecos.png, d-espiral.png (1920x1080) y hoja.png"""
import math
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).parent
W, H = 1920, 1080
# violeta helado (Onda era celeste → azul)
STOPS = [(0.00, (0xE4, 0xDC, 0xFF)), (0.35, (0xB3, 0x9C, 0xFF)), (0.70, (0x86, 0x62, 0xFF)), (1.00, (0x5A, 0x3D, 0xF5))]
CX, CY = 0.60, 0.58          # dónde está la estrella (un poco a la derecha, como la luz de Onda)

y = np.linspace(0, 1, H, dtype=np.float32)[:, None]
x = np.linspace(0, 1, W, dtype=np.float32)[None, :]
PX = (x - CX) * W            # coordenadas en píxeles desde la estrella
PY = (y - CY) * H


def ramp(u):
    u = np.clip(u, 0, 1)
    out = np.zeros(np.shape(u) + (3,), np.float32)
    for (a, ca), (b, cb) in zip(STOPS, STOPS[1:]):
        m = (u >= a) & (u <= b)
        k = ((u[m] - a) / (b - a))[..., None]
        out[m] = (np.array(ca) * (1 - k) + np.array(cb) * k) / 255
    return out


def base():
    top, bot = np.array([0x06, 0x05, 0x18]) / 255, np.array([0x10, 0x0B, 0x30]) / 255
    img = np.broadcast_to(top * (1 - y[..., None]) + bot * y[..., None], (H, W, 3)).astype(np.float32).copy()
    halo = np.exp(-((PX / 900) ** 2 + (PY / 520) ** 2))
    img += halo[..., None] * np.array([0.07, 0.04, 0.16], np.float32)
    return img


def line(img, d, col, strength=1.0):
    """Suma una línea de luz dada su distancia en píxeles (d) y su color por píxel."""
    core = np.exp(-(d / 1.6) ** 2)
    glow = np.exp(-(d / 9) ** 2) * 0.55 + np.exp(-(d / 38) ** 2) * 0.22
    img += col * ((core * 1.25 + glow) * strength)[..., None]
    img += (core * 0.35 * strength)[..., None]


def star(img, r=1.0):
    d = np.sqrt(PX ** 2 + PY ** 2)
    img += (np.exp(-(d / (5 * r)) ** 2) * 1.6)[..., None]
    img += ramp(np.full(d.shape, 0.3))[..., :] * (np.exp(-(d / (28 * r)) ** 2) * 0.9 + np.exp(-(d / (120 * r)) ** 2) * 0.35)[..., None]


def finish(img, name):
    vig = 1 - 0.35 * (((x - 0.5) * 1.1) ** 2 + ((y - 0.5) * 1.3) ** 2)
    img *= vig[..., None]
    img += np.random.default_rng(3).normal(0, 0.6 / 255, img.shape).astype(np.float32)
    Image.fromarray((np.clip(img, 0, 1) * 255).astype(np.uint8)).save(HERE / name, optimize=True)


# ------------------------------------------------------------ A · Latido
def latido():
    """Una línea recta y tranquila que en un punto da un pulso agudo (como la señal de un púlsar)."""
    img = base()
    xs = x[0]
    t = (xs - CX) * W / 46                                     # ancho del pulso
    yl = (CY - 0.205 * np.exp(-t ** 2) * (1 - 0.35 * t)          # pulso principal (algo asimétrico)
          + 0.06 * np.exp(-((xs - CX - 0.055) * W / 30) ** 2)    # el pulso de rebote, más chico
          - 0.025 * np.exp(-((xs - CX + 0.03) * W / 22) ** 2))   # un pequeño valle antes
    dy = np.gradient(yl, xs) * (H / W)
    d = np.abs(y - yl[None, :]) * H / np.sqrt(1 + dy[None, :] ** 2)
    col = ramp(np.clip(1 - np.abs(xs - CX) * 1.6, 0, 1) ** 0.6 * -1 + 1)[None, :, :]   # más blanca en el pulso
    line(img, d, col)
    below = (y > yl[None, :]) * np.exp(-np.clip(y - yl[None, :], 0, None) * H / 230)
    img += col * (below * 0.08)[..., None]
    finish(img, "a-latido.png")


# ------------------------------------------------------------ B · Faro
def faro():
    """La estrella con sus dos haces de luz cruzando la pantalla, como un faro en el espacio."""
    img = base()
    for ang, k in ((-0.42, 1.0), (-0.42 + math.pi, 0.75)):
        ux, uy = math.cos(ang), math.sin(ang)
        along = PX * ux + PY * uy
        perp = np.abs(-PX * uy + PY * ux)
        m = along > 0
        width = 1 + along * 0.018                              # el haz se abre con la distancia
        d = np.where(m, perp / width, 1e4)
        fade = np.where(m, np.exp(-along / 1500), 0)
        col = ramp(np.clip(along / 1400, 0, 1))
        core = np.exp(-(d / 1.4) ** 2); glow = np.exp(-(d / 7) ** 2) * 0.5 + np.exp(-(d / 30) ** 2) * 0.22
        img += col * ((core * 1.1 + glow) * fade * k)[..., None]
    # anillos muy tenues alrededor
    r = np.sqrt(PX ** 2 + (PY / 0.42) ** 2)
    for R, a in ((170, 0.35), (330, 0.2)):
        line(img, np.abs(r - R) * 0.42, ramp(np.full(r.shape, 0.55)), a)
    star(img, 1.1)
    finish(img, "b-faro.png")


# ------------------------------------------------------------ C · Ecos
def ecos():
    """Pulsos que salen de la estrella como ondas en el agua, vistas en perspectiva (eco de Onda)."""
    img = base()
    r = np.sqrt(PX ** 2 + (PY / 0.36) ** 2)                   # elipses: anillos sobre un plano
    for i, R in enumerate((120, 260, 430, 640, 900)):
        a = 1.0 * (0.72 ** i)
        line(img, np.abs(r - R) * 0.36 * (1 + i * 0.1), ramp(np.full(r.shape, i / 4)), a)
    star(img)
    finish(img, "c-ecos.png")


# ------------------------------------------------------------ D · Espiral
def espiral():
    """El haz al girar deja una espiral de luz que se abre y se apaga hacia afuera."""
    img = base()
    sx, sy = PX, PY / 0.55
    r = np.sqrt(sx ** 2 + sy ** 2)
    th = np.arctan2(sy, sx)
    b = 95 / (2 * math.pi)                                    # separación entre vueltas
    best = np.full(r.shape, 1e4, np.float32)
    rr = np.zeros(r.shape, np.float32)
    for k in range(0, 9):
        R = b * (th + math.pi + 2 * math.pi * k) + 18
        dd = np.abs(r - R)
        m = dd < best
        best = np.where(m, dd, best); rr = np.where(m, R, rr)
    fade = np.exp(-rr / 520)
    col = ramp(np.clip(rr / 700, 0, 1))
    core = np.exp(-(best * 0.62 / 1.5) ** 2); glow = np.exp(-(best * 0.62 / 8) ** 2) * 0.5 + np.exp(-(best * 0.62 / 30) ** 2) * 0.18
    img += col * ((core * 1.2 + glow) * fade)[..., None]
    star(img)
    finish(img, "d-espiral.png")


if __name__ == "__main__":
    latido(); faro(); ecos(); espiral()
    names = [("a-latido", "A · Latido"), ("b-faro", "B · Faro"), ("c-ecos", "C · Ecos"), ("d-espiral", "D · Espiral")]
    F = ImageFont.truetype("/usr/share/fonts/inter/Inter.ttc", 34)
    sheet = Image.new("RGB", (2 * 960 + 60, 2 * 600 + 40), "#15141c")
    d = ImageDraw.Draw(sheet)
    for i, (n, t) in enumerate(names):
        im = Image.open(HERE / f"{n}.png").resize((940, 529))
        X, Y = 20 + (i % 2) * 960, 20 + (i // 2) * 600
        sheet.paste(im, (X, Y))
        d.text((X + 10, Y + 540), t, font=F, fill="#e8e6f0")
    sheet.save(HERE / "hoja.png")
    print("listo")
