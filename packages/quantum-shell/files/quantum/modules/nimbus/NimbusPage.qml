import QtQuick
import QtQuick.Layouts
import qs.services
import qs.components

// Una página del panel de Nimbus: entra deslizándose desde el lado de su pestaña.
ColumnLayout {
    id: page
    property int n: 0
    property int current: 0
    readonly property bool on: current === n
    width: parent ? parent.width : 700
    spacing: 14
    opacity: on ? 1 : 0
    visible: opacity > 0.01
    x: on ? 0 : (n < current ? -60 : 60)
    Behavior on opacity { NumberAnimation { duration: 260 } }
    Behavior on x { NumberAnimation { duration: 380; easing.type: Easing.OutCubic } }
}
