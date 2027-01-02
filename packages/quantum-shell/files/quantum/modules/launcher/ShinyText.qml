pragma ComponentBehavior: Bound

import QtQuick

Row {
    id: root

    required property string text
    required property font font
    required property color baseColor
    required property color accent
    property bool running: false
    property real shine: -0.3

    NumberAnimation on shine {
        running: root.running && root.visible
        from: -0.3
        to: 1.3
        duration: 2200
        loops: Animation.Infinite
        onStopped: root.shine = -0.3
    }

    Repeater {
        model: root.text.length
        Text {
            required property int index
            readonly property real glow: root.running ? Math.exp(-Math.pow(index / root.text.length - root.shine, 2) * 60) : 0
            text: root.text.charAt(index)
            font: root.font
            color: Qt.tint(root.baseColor, Qt.rgba(root.accent.r, root.accent.g, root.accent.b, glow))
        }
    }
}
