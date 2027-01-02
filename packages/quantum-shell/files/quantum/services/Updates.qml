pragma Singleton

import QtQuick
import Quickshell
import Quickshell.Io
import qs.services

// Avisa cuando hay actualizaciones. Usa checkupdates (copia aparte de la base de
// pacman: no toca el sistema ni pide contraseña) y revisa cada 3 horas.
Singleton {
    id: root

    property int count: 0
    property int quantumCount: 0        // de ellas, cuántas son de Quantum
    property var list: []               // [{ name, from, to, quantum }]
    property bool checking: false
    property int notifiedFor: 0

    // ---- reinicio pendiente: el hook de pacman quantum-reboot.hook anota en /run qué se
    // actualizó (con quantum-update, la Tienda, yay o pacman). /run se borra al reiniciar.
    readonly property string rebootFile: Quickshell.env("QUANTUM_REBOOT_FILE") || "/run/quantum/reboot-required"
    property var rebootPackages: []
    readonly property bool rebootNeeded: rebootPackages.length > 0
    property bool rebootAsk: false          // se muestra el aviso
    // Con un juego o un video a pantalla completa (o el Modo juego) el aviso espera: no se puede quitar
    // del medio y molestaba en partidas o trabajos largos. Aparece al salir de la pantalla completa.
    readonly property bool busy: (Wm.active?.fullscreen ?? false) || Shell.gameMode
    property double snoozedUntil: 0
    // La app Actualizaciones pide silencio mientras actualiza (ella misma ofrece reiniciar al final).
    // Vence solo a las 2 horas por si la app se cerró de golpe.
    property double heldUntil: 0
    function quiet(): bool { return busy || Date.now() < heldUntil; }
    signal rebootPrompt()

    function checkReboot(): void { rebootFile.reload(); }
    function _applyReboot(raw: string): void {
        const pk = raw.split("\n").map(l => l.trim()).filter(l => l !== "");
        const had = rebootPackages.length;
        if (pk.length === had && pk.every((v, i) => v === rebootPackages[i])) return;
        rebootPackages = pk;
        if (pk.length > had && Date.now() >= snoozedUntil && !busy) rebootAsk = true;
    }
    function snoozeReboot(): void { rebootAsk = false; snoozedUntil = Date.now() + 2 * 3600 * 1000; }
    function reboot(): void { Quickshell.execDetached(["systemctl", "reboot"]); }

    // Nombres que entiende cualquiera, para el aviso
    function friendly(): string {
        const names = { "linux-cachyos": I18n.t("el kernel"), "linux-zen": I18n.t("el kernel"), "linux": I18n.t("el kernel"), "mesa": I18n.t("los drivers de video"), "nvidia-open-dkms": I18n.t("el driver de NVIDIA"),
                        "quantum-shell": I18n.t("el escritorio"), "wayfire": I18n.t("el gestor de ventanas"), "systemd": I18n.t("el sistema base"),
                        "glibc": I18n.t("el sistema base"), "firefox": I18n.t("Firefox"), "steam": I18n.t("Steam") };
        const out = [];
        for (const p of rebootPackages) {
            const n = names[p] ?? (p.startsWith("quantum-") ? I18n.t("las apps de Quantum") : null);
            if (n && !out.includes(n)) out.push(n);
            if (out.length >= 3) break;
        }
        return out.length ? out.join(", ") : "";
    }
    // Antes se lanzaba `cat` cada 15 s; ahora se vigila el archivo con FileView
    // (sin procesos) y se recarga cada 30 s por si el archivo se crea después.
    Timer { interval: 30000; running: true; repeat: true; triggeredOnStart: true; onTriggered: root.checkReboot() }
    Timer {     // «Más tarde»: vuelve a preguntar a las 2 horas
        interval: 60000; running: root.rebootNeeded && !root.rebootAsk; repeat: true
        onTriggered: if (Date.now() >= root.snoozedUntil && !root.quiet()) root.rebootAsk = true
    }
    FileView {
        id: rebootFile
        path: root.rebootFile
        watchChanges: true
        printErrors: false
        onLoaded: root._applyReboot(text())
        onFileChanged: reload()
        onLoadFailed: root._applyReboot("")
    }

    function check(): void {
        if (!proc.running) {
            checking = true;
            proc.running = true;
        }
    }

    // Abre una terminal que actualiza todo (con instantánea previa gracias a snap-pac)
    function update(): void {
        Quickshell.execDetached(["quantum-update"]);
    }

    // primera revisión 2 min después de iniciar sesión, luego cada 3 horas
    Timer { interval: 120000; running: true; onTriggered: root.check() }
    Timer { interval: 3 * 3600 * 1000; running: true; repeat: true; onTriggered: root.check() }

    // quantum-update avisa al terminar: qs -c quantum ipc call updates check
    IpcHandler {
        target: "updates"
        function check(): void { root.check(); root.checkReboot(); }
        function rebootPrompt(): void { root.rebootAsk = true; }
        // la app Actualizaciones: «hold» al empezar; «release» al terminar (el aviso vuelve en 2 horas si falta reiniciar)
        function hold(): void { root.heldUntil = Date.now() + 2 * 3600 * 1000; root.rebootAsk = false; }
        function release(): void { root.heldUntil = 0; root.snoozeReboot(); root.check(); root.checkReboot(); }
    }

    Process {
        id: proc
        // también las apps de Flatpak (p. ej. Sober/Roblox deja de funcionar si no se actualiza)
        command: ["sh", "-c", "checkupdates 2>/dev/null; pacman -Sl quantum 2>/dev/null | awk '{print \"#\" $2}'; "
                  + "command -v flatpak >/dev/null && flatpak remote-ls --updates --app --columns=name,application,version 2>/dev/null "
                  + "| awk -F'\\t' 'NF >= 2 {print \"@\" $1 \"\\t\" $2 \"\\t\" $3}'"]
        stdout: StdioCollector {
            onStreamFinished: {
                const quantum = {};
                const items = [];
                for (const line of text.split("\n")) {
                    if (line.startsWith("#")) { quantum[line.slice(1)] = true; continue; }
                    if (line.startsWith("@")) {                    // Flatpak: nombre, id, versión nueva
                        const f = line.slice(1).split("\t");
                        items.push({ name: f[0] || f[1], from: I18n.t("Flatpak"), to: f[2] || "nueva", flatpak: true });
                        continue;
                    }
                    const m = line.match(/^(\S+) (\S+) -> (\S+)/);
                    if (m) items.push({ name: m[1], from: m[2], to: m[3] });
                }
                for (const it of items) it.quantum = !!quantum[it.name];
                items.sort((a, b) => (b.quantum - a.quantum) || a.name.localeCompare(b.name));
                root.list = items;
                root.count = items.length;
                root.quantumCount = items.filter(i => i.quantum).length;
                root.checking = false;
                if (root.count > 0 && root.count !== root.notifiedFor) {
                    root.notifiedFor = root.count;
                    const extra = root.quantumCount > 0 ? I18n.t(", con ") + root.quantumCount + I18n.t(" mejoras de Quantum") : "";
                    Quickshell.execDetached(["notify-send", "-a", "Quantum Linux", "-i", "system-software-update",
                                             I18n.t("Hay ") + root.count + " actualizaciones" + extra,
                                             I18n.t("Toca el ícono de actualizaciones en la barra para instalarlas.")]);
                }
            }
        }
    }
}
