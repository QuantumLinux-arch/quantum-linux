// SPDX-License-Identifier: GPL-3.0-or-later
import QtQuick
import "Theme.js" as Theme

Item {
    default property alias content: body.data
    property real clock: 1500
    property int order: 0
    readonly property real progress: Theme.enter(clock, order)
    implicitHeight: body.childrenRect.height
    opacity: progress
    transform: Translate { y: (1 - progress) * 26 }

    Item {
        id: body
        anchors.fill: parent
    }
}
