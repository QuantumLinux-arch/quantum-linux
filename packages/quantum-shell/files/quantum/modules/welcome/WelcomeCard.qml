import QtQuick
import qs.components

Item {
    id: card
    property bool selected: false
    property real rounding: 24
    default property alias contents: surface.data
    signal clicked()
    Rectangle {
        x: 1; y: hover.hovered ? 6 : 5; width: card.width-2; height: card.height
        radius: card.rounding; color: hover.hovered ? "#2316213a" : "#1016213a"
    }
    Rectangle {
        id: surface
        width: card.width; height: card.height; y: hover.hovered ? -6 : 0
        Behavior on y { NumberAnimation { duration: 180; easing.type: Easing.OutCubic } }
        radius: card.rounding; color: card.selected ? "#F4F8FF" : "#EEF5FE"
        MouseArea { anchors.fill: parent; cursorShape: Qt.PointingHandCursor; onClicked: card.clicked() }
        Rectangle {
            anchors.fill: parent; radius: parent.radius; color: "transparent"; z: 2
            border.width: card.selected ? 3 : 0; border.color: "#3A6DB5"
        }
        Rectangle {
            z: 3; anchors.right: parent.right; anchors.top: parent.top; anchors.margins: 18
            width: 32; height: 32; radius: 16; color: "#3A6DB5"; scale: card.selected ? 1 : 0
            Behavior on scale { NumberAnimation { duration: 350; easing.type: Easing.OutBack } }
            Icon { anchors.centerIn: parent; text: "check"; size: 22; color: "white" }
        }
    }
    HoverHandler { id: hover; cursorShape: Qt.PointingHandCursor }
}
