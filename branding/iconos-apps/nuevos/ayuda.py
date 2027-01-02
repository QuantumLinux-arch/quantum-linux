"""Opciones nuevas para el ícono de Ayuda y sugerencias (sin corazón), cada una en estilo A (pastel) y B (Nimbus)."""
import os, subprocess
from PIL import Image, ImageDraw, ImageFont
HERE = os.path.dirname(os.path.abspath(__file__))
DARK, NB, NF = "#0E1A16", "#17211F", "#9FE0CC"

def g(kind, c, accent, bg):
    S = f'stroke="{c}" stroke-linecap="round" stroke-linejoin="round" fill="none"'
    if kind == "salvavidas":    # salvavidas: el símbolo clásico de ayuda
        segs = "".join(f'<path d="M256 256 m{dx} {dy} " />' for dx, dy in ())
        return f'''
  <circle cx="256" cy="256" r="150" {S} stroke-width="30"/>
  <circle cx="256" cy="256" r="66" {S} stroke-width="30"/>
  <path d="M150 150 L209 209 M362 150 L303 209 M150 362 L209 303 M362 362 L303 303" stroke="{accent}" stroke-width="58" stroke-linecap="butt"/>
  <circle cx="256" cy="256" r="150" {S} stroke-width="30"/>
  <circle cx="256" cy="256" r="66" {S} stroke-width="30"/>'''
    if kind == "pregunta":      # globo de diálogo con un signo de pregunta y un destello (dudas e ideas)
        return f'''
  <path d="M146 124 H346 Q392 124 392 170 V286 Q392 332 346 332 H262 L190 392 V332 H146 Q100 332 100 286 V170 Q100 124 146 124 Z" {S} stroke-width="30"/>
  <path d="M212 196 Q214 160 250 160 Q288 160 288 194 Q288 216 262 228 Q250 234 250 254" {S} stroke-width="26"/>
  <circle cx="250" cy="290" r="15" fill="{c}"/>
  <path d="M372 96 L381 121 L406 130 L381 139 L372 164 L363 139 L338 130 L363 121 Z" fill="{accent}" stroke="{bg}" stroke-width="10" stroke-linejoin="round" paint-order="stroke"/>'''
    if kind == "ampolleta":     # ampolleta dentro de un globo: tus ideas llegan a Quantum
        return f'''
  <path d="M146 112 H366 Q410 112 410 156 V300 Q410 344 366 344 H268 L196 404 V344 H146 Q102 344 102 300 V156 Q102 112 146 112 Z" {S} stroke-width="30"/>
  <path d="M256 158 Q308 158 308 210 Q308 236 288 254 Q278 264 278 280 H234 Q234 264 224 254 Q204 236 204 210 Q204 158 256 158 Z" {S} stroke-width="22"/>
  <path d="M236 304 H276" {S} stroke-width="20"/>
  <path d="M232 222 L244 206 L256 222 L268 206 L280 222" stroke="{accent}" stroke-width="11" stroke-linecap="round" stroke-linejoin="round" fill="none"/>'''
    raise ValueError(kind)

KINDS = [("salvavidas", "#FFA8CB", "#E2416F"), ("pregunta", "#FFA8CB", "#E2416F"), ("ampolleta", "#FFD3A1", "#E07B1F")]
os.makedirs(f"{HERE}/svg", exist_ok=True)
for k, pastel, acc in KINDS:
    a = f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 512 512">\n  <rect width="512" height="512" rx="116" fill="{pastel}"/>{g(k, DARK, acc, pastel)}\n</svg>\n'
    b = f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 512 512">\n  <rect width="512" height="512" rx="116" fill="{NB}"/>\n  <rect x="3" y="3" width="506" height="506" rx="113" fill="none" stroke="#FFFFFF" stroke-opacity="0.08" stroke-width="6"/>{g(k, NF, "#F4A7C9", NB)}\n</svg>\n'
    for v, svg in (("a", a), ("b", b)):
        p = f"{HERE}/svg/ayuda-{k}-{v}.svg"; open(p, "w").write(svg)
        subprocess.run(["rsvg-convert", "-w", "512", "-h", "512", p, "-o", f"{HERE}/ayuda-{k}-{v}.png"], check=True)
F = ImageFont.truetype("/usr/share/fonts/inter/Inter.ttc", 26, index=12)
S = Image.new("RGB", (3 * 320 + 40, 2 * 300 + 90), (22, 20, 30)); d = ImageDraw.Draw(S)
names = ["1 · Salvavidas", "2 · Pregunta y destello", "3 · Ampolleta (ideas)"]
for i, (k, _, _) in enumerate(KINDS):
    d.text((40 + i * 320 + 150, 46), names[i], font=F, fill=(235, 232, 245), anchor="mm")
    for r, v in enumerate("ab"):
        im = Image.open(f"{HERE}/ayuda-{k}-{v}.png").convert("RGBA").resize((200, 200), Image.LANCZOS)
        S.paste(im, (40 + i * 320 + 50, 90 + r * 300 + 40), im)
S.save(f"{HERE}/ayuda-opciones.png"); print("listo")
