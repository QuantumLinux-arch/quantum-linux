"""Logo antiguo al estilo Pulsar (shader de neón) — 6 opciones → opciones4.png (y png/neon-N.png en 1024).
Uso: build/rec/mar/.venv/bin/python branding/logo-3/opciones4.py"""
import os, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont
sys.path.insert(0, "/home/telmop/dev/distro/build/rec/mar")
from gl import Renderer

D = os.path.dirname(os.path.abspath(__file__))
SS, N = 2, 1024
r = Renderer(N * SS, N * SS, f"{D}/neon.frag")
base = dict(uTime=0.0, uPal=0.0, uWob=0.0, uWave=0.0, uFill=0.0, uDepth=0.6, uTrail=0.0, uThin=1.5, uHalo=1.0, uScale=0.92)
OPTS = {
    "1 · Neón": {},
    "2 · Imperfecto (como Pulsar)": dict(uWob=1.0),
    "3 · Cubo eclipse": dict(uWob=1.0, uFill=1.0),
    "4 · Órbita ondulada": dict(uWob=1.0, uFill=1.0, uWave=1.0),
    "5 · Electrones con estela": dict(uWob=1.0, uFill=1.0, uTrail=1.0),
    "6 · Rosa Pulsar": dict(uWob=1.0, uFill=1.0, uPal=1.0),
}
os.makedirs(f"{D}/png", exist_ok=True)
F = ImageFont.truetype("/usr/share/fonts/inter/Inter.ttc", 26, index=4)
cw, ch = 520, 640
sheet = Image.new("RGB", (cw * 3, ch * 2), (11, 6, 20)); d = ImageDraw.Draw(sheet)
for i, (name, kw) in enumerate(OPTS.items()):
    u = dict(base, **kw)
    img = r.frame(**u).astype(np.float32).reshape(N, SS, N, SS, 3).mean((1, 3))
    im = Image.fromarray(np.clip(img, 0, 255).astype(np.uint8))
    im.save(f"{D}/png/neon-{i + 1}.png")
    x, y = (i % 3) * cw, (i // 3) * ch
    sheet.paste(im.resize((480, 480), Image.LANCZOS), (x + 20, y + 20))
    sm = im.resize((48, 48), Image.LANCZOS)
    sheet.paste(sm, (x + 24, y + 520)); sheet.paste(im.resize((24, 24), Image.LANCZOS), (x + 86, y + 532))
    d.text((x + 124, y + 540), name, font=F, fill=(240, 236, 250))
sheet.save(f"{D}/opciones4.png"); print("ok")
