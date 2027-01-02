import QtQuick
import QtQuick.Layouts

// Portada de un juego (2:3) con brillo al pasar el mouse y botón Jugar.
Item {
    id: card
    property var g
    property int order: 0
    property string size: "m"                 // s | m | l
    property real cardWidth: 0                // la asigna la rejilla responsiva
    readonly property real k: size === "s" ? 0.76 : size === "l" ? 1.25 : 1
    readonly property real w: cardWidth > 0 ? cardWidth : 196 * k
    readonly property bool hot: area.containsMouse || starBtn.hovered || moreBtn.hovered
    width: w
    height: w * 1.5 + 36
    activeFocusOnTab: true
    Accessible.role: Accessible.Button
    Accessible.name: g.name + " — " + window.srcName(g.source)
    Accessible.description: window.ago(g.lastPlayed)
    Accessible.onPressAction: foton.play(card.g.key)
    Keys.onReturnPressed: foton.play(card.g.key)
    Keys.onSpacePressed: foton.play(card.g.key)

    opacity: 0
    transform: Translate { id: slide; y: 18 }
    Component.onCompleted: appear.start()
    SequentialAnimation {
        id: appear
        PauseAnimation { duration: Math.min(card.order, 14) * 35 }
        ParallelAnimation {
            NumberAnimation { target: card; property: "opacity"; to: 1; duration: 300; easing.type: Easing.OutCubic }
            NumberAnimation { target: slide; property: "y"; to: 0; duration: 380; easing.type: Easing.OutCubic }
        }
    }

    // brillo de color detrás de la portada
    Rectangle {
        anchors.fill: cover
        anchors.margins: -4
        radius: 24
        opacity: area.containsMouse ? 1 : 0
        Behavior on opacity { NumberAnimation { duration: 200 } }
        gradient: Gradient {
            GradientStop { position: 0; color: theme.cyan }
            GradientStop { position: 0.5; color: theme.indigo }
            GradientStop { position: 1; color: theme.violet }
        }
        scale: cover.scale
    }

    Rectangle {
        id: cover
        width: parent.width
        height: parent.width * 1.5
        radius: Math.max(14, Math.min(22, parent.width * 0.09))
        opacity: card.g.hidden ? 0.45 : 1
        color: theme.card
        // se inclina siguiendo el mouse
        transform: [
            Rotation { origin.x: cover.width / 2; origin.y: cover.height / 2; axis { x: 0; y: 1; z: 0 }
                       angle: area.containsMouse ? (area.mouseX / cover.width - 0.5) * 14 : 0
                       Behavior on angle { NumberAnimation { duration: 220; easing.type: Easing.OutCubic } } },
            Rotation { origin.x: cover.width / 2; origin.y: cover.height / 2; axis { x: 1; y: 0; z: 0 }
                       angle: area.containsMouse ? (0.5 - area.mouseY / cover.height) * 14 : 0
                       Behavior on angle { NumberAnimation { duration: 220; easing.type: Easing.OutCubic } } }
        ]
        scale: area.pressed ? 0.97 : area.containsMouse ? 1.04 : 1
        Behavior on scale { NumberAnimation { duration: 220; easing.type: Easing.OutCubic } }
        Rectangle {
            anchors.fill: parent; radius: parent.radius; color: "transparent"
            border.width: card.activeFocus ? 2 : 0; border.color: theme.primary
            z: 5; visible: card.activeFocus
        }

        RoundImage {
            id: art
            anchors.fill: parent
            radius: cover.radius
            source: window.img(card.g.cover)
            sourceSize: Qt.size(400, 600)
            visible: status === Image.Ready
        }
        // sin portada: degradado con el ícono y el nombre
        Rectangle {
            anchors.fill: parent
            radius: cover.radius
            visible: !art.visible
            gradient: Gradient {
                GradientStop { position: 0; color: theme.high }
                GradientStop { position: 1; color: theme.alpha(theme.indigo, 0.55) }
            }
            ColumnLayout {
                anchors.centerIn: parent
                width: parent.width - 30
                spacing: 14
                Image {
                    Layout.alignment: Qt.AlignHCenter
                    source: "image://icon/" + (card.g.icon || "applications-games")
                    sourceSize: Qt.size(192, 192)
                    Layout.preferredWidth: 96; Layout.preferredHeight: 96
                }
                T { Layout.fillWidth: true; horizontalAlignment: Text.AlignHCenter; text: card.g.name; font.pixelSize: 17; font.weight: Font.Bold; wrapMode: Text.WordWrap; maximumLineCount: 3 }
            }
        }
        // Jugar al pasar el mouse
        Rectangle {
            anchors.fill: parent
            radius: cover.radius
            color: Qt.rgba(0, 0, 0, 0.35)
            opacity: area.containsMouse ? 1 : 0
            Behavior on opacity { NumberAnimation { duration: 180 } }
            Rectangle {
                anchors.centerIn: parent
                width: 72; height: 72; radius: 36
                color: "white"
                scale: area.containsMouse ? 1 : 0.6
                Behavior on scale { NumberAnimation { duration: 260; easing.type: Easing.OutBack } }
                Sym { anchors.centerIn: parent; anchors.horizontalCenterOffset: 3; text: "play_arrow"; size: 44; fill: 1; color: theme.indigo }
            }
        }
        // origen
        Rectangle {
            visible: card.size !== "s" || area.containsMouse
            anchors.left: parent.left; anchors.top: parent.top; anchors.margins: 10
            implicitWidth: srcTxt.implicitWidth + 16; implicitHeight: 24; radius: 12
            color: Qt.rgba(0, 0, 0, 0.55)
            T { id: srcTxt; anchors.centerIn: parent; text: window.srcName(card.g.source); color: "white"; font.pixelSize: 12; font.weight: Font.Bold }
        }
    }
    T {
        anchors.top: cover.bottom; anchors.topMargin: 10
        width: parent.width
        text: card.g.name
        elide: Text.ElideRight
        font.pixelSize: card.size === "s" ? 13 : 14; font.weight: Font.DemiBold
    }
    // Roblox sin instalar: «Jugar» lo instala primero
    Rectangle {
        visible: card.g.installed === false
        anchors.right: cover.right; anchors.bottom: cover.bottom; anchors.margins: 10
        implicitWidth: instTxt.implicitWidth + 18; implicitHeight: 26; radius: 13
        color: Qt.rgba(0, 0, 0, 0.65)
        T { id: instTxt; anchors.centerIn: parent; text: tr.t("Instalar y jugar"); color: "white"; font.pixelSize: 12; font.weight: Font.Bold }
    }

    MouseArea {
        id: area
        anchors.fill: cover
        hoverEnabled: true
        cursorShape: Qt.PointingHandCursor
        acceptedButtons: Qt.LeftButton | Qt.RightButton
        onClicked: m => m.button === Qt.RightButton ? editGame.show(card.g) : window.launch(card.g)
    }
    // favorito (siempre visible si lo es; al pasar el mouse para marcarlo) y editar
    Row {
        anchors.right: cover.right; anchors.top: cover.top; anchors.margins: 8
        spacing: 6
        z: 2
        CardBtn { id: starBtn; icon: "star"; filled: card.g.fav; tint: card.g.fav ? "#F5C542" : "white"; visible: card.g.fav || card.hot; onClicked: foton.toggleFav(card.g.key) }
        CardBtn { id: moreBtn; icon: "more_horiz"; visible: card.hot; onClicked: editGame.show(card.g) }
    }
    Rectangle {
        visible: card.g.hidden
        anchors.horizontalCenter: cover.horizontalCenter; anchors.bottom: cover.bottom; anchors.bottomMargin: 10
        implicitWidth: hidTxt.implicitWidth + 18; implicitHeight: 24; radius: 12
        color: Qt.rgba(0, 0, 0, 0.7)
        T { id: hidTxt; anchors.centerIn: parent; text: tr.t("Oculto"); color: "white"; font.pixelSize: 12; font.weight: Font.Bold }
    }

    component CardBtn: Rectangle {
        id: cb
        property string icon
        property bool filled: false
        property color tint: "white"
        property bool hovered: cbArea.containsMouse
        signal clicked
        width: 32; height: 32; radius: 16
        color: cbArea.containsMouse ? Qt.rgba(0, 0, 0, 0.8) : Qt.rgba(0, 0, 0, 0.55)
        Sym { anchors.centerIn: parent; text: cb.icon; size: 19; fill: cb.filled ? 1 : 0; color: cb.tint }
        MouseArea { id: cbArea; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: cb.clicked() }
    }
}
