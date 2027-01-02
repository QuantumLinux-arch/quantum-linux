"""Íconos nuevos (2 opciones por app) en el estilo plano de Andrómeda:
  A «Andrómeda»: cuadrado redondeado de color pastel liso + dibujo en líneas gruesas oscuras
  B «Nimbus»:    el mismo dibujo en verde agua sobre el gris verdoso oscuro de Nimbus
python3 make.py → svg/<app>-a.svg, svg/<app>-b.svg, png y comparar.png"""
import os, subprocess
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
OLD = os.path.dirname(HERE)
os.makedirs(f"{HERE}/svg", exist_ok=True)
DARK = "#0E1A16"
NIM_BG, NIM_FG, NIM_SOFT = "#17211F", "#9FE0CC", "#5E7F77"


def glyph(app, c, soft, accent, bgc="#000"):
    """el dibujo de cada app (viewBox 512); c = color de las líneas, soft = color secundario, accent = detalle"""
    S = f'stroke="{c}" stroke-linecap="round" stroke-linejoin="round" fill="none"'
    if app == "centro":       # el logo de Quantum en líneas: núcleo en anillo, tres órbitas como en el oficial y sus electrones
        import math
        dots = ""
        for rot, ang in ((90, 0.5), (-30, 2.6), (30, 4.4)):
            r = math.radians(rot); x, y = 168 * math.cos(ang), 60 * math.sin(ang)
            dots += f'<circle cx="{256 + x * math.cos(r) - y * math.sin(r):.1f}" cy="{256 + x * math.sin(r) + y * math.cos(r):.1f}" r="21" fill="{accent}"/>'
        return f'''
  <ellipse cx="256" cy="256" rx="168" ry="60" {S} stroke-width="16" transform="rotate(90 256 256)"/>
  <ellipse cx="256" cy="256" rx="168" ry="60" {S} stroke-width="16" transform="rotate(-30 256 256)"/>
  <ellipse cx="256" cy="256" rx="168" ry="60" {S} stroke-width="16" transform="rotate(30 256 256)"/>
  <circle cx="256" cy="256" r="46" fill="{bgc}"/>
  <circle cx="256" cy="256" r="34" {S} stroke-width="22"/>
  {dots}'''
    if app == "cronos":       # reloj de arena limpio con una órbita
        return f'''
  <path d="M164 120 H348 M164 392 H348" {S} stroke-width="34"/>
  <path d="M190 124 H322 Q324 196 274 238 Q262 248 262 256 Q262 264 274 274 Q324 316 322 388 H190 Q188 316 238 274 Q250 264 250 256 Q250 248 238 238 Q188 196 190 124 Z" {S} stroke-width="24"/>
  <path d="M214 166 H298 Q290 206 256 230 Q222 206 214 166 Z" fill="{c}"/>
  <path d="M214 368 Q232 330 256 322 Q280 330 298 368 Z" fill="{c}"/>
  <ellipse cx="256" cy="256" rx="206" ry="50" {S} stroke-width="13" transform="rotate(-18 256 256)"/>
  <circle cx="64" cy="312" r="18" fill="{accent}"/>'''
    if app == "ayuda":        # globo de diálogo con un corazón
        return f'''
  <path d="M136 132 H376 Q412 132 412 168 V308 Q412 344 376 344 H252 L178 404 V344 H136 Q100 344 100 308 V168 Q100 132 136 132 Z" {S} stroke-width="32"/>
  <path d="M256 296 C214 266 190 244 190 216 C190 196 206 182 224 182 C240 182 250 192 256 202 C262 192 272 182 288 182 C306 182 322 196 322 216 C322 244 298 266 256 296 Z" fill="{accent}"/>'''
    if app == "drivers":      # chip con un rayo
        pins = "".join(f'<path d="M{x} 92 V128 M{x} 384 V420" {S} stroke-width="22"/>' for x in (196, 256, 316)) + \
               "".join(f'<path d="M92 {y} H128 M384 {y} H420" {S} stroke-width="22"/>' for y in (196, 256, 316))
        return f'''
  <rect x="140" y="140" width="232" height="232" rx="44" {S} stroke-width="32"/>
  {pins}
  <path d="M272 180 L218 266 H262 L240 332 L298 240 H252 Z" fill="{accent}" stroke="{accent}" stroke-width="10" stroke-linejoin="round"/>'''
    if app == "archivos":     # carpeta
        return f'''
  <path d="M104 176 Q104 140 140 140 H214 L250 176 H372 Q408 176 408 212 V350 Q408 386 372 386 H140 Q104 386 104 350 Z" {S} stroke-width="32"/>
  <path d="M104 226 H408" {S} stroke-width="26"/>
  <circle cx="356" cy="316" r="18" fill="{accent}"/>'''
    if app == "migrar":       # cuatro cuadros que pasan con una flecha a la casa nueva
        sq = "".join(f'<rect x="{x}" y="{y}" width="56" height="56" rx="12" fill="{c}"/>' for x in (88, 156) for y in (104, 172))
        return f'''
  {sq}
  <path d="M244 160 C330 150 372 196 376 262" {S} stroke-width="26"/>
  <path d="M340 236 L376 274 L410 234" {S} stroke-width="26"/>
  <path d="M120 300 H392 V384 Q392 408 368 408 H144 Q120 408 120 384 Z" {S} stroke-width="30"/>
  <circle cx="256" cy="354" r="18" fill="{accent}"/>'''
    raise ValueError(app)


APPS = [  # (clave, nombre, color pastel de la opción A, archivo actual)
    ("centro", "Centro Quantum", "#B8A9FF", "01-centro-quantum-e-instalador.png"),
    ("cronos", "Cronos", "#FFC58A", "06-cronos.png"),
    ("ayuda", "Ayuda y sugerencias", "#FFA8CB", "07-ayuda-y-sugerencias.png"),
    ("drivers", "Drivers", "#FFDD6B", "08-drivers.png"),
    ("archivos", "Archivos", "#8ED6FF", "04-archivos.png"),
    ("migrar", "Pasar desde Windows", "#A9C2FF", "09-pasar-desde-windows.png"),
]
ACC_A = {"centro": "#0E1A16", "cronos": "#0E1A16", "ayuda": "#E2416F", "drivers": "#0E1A16", "archivos": "#0E1A16", "migrar": "#0E1A16"}

for key, name, pastel, _ in APPS:
    a = f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 512 512">\n  <rect width="512" height="512" rx="116" fill="{pastel}"/>{glyph(key, DARK, DARK, ACC_A[key], pastel)}\n</svg>\n'
    b = f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 512 512">\n  <rect width="512" height="512" rx="116" fill="{NIM_BG}"/>\n  <rect x="3" y="3" width="506" height="506" rx="113" fill="none" stroke="#FFFFFF" stroke-opacity="0.08" stroke-width="6"/>{glyph(key, NIM_FG, NIM_SOFT, "#F4A7C9" if key == "ayuda" else NIM_FG, NIM_BG)}\n</svg>\n'
    for v, svg in (("a", a), ("b", b)):
        p = f"{HERE}/svg/{key}-{v}.svg"
        open(p, "w").write(svg)
        subprocess.run(["rsvg-convert", "-w", "512", "-h", "512", p, "-o", f"{HERE}/{key}-{v}.png"], check=True)

# hoja para comparar: actual | A | B, sobre fondo oscuro y claro
F = ImageFont.truetype("/usr/share/fonts/inter/Inter.ttc", 26, index=12)
Fs = ImageFont.truetype("/usr/share/fonts/inter/Inter.ttc", 22, index=10)
cw, rh, ic = 300, 300, 180
sheet = Image.new("RGB", (cw * 7 + 40, rh * len(APPS) + 90), (22, 20, 30)); d = ImageDraw.Draw(sheet)
d.rectangle([cw * 4 + 20, 0, sheet.width, sheet.height], fill=(238, 236, 244))
for k, t in enumerate(["Actual", "A · Andrómeda", "B · Nimbus"]):
    d.text((cw * 1 + cw * k + cw / 2, 46), t, font=F, fill=(235, 232, 245), anchor="mm")
    d.text((cw * 4 + 20 + cw * k + cw / 2, 46), t, font=F, fill=(30, 28, 40), anchor="mm")
for r, (key, name, _, old) in enumerate(APPS):
    y = 90 + r * rh
    d.text((cw / 2, y + rh / 2), name, font=Fs, fill=(235, 232, 245), anchor="mm")
    for k, path in enumerate([f"{OLD}/{old}", f"{HERE}/{key}-a.png", f"{HERE}/{key}-b.png"]):
        im = Image.open(path).convert("RGBA").resize((ic, ic), Image.LANCZOS)
        for base_x in (cw * (1 + k), cw * 4 + 20 + cw * k):
            sheet.paste(im, (int(base_x + (cw - ic) / 2), int(y + (rh - ic) / 2)), im)
sheet.save(f"{HERE}/comparar.png")
print("listo")
