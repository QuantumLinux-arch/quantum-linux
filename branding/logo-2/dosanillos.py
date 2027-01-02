"""Logo con dos anillos cruzados en diagonal (pasan por detrás arriba y por delante abajo) y una Q dibujada con líneas
de neón en el centro. Tres Q distintas.
  python3 dosanillos.py  → q1.png, q2.png, q3.png y hoja-q.png"""
import math
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from opciones import S, x, y, ramp, add, finish, seg_d
from eclipse import r, th0, RR, INSIDE, orbit_d, on_orbit
from final import PALETTES

HERE = Path(__file__).parent
ST = PALETTES["equilibrado"]
RINGS = [(440, 92, math.radians(-20)), (425, 86, math.radians(28))]
ELEC = [(0, math.radians(60)), (1, math.radians(150))]   # los dos, en la parte de adelante


def col(u): return ramp(np.full(r.shape, u), ST)


# ------------------------------------------------------------ las Q (distancias en px)
def q_circle(R=96, cy=-26.0, wob=0.0):
    rq = np.sqrt(x ** 2 + (y - cy) ** 2)
    t = np.arctan2(y - cy, x)
    k = 1 + wob * (0.025 * np.sin(3 * t + 0.7) + 0.012 * np.sin(5 * t + 1.9))
    return np.abs(rq - R * k), t


def q1():
    """1: anillo perfecto y una cola recta y elegante que sale abajo a la derecha."""
    d, _ = q_circle()
    tail = seg_d((38, 40), (118, 120))
    return np.minimum(d, tail)


def q2():
    """2: la cola es la línea ondulada de Pulsar: nace dentro y sale ondeando."""
    d, _ = q_circle(wob=1.0)
    s = np.linspace(0, 1, 120)
    pts = [(32 + 100 * u, 34 + 92 * u + 11 * math.sin(u * 2 * math.pi * 1.4)) for u in s]
    tail = np.minimum.reduce([seg_d(pts[i], pts[i + 1]) for i in range(len(pts) - 1)])
    return np.minimum(d, tail)


def q3():
    """3: la cola es una pequeña órbita que se curva hacia afuera y termina en un punto de luz."""
    d, t = q_circle()
    s = np.linspace(0, 1, 90)
    pts = [(48 + 80 * u + 18 * math.sin(u * math.pi) * 0.6, 40 + 58 * u - 30 * math.sin(u * math.pi)) for u in s]
    tail = np.minimum.reduce([seg_d(pts[i], pts[i + 1]) for i in range(len(pts) - 1)])
    return np.minimum(d, tail), pts[-1]


def render(name, qd, dot=None):
    img = np.zeros((S, S, 3), np.float32) + np.array([0x07, 0x07, 0x1A], np.float32) / 255
    img += np.exp(-((x / 420) ** 2 + (y / 420) ** 2))[..., None] * np.array([0.03, 0.03, 0.10], np.float32)
    ds, fronts, cols = [], [], []
    for a, b, rot in RINGS:
        c, s = math.cos(rot), math.sin(rot)
        ds.append(orbit_d(a, b, rot)); fronts.append((-x * s + y * c) > 0)
        cols.append(ramp(0.15 + 0.7 * (0.5 + 0.5 * (x * c + y * s) / a), ST))
    for d, f, oc in zip(ds, fronts, cols):                      # partes de atrás (tapadas por el disco)
        add(img, d, oc, 0.75 * np.where(f, 0.0, 1 - INSIDE))
    img *= (1 - 0.80 * INSIDE)[..., None]
    img += (INSIDE * np.exp(-((RR - r) / 70) ** 2) * 0.10)[..., None] * np.array([0.45, 0.45, 1.0], np.float32)
    add(img, qd, ramp(np.clip(0.15 + (y + 160) / 340 * 0.7, 0, 1), ST), 1.05, thin=2.6)   # la Q
    if dot is not None:
        dd = np.sqrt((x - dot[0]) ** 2 + (y - dot[1]) ** 2)
        img += (np.exp(-(dd / 6) ** 2) * 1.6)[..., None] + col(0.6) * (np.exp(-(dd / 16) ** 2) * 0.8)[..., None]
    for d, f, oc in zip(ds, fronts, cols):                      # partes de adelante
        add(img, d, oc, 0.75 * np.where(f, 1.0, 0.0))
    add(img, np.abs(r - RR), ramp(0.1 + 0.6 * (0.5 + 0.5 * np.sin(th0 - 0.9)), ST), 1.1)
    for i, ang in ELEC:
        p = on_orbit(*RINGS[i], ang)
        dd = np.sqrt((x - p[0]) ** 2 + (y - p[1]) ** 2)
        img += (np.exp(-(dd / 8) ** 2) * 2.0)[..., None] + col(0.3) * (np.exp(-(dd / 20) ** 2) + np.exp(-(dd / 60) ** 2) * 0.22)[..., None]
    finish(img, f"{name}.png")


if __name__ == "__main__":
    render("q1", q1())
    render("q2", q2())
    d3, end = q3(); render("q3", d3, end)
    F = ImageFont.truetype("/usr/share/fonts/inter/Inter.ttc", 28)
    sheet = Image.new("RGB", (3 * 440 + 40, 540), "#0d0d18")
    dr = ImageDraw.Draw(sheet)
    for i, t in enumerate(("1 · Cola recta", "2 · Cola ondulada (Pulsar)", "3 · Cola en órbita")):
        im = Image.open(HERE / f"q{i + 1}.png")
        X = 20 + i * 440
        sheet.paste(im.resize((420, 420)), (X, 15))
        sheet.paste(im.resize((56, 56), Image.LANCZOS), (X + 182, 443))
        dr.text((X + 210, 520), t, font=F, fill="#e8e8f4", anchor="mm")
    sheet.save(HERE / "hoja-q.png")
    print("listo")
