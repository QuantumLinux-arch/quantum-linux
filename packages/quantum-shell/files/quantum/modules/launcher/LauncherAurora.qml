pragma ComponentBehavior: Bound

import QtQuick
import QtQuick.Effects

Item {
    id: root

    required property color baseColor
    required property var colors
    property bool running: false
    property real phase: 0

    NumberAnimation on phase {
        running: root.running
        from: 0
        to: 2 * Math.PI
        duration: 60000
        loops: Animation.Infinite
    }

    Rectangle {
        anchors.fill: parent
        color: root.baseColor
        opacity: .62
    }

    Item {
        id: spots
        anchors.fill: parent
        visible: false
        layer.enabled: true

        Repeater {
            model: 4
            Rectangle {
                required property int index
                width: 900
                height: 700
                radius: 400
                x: parent.width * [100, 1000, 500, 1300][index] / 1920 + Math.sin(root.phase * 5 + index) * 120
                y: parent.height * [-200, 500, 600, -100][index] / 1080 + Math.cos(root.phase * 4 + index * 2) * 90
                color: root.colors[index]
                opacity: .55
            }
        }
    }

    MultiEffect {
        anchors.fill: parent
        source: spots
        blurEnabled: true
        blurMax: 64
        blur: 1
        autoPaddingEnabled: false
    }
}
