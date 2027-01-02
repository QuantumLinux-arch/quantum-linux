import QtQuick
import QtQuick.Layouts
import qs.services
import qs.components

// Un grupo de opciones: el título (y una ayuda corta) arriba, fuera de la tarjeta, y adentro las filas
// separadas por líneas finas (como la Configuración de Windows 11).
ColumnLayout {
    id: root

    property string title: ""
    property string help: ""
    property string icon: ""               // se mantiene por compatibilidad; el título ya no lleva ícono
    property bool advanced: false          // solo con «Más opciones»
    default property alias content: body.data

    visible: !advanced || Settings.ui.advanced
    Layout.fillWidth: true
    spacing: 10

    ColumnLayout {
        visible: root.title !== ""
        Layout.fillWidth: true
        Layout.leftMargin: 4
        spacing: 2
        RowLayout {
            spacing: 8
            Txt { text: root.title; font.pixelSize: Theme.textNormal + 2; font.weight: Font.Bold }
            Rectangle {
                visible: root.advanced
                implicitWidth: advT.implicitWidth + 14; implicitHeight: 20; radius: 10
                color: Theme.alpha(Theme.primary, 0.16)
                Txt { id: advT; anchors.centerIn: parent; text: I18n.t("Avanzado"); font.pixelSize: Theme.textSmall - 1; font.weight: Font.Bold; color: Theme.primary }
            }
        }
        Txt {
            visible: root.help !== ""
            Layout.fillWidth: true
            text: root.help
            color: Theme.fgMuted
            font.pixelSize: Theme.textSmall + 1
            wrapMode: Text.WordWrap
        }
    }

    Rectangle {
        Layout.fillWidth: true
        implicitHeight: body.implicitHeight + 24
        radius: Theme.radiusLarge - 6
        color: Theme.surfaceContainer
        border.width: 1
        border.color: Theme.alpha(Theme.fg, 0.07)

        ColumnLayout {
            id: body
            x: 20; y: 12
            width: parent.width - 40
            spacing: 10
        }
    }
}
