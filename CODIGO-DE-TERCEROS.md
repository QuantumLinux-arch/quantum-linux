# Código y recursos de terceros

Este archivo reúne las partes de este repositorio que vienen de otros proyectos o que coinciden con ellos: de dónde son, qué licencia tienen y en qué archivos están.

- **Revisado:** commit `a1019b0967` de esta rama, el 1 de enero de 2027.
- **Cómo:** se comparó línea por línea con el código público de cada proyecto, sin contar espacios ni líneas muy cortas. Los números de línea son de ese commit.
- **Después de la revisión:** se quitaron el fondo `beako.jpg`, los logos de ejemplo, las portadas de juegos y el buscador de letras de Genius. También se agregaron las licencias que faltaban y se fechó el código que coincide con AnuraOS. Esa parte se volvió a revisar el 2 de enero, con el código, los paquetes y la ISO de AnuraOS de ese día.
- **No cubre** los programas que se instalan como paquetes de Arch, CachyOS o Flathub: cada uno trae su licencia.

## Resumen

| Parte | Origen | Licencia | Estado |
|---|---|---|---|
| [Estilo Aurora](#1-aurora-macshell) | MacShell, de 0-ss (Rickky) | MIT | Licencia incluida |
| [Bordes de ventana](#2-bordes-de-ventana-wayfire) | Wayfire 0.11 | MIT | Licencia incluida |
| [Filtro de saturación](#3-pantalla-wayfire-y-wlroots) | Complemento «invert» de Wayfire | MIT | Licencia incluida |
| [Protocolo de gamma](#3-pantalla-wayfire-y-wlroots) | wlr-protocols | Permisiva, tipo MIT | Aviso dentro del archivo |
| [Ajustes del instalador](#4-instalador-calamares) | Calamares | Según el archivo | Solo ajustes |
| [Perfil de la ISO](#5-perfil-de-la-iso-archiso) | archiso (`releng`) | GPL-3.0-or-later | Sin mención |
| [Arranque seguro](#6-otros-componentes) | shim, de Fedora | BSD-2-Clause | Aviso incluido |
| [Recetas del AUR](#6-otros-componentes) | AUR | La de cada proyecto | Mencionadas en el README |
| [Programa para Windows](#7-pasar-a-quantumexe) | Librerías de Rust | MIT, Apache-2.0 y otras | Avisos incluidos |
| [Fuentes](#8-fuentes) | Open Runde, Inter, Material Symbols | OFL-1.1 y Apache-2.0 | Licencias incluidas |
| [Imágenes](#9-imágenes) | Varios autores | Sin licencia indicada | **Por aclarar** |
| [Coincidencias con AnuraOS](#10-coincidencias-con-anuraos) | **Quantum**; AnuraOS lo adaptó y luego reescribió casi todo | GPL-3.0-or-later en los dos | No es código de terceros |

## 1. Aurora (MacShell)

- **Origen:** [github.com/0-ss/MacShell](https://github.com/0-ss/MacShell), comparado con el commit `a4144b3db2`
- **Autoría:** Rickky (0-ss), con vSuol como colaborador. Adaptado a Quantum por Interactive proyects.
- **Licencia:** MIT, en [`packages/quantum-shell/files/aurora/LICENSE`](packages/quantum-shell/files/aurora/LICENSE)
- **Cuánto coincide:** 24.306 de 24.755 líneas de código (98 %). 80 de los 101 archivos son idénticos. Después se quitó `genius-lyrics.py`.
- **Datos de emojis:** `EmojiData.js` sale de [gemoji](https://github.com/github/gemoji), de GitHub (MIT).

<details>
<summary>Los 101 archivos, uno por uno</summary>

| Archivo en `packages/quantum-shell/files/aurora/` | Archivo en MacShell | Líneas que coinciden |
|---|---|---|
| [`AboutApp.qml`](packages/quantum-shell/files/aurora/AboutApp.qml) | `MacShell/AboutApp.qml` | 254 de 257 (98 %) |
| [`CalendarWidget.qml`](packages/quantum-shell/files/aurora/CalendarWidget.qml) | `MacShell/CalendarWidget.qml` | Idéntico |
| [`CaptureGate.js`](packages/quantum-shell/files/aurora/CaptureGate.js) | `MacShell/CaptureGate.js` | Idéntico |
| [`CardWidget.qml`](packages/quantum-shell/files/aurora/CardWidget.qml) | `MacShell/CardWidget.qml` | Idéntico |
| [`ClockApp.qml`](packages/quantum-shell/files/aurora/ClockApp.qml) | `MacShell/ClockApp.qml` | Idéntico |
| [`ClockGlyph.qml`](packages/quantum-shell/files/aurora/ClockGlyph.qml) | `MacShell/ClockGlyph.qml` | Idéntico |
| [`ClockWidget.qml`](packages/quantum-shell/files/aurora/ClockWidget.qml) | `MacShell/ClockWidget.qml` | Idéntico |
| [`CornerBorder.qml`](packages/quantum-shell/files/aurora/CornerBorder.qml) | `MacShell/CornerBorder.qml` | Idéntico |
| [`Desktop.qml`](packages/quantum-shell/files/aurora/Desktop.qml) | `MacShell/Desktop.qml` | 1072 de 1091 (98 %) |
| [`DesktopIcon.qml`](packages/quantum-shell/files/aurora/DesktopIcon.qml) | `MacShell/DesktopIcon.qml` | 54 de 61 (88 %) |
| [`DesktopSheet.qml`](packages/quantum-shell/files/aurora/DesktopSheet.qml) | `MacShell/DesktopSheet.qml` | Idéntico |
| [`Dissolve.qml`](packages/quantum-shell/files/aurora/Dissolve.qml) | `MacShell/Dissolve.qml` | Idéntico |
| [`DockGlassPanel.qml`](packages/quantum-shell/files/aurora/DockGlassPanel.qml) | `MacShell/DockGlassPanel.qml` | 196 de 196 (100 %) |
| [`EdgeBlur.qml`](packages/quantum-shell/files/aurora/EdgeBlur.qml) | `MacShell/EdgeBlur.qml` | Idéntico |
| [`EmojiData.js`](packages/quantum-shell/files/aurora/EmojiData.js) | `MacShell/EmojiData.js` | Idéntico |
| [`ExtraWidgets.qml`](packages/quantum-shell/files/aurora/ExtraWidgets.qml) | `MacShell/ExtraWidgets.qml` | 565 de 574 (98 %) |
| [`FeatherBlur.qml`](packages/quantum-shell/files/aurora/FeatherBlur.qml) | `MacShell/FeatherBlur.qml` | Idéntico |
| [`Fonts.js`](packages/quantum-shell/files/aurora/Fonts.js) | `MacShell/Fonts.js` | Idéntico |
| [`GlassCapture.qml`](packages/quantum-shell/files/aurora/GlassCapture.qml) | `MacShell/GlassCapture.qml` | Idéntico |
| [`GlassSegmented.qml`](packages/quantum-shell/files/aurora/GlassSegmented.qml) | `MacShell/GlassSegmented.qml` | Idéntico |
| [`GlassShape.js`](packages/quantum-shell/files/aurora/GlassShape.js) | `MacShell/GlassShape.js` | Idéntico |
| [`GlassSlab.qml`](packages/quantum-shell/files/aurora/GlassSlab.qml) | `MacShell/GlassSlab.qml` | Idéntico |
| [`GlassSlider.qml`](packages/quantum-shell/files/aurora/GlassSlider.qml) | `MacShell/GlassSlider.qml` | Idéntico |
| [`GlassSwitch.qml`](packages/quantum-shell/files/aurora/GlassSwitch.qml) | `MacInstaller/GlassSwitch.qml` | Idéntico |
| [`I18n.js`](packages/quantum-shell/files/aurora/I18n.js) | `MacShell/I18n.js` | Idéntico |
| [`ImageWidget.qml`](packages/quantum-shell/files/aurora/ImageWidget.qml) | `MacShell/ImageWidget.qml` | Idéntico |
| [`LICENSE`](packages/quantum-shell/files/aurora/LICENSE) | `LICENSE` | Idéntico |
| [`LiquidKnob.qml`](packages/quantum-shell/files/aurora/LiquidKnob.qml) | `MacShell/LiquidKnob.qml` | Idéntico |
| [`LiquidScrollBar.qml`](packages/quantum-shell/files/aurora/LiquidScrollBar.qml) | `MacShell/LiquidScrollBar.qml` | Idéntico |
| [`LiquidSlider.qml`](packages/quantum-shell/files/aurora/LiquidSlider.qml) | `MacShell/LiquidSlider.qml` | Idéntico |
| [`LiquidSwitch.qml`](packages/quantum-shell/files/aurora/LiquidSwitch.qml) | `MacShell/LiquidSwitch.qml` | Idéntico |
| [`LiveWall.qml`](packages/quantum-shell/files/aurora/LiveWall.qml) | `MacShell/LiveWall.qml` | Idéntico |
| [`MacBar.qml`](packages/quantum-shell/files/aurora/MacBar.qml) | `MacShell/MacBar.qml` | 8084 de 8297 (97 %) |
| [`MacDock.qml`](packages/quantum-shell/files/aurora/MacDock.qml) | `MacShell/MacDock.qml` | 4318 de 4357 (99 %) |
| [`MacWidgets.qml`](packages/quantum-shell/files/aurora/MacWidgets.qml) | `MacShell/MacWidgets.qml` | 613 de 639 (95 %) |
| [`MarqueeText.qml`](packages/quantum-shell/files/aurora/MarqueeText.qml) | `MacShell/MarqueeText.qml` | 72 de 75 (96 %) |
| [`MenuBorder.qml`](packages/quantum-shell/files/aurora/MenuBorder.qml) | `MacShell/MenuBorder.qml` | Idéntico |
| [`MinimizeFx.qml`](packages/quantum-shell/files/aurora/MinimizeFx.qml) | `MacShell/MinimizeFx.qml` | Idéntico |
| [`MorphGlyph.qml`](packages/quantum-shell/files/aurora/MorphGlyph.qml) | `MacShell/MorphGlyph.qml` | Idéntico |
| [`MorphText.qml`](packages/quantum-shell/files/aurora/MorphText.qml) | `MacShell/MorphText.qml` | Idéntico |
| [`PictureSheet.qml`](packages/quantum-shell/files/aurora/PictureSheet.qml) | `MacShell/PictureSheet.qml` | Idéntico |
| [`PlayerArt.qml`](packages/quantum-shell/files/aurora/PlayerArt.qml) | `MacShell/PlayerArt.qml` | Idéntico |
| [`PlayerBtn.qml`](packages/quantum-shell/files/aurora/PlayerBtn.qml) | `MacShell/PlayerBtn.qml` | Idéntico |
| [`PlayerGlyph.qml`](packages/quantum-shell/files/aurora/PlayerGlyph.qml) | `MacShell/PlayerGlyph.qml` | Idéntico |
| [`PlayerWidget.qml`](packages/quantum-shell/files/aurora/PlayerWidget.qml) | `MacShell/PlayerWidget.qml` | 597 de 600 (99 %) |
| [`SPopUp.qml`](packages/quantum-shell/files/aurora/SPopUp.qml) | `MacShell/SPopUp.qml` | Idéntico |
| [`SafeCapture.qml`](packages/quantum-shell/files/aurora/SafeCapture.qml) | `MacShell/SafeCapture.qml` | Idéntico |
| [`Spring.qml`](packages/quantum-shell/files/aurora/Spring.qml) | `MacShell/Spring.qml` | Idéntico |
| [`TLGlyph.qml`](packages/quantum-shell/files/aurora/TLGlyph.qml) | `MacShell/TLGlyph.qml` | Idéntico |
| [`VERSION`](packages/quantum-shell/files/aurora/VERSION) | `MacShell/VERSION` | Distinto |
| [`WGlyph.qml`](packages/quantum-shell/files/aurora/WGlyph.qml) | `MacShell/WGlyph.qml` | Idéntico |
| [`WeatherHourCol.qml`](packages/quantum-shell/files/aurora/WeatherHourCol.qml) | `MacShell/WeatherHourCol.qml` | Idéntico |
| [`WeatherIcon.qml`](packages/quantum-shell/files/aurora/WeatherIcon.qml) | `MacShell/WeatherIcon.qml` | Idéntico |
| [`WeatherWidget.qml`](packages/quantum-shell/files/aurora/WeatherWidget.qml) | `MacShell/WeatherWidget.qml` | 360 de 361 (99 %) |
| [`Wheel.qml`](packages/quantum-shell/files/aurora/Wheel.qml) | `MacShell/Wheel.qml` | Idéntico |
| [`WidgetVisual.qml`](packages/quantum-shell/files/aurora/WidgetVisual.qml) | `MacShell/WidgetVisual.qml` | Idéntico |
| [`WindowBar.qml`](packages/quantum-shell/files/aurora/WindowBar.qml) | `MacShell/WindowBar.qml` | Idéntico |
| [`WindowDecor.qml`](packages/quantum-shell/files/aurora/WindowDecor.qml) | `MacShell/WindowDecor.qml` | Idéntico |
| [`assets/about-info.sh`](packages/quantum-shell/files/aurora/assets/about-info.sh) | `MacShell/assets/about-info.sh` | 80 de 85 (94 %) |
| [`assets/apps-dock.svg`](packages/quantum-shell/files/aurora/assets/apps-dock.svg) | `MacShell/assets/apps-dock.svg` | Idéntico |
| [`assets/brightness.sh`](packages/quantum-shell/files/aurora/assets/brightness.sh) | `MacShell/assets/brightness.sh` | Idéntico |
| [`assets/check-update.sh`](packages/quantum-shell/files/aurora/assets/check-update.sh) | `MacShell/assets/check-update.sh` | 47 de 52 (90 %) |
| [`assets/credits/0-ss.jpg`](packages/quantum-shell/files/aurora/assets/credits/0-ss.jpg) | `MacShell/assets/credits/0-ss.jpg` | Idéntico |
| [`assets/credits/vsoultann.png`](packages/quantum-shell/files/aurora/assets/credits/vsoultann.png) | `MacShell/assets/credits/vsoultann.png` | Idéntico |
| [`assets/fonts/OpenRunde-Regular.otf`](packages/quantum-shell/files/aurora/assets/fonts/OpenRunde-Regular.otf) | `MacShell/assets/fonts/OpenRunde-Regular.otf` | Idéntico |
| [`assets/fonts/OpenRunde-Semibold.otf`](packages/quantum-shell/files/aurora/assets/fonts/OpenRunde-Semibold.otf) | `MacShell/assets/fonts/OpenRunde-Semibold.otf` | Idéntico |
| [`assets/idle-music-note.png`](packages/quantum-shell/files/aurora/assets/idle-music-note.png) | `MacShell/assets/idle-music-note.png` | Idéntico |
| [`assets/macshell-logo.png`](packages/quantum-shell/files/aurora/assets/macshell-logo.png) | `MacShell/assets/macshell-logo.png` | Distinto |
| [`assets/music-app.svg`](packages/quantum-shell/files/aurora/assets/music-app.svg) | `MacShell/assets/music-app.svg` | Idéntico |
| [`assets/music-note.svg`](packages/quantum-shell/files/aurora/assets/music-note.svg) | `MacShell/assets/music-note.svg` | Idéntico |
| [`assets/open-folder.sh`](packages/quantum-shell/files/aurora/assets/open-folder.sh) | `MacShell/assets/open-folder.sh` | Idéntico |
| [`assets/open-path.sh`](packages/quantum-shell/files/aurora/assets/open-path.sh) | `MacShell/assets/open-path.sh` | Idéntico |
| [`assets/recent-files.sh`](packages/quantum-shell/files/aurora/assets/recent-files.sh) | `MacShell/assets/recent-files.sh` | Idéntico |
| [`assets/tone.sh`](packages/quantum-shell/files/aurora/assets/tone.sh) | `MacShell/assets/tone.sh` | Idéntico |
| [`burn.frag`](packages/quantum-shell/files/aurora/burn.frag) | `MacShell/burn.frag` | Idéntico |
| [`burn.frag.qsb`](packages/quantum-shell/files/aurora/burn.frag.qsb) | `MacShell/burn.frag.qsb` | Idéntico |
| [`contourglow.frag`](packages/quantum-shell/files/aurora/contourglow.frag) | `MacShell/contourglow.frag` | Idéntico |
| [`contourglow.frag.qsb`](packages/quantum-shell/files/aurora/contourglow.frag.qsb) | `MacShell/contourglow.frag.qsb` | Idéntico |
| [`dockglass.frag`](packages/quantum-shell/files/aurora/dockglass.frag) | `MacShell/dockglass.frag` | Idéntico |
| [`dockglass.frag.qsb`](packages/quantum-shell/files/aurora/dockglass.frag.qsb) | `MacShell/dockglass.frag.qsb` | Idéntico |
| [`dust.frag`](packages/quantum-shell/files/aurora/dust.frag) | `MacShell/dust.frag` | Idéntico |
| [`dust.frag.qsb`](packages/quantum-shell/files/aurora/dust.frag.qsb) | `MacShell/dust.frag.qsb` | Idéntico |
| [`fade.frag`](packages/quantum-shell/files/aurora/fade.frag) | `MacShell/fade.frag` | Idéntico |
| [`fade.frag.qsb`](packages/quantum-shell/files/aurora/fade.frag.qsb) | `MacShell/fade.frag.qsb` | Idéntico |
| [`fixfont.py`](packages/quantum-shell/files/aurora/fixfont.py) | `MacShell/fixfont.py` | Idéntico |
| [`folder.svg`](packages/quantum-shell/files/aurora/folder.svg) | `MacShell/folder.svg` | Idéntico |
| [`genie.frag`](packages/quantum-shell/files/aurora/genie.frag) | `MacShell/genie.frag` | Idéntico |
| [`genie.frag.qsb`](packages/quantum-shell/files/aurora/genie.frag.qsb) | `MacShell/genie.frag.qsb` | Idéntico |
| [`genie.vert`](packages/quantum-shell/files/aurora/genie.vert) | `MacShell/genie.vert` | Idéntico |
| [`genie.vert.qsb`](packages/quantum-shell/files/aurora/genie.vert.qsb) | `MacShell/genie.vert.qsb` | Idéntico |
| [`lang/es.js`](packages/quantum-shell/files/aurora/lang/es.js) | `MacShell/lang/es.js` | 657 de 730 (90 %) |
| [`lang/ru.js`](packages/quantum-shell/files/aurora/lang/ru.js) | `MacShell/lang/ru.js` | 638 de 646 (98 %) |
| [`liquidglass-fixed.frag.qsb`](packages/quantum-shell/files/aurora/liquidglass-fixed.frag.qsb) | `MacShell/liquidglass-fixed.frag.qsb` | Idéntico |
| [`liquidglass.frag`](packages/quantum-shell/files/aurora/liquidglass.frag) | `MacShell/liquidglass.frag` | Idéntico |
| [`liquidglass.frag.qsb`](packages/quantum-shell/files/aurora/liquidglass.frag.qsb) | `MacShell/liquidglass.frag.qsb` | Idéntico |
| [`quantum-logo-black.svg`](packages/quantum-shell/files/aurora/quantum-logo-black.svg) | — | No está en el original |
| [`quantum-logo-white.svg`](packages/quantum-shell/files/aurora/quantum-logo-white.svg) | — | No está en el original |
| [`shell.qml`](packages/quantum-shell/files/aurora/shell.qml) | `MacShell/shell.qml` | 350 de 368 (95 %) |
| [`tintcard.frag`](packages/quantum-shell/files/aurora/tintcard.frag) | `MacShell/tintcard.frag` | Idéntico |
| [`tintcard.frag.qsb`](packages/quantum-shell/files/aurora/tintcard.frag.qsb) | `MacShell/tintcard.frag.qsb` | Idéntico |

</details>

## 2. Bordes de ventana (Wayfire)

- **Origen:** complemento `decoration` de [Wayfire](https://github.com/WayfireWM/wayfire) 0.11.0, modificado
- **Autoría:** Iliya Bozhinov y colaboradores de Wayfire
- **Licencia:** MIT, en [`packages/quantum-wayfire-decor/src/LICENSE`](packages/quantum-wayfire-decor/src/LICENSE)
- **Cuánto coincide:** 1.019 de 1.225 líneas de código (83 %)

| Archivo en `packages/quantum-wayfire-decor/src/` | Archivo en Wayfire | Líneas que coinciden |
|---|---|---|
| [`LICENSE`](packages/quantum-wayfire-decor/src/LICENSE) | `LICENSE` | Idéntico |
| [`deco-button.cpp`](packages/quantum-wayfire-decor/src/deco-button.cpp) | `plugins/decor/deco-button.cpp` | 59 de 64 (92 %) |
| [`deco-button.hpp`](packages/quantum-wayfire-decor/src/deco-button.hpp) | `plugins/decor/deco-button.hpp` | 62 de 64 (96 %) |
| [`deco-layout.cpp`](packages/quantum-wayfire-decor/src/deco-layout.cpp) | `plugins/decor/deco-layout.cpp` | 214 de 230 (93 %) |
| [`deco-layout.hpp`](packages/quantum-wayfire-decor/src/deco-layout.hpp) | `plugins/decor/deco-layout.hpp` | 113 de 116 (97 %) |
| [`deco-subsurface.cpp`](packages/quantum-wayfire-decor/src/deco-subsurface.cpp) | `plugins/decor/deco-subsurface.cpp` | 228 de 324 (70 %) |
| [`deco-subsurface.hpp`](packages/quantum-wayfire-decor/src/deco-subsurface.hpp) | `plugins/decor/deco-subsurface.hpp` | 19 de 21 (90 %) |
| [`deco-theme.cpp`](packages/quantum-wayfire-decor/src/deco-theme.cpp) | `plugins/decor/deco-theme.cpp` | 83 de 117 (70 %) |
| [`deco-theme.hpp`](packages/quantum-wayfire-decor/src/deco-theme.hpp) | `plugins/decor/deco-theme.hpp` | 48 de 68 (70 %) |
| [`decoration.cpp`](packages/quantum-wayfire-decor/src/decoration.cpp) | `plugins/decor/decoration.cpp` | 95 de 103 (92 %) |
| [`quantum-decor.xml`](packages/quantum-wayfire-decor/src/quantum-decor.xml) | `metadata/decoration.xml` | 81 de 101 (80 %) |

## 3. Pantalla (Wayfire y wlroots)

| Archivo | Origen | Licencia |
|---|---|---|
| [`quantum-color.cpp`](packages/quantum-display/src/quantum-color.cpp) | Basado en el complemento «invert» de Wayfire 0.11, según su propio comentario | MIT, en [`LICENSE`](packages/quantum-display/src/LICENSE) |
| [`wlr-gamma-control-unstable-v1.xml`](packages/quantum-display/src/wlr-gamma-control-unstable-v1.xml) | wlr-protocols. © 2015 Giulio Camuffo, © 2018 Simon Ser | Permisiva, con el aviso dentro del archivo |

## 4. Instalador (Calamares)

- **Origen:** [Calamares](https://codeberg.org/Calamares/calamares) 3.4.2
- **Qué es:** archivos de ajustes que parten de los de fábrica. Es lo normal al usar Calamares.

| Archivo en `packages/quantum-calamares-config/files/` | Archivo en Calamares | Líneas que coinciden |
|---|---|---|
| [`branding/quantum/branding.desc`](packages/quantum-calamares-config/files/branding/quantum/branding.desc) | `src/branding/default/branding.desc` | 11 de 33 (33 %) |
| [`modules/bootloader.conf`](packages/quantum-calamares-config/files/modules/bootloader.conf) | `src/modules/bootloader/bootloader.conf` | 13 de 15 (86 %) |
| [`modules/fstab.conf`](packages/quantum-calamares-config/files/modules/fstab.conf) | `src/modules/fstab/fstab.conf` | 5 de 5 (100 %) |
| [`modules/grubcfg.conf`](packages/quantum-calamares-config/files/modules/grubcfg.conf) | `src/modules/grubcfg/grubcfg.conf` | 6 de 13 (46 %) |
| [`modules/mount.conf`](packages/quantum-calamares-config/files/modules/mount.conf) | `src/modules/mount/mount.conf` | 38 de 41 (92 %) |
| [`modules/partition.conf`](packages/quantum-calamares-config/files/modules/partition.conf) | `src/modules/partition/partition.conf` | 11 de 30 (36 %) |
| [`modules/users.conf`](packages/quantum-calamares-config/files/modules/users.conf) | `src/modules/users/users.conf` | 25 de 34 (73 %) |
| [`modules/welcome.conf`](packages/quantum-calamares-config/files/modules/welcome.conf) | `src/modules/welcome/welcome.conf` | 8 de 15 (53 %) |
| [`settings.conf`](packages/quantum-calamares-config/files/settings.conf) | `settings.conf` | 22 de 59 (37 %) |

## 5. Perfil de la ISO (archiso)

- **Origen:** perfil `releng` de [archiso](https://gitlab.archlinux.org/archlinux/archiso), GPL-3.0-or-later
- **Qué es:** la base habitual para crear una ISO de Arch. Conviene nombrarlo en el README.

| Archivo en `archiso/` | Archivo en archiso | Líneas que coinciden |
|---|---|---|
| [`airootfs/etc/pacman.d/hooks/uncomment-mirrors.hook`](archiso/airootfs/etc/pacman.d/hooks/uncomment-mirrors.hook) | `configs/releng/airootfs/etc/pacman.d/hooks/uncomment-mirrors.hook` | Idéntico |
| [`airootfs/etc/pacman.d/hooks/zzzz99-remove-custom-hooks-from-airootfs.hook`](archiso/airootfs/etc/pacman.d/hooks/zzzz99-remove-custom-hooks-from-airootfs.hook) | `configs/releng/airootfs/etc/pacman.d/hooks/zzzz99-remove-custom-hooks-from-airootfs.hook` | Idéntico |
| [`airootfs/etc/shadow`](archiso/airootfs/etc/shadow) | `configs/releng/airootfs/etc/shadow` | Idéntico |
| [`airootfs/etc/systemd/journald.conf.d/volatile-storage.conf`](archiso/airootfs/etc/systemd/journald.conf.d/volatile-storage.conf) | `configs/releng/airootfs/etc/systemd/journald.conf.d/volatile-storage.conf` | Idéntico |
| [`airootfs/etc/systemd/logind.conf.d/do-not-suspend.conf`](archiso/airootfs/etc/systemd/logind.conf.d/do-not-suspend.conf) | `configs/releng/airootfs/etc/systemd/logind.conf.d/do-not-suspend.conf` | Idéntico |
| [`airootfs/etc/systemd/system/etc-pacman.d-gnupg.mount`](archiso/airootfs/etc/systemd/system/etc-pacman.d-gnupg.mount) | `configs/releng/airootfs/etc/systemd/system/etc-pacman.d-gnupg.mount` | Idéntico |
| [`airootfs/etc/systemd/system/pacman-init.service`](archiso/airootfs/etc/systemd/system/pacman-init.service) | `configs/releng/airootfs/etc/systemd/system/pacman-init.service` | Idéntico |
| [`packages.x86_64`](archiso/packages.x86_64) | `configs/releng/packages.x86_64` | 24 de 144 (16 %) |
| [`pacman.conf`](archiso/pacman.conf) | `configs/releng/pacman.conf` | 9 de 16 (56 %) |
| [`profiledef.sh`](archiso/profiledef.sh) | `configs/releng/profiledef.sh` | 8 de 18 (44 %) |
| [`syslinux/syslinux.cfg`](archiso/syslinux/syslinux.cfg) | `configs/releng/syslinux/syslinux.cfg` | 17 de 51 (33 %) |

## 6. Otros componentes

**Arranque seguro.** `shimx64.efi` y `mmx64.efi` vienen sin cambios del paquete shim-x64 15.8-3 de Fedora 43. Licencia BSD-2-Clause, de [rhboot/shim](https://github.com/rhboot/shim). El aviso está en `packages/quantum-secureboot/files/README-shim.txt`.

**Recetas tomadas del AUR:**

| Receta | Proyecto | Licencia |
|---|---|---|
| [`calamares`](packages/aur/calamares/PKGBUILD) | https://codeberg.org/Calamares/calamares | GPL-3.0-or-later |
| [`candy-icons-git`](packages/aur/candy-icons-git/PKGBUILD) | https://github.com/EliverLara/candy-icons | GPL3 |
| [`ckbcomp`](packages/aur/ckbcomp/PKGBUILD) | https://salsa.debian.org/installer-team/console-setup | GPL-2.0-or-later |
| [`colloid-icon-theme`](packages/aur/colloid-icon-theme/PKGBUILD) | https://github.com/vinceliuice/Colloid-icon-theme | GPL-3.0-or-later |
| [`fluent-icon-theme`](packages/aur/fluent-icon-theme/PKGBUILD) | https://github.com/vinceliuice/Fluent-icon-theme | GPL-3.0-only |
| [`tela-icon-theme`](packages/aur/tela-icon-theme/PKGBUILD) | https://github.com/vinceliuice/Tela-icon-theme | GPL-3.0-or-later |
| [`whitesur-icon-theme`](packages/aur/whitesur-icon-theme/PKGBUILD) | https://github.com/vinceliuice/WhiteSur-icon-theme | GPL-3.0-only |
| [`yay-bin`](packages/aur/yay-bin/PKGBUILD) | https://github.com/Jguer/yay | GPL-3.0-or-later |

**Inspiración, sin código copiado.** Serpantium se inspira en [Serpantinum](https://github.com/ilyamiro/serpantinum), de ilyamiro, y Caelestial en [Caelestia Shell](https://github.com/caelestia-dots/shell). Quantum ya lo dice en la interfaz. Al comparar el código solo aparecen líneas sueltas comunes.

## 7. Pasar a Quantum.exe

El código es propio, pero el `.exe` lleva dentro librerías de Rust. Estas licencias piden conservar sus avisos, que están en [`Pasar a Quantum - licencias.txt`](packages/quantum-migrate/files/Pasar%20a%20Quantum%20-%20licencias.txt). Ese archivo se instala con el paquete y se copia al pendrive junto al programa.

| Librería | Licencia |
|---|---|
| eframe y egui 0.31.1, wgpu 24, image 0.25, serde 1, serde_json 1, ureq 2, sha2 0.10, sha-crypt 0.5, rand 0.8, windows-sys 0.59 | MIT o Apache-2.0 |
| filetime 0.2 | MIT o Apache-2.0 |
| walkdir 2 | Unlicense o MIT |
| winreg 0.55 | MIT |
| epaint_default_fonts 0.31.1 (fuentes de egui) | MIT o Apache-2.0, y además OFL-1.1 y Ubuntu-font-1.0 |

Son las librerías que pide `Cargo.toml`. Con las que ellas usan a su vez, la versión de Windows suma 186, todas en ese archivo. Hay que rehacerlo si cambia `Cargo.lock`.

## 8. Fuentes

| Archivo | Fuente | Licencia |
|---|---|---|
| `packages/quantum-shell/files/aurora/assets/fonts/OpenRunde-*.otf` | [Open Runde](https://github.com/lauridskern/open-runde), © 2023 Laurids Kern, derivada de Inter | OFL-1.1 |
| `packages/quantum-migrate/windows/assets/Inter-*.ttf` | [Inter](https://github.com/rsms/inter), © 2016 The Inter Project Authors | OFL-1.1 |
| `packages/quantum-migrate/windows/assets/Icons.ttf` | Material Symbols Rounded (recorte), © 2026 Google LLC | Apache-2.0 |

La OFL pide que el aviso y la licencia acompañen a la fuente. Inter los menciona dentro del propio archivo, pero **Open Runde no los trae**, y MacShell tampoco los incluye. Por eso se agregó [`OpenRunde-LICENSE.txt`](packages/quantum-shell/files/aurora/assets/fonts/OpenRunde-LICENSE.txt), que se instala con `quantum-shell`.

## 9. Imágenes

| Archivos | Origen | Estado |
|---|---|---|
| Fondo `beako.jpg`, de `quantum-branding` | Dibujo de **ryota (ry_o_ta)**, Pixiv 59187847 (2016, ya no disponible). Recortado y ampliado | **Retirado.** Lo reemplaza «Biblioteca», hecho por Quantum |
| Foto de usuario por defecto (`beako.png`, en `quantum-branding` de la ISO 3.0) | Dibujo de **kanmimi (かんみみ)**, [Pixiv 56833463](https://www.pixiv.net/artworks/56833463) (2016) | No está en este repositorio. **Falta cambiarla en la próxima ISO** |
| `packages/quantum-calamares-config/files/branding/quantum/games/` y `packages/quantum-foton/files/catalog/art/` | Dibujos propios, hechos con [`make-art.py`](packages/quantum-foton/files/catalog/make-art.py): degradado, órbitas, un ícono de Material Symbols y el nombre del juego | Reemplazan a las portadas de Steam y a las capturas de Flathub |
| Íconos de apps en `quantum-calamares-config` y `quantum-center` | Logos de cada app | Marcas de sus dueños |

Los dos dibujos son de Beatrice, personaje de *Re:Zero*, obra publicada por KADOKAWA. No tenían crédito ni permiso a la vista. Siguen en el historial de Git y en las ISO ya publicadas.

## 10. Coincidencias con AnuraOS

[AnuraOS](https://web.anuraos.workers.dev) es otra distro basada en Arch y CachyOS, con licencia GPL-3.0-or-later. Antes se llamaba RanitaxOS. Varias partes suyas venían de este repositorio, y el 2 de enero de 2027 reescribió casi todas.

> **De dónde viene.** Estas partes pasaron de Quantum a AnuraOS. RanitaxOS lo decía en su propio `CREDITOS.md`: «La interfaz de RanitaxOS es una copia adaptada de Quantum Shell», con el commit [`e59154a`](https://github.com/QuantumLinux-arch/quantum-linux/commit/e59154a). Está en la ISO [`ranitaxos-2026.12.09-v1.1`](https://sourceforge.net/projects/ranitaxos/files/), en `/usr/share/doc/ranitax-interfaz/`.
>
> **Licencia.** La GPL-3.0-or-later permite hacerlo si se conservan los avisos y se indican los cambios. RanitaxOS daba el crédito. En el código, los paquetes y la ISO de AnuraOS revisados el 2 de enero de 2027 no se menciona a Quantum.

### 10.1 Cómo está ahora

| Parte | Código actual | ISO `2027.01.02` |
|---|---|---|
| Módulo que instala las apps | Adaptado | Versión anterior: [`main.py:47`](https://github.com/riiisitass/AnuraOS/blob/57191994a98b7f32f021590aa7ca4b2a0e65ee9a/pkgs/anura-installer/root/usr/lib/calamares/modules/anuraapps/main.py#L47) |
| Pantalla para elegir apps | Reescrita; la prueba de internet, adaptada | Versión anterior: [`tus-apps.qml:25`](https://github.com/riiisitass/AnuraOS/blob/57191994a98b7f32f021590aa7ca4b2a0e65ee9a/system/calamares/branding/anura-glass/tus-apps.qml#L25) |
| Estilos de sonido | Reescritos | Versión anterior: [`Setup.qml:697`](https://github.com/riiisitass/AnuraOS/blob/57191994a98b7f32f021590aa7ca4b2a0e65ee9a/shell/modules/setup/Setup.qml#L697) |
| Perfiles de uso | Reescritos | Versión anterior: [`Setup.qml:531`](https://github.com/riiisitass/AnuraOS/blob/57191994a98b7f32f021590aa7ca4b2a0e65ee9a/shell/modules/setup/Setup.qml#L531) |
| Procesador, memoria y red | Reescritos | Versión anterior: [`SystemStatus.qml:620`](https://github.com/riiisitass/AnuraOS/blob/57191994a98b7f32f021590aa7ca4b2a0e65ee9a/shell/services/SystemStatus.qml#L620) |
| Íconos del escritorio | Reescritos | Versión anterior: [`DesktopIcons.qml:131`](https://github.com/riiisitass/AnuraOS/blob/57191994a98b7f32f021590aa7ca4b2a0e65ee9a/shell/modules/desktop/DesktopIcons.qml#L131) |
| Diseños de ventanas | Reescritos | Versión anterior: [`SnapPicker.qml:30`](https://github.com/riiisitass/AnuraOS/blob/57191994a98b7f32f021590aa7ca4b2a0e65ee9a/shell/modules/popovers/SnapPicker.qml#L30) |
| Rebote del ícono al abrir una app | Reescrito | Versión anterior: [`Dock.qml:483`](https://github.com/riiisitass/AnuraOS/blob/57191994a98b7f32f021590aa7ca4b2a0e65ee9a/shell/modules/dock/Dock.qml#L483) |

El código actual es el del commit [`683e855`](https://github.com/riiisitass/AnuraOS/commit/683e855e862aa099a54543233267c95a1528aeef). Los cambios están en [`9aebd2f`](https://github.com/riiisitass/AnuraOS/commit/9aebd2fe1e02b164a5d4acc54abed24762bf05a5) y [`86662ba`](https://github.com/riiisitass/AnuraOS/commit/86662ba7d5fa9c36d364a7c4367864901777c26d). La ISO y los paquetes `anura-glass-2.0-53` y `anura-installer-2026.12.03-30` son de antes de esos cambios.

De las 151 líneas que coincidían el 1 de enero, 90 ya no están, 35 se parecen y 26 siguen iguales. Casi todas esas 26 son genéricas, como `break` o `path: "/proc/stat"`.

### 10.2 Qué queda en el código actual

| Parte | Nivel | En Quantum | En AnuraOS | Qué coincide |
|---|---|---|---|---|
| Instalación de una app | Media | [`main.py:42-74`](packages/quantum-calamares-config/files/modules/quantumapps/main.py#L42-L74) | [`main.py:92-125`](https://github.com/riiisitass/AnuraOS/blob/683e855e862aa099a54543233267c95a1528aeef/pkgs/anura-installer/root/usr/lib/calamares/modules/anuraapps/main.py#L92-L125) | Los mismos pasos en el mismo orden, con otros nombres |
| Prueba de internet | Media | [`quantum-apps.qml:99-126`](packages/quantum-calamares-config/files/branding/quantum/quantum-apps.qml#L99-L126) | [`tus-apps.qml:95-121`](https://github.com/riiisitass/AnuraOS/blob/683e855e862aa099a54543233267c95a1528aeef/system/calamares/branding/anura-glass/tus-apps.qml#L95-L121) | La misma estructura y los mismos tiempos: 5 y 6 segundos |
| Descripción del módulo | Menor | [`module.desc:1`](packages/quantum-calamares-config/files/modules/quantumapps/module.desc#L1) | [`module.desc:1`](https://github.com/riiisitass/AnuraOS/blob/683e855e862aa099a54543233267c95a1528aeef/pkgs/anura-installer/root/usr/lib/calamares/modules/anuraapps/module.desc#L1) | La misma frase, con otro nombre de distro |
| Datos del sistema | Menor | [`SysInfo.qml:14-17`](packages/quantum-shell/files/quantum/services/SysInfo.qml#L14-L17) | [`SystemStatus.qml:602-605`](https://github.com/riiisitass/AnuraOS/blob/683e855e862aa099a54543233267c95a1528aeef/shell/services/SystemStatus.qml#L602-L605) | 4 propiedades con los mismos nombres, orden y comentarios |
| Deslizador con ícono | Por confirmar | [`QSlider.qml`](packages/quantum-shell/files/quantum/components/QSlider.qml) | [`ThickSlider.qml`](https://github.com/riiisitass/AnuraOS/blob/683e855e862aa099a54543233267c95a1528aeef/shell/components/ThickSlider.qml) | Alto, señales y relleno parecidos. Es un diseño común: no prueba una copia |

El nivel es una valoración, no una medida exacta.

### 10.3 Fechas

| Parte | En Quantum | En AnuraOS |
|---|---|---|
| Módulo que instala las apps | 30 oct 2026, [`461921e`](https://github.com/QuantumLinux-arch/quantum-linux/commit/461921e) | 21 dic 2026, [`5312acc`](https://github.com/riiisitass/AnuraOS/commit/5312accf32c39a41efdd83c68a27e0b846029e6b) |
| Pantalla para elegir apps | 30 oct 2026, [`37e9a85`](https://github.com/QuantumLinux-arch/quantum-linux/commit/37e9a85) y [`8bd4910`](https://github.com/QuantumLinux-arch/quantum-linux/commit/8bd4910) | 12 dic 2026, [`67a01d9`](https://github.com/riiisitass/AnuraOS/commit/67a01d9abd9c5c86cc2075a089d1b99e1de5f6fe) |
| Estilos de sonido | 31 oct 2026, [`efb32cc`](https://github.com/QuantumLinux-arch/quantum-linux/commit/efb32cc) | 12 dic 2026, [`15ced65`](https://github.com/riiisitass/AnuraOS/commit/15ced65f499623b8806c833e6c5d1d386384d64e) |
| Perfiles de uso | 13 nov 2026, paquete `quantum-shell-1.0.0-71` | 12 dic 2026, [`15ced65`](https://github.com/riiisitass/AnuraOS/commit/15ced65f499623b8806c833e6c5d1d386384d64e) |
| Procesador, memoria y red | 30 oct 2026, [`37e9a85`](https://github.com/QuantumLinux-arch/quantum-linux/commit/37e9a85) | 12 dic 2026, [`2da36e3`](https://github.com/riiisitass/AnuraOS/commit/2da36e3c2d3cd5ece09635191b9798dd6abcd3d2) y [`99791fe`](https://github.com/riiisitass/AnuraOS/commit/99791fe3f5c1a61675e3eae763f5459638062d2b) |
| Íconos del escritorio | 7 y 19 nov 2026, paquetes `quantum-shell` 51 y 84 | 15 dic 2026, [`9081764`](https://github.com/riiisitass/AnuraOS/commit/908176489646d8b81ccaf6fffc6ffd009ac46dd3) |
| Diseños de ventanas | 1 nov 2026, [`93089c5`](https://github.com/QuantumLinux-arch/quantum-linux/commit/93089c5) | 22 dic 2026, [`c35d007`](https://github.com/riiisitass/AnuraOS/commit/c35d0076c816c251ccf8852af92248f3d6f90a3a) |

De las 151 líneas, 150 se pudieron fechar, y **las 150 aparecen antes en Quantum**.

Las fechas de Quantum son las que puso GitHub al recibir cada commit o paquete de [`quantum-repo`](https://github.com/QuantumLinux-arch/quantum-repo/releases). Las de AnuraOS son las de sus propios commits, que puede fijar quien los crea. Todas están en hora UTC. El repositorio de AnuraOS se volvió a crear el 2 de enero de 2027 con el historial rehecho.

### 10.4 Qué se comparó

- **Código:** todos los archivos de texto de los dos repositorios, también con los nombres cambiados. Lo demás que coincide es genérico o viene de archiso, Calamares, AUR y otras plantillas públicas.
- **Imágenes y sonidos:** no se encontró ninguno copiado.
- **Paquetes e ISO:** se revisaron los paquetes de AnuraOS y, de la ISO, la configuración y sus carpetas propias. Los archivos idénticos que se encontraron son el texto de la GPL y uno de archiso.

## 11. Por aclarar

- [x] **Fondo `beako.jpg`:** retirado.
- [ ] **Foto de usuario por defecto:** cambiarla en la próxima ISO.
- [x] **Juegos:** reemplazar las portadas por dibujos propios.
- [x] **Fuentes:** instalar la licencia de Open Runde con `quantum-shell`.
- [x] **Programa para Windows:** incluir los avisos de sus librerías.
- [x] **AnuraOS:** aclarar el origen: viene de Quantum.

## 12. Límites de esta revisión

- Se comparó con MacShell, Wayfire, Calamares, archiso, AnuraOS, Serpantinum, Caelestia, end-4, DankMaterialShell, Noctalia, React Bits, sddm-astronaut y gemoji. Podría haber código de otro proyecto que no se revisó.
- Algo reescrito por completo puede no aparecer.
- No se pudo averiguar el origen de los fondos Onda, Pulsar y Quásar de la ISO 3.0.
- Esto es una revisión técnica, no un análisis legal.

## Textos de las licencias

<details>
<summary>MIT (MacShell, Wayfire y gemoji)</summary>

```text
MacShell:  Copyright (c) 2026 Rickky
Wayfire:   Copyright (c) 2018 Iliya Bozhinov
gemoji:    Copyright (c) 2019 GitHub, Inc.

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
```

</details>

<details>
<summary>SIL Open Font License 1.1 (Open Runde e Inter)</summary>

```text
Copyright (c) 2016 The Inter Project Authors (https://github.com/rsms/inter)

This Font Software is licensed under the SIL Open Font License, Version 1.1.
This license is copied below, and is also available with a FAQ at:
http://scripts.sil.org/OFL

-----------------------------------------------------------
SIL OPEN FONT LICENSE Version 1.1 - 26 February 2007
-----------------------------------------------------------

PREAMBLE
The goals of the Open Font License (OFL) are to stimulate worldwide
development of collaborative font projects, to support the font creation
efforts of academic and linguistic communities, and to provide a free and
open framework in which fonts may be shared and improved in partnership
with others.

The OFL allows the licensed fonts to be used, studied, modified and
redistributed freely as long as they are not sold by themselves. The
fonts, including any derivative works, can be bundled, embedded,
redistributed and/or sold with any software provided that any reserved
names are not used by derivative works. The fonts and derivatives,
however, cannot be released under any other type of license. The
requirement for fonts to remain under this license does not apply
to any document created using the fonts or their derivatives.

DEFINITIONS
"Font Software" refers to the set of files released by the Copyright
Holder(s) under this license and clearly marked as such. This may
include source files, build scripts and documentation.

"Reserved Font Name" refers to any names specified as such after the
copyright statement(s).

"Original Version" refers to the collection of Font Software components as
distributed by the Copyright Holder(s).

"Modified Version" refers to any derivative made by adding to, deleting,
or substituting -- in part or in whole -- any of the components of the
Original Version, by changing formats or by porting the Font Software to a
new environment.

"Author" refers to any designer, engineer, programmer, technical
writer or other person who contributed to the Font Software.

PERMISSION AND CONDITIONS
Permission is hereby granted, free of charge, to any person obtaining
a copy of the Font Software, to use, study, copy, merge, embed, modify,
redistribute, and sell modified and unmodified copies of the Font
Software, subject to the following conditions:

1) Neither the Font Software nor any of its individual components,
in Original or Modified Versions, may be sold by itself.

2) Original or Modified Versions of the Font Software may be bundled,
redistributed and/or sold with any software, provided that each copy
contains the above copyright notice and this license. These can be
included either as stand-alone text files, human-readable headers or
in the appropriate machine-readable metadata fields within text or
binary files as long as those fields can be easily viewed by the user.

3) No Modified Version of the Font Software may use the Reserved Font
Name(s) unless explicit written permission is granted by the corresponding
Copyright Holder. This restriction only applies to the primary font name as
presented to the users.

4) The name(s) of the Copyright Holder(s) or the Author(s) of the Font
Software shall not be used to promote, endorse or advertise any
Modified Version, except to acknowledge the contribution(s) of the
Copyright Holder(s) and the Author(s) or with their explicit written
permission.

5) The Font Software, modified or unmodified, in part or in whole,
must be distributed entirely under this license, and must not be
distributed under any other license. The requirement for fonts to
remain under this license does not apply to any document created
using the Font Software.

TERMINATION
This license becomes null and void if any of the above conditions are
not met.

DISCLAIMER
THE FONT SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND,
EXPRESS OR IMPLIED, INCLUDING BUT NOT LIMITED TO ANY WARRANTIES OF
MERCHANTABILITY, FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT
OF COPYRIGHT, PATENT, TRADEMARK, OR OTHER RIGHT. IN NO EVENT SHALL THE
COPYRIGHT HOLDER BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER LIABILITY,
INCLUDING ANY GENERAL, SPECIAL, INDIRECT, INCIDENTAL, OR CONSEQUENTIAL
DAMAGES, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING
FROM, OUT OF THE USE OR INABILITY TO USE THE FONT SOFTWARE OR FROM
OTHER DEALINGS IN THE FONT SOFTWARE.
```

</details>

El texto de la Apache-2.0 está en `/usr/share/licenses/quantum-shell/MaterialSymbols-LICENSE`, y el de la GPL-3.0 en [`LICENSE`](LICENSE).
