pragma Singleton

import QtQuick
import Quickshell
import Quickshell.Io
import Quickshell.Services.UPower

Singleton {
    id: root

    readonly property var display: UPower.displayDevice
    readonly property bool onBattery: display?.ready ? UPower.onBattery
        : ![UPowerDeviceState.Charging, UPowerDeviceState.PendingCharge,
             UPowerDeviceState.FullyCharged].includes(reading?.state)
    // El dispositivo agregado no distingue una lectura real de un 0 % sin datos.
    readonly property var batteries: UPower.devices.values.filter(dev =>
        dev.type === UPowerDeviceType.Battery && dev.powerSupply && dev.isPresent)
    readonly property var device: batteries.find(dev =>
        dev.state !== UPowerDeviceState.Unknown
        && dev.percentage >= 0 && dev.percentage <= 1
        && (dev.percentage > 0 || dev.energy > 0)) ?? null
    property var fallback: null
    readonly property var reading: device ? {
        percent: device.percentage * 100,
        state: device.state
    } : fallback
    readonly property bool valid: reading !== null
    readonly property bool present: valid || batteries.length > 0 || (display?.isLaptopBattery ?? false)
    readonly property real percent: reading?.percent ?? -1
    readonly property int state: display?.ready && display.state !== UPowerDeviceState.Unknown
        ? display.state : (reading?.state ?? UPowerDeviceState.Unknown)
    readonly property bool discharging: valid && onBattery && state === UPowerDeviceState.Discharging
    readonly property bool plugged: present && !onBattery
    readonly property bool charging: plugged && state === UPowerDeviceState.Charging
    readonly property string percentText: valid ? Math.round(percent) + "%" : "—"
    readonly property string statusText: charging ? I18n.t("Cargando")
        : plugged ? I18n.t("Enchufado") : I18n.t("Con batería")
    readonly property string label: plugged ? percentText + " · " + statusText : percentText
    readonly property string icon: {
        if (charging) return "battery_charging_full";
        if (plugged) return "power";
        if (!valid) return "battery_unknown";
        if (percent > 95) return "battery_full";
        return "battery_" + Math.min(6, Math.floor(percent * 7 / 100)) + "_bar";
    }

    onDeviceChanged: {
        fallback = null;
        if (!device)
            sysfs.running = true;
    }

    Process {
        id: sysfs
        command: ["bash", "-c", [
            'for bat in /sys/class/power_supply/BAT*; do',
            '    [[ -d "$bat" ]] || continue',
            '    read -r type < "$bat/type" && [[ $type == Battery ]] || continue',
            '    if [[ -r "$bat/scope" ]]; then',
            '        read -r scope < "$bat/scope" && [[ $scope != Device ]] || continue',
            '    fi',
            '    if [[ -e "$bat/present" ]]; then',
            '        read -r present < "$bat/present" && [[ $present == 1 ]] || continue',
            '    fi',
            '    read -r capacity < "$bat/capacity" && [[ $capacity =~ ^([0-9]|[1-9][0-9]|100)$ ]] || continue',
            '    read -r status < "$bat/status" || continue',
            '    case "$status" in Charging|Discharging|Full|"Not charging") ;; *) continue ;; esac',
            '    if [[ $capacity == 0 ]]; then',
            '        energy=0',
            '        for field in energy_now charge_now; do',
            '            [[ -r "$bat/$field" ]] && read -r energy < "$bat/$field" && break',
            '        done',
            '        [[ $energy =~ ^[1-9][0-9]*$ ]] || continue',
            '    fi',
            '    printf "%s\\n%s\\n" "$capacity" "$status"',
            '    break',
            'done'
        ].join("\n")]
        stdout: StdioCollector {
            onStreamFinished: {
                if (root.device)
                    return;
                const [capacity, status] = text.trim().split("\n");
                const states = {
                    "Charging": UPowerDeviceState.Charging,
                    "Discharging": UPowerDeviceState.Discharging,
                    "Full": UPowerDeviceState.FullyCharged,
                    "Not charging": UPowerDeviceState.PendingCharge
                };
                if (!(status in states)) {
                    root.fallback = null;
                } else if (root.fallback?.percent !== Number(capacity) || root.fallback?.state !== states[status]) {
                    root.fallback = { percent: Number(capacity), state: states[status] };
                }
            }
        }
    }
    Timer {
        interval: 10000
        running: !root.device
        repeat: true
        triggeredOnStart: true
        onTriggered: sysfs.running = true
    }
}
