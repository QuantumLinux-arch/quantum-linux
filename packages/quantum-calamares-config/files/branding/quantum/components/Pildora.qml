// SPDX-License-Identifier: GPL-3.0-or-later
import QtQuick
import QtQuick.Controls
import "Theme.js" as Theme

Button {
    id: button
    property string symbol
    property string trailingSymbol
    property bool selected: false
    property bool outlined: false
    property int textSize: 18
    leftPadding: 18
    rightPadding: 18
    topPadding: 8
    bottomPadding: 8
    hoverEnabled: true
    implicitHeight: 48
    implicitWidth: caption.implicitWidth + leftPadding + rightPadding
                   + (symbol ? 33 : 0) + (trailingSymbol ? 33 : 0)
    opacity: enabled ? 1 : 0.5
    background: Rectangle {
        radius: height / 2
        color: button.selected ? Theme.ink : button.hovered ? Theme.az3
               : button.outlined ? "white" : Theme.card
        border.width: button.outlined || button.visualFocus ? 2 : 0
        border.color: button.visualFocus ? Theme.accent : Theme.az3
    }

    contentItem: Item {
        Row {
            anchors.centerIn: parent
            spacing: 9
            Icono {
                anchors.verticalCenter: parent.verticalCenter
                visible: button.symbol.length > 0
                text: button.symbol
                color: button.selected ? "white" : Theme.accent
                font.pixelSize: 24
            }
            Texto {
                id: caption
                anchors.verticalCenter: parent.verticalCenter
                width: Math.max(0, Math.min(implicitWidth, button.availableWidth - (button.symbol ? 33 : 0)
                                - (button.trailingSymbol ? 33 : 0)))
                elide: Text.ElideRight
                text: button.text
                color: button.selected ? "white" : Theme.ink
                font.pixelSize: button.textSize
                font.weight: Font.Bold
            }
            Icono {
                anchors.verticalCenter: parent.verticalCenter
                visible: button.trailingSymbol.length > 0
                text: button.trailingSymbol
                color: button.selected ? "white" : Theme.accent
                font.pixelSize: 24
            }
        }
    }
}
