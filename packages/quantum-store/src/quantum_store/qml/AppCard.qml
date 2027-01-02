import QtQuick
import QtQuick.Layouts

// Tarjeta de app en las grillas: ícono, nombre, resumen y origen.
Rectangle {
    id: card
    required property var app
    objectName: "card-" + app.key
    property int index: 0
    width: 236
    height: 128
    radius: theme.radiusLarge
    activeFocusOnTab: true
    Accessible.role: Accessible.Button
    Accessible.name: app.name + (app.summary ? ". " + app.summary : "")
    Accessible.description: theme.sourceName(app.source) + (app.installed ? tr.t(" · instalada") : "")
    Accessible.onPressAction: window.openApp(card.app.key)
    Keys.onReturnPressed: window.openApp(card.app.key)
    Keys.onSpacePressed: window.openApp(card.app.key)
    color: area.containsMouse ? theme.high : theme.card
    border.width: card.activeFocus ? 2 : 1
    border.color: card.activeFocus ? theme.primary : theme.alpha(theme.fg, area.containsMouse ? 0.10 : 0.05)
    scale: area.pressed ? 0.97 : area.containsMouse ? 1.03 : 1
    Behavior on color { ColorAnimation { duration: 150 } }
    Behavior on scale { NumberAnimation { duration: 320; easing.type: Easing.OutBack } }

    // entrada escalonada
    opacity: 0
    transform: Translate { id: slide; y: 16 }
    Component.onCompleted: { appear.start(); }
    ParallelAnimation {
        id: appear
        NumberAnimation { target: card; property: "opacity"; to: 1; duration: 280; easing.type: Easing.OutCubic }
        NumberAnimation { target: slide; property: "y"; to: 0; duration: 340; easing.type: Easing.OutCubic }
    }

    RowLayout {
        anchors.fill: parent
        anchors.margins: 16
        spacing: 14
        Rectangle {
            Layout.alignment: Qt.AlignTop
            implicitWidth: 64
            implicitHeight: 64
            radius: 18
            color: theme.alpha(theme.fg, 0.04)
            Image {
                anchors.centerIn: parent
                width: 52; height: 52
                source: theme.iconSource(card.app.icon)
                sourceSize: Qt.size(104, 104)
                asynchronous: true
                fillMode: Image.PreserveAspectFit
                smooth: true
            }
        }
        ColumnLayout {
            Layout.fillWidth: true
            Layout.fillHeight: true
            spacing: 4
            T { Layout.fillWidth: true; text: card.app.name; font.pixelSize: 15; font.weight: Font.Bold }
            T {
                Layout.fillWidth: true
                Layout.fillHeight: true
                text: card.app.summary
                color: theme.muted
                font.pixelSize: 13
                wrapMode: Text.WordWrap
                maximumLineCount: 2
                verticalAlignment: Text.AlignTop
            }
            RowLayout {
                spacing: 6
                SourceChip { source: card.app.source }
                Sym { visible: card.app.installed; text: "check_circle"; size: 16; fill: 1; color: theme.primary }
            }
        }
    }
    MouseArea {
        id: area
        anchors.fill: parent
        hoverEnabled: true
        cursorShape: Qt.PointingHandCursor
        onClicked: window.openApp(card.app.key)
    }
    Rectangle {
        anchors.fill: parent; radius: parent.radius; color: "transparent"
        border.width: card.activeFocus ? 2 : 0; border.color: theme.primary
        z: 4; visible: card.activeFocus
    }
}
