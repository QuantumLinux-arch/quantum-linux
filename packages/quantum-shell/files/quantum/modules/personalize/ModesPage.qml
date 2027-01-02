import QtQuick
import QtQuick.Layouts
import qs.services
import qs.components

// Modos (como en el celular): una tarjeta por modo con lo que cambia y su botón; los propios se editan aquí.
ColumnLayout {
    id: page
    spacing: 24
    property string editing: ""            // id del modo propio que se está editando

    Group {
        title: I18n.t("Tus modos")
        help: I18n.t("Al activar uno, cambia varias cosas a la vez. Al desactivarlo, todo vuelve a como estaba. También desde el panel rápido.")
        Repeater {
            model: Modes.all
            Item {
                id: row
                required property var modelData
                readonly property bool on: Modes.activeId === modelData.id
                Layout.fillWidth: true
                implicitHeight: 64
                Rectangle { visible: row.y > 2; y: -6; width: parent.width; height: 1; color: Theme.alpha(Theme.fg, 0.07) }
                RowLayout {
                    anchors.fill: parent
                    spacing: 14
                    Rectangle {
                        implicitWidth: 42; implicitHeight: 42; radius: 13
                        color: row.on ? Theme.primary : Theme.alpha(Theme.primary, 0.12)
                        Icon { anchors.centerIn: parent; text: row.modelData.icon; size: 22; fill: row.on ? 1 : 0; color: row.on ? Theme.primaryFg : Theme.primary }
                    }
                    ColumnLayout {
                        Layout.fillWidth: true
                        spacing: 2
                        Txt { text: row.modelData.name; font.weight: Font.DemiBold; font.pixelSize: Theme.textNormal + 1 }
                        Txt { Layout.fillWidth: true; text: Modes.summary(row.modelData); color: Theme.fgMuted; font.pixelSize: Theme.textSmall + 1; elide: Text.ElideRight }
                    }
                    PillButton {
                        visible: !row.modelData.builtin
                        icon: "edit"; text: I18n.t("Editar")
                        onClicked: page.editing = page.editing === row.modelData.id ? "" : row.modelData.id
                    }
                    PillButton {
                        text: row.on ? I18n.t("Desactivar") : I18n.t("Activar")
                        icon: row.on ? "toggle_on" : "play_arrow"
                        primary: !row.on
                        onClicked: Modes.toggle(row.modelData.id)
                    }
                }
            }
        }
        PillButton {
            Layout.topMargin: 6
            icon: "add"; text: I18n.t("Crear un modo")
            onClicked: { const m = Modes.newMode(); Modes.save(m); page.editing = m.id; }
        }
    }

    // editor de un modo propio
    Group {
        id: editor
        readonly property var m: Modes.custom.find(x => x.id === page.editing) ?? null
        visible: !!m
        title: I18n.t("Editar modo")
        function put(k, v) { const n = Object.assign({}, m); n[k] = v; Modes.save(n); }

        OptionRow {
            title: I18n.t("Nombre"); icon: "badge"
            Rectangle {
                implicitWidth: 240; implicitHeight: 38; radius: 19
                color: Theme.surfaceHigh
                TextInput {
                    anchors.fill: parent; anchors.leftMargin: 14; anchors.rightMargin: 14
                    verticalAlignment: TextInput.AlignVCenter
                    text: editor.m ? editor.m.name : ""
                    color: Theme.fg; font.family: Theme.font; font.pixelSize: Theme.textNormal
                    selectionColor: Theme.alpha(Theme.primary, 0.4)
                    onEditingFinished: if (editor.m && text.trim()) editor.put("name", text.trim())
                }
            }
        }
        OptionRow {
            title: I18n.t("Ícono"); icon: editor.m ? editor.m.icon : "tune"
            Segmented {
                options: [{ v: "tune", i: "tune", t: "" }, { v: "spa", i: "spa", t: "" }, { v: "menu_book", i: "menu_book", t: "" },
                          { v: "music_note", i: "music_note", t: "" }, { v: "work", i: "work", t: "" }, { v: "movie", i: "movie", t: "" }]
                value: editor.m ? editor.m.icon : "tune"
                onPicked: v => editor.put("icon", v)
            }
        }
        // cada cosa: no cambiarla, encenderla o apagarla
        Repeater {
            model: [{ k: "dnd", t: I18n.t("No molestar"), i: "do_not_disturb_on" }, { k: "nightLight", t: I18n.t("Luz nocturna"), i: "nightlight" },
                    { k: "sounds", t: I18n.t("Sonidos del sistema"), i: "volume_up" }, { k: "autohide", t: I18n.t("Barra de tareas que se esconde"), i: "visibility_off" }]
            OptionRow {
                id: fr
                required property var modelData
                title: modelData.t; icon: modelData.i
                Segmented {
                    options: [{ v: "keep", t: I18n.t("No cambiar") }, { v: "on", t: I18n.t("Activar") }, { v: "off", t: I18n.t("Desactivar") }]
                    value: !editor.m || editor.m[fr.modelData.k] === null || editor.m[fr.modelData.k] === undefined ? "keep"
                         : editor.m[fr.modelData.k] ? "on" : "off"
                    onPicked: v => editor.put(fr.modelData.k, v === "keep" ? null : v === "on")
                }
            }
        }
        OptionRow {
            title: I18n.t("Modo"); icon: "dark_mode"
            Segmented {
                options: [{ v: "keep", t: I18n.t("No cambiar") }, { v: "dark", t: I18n.t("Oscuro") }, { v: "light", t: I18n.t("Claro") }]
                value: !editor.m || editor.m.dark === null || editor.m.dark === undefined ? "keep" : editor.m.dark ? "dark" : "light"
                onPicked: v => editor.put("dark", v === "keep" ? null : v === "dark")
            }
        }
        OptionRow {
            title: I18n.t("Animaciones"); icon: "animation"
            Segmented {
                options: [{ v: "keep", t: I18n.t("No cambiar") }, { v: "smooth", t: I18n.t("Suaves") }, { v: "fast", t: I18n.t("Rápidas") }, { v: "none", t: I18n.t("Ninguna") }]
                value: editor.m && editor.m.animations ? editor.m.animations : "keep"
                onPicked: v => editor.put("animations", v === "keep" ? null : v)
            }
        }
        RowLayout {
            Layout.topMargin: 6
            spacing: 10
            PillButton { icon: "check"; text: I18n.t("Listo"); primary: true; onClicked: page.editing = "" }
            PillButton { icon: "delete"; text: I18n.t("Eliminar este modo"); danger: true; onClicked: { Modes.remove(page.editing); page.editing = ""; } }
        }
    }
}
