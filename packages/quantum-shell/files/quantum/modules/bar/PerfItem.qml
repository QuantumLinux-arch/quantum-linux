import QtQuick
import QtQuick.Layouts
import Quickshell
import Quickshell.Services.UPower
import qs.services
import qs.components

// «Rendimiento» (perfil Gaming): Ahorro · Equilibrado · Máximo. Clic: pasa al siguiente. Es el mismo ajuste
// de energía del panel rápido (power-profiles-daemon); «Máximo» = perfil de rendimiento.
DockButton {
    id: root
    readonly property var profiles: [PowerProfile.PowerSaver, PowerProfile.Balanced, PowerProfile.Performance]
    readonly property var names: [I18n.t("Ahorro"), I18n.t("Equilibrado"), I18n.t("Máximo")]
    readonly property int current: profiles.indexOf(PowerProfiles.profile)
    readonly property color tint: current === 2 ? "#FFB547" : current === 0 ? "#4ADE80" : Theme.primary
    tip: I18n.t("Rendimiento: ") + (current < 0 ? I18n.t("No disponible") : names[current]) + I18n.t(" · clic para cambiar")
    implicitWidth: row.implicitWidth + 22
    opacity: current < 0 ? 0.5 : 1
    onClicked: {
        if (current < 0) return;
        let next = (current + 1) % 3;
        if (profiles[next] === PowerProfile.Performance && !PowerProfiles.hasPerformanceProfile) next = 0;
        PowerProfiles.profile = profiles[next];
    }
    RowLayout {
        id: row
        anchors.centerIn: parent
        spacing: 7
        Icon { text: root.current < 0 ? "battery_unknown" : ["eco", "balance", "bolt"][root.current]; size: 19; fill: 1; color: root.tint }
        ColumnLayout {
            spacing: 1
            Txt { text: I18n.t("Rendimiento"); font.pixelSize: Theme.textSmall - 2; color: Theme.alpha(Theme.fg, 0.65) }
            Txt { text: root.current < 0 ? "—" : root.names[root.current]; font.pixelSize: Theme.textSmall; font.weight: Font.Bold; color: Theme.fg }
        }
        // tres rayitas: cuánto rendimiento
        Row {
            spacing: 2
            Layout.alignment: Qt.AlignVCenter
            Repeater {
                model: 3
                Rectangle {
                    required property int index
                    width: 4; height: 6 + index * 4; radius: 2
                    anchors.bottom: parent.bottom
                    color: index <= root.current ? root.tint : Theme.alpha(Theme.fg, 0.18)
                    Behavior on color { ColorAnimation { duration: 200 } }
                }
            }
        }
    }
}
