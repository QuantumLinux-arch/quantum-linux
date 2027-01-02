pragma ComponentBehavior: Bound

import QtQuick
import QtQuick.Layouts
import Quickshell.Io
import qs.services
import qs.components

ColumnLayout {
    id: page

    spacing: 16
    property string service: ""
    property var printers: []
    property var available: []
    property var devices: []
    property var jobs: []
    property string primary: ""
    property string openQueue: ""
    property string removeQueue: ""
    property string usbFallback: ""
    property string message: ""
    property bool failed: false
    property bool messageInDiscovery: false
    property bool searched: false
    property bool searching: false
    property bool hasAdvanced: false

    readonly property bool busy: runner.callback !== null || searching
    readonly property var candidates: {
        const configured = new Set(printers.map(printer => deviceKey(printer.uri)));
        const seen = new Set();
        return devices.concat(available).filter(device => {
            const key = device.uri ? deviceKey(device.uri) : device.name.toLowerCase();
            if (configured.has(key) || seen.has(key))
                return false;
            seen.add(key);
            return true;
        });
    }

    function run(args: list<string>, done: var, systemDefault: bool): void {
        runner.callback = done;
        // Consulta la principal de CUPS sin las preferencias personales de lpoptions.
        const env = systemDefault ? ["/usr/bin/env", "-u", "LPDEST", "-u", "PRINTER", "HOME=/dev/null"] : ["/usr/bin/env"];
        if (args[0] !== "/usr/bin/system-config-printer" && args[0] !== "/usr/bin/pkexec") env.push("LC_ALL=C");
        runner.exec(env.concat(args));
    }

    function pkexec(args: list<string>): list<string> {
        return ["/usr/bin/pkexec", "--disable-internal-agent"].concat(args);
    }

    function admin(args: list<string>): list<string> {
        return pkexec(["/usr/lib/quantum/quantum-printers"].concat(args));
    }

    function report(text: string, error: bool): void {
        message = text;
        failed = error;
    }

    function adminError(code: int, failure: string): string {
        if (code === 126) return I18n.t("Cancelaste la autorización.");
        if (code === 127) return I18n.t("No se pudo obtener autorización de administrador.");
        return failure;
    }

    function deviceKey(uri: string): string {
        const uuid = uri.match(/[?&]uuid=([^&]+)/i);
        return uuid ? uuid[1].toLowerCase() : uri.replace(/\/$/, "");
    }

    function friendly(name: string): string {
        return name.replace(/_/g, " ");
    }

    function parseQueues(output: string): void {
        const rows = new Map();
        const temporary = [];
        let current = null;
        primary = "";
        for (const line of output.split("\n")) {
            const dest = line.match(/^system default destination: ([^\s/]+)/);
            const status = line.match(/^printer ([^\s/]+) (is idle|now printing|disabled|is holding new jobs)/);
            const connection = line.match(/^device for ([^\s/]+): (.+)$/);
            // lpstat -l -e: nombre, tipo, URI de cola y URI del dispositivo.
            const found = line.match(/^([^\s/]+) (network|temporary|permanent) \S+ (.+)$/);
            if (dest) {
                primary = dest[1].toLowerCase();
            } else if (status) {
                current = { name: status[1], label: friendly(status[1]), state: status[2], uri: "" };
                rows.set(current.name.toLowerCase(), current);
            } else if (/^printer /.test(line)) {
                current = null;
            } else if (current && /^\s+Description:\s*\S/.test(line)) {
                current.label = line.replace(/^\s+Description:\s*/, "").trim();
            } else if (current && /^\s/.test(line)
                       && /\b(offline|off-line|not-connected|unreachable|not responding|unable to locate|unable to connect|host is down)\b/i.test(line)) {
                current.state = "offline";
            } else if (connection) {
                const printer = rows.get(connection[1].toLowerCase());
                if (printer) printer.uri = connection[2];
            } else if (found && found[2] !== "permanent") {
                const uri = found[3].trim();
                temporary.push({
                    name: found[1],
                    label: friendly(found[1]),
                    uri: /^(dnssd|ipps?):\/\/\S+$/i.test(uri) ? uri : ""
                });
                rows.delete(found[1].toLowerCase());
            }
        }
        printers = Array.from(rows.values());
        available = temporary;
    }

    function stateLabel(state: string): string {
        switch (state) {
        case "is idle": return I18n.t("Lista");
        case "now printing": return I18n.t("Imprimiendo");
        case "disabled":
        case "is holding new jobs": return I18n.t("Detenida");
        default: return I18n.t("Sin conexión");
        }
    }

    function refresh(): void {
        run(["lpstat", "-r", "-l", "-p", "-d", "-v", "-e"], (code, output, errors) => {
            const reachable = /^scheduler is running$/m.test(output);
            // CUPS puede devolver un error de «sin destinos» en una instalación nueva.
            const empty = /^(?:lpstat: No destinations added\.\s*)+$/.test(errors.trim());
            service = /^scheduler is not running$/m.test(output) ? "off"
                : reachable && (code === 0 || empty) ? "ready" : "error";
            parseQueues(service === "ready" ? output : "");
            if (printers.some(printer => printer.name === openQueue))
                readJobs();
            else {
                openQueue = "";
                jobs = [];
            }
        }, true);
    }

    function parseDevices(output: string): var {
        const result = [];
        let device = null;
        for (const line of output.split("\n")) {
            const uri = line.match(/^Device: uri = ((?:dnssd|ipps?|usb):\/\/\S+)$/i);
            const model = line.match(/^\s+make-and-model = (.+)$/);
            const info = line.match(/^\s+info = (.+)$/);
            if (line.startsWith("Device:")) {
                device = uri ? { uri: uri[1], label: "", name: "" } : null;
                if (device) result.push(device);
            } else if (device && info) {
                device.label = info[1].trim();
            } else if (device && model) {
                const name = model[1].trim();
                if (!/^unknown$/i.test(name)) device.name = name;
            }
        }
        for (const device of result) {
            const address = device.uri.split("://")[1].split("?")[0].split("/").slice(0, 2).join(" ");
            let label = address.split("._")[0];
            try { label = decodeURIComponent(label); } catch (error) {}
            device.name = device.name || device.label || label;
            device.label = device.label || device.name;
        }
        return result;
    }

    function discover(): void {
        searching = true;
        searched = false;
        messageInDiscovery = true;
        report("", false);
        scanner.running = true;
    }

    function add(device: var): void {
        const base = device.name.normalize("NFD").replace(/[\u0300-\u036f]/g, "")
            .replace(/[^A-Za-z0-9]+/g, "_").replace(/^_+|_+$/g, "").slice(0, 100) || "Impresora";
        const occupied = new Set(printers.map(printer => printer.name.toLowerCase()));
        let name = base;
        for (let suffix = 2; occupied.has(name.toLowerCase()); suffix++)
            name = base + "_" + suffix;
        act(admin(["add", name, device.uri, "everywhere"]),
            I18n.t("Agregaste la impresora."), I18n.t("No se pudo agregar la impresora automáticamente."),
            device.uri.startsWith("usb:") ? device.uri : "", true);
    }

    function act(args: list<string>, success: string, failure: string, fallback: string, fromDiscovery: bool): void {
        messageInDiscovery = fromDiscovery;
        report("", false);
        removeQueue = "";
        run(args, code => {
            const privileged = args[0] === "/usr/bin/pkexec";
            if (code !== 0 && fallback && code !== 126 && code !== 127) {
                usbFallback = fallback;
                if (!hasAdvanced)
                    failure += " " + I18n.t("Instala system-config-printer para configurarla con un controlador.");
            }
            report(code === 0 ? success : privileged ? adminError(code, failure) : failure, code !== 0);
            if (!privileged || (code !== 126 && code !== 127))
                refresh();
        }, false);
    }

    function showJobs(name: string): void {
        const sameQueue = openQueue === name;
        jobs = [];
        openQueue = sameQueue ? "" : name;
        if (openQueue) refresh();
    }

    function readJobs(): void {
        const queue = openQueue;
        run(["lpstat", "-o" + queue], (code, output) => {
            if (code !== 0) {
                openQueue = "";
                messageInDiscovery = false;
                report(I18n.t("No se pudo leer la cola de impresión."), true);
                return;
            }
            const prefix = queue + "-";
            jobs = output.split("\n").map(line => line.trim().split(/\s+/, 1)[0])
                .filter(id => id.startsWith(prefix) && /^\d+$/.test(id.slice(prefix.length)))
                .map(id => id.slice(prefix.length));
        }, false);
    }

    Component.onCompleted: {
        run(["test", "-x", "/usr/bin/system-config-printer"], code => {
            hasAdvanced = code === 0;
            refresh();
        }, false);
    }

    Process {
        id: scanner
        command: page.pkexec(["/usr/lib/quantum/quantum-printers-scan"])
        stdout: StdioCollector { id: scanOutput }
        onExited: code => {
            if (!page.searching) return;
            page.searching = false;
            page.searched = code === 0;
            if (page.searched) {
                page.devices = page.parseDevices(scanOutput.text);
                page.usbFallback = "";
            } else if (code === 124 || code === 137) {
                page.report(I18n.t("Se agotó el tiempo de búsqueda."), true);
            } else {
                page.report(page.adminError(code, I18n.t("No se pudo completar la búsqueda de impresoras.")), true);
            }
        }
    }

    Timer {
        // Respaldo si la autorización o el proceso no devuelve un resultado.
        interval: 18000
        running: page.searching
        onTriggered: {
            page.searching = false;
            page.report(I18n.t("Se agotó el tiempo de búsqueda."), true);
            scanner.signal(9);
        }
    }

    Process {
        id: runner
        property var callback: null
        stdout: StdioCollector { id: out }
        stderr: StdioCollector { id: err }
        onExited: code => {
            const done = callback;
            const output = out.text;
            const errors = err.text;
            Qt.callLater(() => {
                runner.callback = null;
                done(code, output, errors);
            });
        }
    }

    component Feedback: Txt {
        Layout.fillWidth: true
        color: page.failed ? Theme.error : Theme.fgMuted
        text: page.message
        wrapMode: Text.WordWrap
    }

    Group {
        title: I18n.t("Tus impresoras")

        OptionRow {
            title: page.service === "off" ? I18n.t("El servicio de impresión está apagado")
                : page.service === "error" ? I18n.t("No se pudo consultar el servicio de impresión")
                : page.service === "" ? I18n.t("Consultando impresoras…")
                : page.printers.length ? I18n.t("El servicio de impresión está activo") : I18n.t("Todavía no agregaste impresoras.")
            icon: "print"
            PillButton {
                text: page.service === "off" ? I18n.t("Encender") : I18n.t("Actualizar")
                enabled_: !page.busy
                onClicked: {
                    if (page.service === "off")
                        page.act(page.pkexec(["/usr/bin/systemctl", "enable", "--now", "cups.socket", "cups.service"]),
                            I18n.t("Encendiste el servicio de impresión."), I18n.t("No se pudo encender el servicio de impresión."), "", false);
                    else page.refresh();
                }
            }
        }

        Feedback { visible: page.message !== "" && !page.messageInDiscovery }

        Repeater {
            model: page.printers
            ColumnLayout {
                id: entry
                required property var modelData
                readonly property string queue: modelData.name
                readonly property bool isPrimary: queue.toLowerCase() === page.primary
                Layout.fillWidth: true

                Txt {
                    Layout.fillWidth: true
                    text: entry.modelData.label
                    textFormat: Text.PlainText
                    font.weight: Font.DemiBold
                    wrapMode: Text.Wrap
                }
                Txt {
                    text: page.stateLabel(entry.modelData.state) + (entry.isPrimary ? " · " + I18n.t("Principal") : "")
                    color: Theme.fgMuted
                }
                Flow {
                    Layout.fillWidth: true
                    spacing: 8
                    PillButton {
                        text: I18n.t("Hacer principal")
                        enabled_: !page.busy && !entry.isPrimary
                        onClicked: page.act(page.admin(["default", entry.queue]),
                            I18n.t("Cambiaste la impresora principal del sistema."), I18n.t("No se pudo cambiar la impresora principal."), "", false)
                    }
                    PillButton {
                        text: I18n.t("Imprimir página de prueba")
                        enabled_: !page.busy
                        onClicked: page.act(["lp", "-d", entry.queue, "/usr/share/cups/data/default-testpage.pdf"],
                            I18n.t("Enviaste la página de prueba a la cola."), I18n.t("No se pudo enviar la página de prueba."), "", false)
                    }
                    PillButton {
                        text: page.openQueue === entry.queue ? I18n.t("Ocultar cola") : I18n.t("Ver cola")
                        enabled_: !page.busy
                        onClicked: page.showJobs(entry.queue)
                    }
                    PillButton {
                        text: I18n.t("Quitar")
                        danger: true
                        enabled_: !page.busy
                        onClicked: page.removeQueue = entry.queue
                    }
                }

                OptionRow {
                    visible: page.removeQueue === entry.queue
                    title: I18n.t("¿Quieres quitar esta impresora?")
                    RowLayout {
                        PillButton {
                            text: I18n.t("Cancelar")
                            onClicked: page.removeQueue = ""
                        }
                        PillButton {
                            text: I18n.t("Quitar impresora")
                            danger: true
                            enabled_: !page.busy
                            onClicked: page.act(page.admin(["remove", entry.queue]),
                                I18n.t("Quitaste la impresora."), I18n.t("No se pudo quitar la impresora."), "", false)
                        }
                    }
                }

                ColumnLayout {
                    visible: page.openQueue === entry.queue
                    Layout.fillWidth: true
                    OptionRow {
                        visible: !page.jobs.length
                        title: page.busy ? I18n.t("Consultando la cola…") : I18n.t("No hay trabajos pendientes.")
                    }
                    Repeater {
                        model: page.openQueue === entry.queue ? page.jobs : []
                        OptionRow {
                            id: job
                            required property string modelData
                            title: I18n.t("Trabajo %1").replace("%1", modelData)
                            PillButton {
                                text: I18n.t("Cancelar trabajo")
                                enabled_: !page.busy
                                onClicked: page.act(["cancel", job.modelData],
                                    I18n.t("Cancelaste el trabajo."), I18n.t("No se pudo cancelar el trabajo de impresión."), "", false)
                            }
                        }
                    }
                }
            }
        }
    }

    Group {
        title: I18n.t("Agregar una impresora")

        OptionRow {
            icon: "search"
            title: page.searching ? I18n.t("Buscando impresoras…") : I18n.t("Impresoras de red y USB")
            help: page.searched && !page.candidates.length ? I18n.t("No encontramos impresoras nuevas.") : ""
            PillButton {
                text: I18n.t("Buscar impresoras")
                enabled_: !page.busy && !scanner.running && page.service === "ready"
                onClicked: page.discover()
            }
        }

        Feedback { visible: page.message !== "" && page.messageInDiscovery }

        Repeater {
            model: page.service === "ready" ? page.candidates : []
            RowLayout {
                id: candidate
                required property var modelData
                Layout.fillWidth: true
                Txt {
                    Layout.fillWidth: true
                    text: candidate.modelData.label
                    textFormat: Text.PlainText
                    wrapMode: Text.Wrap
                }
                PillButton {
                    visible: candidate.modelData.uri !== "" && page.usbFallback !== candidate.modelData.uri
                    text: I18n.t("Agregar")
                    enabled_: !page.busy
                    onClicked: page.add(candidate.modelData)
                }
                PillButton {
                    visible: page.hasAdvanced && (candidate.modelData.uri === "" || page.usbFallback === candidate.modelData.uri)
                    text: I18n.t("Agregar con más opciones…")
                    enabled_: !page.busy
                    onClicked: page.act(["/usr/bin/system-config-printer"], "",
                        I18n.t("No se pudo abrir la configuración avanzada de impresoras."), "", true)
                }
            }
        }
    }
}
