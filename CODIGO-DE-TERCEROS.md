# Código y recursos de terceros

Este archivo reúne las partes de este repositorio que vienen de otros proyectos o que coinciden con ellos: de dónde son, qué licencia tienen y en qué archivos están.

- **Revisado:** commit `a1019b0967` de esta rama, el 1 de enero de 2027.
- **Cómo:** se comparó línea por línea con el código público de cada proyecto, sin contar espacios ni líneas muy cortas. Los números de línea son de ese commit.
- **Después de la revisión:** se quitaron el fondo `beako.jpg`, los logos de ejemplo, las portadas de juegos y el buscador de letras de Genius. También se agregaron las licencias que faltaban y se fechó el código que coincide con AnuraOS. Esa parte se volvió a revisar el 2 de enero, porque AnuraOS cambió su código.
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
| [Coincidencias con AnuraOS](#10-coincidencias-con-anuraos) | **Quantum**; AnuraOS lo adaptó | GPL-3.0-or-later en los dos | No es código de terceros |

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

[AnuraOS](https://web.anuraos.workers.dev) es otra distro basada en Arch y CachyOS, con licencia GPL-3.0-or-later. Antes se llamaba RanitaxOS. Al comparar su código con el de este repositorio aparecen partes que coinciden. Las rutas y líneas de AnuraOS son de su commit [`b9d1a7e`](https://github.com/riiisitass/AnuraOS/commit/b9d1a7e29c520cc03fc169a32662cb281c3df796), del 2 de enero de 2027.

> **De dónde viene.** Estas partes pasaron de Quantum a AnuraOS. Su primera versión, que se llamaba RanitaxOS, lo decía en su propio `CREDITOS.md`: «La interfaz de RanitaxOS es una copia adaptada de Quantum Shell», con el commit [`e59154a`](https://github.com/QuantumLinux-arch/quantum-linux/commit/e59154a). También nombraba la pantalla «Tus apps», su módulo de instalación y los perfiles. Está en la ISO [`ranitaxos-2026.12.09-v1.1`](https://sourceforge.net/projects/ranitaxos/files/), en `/usr/share/doc/ranitax-interfaz/`.
>
> **Licencia.** Quantum usa GPL-3.0-or-later, que permite hacerlo si se conservan los avisos y se indican los cambios. RanitaxOS daba el crédito. El 2 de enero de 2027, AnuraOS ya había reescrito [el instalador de apps](#108-partes-que-anuraos-ya-reescribió). El resto seguía en su repositorio, sin mencionar a Quantum.

Las fechas coinciden con eso. Todo aparece en Quantum entre tres y siete semanas antes:

| Parte | En Quantum | En AnuraOS |
|---|---|---|
| Módulo que instala las apps | 30 oct 2026, [`461921e`](https://github.com/QuantumLinux-arch/quantum-linux/commit/461921e) | 21 dic 2026, [`5312acc`](https://github.com/riiisitass/AnuraOS/commit/5312accf32c39a41efdd83c68a27e0b846029e6b) |
| Pantalla para elegir apps y sus descripciones | 30 oct 2026, [`37e9a85`](https://github.com/QuantumLinux-arch/quantum-linux/commit/37e9a85) y [`8bd4910`](https://github.com/QuantumLinux-arch/quantum-linux/commit/8bd4910) | 12 dic 2026, [`67a01d9`](https://github.com/riiisitass/AnuraOS/commit/67a01d9abd9c5c86cc2075a089d1b99e1de5f6fe) |
| Estilos de sonido | 31 oct 2026, [`efb32cc`](https://github.com/QuantumLinux-arch/quantum-linux/commit/efb32cc) | 12 dic 2026, [`15ced65`](https://github.com/riiisitass/AnuraOS/commit/15ced65f499623b8806c833e6c5d1d386384d64e) |
| Perfiles de uso | 13 nov 2026, paquete `quantum-shell-1.0.0-71` | 12 dic 2026, [`15ced65`](https://github.com/riiisitass/AnuraOS/commit/15ced65f499623b8806c833e6c5d1d386384d64e) |
| Procesador, memoria y red | 30 oct 2026, [`37e9a85`](https://github.com/QuantumLinux-arch/quantum-linux/commit/37e9a85) | 12 dic 2026, [`2da36e3`](https://github.com/riiisitass/AnuraOS/commit/2da36e3c2d3cd5ece09635191b9798dd6abcd3d2) y [`99791fe`](https://github.com/riiisitass/AnuraOS/commit/99791fe3f5c1a61675e3eae763f5459638062d2b) |
| Íconos del escritorio | 7 y 19 nov 2026, paquetes `quantum-shell` 51 y 84 | 15 dic 2026, [`9081764`](https://github.com/riiisitass/AnuraOS/commit/908176489646d8b81ccaf6fffc6ffd009ac46dd3) |
| Diseños de ventanas | 1 nov 2026, [`93089c5`](https://github.com/QuantumLinux-arch/quantum-linux/commit/93089c5) | 22 dic 2026, [`c35d007`](https://github.com/riiisitass/AnuraOS/commit/c35d0076c816c251ccf8852af92248f3d6f90a3a) |

La revisión del 1 de enero encontró 151 líneas, contando las que AnuraOS ya reescribió. De ellas, 150 se pudieron fechar, y **las 150 aparecen antes en Quantum**. La primera pantalla de apps de AnuraOS tiene 149 de sus 236 líneas iguales a la versión de Quantum del 30 de octubre, y 95 iguales a las de diciembre.

Las fechas de Quantum son las que puso GitHub al recibir cada commit o paquete de [`quantum-repo`](https://github.com/QuantumLinux-arch/quantum-repo/releases). Las de AnuraOS son las de sus propios commits, que puede fijar quien los crea. Todas están en hora UTC. El repositorio de AnuraOS se volvió a crear el 2 de enero de 2027 con el historial rehecho, así que los enlaces apuntan a los commits nuevos.

| Parte | Nivel | Qué coincide |
|---|---|---|
| [10.1 Estilos de sonido](#101-estilos-de-sonido) | Fuerte | 8 estilos en el mismo orden, con textos casi iguales |
| [10.2 Perfiles de uso](#102-perfiles-de-uso) | Media | Las mismas 3 opciones en el mismo orden |
| [10.3 Procesador y memoria](#103-procesador-y-memoria) | Media | Mismos cálculos y nombres |
| [10.4 Estado de la red](#104-estado-de-la-red) | Media | Mismas propiedades en el mismo orden |
| [10.5 Íconos del escritorio](#105-íconos-del-escritorio) | Media | Mismo método para buscar una casilla libre |
| [10.6 Diseños de ventanas](#106-diseños-de-ventanas) | Media | 5 de 6 diseños, en el mismo orden |
| [10.7 Detalles sueltos](#107-detalles-sueltos) | Menor | Una animación y 3 nombres de archivo |
| [10.8 Partes que AnuraOS ya reescribió](#108-partes-que-anuraos-ya-reescribió) | Resuelto casi todo | Instalador de apps |

Los bloques muestran **el código de este repositorio** que coincide: 9 líneas idénticas y 29 casi iguales. El número es la línea, `=` marca una línea idéntica, `~` una casi igual y `…` un salto. El nivel es una valoración, no una medida exacta.

### 10.1 Estilos de sonido

Quantum: [`Sounds.qml`](packages/quantum-shell/files/quantum/services/Sounds.qml) · AnuraOS: [`Setup.qml:694-697`](https://github.com/riiisitass/AnuraOS/blob/b9d1a7e29c520cc03fc169a32662cb281c3df796/shell/modules/setup/Setup.qml#L694-L697). Los archivos de audio no son los mismos.

| Quantum | Línea | AnuraOS | Línea |
|---|---|---|---|
| **Quantum:** Campanas de cristal suaves. El de siempre. | 19 | **Original:** Campanas de cristal suaves. | 694 |
| **Cristal:** Campanitas brillantes y claras. | 20 | **Cristal:** Campanas brillantes y claras. | 694 |
| **Zen:** Kalimba y madera: tranquilo y suave. | 21 | **Zen:** Kalimba y madera, tono sereno. | 695 |
| **Espacial:** Sintetizadores con eco, como en el espacio. | 22 | **Espacial:** Sintetizadores con eco. | 695 |
| **Mínimo:** Toques cortitos que casi no se notan. | 23 | **Mínimo:** Toques cortos y sutiles. | 696 |
| **Burbujas:** Burbujas de agua, divertido. | 24 | **Burbujas:** Burbujas de agua, tono ligero. | 696 |
| **Piano:** Notas de piano. | 25 | **Piano:** Notas de piano suaves. | 697 |
| **Synthwave:** Ochentero y con energía. | 26 | **Synthwave:** Estilo ochentero y enérgico. | 697 |

### 10.2 Perfiles de uso

Los dos ofrecen **Trabajo y estudio**, **Gaming**, **Completo**, en ese orden. Quantum: [`Profiles.qml`](packages/quantum-shell/files/quantum/services/Profiles.qml), líneas 19, 24, 28. AnuraOS: [`Personalizar.qml:1055`](https://github.com/riiisitass/AnuraOS/blob/b9d1a7e29c520cc03fc169a32662cb281c3df796/shell/modules/apps/Personalizar.qml#L1055).

### 10.3 Procesador y memoria

<details>
<summary>Procesador: 1 línea idéntica y 7 casi iguales</summary>

Quantum: [`SysInfo.qml:45-60`](packages/quantum-shell/files/quantum/services/SysInfo.qml#L45-L60) · AnuraOS: [`SystemStatus.qml:620-631`](https://github.com/riiisitass/AnuraOS/blob/b9d1a7e29c520cc03fc169a32662cb281c3df796/shell/services/SystemStatus.qml#L620-L631)

```text
  46 ~         path: "/proc/stat"
  47 =         onLoaded: {
  48 ~             const f = text().split("\n")[0].trim().split(/\s+/).slice(1).map(Number);
          …
  50 ~             const total = f.reduce((a, b) => a + b, 0);
  51 ~             if (root._prev) {
  52 ~                 const dt = total - root._prev.total, di = idle - root._prev.idle;
          …
  55 ~                     root.cpuHistory = root.cpuHistory.concat([root.cpu]).slice(-30);
  56 =                 }
          …
  58 ~             root._prev = { total, idle };
  59 =         }
  60 =     }
```

</details>

<details>
<summary>Memoria: 1 línea idéntica y 4 casi iguales</summary>

Quantum: [`SysInfo.qml:63-76`](packages/quantum-shell/files/quantum/services/SysInfo.qml#L63-L76) · AnuraOS: [`SystemStatus.qml:633-642`](https://github.com/riiisitass/AnuraOS/blob/b9d1a7e29c520cc03fc169a32662cb281c3df796/shell/services/SystemStatus.qml#L633-L642)

```text
  64 ~         path: "/proc/meminfo"
  65 =         onLoaded: {
  66 ~             const v = {};
          …
  73 ~             root.ramTotalGb = total / 1048576;
  74 ~             root.ramUsedGb = (total - avail) / 1048576;
  75 =         }
  76 =     }
```

</details>

### 10.4 Estado de la red

<details>
<summary>Estado de la red: 2 líneas idénticas y 4 casi iguales</summary>

Quantum: [`Net.qml:15-21`](packages/quantum-shell/files/quantum/services/Net.qml#L15-L21) · AnuraOS: [`SystemStatus.qml:18-27`](https://github.com/riiisitass/AnuraOS/blob/b9d1a7e29c520cc03fc169a32662cb281c3df796/shell/services/SystemStatus.qml#L18-L27)

```text
  15 ~     readonly property var devices: Networking.devices.values
  16 ~     readonly property var wifiDevice: devices.find(d => d.type === DeviceType.Wifi) ?? null
  17 ~     readonly property bool wired: devices.some(d => d.type === DeviceType.Wired && d.connected)
  18 =     readonly property bool wifiEnabled: Networking.wifiEnabled
  19 ~     readonly property var wifi: wifiDevice?.networks.values.find(n => n.connected) ?? null
          …
  21 =     readonly property bool online: wired || wifi !== null
```

</details>

### 10.5 Íconos del escritorio

<details>
<summary>Ubicar los íconos: 0 líneas idénticas y 3 casi iguales</summary>

Quantum: [`Desktop.qml:68-82`](packages/quantum-shell/files/quantum/services/Desktop.qml#L68-L82) · AnuraOS: [`DesktopIcons.qml:120-135`](https://github.com/riiisitass/AnuraOS/blob/b9d1a7e29c520cc03fc169a32662cb281c3df796/shell/modules/desktop/DesktopIcons.qml#L120-L135)

```text
  73 =         }
  74 ~         let k = 0;
          …
  77 ~             while (used[Math.floor(k / rows) + "," + (k % rows)]) k++;
          …
  81 ~         return out;
  82 =     }
```

</details>

<details>
<summary>Mover íconos: 1 línea idéntica y 2 casi iguales</summary>

Quantum: [`Desktop.qml:185-194`](packages/quantum-shell/files/quantum/services/Desktop.qml#L185-L194) · AnuraOS: [`DesktopIcons.qml:151-166`](https://github.com/riiisitass/AnuraOS/blob/b9d1a7e29c520cc03fc169a32662cb281c3df796/shell/modules/desktop/DesktopIcons.qml#L151-L166)

```text
 189 =         for (const n of names) {
 190 ~             while (used[Math.floor(k / rows) + "," + (k % rows)] && k < cols * rows * 4) k++;
 191 ~             s[n] = [Math.floor(k / rows), k % rows]; used[s[n][0] + "," + s[n][1]] = true; k++;
 192 =         }
          …
 194 =     }
```

</details>

### 10.6 Diseños de ventanas

<details>
<summary>Diseños de ventanas: 1 línea idéntica y 6 casi iguales</summary>

Quantum: [`SnapLayouts.qml:15-23`](packages/quantum-shell/files/quantum/modules/snap/SnapLayouts.qml#L15-L23) · AnuraOS: [`SnapPicker.qml:27-35`](https://github.com/riiisitass/AnuraOS/blob/b9d1a7e29c520cc03fc169a32662cb281c3df796/shell/modules/popovers/SnapPicker.qml#L27-L35)

```text
  15 ~     // [fx, fy, fw, fh] en fracciones del área útil de la pantalla
  16 =     readonly property var layouts: [
  17 ~         [[0, 0, 0.5, 1], [0.5, 0, 0.5, 1]],
  18 ~         [[0, 0, 0.66, 1], [0.66, 0, 0.34, 1]],
  19 ~         [[0, 0, 0.333, 1], [0.333, 0, 0.334, 1], [0.667, 0, 0.333, 1]],
  20 ~         [[0, 0, 0.5, 1], [0.5, 0, 0.5, 0.5], [0.5, 0.5, 0.5, 0.5]],
  21 ~         [[0, 0, 0.5, 0.5], [0.5, 0, 0.5, 0.5], [0, 0.5, 0.5, 0.5], [0.5, 0.5, 0.5, 0.5]],
          …
  23 =     ]
```

</details>

### 10.7 Detalles sueltos

<details>
<summary>Rebote del ícono al abrir una app: 3 líneas idénticas y 3 casi iguales</summary>

Quantum: [`Taskbar.qml:138-145`](packages/quantum-shell/files/quantum/modules/bar/Taskbar.qml#L138-L145) · AnuraOS: [`Dock.qml:483-492`](https://github.com/riiisitass/AnuraOS/blob/b9d1a7e29c520cc03fc169a32662cb281c3df796/shell/modules/dock/Dock.qml#L483-L492)

```text
 138 =                 // rebote mientras la app abre
 139 ~                 SequentialAnimation on anchors.verticalCenterOffset {
          …
 141 =                     loops: Animation.Infinite
 142 =                     alwaysRunToEnd: true
 143 ~                     NumberAnimation { to: -9; duration: 260; easing.type: Easing.OutQuad }
 144 ~                     NumberAnimation { to: -2; duration: 300; easing.type: Easing.OutBounce }
 145 =                 }
```

</details>

Estos archivos del modo en vivo se llaman igual en los dos. Quantum los borra en [`cleanup-live`](packages/quantum-settings/files/installer/cleanup-live) y AnuraOS en [`post-install`](https://github.com/riiisitass/AnuraOS/blob/b9d1a7e29c520cc03fc169a32662cb281c3df796/pkgs/anura-installer/root/usr/lib/anura/installer/post-install#L12-L14):

| Archivo | Línea en Quantum | Línea en AnuraOS |
|---|---|---|
| `10-liveuser` | 9 | 12 |
| `49-liveuser.rules` | 11 | 13 |
| `00-live-autologin.conf` | 10 | 14 |

### 10.8 Partes que AnuraOS ya reescribió

AnuraOS reescribió estos dos archivos el 2 de enero de 2027, en [`9aebd2f`](https://github.com/riiisitass/AnuraOS/commit/9aebd2fe1e02b164a5d4acc54abed24762bf05a5). De las 113 líneas que coincidían, 69 ya no están, 26 se parecen y 18 siguen igual. Casi todas esas 18 son genéricas, como `break` o `return False`.

| Parte | En Quantum | AnuraOS antes | AnuraOS ahora | Qué queda |
|---|---|---|---|---|
| Módulo que instala las apps | [`main.py`](packages/quantum-calamares-config/files/modules/quantumapps/main.py) | [`ca935d6`](https://github.com/riiisitass/AnuraOS/blob/ca935d6941c89c2be1c1073d6bd6ed764317eff8/pkgs/anura-installer/root/usr/lib/calamares/modules/anuraapps/main.py) | [`main.py`](https://github.com/riiisitass/AnuraOS/blob/b9d1a7e29c520cc03fc169a32662cb281c3df796/pkgs/anura-installer/root/usr/lib/calamares/modules/anuraapps/main.py) | El mismo método y algunas líneas parecidas |
| Pantalla para elegir apps | [`quantum-apps.qml`](packages/quantum-calamares-config/files/branding/quantum/quantum-apps.qml) | [`6f01ddd`](https://github.com/riiisitass/AnuraOS/blob/6f01ddd27b11bf2aca3c539b2719f3fc111bfe42/system/calamares/branding/anura-glass/tus-apps.qml) | [`tus-apps.qml`](https://github.com/riiisitass/AnuraOS/blob/b9d1a7e29c520cc03fc169a32662cb281c3df796/system/calamares/branding/anura-glass/tus-apps.qml) | 2 de las 18 descripciones idénticas: «PlayStation 2» y «Nintendo DS» |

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
