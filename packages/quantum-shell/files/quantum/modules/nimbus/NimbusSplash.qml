import QtQuick
import qs.services

// Gotitas que saltan desde la gota de Nimbus cuando se abre (o revienta tras mantenerla presionada)
// y vuelven a caer con gravedad.
Item {
    id: sp
    property real originX: 0
    property real originY: 0
    property real spread: 1          // 1 al abrir con un clic; más al reventar tras mantener presionado
    property real t: 1

    function burst(ox: real, oy: real, power: real): void {
        originX = ox; originY = oy; spread = power;
        for (let i = 0; i < drops.count; i++) drops.itemAt(i).shuffle();
        anim.restart();
    }
    NumberAnimation { id: anim; target: sp; property: "t"; from: 0; to: 1; duration: 900; easing.type: Easing.Linear }

    Repeater {
        id: drops
        model: 14
        Rectangle {
            id: d
            required property int index
            property real vx: 0
            property real vy: 0
            property real sz: 8
            function shuffle(): void {
                // salen hacia los lados y hacia arriba, como al tirar una piedra al agua
                const side = index % 2 ? 1 : -1;
                vx = side * (60 + Math.random() * 260) * sp.spread;
                vy = -(80 + Math.random() * 220) * sp.spread;
                sz = 5 + Math.random() * 9;
            }
            readonly property real tt: sp.t * 0.9
            width: sz; height: sz * (1 + 0.5 * Math.min(1, Math.abs(vy + 900 * tt) / 600)); radius: width / 2
            x: sp.originX + vx * tt - width / 2
            y: sp.originY + vy * tt + 0.5 * 900 * tt * tt
            rotation: Math.atan2(vy + 900 * tt, vx) * 180 / Math.PI - 90
            color: index % 3 ? Nimbus.accent : Qt.lighter(Nimbus.accent, 1.35)
            opacity: sp.t < 1 ? Math.min(1, (1 - sp.t) * 2.2) : 0
            visible: opacity > 0.01
        }
    }
}
