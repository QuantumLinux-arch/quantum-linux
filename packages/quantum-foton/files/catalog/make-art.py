#!/usr/bin/env python3
"""Genera el arte del catálogo de Fotón (se corre a mano y el resultado se guarda en el repo).

Todo es un dibujo propio de Quantum: degradado, órbitas, un ícono del género y el nombre del juego
en texto. No usa logos, capturas ni portadas de los juegos, que son de sus dueños.

- Todos: cabecera 460x215 (también para el instalador).
- Flathub: además portada 600x900 y banner 1920x620.
- Steam: Fotón pide la portada y el banner a Steam al abrir la tienda; no se guardan aquí.

Uso: make-art.py MaterialSymbolsRounded.ttf   (la misma fuente que descarga packages/quantum-shell)
"""
import json
import math
import sys
import zlib
from pathlib import Path

from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont

HERE = Path(__file__).resolve().parent
OUT = HERE / "art"
INSTALLER = HERE.parents[2] / "quantum-calamares-config/files/branding/quantum/games"
INTER = "/usr/share/fonts/inter/Inter.ttc"
S = 2   # se dibuja al doble y se reduce: bordes suaves

# ícono de Material Symbols (Apache-2.0) por género
ICONS = {
    "Disparos": 0xE55C, "Disparos por equipos": 0xF233, "MOBA": 0xF889, "Acción cooperativa": 0xEBCB,
    "Fútbol": 0xEA2F, "Rol de acción": 0xE663, "Peleas": 0xEA2C, "Fiesta": 0xEA65,
    "Simulación militar": 0xE539, "Acción": 0xEA0B, "Battle royale": 0xEA23, "Supervivencia": 0xF8A2,
    "Carreras": 0xF06E, "Cartas": 0xF5DC, "Plataforma de juegos": 0xE1BD, "Mundo abierto": 0xE564,
    "Ritmo": 0xE405, "Plataformas": 0xF1A9, "Estrategia": 0xF5E7, "Rol multijugador": 0xE9E0,
    "Simulación": 0xE570, "Estrategia por turnos": 0xEA5B, "Espacio": 0xEB9B,
}
# pares de colores (arriba a la izquierda → abajo a la derecha)
COLORS = [("#4B2FD6", "#12B5CB"), ("#7A2BD0", "#E0489B"), ("#0F5FD7", "#27C4A0"), ("#B3261E", "#F2994A"),
          ("#1E3A8A", "#7C5CFF"), ("#0B7A5B", "#A3C644"), ("#8C1D5B", "#F06A5B"), ("#234E70", "#4FC3F7"),
          ("#5B2A86", "#3F8EFC"), ("#A1441B", "#E8B03A")]


def rgb(h):
    return tuple(int(h[i:i + 2], 16) for i in (1, 3, 5))


def inter(size):
    for i in range(60):
        try:
            f = ImageFont.truetype(INTER, size, index=i)
        except OSError:
            break
        if f.getname() == ("Inter", "Black"):
            return f
    raise SystemExit("Falta la fuente Inter (paquete inter-font)")


def background(game, w, h):
    seed = zlib.crc32(game["id"].encode())
    a, b = COLORS[seed % len(COLORS)]
    # degradado en diagonal: se hace chico y se agranda
    small = Image.new("RGB", (64, 64))
    ca, cb = rgb(a), rgb(b)
    small.putdata([tuple(round(p + (q - p) * (x + y) / 126) for p, q in zip(ca, cb)) for y in range(64) for x in range(64)])
    img = small.resize((w, h), Image.BICUBIC)
    # órbitas inclinadas con su partícula, como el logo
    lines = Image.new("L", (w, h), 0)
    d = ImageDraw.Draw(lines)
    cx, cy, r, tilt = w * 0.74, h * 0.40, max(w, h) * 0.24, math.radians(-28 + seed % 40)
    for k in range(5):
        rx, ry = r * (1 + k * 0.62), r * (0.42 + k * 0.30)
        pts = [(cx + rx * math.cos(t) * math.cos(tilt) - ry * math.sin(t) * math.sin(tilt),
                cy + rx * math.cos(t) * math.sin(tilt) + ry * math.sin(t) * math.cos(tilt))
               for t in (i * math.tau / 240 for i in range(241))]
        d.line(pts, fill=92 - k * 14, width=max(2, round(min(w, h) * 0.006)), joint="curve")
        x, y = pts[(seed >> (k * 3)) % 240]
        q = min(w, h) * 0.014
        d.ellipse((x - q, y - q, x + q, y + q), fill=200 - k * 25)
    img.paste((255, 255, 255), mask=lines)
    # sombra abajo para que se lea el nombre
    dark = Image.linear_gradient("L").resize((w, h)).point(lambda v: int(max(0, v - 70) * 0.95))
    img.paste((9, 7, 20), mask=dark)
    return img


def glyph(img, font_path, game, cx, cy, size):
    f = ImageFont.truetype(font_path, round(size))
    try:
        axes = [x["name"] for x in f.get_variation_axes()]
        want = {"FILL": 1, "Fill": 1, "GRAD": 0, "Grade": 0, "opsz": 48, "Optical Size": 48, "wght": 500, "Weight": 500}
        f.set_variation_by_axes([want[n.decode() if isinstance(n, bytes) else n] for n in axes])
    except (OSError, KeyError):
        pass
    mask = Image.new("L", img.size, 0)
    ImageDraw.Draw(mask).text((cx, cy), chr(ICONS[game["genre"]]), font=f, fill=255, anchor="mm")
    glow = mask.filter(ImageFilter.GaussianBlur(size * 0.10)).point(lambda v: v // 2)
    img.paste((9, 7, 20), mask=ImageChops.offset(glow, 0, round(size * 0.04)))
    img.paste((255, 255, 255), mask=mask)


def title(img, text, x, bottom, width, size, lines, center=False):
    d = ImageDraw.Draw(img)
    while True:
        f = inter(round(size))
        out, cur = [], ""
        for word in text.split():
            t = (cur + " " + word).strip()
            if cur and d.textlength(t, font=f) > width:
                out.append(cur)
                cur = word
            else:
                cur = t
        out.append(cur)
        if len(out) <= lines and all(d.textlength(t, font=f) <= width for t in out):
            break
        size *= 0.94
    step = size * 1.12
    for i, t in enumerate(out):
        d.text((x, bottom - step * (len(out) - 1 - i)), t, font=f, fill="white", anchor="ms" if center else "ls")


def save(img, path, w, h):
    img.resize((w, h), Image.LANCZOS).save(path, quality=90, optimize=True)


def header(g, font_path):
    w, h = 460 * S, 215 * S
    img = background(g, w, h)
    glyph(img, font_path, g, w * 0.74, h * 0.40, h * 0.46)
    title(img, g["name"], 34 * S, h - 24 * S, w - 60 * S, 34 * S, 2)
    return img


def main():
    font_path = sys.argv[1]
    OUT.mkdir(exist_ok=True)
    for g in json.loads((HERE / "catalog.json").read_text(encoding="utf-8"))["games"]:
        hd = header(g, font_path)
        save(hd, OUT / f"{g['id']}-header.jpg", 460, 215)
        if (INSTALLER / f"{g['id']}.jpg").exists():
            save(hd, INSTALLER / f"{g['id']}.jpg", 460, 215)
        if g["kind"] == "flathub":
            w, h = 600 * S, 900 * S
            img = background(g, w, h)
            glyph(img, font_path, g, w * 0.5, h * 0.40, w * 0.50)
            title(img, g["name"], w / 2, h - 90 * S, w - 80 * S, 62 * S, 3, center=True)
            save(img, OUT / f"{g['id']}-cover.jpg", 600, 900)
            w, h = 1920, 620
            img = background(g, w, h)
            glyph(img, font_path, g, w * 0.74, h * 0.40, h * 0.5)
            save(img, OUT / f"{g['id']}-hero.jpg", w, h)   # Fotón escribe el nombre encima
        print("ok", g["id"])


if __name__ == "__main__":
    main()
