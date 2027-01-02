// SPDX-License-Identifier: GPL-3.0-or-later
import QtQuick
import "components"
import "components/Theme.js" as Theme

Pagina {
    id: page
    step: 7
    title: "Todo listo para instalar"
    subtitle: "Revisa que esté bien. Puedes volver a cualquier paso."

    function glyph(title) {
        const label = title.toLowerCase();
        if (/partici|disco|disk|storage|almacenamiento/.test(label)) return "hard_drive";
        if (/teclado|keyboard/.test(label)) return "keyboard";
        if (/ubica|locale|location|región|timezone/.test(label)) return "public";
        if (/idioma|language/.test(label)) return "translate";
        if (/cuenta|usuario|user/.test(label)) return "person";
        if (/apps|paquetes|package/.test(label)) return "apps";
        return "check_circle";
    }

    // TextEdit convierte HTML y entidades usando el mismo motor de texto de Qt.
    function plain(editor) {
        return editor.getText(0, editor.length).replace(/[\u2028\u2029]/g, "\n").trim();
    }

    TextEdit {
        id: intro
        visible: false
        textFormat: TextEdit.RichText
        text: config.message
    }

    Entrada {
        width: page.header.parent.width
        visible: page.plain(intro).length > 0
        clock: page.clock
        order: 1
        Texto {
            width: parent.width
            text: intro.text && page.plain(intro)
            font.pixelSize: 17
            color: Theme.muted
            wrapMode: Text.WordWrap
        }
    }

    Repeater {
        model: config.summaryModel
        delegate: Entrada {
            id: row
            required property int index
            required property var model
            width: page.header.parent.width
            clock: page.clock
            order: index + 2

            Rectangle {
                width: parent.width
                height: Math.max(76, details.implicitHeight + 26)
                radius: 20
                color: Theme.card

                TextEdit {
                    id: plainTitle
                    visible: false
                    textFormat: TextEdit.RichText
                    text: row.model.title
                }
                TextEdit {
                    id: plainMessage
                    visible: false
                    textFormat: TextEdit.RichText
                    text: row.model.message
                }

                Icono {
                    x: 20
                    anchors.verticalCenter: parent.verticalCenter
                    color: Theme.accent
                    text: page.glyph(row.model.title)
                }

                Column {
                    id: details
                    x: 70
                    anchors.verticalCenter: parent.verticalCenter
                    width: parent.width - x - 64
                    spacing: 4
                    Texto {
                        width: parent.width
                        text: plainTitle.text && page.plain(plainTitle)
                        color: Theme.muted
                        font.pixelSize: 18
                        wrapMode: Text.WordWrap
                    }
                    Texto {
                        width: parent.width
                        text: plainMessage.text && page.plain(plainMessage)
                        font.pixelSize: Math.round(22 * page.typeScale)
                        font.weight: Font.Bold
                        wrapMode: Text.Wrap
                    }
                }

                Icono {
                    anchors.right: parent.right
                    anchors.rightMargin: 20
                    anchors.verticalCenter: parent.verticalCenter
                    text: "check"
                    color: Theme.accent
                    scale: page.clock >= Math.min(1950, 600 + row.index * 120) ? 1 : 0
                    Behavior on scale { NumberAnimation { duration: 350; easing.type: Easing.OutBack } }
                }
            }
        }
    }
}
