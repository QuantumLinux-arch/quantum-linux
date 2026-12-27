# Andrómeda (Fase 1)

Apps y juegos de Android en Quantum Linux mediante Waydroid (imagen oficial
LineageOS 20 = Android 13, VANILLA sin Google).

## Qué añade esta fase

- **Paquetes:** `.apk`, `.xapk`, `.apkm`, `.apks` y `.zip` con APKs; OBB de XAPK.
  Los lotes se instalan con `adb install-multiple` y los OBB se copian a
  `/sdcard/Android/obb/<paquete>/`. `android-tools` (adb) es opcional.
- **Parser propio (`apk.py`):** lee `AndroidManifest.xml` binario y
  `resources.arsc` sin `aapt`: paquete, nombre, versión, SDK, permisos, ABIs,
  actividad principal, firma v1/v2/v3 e icono (PNG/WebP/adaptativo).
- **Extracción segura:** sin zip-slip, rutas absolutas, symlinks ni descompresión
  abusiva; base/splits detectados por el atributo `split`; `standalones/` se ignora
  si hay `splits/`; selección de splits ABI según `ro.product.cpu.abilist`.
- **Ficha de app:** icono, paquete, versión, tamaño, formato, ABIs, firma, Android
  mínimo, permisos traducidos, versiones de F-Droid y botón **Buscar en Aurora
  Store** (`market://search?q=...`). Para apps instaladas fuera de Andrómeda se
  completa con `dumpsys package` cuando Waydroid está encendido.
- **Iconos fiables:** `apps()` usa Waydroid → icono extraído del APK → URL resuelta;
  `resolve_icons()` valida imágenes y cachea con TTL (30 días acierto / 6 h fallo),
  reintentando en vez de guardar vacío para siempre. Las rutas locales se codifican
  bien en QML (`#`, `%`, espacios, acentos).
- **Quantum Store:** `WebImageProvider` valida la imagen antes de cachear, escribe
  de forma atómica, caduca a los 14 días y sirve una copia buena si falla la red;
  afecta también a Fotón.

## Probar

```bash
python3 -m unittest discover -s tests/andromeda -v
# con un APK real:
ANDROMEDA_TEST_APK=/ruta/app.apk python3 -m unittest discover -s tests/andromeda -v
```

Las pruebas usan Waydroid/adb simulados en `PATH` y un servidor HTTP local; la
instalación real con Waydroid debe probarse en una máquina Quantum o VM (WSL no
puede ejecutar Waydroid).

## Mandos de juego en APK

`andromeda-gamepad-sync` (instalado en `/usr/lib/quantum-andromeda/`) detecta los
mandos del host por sus capacidades evdev (`BTN_GAMEPAD`/`BTN_SOUTH`,
`BTN_JOYSTICK`/`BTN_TRIGGER`, botones de cara, cruceta o palancas analógicas) y
añade al config LXC de Waydroid una entrada `lxc.mount.entry` por cada
`/dev/input/eventN`. Se ejecuta antes y después de arrancar
`waydroid-container.service` (`ExecStartPre`/`ExecStartPost`), desde una regla udev
al conectar/desconectar un mando y desde `andromeda-setup`.

Además copia mapas de teclas (`.kl`) de Android al overlay de `/system`
(`/var/lib/waydroid/overlay/system/usr/keylayout/`): DualSense (`054c:0ce6`,
`0df2`), DualShock 4/3, Xbox 360/One/Series, Switch Pro/Joy-Con, 8BitDo, Logitech,
Steam Controller, Razer, Hori, PowerA/PDP, Hyperkin, Rock Candy, Gulikit, ASUS,
Lenovo, Thrustmaster y respaldos por fabricante. Si aparece
cualquier otro mando con vendor/product propios, genera automáticamente su
`Vendor_XXXX_Product_YYYY.kl` con el mapa estándar (botones A/B/X/Y, L1/R1,
L2/R2, SELECT/START/MODE, THUMBL/THUMBR, cruceta y ejes X/Y/Z/RX/RY/RZ/HAT).
Android lo ve como un gamepad real (`KEYBOARD | GAMEPAD | JOYSTICK | EXTERNAL`).

Los mandos conectados antes de iniciar la sesión de Android funcionan
directamente. Si conectas uno con Android ya abierto, la sesión actual no lo verá
(el bind-mount se fija al arrancar el contenedor): cierra la sesión de Android y
vuelve a abrir Andrómeda; el mapa de teclas ya quedó instalado en el overlay.

## Por qué Android 13 y no 16/17

Waydroid 1.6.3 (estable, mayo de 2026) mantiene imágenes oficiales Android 13
(LineageOS 20); solo tiene soporte inicial para imágenes Android 16. Las imágenes
Android 15/16/17 son builds comunitarios de WayDroid-ATV, con traducción ARM aún
inestable en 15/16 e incompatibilidades Binder/AIDL en 17 con Waydroid 1.6.3.
`andromeda-setup` instala la capa ARM con `waydroid-extras -a 13 install`
(`libhoudini` en Intel, `libndk` en el resto), atada a Android 13. Android 16/17
podría añadirse más adelante como opción experimental, no como reemplazo.

## Capturas de desarrollo

```bash
ANDROMEDA_DEMO=1 ANDROMEDA_TAB=explore ANDROMEDA_SCREENSHOT=/tmp/andromeda.png \
  ANDROMEDA_DETAILS=com.unciv.app ANDROMEDA_DETAILS_NAME=Unciv python3 -m andromeda
```
