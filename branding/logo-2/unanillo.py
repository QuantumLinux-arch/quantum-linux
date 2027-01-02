"""Logo con un solo anillo (el equilibrado) y qué lo caracteriza por dentro, sutil.
A: vacío · B: estrellas · C: la Onda dentro · D: brillo de esfera de cristal · E: ecos (anillos tenues)
  python3 unanillo.py  → u-*.png y hoja-unanillo.png"""
import math
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from opciones import S, x, y, ramp, add, finish
from eclipse import r, th0, RR, INSIDE, orbit_d, on_orbit
from final import PALETTES

HERE = Path(__file__).parent
ST = PALETTES["equilibrado"]
RING = (430, 110, math.radians(-20))


def col(u): return ramp(np.full(r.shape, u), ST)


def render(name, inner=None):
    img = np.zeros((S, S, 3), np.float32) + np.array([0x07, 0x07, 0x1A], np.float32) / 255
    img += np.exp(-((x / 420) ** 2 + (y / 420) ** 2))[..., None] * np.array([0.03, 0.03, 0.10], np.float32)
    a, b, rot = RING
    d = orbit_d(a, b, rot)
    c, s = math.cos(rot), math.sin(rot)
    front = (-x * s + y * c) > 0
    oc = ramp(0.15 + 0.7 * (0.5 + 0.5 * (x * c + y * s) / a), ST)
    add(img, d, oc, 0.8 * np.where(front, 1.0, 1 - INSIDE))
    img *= (1 - 0.80 * INSIDE)[..., None]
    img += (INSIDE * np.exp(-((RR - r) / 70) ** 2) * 0.10)[..., None] * np.array([0.45, 0.45, 1.0], np.float32)
    if inner: inner(img)
    add(img, d, oc, 0.8 * np.where(front, INSIDE, 0.0))
    add(img, np.abs(r - RR), ramp(0.1 + 0.6 * (0.5 + 0.5 * np.sin(th0 - 0.9)), ST), 1.1)
    for ang in (math.radians(60), math.radians(-150)):
        p = on_orbit(a, b, rot, ang)
        dd = np.sqrt((x - p[0]) ** 2 + (y - p[1]) ** 2)
        img += (np.exp(-(dd / 8) ** 2) * 2.0)[..., None] + col(0.3) * (np.exp(-(dd / 20) ** 2) + np.exp(-(dd / 60) ** 2) * 0.22)[..., None]
    finish(img, f"u-{name}.png")


def estrellas(img):
    """una ventana al espacio: estrellas finas de distinto brillo y una tenue nebulosa."""
    rng = np.random.default_rng(7)
    for _ in range(34):
        rr_, aa = 270 * math.sqrt(rng.random()), rng.random() * 2 * math.pi
        px, py = rr_ * math.cos(aa), rr_ * math.sin(aa)
        k = rng.random() ** 2.5
        dd = np.sqrt((x - px) ** 2 + (y - py) ** 2)
        img += INSIDE[..., None] * ((np.exp(-(dd / (1.6 + 2.5 * k)) ** 2) * (0.5 + 1.6 * k))[..., None] * np.array([0.85, 0.9, 1.0], np.float32)
                                    + col(0.4) * (np.exp(-(dd / (8 + 10 * k)) ** 2) * 0.25 * k)[..., None])
    neb = np.exp(-(((x + 60) / 160) ** 2 + ((y + 70) / 90) ** 2)) * 0.06
    img += (INSIDE * neb)[..., None] * np.array([0.5, 0.4, 1.0], np.float32)


def onda(img):
    """la línea de Onda (Quantum 1.8) cruzando por dentro, tenue."""
    xs = x[0]
    yl = -40 + 34 * np.sin(2 * math.pi * xs / 520 + 0.6) + 12 * np.sin(2 * math.pi * xs / 250 + 2.1)
    dy = np.gradient(yl, xs)
    d = np.abs(y - yl[None, :]) / np.sqrt(1 + dy[None, :] ** 2)
    add(img, d, ramp(np.clip(0.2 + (x + 300) / 600 * 0.7, 0, 1), ST), 0.7 * INSIDE * np.exp(-(r / 300) ** 6), thin=1.8, glow=0.7)


def cristal(img):
    """volumen: un reflejo curvo arriba a la izquierda, como una esfera de vidrio oscuro."""
    t = np.arctan2(y, x)
    band = np.exp(-((r - 245) / 18) ** 2) * np.exp(-((t + 2.25) / 0.55) ** 2)
    spot = np.exp(-(((x + 120) / 60) ** 2 + ((y + 140) / 34) ** 2))
    img += (INSIDE * (band * 0.55 + spot * 0.16))[..., None] * np.array([0.65, 0.75, 1.0], np.float32)


def ecos(img):
    """anillos concéntricos muy tenues, como ondas dentro (eco de Pulsar)."""
    for i, R in enumerate((70, 140, 210)):
        add(img, np.abs(r - R), col(0.45 + i * 0.15), 0.28 * (1 - i * 0.22) * INSIDE, thin=1.4, glow=0.5)
    dd = r
    img += (np.exp(-(dd / 8) ** 2) * 1.2)[..., None] + col(0.35) * (np.exp(-(dd / 26) ** 2) * 0.5)[..., None]


if __name__ == "__main__":
    opts = [("vacio", None, "A · Vacío"), ("estrellas", estrellas, "B · Estrellas"), ("onda", onda, "C · La Onda dentro"),
            ("cristal", cristal, "D · Esfera de cristal"), ("ecos", ecos, "E · Ecos")]
    for n, f, _ in opts: render(n, f)
    F = ImageFont.truetype("/usr/share/fonts/inter/Inter.ttc", 24)
    sheet = Image.new("RGB", (5 * 340 + 40, 440), "#0d0d18")
    dr = ImageDraw.Draw(sheet)
    for i, (n, _, t) in enumerate(opts):
        im = Image.open(HERE / f"u-{n}.png")
        X = 15 + i * 345
        sheet.paste(im.resize((330, 330)), (X, 10))
        sheet.paste(im.resize((56, 56), Image.LANCZOS), (X + 137, 345))
        dr.text((X + 165, 422), t, font=F, fill="#e8e8f4", anchor="mm")
    sheet.save(HERE / "hoja-unanillo.png")
    print("listo")
