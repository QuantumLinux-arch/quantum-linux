// SPDX-License-Identifier: GPL-3.0-or-later
import QtQuick
import "Theme.js" as Theme

Rectangle {
    id: bubble
    property alias symbol: glyph.text
    property bool selected: false
    width: 62
    height: width
    radius: width / 2
    color: selected ? Theme.accent : Theme.az

    Icono {
        id: glyph
        anchors.centerIn: parent
        color: bubble.selected ? "white" : Theme.ink
        font.pixelSize: Math.round(bubble.width * 0.53)
    }
}
