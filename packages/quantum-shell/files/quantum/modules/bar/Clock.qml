import QtQuick
import QtQuick.Layouts
import Quickshell
import qs.services
import qs.components

Item {
    id: root
    property bool compact: false
    implicitWidth: row.implicitWidth + 20
    implicitHeight: 34

    SystemClock {
        id: clock
        precision: Settings.clock.showSeconds ? SystemClock.Seconds : SystemClock.Minutes
    }

    readonly property string timeText: Qt.formatDateTime(clock.date, (Settings.clock.format24h ? "HH:mm" : "h:mm")
        + (Settings.clock.showSeconds ? ":ss" : "") + (Settings.clock.format24h ? "" : " AP"))
    readonly property string dateText: clock.date.toLocaleDateString(I18n.qlocale, "ddd d MMM")

    activeFocusOnTab: true
    Accessible.role: Accessible.Button
    Accessible.name: I18n.t("Hora: ") + timeText + (Settings.clock.showDate ? ", " + dateText : "") + I18n.t(". Abrir el panel")
    Accessible.onPressAction: Shell.toggleDashboard()
    Keys.onReturnPressed: Shell.toggleDashboard()
    Keys.onSpacePressed: Shell.toggleDashboard()

    Rectangle {
        anchors.fill: parent
        radius: height / 2
        color: "transparent"
        border.width: root.activeFocus ? 2 : 0
        border.color: Theme.primary
        visible: root.activeFocus
        z: 2
    }

    RowLayout {
        id: row
        anchors.centerIn: parent
        spacing: 10

        Txt {
            text: root.timeText
            font.pixelSize: Theme.textNormal + 1
            font.weight: Font.Bold
        }
        Txt {
            visible: !parent.parent.compact && Settings.clock.showDate
            text: root.dateText
            color: Theme.fgMuted
        }
    }

    MouseArea {
        anchors.fill: parent
        cursorShape: Qt.PointingHandCursor
        onClicked: { root.forceActiveFocus(); Shell.toggleDashboard(); }
    }
}
