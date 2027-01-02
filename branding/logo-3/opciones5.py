"""Remake simple y piola del logo antiguo: líneas limpias, degradado suave, sin brillos. 6 opciones → opciones5.png."""
import math, os, subprocess
from PIL import Image, ImageDraw, ImageFont

D = os.path.dirname(os.path.abspath(__file__))
C = 128.0
BG = "#0E0A18"


def pt(rot, a, rx, ry):
    x, y = rx * math.cos(a), ry * math.sin(a); c, s = math.cos(math.radians(rot)), math.sin(math.radians(rot))
    return C + x * c - y * s, C + x * s + y * c


def arc(rot, a0, a1, rx, ry, n=90):
    return "M" + " L".join("%.2f,%.2f" % pt(rot, a0 + (a1 - a0) * i / n, rx, ry) for i in range(n + 1))


def logo(w=7.0, rx=100, ry=36, cube_s=1.0, er=7.0, stroke="url(#g)", cube="grad", bg=BG, gap=True, elec="#FFFFFF", glow=0.0,
         rots=(90, -30, 30), elecs=((1, 3.05), (2, 0.9))):
    back, front = "", ""
    for r in rots:
        back += f'<path d="{arc(r, math.pi - 0.02, 2 * math.pi + 0.02, rx, ry)}" fill="none" stroke="{stroke}" stroke-width="{w}" stroke-linecap="round"/>'
        if gap: front += f'<path d="{arc(r, 0.4, math.pi - 0.4, rx, ry)}" fill="none" stroke="{bg}" stroke-width="{w + 6}" stroke-linecap="butt"/>'
        front += f'<path d="{arc(r, -0.02, math.pi + 0.02, rx, ry)}" fill="none" stroke="{stroke}" stroke-width="{w}" stroke-linecap="round"/>'
    h, cw = 24 * cube_s, 20.8 * cube_s
    T = [(C, C - h), (C + cw, C - h / 2), (C, C), (C - cw, C - h / 2)]
    L = [(C - cw, C - h / 2), (C, C), (C, C + h), (C - cw, C + h / 2)]
    R = [(C, C), (C + cw, C - h / 2), (C + cw, C + h / 2), (C, C + h)]
    P = lambda pts: " ".join("%.1f,%.1f" % p for p in pts)
    if cube == "grad":
        cb = f'<polygon points="{P(T)}" fill="#A9E9FF"/><polygon points="{P(L)}" fill="#5C8DFF"/><polygon points="{P(R)}" fill="#8B5CFF"/>'
    elif cube == "white":
        cb = f'<polygon points="{P(T)}" fill="#FFFFFF"/><polygon points="{P(L)}" fill="#C9D8FF"/><polygon points="{P(R)}" fill="#B8A8F0"/>'
    elif cube == "dark":
        cb = f'<polygon points="{P(T)}" fill="#3A3360"/><polygon points="{P(L)}" fill="#2A2448"/><polygon points="{P(R)}" fill="#1E1A36"/>'
    el = ""
    for o, a in elecs:
        x, y = pt(rots[o], a, rx, ry)
        el += f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{er}" fill="{elec}"/>'
    g = (f'<g filter="url(#soft)" opacity="{glow}">{back.replace(bg, "none")}{front.replace(bg, "none")}</g>' if glow else "")
    return back + cb + front + el + g


DEFS = """<defs>
  <linearGradient id="g" x1="30" y1="30" x2="226" y2="226" gradientUnits="userSpaceOnUse">
    <stop offset="0" stop-color="#6FD6FF"/><stop offset="0.5" stop-color="#7A6BFF"/><stop offset="1" stop-color="#B36BFF"/></linearGradient>
  <linearGradient id="gs" x1="30" y1="30" x2="226" y2="226" gradientUnits="userSpaceOnUse">
    <stop offset="0" stop-color="#9ADFFF"/><stop offset="1" stop-color="#B9A4FF"/></linearGradient>
  <filter id="soft" x="-20%" y="-20%" width="140%" height="140%"><feGaussianBlur stdDeviation="6"/></filter>
</defs>"""

LIGHT = "#F4F2FA"
OPTS = [
    ("1 · Simple", BG, logo()),
    ("2 · Más fino y aireado", BG, logo(w=5.0, er=6.5, cube_s=0.9)),
    ("3 · Blanco con cubo de color", BG, logo(stroke="#ECE8F6", w=6.0)),
    ("4 · Pastel suave", BG, logo(stroke="url(#gs)", w=6.5, cube="white", elec="#9ADFFF")),
    ("5 · Con un toque de brillo", BG, logo(glow=0.3)),
    ("6 · Sobre fondo claro", LIGHT, logo(bg=LIGHT, elec="#6A5CFF")),
]
os.makedirs(f"{D}/svg", exist_ok=True)
F = ImageFont.truetype("/usr/share/fonts/inter/Inter.ttc", 26, index=4)
cw, ch = 520, 640
sheet = Image.new("RGB", (cw * 3, ch * 2), (14, 10, 24)); d = ImageDraw.Draw(sheet)
for i, (name, bg, body) in enumerate(OPTS):
    p = f"{D}/svg/simple-{i + 1}.svg"
    open(p, "w").write(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 256 256" width="256" height="256">{DEFS}<rect width="256" height="256" fill="{bg}"/>{body}</svg>')
    subprocess.run(["rsvg-convert", "-w", "480", "-h", "480", p, "-o", "/tmp/_o.png"], check=True)
    subprocess.run(["rsvg-convert", "-w", "48", "-h", "48", p, "-o", "/tmp/_s.png"], check=True)
    x, y = (i % 3) * cw, (i // 3) * ch
    sheet.paste(Image.open("/tmp/_o.png").convert("RGB"), (x + 20, y + 20))
    sm = Image.open("/tmp/_s.png").convert("RGB")
    sheet.paste(sm, (x + 24, y + 520)); sheet.paste(sm.resize((24, 24), Image.LANCZOS), (x + 86, y + 532))
    d.text((x + 124, y + 540), name, font=F, fill=(240, 236, 250))
sheet.save(f"{D}/opciones5.png"); print("ok")
