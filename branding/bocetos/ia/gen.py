# Bocetos del logo de la IA de Quantum: dos estrellas de Quantum (4 puntas) cruzadas = 8 puntas.
import subprocess, os
CEL, CEL2, ORO, ORO2, ORO3 = "#A9DCF7", "#D4EEFC", "#E9C477", "#F6DFA6", "#C9973C"
def star(r, cx=300, cy=300, rot=0, k=.12, **a):
    p = (f"M{cx},{cy-r} Q{cx+r*k},{cy-r*k} {cx+r},{cy} Q{cx+r*k},{cy+r*k} {cx},{cy+r} "
         f"Q{cx-r*k},{cy+r*k} {cx-r},{cy} Q{cx-r*k},{cy-r*k} {cx},{cy-r} Z")
    at = " ".join(f'{k_.replace("_","-")}="{v}"' for k_, v in a.items())
    return f'<path d="{p}" transform="rotate({rot} {cx} {cy})" {at}/>'
def svg(body, bg="#0B0F1A", defs=""):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="600" height="600" viewBox="0 0 600 600">'
            f'<defs>{defs}</defs><rect width="600" height="600" fill="{bg}"/>{body}</svg>')
G = lambda id_, a, b, x1=0, y1=0, x2=1, y2=1: f'<linearGradient id="{id_}" x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}"><stop offset="0" stop-color="{a}"/><stop offset="1" stop-color="{b}"/></linearGradient>'
glow = '<filter id="gl" x="-50%" y="-50%" width="200%" height="200%"><feGaussianBlur stdDeviation="18"/></filter>'
O = {}
# A · Doble: la dorada atrás (girada), la celeste adelante
O["A"] = ("Doble", svg(star(210, rot=45, fill=ORO) + star(230, fill=CEL)))
# B · Brújula: celeste grande atrás, dorada más chica adelante (rosa de los vientos)
O["B"] = ("Brújula", svg(star(235, fill=CEL) + star(150, rot=45, fill=ORO)))
# C · Amanecer: cada estrella con degradado celeste → dorado, en sentidos opuestos
O["C"] = ("Amanecer", svg(star(212, rot=45, fill="url(#g2)") + star(235, fill="url(#g1)"),
          defs=G("g1", CEL2, CEL) + G("g2", ORO2, ORO3, 1, 0, 0, 1)))
# D · Brillo: con halo suave y centro luminoso
O["D"] = ("Brillo", svg(star(230, fill=CEL, filter="url(#gl)", opacity=".55") + star(208, rot=45, fill=ORO)
          + star(230, fill=CEL) + '<circle cx="300" cy="300" r="34" fill="#FFFFFF" opacity=".9" filter="url(#gl)"/>'
          + '<circle cx="300" cy="300" r="14" fill="#FFF8E6"/>', defs=glow))
# E · Charla: la estrella dentro de un globo de chat dorado (el guiño a los chats)
O["E"] = ("Charla", svg('<path d="M150,110 H450 a70,70 0 0 1 70,70 V380 a70,70 0 0 1 -70,70 H280 L190,520 L205,450 H150 a70,70 0 0 1 -70,-70 V180 a70,70 0 0 1 70,-70 Z" fill="none" stroke="#E9C477" stroke-width="22" stroke-linejoin="round"/>'
          + star(105, cy=280, rot=45, fill=ORO) + star(130, cy=280, fill=CEL)))
# F · Trenza: solo contornos, una pasa por encima y por debajo de la otra
cut = star(230, fill="none", stroke="#0B0F1A", stroke_width="38", stroke_linejoin="round")
O["F"] = ("Trenza", svg(star(210, rot=45, fill="none", stroke=ORO, stroke_width="22", stroke_linejoin="round") + cut
          + star(230, fill="none", stroke=CEL, stroke_width="22", stroke_linejoin="round")
          + f'<clipPath id="cp"><rect x="300" y="0" width="300" height="300"/><rect x="0" y="300" width="300" height="300"/></clipPath>'
          + f'<g clip-path="url(#cp)">' + star(210, rot=45, fill="none", stroke="#0B0F1A", stroke_width="38", stroke_linejoin="round")
          + star(210, rot=45, fill="none", stroke=ORO, stroke_width="22", stroke_linejoin="round") + '</g>'))
# G · Ícono de app: cuadrado redondeado celeste → dorado con la estrella blanca y crema
O["G"] = ("Ícono", svg('<rect x="70" y="70" width="460" height="460" rx="110" fill="url(#g3)"/>'
          + star(130, rot=45, fill="#FFF3D6") + star(165, fill="#FFFFFF"), bg="#0B0F1A", defs=G("g3", "#BFE6FB", "#EBC67E")))
# H · Clara: sobre fondo claro, con una separación oscura entre las dos estrellas
O["H"] = ("Sobre claro", svg(star(190, rot=45, fill=ORO3) + star(232, fill="none", stroke="#F7F3EA", stroke_width="16")
          + star(230, fill="#7FC6EE"), bg="#F7F3EA"))
for k, (n, s) in O.items():
    open(f"{k}.svg", "w").write(s)
    subprocess.run(["rsvg-convert", "-w", "600", "-h", "600", f"{k}.svg", "-o", f"{k}.png"], check=True)
