"""Remakes del logo original con más fuerza (formas sólidas y gruesas que se leen de lejos y en chico).
6 opciones → opciones3.png (y svg/remake-N.svg)."""
import math, os, subprocess
from PIL import Image, ImageDraw, ImageFont

C, RX, RY = 128.0, 104.0, 38.0
ROTS = (90, -30, 30)
BG = "#0B0614"
OUT = os.path.dirname(os.path.abspath(__file__))
OC = ("#4FD8FF", "#6A5CFF", "#B14DFF")         # un color por órbita


def pt(rot, a, rx=RX, ry=RY):
    x, y = rx * math.cos(a), ry * math.sin(a); c, s = math.cos(math.radians(rot)), math.sin(math.radians(rot))
    return C + x * c - y * s, C + x * s + y * c


def arc(rot, a0, a1, n=90, **k):
    return "M" + " L".join("%.2f,%.2f" % pt(rot, a0 + (a1 - a0) * i / n, **k) for i in range(n + 1))


DEFS = """<defs>
  <linearGradient id="qu" x1="20" y1="20" x2="236" y2="236" gradientUnits="userSpaceOnUse">
    <stop offset="0" stop-color="#4FD8FF"/><stop offset="0.5" stop-color="#6A5CFF"/><stop offset="1" stop-color="#B14DFF"/></linearGradient>
  <linearGradient id="top" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#A8F2FF"/><stop offset="1" stop-color="#7C8BFF"/></linearGradient>
  <linearGradient id="left" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#4FB8FF"/><stop offset="1" stop-color="#5A4FE0"/></linearGradient>
  <linearGradient id="right" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#7A5CFF"/><stop offset="1" stop-color="#9A3FE6"/></linearGradient>
  <radialGradient id="badge" cx="0.3" cy="0.2" r="1.05"><stop offset="0" stop-color="#5FD8FF"/><stop offset="0.5" stop-color="#6A5CFF"/><stop offset="1" stop-color="#A63FEA"/></radialGradient>
  <filter id="glow" x="-60%" y="-60%" width="220%" height="220%"><feGaussianBlur stdDeviation="4"/></filter>
  <filter id="soft" x="-30%" y="-30%" width="160%" height="160%"><feGaussianBlur stdDeviation="9"/></filter>
</defs>"""


def P(pts): return " ".join("%.1f,%.1f" % p for p in pts)


def cube(s=1.2, style="solid", cy=C):
    h = 26 * s; w = 22.6 * s
    T = [(C, cy - h), (C + w, cy - h / 2), (C, cy), (C - w, cy - h / 2)]
    L = [(C - w, cy - h / 2), (C, cy), (C, cy + h), (C - w, cy + h / 2)]
    R = [(C, cy), (C + w, cy - h / 2), (C + w, cy + h / 2), (C, cy + h)]
    if style == "solid":
        return f'<polygon points="{P(T)}" fill="url(#top)"/><polygon points="{P(L)}" fill="url(#left)"/><polygon points="{P(R)}" fill="url(#right)"/>'
    if style == "white":
        return f'<polygon points="{P(T)}" fill="#FFFFFF"/><polygon points="{P(L)}" fill="#FFFFFF" fill-opacity="0.75"/><polygon points="{P(R)}" fill="#FFFFFF" fill-opacity="0.52"/>'
    if style == "hex":                                    # cubo grande: silueta hexagonal con borde
        return (f'<polygon points="{P(T)}" fill="url(#top)"/><polygon points="{P(L)}" fill="url(#left)"/><polygon points="{P(R)}" fill="url(#right)"/>'
                f'<polygon points="{P([T[0], T[1], R[2], R[3], L[3], T[3]])}" fill="none" stroke="#FFFFFF" stroke-width="3" stroke-linejoin="round"/>'
                f'<path d="M{C},{cy} L{C},{cy + h} M{C},{cy} L{T[1][0]},{T[1][1]} M{C},{cy} L{T[3][0]},{T[3][1]}" stroke="#FFFFFF" stroke-width="2" stroke-opacity="0.7"/>')


def solid_orbits(half, width, gapw, colors=None, op_back=1.0):
    a0, a1 = (math.pi, 2 * math.pi) if half == 0 else (0, math.pi)
    s = ""
    for i, r in enumerate(ROTS):
        c = colors[i] if colors else "url(#qu)"
        if half == 1 and gapw:
            s += f'<path d="{arc(r, a0 + 0.3, a1 - 0.3)}" fill="none" stroke="{BG}" stroke-width="{width + gapw}" stroke-linecap="butt"/>'
        s += f'<path d="{arc(r, a0 - 0.02, a1 + 0.02)}" fill="none" stroke="{c}" stroke-width="{width}" stroke-linecap="round" stroke-opacity="{1 if half else op_back}"/>'
    return s


def ribbon(half, colors, wmin=5.0, wmax=17.0):
    """órbitas como cintas: anchas adelante, angostas atrás (relleno, sin uniones)."""
    a0, a1 = (math.pi, 2 * math.pi) if half == 0 else (0, math.pi)
    s = ""
    for i, r in enumerate(ROTS):
        n = 90; L, Rr = [], []
        for k in range(n + 1):
            a = a0 + (a1 - a0) * k / n
            w = wmin + (wmax - wmin) * (math.sin(a) + 1) / 2
            x, y = pt(r, a); x2, y2 = pt(r, a + 1e-3)
            tx, ty = x2 - x, y2 - y; ln = math.hypot(tx, ty); nx, ny = -ty / ln, tx / ln
            L.append((x + nx * w / 2, y + ny * w / 2)); Rr.append((x - nx * w / 2, y - ny * w / 2))
        poly = L + Rr[::-1]
        if half == 1:                                            # borde oscuro solo en el medio (no corta las puntas)
            s += f'<path d="{arc(r, a0 + 0.35, a1 - 0.35)}" fill="none" stroke="{BG}" stroke-width="{wmax + 7}" stroke-linecap="butt"/>'
        s += f'<polygon points="{P(poly)}" fill="{colors[i]}"/>'
    return s


def electrons(style="solid", pos=((1, 3.05), (2, 0.9)), r=12):
    out = ""
    for o, a in pos:
        x, y = pt(ROTS[o], a)
        if style == "solid":
            out += f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r}" fill="#FFFFFF"/><circle cx="{x:.1f}" cy="{y:.1f}" r="{r * 0.48:.1f}" fill="url(#qu)"/>'
        elif style == "glow":
            out += f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r * 1.4}" fill="#9FEFFF" filter="url(#glow)"/><circle cx="{x:.1f}" cy="{y:.1f}" r="{r * 0.62:.1f}" fill="#FFFFFF"/>'
        elif style == "white":
            out += f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r * 0.9:.1f}" fill="#FFFFFF"/>'
        elif style == "ring":
            out += f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r}" fill="{BG}" stroke="#FFFFFF" stroke-width="5"/>'
    return out


def comet_bold(half, colors, length=5.6, w=12.0):
    """estela gruesa y sólida: solo el último tramo se afina (se lee como órbita completa con dirección)."""
    heads = (0.45, 0.6, 2.6)
    s = ""
    for i, (r, h) in enumerate(zip(ROTS, heads)):
        n = 140
        for k in range(n):
            u0, u1 = k / n, (k + 1.2) / n
            a0, a1 = h - length * (1 - u0), h - length * (1 - min(1, u1))
            front = math.sin((a0 + a1) / 2) > 0
            if (half == 1) != front: continue
            u = (u0 + u1) / 2
            ww = w * min(1.0, 0.15 + u * 1.6)
            (x0, y0), (x1, y1) = pt(r, a0), pt(r, a1)
            s += f'<path d="M{x0:.2f},{y0:.2f} L{x1:.2f},{y1:.2f}" stroke="{colors[i]}" stroke-width="{ww:.2f}" stroke-linecap="round"/>'
    if half == 1:
        for r, h in zip(ROTS, heads):
            x, y = pt(r, h); s += f'<circle cx="{x:.1f}" cy="{y:.1f}" r="11" fill="#FFFFFF"/>'
    return s


OPTS = {
    "1 · Grueso y entrelazado": solid_orbits(0, 14, 0) + cube(1.3) + solid_orbits(1, 14, 9) + electrons(),
    "2 · Cintas en 3D": ribbon(0, OC) + cube(1.25) + ribbon(1, OC) + electrons("white", r=11),
    "3 · Un color por órbita": solid_orbits(0, 12, 0, OC) + cube(1.25) + solid_orbits(1, 12, 8, OC) + electrons("ring", r=11),
    "4 · Cometas gruesos": comet_bold(0, OC) + cube(1.25) + comet_bold(1, OC),
    "5 · Cubo protagonista": solid_orbits(0, 9, 0, op_back=0.8) + cube(1.75, "hex") + solid_orbits(1, 9, 8) + electrons(r=11),
    "6 · Insignia sólida": ('<rect x="10" y="10" width="236" height="236" rx="60" fill="url(#badge)"/>'
                           '<g transform="translate(128 128) scale(0.8) translate(-128 -128)">'
                           + solid_orbits(0, 14, 0, ("#FFFFFF",) * 3, op_back=0.6) + cube(1.3, "white")
                           + solid_orbits(1, 14, 0, ("#FFFFFF",) * 3) + electrons("white", r=13) + '</g>'),
}
# en la insignia, el borde que separa los cruces usa el color del fondo de la insignia
OPTS["6 · Insignia sólida"] = OPTS["6 · Insignia sólida"]

os.makedirs(f"{OUT}/svg", exist_ok=True)
F = ImageFont.truetype("/usr/share/fonts/inter/Inter.ttc", 26, index=4)
cw, ch = 520, 660
sheet = Image.new("RGB", (cw * 3, ch * 2), (11, 6, 20)); d = ImageDraw.Draw(sheet)
for i, (name, body) in enumerate(OPTS.items()):
    p = f"{OUT}/svg/remake-{i + 1}.svg"
    open(p, "w").write(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 256 256" width="256" height="256">{DEFS}<rect width="256" height="256" fill="{BG}"/>{body}</svg>')
    subprocess.run(["rsvg-convert", "-w", "460", "-h", "460", p, "-o", "/tmp/_o.png"], check=True)
    subprocess.run(["rsvg-convert", "-w", "48", "-h", "48", p, "-o", "/tmp/_s.png"], check=True)
    x, y = (i % 3) * cw, (i // 3) * ch
    sheet.paste(Image.open("/tmp/_o.png").convert("RGB"), (x + 30, y + 30))
    sm = Image.open("/tmp/_s.png").convert("RGB")
    sheet.paste(sm, (x + 30, y + 520)); sheet.paste(sm.resize((24, 24), Image.LANCZOS), (x + 92, y + 532))
    d.text((x + 130, y + 540), name, font=F, fill=(240, 236, 250))
sheet.save(f"{OUT}/opciones3.png"); print("ok")
