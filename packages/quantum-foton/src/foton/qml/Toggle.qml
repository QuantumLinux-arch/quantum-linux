import QtQuick

// Interruptor pequeño (la perilla salta con OutBack).
Rectangle {
    id: tg
    property bool on: false
    signal clicked
    implicitWidth: 40; implicitHeight: 24; radius: 12
    color: on ? theme.indigo : Qt.rgba(1, 1, 1, 0.14)
    Behavior on color { ColorAnimation { duration: 200 } }
    Rectangle {
        width: 18; height: 18; radius: 9
        y: 3; x: tg.on ? tg.width - width - 3 : 3
        color: "white"
        Behavior on x { NumberAnimation { duration: 380; easing.type: Easing.OutBack } }
    }
    MouseArea { anchors.fill: parent; anchors.margins: -6; cursorShape: Qt.PointingHandCursor; onClicked: tg.clicked() }
}
