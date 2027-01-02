pragma Singleton

import QtQuick
import Quickshell
import Quickshell.Io

// Idiomas de Quantum. Los textos se escriben en español en el código; para otro idioma se buscan en
// /usr/share/quantum/i18n/<idioma>.json ({ "texto en español": "traducción" }). Si una frase no está, queda en español.
// El idioma: el elegido en Centro Quantum → Ajustes (ui.language) o, si es automático, el del sistema (LANG).
// Para agregar un idioma basta con su archivo .json (ver scripts/i18n/).
Singleton {
    id: root

    readonly property string dir: Quickshell.env("QUANTUM_I18N") || "/usr/share/quantum/i18n"
    readonly property string system: {
        const l = (Quickshell.env("LC_ALL") || Quickshell.env("LC_MESSAGES") || Quickshell.env("LANG") || "es").toLowerCase();
        return l.split(/[_.@]/)[0] || "es";
    }
    readonly property string chosen: Settings.ui.language ?? ""
    // el idioma pedido; si no hay traducción para él, se usa inglés (más útil que español para quien no lo habla)
    readonly property string wanted: chosen || system
    property var catalog: ({})
    property string lang: "es"
    // para fechas y horas: el formato del idioma de Quantum (en español, el del país del sistema si es español)
    readonly property var qlocale: lang === "es" ? (system === "es" ? Qt.locale() : Qt.locale("es_ES"))
                                                 : Qt.locale(lang === "en" ? "en_US" : lang === "pt" ? "pt_BR" : lang)

    function t(s: string): string {
        const c = root.catalog;          // se lee aquí para que los textos se actualicen al cambiar de idioma
        return (c && c[s]) || s;
    }

    function load(): void {
        if (wanted === "es") { catalog = ({}); lang = "es"; return; }
        file.path = dir + "/" + wanted + ".json";
    }
    onWantedChanged: load()
    Component.onCompleted: load()

    FileView {
        id: file
        printErrors: false
        onLoaded: {
            try { root.catalog = JSON.parse(text()); root.lang = path.split("/").pop().replace(".json", ""); }
            catch (e) { root.catalog = ({}); root.lang = "es"; }
        }
        onLoadFailed: {
            // sin archivo para ese idioma: inglés, si existe
            if (root.wanted !== "en" && !path.endsWith("/en.json")) path = root.dir + "/en.json";
            else { root.catalog = ({}); root.lang = "es"; }
        }
    }
}
