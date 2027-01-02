import QtQuick
import Quickshell
import QtQuick.Effects
import QtQuick.Shapes
import qs.services

// Fondo vivo de Quantum: espacio profundo con estrellas, nebulosas de colores y el
// logo de Quantum al centro, flotando, con los dos electrones que recorren el anillo dejando
// estela. `running` lo pausa (juegos, ventanas a pantalla completa) para no gastar.
Item {
    id: root

    property bool running: true
    property real time: 0
    property real logoScale: Math.min(width, height) / 1080
    // sin tarjeta gráfica (máquinas virtuales): 20 cuadros por segundo en vez de 60
    readonly property bool lowPower: !!Quickshell.env("QUANTUM_SOFTWARE_GL")
    FrameAnimation {
        running: root.running && root.visible && !root.lowPower
        onTriggered: root.time += frameTime
    }
    Timer {
        running: root.running && root.visible && root.lowPower
        interval: 50; repeat: true
        onTriggered: root.time += 0.05
    }

    readonly property color cCyan: "#4FD8FF"
    readonly property color cIndigo: "#6A5CFF"
    readonly property color cViolet: "#B14DFF"

    // fondo
    Rectangle {
        anchors.fill: parent
        gradient: Gradient {
            GradientStop { position: 0; color: "#05040C" }
            GradientStop { position: 0.55; color: "#0B0820" }
            GradientStop { position: 1; color: "#120B2E" }
        }
    }

    // nebulosas que derivan
    Repeater {
        model: [
            { c: root.cIndigo, x: 0.3, y: 0.35, r: 0.62, s: 0.05, o: 0.26 },
            { c: root.cViolet, x: 0.74, y: 0.66, r: 0.7, s: 0.04, o: 0.24 },
            { c: root.cCyan, x: 0.62, y: 0.22, r: 0.42, s: 0.06, o: 0.14 },
            { c: "#FF4F9A", x: 0.18, y: 0.8, r: 0.36, s: 0.05, o: 0.10 },
        ]
        Rectangle {
            required property var modelData
            required property int index
            width: root.width * modelData.r; height: width; radius: width / 2
            x: root.width * modelData.x - width / 2 + Math.sin(root.time * modelData.s + index * 1.7) * root.width * 0.05
            y: root.height * modelData.y - height / 2 + Math.cos(root.time * modelData.s * 0.8 + index) * root.height * 0.05
            color: modelData.c
            opacity: modelData.o
            layer.enabled: true
            layer.effect: MultiEffect { blurEnabled: true; blur: 1.0; blurMax: 64 }
        }
    }

    // estrellas que titilan (posiciones fijas, pseudoaleatorias)
    Repeater {
        model: root.lowPower ? 50 : 140
        Rectangle {
            required property int index
            function rnd(k: real): real { const s = Math.sin(index * 12.9898 + k * 78.233) * 43758.5453; return s - Math.floor(s); }
            readonly property real sz: 1 + rnd(3) * 2.2
            x: rnd(1) * root.width
            y: rnd(2) * root.height
            width: sz; height: sz; radius: sz / 2
            color: rnd(5) > 0.8 ? "#C5C0FF" : "white"
            opacity: (0.25 + 0.55 * rnd(4)) * (0.6 + 0.4 * Math.sin(root.time * (0.6 + rnd(6) * 1.4) + index))
        }
    }

    // ----------------------------------------------------- el átomo de Quantum
    Item {
        id: atom
        anchors.centerIn: parent
        width: 860 * root.logoScale; height: width
        readonly property real k: width / 256          // el logo mide 256
        scale: 1 + 0.015 * Math.sin(root.time * 0.5)
        rotation: Math.sin(root.time * 0.12) * 4

        // halo azul que respira detrás del círculo
        Rectangle {
            anchors.centerIn: parent
            width: 90 * atom.k; height: width; radius: width / 2
            color: "#4F6BFF"
            opacity: 0.26 + 0.08 * Math.sin(root.time * 1.1)
            layer.enabled: true
            layer.effect: MultiEffect { blurEnabled: true; blur: 1.0; blurMax: 64 }
        }
        // el logo oficial: círculo y órbitas tenues (los electrones van aparte) flotando
        Image {
            id: mark
            anchors.centerIn: parent
            anchors.verticalCenterOffset: 6 * atom.k * Math.sin(root.time * 0.7)
            width: atom.width; height: atom.height
            source: Quickshell.shellDir + "/assets/quantum-atom.svg"
            sourceSize: Qt.size(Math.round(width * 2), Math.round(height * 2))
            smooth: true
        }
        // los tres electrones recorren sus órbitas (la del logo: 104x38 a 90°, -30° y 30°) y van dibujando
        // su estela; por detrás del círculo se esconden
        Repeater {
            model: [{ rot: 90, ph: 0.45 }, { rot: -30, ph: 0.6 }, { rot: 30, ph: 2.6 }]
            Item {
                id: orb
                required property var modelData
                anchors.fill: parent
                anchors.topMargin: mark.anchors.verticalCenterOffset * 2
                readonly property real cr: Math.cos(modelData.rot * Math.PI / 180)
                readonly property real sr: Math.sin(modelData.rot * Math.PI / 180)
                readonly property real a: root.time * 0.55 + modelData.ph
                readonly property int n: root.lowPower ? 14 : 48
                Repeater {
                    model: orb.n
                    Rectangle {
                        required property int index
                        readonly property real b: orb.a - index * (root.lowPower ? 0.11 : 0.042)
                        readonly property real ex: 104 * Math.cos(b)
                        readonly property real ey: 38 * Math.sin(b)
                        readonly property real px: ex * orb.cr - ey * orb.sr
                        readonly property real py: ex * orb.sr + ey * orb.cr
                        readonly property bool behind: Math.sin(b) < 0 && Math.sqrt(px * px + py * py) < 31
                        readonly property real f: 1 - index / orb.n
                        readonly property real sz: (index === 0 ? 8 : 2.5 + 5.5 * f) * atom.k * 0.75
                        visible: !behind
                        x: atom.width / 2 + px * atom.k - sz / 2
                        y: atom.height / 2 + py * atom.k - sz / 2
                        width: sz; height: sz; radius: sz / 2
                        color: index === 0 ? "white" : Qt.rgba(0.31 + 0.6 * f * f, 0.55 + 0.4 * f, 1.0, 1)
                        opacity: index === 0 ? 1 : 0.85 * f * (Math.sin(b) < 0 ? 0.7 : 1)
                    }
                }
            }
        }
    }

    // viñeta suave
    Rectangle {
        anchors.fill: parent
        gradient: Gradient {
            GradientStop { position: 0; color: Qt.rgba(0, 0, 0, 0.25) }
            GradientStop { position: 0.25; color: "transparent" }
            GradientStop { position: 0.75; color: "transparent" }
            GradientStop { position: 1; color: Qt.rgba(0, 0, 0, 0.35) }
        }
    }
}
