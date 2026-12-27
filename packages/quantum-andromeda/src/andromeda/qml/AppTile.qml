import QtQuick
import QtQuick.Layouts

// Una app de Android instalada: clic para abrir, clic derecho (o el botón ⋮) para desinstalar.
Rectangle {
    id: tile
    required property var app
    property bool menu: false
    property real tileWidth: 156
    implicitWidth: tileWidth
    implicitHeight: 168
    radius: theme.radiusLarge
    activeFocusOnTab: true
    border.width: activeFocus ? 2 : 1
    border.color: activeFocus ? theme.primary : theme.alpha(theme.fg, 0.05)
    Accessible.role: Accessible.Button
    Accessible.name: tile.app.name + (tile.app.version ? ", versión " + tile.app.version : "")
    Accessible.description: tr.t("Abrir aplicación de Android. Clic derecho para más opciones.")
    Accessible.onPressAction: andromeda.launch(tile.app.id)
    Keys.onReturnPressed: andromeda.launch(tile.app.id)
    Keys.onSpacePressed: andromeda.launch(tile.app.id)
    color: area.containsMouse || menu ? theme.high : theme.card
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
        T {
            visible: !!(tile.app.version || tile.app.size)
            Layout.fillWidth: true
            horizontalAlignment: Text.AlignHCenter
            color: theme.muted; font.pixelSize: 12
            elide: Text.ElideRight
            text: tile.app.version ? "v" + tile.app.version : (tile.app.size ? Math.max(1, Math.round(tile.app.size / 1048576)) + " MB" : "")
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
            Btn { small: true; icon: "info"; text: tr.t("Detalles"); onClicked: { tile.menu = false; andromeda.openDetails(tile.app.id, tile.app.name, ""); } }
            Btn { small: true; style: "danger"; icon: "delete"; text: tr.t("Desinstalar"); visible: !tile.app.system
                  onClicked: { tile.menu = false; andromeda.remove(tile.app.id, tile.app.name); } }
        }
    }
}
