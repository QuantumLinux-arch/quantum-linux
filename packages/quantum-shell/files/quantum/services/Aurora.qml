pragma Singleton

import QtQuick
import Quickshell
import Quickshell.Io

// Aurora: el quinto shell de Quantum. Barra de menú arriba, dock de cristal abajo, Launchpad, Spotlight,
// centro de control y widgets. Basado en MacShell de 0-ss (Rickky, licencia MIT) y adaptado a Quantum
// por Interactive proyects. Corre como un proceso aparte (qs -c aurora) que lanza este servicio; Quantum
// Shell sigue a cargo del fondo, las notificaciones, la pantalla de bloqueo, Personalizar y la bienvenida.
Singleton {
    id: root

    // corre si alguna parte es de Aurora (barra, dock o íconos del escritorio; ver Parts)
    readonly property bool on: Settings.loaded && Parts.auroraParts.length > 0
    readonly property bool bar: on && Parts.top === "aurora"      // Spotlight y el centro de control son de su barra
    readonly property string parts: Parts.auroraParts.join(",")

    function call(target: string, fn: string): void {
        Quickshell.execDetached(["qs", "-c", "aurora", "ipc", "call", target, fn]);
    }

    // El proceso de Aurora: si se cae, vuelve a abrirse a los 2 s (mientras Aurora siga elegido)
    property bool waiting: false
    Process {
        id: proc
        running: root.on && !root.waiting
        // si quedó uno de antes (por ejemplo, tras reiniciar Quantum Shell), se cierra primero
        command: ["sh", "-c", "pkill -f '^qs -c aurora$'; sleep 0.3; exec env QUANTUM_AURORA=1 QUANTUM_AURORA_PARTS=\"$1\" qs -c aurora", "sh", root.parts]
        onExited: if (root.on) { root.waiting = true; retry.restart(); }
    }
    Timer { id: retry; interval: 2000; onTriggered: root.waiting = false }
    // al volver a otro shell, Aurora se cierra
    onOnChanged: if (!on) Quickshell.execDetached(["pkill", "-f", "^qs -c aurora$"])
    // si cambian las partes de Aurora que se usan, se reabre con las nuevas
    onPartsChanged: if (on) { waiting = true; retry.restart(); Quickshell.execDetached(["pkill", "-f", "^qs -c aurora$"]); }
}
