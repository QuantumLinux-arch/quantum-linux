import QtQuick
import QtQuick.Shapes
import Quickshell
import Quickshell.Io
import Quickshell.Wayland
import qs.services
import qs.components

// Cortina del inicio de sesión (el último cuadro del arranque) hasta que el escritorio está listo.
Scope {
    id: root

    required property bool desktopReady       // el resto del shell ya cargó
    signal sessionStarted                     // la pantalla se fue: es el inicio de la sesión

    readonly property string marker: (Quickshell.env("XDG_RUNTIME_DIR") || "/tmp") + "/quantum-session-ready"
    property bool needed: false
    property bool checked: false
    property bool leaving: false
    property bool minTimePassed: false

    // Cortina del inicio de sesión: el último cuadro de la animación de arranque (el mismo que pone Wayfire con swaybg
    // apenas arranca) queda encima de todo mientras el escritorio se arma por partes; cuando ya pintó, se va de una vez
    // y el escritorio aparece entero. Solo al empezar la sesión (no si el shell se reinicia a mitad de ella).
    readonly property string frameImage: "/usr/share/quantum/arranque.png"
    readonly property bool showFrame: needed
    readonly property bool initialized: checked

    // ¿Es el inicio de la sesión? (si el marcador no existe)
    Process {
        running: true
        command: ["sh", "-c", "[ -e \"$1\" ]", "sh", root.marker]
        onExited: code => {
            root.needed = code !== 0 && !Quickshell.env("QUANTUM_NO_SPLASH");
            root.checked = true;
            if (!root.needed) Shell.sessionReady = true;
        }
    }
    Process { id: mark; command: ["sh", "-c", ": > \"$1\"", "sh", root.marker] }
    // la cortina de Wayfire (swaybg) se quita cuando la del shell ya está encima
    Process { id: dropCover; command: ["pkill", "-f", "swaybg -m fit -c 000000 -i /usr/share/quantum/arranque.png"] }

    // Respaldo si la ventana tarda en crearse.
    Timer { running: root.needed; interval: 12000; onTriggered: root.minTimePassed = true }
    Timer { running: root.initialized && root.needed && splashWindow.item !== null; interval: 300; onTriggered: root.minTimePassed = true }
    // espera a que el escritorio esté listo y un respiro para que la barra, el dock, los íconos y el fondo pinten
    Timer {
        running: root.needed && root.desktopReady && root.minTimePassed && !root.leaving
        interval: 900
        onTriggered: { if (!splashWindow.item) root.gone = true; root.leaving = true; mark.running = true; Shell.sessionReady = true; root.sessionStarted(); }
    }

    LazyLoader {
        id: splashWindow
        active: Wm.firstScreen !== null && root.needed && !root.gone
        PanelWindow {
            id: win
            screen: Wm.firstScreen
            WlrLayershell.layer: WlrLayer.Overlay
            WlrLayershell.namespace: "quantum-splash"
            WlrLayershell.keyboardFocus: WlrKeyboardFocus.None
            exclusionMode: ExclusionMode.Ignore
            anchors { top: true; bottom: true; left: true; right: true }
            color: "transparent"

            // aparece ya entera (reemplaza a la de swaybg sin parpadeo); al irse, un fundido corto
            property real fade: 1
            Connections { target: root; function onLeavingChanged() { if (root.leaving) win.fade = 0; } }
            Behavior on fade { NumberAnimation { duration: 380; easing.type: Easing.InOutCubic } }
            onFadeChanged: if (root.leaving && fade === 0) root.gone = true
            Timer { running: true; interval: 250; onTriggered: dropCover.running = true }

            Rectangle {
                anchors.fill: parent
                color: "black"
                opacity: win.fade
                Image {
                    anchors.fill: parent
                    source: "file://" + root.frameImage
                    fillMode: Image.PreserveAspectFit
                    asynchronous: false
                    cache: false
                }
            }
        }
    }
    onDesktopReadyChanged: if (!desktopReady && leaving) gone = true
    property bool gone: false
}
