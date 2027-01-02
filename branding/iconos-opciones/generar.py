"""Opciones de íconos para Quantum Store y el Asistente de IA (5 estilos a juego)."""
import subprocess

SQ = "M128 8C40 8 8 40 8 128s32 120 120 120 120-32 120-120S216 8 128 8z"   # «squircle» suave

STYLES = {
    # nombre: (fondo1, fondo2, color del dibujo, acento, borde/brillo)
    "A-esmeralda":  ("#0F9F86", "#0B6E63", "#FFFFFF", "#B8F5E6", 0.18),
    "B-medianoche": ("#1B2A55", "#0E1630", "#F4C25B", "#FFE7A8", 0.10),
    "C-coral":      ("#FF8A5B", "#F0506E", "#FFFFFF", "#FFE1D6", 0.18),
    "D-grafito":    ("#2E2F36", "#16171B", "#FFFFFF", None,      0.08),
    "E-claro":      ("#FFFFFF", "#E8EEF8", "#2563EB", "#60A5FA", 0.0),
}
ACCENT_D = {"tienda": "#FF9F43", "ia": "#2DD4BF"}

def base(name, c1, c2, stroke):
    border = '<path d="%s" fill="none" stroke="#C9D4E5" stroke-width="2"/>' % SQ if name.startswith("E") else ""
    return f'''<defs>
  <linearGradient id="bg" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{c1}"/><stop offset="1" stop-color="{c2}"/></linearGradient>
  <linearGradient id="hl" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#FFFFFF" stop-opacity="{stroke}"/><stop offset="0.5" stop-color="#FFFFFF" stop-opacity="0"/></linearGradient>
  <filter id="sh" x="-20%" y="-20%" width="140%" height="140%"><feDropShadow dx="0" dy="6" stdDeviation="7" flood-color="#000" flood-opacity="0.22"/></filter>
</defs>
<path d="{SQ}" fill="url(#bg)"/><path d="{SQ}" fill="url(#hl)"/>{border}'''

def tienda(fg, ac):
    # bolsa con asa y una flecha de descarga dentro
    return f'''<g filter="url(#sh)">
  <path d="M92 98v-10a36 36 0 0 1 72 0v10" fill="none" stroke="{fg}" stroke-width="14" stroke-linecap="round"/>
  <path d="M64 96h128l-8 104a16 16 0 0 1-16 15H88a16 16 0 0 1-16-15z" fill="{fg}"/>
</g>
<path d="M128 124v52M106 156l22 22 22-22" fill="none" stroke="{ac}" stroke-width="13" stroke-linecap="round" stroke-linejoin="round"/>'''

def ia(fg, ac):
    # globo de conversación con una estrella de 4 puntas
    return f'''<g filter="url(#sh)">
  <path d="M60 70h136a20 20 0 0 1 20 20v76a20 20 0 0 1-20 20h-68l-36 30v-30H60a20 20 0 0 1-20-20V90a20 20 0 0 1 20-20z" fill="{fg}"/>
</g>
<path d="M128 92c4 22 12 30 34 36-22 6-30 14-34 36-4-22-12-30-34-36 22-6 30-14 34-36z" fill="{ac}"/>
<path d="M174 82c2 8 5 11 13 13-8 2-11 5-13 13-2-8-5-11-13-13 8-2 11-5 13-13z" fill="{ac}" opacity="0.85"/>'''

for name, (c1, c2, fg, ac, hl) in STYLES.items():
    for kind, draw in (("tienda", tienda), ("ia", ia)):
        accent = ac or ACCENT_D[kind]
        if name.startswith("A") or name.startswith("C"):
            accent = c2          # el dibujo en blanco, el detalle del color del fondo
        if name.startswith("B"):
            accent = c2
        svg = f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 256 256">{base(name, c1, c2, hl)}{draw(fg, accent)}</svg>'
        open(f"{name}-{kind}.svg", "w").write(svg)
        subprocess.run(["rsvg-convert", "-w", "220", "-h", "220", f"{name}-{kind}.svg", "-o", f"{name}-{kind}.png"], check=True)
print("ok")
