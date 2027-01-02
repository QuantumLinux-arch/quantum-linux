// SPDX-License-Identifier: GPL-3.0-or-later
import QtQuick
import "Theme.js" as Theme

Column {
    id: header
    property string step
    property string title
    property string subtitle
    property real scaleFactor: 1
    spacing: 8 * scaleFactor

    Texto {
        text: header.step
        color: Theme.accent
        font.pixelSize: 15
        font.weight: Font.Bold
        font.letterSpacing: 2
    }
    Texto {
        width: parent.width
        text: header.title
        font.pixelSize: Math.round(56 * header.scaleFactor)
        font.weight: Font.ExtraBold
        wrapMode: Text.WordWrap
    }
    Texto {
        width: parent.width
        text: header.subtitle
        color: Theme.muted
        font.pixelSize: Math.round(22 * header.scaleFactor)
        wrapMode: Text.WordWrap
    }
}
