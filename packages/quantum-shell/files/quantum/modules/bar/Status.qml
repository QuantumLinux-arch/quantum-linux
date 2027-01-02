import QtQuick
import QtQuick.Layouts
import qs.services
import qs.components

// Red, Bluetooth, volumen y batería: un clic abre el centro de control.
Rectangle {
    id: root

    implicitWidth: row.implicitWidth + 20
    implicitHeight: 34
    radius: height / 2
    activeFocusOnTab: true
    border.width: activeFocus ? 2 : 0
    border.color: Theme.primary
    Accessible.role: Accessible.Button
    Accessible.name: I18n.t("Red, Bluetooth, volumen y batería. Abrir el centro de control")
    Accessible.onPressAction: Shell.toggleControlCenter()
    Keys.onReturnPressed: Shell.toggleControlCenter()
    Keys.onSpacePressed: Shell.toggleControlCenter()
    color: area.containsMouse || Shell.controlCenterOpen ? Theme.alpha(Theme.fg, 0.10) : "transparent"
    Behavior on color { ColorAnimation { duration: Theme.animFast } }

    RowLayout {
        id: row
        anchors.centerIn: parent
        spacing: 8

        // Red: clic izquierdo abre el centro de control, clic derecho las redes
        Item {
            implicitWidth: 18
            implicitHeight: 18
            Icon { anchors.fill: parent; text: Net.icon; size: 18 }
            MouseArea {
                anchors.fill: parent
                acceptedButtons: Qt.LeftButton | Qt.RightButton
                cursorShape: Qt.PointingHandCursor
                onClicked: e => e.button === Qt.RightButton ? Shell.openWifi() : Shell.toggleControlCenter()
            }
        }
        Icon { text: Bt.icon; size: 18; visible: Bt.enabled }
        Icon { text: Audio.icon; size: 18 }
        Icon { text: "sports_esports"; size: 18; color: Theme.primary; visible: Shell.gameMode; fill: 1 }
        RowLayout {
            visible: Battery.present
            spacing: 2
            Icon {
                size: 18
                text: Battery.icon
            }
            Txt {
                text: Battery.label
                font.pixelSize: Theme.textSmall
            }
        }
    }

    MouseArea {
        id: area
        anchors.fill: parent
        hoverEnabled: true
        cursorShape: Qt.PointingHandCursor
        onClicked: Shell.toggleControlCenter()
        onWheel: e => Audio.setVolume(Audio.volume + (e.angleDelta.y > 0 ? 0.05 : -0.05))
    }
}
