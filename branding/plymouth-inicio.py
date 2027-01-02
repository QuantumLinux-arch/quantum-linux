#!/usr/bin/env python3
"""Genera los sprites de Plymouth a escala 1×, copia los cuadros del arranque 3.0 y el script del tema."""

import argparse
from pathlib import Path
from shutil import copyfile
from subprocess import run

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "packages/quantum-branding/files/plymouth/quantum/quantum.script"
# cuadros de la estrella que se vuelve el logo (los hace branding/vistas-3.0/plymouth.js con Chrome)
CUADROS = ROOT / "packages/quantum-branding/files/plymouth/quantum/cuadros"
CYAN = (143, 230, 255)
INTER = Path("/usr/share/fonts/inter/Inter.ttc")
BLUE = "#A9CCF7"
SUPERSAMPLE = 4


def title_font():
    if INTER.is_file():
        for index in range(64):
            try:
                font = ImageFont.truetype(INTER, 26 * SUPERSAMPLE, index=index)
            except OSError:
                break
            if font.getname() == ("Inter", "SemiBold"):
                return font

    # Sans era la alternativa del tema para los textos renderizados por Plymouth.
    match = run(["fc-match", "-f", "%{file}", "sans-serif:style=Bold"],
                capture_output=True, text=True, check=True)
    return ImageFont.truetype(match.stdout, 26 * SUPERSAMPLE)


def title_image():
    """«Quantum Linux» con las letras separadas (5 px), dibujado grande y reducido para un borde suave."""
    label = "Quantum Linux"
    font = title_font()
    spacing = 5 * SUPERSAMPLE
    width = sum(font.getlength(ch) for ch in label) + spacing * (len(label) - 1)
    ascent, descent = font.getmetrics()
    image = Image.new("RGBA", (int(width) + 8, ascent + descent + 8))
    draw = ImageDraw.Draw(image)
    x = 4
    for ch in label:
        draw.text((x, 4), ch, font=font, fill="white")
        x += font.getlength(ch) + spacing
    image = image.crop(image.getbbox())
    return image.resize((max(1, image.width // SUPERSAMPLE), max(1, image.height // SUPERSAMPLE)),
                        Image.Resampling.LANCZOS)


def dot_image():
    size = 7
    alpha = Image.new("L", (size * SUPERSAMPLE, size * SUPERSAMPLE))
    ImageDraw.Draw(alpha).ellipse((0, 0, size * SUPERSAMPLE - 1, size * SUPERSAMPLE - 1), fill=255)
    return tint(alpha.resize((size, size), Image.Resampling.LANCZOS), CYAN)


def tint(alpha, color):
    image = Image.new("RGBA", alpha.size, color)
    image.putalpha(alpha)
    return image


def rounded_mask(size, radius, inset=0):
    scale = SUPERSAMPLE
    width, height = (dimension * scale for dimension in size)
    edge = inset * scale
    mask = Image.new("L", (width, height))
    ImageDraw.Draw(mask).rounded_rectangle(
        (edge, edge, width - edge - 1, height - edge - 1), radius * scale, fill=255
    )
    return mask.resize(size, Image.Resampling.LANCZOS)


def generate(out):
    out.mkdir(parents=True, exist_ok=True)

    # Limpia solo recursos conocidos de las versiones anteriores de este tema.
    for pattern in (
        "windows-*.png", "aviso.png", "papel.png", "frase.png", "gracias.png",
        "linea-*.png", "llegada-*.png", "chispa-*.png", "estiramiento-*.png",
        "final.png", "logo.png", "dot.png", "atom.png", "electron.png", "trail-*.png",
        "orbit-*.png", "comet-*.png", "star.png", "entrada-*.png", "giro-*.png", "glow.png",
        "pista.png", "segmento.png", "c[0-9][0-9][0-9].png",
    ):
        for path in out.glob(pattern):
            path.unlink()

    def save(image, name):
        image.save(out / f"{name}.png", optimize=True)

    # cuadros del arranque: la estrella se transforma en el logo
    cuadros = sorted(CUADROS.glob("c[0-9][0-9][0-9].png"))
    if not cuadros:
        raise SystemExit(f"Faltan los cuadros del arranque en {CUADROS}")
    for path in cuadros:
        copyfile(path, out / path.name)

    save(title_image(), "titulo")
    save(dot_image(), "punto")

    size = (432, 100)
    base = tint(rounded_mask(size, 20), "#0D1424")
    mask = rounded_mask(size, 20)
    border = tint(mask, BLUE)
    fill = tint(rounded_mask(size, 19, inset=1), "#0D1424")
    # Mezcla el borde sobre el fondo oscuro y conserva el antialias del contorno.
    base = Image.blend(base, border, 0.2)
    base.alpha_composite(fill)
    base.putalpha(mask)
    save(base, "entry")
    save(tint(rounded_mask((10, 10), 5, inset=1), "white"), "bullet")

    copyfile(SCRIPT, out / "quantum.script")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("salida", type=Path)
    generate(parser.parse_args().salida)
