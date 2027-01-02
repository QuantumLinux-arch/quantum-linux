// SPDX-License-Identifier: GPL-3.0-or-later
import QtQuick
import QtQuick.Controls
import "Theme.js" as Theme

AbstractButton {
    id: card
    default property alias contents: surface.data
    property bool selected: false
    property bool interactive: true
    property bool showCheck: true
    property real lift: hovered ? -6 : 0
    Behavior on lift { NumberAnimation { duration: 250; easing.type: Easing.OutCubic } }
    hoverEnabled: interactive
    focusPolicy: interactive ? Qt.StrongFocus : Qt.NoFocus
    padding: 0
    implicitHeight: 104
    opacity: enabled ? 1 : 0.55
    background: Sombra {
        transform: Translate { y: card.lift }
        corner: 24
        spread: card.hovered ? 17 : 8
        offset: card.hovered ? 9 : 4
        strength: card.hovered ? 0.19 : 0.11
        Behavior on spread { NumberAnimation { duration: 250 } }
        Behavior on offset { NumberAnimation { duration: 250 } }
    }

    contentItem: Rectangle {
        id: surface
        transform: Translate { y: card.lift }
        radius: 24
        color: card.selected ? Theme.selected : Theme.card
        border.width: card.selected ? 3 : card.visualFocus ? 2 : 0
        border.color: Theme.accent

        Burbuja {
            anchors.right: parent.right
            anchors.top: parent.top
            anchors.margins: 11
            z: 2
            width: 32
            symbol: "check"
            selected: true
            scale: card.selected && card.showCheck ? 1 : 0
            visible: scale > 0
            Behavior on scale { NumberAnimation { duration: 320; easing.type: Easing.OutBack } }
        }
    }
}
