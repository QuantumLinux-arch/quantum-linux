import QtQuick
import qs.services

// Engranaje suave (círculo ondulado) de Nimbus. Quieto en reposo (girar sin parar redibujaba la barra 60 veces por
// segundo aunque no pasara nada); gira al pasar el mouse, con `spinning` (p. ej. la música sonando) o rápido con `busy`.
Item {
    id: root
    property color color: Nimbus.accent
    property int lobes: 12
    property real depth: 0.075                // cuánto se ondula el borde
    property bool spinning: false
    property bool busy: false
    property bool hovered: false
    default property alias content: inner.data
    implicitWidth: 56; implicitHeight: 56

    scale: hovered ? 1.08 : 1
    Behavior on scale { NumberAnimation { duration: 260; easing.type: Easing.OutBack; easing.overshoot: 2.2 } }

    Canvas {
        id: shape
        anchors.fill: parent
        antialiasing: true
        RotationAnimation on rotation {
            running: (root.spinning || root.busy || root.hovered) && root.visible
            from: 0; to: 360; loops: Animation.Infinite
            duration: root.busy ? 1600 : 24000
        }
        onPaint: {
            const c = getContext("2d"), w = width, h = height, R = Math.min(w, h) / 2;
            c.reset();
            c.beginPath();
            const N = 180;
            for (let i = 0; i <= N; i++) {
                const t = i / N * Math.PI * 2;
                const r = R * (1 - root.depth + root.depth * Math.cos(root.lobes * t));
                const x = w / 2 + r * Math.cos(t), y = h / 2 + r * Math.sin(t);
                if (i === 0) c.moveTo(x, y); else c.lineTo(x, y);
            }
            c.closePath();
            c.fillStyle = root.color;
            c.fill();
        }
        Connections { target: root; function onColorChanged() { shape.requestPaint(); } }
        onWidthChanged: requestPaint()
    }
    // el contenido (ícono o logo) no gira
    Item { id: inner; anchors.fill: parent }
}
