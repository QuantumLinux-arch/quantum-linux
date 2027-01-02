"""La órbita ES la estela del electrón: no hay línea completa debajo; la línea nace detrás del electrón (nítida) y se
desvanece a lo largo de la vuelta sin desaparecer del todo; delante del electrón queda un hueco (lo que aún no dibuja).
3 variantes → opciones7.png (y svg/dibuja-N.svg)."""
import math, os, subprocess
from PIL import Image, ImageDraw, ImageFont
exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "opciones6.py")).read().split("def trail")[0])
BGc = (14, 10, 24)
DEFS = "<defs/>"


def drawn(rot, head, half, gap, floor, wmin, wmax, n=200, white=0.5):
    length = 2 * math.pi - gap
    s = ""
    for i in range(n):
        u0, u1 = i / n, (i + 1) / n
        a0, a1 = head - length * (1 - u0), head - length * (1 - u1)
        front = math.sin((a0 + a1) / 2) > 0
        if front != (half == 1): continue
        u = (u0 + u1) / 2
        al = floor + (1 - floor) * u ** 1.4
        if not front: al *= 0.8
        (x0, y0), (x1, y1) = pt(rot, a0), pt(rot, a1)
        base = gcol((x0 + x1) / 2, (y0 + y1) / 2)
        wk = max(0.0, (u - 0.85) / 0.15) * white                 # el último tramo, casi blanco
        c = tuple(base[j] + (255 - base[j]) * wk for j in range(3))
        c = tuple(BGc[j] + (c[j] - BGc[j]) * al for j in range(3))
        s += f'<path d="M{x0:.2f},{y0:.2f} L{x1:.2f},{y1:.2f}" stroke="{hexc(c)}" stroke-width="{wmin + (wmax - wmin) * u:.2f}" stroke-linecap="round"/>'
    return s


def logo7(heads, gap=0.55, floor=0.18, wmin=3.5, wmax=7.5, er=7.5):
    back = "".join(drawn(r, h, 0, gap, floor, wmin, wmax) for r, h in zip(ROTS, heads))
    front = ""
    for r, h in zip(ROTS, heads):
        front += f'<path d="{arc(r, 0.4, math.pi - 0.4)}" fill="none" stroke="{BG}" stroke-width="{wmax + 6}" stroke-linecap="butt"/>'
    front += "".join(drawn(r, h, 1, gap, floor, wmin, wmax) for r, h in zip(ROTS, heads))
    h_, cw = 24.0, 20.8
    T = [(C, C - h_), (C + cw, C - h_ / 2), (C, C), (C - cw, C - h_ / 2)]
    L = [(C - cw, C - h_ / 2), (C, C), (C, C + h_), (C - cw, C + h_ / 2)]
    R = [(C, C), (C + cw, C - h_ / 2), (C + cw, C + h_ / 2), (C, C + h_)]
    P = lambda pts: " ".join("%.1f,%.1f" % p for p in pts)
    cube = f'<polygon points="{P(T)}" fill="#A9E9FF"/><polygon points="{P(L)}" fill="#5C8DFF"/><polygon points="{P(R)}" fill="#8B5CFF"/>'
    el = "".join(f'<circle cx="{pt(r, h)[0]:.1f}" cy="{pt(r, h)[1]:.1f}" r="{er}" fill="#FFFFFF"/>' for r, h in zip(ROTS, heads))
    return back + cube + front + el


H = (0.45, 3.05, 0.9)
OPTS = [
    ("A · Se desvanece suave", logo7(H)),
    ("B · Más marcada (se nota toda la órbita)", logo7(H, floor=0.35, wmin=4.5)),
    ("C · Más hueco, más movimiento", logo7(H, gap=1.1, floor=0.12, wmin=3.0)),
]
F = ImageFont.truetype("/usr/share/fonts/inter/Inter.ttc", 26, index=4)
cw_, ch_ = 620, 740
sheet = Image.new("RGB", (cw_ * 3, ch_), BGc); d = ImageDraw.Draw(sheet)
for i, (name, body) in enumerate(OPTS):
    p = f"{D}/svg/dibuja-{'abc'[i]}.svg"
    open(p, "w").write(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 256 256" width="256" height="256">{DEFS}<rect width="256" height="256" fill="{BG}"/>{body}</svg>')
    subprocess.run(["rsvg-convert", "-w", "580", "-h", "580", p, "-o", "/tmp/_o.png"], check=True)
    subprocess.run(["rsvg-convert", "-w", "48", "-h", "48", p, "-o", "/tmp/_s.png"], check=True)
    x = i * cw_
    sheet.paste(Image.open("/tmp/_o.png").convert("RGB"), (x + 20, 20))
    sm = Image.open("/tmp/_s.png").convert("RGB")
    sheet.paste(sm, (x + 24, 620)); sheet.paste(sm.resize((24, 24), Image.LANCZOS), (x + 86, 632))
    d.text((x + 124, 640), name, font=F, fill=(240, 236, 250))
sheet.save(f"{D}/opciones7.png"); print("ok")
