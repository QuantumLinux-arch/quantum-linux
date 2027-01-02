import QtQuick
import Quickshell
import qs.services

// Un aviso por umbral en cada descarga. Las lecturas inválidas no rearman los avisos.
Scope {
    id: root
    property int warned: 101

    function check(): void {
        if (Battery.plugged) {
            warned = 101;
            return;
        }
        if (!Battery.discharging)
            return;

        const pct = Battery.percent;
        const threshold = pct <= 5 ? 5 : pct <= 15 ? 15 : 101;
        if (threshold >= warned)
            return;
        warned = threshold;

        const critical = threshold === 5;
        const title = critical ? I18n.t("Conecta el cargador ya") : I18n.t("Batería baja");
        const body = (critical ? I18n.t("Queda {0} %: el PC se apagará pronto.")
                               : I18n.t("Queda {0} %. Conecta el cargador pronto.")).replace("{0}", Math.round(pct));
        Quickshell.execDetached(["notify-send", "-a", "Quantum", "-u", critical ? "critical" : "normal",
                                 "-i", critical ? "battery-caution" : "battery-low", title, body]);
    }

    Connections {
        target: Battery
        function onPercentChanged(): void { Qt.callLater(root.check); }
        function onPluggedChanged(): void { Qt.callLater(root.check); }
        function onDischargingChanged(): void { Qt.callLater(root.check); }
    }
    Component.onCompleted: Qt.callLater(check)
}
