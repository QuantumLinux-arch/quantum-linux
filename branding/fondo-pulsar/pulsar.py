"""Fondo «Pulsar» de Quantum 2.0: el eclipse (disco con borde de neón) delante de una línea ondulada, rosado a morado.
  <venv con moderngl>/python pulsar.py [png] [mp4] [preview]  → pulsar.png (3840x2160) y pulsar.mp4 (1920x1080, 12 s en bucle)
Las ondas avanzan por la línea y el borde del círculo respira; el último cuadro empalma con el primero."""
import math, subprocess, sys
from pathlib import Path
import numpy as np
from PIL import Image

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE.parents[1] / "build/rec/mar"))
from gl import Renderer                     # noqa: E402  (moderngl + EGL, sin ventana)

LOOP = 12.0


def params(t):
    return dict(uT=(t / LOOP) % 1.0, uLine=1.0, uRing=1.0, uDisc=1.0, uBg=1.0, uAlpha=1.0)


if __name__ == "__main__":
    what = sys.argv[1:] or ["png", "mp4"]
    if "preview" in what:
        r = Renderer(1920, 1080, str(HERE / "pulsar.frag"))
        Image.fromarray(r.frame(**params(0.0))).save(HERE / "pulsar-preview.png")
        print("pulsar-preview.png")
    if "png" in what:
        r = Renderer(3840, 2160, str(HERE / "pulsar.frag"))
        Image.fromarray(r.frame(**params(0.0))).save(HERE / "pulsar.png", optimize=True)
        print("pulsar.png")
    if "mp4" in what:
        W, H, FPS, SS = 1920, 1080, 30, 2
        r = Renderer(W * SS, H * SS, str(HERE / "pulsar.frag"))
        ff = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS),
                               "-i", "-", "-c:v", "libx264", "-preset", "slow", "-crf", "18", "-pix_fmt", "yuv420p",
                               "-movflags", "+faststart", str(HERE / "pulsar.mp4")], stdin=subprocess.PIPE)
        for f in range(int(LOOP * FPS)):
            img = r.frame(**params(f / FPS)).reshape(H, SS, W, SS, 3).mean((1, 3)).astype(np.uint8)
            ff.stdin.write(np.ascontiguousarray(img).tobytes())
        ff.stdin.close(); ff.wait()
        print("pulsar.mp4")
