"""El logo oficial (3 órbitas que dibujan sus electrones + círculo al estilo Pulsar) como función, para animarlo:
    svg(heads, lengths, circle=1.0, bg=True) → texto SVG (256x256)
heads = ángulo de cada electrón (None = sin electrón); lengths = largo de cada estela en radianes (0 = aún no dibuja)."""
import math, os

_D = os.path.dirname(os.path.abspath(__file__))
_src = open(f"{_D}/opciones9.py").read().split("H3 = ")[0]
_g = {"__file__": f"{_D}/opciones9.py"}
exec(_src, _g)
FLOOR_DEFAULT = 0.34
_g["FLOOR"] = FLOOR_DEFAULT
HEADS = (0.45, 0.6, 2.6)              # posición de los electrones en el logo quieto
LENGTH = 6.0


def svg(heads=HEADS, lengths=(LENGTH,) * 3, circle=1.0, bg=True, hr=7.5, circle_alpha=1.0):
    g = _g
    back = front = ""
    for rot, h, L in zip(g["ROTS"], heads, lengths):
        if h is None or L <= 0.02: continue
        back += g["trail"](rot, h, L, 2.2, 8.5, 0, 1.6)
        front += g["trail"](rot, h, L, 2.2, 8.5, 1, 1.6)
    hb = hf = ""
    for rot, h in zip(g["ROTS"], heads):
        if h is None: continue
        e = g["head"](rot, h, hr)
        if math.sin(h) > 0: hf += e
        else: hb += e
    c = ""
    if circle > 0.001:
        c = (f'<g opacity="{circle_alpha:.3f}" transform="translate(128 128) scale({circle:.4f}) translate(-128 -128)">'
             + g["pulsar_circle"](27, True) + "</g>")
    rect = f'<rect width="256" height="256" fill="{g["BG"]}"/>' if bg else ""
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 256 256" width="256" height="256">{g["DEFS"]}{rect}'
            f'{back}{hb}{c}{front}{hf}</svg>')


if __name__ == "__main__":
    open(f"{_D}/oficial.svg", "w").write(svg())
    print("oficial.svg")
