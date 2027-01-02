"""Logo de Quantum renovado: el círculo del eclipse de Pulsar con una órbita grande e inclinada (pasa por detrás arriba
y por delante abajo) y los dos electrones. Sin cubo. Tonos de Quantum: azul y morado. Tres equilibrios de color.
  python3 final.py  → f-azul.png, f-equilibrado.png, f-morado.png y hoja-final.png"""
import math
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from opciones import S, x, y, ramp, add, finish
from eclipse import r, th0, RR, INSIDE, orbit_d, on_orbit

HERE = Path(__file__).parent
PALETTES = {
    "azul":        [(0.00, (0xA8, 0xE6, 0xFF)), (0.35, (0x4F, 0xB8, 0xFF)), (0.70, (0x3F, 0x6B, 0xFF)), (1.00, (0x6A, 0x5C, 0xFF))],
    "equilibrado": [(0.00, (0x8F, 0xD8, 0xFF)), (0.33, (0x4F, 0x8B, 0xFF)), (0.66, (0x6A, 0x5C, 0xFF)), (1.00, (0xA0, 0x4D, 0xFF))],
    "morado":      [(0.00, (0x9A, 0xB4, 0xFF)), (0.30, (0x6A, 0x7C, 0xFF)), (0.65, (0x7F, 0x55, 0xFF)), (1.00, (0xB1, 0x4D, 0xFF))],
}


def render(name, stops):
    img = np.zeros((S, S, 3), np.float32) + np.array([0x07, 0x07, 0x1A], np.float32) / 255
    img += np.exp(-((x / 420) ** 2 + (y / 420) ** 2))[..., None] * np.array([0.03, 0.03, 0.10], np.float32)
    col = lambda u: ramp(np.full(r.shape, u), stops)
    a, b, rot = 430, 110, math.radians(-20)
    d = orbit_d(a, b, rot)
    c, s = math.cos(rot), math.sin(rot)
    front = (-x * s + y * c) > 0
    u = (x * c + y * s) / a                                    # color a lo largo de la órbita
    ocol = ramp(0.15 + 0.7 * (0.5 + 0.5 * u), stops)
    add(img, d, ocol, 0.8 * np.where(front, 1.0, 1 - INSIDE))
    img *= (1 - 0.80 * INSIDE)[..., None]
    img += (INSIDE * np.exp(-((RR - r) / 70) ** 2) * 0.10)[..., None] * (col(0.6) / max(col(0.6).max(), 1e-3))
    add(img, d, ocol, 0.8 * np.where(front, INSIDE, 0.0))
    add(img, np.abs(r - RR), ramp(0.1 + 0.6 * (0.5 + 0.5 * np.sin(th0 - 0.9)), stops), 1.1)
    for ang in (math.radians(60), math.radians(-150)):
        p = on_orbit(a, b, rot, ang)
        dd = np.sqrt((x - p[0]) ** 2 + (y - p[1]) ** 2)
        img += (np.exp(-(dd / 8) ** 2) * 2.0)[..., None] + col(0.3) * (np.exp(-(dd / 20) ** 2) + np.exp(-(dd / 60) ** 2) * 0.22)[..., None]
    finish(img, f"f-{name}.png")


if __name__ == "__main__":
    for n, st in PALETTES.items(): render(n, st)
    F = ImageFont.truetype("/usr/share/fonts/inter/Inter.ttc", 28)
    sheet = Image.new("RGB", (3 * 440 + 40, 540), "#0d0d18")
    dr = ImageDraw.Draw(sheet)
    for i, (n, t) in enumerate((("azul", "A · Más azul"), ("equilibrado", "B · Equilibrado"), ("morado", "C · Más morado"))):
        im = Image.open(HERE / f"f-{n}.png")
        X = 20 + i * 440
        sheet.paste(im.resize((420, 420)), (X, 15))
        sheet.paste(im.resize((56, 56), Image.LANCZOS), (X + 182, 443))
        dr.text((X + 210, 520), t, font=F, fill="#e8e8f4", anchor="mm")
    sheet.save(HERE / "hoja-final.png")
    print("listo")
