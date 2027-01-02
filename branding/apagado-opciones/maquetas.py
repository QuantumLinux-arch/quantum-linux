"""Opciones del menú de apagado al estilo Nimbus (maquetas sobre el escritorio). python3 maquetas.py"""
from PIL import Image, ImageDraw, ImageFilter, ImageFont
import math
HERE = "/home/telmop/dev/distro/branding/apagado-opciones"
INTER = "/usr/share/fonts/inter/Inter.ttc"
MS = "/usr/share/fonts/TTF/MaterialSymbolsRounded[FILL,GRAD,opsz,wght].ttf"
W, H = 1920, 1080
TEAL, BG, FG, MUTED = (159, 224, 204), (22, 30, 30), (232, 241, 238), (159, 179, 174)
ACTS = [("", "Bloquear"), ("", "Cerrar sesión"), ("", "Suspender"), ("", "Reiniciar"), ("", "Apagar")]
SEL = 4
def f(s, w=0): return ImageFont.truetype(INTER, s, index=w)
def ic(s): return ImageFont.truetype(MS, s)
def lay(): return Image.new("RGBA", (W, H), (0, 0, 0, 0))

def backdrop(dim=0.55, blur=18):
    b = Image.open(f"{HERE}/fondo.png").convert("RGB").filter(ImageFilter.GaussianBlur(blur))
    b = Image.blend(b, Image.new("RGB", (W, H), (6, 10, 12)), dim)
    return b.convert("RGBA")

def rr(base, box, r, fill=None, outline=None, width=1, shadow=False):
    if shadow:
        s = lay(); ImageDraw.Draw(s).rounded_rectangle([box[0], box[1] + 10, box[2], box[3] + 10], r, fill=(0, 0, 0, 120))
        base.alpha_composite(s.filter(ImageFilter.GaussianBlur(18)))
    l = lay(); ImageDraw.Draw(l).rounded_rectangle(box, r, fill=fill, outline=outline, width=width); base.alpha_composite(l)

def say(base, y, txt):
    ImageDraw.Draw(base).text((W / 2, y), txt, font=f(24, 3), fill=MUTED + (255,), anchor="mm")

def clock(base, y):
    d = ImageDraw.Draw(base)
    d.text((W / 2, y), "14:30", font=f(110, 1), fill=FG + (255,), anchor="mm")
    d.text((W / 2, y + 78), "domingo 15 de noviembre", font=f(28, 10), fill=MUTED + (255,), anchor="mm")

# ---------------------------------------------------- A · La gota: la píldora del centro se estira con los botones
def opcion_a():
    b = backdrop(); clock(b, 300)
    pw, ph = 860, 128; x0, y0 = (W - pw) // 2, 520
    rr(b, (x0, y0, x0 + pw, y0 + ph), ph // 2, fill=BG + (235,), outline=(255, 255, 255, 22), width=2, shadow=True)
    d = ImageDraw.Draw(b)
    x = x0 + 22
    for i, (g, t) in enumerate(ACTS):
        w = 300 if i == SEL else 112
        if i == SEL:
            rr(b, (x, y0 + 18, x + w, y0 + ph - 18), (ph - 36) // 2, fill=TEAL + (255,))
            d = ImageDraw.Draw(b)
            d.text((x + 50, y0 + ph / 2), g, font=ic(42), fill=(14, 34, 30, 255), anchor="mm")
            d.text((x + 86, y0 + ph / 2), t, font=f(30, 12), fill=(14, 34, 30, 255), anchor="lm")
        else:
            rr(b, (x, y0 + 18, x + w, y0 + ph - 18), (ph - 36) // 2, fill=(255, 255, 255, 14))
            d = ImageDraw.Draw(b)
            d.text((x + w / 2, y0 + ph / 2), g, font=ic(42), fill=FG + (255,), anchor="mm")
        x += w + 12
    say(b, y0 + ph + 60, "Hasta luego… supongo.")
    ImageDraw.Draw(b).text((W / 2, H - 80), "← → elegir   ·   Enter confirmar   ·   Esc cancelar", font=f(20), fill=(140, 160, 155, 255), anchor="mm")
    return b

# ---------------------------------------------------- B · Píldoras: una columna de píldoras de cristal (como el GRUB Nimbus)
def opcion_b():
    b = backdrop()
    # tu foto y saludo en una píldora arriba
    rr(b, (W / 2 - 230, 170, W / 2 + 230, 250), 40, fill=BG + (230,), outline=(255, 255, 255, 22), width=2, shadow=True)
    av = Image.open("/home/telmop/dev/distro/packages/quantum-center/files/telmo.png").convert("RGBA").resize((60, 60), Image.LANCZOS)
    b.alpha_composite(av, (int(W / 2 - 215), 180))
    d = ImageDraw.Draw(b); d.text((W / 2 - 140, 210), "¿Qué hacemos, Telmo?", font=f(28, 12), fill=FG + (255,), anchor="lm")
    y = 310
    for i, (g, t) in enumerate(ACTS):
        w = 520 if i == SEL else 470; x = (W - w) / 2
        if i == SEL:
            rr(b, (x, y, x + w, y + 84), 42, fill=TEAL + (255,), shadow=True)
            d = ImageDraw.Draw(b)
            d.text((x + 52, y + 42), g, font=ic(36), fill=(14, 34, 30, 255), anchor="mm")
            d.text((x + 92, y + 42), t, font=f(30, 12), fill=(14, 34, 30, 255), anchor="lm")
            d.text((x + w - 34, y + 42), "Enter", font=f(20, 10), fill=(30, 70, 60, 255), anchor="rm")
        else:
            rr(b, (x, y, x + w, y + 84), 42, fill=BG + (215,), outline=(255, 255, 255, 20), width=2)
            d = ImageDraw.Draw(b)
            d.text((x + 52, y + 42), g, font=ic(34), fill=MUTED + (255,), anchor="mm")
            d.text((x + 92, y + 42), t, font=f(28), fill=FG + (255,), anchor="lm")
        y += 100
    say(b, y + 40, "Hasta luego… supongo.")
    return b

# ---------------------------------------------------- C · Órbita: los botones giran alrededor de tu foto
def opcion_c():
    b = backdrop(0.6)
    cx, cy, R = W / 2, 500, 250
    l = lay(); ImageDraw.Draw(l).ellipse([cx - R, cy - R, cx + R, cy + R], outline=(159, 224, 204, 60), width=3); b.alpha_composite(l)
    av = Image.open("/home/telmop/dev/distro/packages/quantum-center/files/telmo.png").convert("RGBA").resize((190, 190), Image.LANCZOS)
    g = lay(); ImageDraw.Draw(g).ellipse([cx - 120, cy - 120, cx + 120, cy + 120], fill=TEAL + (70,)); b.alpha_composite(g.filter(ImageFilter.GaussianBlur(30)))
    b.alpha_composite(av, (int(cx - 95), int(cy - 95)))
    d = ImageDraw.Draw(b)
    for i, (gl, t) in enumerate(ACTS):
        a = math.radians(-90 + i * 72)
        x, y = cx + R * math.cos(a), cy + R * math.sin(a)
        r = 62 if i == SEL else 50
        if i == SEL:
            gg = lay(); ImageDraw.Draw(gg).ellipse([x - 90, y - 90, x + 90, y + 90], fill=TEAL + (90,)); b.alpha_composite(gg.filter(ImageFilter.GaussianBlur(24)))
        l = lay(); ImageDraw.Draw(l).ellipse([x - r, y - r, x + r, y + r], fill=(TEAL + (255,)) if i == SEL else (BG + (235,)), outline=(255, 255, 255, 30), width=2); b.alpha_composite(l)
        d = ImageDraw.Draw(b)
        d.text((x, y), gl, font=ic(46 if i == SEL else 38), fill=(14, 34, 30, 255) if i == SEL else FG + (255,), anchor="mm")
    d.text((cx, cy + R + 110), ACTS[SEL][1], font=f(44, 14), fill=FG + (255,), anchor="mm")
    say(b, cy + R + 165, "Hasta luego… supongo.")
    return b

ims = []
for n, fn in (("opcion-a-gota", opcion_a), ("opcion-b-pildoras", opcion_b), ("opcion-c-orbita", opcion_c)):
    im = fn().convert("RGB"); im.save(f"{HERE}/{n}.png"); ims.append((n, im))
S = Image.new("RGB", (960, 540 * 3)); d = ImageDraw.Draw(S)
for i, (n, im) in enumerate(ims):
    S.paste(im.resize((960, 540), Image.LANCZOS), (0, i * 540))
    d.rounded_rectangle([12, i * 540 + 12, 300, i * 540 + 52], 10, fill=(0, 0, 0))
    d.text((24, i * 540 + 32), n.replace("opcion-", "").replace("-", " ").upper(), font=f(22, 14), fill=(255, 255, 255), anchor="lm")
S.save(f"{HERE}/todas.jpg", quality=88)
