"""Logo oficial de Quantum (noviembre 2026): 3 órbitas que dibujan sus electrones con su estela + un círculo al
estilo Pulsar (imperfecciones leves, degradado azul) en el centro.

Genera SVG compatibles con QtSvg (sin filtros: los brillos son trazos superpuestos) y con fondo transparente:
  quantum-mark.svg            el logo (fondos oscuros)
  quantum-mark-light.svg      para fondos claros (estelas y electrones más oscuros)
  quantum-mark-symbolic.svg   monocromo blanco, sin estelas (barra, bandejas)
  quantum-atom.svg            solo el círculo y las órbitas tenues (los electrones los anima el shell/Plymouth)
Uso: python3 branding/logo-3/svg.py [--frame ÁNGULO]   (escribe en branding/logo-3/)
"""
import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
C, RX, RY = 128.0, 104.0, 38.0
ROTS = (90, -30, 30)
HEADS = (0.45, 0.6, 2.6)                 # dónde están los electrones en el logo quieto
LENGTH, W0, W1, GAMMA, FLOOR = 6.0, 2.2, 8.5, 1.6, 0.34
TAIL = [(0.0, (177, 77, 255)), (0.5, (106, 92, 255)), (0.82, (79, 216, 255)), (1.0, (235, 252, 255))]   # cola → cabeza
TAIL_LIGHT = [(0.0, (177, 77, 255)), (0.5, (106, 92, 255)), (0.82, (64, 150, 235)), (1.0, (40, 120, 220))]


def lerp_stops(stops, u):
    for (a, ca), (b, cb) in zip(stops, stops[1:]):
        if u <= b:
            k = (u - a) / (b - a)
            return "#%02X%02X%02X" % tuple(int(ca[i] + (cb[i] - ca[i]) * k) for i in range(3))
    return "#%02X%02X%02X" % stops[-1][1]


def pt(rot, a):
    x, y = RX * math.cos(a), RY * math.sin(a)
    c, s = math.cos(math.radians(rot)), math.sin(math.radians(rot))
    return C + x * c - y * s, C + x * s + y * c


def arc(rot, a0, a1, n=90):
    return "M" + " L".join("%.2f,%.2f" % pt(rot, a0 + (a1 - a0) * i / n) for i in range(n + 1))


def mix(hexc, bg, op):
    c = tuple(int(hexc[i:i + 2], 16) for i in (1, 3, 5))
    return "#%02X%02X%02X" % tuple(int(bg[i] + (c[i] - bg[i]) * op) for i in range(3))


def trail(rot, head, half, stops, bg, n=170):
    """Estela de un electrón (cola → cabeza), solo la mitad pedida (0 = atrás, 1 = adelante). Los colores se
    mezclan con el fondo (sólidos, extremos redondos): con transparencia, las uniones dejaban rayitas."""
    out = []
    for i in range(n):
        u0, u1 = i / n, (i + 1.15) / n
        a0, a1 = head - LENGTH * (1 - u0), head - LENGTH * (1 - min(1.0, u1))
        front = math.sin((a0 + a1) / 2) > 0
        if front != (half == 1):
            continue
        u = (u0 + u1) / 2
        w = W0 + (W1 - W0) * u ** GAMMA
        op = FLOOR + (1 - FLOOR) * u ** GAMMA
        if not front:
            op *= 0.72; w *= 0.85
        (x0, y0), (x1, y1) = pt(rot, a0), pt(rot, a1)
        out.append(f'<path d="M{x0:.2f},{y0:.2f} L{x1:.2f},{y1:.2f}" stroke="{mix(lerp_stops(stops, u), bg, op)}" '
                   f'stroke-width="{w:.2f}" stroke-linecap="round"/>')
    return "".join(out)


def faint_orbit(rot, half, op=0.36, w=3.0):
    a0, a1 = (math.pi, 2 * math.pi) if half == 0 else (0, math.pi)
    return (f'<path d="{arc(rot, a0 - 0.01, a1 + 0.01)}" fill="none" stroke="url(#qo)" stroke-width="{w}" '
            f'stroke-opacity="{op * (0.75 if half == 0 else 1):.2f}" stroke-linecap="round"/>')


def circle_d(R=27.0):
    pts = []
    for i in range(181):
        t = 2 * math.pi * i / 180
        k = 1 + 0.024 * math.sin(3 * t + 1.0) + 0.014 * math.sin(5 * t + 2.3) + 0.007 * math.sin(8 * t + 0.4)
        pts.append((C + R * k * math.cos(t), C + R * k * math.sin(t)))
    return "M" + " L".join("%.2f,%.2f" % p for p in pts) + " Z"


def nucleus(mono=False):
    d = circle_d()
    if mono:
        return f'<path d="{d}" fill="none" stroke="#FFFFFF" stroke-width="4.5"/>'
    w = 3.4
    return (f'<path d="{d}" fill="#07051A"/><path d="{d}" fill="url(#inner)"/>'
            f'<path d="{d}" fill="none" stroke="url(#qc)" stroke-width="{w * 4.2:.1f}" stroke-opacity="0.07"/>'
            f'<path d="{d}" fill="none" stroke="url(#qc)" stroke-width="{w * 2.6:.1f}" stroke-opacity="0.14"/>'
            f'<path d="{d}" fill="none" stroke="url(#qc)" stroke-width="{w * 1.6:.1f}" stroke-opacity="0.28"/>'
            f'<path d="{d}" fill="none" stroke="url(#qc)" stroke-width="{w:.1f}"/>'
            f'<path d="{d}" fill="none" stroke="#FFFFFF" stroke-width="{w * 0.3:.2f}" stroke-opacity="0.6"/>')


def electron(rot, a, light=False):
    x, y = pt(rot, a)
    if light:
        return (f'<circle cx="{x:.1f}" cy="{y:.1f}" r="11" fill="#4F8BFF" fill-opacity="0.18"/>'
                f'<circle cx="{x:.1f}" cy="{y:.1f}" r="7.5" fill="#2C6FE0"/>')
    return (f'<circle cx="{x:.1f}" cy="{y:.1f}" r="15" fill="#9FEFFF" fill-opacity="0.06"/>'
            f'<circle cx="{x:.1f}" cy="{y:.1f}" r="11.5" fill="#9FEFFF" fill-opacity="0.12"/>'
            f'<circle cx="{x:.1f}" cy="{y:.1f}" r="9.2" fill="#BFF4FF" fill-opacity="0.3"/>'
            f'<circle cx="{x:.1f}" cy="{y:.1f}" r="7.5" fill="#FFFFFF"/>')


DEFS = """<defs>
  <linearGradient id="qc" x1="0.1" y1="0.1" x2="0.9" y2="0.9"><stop offset="0" stop-color="#8FE6FF"/><stop offset="0.45" stop-color="#4F8BFF"/><stop offset="0.75" stop-color="#6A5CFF"/><stop offset="1" stop-color="#A04DFF"/></linearGradient>
  <linearGradient id="qo" x1="20" y1="20" x2="236" y2="236" gradientUnits="userSpaceOnUse"><stop offset="0" stop-color="#4FD8FF"/><stop offset="0.5" stop-color="#6A5CFF"/><stop offset="1" stop-color="#B14DFF"/></linearGradient>
  <radialGradient id="inner" cx="0.5" cy="0.5" r="0.5"><stop offset="0.7" stop-color="#4F6BFF" stop-opacity="0"/><stop offset="1" stop-color="#4F6BFF" stop-opacity="0.28"/></radialGradient>
</defs>"""


def wrap(body):
    return f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 256 256" width="256" height="256">\n{DEFS}\n{body}\n</svg>\n'


BG_DARK, BG_LIGHT = (11, 6, 20), (244, 242, 250)


def mark(heads=HEADS, light=False):
    stops, bg = (TAIL_LIGHT, BG_LIGHT) if light else (TAIL, BG_DARK)
    back = "".join(trail(r, h, 0, stops, bg) for r, h in zip(ROTS, heads))
    front = "".join(trail(r, h, 1, stops, bg) for r, h in zip(ROTS, heads))
    eb = "".join(electron(r, h, light) for r, h in zip(ROTS, heads) if math.sin(h) <= 0)
    ef = "".join(electron(r, h, light) for r, h in zip(ROTS, heads) if math.sin(h) > 0)
    return wrap(back + eb + nucleus() + front + ef)


def symbolic():
    s = "".join(f'<path d="{arc(r, 0, 2 * math.pi, 120)}" fill="none" stroke="#FFFFFF" stroke-width="7"/>' for r in ROTS)
    s += nucleus(mono=True)
    s += "".join(f'<circle cx="{pt(r, h)[0]:.1f}" cy="{pt(r, h)[1]:.1f}" r="11" fill="#FFFFFF"/>' for r, h in zip(ROTS, HEADS))
    return wrap(s)


def atom():
    back = "".join(faint_orbit(r, 0) for r in ROTS)
    front = "".join(faint_orbit(r, 1) for r in ROTS)
    return wrap(back + nucleus() + front)


if __name__ == "__main__":
    (HERE / "quantum-mark.svg").write_text(mark())
    (HERE / "quantum-mark-light.svg").write_text(mark(light=True))
    (HERE / "quantum-mark-symbolic.svg").write_text(symbolic())
    (HERE / "quantum-atom.svg").write_text(atom())
    print("listo")
