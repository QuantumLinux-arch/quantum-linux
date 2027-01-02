pragma Singleton

import QtQuick
import Quickshell
import Quickshell.Io
import Quickshell.Services.Mpris
import qs.services

// Nimbus: el cuarto shell de Quantum. Tres píldoras flotantes arriba (escritorios, reloj y estado); la del
// centro se estira como una gota y se vuelve un panel con pestañas (Hoy, Sistema, Acerca de, Música).
// Engranajes suaves, aura de la música y un dock abajo que se esconde cuando trabajas.
Singleton {
    id: root

    readonly property bool on: Parts.top === "nimbus"

    // Colores: verde agua de Nimbus, o los del fondo si están activados
    readonly property bool dyn: Settings.appearance.dynamicColors
    // el acento de Personalizar (al elegir Nimbus se pone su verde agua; ver Serp.choose)
    readonly property color accent: dyn ? Theme.primary : Settings.appearance.accent
    readonly property color accentFg: dyn ? Theme.primaryFg : Qt.darker(Settings.appearance.accent, 3.8)
    readonly property color bg: dyn ? Theme.alpha(Theme.surface, 0.9) : Qt.rgba(0.086, 0.118, 0.118, 0.88)
    readonly property color card: dyn ? Theme.alpha(Theme.surfaceHigh, 0.75) : Qt.rgba(0.2, 0.27, 0.26, 0.55)
    readonly property color fg: dyn ? Theme.fg : "#E8F1EE"
    readonly property color muted: dyn ? Theme.fgMuted : "#9FB3AE"
    readonly property int pillH: 52
    readonly property var pills: [
        { id: "workspaces", label: I18n.t("Menú y escritorios") },
        { id: "clock", label: I18n.t("Reloj") },
        { id: "status", label: I18n.t("Estado") }
    ]

    // Panel: abierto o no, y qué pestaña
    property bool open: false
    property string tab: "today"            // today | system | about | music
    function show(t: string): void {
        if (open && tab === t) { open = false; return; }
        tab = t; open = true;
        Shell.launcherOpen = false; Shell.sessionOpen = false;
    }
    function close(): void { open = false; }

    // Música: el reproductor que suena (o el último)
    readonly property var player: Mpris.players.values.find(p => p.isPlaying) ?? Mpris.players.values[0] ?? null
    readonly property bool playing: player?.isPlaying ?? false

    // Escritorios virtuales (Wayfire): el actual, cuántos hay y cuántas ventanas tiene cada uno
    property int ws: 0
    property int wsCount: 4
    property var wsWins: []
    // cada cambio de escritorio avisa (la píldora muestra «Escritorio 2 · sin ventanas»)
    signal wsSwitched(int n)
    onWsChanged: wsSwitched(ws)
    // se cambia al instante en la barra; por 0,8 s se ignora la lectura atrasada del escritorio anterior
    property real wsHold: 0
    function goWs(n: int): void { Quickshell.execDetached([Quickshell.env("QUANTUM_WF") || "quantum-wf", "ws", String(n)]); wsHold = Date.now() + 800; ws = n; }
    Process {
        running: root.on
        command: [Quickshell.env("QUANTUM_WF") || "quantum-wf", "ws"]
        stdout: SplitParser {
            onRead: line => {
                const p = line.trim().split(" ");
                if (p.length < 2) return;
                root.wsCount = Math.max(1, +p[1]);
                if (p.length > 2) root.wsWins = p[2].split(",").map(Number);
                if (Date.now() >= root.wsHold || +p[0] === root.ws) root.ws = +p[0];
            }
        }
    }

    // La entrada al iniciar sesión (las píldoras caen una a una) se ve una sola vez por sesión
    property bool entered: false

    IpcHandler {
        target: "nimbus"
        function tab(name: string): void { root.show(name); }
        function close(): void { root.close(); }
    }
}
