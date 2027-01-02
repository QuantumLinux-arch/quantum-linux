import QtQuick
import QtQuick.Layouts

// Una app de Android instalada: clic para abrir, clic derecho (o el botón ⋮) para desinstalar.
Rectangle {
    id: tile
    required property var app
    property bool menu: false
    implicitWidth: 156
    implicitHeight: 168
    radius: 22
    color: area.containsMouse || menu ? theme.high : theme.card
    border.width: 1
    border.color: theme.alpha(theme.fg, 0.05)
    scale: area.pressed ? 0.97 : 1
    Behavior on scale { NumberAnimation { duration: 120 } }
    Behavior on color { ColorAnimation { duration: 150 } }

    ColumnLayout {
        anchors.centerIn: parent
        width: parent.width - 24
        spacing: 12
        AppIcon { Layout.alignment: Qt.AlignHCenter; source: tile.app.icon; size: 72; name: tile.app.name }
        T {
            Layout.fillWidth: true
            text: tile.app.name
            horizontalAlignment: Text.AlignHCenter
            font.weight: Font.DemiBold
            maximumLineCount: 2; wrapMode: Text.Wrap
        }
    }
    MouseArea {
        id: area
        anchors.fill: parent
        hoverEnabled: true
        cursorShape: Qt.PointingHandCursor
        acceptedButtons: Qt.LeftButton | Qt.RightButton
        onClicked: e => { if (e.button === Qt.RightButton) tile.menu = !tile.menu; else if (!tile.menu) andromeda.launch(tile.app.id); else tile.menu = false; }
    }
    // menú
    Rectangle {
        visible: tile.menu
        anchors.fill: parent
        radius: tile.radius
        color: theme.alpha(theme.bg, 0.94)
        ColumnLayout {
            anchors.centerIn: parent
            spacing: 8
            Btn { small: true; icon: "open_in_new"; text: tr.t("Abrir"); onClicked: { tile.menu = false; andromeda.launch(tile.app.id); } }
            Btn { small: true; style: "danger"; icon: "delete"; text: tr.t("Desinstalar"); visible: !tile.app.system
                  onClicked: { tile.menu = false; andromeda.remove(tile.app.id, tile.app.name); } }
        }
    }
}
