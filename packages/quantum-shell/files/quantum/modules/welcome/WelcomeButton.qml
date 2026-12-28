import QtQuick
import qs.components

Rectangle {
    id: button
    required property string label
    property bool primary: false
    property bool arrow: false
    property string symbol: ""
    signal clicked()
    implicitWidth: Math.max(150, contents.width+66); implicitHeight: 64
    radius: height/2; color: primary ? "#16213A" : "white"
    border.color: primary ? color : "#D7E7FB"; border.width: 2
    scale: tap.pressed ? .96 : 1
    Behavior on scale { NumberAnimation { duration: 130 } }
    Row {
        id: contents
        anchors.centerIn: parent; spacing: 12
        Icon { visible: button.symbol!==""; anchors.verticalCenter: parent.verticalCenter; text: button.symbol; size: 28; color: labelText.color }
        Text { id: labelText; anchors.verticalCenter: parent.verticalCenter; text: button.label; color: button.primary ? "white" : "#16213A"; font.family: "Inter"; font.pixelSize: 22; font.weight: Font.Bold }
        Icon { visible: button.arrow; anchors.verticalCenter: parent.verticalCenter; text: "arrow_forward"; size: 26; color: labelText.color }
    }
    MouseArea { id: tap; anchors.fill: parent; cursorShape: Qt.PointingHandCursor; onClicked: button.clicked() }
}
