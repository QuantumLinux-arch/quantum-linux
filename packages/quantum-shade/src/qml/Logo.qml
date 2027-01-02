import QtQuick
import QtQuick.Shapes

// Logo de Shade: dos estrellas de 4 puntas. Al aparecer, la de atrás da un cuarto de vuelta y la de adelante
// llega con un rebote; al pensar, la de atrás gira y la de adelante late. Quieto no anima nada: así la ventana
// no se redibuja 60 veces por segundo sin motivo y escribir se siente fluido.
Item {
    id: r
    property bool pensando: false
    property color a: "#FAFAFA"
    property color b: "#A8A8A8"
    property color atras: "#4E4E4E"
    readonly property string estrella: "M60,4 Q66.7,53.3 116,60 Q66.7,66.7 60,116 Q53.3,66.7 4,60 Q53.3,53.3 60,4 Z"
    readonly property bool animar: pensando && visible
    implicitWidth: 26; implicitHeight: 26

    Component.onCompleted: entrada.start()
    onAnimarChanged: {
        if (!animar) { giro.stop(); latido.stop(); asentarRot.to = siguienteCuarto(tras.rotation); asentar.start() }
        else if (!entrada.running) girar()
    }
    function girar() { asentar.stop(); giro.from = tras.rotation; giro.to = tras.rotation + 360; giro.start(); latido.start() }

    // la estrella de atrás queda siempre en un múltiplo de 90° (más 45): la forma se ve igual y no salta
    function siguienteCuarto(x) { return 45 + Math.ceil((x - 45) / 90 + .001) * 90 }

    ParallelAnimation {
        id: entrada
        NumberAnimation { target: tras; property: "rotation"; from: -45; to: 45; duration: 1100; easing.type: Easing.OutCubic }
        NumberAnimation { target: frente; property: "scale"; from: .6; to: 1; duration: 750; easing.type: Easing.OutBack; easing.overshoot: 2 }
        onFinished: if (r.animar) r.girar()
    }
    ParallelAnimation {
        id: asentar
        NumberAnimation { id: asentarRot; target: tras; property: "rotation"; duration: 700; easing.type: Easing.OutBack }
        NumberAnimation { target: frente; property: "scale"; to: 1; duration: 450; easing.type: Easing.OutBack }
    }
    RotationAnimation {
        id: giro
        target: tras; property: "rotation"; direction: RotationAnimation.Clockwise
        duration: 1400; loops: Animation.Infinite
    }
    SequentialAnimation {
        id: latido
        loops: Animation.Infinite
        NumberAnimation { target: frente; property: "scale"; to: .84; duration: 500; easing.type: Easing.InOutSine }
        NumberAnimation { target: frente; property: "scale"; to: 1; duration: 500; easing.type: Easing.InOutSine }
    }

    Item {
        width: 120; height: 120
        scale: r.width / 120
        transformOrigin: Item.TopLeft

        Shape {
            id: tras
            anchors.fill: parent
            preferredRendererType: Shape.CurveRenderer
            transform: Scale { origin.x: 60; origin.y: 60; xScale: .91; yScale: .91 }
            rotation: 45
            transformOrigin: Item.Center
            ShapePath { strokeWidth: -1; fillColor: r.atras; PathSvg { path: r.estrella } }
        }
        Shape {
            id: frente
            anchors.fill: parent
            preferredRendererType: Shape.CurveRenderer
            transformOrigin: Item.Center
            ShapePath {
                strokeWidth: -1
                fillGradient: LinearGradient { x1: 0; y1: 4; x2: 0; y2: 116
                    GradientStop { position: 0; color: r.a } GradientStop { position: 1; color: r.b } }
                PathSvg { path: r.estrella }
            }
        }
    }
}
