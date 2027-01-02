"""Cuadros de la animación de carga (Plymouth) con el logo oficial: el círculo al centro y los 3 electrones dando
vueltas con su estela (una vuelta cada 2,4 s: antes 6 s a 15 cuadros/s, se sentía lento y trabado). 72 cuadros (30 cuadros/s, en bucle), 600x480 con transparencia; el
fondo y las estrellas los pone Plymouth. Cuantizados a 256 colores (libimagequant) para que pesen poco.
  python3 branding/plymouth-carga/make3.py   → frames/carga-00.png … carga-89.png"""
import io, math, subprocess, sys
from pathlib import Path
from PIL import Image, features

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE.parent / "logo-3"))
import svg as logo

W, H, N, SIZE = 600, 480, 72, 400
out = HERE / "frames"
out.mkdir(exist_ok=True)
for old in out.glob("carga-*.png"):
    old.unlink()
lq = features.check("libimagequant")
for f in range(N):
    heads = tuple(h + 2 * math.pi * f / N for h in logo.HEADS)
    png = subprocess.run(["rsvg-convert", "-w", str(SIZE * 2), "-h", str(SIZE * 2)], input=logo.mark(heads).encode(),
                         capture_output=True, check=True).stdout
    im = Image.open(io.BytesIO(png)).convert("RGBA").resize((SIZE, SIZE), Image.LANCZOS)
    frame = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    frame.alpha_composite(im, ((W - SIZE) // 2, (H - SIZE) // 2))
    if lq:
        frame = frame.quantize(256, method=Image.Quantize.LIBIMAGEQUANT, dither=Image.Dither.FLOYDSTEINBERG)
    frame.save(out / f"carga-{f:02d}.png", optimize=True)
print("listo", N, "cuadros", "(libimagequant)" if lq else "(sin cuantizar)")
