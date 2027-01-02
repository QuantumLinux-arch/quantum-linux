import QtQuick
import qs.services

// Nieve de Navidad: cae suave sobre el fondo de pantalla, detrás de los íconos y las ventanas (nunca sobre un juego).
// Ajuste appearance.snow: "season" (del 24 de diciembre al 6 de enero, de fábrica) | "always" | "off".
// `paused` la desvanece y la detiene (juegos, ventanas maximizadas, batería, sin gráfica, pantalla bloqueada).
Item {
    id: root

    property bool paused: false
    property date today: new Date()
    Timer { interval: 30 * 60000; running: true; repeat: true; onTriggered: root.today = new Date() }
    readonly property bool season: {
        const m = today.getMonth(), d = today.getDate();
        return (m === 11 && d >= 24) || (m === 0 && d <= 6);
    }
    readonly property string mode: Settings.appearance.snow ?? "season"
    readonly property bool wanted: mode === "always" || (mode === "season" && season)
    readonly property bool active: wanted && !paused && Settings.windows.animations !== "none"

    opacity: active ? 1 : 0
    Behavior on opacity { NumberAnimation { duration: 1400; easing.type: Easing.InOutQuad } }
    visible: opacity > 0.001

    // 20 cuadros por segundo bastan para copos lentos (cada cuadro obliga a Wayfire a recomponer la pantalla entera)
    property real t: 0
    property double last: 0
    Timer {
        interval: 50; repeat: true
        running: root.visible
        onRunningChanged: root.last = Date.now()
        onTriggered: {
            const now = Date.now();
            root.t = (root.t + Math.min(0.1, (now - root.last) / 1000)) % 10000;
            root.last = now;
        }
    }

    ShaderEffect {
        anchors.fill: parent
        fragmentShader: Qt.resolvedUrl("../shaders/snow.frag.qsb")
        property real time: root.t
        property real aspect: width / Math.max(1, height)
    }
}
