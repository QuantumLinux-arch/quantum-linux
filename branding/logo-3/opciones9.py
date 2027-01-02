"""La B (vuelta-b) con un círculo al estilo Pulsar (imperfecciones leves, degradado azul de Quantum) en vez del cubo.
3 variantes → opciones9.png (y svg/circulo-N.svg)."""
import math, os, subprocess
from PIL import Image, ImageDraw, ImageFont
D = os.path.dirname(os.path.abspath(__file__))
src = open(f"{D}/opciones2.py").read().split("# cabezas:")[0]
src = src.replace("        op = u ** gamma\n", "        op = FLOOR + (1 - FLOOR) * u ** gamma\n")
FLOOR = 0.34
exec(src)
DEFS = DEFS.replace("</defs>", """  <linearGradient id="qc" x1="0.1" y1="0.1" x2="0.9" y2="0.9"><stop offset="0" stop-color="#8FE6FF"/><stop offset="0.45" stop-color="#4F8BFF"/><stop offset="0.75" stop-color="#6A5CFF"/><stop offset="1" stop-color="#A04DFF"/></linearGradient>
  <filter id="cglow" x="-40%" y="-40%" width="180%" height="180%"><feGaussianBlur stdDeviation="3.2"/></filter>
  <radialGradient id="inner" cx="0.5" cy="0.5" r="0.5"><stop offset="0.7" stop-color="#4F6BFF" stop-opacity="0"/><stop offset="1" stop-color="#4F6BFF" stop-opacity="0.28"/></radialGradient>
</defs>""")


def circle_d(R):
    pts = []
    for i in range(181):
        t = 2 * math.pi * i / 180
        k = 1 + 0.024 * math.sin(3 * t + 1.0) + 0.014 * math.sin(5 * t + 2.3) + 0.007 * math.sin(8 * t + 0.4)
        pts.append((C + R * k * math.cos(t), C + R * k * math.sin(t)))
    return "M" + " L".join("%.2f,%.2f" % p for p in pts) + " Z"


def pulsar_circle(R, fill=True, w=3.4):
    d = circle_d(R)
    s = ""
    if fill: s += f'<path d="{d}" fill="#07051A"/><path d="{d}" fill="url(#inner)"/>'
    s += (f'<path d="{d}" fill="none" stroke="url(#qc)" stroke-width="{w * 2.2:.1f}" opacity="0.7" filter="url(#cglow)"/>'
          f'<path d="{d}" fill="none" stroke="url(#qc)" stroke-width="{w:.1f}"/>'
          f'<path d="{d}" fill="none" stroke="#FFFFFF" stroke-width="{w * 0.3:.2f}" stroke-opacity="0.6"/>')
    return s


H3 = (0.45, 0.6, 2.6)
VARS = [("Círculo del tamaño del cubo", 27, True)]
F = ImageFont.truetype("/usr/share/fonts/inter/Inter.ttc", 26, index=4)
cw_, ch_ = 620, 740
sheet = Image.new("RGB", (cw_ * 1, ch_), (11, 6, 20)); d = ImageDraw.Draw(sheet)
for i, (name, R, fill) in enumerate(VARS):
    cube = lambda s=1.15, style="solid", R=R, fill=fill: pulsar_circle(R, fill)
    body = atom(H3, 6.0, 2.2, 8.5, gamma=1.6)
    p = f"{D}/svg/circulo-{'abc'[i]}.svg"
    open(p, "w").write(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 256 256" width="256" height="256">{DEFS}<rect width="256" height="256" fill="{BG}"/>{body}</svg>')
    subprocess.run(["rsvg-convert", "-w", "580", "-h", "580", p, "-o", "/tmp/_o.png"], check=True)
    subprocess.run(["rsvg-convert", "-w", "48", "-h", "48", p, "-o", "/tmp/_s.png"], check=True)
    x = i * cw_
    sheet.paste(Image.open("/tmp/_o.png").convert("RGB"), (x + 20, 20))
    sm = Image.open("/tmp/_s.png").convert("RGB")
    sheet.paste(sm, (x + 24, 620)); sheet.paste(sm.resize((24, 24), Image.LANCZOS), (x + 86, 632))
    d.text((x + 124, 640), name, font=F, fill=(240, 236, 250))
sheet.save(f"{D}/opciones9.png"); print("ok")
