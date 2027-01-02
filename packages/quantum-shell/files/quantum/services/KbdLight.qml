pragma Singleton

import QtQuick
import Quickshell
import Quickshell.Io

// Luz del teclado (brightnessctl, dispositivos «*::kbd_backlight» de los notebooks). Si el PC no tiene,
// `available` queda en false y no se muestra nada. Los colores RGB dependen de cada marca: aquí solo brillo.
Singleton {
    id: root

    property bool available: false
    property string device: ""
    property int level: 0                 // nivel actual (0 = apagada)
    property int maxLevel: 0              // muchos teclados tienen 2 o 3 niveles; otros, 100 o 255

    function set(l: int): void {
        if (!available) return;
        level = Math.max(0, Math.min(maxLevel, l));
        setProc.command = ["brightnessctl", "-d", device, "set", String(level)];
        setProc.running = true;
    }
    // un toque: el siguiente nivel (y después apagada)
    function cycle(): void {
        if (!available) return;
        const stepN = maxLevel <= 4 ? 1 : Math.ceil(maxLevel / 3);
        set(level >= maxLevel ? 0 : Math.min(maxLevel, level + stepN));
    }

    Process {
        running: true
        command: ["sh", "-c", "brightnessctl -l -m -c leds 2>/dev/null | grep -i 'kbd_backlight' | head -1"]
        stdout: StdioCollector {
            onStreamFinished: {
                // formato: dispositivo,clase,actual,porcentaje%,máximo
                const p = text.trim().split(",");
                if (p.length >= 5 && parseInt(p[4]) > 0) {
                    root.device = p[0];
                    root.level = parseInt(p[2]);
                    root.maxLevel = parseInt(p[4]);
                    root.available = true;
                }
            }
        }
    }
    Process { id: setProc }
    IpcHandler {
        target: "kbdlight"
        function cycle(): void { root.cycle(); }
        function set(l: int): void { root.set(l); }
    }
}
