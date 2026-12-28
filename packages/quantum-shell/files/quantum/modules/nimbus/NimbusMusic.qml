import QtQuick
import QtQuick.Layouts
import Quickshell.Widgets
import qs.services
import qs.components

// Música: carátula, título, barra de progreso y controles (la pausa es un engranaje).
NimbusPage {
    id: page
    readonly property var p: Nimbus.player
    Timer { running: page.on && Nimbus.open && Nimbus.playing; interval: 1000; repeat: true; onTriggered: page.p?.positionChanged() }
    function fmt(s: real): string { s = Math.max(0, Math.floor(s)); return Math.floor(s / 60) + ":" + String(s % 60).padStart(2, "0"); }

    NimbusCard {
        RowLayout {
            Layout.fillWidth: true
            spacing: 22
            ClippingRectangle {
                implicitWidth: 150; implicitHeight: 150; radius: 24
                color: Qt.rgba(1, 1, 1, 0.08)
                scale: Nimbus.playing ? 1 : 0.94
                Behavior on scale { NumberAnimation { duration: 500; easing.type: Easing.OutBack } }
                Image { anchors.fill: parent; source: page.p?.trackArtUrl ?? ""; sourceSize: Qt.size(300, 300); fillMode: Image.PreserveAspectCrop }
                Icon { anchors.centerIn: parent; visible: !(page.p?.trackArtUrl); text: "music_note"; size: 48; color: Nimbus.accent }
            }
            ColumnLayout {
                Layout.fillWidth: true
                spacing: 4
                Txt { Layout.fillWidth: true; elide: Text.ElideRight; color: Nimbus.fg; font.pixelSize: 24; font.weight: Font.Black
                      text: page.p ? (page.p.trackTitle || I18n.t("Sin título")) : I18n.t("No suena nada") }
                Txt { Layout.fillWidth: true; elide: Text.ElideRight; color: Nimbus.muted
                      text: page.p ? (page.p.trackArtist || page.p.identity || "") : I18n.t("Pon música en cualquier app y aparece aquí") }
                Rectangle {
                    Layout.fillWidth: true; Layout.topMargin: 14
                    visible: (page.p?.lengthSupported ?? false) && (page.p?.length ?? 0) > 0
                    implicitHeight: 10; radius: 5; color: Qt.rgba(1, 1, 1, 0.12)
                    Rectangle {
                        height: parent.height; radius: 5; color: Nimbus.accent
                        width: parent.width * Math.min(1, (page.p?.position ?? 0) / Math.max(1, page.p?.length ?? 1))
                        Behavior on width { NumberAnimation { duration: 900 } }
                    }
                    MouseArea { anchors.fill: parent; cursorShape: Qt.PointingHandCursor; onClicked: m => page.p.position = m.x / width * page.p.length }
                }
                RowLayout {
                    Layout.fillWidth: true
                    visible: (page.p?.length ?? 0) > 0
                    Txt { text: page.fmt(page.p?.position ?? 0); color: Nimbus.muted; font.pixelSize: Theme.textSmall }
                    Item { Layout.fillWidth: true }
                    Txt { text: page.fmt(page.p?.length ?? 0); color: Nimbus.muted; font.pixelSize: Theme.textSmall }
                }
                RowLayout {
                    Layout.topMargin: 6
                    spacing: 18
                    enabled: !!page.p
                    Icon { text: "skip_previous"; size: 30; color: Nimbus.fg; fill: 1
                           MouseArea { anchors.fill: parent; cursorShape: Qt.PointingHandCursor; onClicked: page.p?.previous() } }
                    Gear {
                        implicitWidth: 62; implicitHeight: 62
                        hovered: pArea.containsMouse
                        spinning: Nimbus.playing
                        Icon { anchors.centerIn: parent; text: Nimbus.playing ? "pause" : "play_arrow"; size: 32; fill: 1; color: Nimbus.accentFg }
                        MouseArea { id: pArea; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: page.p?.togglePlaying() }
                    }
                    Icon { text: "skip_next"; size: 30; color: Nimbus.fg; fill: 1
                           MouseArea { anchors.fill: parent; cursorShape: Qt.PointingHandCursor; onClicked: page.p?.next() } }
                }
            }
        }
    }
}
