import QtQuick
import Quickshell.Io
import qs.services

// Guarda los cambios de Pantallas y de otras herramientas sin recargar Wayfire.
Item {
    id: root
    readonly property string screensKey: Wm.screens.map(s => s.name + ":" + s.width + "x" + s.height + "@" + s.x + "," + s.y).join(";")
    onScreensKeyChanged: debounce.restart()

    // El protocolo de energía también detecta DPMS cuando Qt conserva el monitor.
    Process {
        id: power
        command: ["wlopm"]
        stdout: StdioCollector { id: powerState }
        onExited: code => {
            if (code !== 0) return;
            const off = powerState.text.trim().split("\n").filter(l => /\s+off$/.test(l))
                                  .map(l => l.replace(/\s+off$/, ""));
            if (JSON.stringify(off) !== JSON.stringify(Wm.poweredOff)) Wm.poweredOff = off;
        }
    }
    Timer {
        interval: Wm.poweredOff.length ? 1000 : 10000
        running: true; repeat: true; triggeredOnStart: true
        onTriggered: power.running = true
    }

    // Al vencer el plazo de Wayfire, darle tiempo al compositor a aplicar DPMS.
    IpcHandler {
        target: "outputs"
        function refresh(): void { afterIdle.restart(); }
    }
    Timer { id: afterIdle; interval: 300; onTriggered: power.running = true }

    Process {
        id: save
        command: ["quantum-theme", "watch-outputs"]
    }
    // Un cambio solo de frecuencia no siempre avisa a Qt: cada 15 s se mira el modo actual con wlr-randr (liviano)
    // y solo si cambió se corre quantum-theme (Python), que guarda y coloca las salidas nuevas.
    property string modesKey: ""
    Process {
        id: probe
        command: ["sh", "-c", "wlr-randr 2>/dev/null | grep -E '^[^ ]|current|Enabled' | tr -s ' '"]
        stdout: StdioCollector {
            onStreamFinished: {
                const k = text.trim();
                if (k && k !== root.modesKey) {
                    const first = root.modesKey === "";
                    root.modesKey = k;
                    if (!first) debounce.restart();
                }
            }
        }
    }
    Timer { interval: 15000; repeat: true; running: true; onTriggered: probe.running = true }
    Timer {
        id: debounce
        interval: 2000
        running: true                 // una vez al iniciar (salidas nuevas a la derecha, cambios pendientes)
        onTriggered: { save.running = true; probe.running = true; }
    }
}
