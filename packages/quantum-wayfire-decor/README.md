# quantum-wayfire-decor

Decoración de ventanas de Quantum Linux para Wayfire 0.11 (copia personalizada del
plugin `decoration`, MIT). Mantiene los botones estilo Windows, el título con margen
y añade un **agarre invisible para redimensionar**:

- `resize_grab_node_t` (en `src/deco-subsurface.cpp`) es un nodo de entrada colocado
  delante del contenido de cada ventana decorada. Detecta el puntero en una franja de
  `resize_edge` píxeles (8 por defecto) en bordes y esquinas y llama a
  `default_wm->resize_request` con los `WLR_EDGE_*` correspondientes.
- Funciona en ventanas Wayland, XWayland y en las ventanas de Waydroid/APK en modo
  multi-ventana, sin agrandar el borde visible.
- En la barra de título solo se agarra el borde superior y las esquinas (los botones
  de ventana siguen recibiendo sus clics). Se desactiva en maximizada, mosaico y
  pantalla completa.
- Opción de Wayfire: `[quantum-decor] resize_edge = 8` (1–24).
- Las coordenadas de entrada se reciben en el sistema del nodo padre (sin
  transformación propia): se resta `get_offset()` para calcular los bordes, pero se
  devuelve la coordenada original y se resta el offset en `handle_pointer_enter`/
  `motion`. Así el arrastre de esquina cambia ancho y alto, y el borde inferior
  responde. Verificado con ratón virtual en la VM tras reiniciar SDDM (una sesión
  nueva es necesaria porque `reload-plugins` no descarga el `.so` ya cargado):
  `520x340 -> 615x410` por esquina y `615x410 -> 615x469` por borde inferior en una
  ventana X11. No se repitió la prueba con una APK de Waydroid en esta pasada.

PKGBUILD local en `packages/quantum-wayfire-decor` (compila con `g++` contra los
headers de Wayfire/wlroots instalados; no necesita `wlroots-full` ni Vulkan).
