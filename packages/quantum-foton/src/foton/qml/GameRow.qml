import QtQuick

// Un juego en la vista de lista: portada chica, nombre, origen, cuándo jugaste, favorito, editar y Jugar.
Rectangle {
    id: row
    property var g
    property int order: 0
    implicitHeight: 92
    radius: 18
    color: area.containsMouse ? theme.high : theme.card
    opacity: g.hidden ? 0.5 : 1
    Behavior on color { ColorAnimation { duration: 140 } }

    MouseArea {
        id: area
        anchors.fill: parent
        hoverEnabled: true
        acceptedButtons: Qt.LeftButton | Qt.RightButton
        cursorShape: Qt.PointingHandCursor
        onClicked: m => m.button === Qt.RightButton ? editGame.show(row.g) : foton.play(row.g.key)
    }
    // portada chica e información a la izquierda; favorito, editar y Jugar fijos a la derecha
    Rectangle {
        id: thumb
        anchors.left: parent.left; anchors.leftMargin: 12; anchors.verticalCenter: parent.verticalCenter
        width: 48; height: 72
        radius: 10; clip: true
        color: theme.high
        Image {
            id: art
            anchors.fill: parent
            source: window.img(row.g.cover)
            fillMode: Image.PreserveAspectCrop
            asynchronous: true
            sourceSize: Qt.size(96, 144)
            visible: status === Image.Ready
        }
        Image {
            visible: !art.visible
            anchors.centerIn: parent
            source: "image://icon/" + (row.g.icon || "applications-games")
            sourceSize: Qt.size(64, 64)
            width: 32; height: 32
        }
    }
    Column {
        anchors.left: thumb.right; anchors.leftMargin: 16; anchors.right: actions.left; anchors.rightMargin: 16
        anchors.verticalCenter: parent.verticalCenter
        spacing: 4
        Row {
            spacing: 8
            width: parent.width
            T { text: row.g.name; font.pixelSize: 16; font.weight: Font.Bold; elide: Text.ElideRight; width: Math.min(implicitWidth, parent.width - 90) }
            Sym { visible: row.g.fav; text: "star"; size: 17; fill: 1; color: "#F5C542" }
            T { visible: row.g.hidden; text: tr.t("Oculto"); color: theme.muted; font.pixelSize: 12; font.weight: Font.Bold }
        }
        T {
            text: window.srcName(row.g.source) + (row.g.lastPlayed ? "  ·  " + window.ago(row.g.lastPlayed) : "")
            color: theme.muted; font.pixelSize: 13
        }
    }
    Row {
        id: actions
        anchors.right: parent.right; anchors.rightMargin: 16; anchors.verticalCenter: parent.verticalCenter
        spacing: 10
        Rectangle {
            anchors.verticalCenter: parent.verticalCenter
            width: 36; height: 36; radius: 18
            color: favArea.containsMouse ? theme.alpha(theme.fg, 0.08) : "transparent"
            border.width: 1; border.color: theme.outline
            Sym { anchors.centerIn: parent; text: "star"; size: 19; fill: row.g.fav ? 1 : 0; color: row.g.fav ? "#F5C542" : theme.fg }
            MouseArea { id: favArea; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: foton.toggleFav(row.g.key) }
        }
        Btn { anchors.verticalCenter: parent.verticalCenter; small: true; style: "outline"; icon: "edit"; text: tr.t("Editar"); onClicked: editGame.show(row.g) }
        PlayButton { anchors.verticalCenter: parent.verticalCenter; onClicked: foton.play(row.g.key) }
    }
}
