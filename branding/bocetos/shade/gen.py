# Logo de Shade (IA de Quantum 3.0): dos estrellas de Quantum cruzadas (8 puntas) en grises y negro.
import subprocess
def star(r, cx=300, cy=300, rot=0, k=.12, **a):
    p = (f"M{cx},{cy-r} Q{cx+r*k},{cy-r*k} {cx+r},{cy} Q{cx+r*k},{cy+r*k} {cx},{cy+r} "
         f"Q{cx-r*k},{cy+r*k} {cx-r},{cy} Q{cx-r*k},{cy-r*k} {cx},{cy-r} Z")
    at = " ".join(f'{k_.replace("_","-")}="{v}"' for k_, v in a.items())
    return f'<path d="{p}" transform="rotate({rot} {cx} {cy})" {at}/>'
def svg(body, bg, defs=""):
    r = f'<rect width="600" height="600" fill="{bg}"/>' if bg else ""
    return f'<svg xmlns="http://www.w3.org/2000/svg" width="600" height="600" viewBox="0 0 600 600"><defs>{defs}</defs>{r}{body}</svg>'
def lg(i, a, b, x2=0, y2=1): return f'<linearGradient id="{i}" x1="0" y1="0" x2="{x2}" y2="{y2}"><stop offset="0" stop-color="{a}"/><stop offset="1" stop-color="{b}"/></linearGradient>'
blur = '<filter id="bl" x="-50%" y="-50%" width="200%" height="200%"><feGaussianBlur stdDeviation="14"/></filter>'
D, L = "#0A0A0A", "#F4F4F4"
V = {
 # 1 · Plata: la de adelante plateada con degradado, la de atrás grafito
 "1": ("Plata",
   lambda bg, dark: svg(star(212, rot=45, fill="#3A3A3A" if dark else "#9C9C9C") + star(232, fill="url(#p)"), bg,
                        lg("p", "#FAFAFA", "#A8A8A8") if dark else lg("p", "#2B2B2B", "#000000"))),
 # 2 · Sombra: la de atrás cae como una sombra, corrida y desenfocada
 "2": ("Sombra",
   lambda bg, dark: svg(star(214, cx=318, cy=318, rot=45, fill="#000" if dark else "#7A7A7A", filter="url(#bl)", opacity=".9")
                        + star(212, rot=45, fill="#2E2E2E" if dark else "#BDBDBD") + star(232, fill="#EDEDED" if dark else "#111111"), bg, blur)),
 # 3 · Eclipse: estrella negra con borde de luz sobre una gris
 "3": ("Eclipse",
   lambda bg, dark: svg(star(212, rot=45, fill="#5A5A5A" if dark else "#B5B5B5")
                        + star(232, fill="#050505" if dark else "#FFFFFF", stroke="#D6D6D6" if dark else "#111", stroke_width="7", stroke_linejoin="round"), bg)),
 # 4 · Grafito: dos grises planos con una separación (se lee bien en chico)
 "4": ("Grafito",
   lambda bg, dark: svg(star(212, rot=45, fill="#6B6B6B" if dark else "#8A8A8A")
                        + star(234, fill="none", stroke=bg, stroke_width="18", stroke_linejoin="round")
                        + star(232, fill="#E3E3E3" if dark else "#141414"), bg)),
}
for k, (n, f) in V.items():
    for suf, bg, dark in (("d", D, True), ("l", L, False)):
        open(f"{k}{suf}.svg", "w").write(f(bg, dark))
        subprocess.run(["rsvg-convert", "-w", "600", "-h", "600", f"{k}{suf}.svg", "-o", f"{k}{suf}.png"], check=True)
# versiones sin fondo para la interfaz (oscura y clara) de la opción 1
open("shade-oscuro.svg", "w").write(V["1"][1](None, True).replace('id="p"', 'id="po"').replace("url(#p)", "url(#po)"))
open("shade-claro.svg", "w").write(V["1"][1](None, False).replace('id="p"', 'id="pc"').replace("url(#p)", "url(#pc)"))
