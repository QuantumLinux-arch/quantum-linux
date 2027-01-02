//@ pragma UseQApplication
// Los íconos los elige quantum-shell-start (QS_ICON_THEME) según Personalizar; sin eso, qt6ct.
//@ pragma DefaultEnv QSG_RENDER_LOOP=threaded

import QtQuick
import Quickshell
import Quickshell.Io
import qs.services
import "modules"
import "modules/bar"
import "modules/launcher"
import "modules/emoji"
import "modules/controlcenter"
import "modules/dashboard"
import "modules/wallpapers"
import "modules/notifications"
import "modules/personalize"
import "modules/snap"
import "modules/island"
import "modules/gamemode"
import "modules/osd"
import "modules/session"
import "modules/welcome"
import "modules/whatsnew"
import "modules/lock"
import "modules/serpantium"
import "modules/desktop"
import "modules/nimbus"
import "modules/updates"
import "modules/editmode"

// Quantum Shell: el escritorio de Quantum Linux.
// Primero aparece la pantalla de carga (liviana) y el resto se carga de fondo, sin
// bloquear; cuando está todo listo, la pantalla se desvanece y aparece el escritorio.
ShellRoot {
    // Sin recarga en caliente al cambiar los archivos (solo en desarrollo): al actualizar quantum-shell
    // se recargaba todo a mitad de la sesión, volvía la bienvenida y la memoria subía a 1,5 GB.
    // Los cambios se aplican al reiniciar, como pide el aviso de actualización.
    settings.watchFiles: !!Quickshell.env("QUANTUM_DEV")

    // El bloqueo seguro, la vigilancia de salidas y la ventana normal de
    // Personalizar sobreviven incluso cuando desaparece el último monitor.
    Lock {}
    OutputsWatch {}
    BatteryWatch {}
    Personalize {}
    LazyLoader {
        id: emojiLoader
        EmojiPanel { onClosed: emojiLoader.active = false }
    }
    Connections {
        target: Shell
        function onEmojiOpenChanged(): void {
            if (Shell.emojiOpen)
                emojiLoader.active = true;
        }
    }
    Splash {
        id: splash
        desktopReady: desktop.item?.active ?? false
        onSessionStarted: {
            // respaldo: si quedó la cortina de Wayfire (swaybg), se quita
            Quickshell.execDetached(["pkill", "-f", "swaybg -m fit -c 000000 -i /usr/share/quantum/arranque.png"]);
            Sounds.play("startup");
            // apps de inicio que no deben competir con la carga del escritorio
            Quickshell.execDetached(["quantum-center", "--autostart"]);
            // si se dijo «Más tarde» en la bienvenida, se recuerda con una notificación (no insiste más)
            if (Settings.ui.welcomed) Quickshell.execDetached(["sh", "-c", "sleep 20; exec quantum-drivers --check"]);
        }
    }

    LazyLoader { active: Wm.firstScreen !== null && Settings.loaded && (!Settings.ui.welcomed || Shell.welcomeRequested); Welcome {} }
    IpcHandler {
        target: "welcome"
        function open(): void { if (Shell.welcome) Shell.welcome.show(); else Shell.welcomeRequested = true; }
        function close(): void { if (Shell.welcome) Shell.welcome.open = false; }
        function next(): void { if (Shell.welcome) Shell.welcome.step = Math.min(5, Shell.welcome.step + 1); }
        function advance(): void { if (Shell.welcome) Shell.welcome.advance(); }   // como Enter: toca la estrella / Continuar
        function move(d: int): void { if (Shell.welcome) Shell.welcome.moveChoice(d); }   // como las flechas: cambia la opción elegida
        function wallpaper(path: string): void { if (Shell.welcome) { Shell.welcome.lookTouched = true; Settings.set("appearance", "wallpaper", path); } }   // como tocar un fondo en el paso 3
        function step(n: int): void { if (Shell.welcome) Shell.welcome.step = Math.max(0, Math.min(5, n)); }
        function shell(id: string): void { if (Shell.welcome) Serp.choose(id, Shell.welcome.lookTouched, true); }
        function pick(id: string): void { if (Shell.welcome) Shell.welcome.pick(id); }
    }

    LazyLoader {
        id: desktop
        // espera a saber si va la cortina del inicio: así la cortina aparece antes que el fondo y la barra
        active: Wm.firstScreen !== null && splash.initialized
        LazyLoader {
            activeAsync: true
            Scope {
                Background {}
                // íconos del escritorio: los de Quantum, o los de Aurora (ver Parts: se pueden mezclar)
                LazyLoader { active: Parts.desk !== "aurora"; DesktopIcons {} }   // (los íconos se ocultan con appearance.desktopIcons; el clic derecho sigue)
                // La barra de arriba y el dock salen de Parts: los del estilo, o mezclados (Personalizar → Estilos → Mezclar)
                LazyLoader { active: Parts.top === "caelestial"; Scope { Bar {} DashboardZone {} } }
                // Nimbus: píldoras arriba (la del centro se vuelve el panel)
                LazyLoader { active: Parts.top === "nimbus"; NimbusBar {} }
                LazyLoader { active: Parts.top === "serpantium"; Scope { SerpBar {} SerpPanels {} SerpLauncher {} } }
                // abajo: el dock de Quantum (con los colores del estilo de arriba)
                LazyLoader { active: Parts.dock === "quantum"; Dock {} }
                Popups {}
                Osd {}
                Launcher {}
                ControlCenter {}
                Dashboard {}
                WallpaperPicker {}
                SessionMenu {}
                SnapLayouts {}
                LazyLoader { active: !Aurora.bar; Island {} }   // con la barra de Aurora no hay isla
                GameModeFx {}
                CursorTrail {}
                LazyLoader { active: Shell.editMode; EditMode {} }   // «Editar escritorio» (clic derecho)
                // Novedades: una vez, después de actualizar a una versión nueva y reiniciar
                LazyLoader { active: Settings.ui.welcomed; WhatsNew {} }
                IpcHandler {
                    target: "whatsnew"
                    function open(): void { if (Shell.whatsNew) Shell.whatsNew.show(); }
                    function unwrap(): void { if (Shell.whatsNew) Shell.whatsNew.unwrap(); }
                }
                // el aviso de reinicio solo existe cuando hace falta reiniciar
                LazyLoader { active: Updates.rebootNeeded; RebootPrompt {} }
            }
        }
    }
}
