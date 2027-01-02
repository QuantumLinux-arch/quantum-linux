// SPDX-License-Identifier: GPL-3.0-or-later
import QtQuick
import QtQuick.Controls
import "components"
import "components/Theme.js" as Theme

Pagina {
    id: page
    step: 3
    title: "Tu teclado"
    subtitle: "Escribe algo para probarlo."
    headerReserve: wide ? 340 : 0

    readonly property bool wide: width >= 920
    readonly property var layouts: config.keyboardLayoutsModel
    readonly property var variants: config.keyboardVariantsModel
    readonly property var models: config.keyboardModelsModel
    readonly property bool spanish: layoutPicker.currentValue === "es" ||
                                    layoutPicker.currentValue === "latam"
    property string pressedKey: ""

    Timer {
        id: releaseKey
        interval: 110
        onTriggered: page.pressedKey = ""
    }

    Entrada {
        width: page.header.parent.width
        implicitHeight: page.wide ? 1 : 58
        clock: page.clock
        order: 1
        z: 2

        Pildora {
            id: distribution
            anchors.right: parent.right
            y: page.wide ? -110 : 0
            width: Math.min(parent.width, 325)
            height: 58
            text: layoutPicker.currentText || "Distribución del teclado"
            symbol: "keyboard"
            trailingSymbol: "expand_more"
            onClicked: settings.open()

            Popup {
                id: settings
                focus: true
                width: distribution.width
                y: distribution.height + 6
                padding: 14
                background: Rectangle { radius: 24; color: Theme.card; border.color: Theme.az3 }
                contentItem: Column {
                    spacing: 10
                    Texto { text: "Distribución"; font.pixelSize: 16; color: Theme.muted }
                    Selector {
                        id: layoutPicker
                        width: parent.width
                        model: page.layouts
                        textRole: "label"
                        valueRole: "key"
                        searchable: true
                        currentIndex: page.layouts.currentIndex
                        onActivated: index => page.layouts.currentIndex = index
                    }
                    Texto { text: "Variante"; font.pixelSize: 16; color: Theme.muted }
                    Selector {
                        width: parent.width
                        model: page.variants
                        textRole: "label"
                        searchable: true
                        currentIndex: page.variants.currentIndex
                        onActivated: index => page.variants.currentIndex = index
                    }
                    Texto { text: "Modelo físico"; font.pixelSize: 16; color: Theme.muted }
                    Selector {
                        width: parent.width
                        model: page.models
                        textRole: "label"
                        searchable: true
                        currentIndex: page.models.currentIndex
                        onActivated: index => page.models.currentIndex = index
                    }
                }
            }
        }
    }

    Entrada {
        width: page.header.parent.width
        clock: page.clock
        order: 2
        Campo {
            width: parent.width
            height: Math.round(80 * page.typeScale)
            font.pixelSize: Math.round(32 * page.typeScale)
            placeholderText: "Escribe aquí…"
            Accessible.name: "Prueba del teclado"
            Keys.onPressed: event => {
                if (page.spanish && event.text.length === 1) {
                    page.pressedKey = event.text.toUpperCase();
                    releaseKey.restart();
                }
            }
        }
    }

    Entrada {
        width: page.header.parent.width
        clock: page.clock
        order: 3

        Column {
            id: piano
            readonly property real keyScale: Math.min(1, parent.width / 1140)
            width: parent.width
            spacing: 10 * keyScale
            topPadding: 8
            bottomPadding: 8

            Repeater {
                model: [
                    { keys: "1234567890'¿", offset: 0 },
                    { keys: "QWERTYUIOP´+", offset: 30 },
                    { keys: "ASDFGHJKLÑ{}", offset: 50 },
                    { keys: "<ZXCVBNM,.-", offset: 80 },
                    { keys: " ", offset: 0 }
                ]
                Row {
                    id: row
                    required property var modelData
                    x: modelData.keys === " " ? (piano.width - width) / 2
                                             : Math.max(0, (piano.width - 1120 * piano.keyScale) / 2)
                                               + modelData.offset * piano.keyScale
                    spacing: 10 * piano.keyScale

                    Repeater {
                        model: row.modelData.keys.split("")
                        Item {
                            id: key
                            required property string modelData
                            readonly property bool lit: page.pressedKey === modelData
                            width: (modelData === " " ? 520 : 84) * piano.keyScale
                            height: 72 * piano.keyScale

                            Rectangle {
                                anchors.fill: parent
                                anchors.topMargin: 3
                                radius: 14
                                color: Theme.card
                            }
                            Rectangle {
                                width: parent.width
                                height: parent.height
                                y: key.lit ? -4 : 0
                                radius: 14
                                color: key.lit ? Theme.az : "white"
                                border.color: Theme.az3
                                Behavior on y { NumberAnimation { duration: key.lit ? 80 : 290; easing.type: Easing.OutCubic } }
                                Behavior on color { ColorAnimation { duration: key.lit ? 80 : 290 } }

                                Texto {
                                    anchors.centerIn: parent
                                    text: key.modelData
                                    color: text === "Ñ" ? Theme.accent : Theme.ink
                                    font.pixelSize: Math.max(12, Math.round(22 * piano.keyScale))
                                    font.weight: text === "Ñ" ? Font.ExtraBold : Font.DemiBold
                                }
                            }
                        }
                    }
                }
            }
        }
    }
}
