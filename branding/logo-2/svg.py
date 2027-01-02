"""SVG del logo nuevo de Quantum (círculo de neón con imperfecciones suaves + un anillo inclinado + dos electrones),
en azul → morado. El brillo de neón se arma con trazos superpuestos (Qt no dibuja filtros de desenfoque).
  python3 svg.py  → quantum-mark.svg (completo) y quantum-atom.svg (sin electrones: el instalador los anima)"""
import math
from pathlib import Path

HERE = Path(__file__).parent
C = 128.0
R = 75.0                                # radio del círculo (300/1024 · 256)
A, B, ROT = 107.5, 27.5, math.radians(-20)
E_ANGLES = (math.radians(60), math.radians(210))


def circle_path():
    pts = []
    for i in range(181):
        t = 2 * math.pi * i / 180
        k = 1 + 0.020 * math.sin(3 * t + 1.0) + 0.012 * math.sin(5 * t + 2.3) + 0.006 * math.sin(8 * t + 0.4)
        pts.append((C + R * k * math.cos(t), C + R * k * math.sin(t)))
    return "M" + " L".join(f"{x:.2f},{y:.2f}" for x, y in pts) + " Z"


def ring_pt(a):
    x, y = A * math.cos(a), B * math.sin(a)
    c, s = math.cos(ROT), math.sin(ROT)
    return C + x * c - y * s, C + x * s + y * c


def ring_path(a0, a1, n=90):
    pts = [ring_pt(a0 + (a1 - a0) * i / n) for i in range(n + 1)]
    return "M" + " L".join(f"{x:.2f},{y:.2f}" for x, y in pts)


def neon(d, width=2.6, extra=""):
    """un trazo de neón: halo ancho y tenue, medio, núcleo de color y centro blanco."""
    return (f'<path d="{d}" fill="none" stroke="url(#qsoft)" stroke-width="{width * 5.2:.1f}" stroke-opacity="0.10" stroke-linecap="round" {extra}/>\n'
            f'  <path d="{d}" fill="none" stroke="url(#qsoft)" stroke-width="{width * 2.6:.1f}" stroke-opacity="0.22" stroke-linecap="round" {extra}/>\n'
            f'  <path d="{d}" fill="none" stroke="url(#q)" stroke-width="{width:.1f}" stroke-linecap="round" {extra}/>\n'
            f'  <path d="{d}" fill="none" stroke="#FFFFFF" stroke-width="{width * 0.32:.2f}" stroke-opacity="0.55" stroke-linecap="round" {extra}/>')


def electron(a):
    x, y = ring_pt(a)
    return (f'<circle cx="{x:.2f}" cy="{y:.2f}" r="9" fill="url(#q)" fill-opacity="0.18"/>\n'
            f'  <circle cx="{x:.2f}" cy="{y:.2f}" r="5" fill="url(#q)" fill-opacity="0.45"/>\n'
            f'  <circle cx="{x:.2f}" cy="{y:.2f}" r="2.8" fill="#FFFFFF"/>')


def build(with_electrons=True):
    defs = """  <defs>
    <linearGradient id="q" x1="0.05" y1="0.2" x2="0.95" y2="0.8">
      <stop offset="0" stop-color="#8FD8FF"/>
      <stop offset="0.35" stop-color="#4F8BFF"/>
      <stop offset="0.68" stop-color="#6A5CFF"/>
      <stop offset="1" stop-color="#A04DFF"/>
    </linearGradient>
    <linearGradient id="qsoft" x1="0.05" y1="0.2" x2="0.95" y2="0.8">
      <stop offset="0" stop-color="#4F8BFF"/>
      <stop offset="1" stop-color="#8A4DFF"/>
    </linearGradient>
    <radialGradient id="inner" cx="0.5" cy="0.5" r="0.5">
      <stop offset="0.82" stop-color="#4F6BFF" stop-opacity="0"/>
      <stop offset="1" stop-color="#4F6BFF" stop-opacity="0.22"/>
    </radialGradient>
  </defs>"""
    circ = circle_path()
    back = ring_path(math.pi, 2 * math.pi)          # la mitad de arriba pasa por detrás del círculo
    front = ring_path(0, math.pi)
    parts = [neon(back, 2.2), f'<path d="{circ}" fill="#060414"/>', f'<path d="{circ}" fill="url(#inner)"/>',
             neon(circ, 2.6), neon(front, 2.2)]
    if with_electrons:
        parts += [electron(a) for a in E_ANGLES]
    body = "\n  ".join(parts)
    return f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 256 256" width="256" height="256">\n{defs}\n  {body}\n</svg>\n'


if __name__ == "__main__":
    (HERE / "quantum-mark.svg").write_text(build(True))
    (HERE / "quantum-atom.svg").write_text(build(False))
    print("listo")
