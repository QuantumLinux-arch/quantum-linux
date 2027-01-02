"""Vistas previas del selector de inicio (GRUB) de Quantum. Todo lo que se dibuja aquí se puede hacer con un tema de GRUB:
fondo (con el desenfoque ya incluido en la imagen), panel con transparencia (menu_pixmap_style), selección redondeada
(selected_item_pixmap_style), un ícono por sistema (--class), textos fijos (label), imágenes y la barra del tiempo.
python3 maquetas.py → opcion-*.png y todas.jpg"""
import io, subprocess
from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = "/home/telmop/dev/distro"
OUT = f"{ROOT}/branding/grub-opciones"
WALL = f"{ROOT}/build/assets/wallpapers"
INTER = "/usr/share/fonts/inter/Inter.ttc"
MS = "/usr/share/fonts/TTF/MaterialSymbolsRounded[FILL,GRAD,opsz,wght].ttf"
W, H = 1920, 1080
ENTRIES = [("quantum", "Quantum Linux"), ("windows", "Windows 11"), ("snap", "Volver a un punto anterior"),
           ("adv", "Opciones avanzadas"), ("uefi", "Configuración del firmware (UEFI)")]
SEL = 0


def f(size, w="regular"):
    return ImageFont.truetype(INTER, size, index={"regular": 0, "medium": 10, "semibold": 12, "bold": 14, "black": 1}[w])


def svg(path, size):
    png = subprocess.run(["rsvg-convert", "-w", str(size), "-h", str(size), path], capture_output=True, check=True).stdout
    return Image.open(io.BytesIO(png)).convert("RGBA")


def wall(name, dim=0.0, blur=0):
    im = Image.open(f"{WALL}/{name}").convert("RGB").resize((W, H), Image.LANCZOS)
    if blur: im = im.filter(ImageFilter.GaussianBlur(blur))
    if dim: im = Image.blend(im, Image.new("RGB", (W, H), (7, 6, 13)), dim)
    return im.convert("RGBA")


def grad(w, h, cols, a=255):
    """degradado horizontal entre varios colores"""
    g = Image.new("RGBA", (w, h))
    px = g.load()
    for x in range(w):
        t = x / max(1, w - 1) * (len(cols) - 1); i = min(int(t), len(cols) - 2); u = t - i
        c = tuple(int(cols[i][k] + (cols[i + 1][k] - cols[i][k]) * u) for k in range(3))
        for y in range(h): px[x, y] = c + (a,)
    return g


def rr(base, box, r, fill=None, outline=None, width=1):
    """rectángulo redondeado mezclado de verdad (ImageDraw sobre RGBA reemplaza el alfa en vez de mezclar)"""
    lay = Image.new("RGBA", base.size, (0, 0, 0, 0))
    ImageDraw.Draw(lay).rounded_rectangle(box, r, fill=fill, outline=outline, width=width)
    base.alpha_composite(lay)


def rmask(w, h, r):
    m = Image.new("L", (w * 4, h * 4), 0); ImageDraw.Draw(m).rounded_rectangle([0, 0, w * 4 - 1, h * 4 - 1], r * 4, fill=255)
    return m.resize((w, h), Image.LANCZOS)


def paste_round(base, tile, x, y, r, alpha=1.0):
    m = rmask(tile.width, tile.height, r)
    if alpha < 1: m = m.point(lambda v: int(v * alpha))
    t = tile.copy(); t.putalpha(Image.composite(tile.getchannel("A"), Image.new("L", tile.size, 0), m) if tile.mode == "RGBA" else m)
    base.alpha_composite(t, (x, y))


def glass(base, box, r, tint=(16, 12, 28), a=0.62, blur=26, border=(255, 255, 255, 34)):
    """panel de cristal: el desenfoque va horneado en el fondo (GRUB no desenfoca en vivo)"""
    x0, y0, x1, y1 = box
    crop = base.crop(box).filter(ImageFilter.GaussianBlur(blur))
    crop = Image.blend(crop, Image.new("RGBA", crop.size, tint + (255,)), a)
    m = rmask(x1 - x0, y1 - y0, r); crop.putalpha(m)
    base.alpha_composite(crop, (x0, y0))
    rr(base, box, r, outline=border, width=2)


def icon(kind, size, color=(238, 234, 251)):
    im = Image.new("RGBA", (size, size), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    if kind == "quantum":
        return svg(f"{ROOT}/branding/src/quantum-mark.svg", size)
    if kind == "windows":
        g = size * 0.08; s = (size - g) / 2 * 0.86; o = size * 0.07
        cols = [(80, 180, 255)] * 4
        for i in range(2):
            for j in range(2):
                x = o + i * (s + g); y = o + j * (s + g)
                d.rounded_rectangle([x, y, x + s, y + s], size * 0.06, fill=cols[0] + (255,))
        return im
    glyph = {"snap": "", "adv": "", "uefi": ""}[kind]       # history · tune · settings
    fnt = ImageFont.truetype(MS, int(size * 0.9))
    d.text((size / 2, size / 2), glyph, font=fnt, fill=color + (255,), anchor="mm")
    return im


def hint(d, y, color, text="↑ ↓ para elegir   ·   Enter para entrar   ·   E para editar", size=19, cx=W / 2):
    d.text((cx, y), text, font=f(size), fill=color, anchor="mm")


def timebar(base, x, y, w, h, frac, cols, bg=(255, 255, 255, 30)):
    rr(base, [x, y, x + w, y + h], h // 2, fill=bg)
    g = grad(int(w * frac), h, cols); paste_round(base, g, x, y, h // 2)


# ------------------------------------------------------------------ actual (para comparar)
def actual():
    b = wall("orbita.png", dim=0.3)
    d = ImageDraw.Draw(b)
    b.alpha_composite(svg(f"{ROOT}/branding/generated/quantum-wordmark-light.svg", 380).resize((380, 108)), (W // 2 - 190, int(H * 0.14)))
    x0, y = int(W * 0.30), int(H * 0.38)
    for i, (_, t) in enumerate(ENTRIES):
        if i == SEL:
            d.rectangle([x0, y, x0 + int(W * 0.4), y + 46], fill=(106, 92, 255, 51)); d.rectangle([x0, y, x0 + 4, y + 46], fill=(143, 134, 255))
        d.text((x0 + 18, y + 23), t, font=f(20, "bold" if i == SEL else "regular"), fill=(238, 234, 251) if i == SEL else (156, 149, 184), anchor="lm")
        y += 54
    timebar(b, int(W * 0.35), int(H * 0.84), int(W * 0.3), 4, 0.6, [(143, 134, 255), (143, 134, 255)], (42, 38, 64, 255))
    hint(d, int(H * 0.88) + 10, (110, 104, 144), "Flechas para elegir · Enter para arrancar · E para editar", 16)
    return b


# ------------------------------------------------------------------ A · Caelestial: tarjeta de cristal al centro
def opcion_a():
    b = wall("orbita.png", dim=0.15)
    cw, ch = 760, 640; x0, y0 = (W - cw) // 2, (H - ch) // 2 + 10
    glass(b, (x0, y0, x0 + cw, y0 + ch), 34)
    d = ImageDraw.Draw(b)
    b.alpha_composite(svg(f"{ROOT}/branding/src/quantum-mark.svg", 92), (W // 2 - 46, y0 + 36))
    d.text((W // 2, y0 + 158), "¿Con cuál entras?", font=f(34, "bold"), fill=(242, 240, 252), anchor="mm")
    d.text((W // 2, y0 + 196), "Quantum Linux 2.0 «Pulsar»", font=f(18), fill=(160, 154, 190), anchor="mm")
    y = y0 + 238
    for i, (k, t) in enumerate(ENTRIES):
        bx = x0 + 34; bw = cw - 68; bh = 62
        if i == SEL:
            g = grad(bw, bh, [(79, 216, 255), (106, 92, 255), (177, 77, 255)], 255)
            paste_round(b, g, bx, y, 18, 0.9)
        b.alpha_composite(icon(k, 30), (bx + 22, y + 16))
        d.text((bx + 70, y + bh / 2), t, font=f(22, "semibold" if i == SEL else "regular"),
               fill=(255, 255, 255) if i == SEL else (200, 196, 222), anchor="lm")
        y += bh + 8
    timebar(b, x0 + 34, y0 + ch - 44, cw - 68, 6, 0.62, [(79, 216, 255), (106, 92, 255), (177, 77, 255)])
    hint(d, y0 + ch + 44, (190, 186, 214))
    return b


# ------------------------------------------------------------------ B · Pulsar: el eclipse a la derecha, el menú a la izquierda
def opcion_b():
    b = wall("pulsar.jpg")
    sh = Image.new("RGBA", (W, H)); px = sh.load()
    for x in range(W):
        a = int(235 * max(0, 1 - x / (W * 0.62)) ** 1.4)
        for y in range(0, H): px[x, y] = (8, 5, 14, a)
    b.alpha_composite(sh)
    d = ImageDraw.Draw(b)
    x0 = 150
    b.alpha_composite(svg(f"{ROOT}/branding/src/quantum-mark.svg", 64), (x0, 150))
    d.text((x0 + 82, 182), "Quantum Linux", font=f(30, "bold"), fill=(242, 240, 252), anchor="lm")
    d.text((x0, 300), "¿Con cuál", font=f(72, "black"), fill=(245, 236, 250), anchor="ls")
    d.text((x0, 380), "entras hoy?", font=f(72, "black"), fill=(255, 140, 210), anchor="ls")
    y = 440
    for i, (k, t) in enumerate(ENTRIES):
        bw, bh = 640, 70
        if i == SEL:
            rr(b, [x0 - 16, y, x0 - 16 + bw, y + bh], 22, fill=(255, 120, 200, 40), outline=(255, 150, 215, 220), width=2)
        tile = Image.new("RGBA", (46, 46)); ImageDraw.Draw(tile).rounded_rectangle([0, 0, 45, 45], 13, fill=(255, 255, 255, 26 if i != SEL else 46))
        b.alpha_composite(tile, (x0, y + 12)); b.alpha_composite(icon(k, 28), (x0 + 9, y + 21))
        d.text((x0 + 66, y + bh / 2), t, font=f(24, "semibold" if i == SEL else "regular"),
               fill=(255, 255, 255) if i == SEL else (196, 184, 212), anchor="lm")
        y += bh + 10
    timebar(b, x0, y + 30, 608, 5, 0.62, [(255, 120, 200), (177, 77, 255)])
    d.text((x0, y + 70), "↑ ↓ para elegir  ·  Enter para entrar  ·  E para editar", font=f(18), fill=(170, 156, 190), anchor="lm")
    return b


# ------------------------------------------------------------------ C · Nimbus: píldoras flotantes verde agua
def opcion_c():
    b = wall("onda.jpg", dim=0.35, blur=4)
    teal = (159, 224, 204)
    d = ImageDraw.Draw(b)
    # píldora de arriba
    pw = 420; glass(b, (W // 2 - pw // 2, 70, W // 2 + pw // 2, 70 + 58), 29, tint=(14, 22, 24), a=0.7)
    d = ImageDraw.Draw(b)
    b.alpha_composite(svg(f"{ROOT}/branding/src/quantum-mark.svg", 34), (W // 2 - pw // 2 + 22, 82))
    d.text((W // 2 + 18, 99), "Quantum Linux  ·  Elige cómo entrar", font=f(19, "medium"), fill=(232, 241, 238), anchor="mm")
    y = 300
    for i, (k, t) in enumerate(ENTRIES):
        bw, bh = 620 if i == SEL else 560, 70
        x = (W - bw) // 2
        if i == SEL:
            rr(b, [x, y, x + bw, y + bh], 35, fill=teal + (255,))
            b.alpha_composite(icon(k, 32, (16, 40, 34)) if k not in ("quantum", "windows") else icon(k, 32), (x + 26, y + 19))
            d.text((x + 76, y + bh / 2), t, font=f(24, "semibold"), fill=(14, 34, 30), anchor="lm")
            d.text((x + bw - 30, y + bh / 2), "Enter", font=f(17, "medium"), fill=(30, 70, 60), anchor="rm")
        else:
            glass(b, (x, y, x + bw, y + bh), 35, tint=(14, 22, 24), a=0.66, border=(255, 255, 255, 22)); d = ImageDraw.Draw(b)
            b.alpha_composite(icon(k, 28, (200, 222, 214)), (x + 28, y + 21))
            d.text((x + 74, y + bh / 2), t, font=f(22), fill=(212, 228, 222), anchor="lm")
        y += bh + 16
    timebar(b, W // 2 - 140, y + 26, 280, 6, 0.62, [teal, teal], (255, 255, 255, 30))
    hint(d, y + 70, (160, 184, 176))
    return b


# ------------------------------------------------------------------ D · Átomo: minimalista, el logo grande y una lista centrada
def opcion_d():
    b = Image.new("RGBA", (W, H), (9, 6, 16, 255))
    glow = Image.new("RGBA", (W, H)); ImageDraw.Draw(glow).ellipse([W / 2 - 420, 40, W / 2 + 420, 760], fill=(106, 92, 255, 60))
    b.alpha_composite(glow.filter(ImageFilter.GaussianBlur(140)))
    b.alpha_composite(svg(f"{ROOT}/branding/src/quantum-mark.svg", 250), (W // 2 - 125, 130))
    d = ImageDraw.Draw(b)
    d.text((W // 2, 430), "Q U A N T U M   L I N U X", font=f(24, "semibold"), fill=(226, 222, 245), anchor="mm")
    y = 520
    for i, (k, t) in enumerate(ENTRIES):
        if i == SEL:
            tw = d.textlength(t, font=f(30, "semibold"))
            d.text((W // 2, y), t, font=f(30, "semibold"), fill=(255, 255, 255), anchor="mm")
            g = grad(int(tw + 40), 3, [(79, 216, 255), (106, 92, 255), (177, 77, 255)]); b.alpha_composite(g, (int(W / 2 - tw / 2 - 20), y + 26))
            b.alpha_composite(icon(k, 30), (int(W / 2 - tw / 2 - 64), y - 15))
        else:
            d.text((W // 2, y), t, font=f(24), fill=(132, 126, 160), anchor="mm")
        y += 64
    timebar(b, W // 2 - 90, y + 30, 180, 3, 0.62, [(79, 216, 255), (177, 77, 255)], (255, 255, 255, 24))
    hint(d, y + 70, (100, 96, 128), size=17)
    return b


# ------------------------------------------------------------------ E · Fondo vivo: el fondo del escritorio y un panel lateral de cristal
def opcion_e():
    b = wall("orbita.png", dim=0.05)
    pw = 640; glass(b, (60, 60, 60 + pw, H - 60), 36, a=0.58)
    d = ImageDraw.Draw(b)
    b.alpha_composite(svg(f"{ROOT}/branding/src/quantum-mark.svg", 70), (110, 110))
    d.text((200, 132), "Quantum Linux", font=f(30, "bold"), fill=(242, 240, 252), anchor="lm")
    d.text((200, 168), "2.0 «Pulsar»", font=f(18), fill=(160, 154, 190), anchor="lm")
    d.text((110, 270), "Elige con cuál entrar", font=f(20, "medium"), fill=(176, 170, 206), anchor="lm")
    y = 310
    for i, (k, t) in enumerate(ENTRIES):
        bx, bw, bh = 96, pw - 72, 78
        if i == SEL:
            g = grad(bw, bh, [(106, 92, 255), (177, 77, 255)]); paste_round(b, g, bx, y, 22, 0.32)
            rr(b, [bx, y, bx + bw, y + bh], 22, outline=(197, 192, 255, 200), width=2)
        b.alpha_composite(icon(k, 36), (bx + 22, y + 21))
        d.text((bx + 78, y + bh / 2), t, font=f(23, "semibold" if i == SEL else "regular"),
               fill=(255, 255, 255) if i == SEL else (206, 202, 228), anchor="lm")
        y += bh + 10
    timebar(b, 110, H - 160, pw - 100, 6, 0.62, [(79, 216, 255), (106, 92, 255), (177, 77, 255)])
    d.text((110, H - 118), "Entra solo en 6 s  ·  ↑ ↓ elegir  ·  Enter entrar", font=f(17), fill=(170, 164, 200), anchor="lm")
    return b


opts = [("actual", actual), ("opcion-a-caelestial", opcion_a), ("opcion-b-pulsar", opcion_b), ("opcion-c-nimbus", opcion_c),
        ("opcion-d-atomo", opcion_d), ("opcion-e-panel", opcion_e)]
ims = []
for n, fn in opts:
    im = fn().convert("RGB"); im.save(f"{OUT}/{n}.png"); ims.append((n, im))
sheet = Image.new("RGB", (960 * 2, 540 * 3), (0, 0, 0)); dd = ImageDraw.Draw(sheet)
for i, (n, im) in enumerate(ims):
    sheet.paste(im.resize((960, 540), Image.LANCZOS), ((i % 2) * 960, (i // 2) * 540))
    dd.rounded_rectangle([(i % 2) * 960 + 14, (i // 2) * 540 + 14, (i % 2) * 960 + 330, (i // 2) * 540 + 54], 10, fill=(0, 0, 0))
    dd.text(((i % 2) * 960 + 26, (i // 2) * 540 + 34), n.replace("opcion-", "").replace("-", " ").upper(), font=f(20, "bold"), fill=(255, 255, 255), anchor="lm")
sheet.save(f"{OUT}/todas.jpg", quality=88)
print("listo")
