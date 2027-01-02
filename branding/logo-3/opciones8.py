"""Opción 2 de la segunda tanda («vuelta casi completa»: el electrón brillante dibuja su órbita con su estela)
con las líneas más visibles: la cola no se apaga del todo (FLOOR) y es algo más gruesa. 3 niveles → opciones8.png."""
import math, os, subprocess
from PIL import Image, ImageDraw, ImageFont
D = os.path.dirname(os.path.abspath(__file__))
src = open(f"{D}/opciones2.py").read().split("# cabezas:")[0]
src = src.replace("        op = u ** gamma\n", "        op = FLOOR + (1 - FLOOR) * u ** gamma\n")
src = src.replace("        w = w0 + (w1 - w0) * u ** gamma\n", "        w = w0 + (w1 - w0) * u ** gamma\n")
FLOOR = 0.0
exec(src)
H3 = (0.45, 0.6, 2.6)
LEVELS = [("A · Un poco más visible", 0.22, 1.6), ("B · Intermedio", 0.34, 2.2), ("C · Más visible", 0.46, 2.8)]
F = ImageFont.truetype("/usr/share/fonts/inter/Inter.ttc", 26, index=4)
cw_, ch_ = 620, 740
sheet = Image.new("RGB", (cw_ * 3, ch_), (11, 6, 20)); d = ImageDraw.Draw(sheet)
for i, (name, fl, wmin) in enumerate(LEVELS):
    FLOOR = fl
    body = atom(H3, 6.0, wmin, 8.5, gamma=1.6)
    p = f"{D}/svg/vuelta-{'abc'[i]}.svg"
    open(p, "w").write(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 256 256" width="256" height="256">{DEFS}<rect width="256" height="256" fill="{BG}"/>{body}</svg>')
    subprocess.run(["rsvg-convert", "-w", "580", "-h", "580", p, "-o", "/tmp/_o.png"], check=True)
    subprocess.run(["rsvg-convert", "-w", "48", "-h", "48", p, "-o", "/tmp/_s.png"], check=True)
    x = i * cw_
    sheet.paste(Image.open("/tmp/_o.png").convert("RGB"), (x + 20, 20))
    sm = Image.open("/tmp/_s.png").convert("RGB")
    sheet.paste(sm, (x + 24, 620)); sheet.paste(sm.resize((24, 24), Image.LANCZOS), (x + 86, 632))
    d.text((x + 124, 640), name, font=F, fill=(240, 236, 250))
sheet.save(f"{D}/opciones8.png"); print("ok")
