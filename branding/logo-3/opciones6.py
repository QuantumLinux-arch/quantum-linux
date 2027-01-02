"""Opción 1 (simple) + estelas suaves: las órbitas completas siguen visibles y cada electrón deja un destello más claro
detrás, que se funde con el color de la órbita. 3 variantes → opciones6.png (y svg/estela-suave-N.svg)."""
import math, os, subprocess
from PIL import Image, ImageDraw, ImageFont

D = os.path.dirname(os.path.abspath(__file__))
C, RX, RY, W = 128.0, 100.0, 36.0, 7.0
ROTS = (90, -30, 30)
BG = "#0E0A18"
GSTOPS = [(0.0, (111, 214, 255)), (0.5, (122, 107, 255)), (1.0, (179, 107, 255))]   # el degradado de las órbitas


def pt(rot, a):
    x, y = RX * math.cos(a), RY * math.sin(a); c, s = math.cos(math.radians(rot)), math.sin(math.radians(rot))
    return C + x * c - y * s, C + x * s + y * c


def arc(rot, a0, a1, n=90):
    return "M" + " L".join("%.2f,%.2f" % pt(rot, a0 + (a1 - a0) * i / n) for i in range(n + 1))


def gcol(x, y):
    """color del degradado (30,30)→(226,226) en ese punto."""
    u = min(1.0, max(0.0, ((x - 30) + (y - 30)) / (2 * 196)))
    for (a, ca), (b, cb) in zip(GSTOPS, GSTOPS[1:]):
        if u <= b:
            k = (u - a) / (b - a); return tuple(ca[i] + (cb[i] - ca[i]) * k for i in range(3))
    return GSTOPS[-1][1]


def hexc(c): return "#%02X%02X%02X" % tuple(int(max(0, min(255, v))) for v in c)


def trail(rot, head, length, half, n=120):
    s = ""
    for i in range(n):
        u0, u1 = i / n, (i + 1) / n
        a0, a1 = head - length * (1 - u0), head - length * (1 - u1)
        if (math.sin((a0 + a1) / 2) > 0) != (half == 1): continue
        k = ((u0 + u1) / 2) ** 1.6                       # 0 en la cola … 1 junto al electrón
        (x0, y0), (x1, y1) = pt(rot, a0), pt(rot, a1)
        base = gcol((x0 + x1) / 2, (y0 + y1) / 2)
        c = tuple(base[j] + (255 - base[j]) * 0.85 * k for j in range(3))
        s += f'<path d="M{x0:.2f},{y0:.2f} L{x1:.2f},{y1:.2f}" stroke="{hexc(c)}" stroke-width="{W + 2.6 * k:.2f}" stroke-linecap="round"/>'
    return s


def logo(heads, length, er=7.5, halo=0.0):
    back = front = ""
    for r in ROTS:
        back += f'<path d="{arc(r, math.pi - 0.02, 2 * math.pi + 0.02)}" fill="none" stroke="url(#g)" stroke-width="{W}" stroke-linecap="round"/>'
    for r, h in zip(ROTS, heads):
        if h is not None: back += trail(r, h, length, 0)
    for r in ROTS:
        front += f'<path d="{arc(r, 0.4, math.pi - 0.4)}" fill="none" stroke="{BG}" stroke-width="{W + 6}" stroke-linecap="butt"/>'
        front += f'<path d="{arc(r, -0.02, math.pi + 0.02)}" fill="none" stroke="url(#g)" stroke-width="{W}" stroke-linecap="round"/>'
    for r, h in zip(ROTS, heads):
        if h is not None: front += trail(r, h, length, 1)
    h_, cw = 24.0, 20.8
    T = [(C, C - h_), (C + cw, C - h_ / 2), (C, C), (C - cw, C - h_ / 2)]
    L = [(C - cw, C - h_ / 2), (C, C), (C, C + h_), (C - cw, C + h_ / 2)]
    R = [(C, C), (C + cw, C - h_ / 2), (C + cw, C + h_ / 2), (C, C + h_)]
    P = lambda pts: " ".join("%.1f,%.1f" % p for p in pts)
    cube = f'<polygon points="{P(T)}" fill="#A9E9FF"/><polygon points="{P(L)}" fill="#5C8DFF"/><polygon points="{P(R)}" fill="#8B5CFF"/>'
    el = ""
    for r, h in zip(ROTS, heads):
        if h is None: continue
        x, y = pt(r, h)
        if halo: el += f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{er * 2.2:.1f}" fill="#BFEFFF" opacity="{halo}" filter="url(#soft)"/>'
        el += f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{er}" fill="#FFFFFF"/>'
    return back + cube + front + el


DEFS = """<defs>
  <linearGradient id="g" x1="30" y1="30" x2="226" y2="226" gradientUnits="userSpaceOnUse">
    <stop offset="0" stop-color="#6FD6FF"/><stop offset="0.5" stop-color="#7A6BFF"/><stop offset="1" stop-color="#B36BFF"/></linearGradient>
  <filter id="soft" x="-80%" y="-80%" width="260%" height="260%"><feGaussianBlur stdDeviation="3.5"/></filter>
</defs>"""

OPTS = [
    ("A · Dos electrones (como el original)", logo((None, 3.05, 0.9), 2.4)),
    ("B · Tres electrones", logo((0.45, 3.05, 0.9), 2.2)),
    ("C · Estelas largas + halo suave", logo((0.45, 3.05, 0.9), 3.6, halo=0.6)),
]
os.makedirs(f"{D}/svg", exist_ok=True)
F = ImageFont.truetype("/usr/share/fonts/inter/Inter.ttc", 26, index=4)
cw_, ch_ = 620, 740
sheet = Image.new("RGB", (cw_ * 3, ch_), (14, 10, 24)); d = ImageDraw.Draw(sheet)
for i, (name, body) in enumerate(OPTS):
    p = f"{D}/svg/estela-suave-{'abc'[i]}.svg"
    open(p, "w").write(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 256 256" width="256" height="256">{DEFS}<rect width="256" height="256" fill="{BG}"/>{body}</svg>')
    subprocess.run(["rsvg-convert", "-w", "580", "-h", "580", p, "-o", "/tmp/_o.png"], check=True)
    subprocess.run(["rsvg-convert", "-w", "48", "-h", "48", p, "-o", "/tmp/_s.png"], check=True)
    x = i * cw_
    sheet.paste(Image.open("/tmp/_o.png").convert("RGB"), (x + 20, 20))
    sm = Image.open("/tmp/_s.png").convert("RGB")
    sheet.paste(sm, (x + 24, 620)); sheet.paste(sm.resize((24, 24), Image.LANCZOS), (x + 86, 632))
    d.text((x + 124, 640), name, font=F, fill=(240, 236, 250))
sheet.save(f"{D}/opciones6.png"); print("ok")
