pragma ComponentBehavior: Bound

import QtQuick

Item {
    id: root

    required property color color
    readonly property bool running: burst.running
    property point origin
    property real progress: 0
    readonly property real ease: 1 - Math.pow(1 - progress, 3)

    function play(position: point): void {
        origin = position
        burst.restart()
    }

    function stop(): void {
        burst.stop()
    }

    visible: running
    opacity: 1 - progress

    NumberAnimation {
        id: burst
        target: root
        property: "progress"
        from: 0
        to: 1
        duration: 450
    }

    Repeater {
        model: 10
        Rectangle {
            required property int index
            readonly property real angle: index * Math.PI / 5
            readonly property real distance: 10 + 44 * root.ease

            x: root.origin.x - width / 2 + Math.cos(angle) * distance
            y: root.origin.y - height / 2 + Math.sin(angle) * distance
            width: 4
            height: 16 - 12 * root.progress
            radius: 2
            rotation: angle * 180 / Math.PI + 90
            color: root.color
        }
    }

    Rectangle {
        x: root.origin.x - width / 2
        y: root.origin.y - height / 2
        width: 10 + 100 * root.ease
        height: width
        radius: width / 2
        color: "transparent"
        border.width: 3
        border.color: root.color
    }
}
