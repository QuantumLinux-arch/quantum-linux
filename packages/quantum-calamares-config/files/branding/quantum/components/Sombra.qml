// SPDX-License-Identifier: GPL-3.0-or-later
import QtQuick

Item {
    id: shadow
    property real corner: 24
    property real spread: 9
    property real offset: 4
    property color tint: "#3A6DB5"
    property real strength: 0.13

    // Capas suaves que también se dibujan con el renderizador por software.
    Repeater {
        model: 6
        Rectangle {
            required property int index
            readonly property real blur: shadow.spread * (6 - index) / 6
            x: -blur
            y: shadow.offset - blur
            width: shadow.width + 2 * blur
            height: shadow.height + 2 * blur
            radius: shadow.corner + blur
            color: shadow.tint
            opacity: shadow.strength * (index + 1) / 21
        }
    }
}
