"""Recursos del tema de GRUB «Nimbus» (opción C de branding/grub-opciones): fondo, píldora de arriba, píldoras del menú
(normal y elegida, en 9 partes para que GRUB las estire), barra del tiempo e íconos por clase de entrada.
python3 make.py <directorio-de-salida>"""
import io, os, subprocess, sys
from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
OUT = sys.argv[1]
WALL = sys.argv[2] if len(sys.argv) > 2 else f"{ROOT}/build/assets/wallpapers/onda.jpg"
MARK = f"{ROOT}/branding/src/quantum-mark.svg"
INTER = "/usr/share/fonts/inter/Inter.ttc"
MS = "/usr/share/fonts/TTF/MaterialSymbolsRounded[FILL,GRAD,opsz,wght].ttf"
TEAL = (159, 224, 204)
os.makedirs(f"{OUT}/icons", exist_ok=True)


def svg(path, size):
    png = subprocess.run(["rsvg-convert", "-w", str(size), "-h", str(size), path], capture_output=True, check=True).stdout
    return Image.open(io.BytesIO(png)).convert("RGBA")


def pill(w, h, fill, border=None, k=4):
    im = Image.new("RGBA", (w * k, h * k), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rounded_rectangle([0, 0, w * k - 1, h * k - 1], h * k // 2, fill=fill, outline=border, width=2 * k if border else 0)
    return im.resize((w, h), Image.LANCZOS)


def slices(im, name, r):
    """GRUB pone los bordes de la caja POR FUERA del contenido: los extremos redondos van como bordes izquierdo y derecho
    (alto completo), el centro se estira y arriba/abajo quedan en 1 px transparente."""
    w, h = im.size
    im.crop((0, 0, r, h)).save(f"{OUT}/{name}_w.png")
    im.crop((w - r, 0, w, h)).save(f"{OUT}/{name}_e.png")
    im.crop((r, 0, r + 1, h)).save(f"{OUT}/{name}_c.png")
    for k in ("n", "s", "nw", "ne", "sw", "se"):
        Image.new("RGBA", (r if "w" in k or "e" in k else 1, 1), (0, 0, 0, 0)).save(f"{OUT}/{name}_{k}.png")


# fondo: la onda, oscurecida y apenas desenfocada (la misma para cualquier resolución: GRUB la estira)
bg = Image.open(WALL).convert("RGB").resize((1920, 1080), Image.LANCZOS).filter(ImageFilter.GaussianBlur(4))
bg = Image.blend(bg, Image.new("RGB", bg.size, (7, 6, 13)), 0.35)
bg.save(f"{OUT}/background.png")

# píldora de arriba: logo + «Quantum Linux · Elige cómo entrar»
pw, ph = 440, 60
top = pill(pw, ph, (14, 22, 24, 205), (255, 255, 255, 40))
top.alpha_composite(svg(MARK, 36), (22, 12))
d = ImageDraw.Draw(top)
d.text((pw / 2 + 20, ph / 2), "Quantum Linux  ·  Elige cómo entrar", font=ImageFont.truetype(INTER, 20, index=10),
       fill=(232, 241, 238), anchor="mm")
top.save(f"{OUT}/top.png")

# píldoras del menú (alto 70: radio 35)
slices(pill(200, 70, (14, 22, 24, 190), (255, 255, 255, 28)), "item", 35)
slices(pill(200, 70, TEAL + (255,)), "select", 35)

# la cuenta regresiva: píldora de cristal (bar) que se llena de verde agua translúcido (hl), con el texto encima
slices(pill(120, 34, (14, 22, 24, 200), (255, 255, 255, 34)), "bar", 17)
slices(pill(120, 34, TEAL + (110,)), "hl", 17)

# íconos por clase (GRUB usa el primero que encuentre: --class quantum --class gnu-linux … / windows / efi)
def glyph(ch, size, color):
    im = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    ImageDraw.Draw(im).text((size / 2, size / 2), ch, font=ImageFont.truetype(MS, int(size * 0.9)), fill=color + (255,), anchor="mm")
    return im
def windows(size):
    im = Image.new("RGBA", (size * 4, size * 4), (0, 0, 0, 0)); d = ImageDraw.Draw(im); S = size * 4
    g = S * 0.08; s = (S - g) / 2 * 0.86; o = S * 0.07
    for i in range(2):
        for j in range(2):
            x = o + i * (s + g); y = o + j * (s + g)
            d.rounded_rectangle([x, y, x + s, y + s], S * 0.06, fill=(90, 186, 255, 255))
    return im.resize((size, size), Image.LANCZOS)
I = 34
q = svg(MARK, I)
for c in ("quantum", "arch", "gnu-linux", "linux"): q.save(f"{OUT}/icons/{c}.png")
windows(I).save(f"{OUT}/icons/windows.png")
glyph("", I, (200, 222, 214)).save(f"{OUT}/icons/efi.png")          # engranaje: configuración UEFI
glyph("", I, (200, 222, 214)).save(f"{OUT}/icons/recovery.png")     # reloj con flecha: puntos anteriores
glyph("", I, (200, 222, 214)).save(f"{OUT}/icons/memtest.png")
print("listo", OUT)
