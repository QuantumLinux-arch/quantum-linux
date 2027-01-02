// SPDX-License-Identifier: GPL-3.0-or-later
import io.calamares.ui 1.0
import QtQuick
import QtQuick.Controls
import "components"
import "components/Theme.js" as Theme

Rectangle {
    id: page
    anchors.fill: parent
    color: "white"
    property bool activatedInCalamares: false
    property real clock: 0
    readonly property bool failed: config.failed
    readonly property real typeScale: Math.max(0.54, Math.min(1, width / 1150, height / 720))

    function onActivate() { reveal.restart(); }
    function onLeave() { reveal.stop(); }
    onVisibleChanged: if (visible) onActivate(); else onLeave()
    Component.onCompleted: if (visible) onActivate()

    NumberAnimation {
        id: reveal
        target: page
        property: "clock"
        from: 0
        to: 2100
        duration: 2100
    }

    Flickable {
        id: scroll
        anchors.fill: parent
        clip: true
        contentWidth: width
        contentHeight: Math.max(page.height, content.height + 48)
        boundsBehavior: Flickable.StopAtBounds
        ScrollBar.vertical: ScrollBar {}

        Column {
            id: content
            x: Theme.inset(page.width)
            y: Math.max(24, (scroll.height - height) / 2)
            width: scroll.width - 2 * x
            spacing: 22 * page.typeScale

            Item {
                id: emblem
                anchors.horizontalCenter: parent.horizontalCenter
                width: 216 * page.typeScale
                height: width + 24 * page.typeScale

                Repeater {
                    model: page.failed ? 0 : 3
                    Rectangle {
                        required property int index
                        readonly property real progress: Math.max(0, Math.min(1, (page.clock - 200 - index * 180) / 900))
                        anchors.horizontalCenter: parent.horizontalCenter
                        anchors.verticalCenter: disk.verticalCenter
                        width: disk.width * (1 + progress * 0.95)
                        height: width
                        radius: width / 2
                        color: "transparent"
                        border.width: 2
                        border.color: index === 1 ? Theme.az : Theme.accent
                        opacity: progress > 0 ? (1 - progress) * 0.46 : 0
                    }
                }

                Sombra {
                    anchors.fill: disk
                    corner: disk.radius
                    spread: 25
                    tint: Theme.az2
                    strength: 0.34
                    scale: disk.scale
                }

                Rectangle {
                    id: disk
                    anchors.horizontalCenter: parent.horizontalCenter
                    y: 12 * page.typeScale
                    width: emblem.width
                    height: width
                    radius: width / 2
                    color: page.failed ? "#FFF6E5" : Theme.az
                    scale: page.clock > 30 ? 1 : 0
                    Behavior on scale { NumberAnimation { duration: 650; easing.type: Easing.OutBack } }


                    Canvas {
                        visible: !page.failed
                        anchors.fill: parent
                        onPaint: {
                            const ctx = getContext("2d");
                            ctx.reset();
                            ctx.translate(width / 2, height / 2);
                            Theme.star(ctx, width * 70 / 216);
                            ctx.fillStyle = "white";
                            ctx.fill();
                        }
                    }
                    Icono {
                        anchors.centerIn: parent
                        visible: page.failed
                        text: "error"
                        color: Theme.error
                        font.pixelSize: Math.round(95 * page.typeScale)
                    }
                }
            }

            Row {
                anchors.horizontalCenter: parent.horizontalCenter
                Accessible.name: page.failed ? "Algo salió mal" : "Todo listo."
                visible: !page.failed
                Repeater {
                    model: "Todo listo.".split("")
                    Item {
                        id: letter
                        required property int index
                        required property string modelData
                        readonly property real progress: Theme.enter(page.clock - 230 - index * 35, 0)
                        width: glyph.implicitWidth
                        height: glyph.implicitHeight
                        clip: true

                        Texto {
                            id: glyph
                            y: (1 - letter.progress) * height
                            opacity: letter.progress
                            text: letter.modelData
                            font.pixelSize: Math.round(Math.min(110 * page.typeScale, content.width / 5.2))
                            font.weight: Font.ExtraBold
                        }
                    }
                }
            }

            Texto {
                visible: page.failed
                width: parent.width
                text: "Algo salió mal"
                horizontalAlignment: Text.AlignHCenter
                font.pixelSize: Math.round(76 * page.typeScale)
                font.weight: Font.ExtraBold
                wrapMode: Text.WordWrap
            }

            Texto {
                width: parent.width
                opacity: Theme.enter(page.clock - 440, 0)
                text: page.failed ? config.failureMessage
                      : "Quantum ya está en tu PC. Reinicia para empezar a usarlo."
                textFormat: page.failed ? Text.AutoText : Text.PlainText
                horizontalAlignment: Text.AlignHCenter
                color: Theme.muted
                font.pixelSize: Math.round(26 * page.typeScale)
                wrapMode: Text.Wrap
            }
            Texto {
                width: parent.width
                visible: page.failed && text.length > 0
                text: page.failed ? config.failureDetails : ""
                textFormat: Text.AutoText
                color: Theme.muted
                wrapMode: Text.Wrap
                horizontalAlignment: Text.AlignHCenter
            }

            Flow {
                id: buttons
                readonly property real buttonWidth: Math.min(300, content.width)
                anchors.horizontalCenter: parent.horizontalCenter
                width: Math.min(content.width, buttonWidth * 2 + spacing)
                spacing: 14
                opacity: Theme.enter(page.clock - 550, 0)
                Pildora {
                    width: buttons.buttonWidth
                    height: 64
                    visible: !page.failed
                    selected: true
                    symbol: "restart_alt"
                    text: "Reiniciar ahora"
                    onClicked: config.doRestart(true)
                }
                Pildora {
                    width: buttons.buttonWidth
                    height: 64
                    visible: page.failed && ViewManager.logFilePath.length > 0
                    selected: true
                    symbol: "description"
                    text: "Ver el registro"
                    onClicked: Qt.openUrlExternally("file://" + ViewManager.logFilePath)
                }
                Pildora {
                    width: buttons.buttonWidth
                    height: 64
                    outlined: true
                    text: "Seguir probando"
                    onClicked: {
                        config.restartNowWanted = false;
                        ViewManager.quit();
                    }
                }
            }
        }
    }
}
