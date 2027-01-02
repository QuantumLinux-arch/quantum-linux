import QtQuick
import QtQuick.Layouts

// Controles de juego: cuáles están conectados, su batería, la prueba de botones (el dibujo se ilumina
// al apretar) y la vibración.
Overlay {
    id: c
    cardWidth: 900
    cardHeight: 640
    property int sel: 0
    readonly property var list: foton.pads || []
    readonly property var pad: list[Math.min(sel, list.length - 1)] || null
    readonly property var st: foton.padState || ({ buttons: [], axes: {} })
    function on(b) { return (st.buttons || []).indexOf(b) >= 0; }
    function ax(a) { return (st.axes || {})[a] || 0; }
    readonly property bool ps: pad && pad.kind === "playstation"

    onShownChanged: { if (shown) { foton.refreshPads(); forceActiveFocus(); } else foton.stopPadTest(); }
    onPadChanged: if (shown) foton.testPad(pad ? pad.path : "")
    Timer { interval: 2000; repeat: true; running: c.shown; onTriggered: foton.refreshPads() }

    ColumnLayout {
        anchors.fill: parent
        anchors.margins: 30
        spacing: 18

        RowLayout {
            Layout.fillWidth: true
            spacing: 12
            Sym { text: "sports_esports"; size: 30; fill: 1; color: theme.primary }
            T { text: tr.t("Controles"); font.pixelSize: 24; font.weight: Font.Black }
            Item { Layout.fillWidth: true }
            Btn { small: true; style: "tonal"; icon: "close"; text: tr.t("Cerrar"); onClicked: c.close() }
        }

        // sin controles
        ColumnLayout {
            visible: c.list.length === 0
            Layout.fillWidth: true; Layout.fillHeight: true
            spacing: 12
            Item { Layout.fillHeight: true }
            Sym { Layout.alignment: Qt.AlignHCenter; text: "videogame_asset_off"; size: 72; color: theme.muted }
            T { Layout.alignment: Qt.AlignHCenter; text: tr.t("Conecta un control"); font.pixelSize: 20; font.weight: Font.Bold }
            T { Layout.alignment: Qt.AlignHCenter; Layout.maximumWidth: 560; horizontalAlignment: Text.AlignHCenter; wrapMode: Text.Wrap; color: theme.muted
                text: tr.t("Con cable USB, o por Bluetooth desde el panel rápido. Funcionan los de Xbox, PlayStation, Nintendo y la mayoría de los genéricos.") }
            Item { Layout.fillHeight: true }
        }

        // los controles conectados
        RowLayout {
            visible: c.list.length > 0
            Layout.fillWidth: true
            spacing: 10
            Repeater {
                model: c.list
                Rectangle {
                    id: chip
                    required property var modelData
                    required property int index
                    readonly property bool active: c.sel === index
                    implicitWidth: chipRow.implicitWidth + 32; implicitHeight: 52; radius: 26
                    color: active ? theme.primaryContainer : chipArea.containsMouse ? theme.high : theme.card
                    RowLayout {
                        id: chipRow
                        anchors.centerIn: parent; spacing: 10
                        Sym { text: "sports_esports"; fill: 1; color: chip.active ? theme.onPrimaryContainer : theme.fg }
                        T { text: chip.modelData.name; font.weight: Font.DemiBold; color: chip.active ? theme.onPrimaryContainer : theme.fg; Layout.maximumWidth: 260 }
                        // batería
                        RowLayout {
                            visible: chip.modelData.battery >= 0
                            spacing: 2
                            Sym { size: 18; color: chip.modelData.battery <= 20 ? theme.error : chip.active ? theme.onPrimaryContainer : theme.muted
                                  text: chip.modelData.charging ? "battery_charging_full" : chip.modelData.battery > 80 ? "battery_full"
                                      : chip.modelData.battery > 50 ? "battery_5_bar" : chip.modelData.battery > 20 ? "battery_3_bar" : "battery_alert" }
                            T { text: chip.modelData.battery + " %"; font.pixelSize: 13; color: chip.active ? theme.onPrimaryContainer : theme.muted }
                        }
                    }
                    MouseArea { id: chipArea; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: c.sel = chip.index }
                }
            }
            Item { Layout.fillWidth: true }
            Btn { visible: !!c.pad && c.pad.rumble; icon: "vibration"; text: tr.t("Probar vibración"); onClicked: foton.rumble(c.pad.path) }
        }

        // ------------------------------------------------------------ el dibujo del control
        Item {
            visible: c.list.length > 0
            Layout.fillWidth: true; Layout.fillHeight: true
            Item {
                id: padArt
                width: 560; height: 330
                anchors.centerIn: parent

                // gatillos (barras que se llenan)
                Repeater {
                    model: [{ k: "lt", x: 70, t: c.ps ? "L2" : "LT" }, { k: "rt", x: 410, t: c.ps ? "R2" : "RT" }]
                    Rectangle {
                        required property var modelData
                        x: modelData.x; y: 0; width: 80; height: 26; radius: 9
                        color: theme.high; clip: true
                        Rectangle { width: parent.width * c.ax(modelData.k); height: parent.height; color: theme.primary; radius: 9 }
                        T { anchors.centerIn: parent; text: modelData.t; font.pixelSize: 12; font.weight: Font.Bold }
                    }
                }
                // botones de hombro
                Repeater {
                    model: [{ k: "lb", x: 60, t: c.ps ? "L1" : "LB" }, { k: "rb", x: 400, t: c.ps ? "R1" : "RB" }]
                    Rectangle {
                        required property var modelData
                        x: modelData.x; y: 34; width: 100; height: 24; radius: 12
                        color: c.on(modelData.k) ? theme.primary : theme.highest
                        T { anchors.centerIn: parent; text: modelData.t; font.pixelSize: 12; font.weight: Font.Bold; color: c.on(modelData.k) ? theme.onPrimary : theme.fg }
                    }
                }
                // cuerpo
                Rectangle {
                    x: 20; y: 64; width: 520; height: 250; radius: 110
                    color: theme.card
                    border.width: 2; border.color: theme.alpha(theme.fg, 0.08)
                }
                // palancas
                component Stick: Item {
                    id: sk
                    property string kx; property string ky; property string btn
                    width: 86; height: 86
                    Rectangle { anchors.fill: parent; radius: width / 2; color: theme.low; border.width: 2; border.color: theme.alpha(theme.fg, 0.1) }
                    Rectangle {
                        width: 46; height: 46; radius: 23
                        x: (sk.width - width) / 2 + c.ax(sk.kx) * 18
                        y: (sk.height - height) / 2 + c.ax(sk.ky) * 18
                        color: c.on(sk.btn) ? theme.primary : theme.highest
                        Behavior on x { NumberAnimation { duration: 40 } }
                        Behavior on y { NumberAnimation { duration: 40 } }
                    }
                }
                Stick { x: c.ps ? 170 : 90; y: c.ps ? 200 : 110; kx: "lx"; ky: "ly"; btn: "ls" }
                Stick { x: c.ps ? 304 : 304; y: 200; kx: "rx"; ky: "ry"; btn: "rs" }
                // cruceta
                Item {
                    x: c.ps ? 82 : 170; y: c.ps ? 112 : 196; width: 90; height: 90
                    Repeater {
                        model: [{ k: "up", x: 30, y: 0, hx: 0, hy: -1 }, { k: "down", x: 30, y: 60, hx: 0, hy: 1 },
                                { k: "left", x: 0, y: 30, hx: -1, hy: 0 }, { k: "right", x: 60, y: 30, hx: 1, hy: 0 }]
                        Rectangle {
                            required property var modelData
                            readonly property bool down: c.on(modelData.k) || (modelData.hx !== 0 && c.ax("hatx") === modelData.hx) || (modelData.hy !== 0 && c.ax("haty") === modelData.hy)
                            x: modelData.x; y: modelData.y; width: 30; height: 30; radius: 7
                            color: down ? theme.primary : theme.highest
                        }
                    }
                }
                // botones de acción
                Repeater {
                    model: [{ k: "y", x: 425, y: 104, t: c.ps ? "△" : "Y", col: "#F5C542" }, { k: "x", x: 385, y: 144, t: c.ps ? "□" : "X", col: "#4A90E2" },
                            { k: "b", x: 465, y: 144, t: c.ps ? "○" : "B", col: "#E5484D" }, { k: "a", x: 425, y: 184, t: c.ps ? "✕" : "A", col: "#3DBE6B" }]
                    Rectangle {
                        required property var modelData
                        x: modelData.x; y: modelData.y; width: 40; height: 40; radius: 20
                        color: c.on(modelData.k) ? modelData.col : theme.highest
                        scale: c.on(modelData.k) ? 0.92 : 1
                        Behavior on scale { NumberAnimation { duration: 80 } }
                        T { anchors.centerIn: parent; text: modelData.t; font.pixelSize: 16; font.weight: Font.Black
                            color: c.on(modelData.k) ? "white" : modelData.col }
                    }
                }
                // centrales
                Repeater {
                    model: [{ k: "select", x: 222 }, { k: "home", x: 268 }, { k: "start", x: 314 }]
                    Rectangle {
                        required property var modelData
                        x: modelData.x; y: modelData.k === "home" ? 112 : 120; width: modelData.k === "home" ? 30 : 24; height: width; radius: width / 2
                        color: c.on(modelData.k) ? theme.primary : theme.highest
                    }
                }
            }
        }

        T {
            visible: c.list.length > 0
            Layout.alignment: Qt.AlignHCenter
            color: theme.muted
            text: tr.t("Aprieta los botones y mueve las palancas: el dibujo se ilumina si funcionan.")
        }
    }
}
