"""Fondo «Onda» de Quantum: una línea ondulada de luz, de celeste a azul, sobre un azul muy oscuro.
  python3 onda.py            → onda.png (3840x2160) y onda.mp4 (1920x1080, 30 fps, 12 s en bucle perfecto)
La línea se dibuja con un campo de distancia (núcleo nítido + resplandor), así queda suave a cualquier tamaño."""
import math, subprocess, sys
from pathlib import Path
import numpy as np
from PIL import Image

HERE = Path(__file__).parent
LOOP = 12.0

# colores a lo largo de la línea (izquierda → derecha)
STOPS = [(0.00, (0x9C, 0xF0, 0xFF)), (0.30, (0x4F, 0xD8, 0xFF)), (0.65, (0x2F, 0x7B, 0xFF)), (1.00, (0x3A, 0x3F, 0xE8))]


def ramp(u):
    u = np.clip(u, 0, 1)
    out = np.zeros(u.shape + (3,), np.float32)
    for (a, ca), (b, cb) in zip(STOPS, STOPS[1:]):
        m = (u >= a) & (u <= b)
        k = ((u[m] - a) / (b - a))[:, None]
        out[m] = (np.array(ca) * (1 - k) + np.array(cb) * k) / 255
    return out


def wave(x, t):
    """Altura de la línea (0–1 de la pantalla) en x ∈ [0,1]; t en segundos (bucle de 12 s)."""
    p = 2 * math.pi * t / LOOP
    return (0.60
            + 0.075 * np.sin(2 * math.pi * 0.85 * x + 0.6 + p)
            + 0.030 * np.sin(2 * math.pi * 1.9 * x + 2.1 - 2 * p)
            + 0.012 * np.sin(2 * math.pi * 3.7 * x + 4.0 + 3 * p))


def render(W, H, t):
    s = W / 1920                                     # escala (grosores en píxeles de 1080p)
    y = np.linspace(0, 1, H, dtype=np.float32)[:, None]
    x = np.linspace(0, 1, W, dtype=np.float32)[None, :]
    # fondo: degradado vertical azul noche con una luz suave detrás de la línea
    top, bot = np.array([0x04, 0x07, 0x16]) / 255, np.array([0x08, 0x12, 0x34]) / 255
    img = top * (1 - y[..., None]) + bot * y[..., None]
    img = np.broadcast_to(img, (H, W, 3)).astype(np.float32).copy()
    halo = np.exp(-(((x - 0.55) / 0.55) ** 2 + ((y - 0.62) / 0.35) ** 2))
    img += halo[..., None] * np.array([0.03, 0.08, 0.20], np.float32)
    # la línea
    xs = x[0]
    yl = wave(xs, t)
    dy = np.gradient(yl, xs) * (H / W)               # pendiente en píxeles, para que el grosor no cambie
    d = np.abs(y - yl[None, :]) * H / np.sqrt(1 + dy[None, :] ** 2)
    col = ramp(xs)[None, :, :]
    core = np.exp(-(d / (1.6 * s)) ** 2)
    glow = np.exp(-(d / (9 * s)) ** 2) * 0.55 + np.exp(-(d / (38 * s)) ** 2) * 0.22
    img += col * (core * 1.25 + glow)[..., None]
    img += core[..., None] * 0.35                    # centro casi blanco
    # brillo tenue debajo de la línea, que se apaga hacia abajo
    below = (y > yl[None, :]) * np.exp(-np.clip(y - yl[None, :], 0, None) * H / (230 * s))
    img += col * (below * 0.09)[..., None]
    # viñeta y un grano muy fino (evita bandas en el degradado)
    vig = 1 - 0.35 * (((x - 0.5) * 1.1) ** 2 + ((y - 0.5) * 1.3) ** 2)
    img *= vig[..., None]
    img += np.random.default_rng(int(t * 1000)).normal(0, 0.6 / 255, img.shape).astype(np.float32)
    return Image.fromarray((np.clip(img, 0, 1) * 255).astype(np.uint8))


if __name__ == "__main__":
    what = sys.argv[1:] or ["png", "mp4"]
    if "png" in what:
        render(3840, 2160, 0.0).save(HERE / "onda.png", optimize=True)
        print("onda.png")
    if "mp4" in what:
        W, H, FPS = 1920, 1080, 30
        # lo que no cambia se calcula una vez; por cuadro solo la franja donde pasa la línea
        y = np.linspace(0, 1, H, dtype=np.float32)[:, None]
        x = np.linspace(0, 1, W, dtype=np.float32)[None, :]
        top, bot = np.array([0x04, 0x07, 0x16]) / 255, np.array([0x08, 0x12, 0x34]) / 255
        base = np.broadcast_to(top * (1 - y[..., None]) + bot * y[..., None], (H, W, 3)).astype(np.float32).copy()
        base += (np.exp(-(((x - 0.55) / 0.55) ** 2 + ((y - 0.62) / 0.35) ** 2)))[..., None] * np.array([0.03, 0.08, 0.20], np.float32)
        vig = (1 - 0.35 * (((x - 0.5) * 1.1) ** 2 + ((y - 0.5) * 1.3) ** 2))[..., None].astype(np.float32)
        grain = np.random.default_rng(1).normal(0, 0.6 / 255, (H, W, 3)).astype(np.float32)
        out0 = base * vig + grain
        xs = x[0]; col = ramp(xs)[None, :, :]
        y0, y1 = int(0.38 * H), H                         # la línea vive entre 0,48 y 0,72 (+ resplandor y brillo de abajo)
        yb = y[y0:y1]

        def frame(t):
            yl = wave(xs, t)
            dy = np.gradient(yl, xs) * (H / W)
            d = np.abs(yb - yl[None, :]) * H / np.sqrt(1 + dy[None, :] ** 2)
            core = np.exp(-(d / 1.6) ** 2)
            glow = np.exp(-(d / 9) ** 2) * 0.55 + np.exp(-(d / 38) ** 2) * 0.22
            add = col * (core * 1.25 + glow)[..., None] + core[..., None] * 0.35
            below = (yb > yl[None, :]) * np.exp(-np.clip(yb - yl[None, :], 0, None) * H / 230)
            add += col * (below * 0.09)[..., None]
            img = out0.copy()
            img[y0:y1] += add * vig[y0:y1]
            return (np.clip(img, 0, 1) * 255).astype(np.uint8).tobytes()
        ff = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS),
                               "-i", "-", "-c:v", "libx264", "-preset", "slow", "-crf", "18", "-pix_fmt", "yuv420p",
                               "-movflags", "+faststart", str(HERE / "onda.mp4")], stdin=subprocess.PIPE)
        for f in range(int(LOOP * FPS)):
            ff.stdin.write(frame(f / FPS))
        ff.stdin.close(); ff.wait()
        print("onda.mp4")
