import QtQuick
import QtQuick.Layouts
import qs.services
import qs.components

// Fila: ícono, título y explicación a la izquierda; el control a la derecha. Entre filas, una línea fina.
Item {
    id: root

    property string title: ""
    property string help: ""
    property string icon: ""
    property bool advanced: false
    default property alias control: holder.data

    visible: !advanced || Settings.ui.advanced
    Layout.fillWidth: true
    implicitHeight: Math.max(row.implicitHeight + 16, 56)

    // separador (no en la primera fila del grupo)
    Rectangle {
        visible: root.y > 2
        y: -6
        width: parent.width; height: 1
        color: Theme.alpha(Theme.fg, 0.07)
    }

    RowLayout {
        id: row
        anchors.left: parent.left; anchors.right: parent.right
        anchors.verticalCenter: parent.verticalCenter
        spacing: 14

        Rectangle {
            visible: root.icon !== ""
            implicitWidth: 38; implicitHeight: 38; radius: 11
            color: Theme.alpha(Theme.primary, 0.12)
            Icon { anchors.centerIn: parent; text: root.icon; size: 20; color: Theme.primary }
        }
        ColumnLayout {
            Layout.fillWidth: true
            spacing: 2
            Txt { Layout.fillWidth: true; text: root.title; font.weight: Font.DemiBold; font.pixelSize: Theme.textNormal + 1 }
            Txt {
                visible: root.help !== ""
                Layout.fillWidth: true
                text: root.help
                color: Theme.fgMuted
                font.pixelSize: Theme.textSmall + 1
                wrapMode: Text.WordWrap
            }
        }
        Item {
            id: holder
            implicitWidth: childrenRect.width
            implicitHeight: childrenRect.height
        }
    }
}
