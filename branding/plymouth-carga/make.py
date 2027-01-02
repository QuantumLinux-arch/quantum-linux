"""Cuadros de la animación de carga (Plymouth) con el logo nuevo flotando: 90 cuadros (6 s a 15 cuadros/s, en bucle),
600x480 con transparencia. El script del tema los va cambiando; el fondo y las estrellas los pone Plymouth.
  <venv con moderngl>/python make.py   → frames/carga-00.png … carga-89.png"""
from pathlib import Path
import moderngl
import numpy as np
from PIL import Image

HERE = Path(__file__).parent
W, H, SS, N = 600, 480, 2, 90
VS = "#version 330\nin vec2 p; void main(){ gl_Position = vec4(p, 0.0, 1.0); }"
ctx = moderngl.create_standalone_context(backend="egl")
prog = ctx.program(vertex_shader=VS, fragment_shader=(HERE / "carga.frag").read_text())
vao = ctx.vertex_array(prog, [(ctx.buffer(np.array([-1, -1, 1, -1, -1, 1, 1, 1], "f4").tobytes()), "2f", "p")])
fbo = ctx.simple_framebuffer((W * SS, H * SS), components=4, dtype="f4")
out = HERE / "frames"
out.mkdir(exist_ok=True)
for f in range(N):
    fbo.use()
    prog["uRes"].value = (W * SS, H * SS)
    prog["uT"].value = f / N
    prog["uFade"].value = 1.0
    prog["uSprite"].value = 1.0
    prog["uLogical"].value = (W, H)
    vao.render(moderngl.TRIANGLE_STRIP)
    img = np.frombuffer(fbo.read(components=4, dtype="f4"), np.float32).reshape(H * SS, W * SS, 4)[::-1]
    # el shader mide en px de pantalla: con supersampling, el logo sale al doble y se reduce a la mitad
    rgb, a = img[..., :3], img[..., 3:4]
    pre = (rgb * a).reshape(H, SS, W, SS, 3).mean((1, 3))           # promediar con alfa premultiplicado
    al = a.reshape(H, SS, W, SS, 1).mean((1, 3))
    col = np.where(al > 1e-4, pre / np.maximum(al, 1e-4), 0)
    rgba = np.concatenate([col, al], -1)
    Image.fromarray((np.clip(rgba, 0, 1) * 255).astype(np.uint8), "RGBA").save(out / f"carga-{f:02d}.png", optimize=True)
print("listo", N, "cuadros")
