"""Remasterización del logo antiguo (átomo de 3 órbitas + cubo + 2 electrones): 6 opciones → opciones.png.
Todas con profundidad real: la mitad de atrás de cada órbita pasa detrás del cubo y la de adelante, por delante."""
import math, os, subprocess

C = 128.0
RX, RY = 104.0, 38.0
ROTS = (90, -30, 30)
ELEC = ((1, 3.05), (2, 0.9))            # uno a la izquierda y otro abajo a la derecha, como el original           # (órbita, ángulo) de los electrones, en la mitad de adelante
G3 = ("#4FD8FF", "#6A5CFF", "#B14DFF")
OUT = os.path.dirname(os.path.abspath(__file__))


def pt(rot, a, rx=RX, ry=RY):
    x, y = rx * math.cos(a), ry * math.sin(a); c, s = math.cos(math.radians(rot)), math.sin(math.radians(rot))
    return C + x * c - y * s, C + x * s + y * c


def arc(rot, a0, a1, n=80, **k):
    return "M" + " L".join("%.2f,%.2f" % pt(rot, a0 + (a1 - a0) * i / n, **k) for i in range(n + 1))


def defs(extra=""):
    return f"""<defs>
  <linearGradient id="q" x1="0.1" y1="0.05" x2="0.9" y2="0.95" gradientUnits="objectBoundingBox">
    <stop offset="0" stop-color="{G3[0]}"/><stop offset="0.5" stop-color="{G3[1]}"/><stop offset="1" stop-color="{G3[2]}"/></linearGradient>
  <linearGradient id="qu" x1="20" y1="20" x2="236" y2="236" gradientUnits="userSpaceOnUse">
    <stop offset="0" stop-color="{G3[0]}"/><stop offset="0.5" stop-color="{G3[1]}"/><stop offset="1" stop-color="{G3[2]}"/></linearGradient>
  <linearGradient id="top" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#9FEFFF"/><stop offset="1" stop-color="#7C8BFF"/></linearGradient>
  <linearGradient id="left" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#4FB8FF"/><stop offset="1" stop-color="#5A4FE0"/></linearGradient>
  <linearGradient id="right" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#7A5CFF"/><stop offset="1" stop-color="#9A3FE6"/></linearGradient>
  <filter id="glow" x="-50%" y="-50%" width="200%" height="200%"><feGaussianBlur stdDeviation="5"/></filter>
  <filter id="glow2" x="-50%" y="-50%" width="200%" height="200%"><feGaussianBlur stdDeviation="14"/></filter>
  <radialGradient id="badge" cx="0.3" cy="0.2" r="1.0"><stop offset="0" stop-color="#5FD0FF"/><stop offset="0.55" stop-color="#6A5CFF"/><stop offset="1" stop-color="#9B3FE8"/></radialGradient>
  {extra}
</defs>"""


def cube(s=1.18, style="solid"):
    h = 26 * s; w = 22.6 * s; cy = C
    T = [(C, cy - h), (C + w, cy - h / 2), (C, cy), (C - w, cy - h / 2)]
    L = [(C - w, cy - h / 2), (C, cy), (C, cy + h), (C - w, cy + h / 2)]
    R = [(C, cy), (C + w, cy - h / 2), (C + w, cy + h / 2), (C, cy + h)]
    P = lambda pts: " ".join("%.1f,%.1f" % p for p in pts)
    if style == "solid":
        return (f'<polygon points="{P(T)}" fill="url(#top)"/><polygon points="{P(L)}" fill="url(#left)"/><polygon points="{P(R)}" fill="url(#right)"/>'
                f'<path d="M{P(T[:1])} L{P(T[1:2])} L{P(R[2:3])} L{P(R[3:4])} L{P(L[3:4])} L{P(T[3:4])} Z M{C},{cy} L{C},{cy + h} M{C},{cy} L{C + w},{cy - h / 2} M{C},{cy} L{C - w},{cy - h / 2}" '
                f'fill="none" stroke="#FFFFFF" stroke-opacity="0.55" stroke-width="1.6" stroke-linejoin="round"/>')
    if style == "glass":
        return (f'<polygon points="{P(T)}" fill="#BFF4FF" fill-opacity="0.55"/><polygon points="{P(L)}" fill="#4FB8FF" fill-opacity="0.35"/>'
                f'<polygon points="{P(R)}" fill="#8A5CFF" fill-opacity="0.35"/>'
                f'<circle cx="{C}" cy="{cy}" r="{10 * s}" fill="#FFFFFF" filter="url(#glow)" opacity="0.9"/>'
                f'<path d="M{P(T)} Z M{P(L)} Z M{P(R)} Z" fill="none" stroke="#FFFFFF" stroke-width="2" stroke-linejoin="round"/>')
    if style == "wire":
        d = f'M{P(T)} Z M{C},{cy} L{C},{cy + h} L{C - w},{cy + h / 2} L{C - w},{cy - h / 2} M{C},{cy + h} L{C + w},{cy + h / 2} L{C + w},{cy - h / 2}'
        return (f'<path d="{d}" fill="none" stroke="url(#qu)" stroke-width="7" filter="url(#glow)" stroke-linejoin="round"/>'
                f'<path d="{d}" fill="none" stroke="url(#qu)" stroke-width="3.4" stroke-linejoin="round"/>'
                f'<path d="{d}" fill="none" stroke="#FFFFFF" stroke-width="1.1" stroke-opacity="0.8" stroke-linejoin="round"/>')
    if style == "flat":
        return f'<polygon points="{P(T)}" fill="#FFFFFF"/><polygon points="{P(L)}" fill="#FFFFFF" fill-opacity="0.72"/><polygon points="{P(R)}" fill="#FFFFFF" fill-opacity="0.5"/>'


def electron(style="solid"):
    out = ""
    for o, a in ELEC:
        x, y = pt(ROTS[o], a)
        if style == "solid":
            out += f'<circle cx="{x:.1f}" cy="{y:.1f}" r="10.5" fill="#FFFFFF"/><circle cx="{x:.1f}" cy="{y:.1f}" r="5" fill="url(#qu)"/>'
        elif style == "glow":
            out += f'<circle cx="{x:.1f}" cy="{y:.1f}" r="13" fill="#9FEFFF" filter="url(#glow)"/><circle cx="{x:.1f}" cy="{y:.1f}" r="5.5" fill="#FFFFFF"/>'
        elif style == "trail":
            for k in range(14):
                xx, yy = pt(ROTS[o], a - 0.045 * k)
                out += f'<circle cx="{xx:.1f}" cy="{yy:.1f}" r="{8.5 - k * 0.5:.1f}" fill="#FFFFFF" fill-opacity="{0.5 * (1 - k / 14):.2f}"/>'
            out += f'<circle cx="{x:.1f}" cy="{y:.1f}" r="9" fill="#FFFFFF"/><circle cx="{x:.1f}" cy="{y:.1f}" r="4.2" fill="url(#qu)"/>'
        elif style == "flat":
            out += f'<circle cx="{x:.1f}" cy="{y:.1f}" r="9" fill="#FFFFFF"/>'
    return out


def orbits(half, width, gap, stroke="url(#qu)", op=1.0, extra=""):
    """mitad de atrás (half=0: ángulos π..2π) o de adelante (half=1: 0..π), con un borde oscuro que separa los cruces."""
    a0, a1 = (math.pi, 2 * math.pi) if half == 0 else (0, math.pi)
    s = ""
    for r in ROTS:
        d = arc(r, a0 - 0.02, a1 + 0.02)
        if gap and half == 1:                                       # el borde oscuro solo en el medio (no corta las puntas)
            s += f'<path d="{arc(r, a0 + 0.35, a1 - 0.35)}" fill="none" stroke="{gap}" stroke-width="{width + 7}" stroke-linecap="butt"/>'
        s += f'<path d="{d}" fill="none" stroke="{stroke}" stroke-width="{width}" stroke-linecap="round" stroke-opacity="{op}" {extra}/>'
    return s


def tapered(half):
    """órbitas con grosor que cambia con la profundidad (gruesas adelante, finas atrás)."""
    s = ""
    a0, a1 = (math.pi, 2 * math.pi) if half == 0 else (0, math.pi)
    for r in ROTS:
        n = 60
        for i in range(n):
            aa, bb = a0 + (a1 - a0) * i / n, a0 + (a1 - a0) * (i + 1) / n
            depth = math.sin((aa + bb) / 2)          # -1 atrás … 1 adelante
            w = 7.5 + 5.5 * depth
            (x1, y1), (x2, y2) = pt(r, aa), pt(r, bb)
            if half == 1 and 0.35 < aa < math.pi - 0.35: s += f'<path d="M{x1:.2f},{y1:.2f} L{x2:.2f},{y2:.2f}" stroke="#0B0614" stroke-width="{w + 6:.1f}" stroke-linecap="butt"/>'
        for i in range(n):
            aa, bb = a0 + (a1 - a0) * i / n, a0 + (a1 - a0) * (i + 1) / n
            depth = math.sin((aa + bb) / 2); w = 7.5 + 5.5 * depth
            (x1, y1), (x2, y2) = pt(r, aa), pt(r, bb)
            s += f'<path d="M{x1:.2f},{y1:.2f} L{x2:.2f},{y2:.2f}" stroke="url(#qu)" stroke-width="{w:.1f}" stroke-linecap="round"/>'
    return s


BG = "#0B0614"


def svg(body, bg=True):
    b = f'<rect width="256" height="256" fill="{BG}"/>' if bg else ""
    return f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 256 256" width="256" height="256">{defs()}{b}{body}</svg>'


OPTS = {
    "1 · Limpio": orbits(0, 8, BG, op=0.6) + cube() + orbits(1, 9, BG) + electron(),
    "2 · Neón": ('<g filter="url(#glow2)" opacity="0.55">' + orbits(0, 9, None) + orbits(1, 9, None) + '</g>'
                 + orbits(0, 5, None, op=0.55) + cube(style="wire") + orbits(1, 5.5, BG)
                 + orbits(1, 1.6, None, stroke="#FFFFFF", op=0.7) + electron("glow")),
    "3 · Profundidad": tapered(0) + cube() + tapered(1) + electron("trail"),
    "4 · Cristal": ('<circle cx="128" cy="128" r="70" fill="url(#qu)" opacity="0.18" filter="url(#glow2)"/>'
                    + orbits(0, 6, BG, op=0.5) + cube(1.25, "glass") + orbits(1, 7, BG) + electron("glow")),
    "5 · Mínimo": orbits(0, 6, BG, op=0.45) + cube(1.0) + orbits(1, 6.5, BG) + electron("flat"),
    "6 · Insignia": None,
}
# insignia: átomo blanco sobre un cuadrado redondeado con el degradado (como ícono de app)
badge = ('<rect x="8" y="8" width="240" height="240" rx="56" fill="url(#badge)"/>'
         '<rect x="8" y="8" width="240" height="120" rx="56" fill="#FFFFFF" fill-opacity="0.08"/>'
         '<g transform="translate(128 128) scale(0.82) translate(-128 -128)">'
         + orbits(0, 8, None, stroke="#FFFFFF", op=0.55) + cube(style="flat") + orbits(1, 9, "#6A5CFF", stroke="#FFFFFF") + electron("flat") + '</g>')
OPTS["6 · Insignia"] = badge

os.makedirs(f"{OUT}/svg", exist_ok=True)
from PIL import Image, ImageDraw, ImageFont
F = ImageFont.truetype("/usr/share/fonts/inter/Inter.ttc", 30, index=4)
cell_w, cell_h = 520, 660
sheet = Image.new("RGB", (cell_w * 3, cell_h * 2), (11, 6, 20)); d = ImageDraw.Draw(sheet)
for i, (name, body) in enumerate(OPTS.items()):
    p = f"{OUT}/svg/opcion-{i + 1}.svg"
    open(p, "w").write(svg(body))
    subprocess.run(["rsvg-convert", "-w", "460", "-h", "460", p, "-o", "/tmp/_o.png"], check=True)
    subprocess.run(["rsvg-convert", "-w", "48", "-h", "48", p, "-o", "/tmp/_s.png"], check=True)
    x, y = (i % 3) * cell_w, (i // 3) * cell_h
    sheet.paste(Image.open("/tmp/_o.png").convert("RGB"), (x + 30, y + 30))
    sm = Image.open("/tmp/_s.png").convert("RGB")
    sheet.paste(sm, (x + 30, y + 520)); sheet.paste(sm.resize((24, 24), Image.LANCZOS), (x + 92, y + 532))
    d.text((x + 140, y + 540), name, font=F, fill=(240, 236, 250))
# el antiguo, chico, para comparar
sheet.save(f"{OUT}/opciones.png")
print("ok")
