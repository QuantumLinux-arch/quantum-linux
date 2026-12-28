import QtQuick
import QtQuick.Effects
import qs.services

// Onda de agua: cada clic suelta un anillo que se expande desde el punto exacto donde se hizo clic,
// recortado a la forma de la píldora. No roba los clics (PointHandler solo mira).
Item {
    id: rp
    anchors.fill: parent
    property real radius: 18
    property color color: Nimbus.accent

    property int next: 0
    function burst(px: real, py: real): void {
        const w = pool.itemAt(next);
        next = (next + 1) % pool.count;
        if (w) w.go(px, py);
    }

    PointHandler {
        acceptedButtons: Qt.LeftButton
        onActiveChanged: if (active) { rp.burst(point.position.x, point.position.y); Sounds.play("nimbus-drop"); }
    }

    Rectangle { id: shape; anchors.fill: parent; radius: rp.radius; visible: false; layer.enabled: true }
    Item {
        anchors.fill: parent
        layer.enabled: true
        layer.effect: MultiEffect { maskEnabled: true; maskSource: shape; maskThresholdMin: 0.5; maskSpreadAtMin: 1 }
        Repeater {
            id: pool
            model: 3
            Item {
                id: w
                property real cx: 0
                property real cy: 0
                property real p: 1
                readonly property real r: p * Math.hypot(rp.width, rp.height) * 0.9
                function go(px: real, py: real): void { cx = px; cy = py; anim.restart(); }
                NumberAnimation { id: anim; target: w; property: "p"; from: 0; to: 1; duration: 700; easing.type: Easing.OutCubic }
                // el agua que se mueve y el borde de la onda
                Rectangle {
                    x: w.cx - w.r; y: w.cy - w.r; width: w.r * 2; height: width; radius: w.r
                    color: Qt.rgba(rp.color.r, rp.color.g, rp.color.b, 0.22 * (1 - w.p))
                    border.width: 2
                    border.color: Qt.rgba(1, 1, 1, 0.55 * (1 - w.p))
                    visible: w.p < 1
                }
            }
        }
    }
}
