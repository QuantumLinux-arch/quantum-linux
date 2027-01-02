// SPDX-License-Identifier: GPL-3.0-or-later
import QtQuick
import QtQuick.Controls
import "Theme.js" as Theme

TextField {
    id: field
    implicitHeight: 60
    leftPadding: 18
    rightPadding: 18
    font.family: "Inter"
    font.pixelSize: 22
    color: Theme.ink
    placeholderTextColor: Theme.muted
    selectionColor: Theme.accent
    background: Rectangle {
        radius: 16
        color: "white"
        border.color: field.activeFocus ? Theme.accent : Theme.az3
        border.width: field.activeFocus ? 3 : 2
    }
}
