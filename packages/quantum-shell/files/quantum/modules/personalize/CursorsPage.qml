import QtQuick
import QtQuick.Layouts
import QtQuick.Dialogs
import Quickshell
import Quickshell.Io
import qs.services
import qs.components

// Cursores: el tema del puntero (los de Quantum y los que agregues tú), con vista previa y tamaño.
// Los temas los lista e instala «quantum-cursors»; quantum-theme aplica el elegido en Wayfire, GTK y XWayland.
ColumnLayout {
    id: page

    spacing: 16
    property var themes: []
    property string msg: ""
    property bool msgError: false

    function refresh(): void { lister.running = true; }
    Component.onCompleted: refresh()

    Process {
        id: lister
        command: [Quickshell.env("QUANTUM_CURSORS") || "quantum-cursors", "list"]
        stdout: StdioCollector {
            onStreamFinished: { try { page.themes = JSON.parse(text); } catch (e) { page.themes = []; } }
        }
    }
    Process {
        id: installer
        property string file: ""
        command: [Quickshell.env("QUANTUM_CURSORS") || "quantum-cursors", "install", file]
        stdout: StdioCollector { id: instOut }
        stderr: StdioCollector { id: instErr }
        onExited: code => {
            if (code === 0) {
                let added = [];
                try { added = JSON.parse(instOut.text); } catch (e) {}
                page.msgError = false;
                page.msg = added.length ? I18n.t("Listo: se agregó «{0}».").replace("{0}", added.join("», «")) : "";
                if (added.length) Settings.set("mouse", "cursorTheme", added[0]);
            } else {
                page.msgError = true;
                page.msg = instErr.text.trim() || I18n.t("No se pudo agregar ese archivo.");
            }
            page.refresh();
        }
    }
    Process {
        id: remover
        property string tid: ""
        command: [Quickshell.env("QUANTUM_CURSORS") || "quantum-cursors", "remove", tid]
        onExited: {
            if (Settings.mouse.cursorTheme === tid) Settings.set("mouse", "cursorTheme", "Adwaita");
            page.refresh();
        }
    }

    // ---------------------------------------------------------------- temas
    Group {
        title: I18n.t("Tema del cursor")
        help: I18n.t("Toca uno para usarlo en todo el sistema. Los que agregaste tú tienen una etiqueta.")
        icon: "arrow_selector_tool"
        GridLayout {
            Layout.fillWidth: true
            columns: page.width > 900 ? 3 : 2
            columnSpacing: 12; rowSpacing: 12
            Repeater {
                model: page.themes
                Rectangle {
                    id: tc
                    required property var modelData
                    readonly property bool on: Settings.mouse.cursorTheme === modelData.id
                    Layout.fillWidth: true
                    implicitHeight: 128
                    radius: Theme.radius
                    color: on ? Theme.alpha(Theme.primary, 0.16) : tca.containsMouse ? Theme.surfaceHighest : Theme.surfaceHigh
                    border.width: on ? 2 : 0; border.color: Theme.primary
                    Behavior on color { ColorAnimation { duration: Theme.animFast } }
                    MouseArea { id: tca; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor
                                onClicked: Settings.set("mouse", "cursorTheme", tc.modelData.id) }
                    // la vista previa sobre una franja clara y una oscura (así se ven bien los cursores negros y los blancos)
                    Row {
                        x: 14; y: 14
                        Repeater {
                            model: 2
                            Rectangle {
                                required property int index
                                width: (tc.width - 28) / 2; height: 64
                                radius: index === 0 ? 0 : 0
                                color: index === 0 ? "#EDEBF3" : "#1B1A22"
                                Image {
                                    anchors.centerIn: parent
                                    source: tc.modelData.preview ? "file://" + tc.modelData.preview : ""
                                    sourceSize.height: 40
                                    fillMode: Image.PreserveAspectFit
                                    height: 36
                                    width: Math.min(parent.width - 12, 220)
                                }
                            }
                        }
                        layer.enabled: true
                    }
                    Txt { x: 16; y: 90; text: tc.modelData.name; font.weight: Font.DemiBold; elide: Text.ElideRight; width: tc.width - 120 }
                    Rectangle {
                        visible: tc.modelData.user
                        anchors.right: rmBtn.visible ? rmBtn.left : parent.right; anchors.rightMargin: 10; y: 88
                        width: tagT.implicitWidth + 16; height: 24; radius: 12
                        color: Theme.alpha(Theme.primary, 0.18)
                        Txt { id: tagT; anchors.centerIn: parent; text: I18n.t("Tuyo"); font.pixelSize: Theme.textSmall; font.weight: Font.Bold; color: Theme.primary }
                    }
                    Rectangle {
                        id: rmBtn
                        visible: tc.modelData.user && (tca.containsMouse || rma.containsMouse)
                        anchors.right: parent.right; anchors.rightMargin: 12; y: 86
                        width: 28; height: 28; radius: 14
                        color: rma.containsMouse ? Theme.error : Theme.surfaceHighest
                        Icon { anchors.centerIn: parent; text: "delete"; size: 16; color: rma.containsMouse ? "white" : Theme.fg }
                        MouseArea { id: rma; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor
                                    onClicked: { remover.tid = tc.modelData.id; remover.running = true; } }
                    }
                    Rectangle {
                        visible: tc.on
                        anchors.right: parent.right; anchors.top: parent.top; anchors.margins: 8
                        width: 26; height: 26; radius: 13; color: Theme.primary
                        Icon { anchors.centerIn: parent; text: "check"; size: 18; color: Theme.primaryFg }
                    }
                }
            }
        }
    }

    // ---------------------------------------------------------------- agregar los tuyos
    Group {
        title: I18n.t("Tus cursores")
        help: I18n.t("Descarga un tema de cursores (por ejemplo de gnome-look.org, en «Cursors») y agrégalo aquí: sirven archivos .tar.gz, .tar.xz o .zip.")
        icon: "add_circle"
        RowLayout {
            Layout.fillWidth: true
            spacing: 12
            Rectangle {
                implicitWidth: addRow.implicitWidth + 32; implicitHeight: 42; radius: 21
                color: addA.containsMouse ? Qt.lighter(Theme.primary, 1.1) : Theme.primary
                RowLayout {
                    id: addRow
                    anchors.centerIn: parent
                    spacing: 8
                    Icon { text: installer.running ? "hourglass_top" : "upload_file"; size: 18; color: Theme.primaryFg }
                    Txt { text: installer.running ? I18n.t("Agregando…") : I18n.t("Agregar cursor…"); color: Theme.primaryFg; font.weight: Font.DemiBold }
                }
                MouseArea { id: addA; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor
                            enabled: !installer.running; onClicked: fileDialog.open() }
            }
            Txt {
                Layout.fillWidth: true
                visible: page.msg !== ""
                text: page.msg
                color: page.msgError ? Theme.error : Theme.primary
                wrapMode: Text.WordWrap
            }
        }
    }

    // ---------------------------------------------------------------- tamaño
    Group {
        title: I18n.t("Tamaño")
        icon: "zoom_in"
        OptionRow {
            title: I18n.t("Tamaño del cursor")
            Segmented {
                options: [{ v: 24, t: I18n.t("Normal") }, { v: 32, t: I18n.t("Grande") }, { v: 48, t: I18n.t("Muy grande") }]
                value: Settings.mouse.cursorSize
                onPicked: v => Settings.set("mouse", "cursorSize", v)
            }
        }
    }

    FileDialog {
        id: fileDialog
        title: I18n.t("Elegir un tema de cursores")
        nameFilters: [I18n.t("Temas de cursores (*.tar.gz *.tgz *.tar.xz *.tar.bz2 *.zip)")]
        onAccepted: {
            page.msg = "";
            installer.file = decodeURIComponent(selectedFile.toString().replace(/^file:\/\//, ""));
            installer.running = true;
        }
    }
}
