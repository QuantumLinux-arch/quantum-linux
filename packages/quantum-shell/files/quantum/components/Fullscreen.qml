import QtQuick
import Quickshell
import Quickshell.Io
import Quickshell.Wayland

Scope {
    id: root

    property var outputs: null
    property bool retrying: false
    readonly property bool hasWayfire: !!Quickshell.env("WAYFIRE_SOCKET")

    function covers(screen: ShellScreen): bool {
        if (!screen) return false;
        if (outputs !== null) return outputs.includes(screen.name);
        // Respaldo mientras arranca el IPC: el protocolo no expone la geometría.
        return ToplevelManager.toplevels.values.some(w =>
            w && w.fullscreen && !w.minimized && w.screens.includes(screen));
    }

    Process {
        id: watcher
        command: [Quickshell.env("QUANTUM_WF") || "quantum-wf", "fullscreen"]
        running: root.hasWayfire && Quickshell.screens.length > 0 && !root.retrying
        stdout: SplitParser { onRead: line => root.outputs = JSON.parse(line) }
        onExited: () => {
            root.outputs = null;
            root.retrying = true;
            retry.restart();
        }
    }
    Timer { id: retry; interval: 3000; onTriggered: root.retrying = false }
}
