// SPDX-License-Identifier: GPL-3.0-or-later
import QtQuick
import QtQuick.Controls
import "Theme.js" as Theme

ComboBox {
    id: selector
    property string emptyLabel: "Selecciona una opción"
    property alias searchText: search.text
    property bool searchable: false
    implicitHeight: 48
    leftPadding: 14
    rightPadding: 36
    textRole: ""
    font.family: "Inter"
    font.pixelSize: 20

    background: Rectangle {
        radius: 16
        color: "white"
        border.color: selector.activeFocus ? Theme.accent : Theme.az3
        border.width: 2
    }
    contentItem: Texto {
        text: selector.currentIndex >= 0 ? selector.currentText : selector.emptyLabel
        font: selector.font
        elide: Text.ElideRight
        verticalAlignment: Text.AlignVCenter
    }
    indicator: Icono {
        x: selector.width - width - 10
        anchors.verticalCenter: parent.verticalCenter
        text: "expand_more"
        color: Theme.accent
        font.pixelSize: 23
    }
    delegate: ItemDelegate {
        required property int index
        width: ListView.view.width
        text: selector.textAt(index)
        readonly property bool matches: !selector.searchable ||
                                        text.toLowerCase().includes(selector.searchText.trim().toLowerCase())
        height: matches ? implicitHeight : 0
        visible: matches
        highlighted: selector.highlightedIndex === index
        contentItem: Texto {
            text: parent.text
            font.pixelSize: 17
            elide: Text.ElideRight
            verticalAlignment: Text.AlignVCenter
        }
        background: Rectangle {
            radius: 10
            color: parent.highlighted || parent.hovered ? Theme.card : "white"
        }
    }
    popup: Popup {
        focus: true
        y: selector.height + 4
        width: selector.width
        padding: 6
        implicitHeight: Math.min(340, list.contentHeight + search.height + 12)
        onOpened: if (selector.searchable) search.forceActiveFocus()
        onClosed: search.clear()
        background: Rectangle {
            color: "white"
            radius: 16
            border.color: Theme.az3
            border.width: 2
        }
        contentItem: Column {
            Campo {
                id: search
                width: parent.width
                height: selector.searchable ? 42 : 0
                visible: selector.searchable
                font.pixelSize: 16
                placeholderText: "Buscar…"
            }
            ListView {
                id: list
                width: parent.width
                height: parent.height - search.height
                clip: true
                model: selector.popup.visible ? selector.delegateModel : null
                currentIndex: selector.highlightedIndex
                ScrollBar.vertical: ScrollBar {}
            }
        }
    }
}
