Cuadros del arranque 3.0 (packages/quantum-branding/files/plymouth/quantum/cuadros/c000..c115.png)

1. Cuadros del logo oficial dibujándose: branding/logo-3/logo3.py, svg(heads=h-6+L, lengths=L, circle=1, bg=False),
   91 cuadros de 640 px (f000..f090.png) en una carpeta; inicio.html los lee de ?cuadros=<carpeta>.
2. node plymouth.js <salida>   → 116 cuadros 704x704 (30 por segundo, sin texto: ?ply).
3. Reducir a 528x528 RGB (PIL, LANCZOS, optimize) y guardar como c000..c115.png. Sin paleta: deja grano en el brillo.
El tema (quantum.script) los muestra a escala h/1080 y dibuja aparte el nombre y los puntos de carga.
