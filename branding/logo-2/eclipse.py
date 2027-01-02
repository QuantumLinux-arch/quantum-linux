"""Logo de Quantum dentro del eclipse de Pulsar: el disco oscuro con el borde de neón imperfecto, el cubo de líneas
al centro y los dos electrones orbitando. Seis variaciones leves.
  python3 eclipse.py  → e1..e6.png (1024x1024) y hoja-eclipse.png"""
import math
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from opciones import S, x, y, PINK, ramp, base, add, seg_d, finish

HERE = Path(__file__).parent
R = 300.0                                    # radio del círculo
r = np.sqrt(x ** 2 + y ** 2)
th0 = np.arctan2(y, x)
RR = R * (1 + 0.020 * np.sin(3 * th0 + 1.0) + 0.012 * np.sin(5 * th0 + 2.3) + 0.006 * np.sin(8 * th0 + 0.4))
INSIDE = np.clip((RR - r) / 3, 0, 1)
RING = ramp(0.15 + 0.5 * (0.5 + 0.5 * np.sin(th0 - 0.9)), PINK)
ONE = np.ones_like(r)


def col(u):
    return ramp(np.full(r.shape, u), PINK)


def cube_edges(size, cx=0.0, cy=6.0):
    h = size
    c = (cx, cy)
    top = (cx, cy - h); rgt = (cx + h * 0.87, cy - h * 0.5); lft = (cx - h * 0.87, cy - h * 0.5)
    brt = (cx + h * 0.87, cy + h * 0.5); blt = (cx - h * 0.87, cy + h * 0.5); bot = (cx, cy + h)
    faces = {"top": (top, rgt, c, lft), "left": (lft, c, bot, blt), "right": (c, rgt, brt, bot)}
    edges = [(top, rgt), (top, lft), (lft, c), (rgt, c), (c, bot), (lft, blt), (rgt, brt), (blt, bot), (brt, bot)]
    return edges, faces


def cube(img, size=88, filled=False):
    edges, faces = cube_edges(size)
    if filled:                               # caras con un brillo suave (como el cubo del logo actual)
        for (name, quad), k in zip(faces.items(), (0.30, 0.18, 0.11)):
            m = Image.new("L", (S, S), 0)
            ImageDraw.Draw(m).polygon([(p[0] + S / 2, p[1] + S / 2) for p in quad], fill=255)
            a = np.asarray(m, np.float32)[..., None] / 255
            img += a * col(0.35 if name == "top" else 0.55) * k
    d = np.minimum.reduce([seg_d(a, b) for a, b in edges])
    add(img, d, col(0.25), 1.0, thin=2.0)


def electron(img, pos, size=1.0):
    d = np.sqrt((x - pos[0]) ** 2 + (y - pos[1]) ** 2)
    img += (np.exp(-(d / (8 * size)) ** 2) * 2.0)[..., None] + col(0.3) * (np.exp(-(d / (20 * size)) ** 2) * 1.0 + np.exp(-(d / (60 * size)) ** 2) * 0.22)[..., None]


def orbit_d(a, b, rot):
    c, s = math.cos(rot), math.sin(rot)
    u = x * c + y * s
    v = -x * s + y * c
    f = np.sqrt((u / a) ** 2 + (v / b) ** 2) - 1
    gx, gy = u / (a * a) / (f + 1 + 1e-6), v / (b * b) / (f + 1 + 1e-6)
    return np.abs(f) / (np.sqrt(gx ** 2 + gy ** 2) + 1e-6)


def on_orbit(a, b, rot, ang):
    u, v = a * math.cos(ang), b * math.sin(ang)
    c, s = math.cos(rot), math.sin(rot)
    return (u * c - v * s, u * s + v * c)


def disc(img):
    img *= (1 - 0.80 * INSIDE)[..., None]
    img += (INSIDE * np.exp(-((RR - r) / 70) ** 2) * 0.10)[..., None] * np.array([1.0, 0.35, 0.8], np.float32)


def ring(img):
    add(img, np.abs(r - RR), RING, 1.1)


def v1():
    """1: los electrones recorren el borde del círculo (el borde es la órbita)."""
    img = base(); disc(img); ring(img); cube(img)
    for ang in (math.radians(-35), math.radians(145)):
        k = 1 + 0.02 * math.sin(3 * ang + 1) + 0.012 * math.sin(5 * ang + 2.3)
        electron(img, (R * k * math.cos(ang), R * k * math.sin(ang)))
    finish(img, "e1.png")


def v2():
    """2: una órbita elíptica fina alrededor del cubo, dentro del círculo, con los dos electrones."""
    img = base(); disc(img)
    a, b, rot = 210, 78, math.radians(-28)
    add(img, orbit_d(a, b, rot), col(0.55), 0.55, thin=1.5, glow=0.6)
    ring(img); cube(img, 76)
    for ang in (math.radians(20), math.radians(200)):
        electron(img, on_orbit(a, b, rot, ang), 0.85)
    finish(img, "e2.png")


def v3():
    """3: dos órbitas cruzadas dentro (como el átomo), cada una con su electrón."""
    img = base(); disc(img)
    orbs = [(215, 70, math.radians(30)), (215, 70, math.radians(-30))]
    for a, b, rot in orbs:
        add(img, orbit_d(a, b, rot), col(0.55), 0.5, thin=1.5, glow=0.6)
    ring(img); cube(img, 70)
    electron(img, on_orbit(*orbs[0], math.radians(15)), 0.85)
    electron(img, on_orbit(*orbs[1], math.radians(200)), 0.85)
    finish(img, "e3.png")


def v4():
    """4: sin líneas de órbita: solo el cubo y los dos electrones flotando dentro, como en una foto."""
    img = base(); disc(img); ring(img); cube(img, 92)
    electron(img, (150, 120), 0.95)
    electron(img, (-170, -95), 0.95)
    finish(img, "e4.png")


def v5():
    """5: una órbita grande e inclinada que sale del círculo: pasa por detrás arriba y por delante abajo."""
    img = base()
    a, b, rot = 430, 110, math.radians(-20)
    d = orbit_d(a, b, rot)
    c, s = math.cos(rot), math.sin(rot)
    front = (-x * s + y * c) > 0                             # la mitad de abajo va por delante
    add(img, d, col(0.5), 0.8 * np.where(front, 1.0, 1 - INSIDE))
    disc(img)
    add(img, d, col(0.5), 0.8 * np.where(front, INSIDE, 0.0))   # por delante del disco
    ring(img); cube(img, 88)
    electron(img, on_orbit(a, b, rot, math.radians(60)))
    electron(img, on_orbit(a, b, rot, math.radians(-150)))
    finish(img, "e5.png")


def v6():
    """6: como la 2, pero con el cubo con caras de brillo suave (más parecido al cubo del logo actual)."""
    img = base(); disc(img)
    a, b, rot = 210, 78, math.radians(-28)
    add(img, orbit_d(a, b, rot), col(0.55), 0.55, thin=1.5, glow=0.6)
    ring(img); cube(img, 80, filled=True)
    for ang in (math.radians(20), math.radians(200)):
        electron(img, on_orbit(a, b, rot, ang), 0.85)
    finish(img, "e6.png")


if __name__ == "__main__":
    v1(); v2(); v3(); v4(); v5(); v6()
    names = ["1 · Electrones en el borde", "2 · Órbita interior", "3 · Dos órbitas cruzadas",
             "4 · Solo flotando", "5 · Órbita que sale del círculo", "6 · Órbita interior, cubo con caras"]
    F = ImageFont.truetype("/usr/share/fonts/inter/Inter.ttc", 28)
    sheet = Image.new("RGB", (3 * 440 + 40, 2 * 540 + 30), "#15101a")
    dr = ImageDraw.Draw(sheet)
    for i, t in enumerate(names):
        im = Image.open(HERE / f"e{i + 1}.png")
        X, Y = 20 + (i % 3) * 440, 15 + (i // 3) * 540
        sheet.paste(im.resize((420, 420)), (X, Y))
        sheet.paste(im.resize((56, 56), Image.LANCZOS), (X + 182, Y + 428))
        dr.text((X + 210, Y + 505), t, font=F, fill="#f0e6f0", anchor="mm")
    sheet.save(HERE / "hoja-eclipse.png")
    print("listo")
