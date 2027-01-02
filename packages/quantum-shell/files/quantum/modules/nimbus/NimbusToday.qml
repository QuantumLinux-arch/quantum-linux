import QtQuick
import QtQuick.Layouts
import Quickshell
import qs.services
import qs.components

// Hoy: reloj grande, fecha, clima, calendario del mes y la última notificación.
NimbusPage {
    id: page
    SystemClock { id: clk; precision: SystemClock.Seconds; enabled: page.on && Nimbus.open }   // oculto no hace tictac
    readonly property date now: clk.date
    Component.onCompleted: Weather.refresh()

    RowLayout {
        Layout.fillWidth: true
        spacing: 14
        NimbusCard {
            Layout.preferredWidth: 1.1
            Layout.fillHeight: true
            Row {
                spacing: 4
                Txt { text: Qt.formatTime(page.now, Settings.clock.format24h ? "HH:mm" : "h:mm AP"); color: Nimbus.fg; font.pixelSize: 64; font.weight: Font.Black }
                Txt { text: Qt.formatTime(page.now, "ss"); color: Nimbus.accent; font.pixelSize: 22; font.weight: Font.Bold; y: 12 }
            }
            Txt { text: I18n.qlocale.toString(page.now, I18n.t("dddd, d 'de' MMMM")); color: Nimbus.muted; font.weight: Font.DemiBold }
            RowLayout {
                visible: Weather.ready
                Layout.topMargin: 10
                spacing: 14
                Icon { text: Weather.icon; size: 42; fill: 1; color: Nimbus.accent }
                ColumnLayout {
                    spacing: 0
                    Txt { text: Math.round(Weather.temp) + "°"; color: Nimbus.fg; font.pixelSize: 26; font.weight: Font.Black }
                    Txt { text: Weather.text; color: Nimbus.muted; font.pixelSize: Theme.textSmall }
                }
            }
        }
        NimbusCard {
            id: calCard
            Layout.preferredWidth: 1
            readonly property int y_: page.now.getFullYear()
            readonly property int m_: page.now.getMonth()
            readonly property int first: (new Date(y_, m_, 1).getDay() + 6) % 7      // lunes primero
            readonly property int days: new Date(y_, m_ + 1, 0).getDate()
            Txt { text: I18n.qlocale.toString(page.now, "MMMM yyyy"); color: Nimbus.fg; font.weight: Font.Bold; font.capitalization: Font.Capitalize }
            Grid {
                id: cal
                columns: 7; columnSpacing: 4; rowSpacing: 4
                Repeater {
                    model: I18n.lang === "es" ? ["L", "M", "M", "J", "V", "S", "D"] : [1, 2, 3, 4, 5, 6, 0].map(d => I18n.qlocale.dayName(d, Locale.NarrowFormat))
                    Txt { required property string modelData; width: 30; horizontalAlignment: Text.AlignHCenter; text: modelData; color: Nimbus.muted; font.pixelSize: Theme.textSmall; font.weight: Font.Bold }
                }
                Repeater {
                    model: calCard.first + calCard.days
                    Rectangle {
                        required property int index
                        readonly property int d: index - calCard.first + 1
                        readonly property bool today: d === page.now.getDate()
                        width: 30; height: 26; radius: 9
                        color: today ? Nimbus.accent : "transparent"
                        Txt { anchors.centerIn: parent; visible: parent.d > 0; text: parent.d; color: parent.today ? Nimbus.accentFg : Nimbus.fg
                              font.pixelSize: Theme.textSmall; font.weight: parent.today ? Font.Black : Font.Normal }
                    }
                }
            }
        }
    }
    NimbusCard {
        id: notCard
        readonly property var last: Notifs.list.length ? Notifs.list[Notifs.list.length - 1] : null
        RowLayout {
            Layout.fillWidth: true
            spacing: 12
            Icon { text: notCard.last ? "notifications_active" : "notifications_off"; size: 22; color: Nimbus.accent; fill: 1 }
            ColumnLayout {
                Layout.fillWidth: true
                spacing: 0
                Txt { Layout.fillWidth: true; elide: Text.ElideRight; color: Nimbus.fg; font.weight: Font.Bold
                      text: notCard.last ? (notCard.last.summary || notCard.last.appName) : I18n.t("Sin notificaciones") }
                Txt { Layout.fillWidth: true; elide: Text.ElideRight; color: Nimbus.muted; font.pixelSize: Theme.textSmall
                      visible: !!notCard.last; text: notCard.last ? notCard.last.body : "" }
            }
        }
    }
}
