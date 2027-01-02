"""Logo antiguo remasterizado, idea «el electrón dibuja su órbita»: cada órbita es la estela (destello) que deja su
electrón — brillante y gruesa junto a él, se desvanece hacia atrás. Con profundidad: la parte de atrás pasa detrás
del cubo. 6 opciones → opciones2.png (y svg/estela-N.svg)."""
import math, os, subprocess
from PIL import Image, ImageDraw, ImageFont

C, RX, RY = 128.0, 104.0, 38.0
ROTS = (90, -30, 30)
BG = "#0B0614"
OUT = os.path.dirname(os.path.abspath(__file__))
STOPS = [(0.0, (177, 77, 255)), (0.5, (106, 92, 255)), (0.82, (79, 216, 255)), (1.0, (235, 252, 255))]   # cola → cabeza


BGc = (11, 6, 20)


def mixbg(hexc, op):
    c = tuple(int(hexc[i:i + 2], 16) for i in (1, 3, 5))
    return "#%02X%02X%02X" % tuple(int(BGc[i] + (c[i] - BGc[i]) * op) for i in range(3))


def col(u):
    for (a, ca), (b, cb) in zip(STOPS, STOPS[1:]):
        if u <= b:
            k = (u - a) / (b - a); return "#%02X%02X%02X" % tuple(int(ca[i] + (cb[i] - ca[i]) * k) for i in range(3))
    return "#FFFFFF"


def pt(rot, a):
    x, y = RX * math.cos(a), RY * math.sin(a); c, s = math.cos(math.radians(rot)), math.sin(math.radians(rot))
    return C + x * c - y * s, C + x * s + y * c


def trail(rot, head, length, w0, w1, half, gamma=1.3, n=170, depth=True):
    """segmentos de la estela de una órbita (de la cola a la cabeza), solo los de la mitad pedida
    (half 0 = atrás: sin(a) < 0; 1 = adelante). length en radianes."""
    out = []
    for i in range(n):
        u0, u1 = i / n, (i + 1.15) / n
        a0, a1 = head - length * (1 - u0), head - length * (1 - min(1.0, u1))
        am = (a0 + a1) / 2
        front = math.sin(am) > 0
        if (half == 1) != front: continue
        u = (u0 + u1) / 2
        w = w0 + (w1 - w0) * u ** gamma
        op = u ** gamma
        if depth and not front: op *= 0.72; w *= 0.85
        (x0, y0), (x1, y1) = pt(rot, a0), pt(rot, a1)
        out.append(f'<path d="M{x0:.2f},{y0:.2f} L{x1:.2f},{y1:.2f}" stroke="{mixbg(col(u), op)}" stroke-width="{w:.2f}" stroke-linecap="round"/>')
    return "".join(out)


def ghost(rot, half, w=1.6, op=0.18):
    a0, a1 = (math.pi, 2 * math.pi) if half == 0 else (0, math.pi)
    d = "M" + " L".join("%.2f,%.2f" % pt(rot, a0 + (a1 - a0) * i / 60) for i in range(61))
    return f'<path d="{d}" fill="none" stroke="#8F9BFF" stroke-width="{w}" stroke-opacity="{op}"/>'


def head(rot, a, r=7.5, glow=True):
    x, y = pt(rot, a)
    g = f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r * 2.2:.1f}" fill="#9FEFFF" opacity="0.75" filter="url(#glow)"/>' if glow else ""
    return g + f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r:.1f}" fill="#FFFFFF"/>'


def cube(s=1.15, style="solid"):
    h = 26 * s; w = 22.6 * s; cy = C
    T = [(C, cy - h), (C + w, cy - h / 2), (C, cy), (C - w, cy - h / 2)]
    L = [(C - w, cy - h / 2), (C, cy), (C, cy + h), (C - w, cy + h / 2)]
    R = [(C, cy), (C + w, cy - h / 2), (C + w, cy + h / 2), (C, cy + h)]
    P = lambda pts: " ".join("%.1f,%.1f" % p for p in pts)
    if style == "glass":
        return (f'<polygon points="{P(T)}" fill="#BFF4FF" fill-opacity="0.5"/><polygon points="{P(L)}" fill="#4FB8FF" fill-opacity="0.32"/>'
                f'<polygon points="{P(R)}" fill="#8A5CFF" fill-opacity="0.32"/><circle cx="{C}" cy="{cy}" r="{10 * s}" fill="#FFFFFF" filter="url(#glow)" opacity="0.85"/>'
                f'<path d="M{P(T)} Z M{P(L)} Z M{P(R)} Z" fill="none" stroke="#FFFFFF" stroke-width="1.8" stroke-linejoin="round"/>')
    return (f'<polygon points="{P(T)}" fill="url(#top)"/><polygon points="{P(L)}" fill="url(#left)"/><polygon points="{P(R)}" fill="url(#right)"/>'
            f'<path d="M{P(T)} Z M{C},{cy} L{C},{cy + h} M{P(L[3:4])} L{P(L[0:1])} M{P(R[2:3])} L{P(R[1:2])} M{P(L[3:4])} L{C},{cy + h} L{P(R[2:3])}" '
            f'fill="none" stroke="#FFFFFF" stroke-opacity="0.5" stroke-width="1.4" stroke-linejoin="round"/>')


DEFS = """<defs>
  <linearGradient id="top" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#9FEFFF"/><stop offset="1" stop-color="#7C8BFF"/></linearGradient>
  <linearGradient id="left" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#4FB8FF"/><stop offset="1" stop-color="#5A4FE0"/></linearGradient>
  <linearGradient id="right" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#7A5CFF"/><stop offset="1" stop-color="#9A3FE6"/></linearGradient>
  <filter id="glow" x="-80%" y="-80%" width="260%" height="260%"><feGaussianBlur stdDeviation="4"/></filter>
  <filter id="soft" x="-30%" y="-30%" width="160%" height="160%"><feGaussianBlur stdDeviation="6"/></filter>
</defs>"""


def atom(heads, length, w0, w1, ghosts=False, cube_style="solid", glow_trails=False, gamma=1.3, hr=7.5):
    """heads: ángulo de cada electrón por órbita (None = esa órbita sin electrón)."""
    back = front = ""
    for rot, h in zip(ROTS, heads):
        if ghosts: back += ghost(rot, 0); front += ghost(rot, 1)
        if h is None: continue
        back += trail(rot, h, length, w0, w1, 0, gamma)
        front += trail(rot, h, length, w0, w1, 1, gamma)
    heads_svg = "".join(head(r, h, hr) for r, h in zip(ROTS, heads) if h is not None)
    heads_back = ""
    glowL = f'<g filter="url(#soft)" opacity="0.8">{back}{front}</g>' if glow_trails else ""
    return glowL + back + heads_back + cube(style=cube_style) + front + heads_svg


# cabezas: dónde va cada electrón (adelante = sin > 0)
H3 = (0.45, 0.6, 2.6)                        # los tres adelante: abajo-izq, arriba-der, arriba-izq
OPTS = {
    "1 · Tres cometas": atom(H3, 4.6, 0.4, 9.0),
    "2 · Vuelta casi completa": atom(H3, 6.0, 0.3, 8.0, gamma=1.6),
    "3 · Dos cometas (como el original)": atom((None, 0.6, 2.6), 5.2, 0.4, 9.0, ghosts=True),
    "4 · Estelas cortas + órbitas tenues": atom(H3, 2.6, 0.3, 8.5, ghosts=True, gamma=1.1),
    "5 · Destello de neón": atom(H3, 4.8, 0.4, 7.5, glow_trails=True, cube_style="glass"),
    "6 · Finas y elegantes": atom(H3, 5.4, 0.2, 5.0, gamma=1.8, hr=6.0),
}

os.makedirs(f"{OUT}/svg", exist_ok=True)
F = ImageFont.truetype("/usr/share/fonts/inter/Inter.ttc", 26, index=4)
cw, ch = 520, 660
sheet = Image.new("RGB", (cw * 3, ch * 2), (11, 6, 20)); d = ImageDraw.Draw(sheet)
for i, (name, body) in enumerate(OPTS.items()):
    p = f"{OUT}/svg/estela-{i + 1}.svg"
    open(p, "w").write(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 256 256" width="256" height="256">{DEFS}<rect width="256" height="256" fill="{BG}"/>{body}</svg>')
    subprocess.run(["rsvg-convert", "-w", "460", "-h", "460", p, "-o", "/tmp/_o.png"], check=True)
    subprocess.run(["rsvg-convert", "-w", "48", "-h", "48", p, "-o", "/tmp/_s.png"], check=True)
    x, y = (i % 3) * cw, (i // 3) * ch
    sheet.paste(Image.open("/tmp/_o.png").convert("RGB"), (x + 30, y + 30))
    sm = Image.open("/tmp/_s.png").convert("RGB")
    sheet.paste(sm, (x + 30, y + 520)); sheet.paste(sm.resize((24, 24), Image.LANCZOS), (x + 92, y + 532))
    d.text((x + 130, y + 540), name, font=F, fill=(240, 236, 250))
sheet.save(f"{OUT}/opciones2.png"); print("ok")
