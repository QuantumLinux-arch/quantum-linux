# Créditos

Quantum Linux usa y se apoya en el trabajo de muchas personas. Este archivo les da su crédito.

El detalle de qué archivos son, cuánto coinciden y los textos de las licencias está en [`CODIGO-DE-TERCEROS.md`](CODIGO-DE-TERCEROS.md).

## Código incluido en este repositorio

| Quién | Qué hizo | Dónde se usa | Licencia |
|---|---|---|---|
| **Rickky ([0-ss](https://github.com/0-ss))** | Creó [MacShell](https://github.com/0-ss/MacShell) | Es la base del estilo Aurora | MIT |
| **vSuol ([vsoultann](https://github.com/vsoultann))** y los [demás colaboradores](https://github.com/0-ss/MacShell/graphs/contributors) | Colaboraron en MacShell | Estilo Aurora | MIT |
| **Interactive proyects** | Adaptó MacShell a Quantum | Estilo Aurora | — |
| **Iliya Bozhinov** y los [colaboradores de Wayfire](https://github.com/WayfireWM/wayfire/graphs/contributors) | Complementos `decoration` e `invert` de [Wayfire](https://wayfire.org/) | Bordes de ventana y filtro de saturación | MIT |
| **Giulio Camuffo** y **Simon Ser** | Protocolo `wlr-gamma-control` | Luz nocturna y ajustes de color | Permisiva, tipo MIT |
| **Equipo de [Calamares](https://codeberg.org/Calamares/calamares)** | Instalador y sus ajustes de fábrica | Instalador de Quantum | GPL-3.0-or-later |
| **Colaboradores de [archiso](https://gitlab.archlinux.org/archlinux/archiso)** | Perfil `releng` | Base para crear la ISO | GPL-3.0-or-later |
| **Colaboradores de [shim](https://github.com/rhboot/shim)** y **Fedora** | Arranque seguro ya firmado | `quantum-secureboot` | BSD-2-Clause |
| **GitHub** | Datos de emojis de [gemoji](https://github.com/github/gemoji) | Estilo Aurora | MIT |

## AnuraOS

**Equipo de [AnuraOS](https://web.anuraos.workers.dev)** (GPL-3.0-or-later).

Hay código de Quantum que coincide con el de AnuraOS en estas partes:

- el módulo que instala las apps y la pantalla para elegirlas;
- los estilos de sonido y los perfiles de uso;
- el medidor de procesador y memoria, y el estado de la red;
- los íconos del escritorio y los diseños de ventanas.

Coinciden funciones, mensajes y comentarios, así que no es casualidad: esas partes tienen un origen común. **Lo que falta saber es la dirección**, es decir, cuál de los dos lo escribió primero o si ambos partieron de una misma fuente. El crédito queda puesto mientras se aclara. El código está en la [sección 10](CODIGO-DE-TERCEROS.md#10-coincidencias-con-anuraos) del otro archivo.

## Inspiración

Estos proyectos inspiraron estilos de Quantum. En la comparación no apareció código copiado de ellos.

| Quién | Proyecto | Qué inspiró |
|---|---|---|
| **[ilyamiro](https://github.com/ilyamiro)** y colaboradores | [Serpantinum](https://github.com/ilyamiro/serpantinum) | Serpantium |
| **[soramanew](https://github.com/soramanew)** y colaboradores | [Caelestia Shell](https://github.com/caelestia-dots/shell) | Caelestial |

## Ilustraciones

| Artista | Obra | Dónde se usa |
|---|---|---|
| **ryota (ry_o_ta)** | Dibujo de Beatrice, 2016 (Pixiv 59187847, ya no disponible) | Fondo `beako.jpg` hasta la ISO 3.0. Ya se retiró |
| **kanmimi (かんみみ)** | [«ベアトリスちゃんのおでこ»](https://www.pixiv.net/artworks/56833463), 2016 | Foto de usuario por defecto de la ISO 3.0. Falta reemplazarla |

Beatrice es un personaje de *Re:Zero*, de **Tappei Nagatsuki**, publicado por **KADOKAWA**.

> Nombrar a los artistas no reemplaza su permiso. Por eso estas imágenes se están retirando.

## Fuentes

| Quién | Fuente | Licencia |
|---|---|---|
| **Laurids Kern** | [Open Runde](https://github.com/lauridskern/open-runde), derivada de Inter | OFL-1.1 |
| **The Inter Project Authors** | [Inter](https://github.com/rsms/inter) | OFL-1.1 |
| **Google** | [Material Symbols](https://github.com/google/material-design-icons) | Apache-2.0 |

## Temas de íconos

| Quién | Tema |
|---|---|
| **[vinceliuice](https://github.com/vinceliuice)** | Colloid, Fluent, Tela y WhiteSur |
| **[EliverLara](https://github.com/EliverLara)** | Candy |
| **[Papirus Development Team](https://github.com/PapirusDevelopmentTeam)** | Papirus |

## Recetas del AUR

| Receta | Quién la mantiene o colaboró, según el archivo |
|---|---|
| `calamares` | Rustmilian |
| `candy-icons-git` | Darvin Delgado |
| `ckbcomp` | Chaotic-AUR, Nissar Chababy y Jeroen Bollen |
| `colloid-icon-theme` | Trumpetrespas y Mark Wagie |
| `fluent-icon-theme` | ShinKouyo y colaboradores de Arch Linux |
| `tela-icon-theme` | Mark Wagie |
| `whitesur-icon-theme` | Misaka13514, Kaizhao Zhang y Nico |
| `yay-bin` | Jguer, también autor de [yay](https://github.com/Jguer/yay) |

## Librerías de «Pasar a Quantum.exe»

| Proyecto | Librerías |
|---|---|
| [egui](https://github.com/emilk/egui), de Emil Ernerfeldt y colaboradores | eframe, egui |
| [gfx-rs](https://github.com/gfx-rs/wgpu) | wgpu |
| [image-rs](https://github.com/image-rs/image) | image |
| [Serde](https://github.com/serde-rs/serde) | serde, serde_json |
| [RustCrypto](https://github.com/RustCrypto) | sha2, sha-crypt |
| [Rust Random](https://github.com/rust-random/rand) | rand |
| [BurntSushi](https://github.com/BurntSushi/walkdir) | walkdir |
| [Alex Crichton](https://github.com/alexcrichton/filetime) | filetime |
| [algesten](https://github.com/algesten/ureq) | ureq |
| [gentoo90](https://github.com/gentoo90/winreg-rs) | winreg |
| [Microsoft](https://github.com/microsoft/windows-rs) | windows-sys |
| [nabijaczleweli](https://github.com/nabijaczleweli/rust-embed-resource) | embed-resource (solo al compilar) |

Estas librerías usan otras a su vez. La lista completa, con sus licencias, está en [`Pasar a Quantum - licencias.txt`](packages/quantum-migrate/files/Pasar%20a%20Quantum%20-%20licencias.txt).

## Juegos

Las portadas, capturas, nombres y logos pertenecen a sus dueños. Quantum los muestra para identificar cada juego. Que aparezcan aquí no significa que sus dueños apoyen el proyecto.

<details>
<summary>Juegos de Steam (21)</summary>

| Juego | De quién es |
|---|---|
| [Counter-Strike 2](https://store.steampowered.com/app/730) | Valve |
| [Dota 2](https://store.steampowered.com/app/570) | Valve |
| [Marvel Rivals](https://store.steampowered.com/app/2767030) | NetEase Games |
| [Warframe](https://store.steampowered.com/app/230410) | Digital Extremes |
| [Overwatch 2](https://store.steampowered.com/app/2357570) | Blizzard Entertainment, Inc. |
| [eFootball](https://store.steampowered.com/app/1665460) | KONAMI |
| [THE FINALS](https://store.steampowered.com/app/2073850) | Embark Studios |
| [Team Fortress 2](https://store.steampowered.com/app/440) | Valve |
| [Path of Exile](https://store.steampowered.com/app/238960) | Grinding Gear Games |
| [Brawlhalla](https://store.steampowered.com/app/291550) | Blue Mammoth Games (desarrollo), Ubisoft (publicación) |
| [Stumble Guys](https://store.steampowered.com/app/1677740) | Scopely |
| [War Thunder](https://store.steampowered.com/app/236390) | Gaijin Entertainment (desarrollo), Gaijin Network Ltd (publicación) |
| [World of Tanks](https://store.steampowered.com/app/1407200) | Wargaming Group Limited |
| [NARAKA: BLADEPOINT](https://store.steampowered.com/app/1203220) | 24 Entertainment (desarrollo), NetEase Games (publicación) |
| [Halo Infinite (multijugador)](https://store.steampowered.com/app/1240440) | 343 Industries (desarrollo), Xbox Game Studios (publicación) |
| [SMITE 2](https://store.steampowered.com/app/2437170) | Titan Forge Games (desarrollo), Hi-Rez Studios (publicación) |
| [Once Human](https://store.steampowered.com/app/2139460) | Starry Studio (desarrollo), Starry Studio, NetEase Games (publicación) |
| [Trackmania](https://store.steampowered.com/app/2225070) | Nadeo (desarrollo), Ubisoft (publicación) |
| [Yu-Gi-Oh! Master Duel](https://store.steampowered.com/app/1449850) | KONAMI |
| [MARVEL SNAP](https://store.steampowered.com/app/1997040) | Second Dinner Studios, Inc. |
| [Unturned](https://store.steampowered.com/app/304930) | Smartly Dressed Games |

</details>

<details>
<summary>Juegos y programas de Flathub (18)</summary>

| Juego | De quién es | Licencia según Flathub |
|---|---|---|
| [Roblox](https://flathub.org/apps/org.vinegarhq.Sober) | Roblox Corporation (juego); VinegarHQ y colaboradores de Sober (programa) | Sober no es software libre |
| [Minecraft (Java)](https://flathub.org/apps/org.prismlauncher.PrismLauncher) | Mojang Studios (juego); colaboradores de Prism Launcher (programa) | GPL-3.0-only |
| [SuperTuxKart](https://flathub.org/apps/net.supertuxkart.SuperTuxKart) | SuperTuxKart Team | GPL-3.0+ |
| [Luanti](https://flathub.org/apps/org.luanti.luanti) | Luanti Team | LGPL-2.1+, CC-BY-SA-3.0, MIT, Apache-2.0 |
| [osu!](https://flathub.org/apps/sh.ppy.osu) | ppy Pty Ltd | MIT el código; sus recursos tienen otra licencia |
| [Sonic Robo Blast 2 Kart](https://flathub.org/apps/org.srb2.SRB2Kart) | Kart Krew | GPL-2.0+ |
| [Sonic Robo Blast 2](https://flathub.org/apps/org.srb2.SRB2) | Sonic Team Junior | GPL-2.0+ |
| [0 A.D.](https://flathub.org/apps/com.play0ad.zeroad) | Wildfire Games | GPL-2.0+, CC-BY-SA |
| [OpenRA](https://flathub.org/apps/net.openra.OpenRA) | The OpenRA Developers | GPL-3.0 |
| [Xonotic](https://flathub.org/apps/org.xonotic.Xonotic) | Team Xonotic | GPL-3.0-or-later |
| [Veloren](https://flathub.org/apps/net.veloren.airshipper) | The Veloren Team | GPL-3.0-or-later |
| [Mindustry](https://flathub.org/apps/com.github.Anuken.Mindustry) | Anuken et al. | GPL-3.0 |
| [OpenTTD](https://flathub.org/apps/org.openttd.OpenTTD) | The OpenTTD team | GPL-2.0-only |
| [Battle for Wesnoth](https://flathub.org/apps/org.wesnoth.Wesnoth) | The Battle for Wesnoth Project | GPL-2.0-or-later |
| [Hedgewars](https://flathub.org/apps/org.hedgewars.Hedgewars) | Hedgewars Project | GPL-2.0 |
| [Warzone 2100](https://flathub.org/apps/net.wz2100.wz2100) | Warzone 2100 Project | GPL-2.0-or-later |
| [SuperTux](https://flathub.org/apps/org.supertuxproject.SuperTux) | The SuperTux Team | GPL-3.0-or-later |
| [Endless Sky](https://flathub.org/apps/io.github.endless_sky.endless_sky) | Michael Zahniser | GPL-3.0-or-later |

</details>

Los logos de las demás apps que aparecen en el instalador y en Centro Quantum también son de sus dueños.

## La base del sistema

Quantum no existiría sin estos proyectos, que se instalan como paquetes:

- **[Arch Linux](https://archlinux.org/)** y quienes mantienen sus paquetes y el AUR
- **[CachyOS](https://cachyos.org/)**, por el kernel de la ISO 3.0
- **[Wayfire](https://wayfire.org/)**, que maneja las ventanas
- **[Quickshell](https://quickshell.org/)**, de outfoxxed y colaboradores, con el que está hecha la interfaz
- **[matugen](https://github.com/InioX/matugen)**, de InioX y colaboradores, que saca los colores del fondo
- **[adw-gtk3](https://github.com/lassekongo83/adw-gtk3)**, de lassekongo83
- **[Waydroid](https://waydro.id/)**, para las apps de Android
- **[Flathub](https://flathub.org/)** y **[Flatpak](https://flatpak.org/)**

## ¿Falta alguien?

Si tu trabajo está en Quantum y no apareces, o prefieres que se quite, abre un *issue* en este repositorio. Esta lista se hizo el 1 de enero de 2027 y puede tener omisiones.
