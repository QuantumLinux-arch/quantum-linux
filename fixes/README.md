# Sistema de corrección por fases — Quantum Linux 2.7

Pipeline reproducible para convertir los hallazgos confirmados en los paquetes
oficiales 2.7 en **parches aplicados, paquetes `.pkg.tar.zst` compilados y
verificados dentro de la VM real** (QEMU/KVM + ISO oficial).

La fuente de los paquetes oficiales es `repo-real/` (paquetes reales extraídos de
los assets del release, junto a la bitácora). El repo local de GitHub está
desactualizado; por eso los parches se aplican sobre los paquetes oficiales y no
solo sobre las fuentes antiguas del repo.

## Datos externos necesarios (no están en este repo)

El pipeline no es autónomo: `repo-real/` (paquetes oficiales 2.7 extraídos, con sus
`.PKGINFO`/`.MTREE`) y la carpeta de salida `fixes-out/` viven **fuera** del
repositorio. Por defecto se buscan en la carpeta hermana `../Quantum Linux - Log/`
del repo (`repo-real/` y `fixes-out/`).

Antes de ejecutar `baseline`, `patch` o `build`:

- Copia `repo-real/` en esa carpeta hermana, o define
  `QUANTUM_BASE_DIR=/ruta/a/repo-real`.
- Opcionalmente define `QUANTUM_FIX_OUT=/ruta/salida` (o
  `QUANTUM_LOG_DIR=/ruta/a/quantum-log`).
- Comprueba con `python3 fixes/run_phases.py status`: la línea «Paquetes base»
  muestra la ruta y avisa si falta.

Si `repo-real/` no existe, esas fases fallan de inmediato con un mensaje que
indica las variables a definir, sin ejecutar nada a medias.

## Fases

| Fase | ID | Qué hace | Comprobación de salida |
|---|---|---|---|
| 0 | `baseline` | Ejecuta `tests/verify_fixes.py --mode baseline` sobre los paquetes oficiales | Cada fallo **se reproduce** (12/12 pruebas baseline OK; los paquetes locales solo se prueban en fixed) |
| 1 | `patch` | Copia cada paquete a un árbol de trabajo, aplica `patches/<pkg>.patch`, restaura permisos desde `.MTREE` y elimina `.pyc` obsoletos; prepara Andrómeda y quantum-decor locales | `patch -p1` rc=0, sintaxis Python/shell/QML válida |
| 2 | `build` | Genera PKGBUILDs equivalentes desde `.PKGINFO` (mismos metadatos y `pkgrel` +1) y compila con `makepkg` como `builder` | 9 paquetes `.pkg.tar.zst` + `SHA256SUMS` |
| 3 | `verify` | Extrae los paquetes compilados y ejecuta `tests/verify_fixes.py --mode fixed` | 14/14 pruebas fixed OK |
| 4 | `vm` | Arranca la VM real con el ISO oficial 2.7, instala los 9 paquetes con `pacman -U`, ejecuta la batería dentro y captura evidencias | 34 PASS / 0 FAIL / 11 INFO dentro de la VM (incluye 5/5 de interacción real con ratón virtual) |

Cada fase deja su estado en `fixes-out/state.json`; si una fase falla, el
pipeline se detiene y no ejecuta las siguientes.

## Uso (dentro de WSL Arch, como root)

```bash
cd ruta/a/quantum-linux
python3 fixes/run_phases.py all          # pipeline completo (fases 0 a 4)
python3 fixes/run_phases.py status       # estado, paquetes y hashes
python3 fixes/run_phases.py baseline     # una fase suelta (exige las previas OK)
python3 fixes/run_phases.py patch
python3 fixes/run_phases.py build
python3 fixes/run_phases.py verify
python3 fixes/run_phases.py vm
```

Requisitos: WSL Arch con `builder`, `makepkg`, `patch`, `zstd`, `bsdtar`,
`runuser`, `python3` y PyQt6 para las pruebas de Store; para la fase `vm`:
`/root/vm` con el ISO oficial, kernel/initramfs extraídos, clave SSH, unidad
`quantum-vm.service`, servidor HTTP `vm_share_server.py` y KVM.

Variables de entorno: `QUANTUM_LOG_DIR` (por defecto la carpeta hermana
`../Quantum Linux - Log` del repo), `QUANTUM_BASE_DIR` (por defecto
`<QUANTUM_LOG_DIR>/repo-real`), `QUANTUM_FIX_OUT` (por defecto
`<QUANTUM_LOG_DIR>/fixes-out`), `QUANTUM_FIX_WORK` (`/home/builder/qfix`) y
`QUANTUM_BUILDER`.

## Paquetes y parches

| Paquete | Base oficial | Paquete corregido | Parche | Pruebas |
|---|---|---|---|---|
| `quantum-store` | 1.0.0-16 | **1.0.0-17** | `patches/quantum-store.patch` | `store_launch`, `store_http_json` |
| `quantum-desktop` (`quantum-cursors`) | 1.0.0-59 | **1.0.0-60** | `patches/quantum-desktop.patch` | `cursors_zipbomb` |
| `quantum-shell` | 1.0.0-108 | **1.0.0-110** | `patches/quantum-shell.patch` | `about_info`, `macdock_ids`, `ai_byok`, `shell_lazy` |
| `quantum-files` | 1.0.0-14 | **1.0.0-15** | `patches/quantum-files.patch` | `files_tabs_resize` |
| `quantum-installer` | 1.0.0-6 | **1.0.0-7** | `patches/quantum-installer.patch` | `installer_engine` |
| `quantum-secureboot` | 1.0.0-1 | **1.0.0-2** | `patches/quantum-secureboot.patch` | `secureboot_log` |
| `quantum-foton` | 1.0.0-12 | **1.0.0-13** | `patches/quantum-foton.patch` | `foton_library` |
| `quantum-andromeda` (local) | 1.0.0-1 | **1.0.0-5** | `packages/quantum-andromeda` | `andromeda_gamepads` |
| `quantum-wayfire-decor` (local) | 0.11.0-5 | **0.11.0-6** | `packages/quantum-wayfire-decor` | `decor_resize_grab` |

### Qué corrige cada uno

- **Store 17**: `launch` deja de usar `sh -c`; valida el nombre de paquete
  Arch/AUR, busca el `.desktop` con `pacman -Qlq -- id` y lo abre con
  `gtk-launch` (lista de argumentos); valida ids de Flathub. `http_json` limita
  respuestas/caché a 4 MiB, tolera caché corrupta y escribe de forma atómica.
  El ayudante de Quarki (`quarki.py`) también usa `pacman -Qlq --` y rechaza ids
  que empiezan por `-`; los parsers de Flathub/AUR ignoran entradas malformadas
  en vez de reventar (`_safe_int`/`_safe_float`).
- **Desktop 60**: `quantum-cursors` limita archivo comprimido (64 MiB), total
  descomprimido (128 MiB), archivo individual (64 MiB) y 5000 entradas; extrae
  ZIP por flujo con validación de rutas y sin symlinks; controla tamaños en tar
  y carpetas; los temas legítimos pequeños siguen funcionando. Un Xcursor
  truncado ya no tumba la vista previa (`list` valida dimensiones y píxeles).
  `quantum-theme` sanea lo que interpola en `wayfire.ini` (layout/variante/
  opciones de teclado con patrones xkb, acento `#RRGGBB`, nombre de monitor),
  para que un ajuste no pueda inyectar secciones como `[autostart]`.
- **Shell 110**: conserva los arreglos de `about-info.sh` y `MacDock.qml` de la 109 y
  añade:
  - **Quarki BYOK**: `/usr/bin/quantum-ai` (solo Python estándar) habla con OpenAI,
    Claude/Anthropic, Google Gemini, Groq, OpenRouter y cualquier endpoint
    compatible OpenAI. Las claves se guardan en el llavero (`secret-tool`) o en
    `~/.config/quantum/byok/<proveedor>.key` con permisos 0600; nunca pasan por
    `settings.json` ni por la línea de comandos.
  - **System Prompt** editable y **herramientas** (function calling) para abrir
    apps, proponer instalar/desinstalar (siempre con tarjeta de confirmación),
    buscar en internet, volumen, brillo, modo oscuro/juego, bloqueo, captura y
    ajustes. Quarki.qml ejecuta las herramientas y devuelve el resultado al modelo
    (hasta 3 vueltas).
  - **LFM2.5-230M** como nivel local «Ultraligero (230M)» (`hf.co/LiquidAI/LFM2.5-230M-GGUF:Q4_K_M`,
    ~150 MB, 10 idiomas incluido español, tool calling; licencia LFM 1.0). Probado
    de verdad en WSL con llama.cpp y Ollama 0.40.26 (2069 t/s pp64 y 237 t/s tg32 con
    8 hilos; tool calling real con `localToolPrompt`/`localToolExamples` y temperatura
    0,15). Límite observado: en una orden compuesta («abre Firefox y sube el volumen»)
    omitió `volume_up` y afirmó haber subido el volumen. No va dentro del ISO.
  - **Búsqueda web real**: `quantum-ai web` combina Wikipedia en español, Bing RSS y
    Google News RSS (limpia relleno, añade `when:1d` en actualidad y ordena por fecha;
    DuckDuckGo HTML se descarta porque devuelve *challenge* 202). Quarki ejecuta
    `search_web` de forma asíncrona con cola y `Ai.provideToolResult`, y añade
    `open_web`. La salida real en WSL está en `investigacion/quantum-ai-web-real.out`.
    El RSS se parsea sin DTD/entidades (nada de expansión tipo billion laughs).
  - **Endurecimiento de estilos/BYOK**: importar un estilo compartido ya no puede
    cambiar la sección `ai`: `Settings.applyStyle()` recorta a las secciones
    visuales y claves de fábrica, y la `baseUrl` personalizada solo vale para el
    proveedor «custom» (la clave de un proveedor con API jamás se envía a una
    dirección venida de un ajuste importado). Verificado con servidor de captura.
    Las redirecciones HTTP a otro origen se rechazan (`_SameOriginRedirectHandler`):
    antes un `301/302` reenviaba `Authorization` al host destino (probado con
    `poc_net_xml.py`); la búsqueda web tampoco salta a otro host.
  - **Carga perezosa**: Launcher, ControlCenter, Dashboard, WallpaperPicker,
    SessionMenu, Island/Popups/Osd y CursorTrail se montan solo cuando se usan;
    Updates vigila el archivo de reinicio con `FileView` (sin `cat` cada 15 s).
- **Archivos 15**: pestañas reordenables arrastrando (con desplazamiento animado e
  indicador de caída, conservando la pestaña activa), atajos `Ctrl+Shift+RePág/AvPág`,
  y agarres de redimensionado de 8 px en bordes y 16 px en esquinas con
  `startSystemResize` (desactivados en maximizada/pantalla completa). Se corrigió el
  clic/arrastre de pestañas: dentro de los manejadores flecha `onPressed: e =>` /
  `onPositionChanged: e =>` se usaba `mouse.x` (inexistente) en lugar de `e.x`, lo que
  lanzaba `ReferenceError` y dejaba `dragIndex` sin fijar. Verificado con ratón virtual
  real en la VM: clic entre pestañas, arrastre para reordenar y resize por esquina y
  borde izquierdo (5/5).
- **Installer 7**: valida `locale`, `timezone` (solo rutas IANA reales),
  `hostname` (etiquetas RFC), `keyboard.layout/variant` (solo `[A-Za-z0-9_.-]`,
  para que `00-keyboard.conf` no admita secciones Xorg inyectadas) y sanea el
  nombre real de `useradd`; `mok-password` queda en modo 0600. En `extras()` no
  sigue symlinks del pendrive QUANTUMDATA (solo archivos regulares dentro de la
  carpeta exportada; antes copiaba como root un `MOK.key`/`/etc/shadow` enlazado y
  lo hacía propiedad del usuario), limpia `\t\r\n` en nombres de `pending-apps`/
  `pending-games` (también en el módulo Calamares local) e instala Ollama con
  `pacman -Syu` (sin actualización parcial).
- **Secureboot 2**: el registro MOK ya no imprime la contraseña en el log;
  `mokutil --import` sigue recibiendo la clave por stdin.
- **Fotón 13**: `cover_lookup` y `catalog` limitan JSON local a 4 MiB y red a
  2 MiB, validan tipos/claves y escriben la caché de portadas de forma atómica.
  Los parsers de bibliotecas aguantan `.acf`/Heroic/`games.json` malformados sin
  tumbar la lista; la descarga de Proton-GE valida el tag como versión (nunca
  como ruta) y topa descarga (1 GiB) y extracción (4 GiB) antes de descomprimir.
- **Andrómeda 1.0.0-5**: paquete local Fase 1 (parser APK/ARSC/AXML, caché de
  metadatos/iconos TTL, instalación `.apk/.xapk/.apkm/.apks`, ficha de app).
  `android-tools` pasa a `optdepends` (solo necesario para lotes con adb/OBB).
  En la VM resolvió 11 iconos reales desde F-Droid y los cacheó. Amplía el puente
  de mandos: detección por `BTN_GAMEPAD`, `BTN_JOYSTICK`, botones de cara, cruceta
  o palancas; monta todos los `/dev/input/eventN`; instala `.kl` de Android en
  `/var/lib/waydroid/overlay/system/usr/keylayout/` para DualSense, DualShock,
  Xbox, Switch, 8BitDo, Logitech, Steam, Razer, Hori, PowerA/PDP, Hyperkin,
  Rock Candy, Thrustmaster y genera `Vendor_XXXX_Product_YYYY.kl` para cualquier
  mando desconocido. Se ejecuta en `ExecStartPre`/`ExecStartPost` de
  `waydroid-container.service`, en udev y en `andromeda-setup`. El mando debe estar
  conectado antes de iniciar la sesión de Android; si se conecta con Android ya
  abierto, hay que reiniciar la sesión.
- **quantum-wayfire-decor 0.11.0-6**: plugin local compilado en WSL. Añade un nodo
  de entrada delante del contenido con zonas invisibles de `resize_edge` (8 px)
  en bordes y esquinas; funciona en ventanas Wayland, XWayland y apps de
  Waydroid/APK en multi-ventana, sin engordar el borde visible y sin quitar clics
  a los botones. Se desactiva en maximizada/mosaico/pantalla completa. Compila con
  `wlr/util/edges.h` y `wlr/xcursor.h` (sin `wlroots-full`/Vulkan). Se corrigió el
  cálculo de coordenadas locales del nodo (offset restado en `handle_pointer_enter`/
  `motion` en vez de dos veces en `find_input_node`) y se probó el arrastre real en
  una ventana X11 de la VM: esquina `520x340 -> 615x410` y borde inferior
  `615x410 -> 615x469`. Como `reload-plugins` no descarga el `.so` ya cargado, la
  prueba reinicia SDDM para estrenar sesión con el plugin nuevo. Las APK de Waydroid
  no se volvieron a probar con este paquete (no se descargaron imágenes Android).

`fixes-out/pkgs/` contiene los 9 paquetes corregidos (7 overlays + Andrómeda y
decoración locales). `fixes-out/pkgs-local/` contiene además los paquetes del repo local con los
mismos endurecimientos donde aplica (`quantum-foton 1.0.0-9` con ofertas y
`quantum-installer 1.0.0-5`), compilados para el repo local.

## Pruebas

`tests/verify_fixes.py` se ejecuta en dos modos:

- `--mode baseline --base-dir <repo-real>`: espera que los fallos **existan**.
- `--mode fixed --root <árbol_extraído|/>`: espera que estén **corregidos**.
  En la VM se ejecuta con `--root /` sobre el sistema real instalado.

Pruebas incluidas: inyección de shell y tope/caché de `http_json` (Store), zip
bomb y tema legítimo (cursores), inyección en `wayfire.ini` vía teclado/acento
(`quantum-theme`) y vista previa con Xcursor truncado, `about-info.sh` y IDs de
`MacDock.qml` (Qt6 `qmllint` si está), `ai_byok` (helper `quantum-ai` contra servidor HTTP
simulado: claves 0600, tool calls en OpenAI/Anthropic/Gemini, segunda vuelta con
resultado de herramienta, borrado y error sin clave; además `web` con
`web_noticias_frescas_ordenadas`, `web_wiki_y_bing`, `web_consulta_vacia` y
`web_rss_dtd_rechazado`; y presencia de QML BYOK), `byok_baseurl_no_redirige_clave`
(la URL de un ajuste no puede desviar la clave), `byok_redireccion_no_filtra` (un
301/302 a otro host no reenvía `Authorization`), `quarki_launch_pacman_guion`,
`shell_lazy` (carga perezosa y `Updates` con `FileView`),
`files_tabs_resize` (reordenar pestañas, `e.x` en los manejadores flecha, agarres
de 8/16 px y `qmllint`), `ui_polish` (bloques de IU: reloj único y cabeceras sin
título repetido, Archivos compacto, accesibilidad/foco en los componentes,
esqueletos y reintento en Store, rejillas responsivas en Fotón/Andrómeda, tokens
comunes y microcopy, iconos de Andrómeda con respaldo en el APK y barra de título
forzada en las ventanas de Waydroid; además `qmllint` de todos los QML de IU), `installer_engine` (locale/timezone/hostname, teclado sin
inyección Xorg, `extras()` sin symlink root ni newline en `pending-apps`),
`secureboot_log`, `foton_library`
(catálogo y caché topados, bibliotecas malformadas que no tumban la lista, y
topes de Proton-GE), `andromeda_gamepads` (detección simulada DualSense/genérico,
generación de `.kl`, config LXC y limpieza) y `decor_resize_grab` (símbolos y
metadatos del plugin). Cada prueba se aísla en un subproceso para no mezclar imports.

Ronda de explotación (Bitácora §23): los PoCs ejecutables de cada hallazgo están en
`investigacion/security-23/` (`poc_theme.py`, `poc_archives.py`, `poc_parsers.py`,
`poc_style_ai.py`, `poc_net_xml.py`, `poc_installer.py` y salidas `*_fix.out` tras
corregir). En esa ronda también se corrigieron en el repo local `quantum-migrate`
(copia confinada a la carpeta exportada y sin seguir enlaces) y `quantum-ayuda`
(saneador de registros con IPv6, nombre real y tokens de URL), que no pasan por las
fases pero comparten código con los paquetes de arriba. La segunda pasada (§24) añadió
la redirección segura de BYOK y el endurecimiento del instalador root (Xorg, symlinks
root-only y `pending-apps`); sus PoCs están en `poc_net_xml.py` y `poc_installer.py`.

La fase 4 ejecuta además, dentro de la VM: verificación SHA256, `pacman -U`,
versiones instaladas, `pacman -Qkk` sin archivos alterados, `verify_fixes.py
--mode fixed --root /` (14/14), `about-info.sh` real con `osname=Quantum` y
`home=https://quantumlinux-arch.github.io/`, Andrómeda en Wayland (captura y
11 iconos reales), arranque de Store, Fotón y Archivos sin errores QML,
capturas automáticas del escritorio con cada app (Archivos, Store, Fotón,
Andrómeda y escritorio limpio), mandos virtuales
(DualSense `054c:0ce6`, Switch Pro `057e:2009`, genérico `1234:5678`) con
sincronización y limpieza, carga de `quantum-decor` en Wayfire anidado,
arranque limpio de Quantum Shell con `qs-new.log`, A/B de RSS del shell
(QML base 108 vs nuevo 110, mismo reinicio y entorno), apertura/cierre de los
paneles perezosos por IPC y, tras reiniciar SDDM para cargar el plugin
`quantum-decor` recién instalado, `vm_interact_test.py` con ratón virtual
`uinput` (pestañas de Archivos, resize por esquina/borde izquierdo y resize de
una ventana X11 con decoración del servidor). Resultado de la última pasada:
**34 PASS, 0 FAIL, 11 INFO**; interacción real **5/5**.

Auditoría estática de hardware (fuera de las fases, no prueba física):
`python3 fixes/tests/hardware_coverage.py --root /root/iso-rootfs --kernel
7.3.8-zen1-1-zen --out ... --json ...` simula los IDs de `hwdata` contra los
alias de módulos del ISO; el informe está en
`investigacion/hardware-coverage-2.7.txt` (cobertura exacta PCI 29,5 %, USB
16,7 % → 33,9 % con respaldo de fabricante; 0 dependencias faltantes; 436
firmware faltantes de 2554 referenciados).

## Salida y evidencias

Por defecto en `../Quantum Linux - Log/fixes-out/` (carpeta hermana del repo; cámbiala con `QUANTUM_LOG_DIR`):

- `pkgs/` — 9 paquetes corregidos + `SHA256SUMS`
- `pkgs-local/` — paquetes del repo local sincronizados (`foton-9`, `installer-5`)
- `logs/` — log por fase y por paquete
- `baseline.json`, `verify-local.json`, `vm-results.json`, `state.json`
- `evidencias/verify-vm.out`, `evidencias/andromeda-fixed.png`,
  `evidencias/desktop-fixed.png`, `evidencias/files-fixed.png`,
  `evidencias/store-fixed.png`, `evidencias/foton-fixed.png`,
  `evidencias/andromeda-desktop-fixed.png`, `evidencias/qs-new.log`,
  `evidencias/metrics-vm.txt`, `evidencias/wayfire-nested.log`
- copias finales en `investigacion/`: `vm-110-fase4-final.txt`,
  `vm-110-interaccion-resumen.txt`, `vm-110-desktop-final.png`,
  `ui-25-escritorio.png`, `ui-25-archivos.png`, `ui-25-store.png`,
  `ui-25-foton.png`, `ui-25-andromeda.png`, `hardware-coverage-2.7.txt`
  (+ `.json`) y `quantum-ai-web-real.out`

## Notas de implementación

- Los paquetes extraídos viven en `/mnt/c` (drvfs): allí todos los permisos se
  ven como 777. Antes de compilar se restauran los modos exactos desde el
  `.MTREE` oficial (`apply_mtree_modes`); sin esto los paquetes tendrían
  directorios/archivos world-writable y `pacman -Qkk` marcaría permisos.
- Los `.pyc` de los módulos parcheados se eliminan del paquete para obligar a
  Python a usar el código nuevo.
- La VM arranca con `init=/bin/bash`; el bootstrap escribe la clave SSH y
  ejecuta systemd en PID 1. La consola serie se cierra tras el arranque: si se
  queda conectada sin leer, systemd se bloquea escribiendo en `ttyS0`.
- Al terminar, la fase `vm` apaga la VM (`quantum-vm.service`), por lo que la instalación
  de prueba es efímera y el ISO queda intacto.
- Los avisos `TypeError: Cannot read property ... of null` de QML al final del
  modo captura de Andrómeda son de `app.quit()` con bindings vivos; no son
  errores de la app en uso.
