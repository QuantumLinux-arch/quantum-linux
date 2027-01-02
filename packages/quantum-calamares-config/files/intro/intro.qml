import QtQuick
import QtQuick.Shapes

FocusScope {
    id: intro
    focus: true

    property bool estrellaLista: false
    property bool activada: false
    property bool impacto: false
    property bool mareaLista: false
    property bool calamaresVisible: false
    property real inicioFlotacion: 0
    signal mareaTerminada()

    function iniciar() {
        if (!estrellaLista || activada)
            return
        nave.yInicial = nave.posY
        nave.giroInicial = nave.giro
        nave.escalaInicial = nave.tamano
        activada = true
        fundirTexto.start()
        gota.start()
    }

    function salir() {
        if (!fundido.running)
            fundido.start()
    }

    Keys.onEscapePressed: {
        if (mareaLista)
            salir()
    }

    NumberAnimation {
        id: fundido
        target: intro
        property: "opacity"
        to: 0
        duration: 600
        onFinished: Qt.quit()
    }

    Rectangle {
        anchors.fill: parent
        color: "black"
        visible: !intro.mareaLista
    }

    FrameAnimation {
        id: reloj
        running: !intro.mareaLista
    }

    component Halo: Item {
        id: halo
        property color luz: "white"
        readonly property color borde: Qt.rgba(luz.r, luz.g, luz.b, 0)

        Shape {
            width: 200
            height: 200
            transformOrigin: Item.TopLeft
            transform: Scale { xScale: halo.width / 200; yScale: halo.height / 200 }
            ShapePath {
                strokeColor: "transparent"
                fillGradient: RadialGradient {
                    centerX: 100; centerY: 100; centerRadius: 100
                    focalX: 100; focalY: 100
                    GradientStop { position: 0; color: halo.luz }
                    GradientStop { position: 0.45; color: Qt.rgba(halo.luz.r, halo.luz.g, halo.luz.b, halo.luz.a * 0.42) }
                    GradientStop { position: 1; color: halo.borde }
                }
                PathAngleArc {
                    centerX: 100; centerY: 100
                    radiusX: 100; radiusY: 100
                    sweepAngle: 360
                }
            }
        }
    }

    component Estrella: Shape {
        id: estrella
        property color tinta: "white"
        width: 160
        height: 160
        preferredRendererType: Shape.CurveRenderer
        // La capa conserva el recorte y la opacidad del reflejo en el renderizado por software.
        layer.enabled: true

        ShapePath {
            strokeColor: "transparent"
            fillColor: estrella.tinta
            startX: 80; startY: 0
            PathQuad { controlX: 89.6; controlY: 70.4; x: 160; y: 80 }
            PathQuad { controlX: 89.6; controlY: 89.6; x: 80; y: 160 }
            PathQuad { controlX: 70.4; controlY: 89.6; x: 0; y: 80 }
            PathQuad { controlX: 70.4; controlY: 70.4; x: 80; y: 0 }
        }
    }

    Item {
        id: escena
        readonly property real factor: Math.min(intro.width / 1920, intro.height / 1080)
        readonly property real estrellaX: width * 0.75
        readonly property real horizonteY: height * 0.65
        readonly property real radioMaximo: Math.hypot(
            Math.max(estrellaX, width - estrellaX),
            Math.max(horizonteY, height - horizonteY)) + 12

        width: factor > 0 ? intro.width / factor : 1920
        height: factor > 0 ? intro.height / factor : 1080
        transformOrigin: Item.TopLeft
        scale: factor

        Item {
            anchors.fill: parent
            visible: !intro.mareaLista

            Repeater {
                model: 100

                Rectangle {
                    readonly property real fase: Math.random()
                    readonly property real velocidad: 5 + Math.random() * 11
                    readonly property real brillo: 0.12 + Math.random() * 0.23
                    readonly property real altura: escena.height + 12

                    x: Math.random() * escena.width
                    y: altura - ((fase * altura + reloj.elapsedTime * velocidad) % altura) - 6
                    width: 0.8 + Math.random() * 2.2
                    height: width
                    radius: width / 2
                    color: "white"
                    opacity: brillo * (0.63 + 0.37 * Math.sin(reloj.elapsedTime * 1.3 + fase * 2 * Math.PI))
                             * Math.min(1, Math.max(0, Math.min(y, escena.height - y)) / 16)
                    antialiasing: true
                }
            }

            Item {
                id: horizonte
                property real extension: 0
                property real destello: 0

                Halo {
                    x: escena.estrellaX - width / 2
                    y: escena.horizonteY + 9 - height / 2
                    width: 850 * horizonte.extension
                    height: 58 + horizonte.destello * 35
                    luz: Qt.rgba(0.40, 0.65, 1, 0.30 + horizonte.destello * 0.32)
                    opacity: horizonte.extension
                }

                Rectangle {
                    x: escena.estrellaX * (1 - horizonte.extension)
                    y: escena.horizonteY - 1
                    width: escena.width * horizonte.extension
                    height: 2
                    gradient: Gradient {
                        orientation: Gradient.Horizontal
                        GradientStop { position: 0; color: "#00a9ccf7" }
                        GradientStop { position: 0.75; color: Qt.rgba(
                                (169 + 86 * horizonte.destello) / 255,
                                (204 + 51 * horizonte.destello) / 255,
                                (247 + 8 * horizonte.destello) / 255,
                                0.75 + 0.25 * horizonte.destello) }
                        GradientStop { position: 1; color: "#00a9ccf7" }
                    }
                }
            }

            Item {
                id: textos
                x: 170
                y: escena.horizonteY - 350

                readonly property string titulo: "Instalemos Quantum."
                readonly property font fuenteTitulo: Qt.font({ family: "Inter", pixelSize: 104, weight: Font.ExtraBold })

                FontMetrics { id: metricaTitulo; font: textos.fuenteTitulo }

                Repeater {
                    model: textos.titulo.length

                    Item {
                        id: letra
                        required property int index
                        x: metricaTitulo.advanceWidth(textos.titulo.slice(0, index + 1))
                           - metricaTitulo.advanceWidth(textos.titulo.charAt(index))
                        width: 155
                        height: 142
                        clip: true

                        Text {
                            text: textos.titulo.charAt(letra.index)
                            font: textos.fuenteTitulo
                            color: "white"
                            y: letra.height

                            SequentialAnimation on y {
                                PauseAnimation { duration: 900 + letra.index * 35 }
                                NumberAnimation { to: 0; duration: 550; easing.type: Easing.OutCubic }
                            }
                        }
                    }
                }

                Item {
                    y: 150
                    width: 900
                    height: 65
                    clip: true

                    Text {
                        text: "Tu PC nuevo, en unos minutos."
                        color: "#9AA3B5"
                        font.family: "Inter"
                        font.weight: Font.Medium
                        font.pixelSize: 46
                        y: 65

                        SequentialAnimation on y {
                            PauseAnimation { duration: 1700 }
                            NumberAnimation { to: 0; duration: 550; easing.type: Easing.OutCubic }
                        }
                    }
                }

                Row {
                    y: 250
                    spacing: 20
                    opacity: 0

                    Rectangle {
                        anchors.verticalCenter: parent.verticalCenter
                        width: 48
                        height: 1
                        color: "#8cffffff"
                    }

                    Text {
                        text: "TOCA LA ESTRELLA PARA EMPEZAR"
                        color: "#8cffffff"
                        font.family: "Inter"
                        font.pixelSize: 17
                        font.weight: Font.DemiBold
                        font.letterSpacing: 4
                    }

                    SequentialAnimation on opacity {
                        PauseAnimation { duration: 2800 }
                        NumberAnimation { to: 1; duration: 400; easing.type: Easing.OutCubic }
                    }
                }
            }

            // Dos recortes separan el amanecer del reflejo justo en el horizonte.
            Item {
                y: escena.horizonteY
                width: escena.width
                height: escena.height - y
                clip: true
                visible: !intro.impacto

                Item {
                    x: escena.estrellaX - width / 2
                    y: escena.horizonteY - nave.posY - height / 2
                    width: 160
                    height: 160
                    opacity: 0.22
                    scale: nave.tamano
                    transform: Scale {
                        origin.x: 80; origin.y: 80
                        xScale: 1 + 0.038 * Math.sin(reloj.elapsedTime * 6)
                        yScale: -0.8
                    }
                    Estrella { tinta: "#A9CCF7"; rotation: nave.giro }
                }
            }

            Item {
                width: escena.width
                height: escena.horizonteY
                clip: true
                visible: !intro.impacto

                Item {
                    id: nave
                    readonly property real tiempoFlotando: reloj.elapsedTime - intro.inicioFlotacion
                    property real salida: 0
                    property real yInicial: 0
                    property real escalaInicial: 1
                    property real giroInicial: 0
                    property real yGota: 0
                    property real escalaGota: 1
                    property real giroGota: 0
                    property real escalaHover: toque.containsMouse ? 1.12 : 1
                    readonly property real posY: intro.activada ? yInicial + yGota
                        : escena.horizonteY + 100 - (escena.horizonteY + 100 - escena.height * 0.48) * salida
                          + (intro.estrellaLista ? 8 * Math.sin(tiempoFlotando * 1.6) : 0)
                    readonly property real tamano: intro.activada ? escalaInicial * escalaGota : escalaHover
                    readonly property real giro: intro.activada ? giroInicial + giroGota
                        : (intro.estrellaLista ? tiempoFlotando * 12 : 0)

                    x: escena.estrellaX - width / 2
                    y: posY - height / 2
                    width: 160
                    height: 160

                    Behavior on escalaHover {
                        NumberAnimation { duration: 180; easing.type: Easing.OutCubic }
                    }

                    Halo {
                        anchors.centerIn: parent
                        width: 330; height: 330
                        opacity: nave.salida
                        scale: nave.tamano
                        luz: "#606daaff"
                    }

                    Rectangle {
                        readonly property real avance: (nave.tiempoFlotando % 1.8) / 1.8
                        anchors.centerIn: parent
                        width: 114 + avance * 175
                        height: width
                        radius: width / 2
                        color: "transparent"
                        border.width: 1
                        border.color: "white"
                        opacity: 0.55 * (1 - avance) * Math.min(1, avance * 10)
                        visible: intro.estrellaLista && !intro.activada
                        antialiasing: true
                    }

                    Estrella {
                        scale: nave.tamano
                        rotation: nave.giro
                    }

                    MouseArea {
                        id: toque
                        anchors.centerIn: parent
                        width: 180
                        height: 180
                        hoverEnabled: true
                        enabled: intro.estrellaLista && !intro.activada
                        cursorShape: Qt.PointingHandCursor
                        containmentMask: QtObject {
                            function contains(punto: point): bool {
                                return Math.hypot(punto.x - 90, punto.y - 90) <= 90
                            }
                        }
                        onClicked: intro.iniciar()
                    }
                }
            }

            Repeater {
                model: 4

                Shape {
                    id: onda
                    required property int index
                    property real avance: 0
                    readonly property real radio: 18 + avance * 1082

                    x: escena.estrellaX
                    y: escena.horizonteY
                    opacity: 0.90 * (1 - avance) * Math.min(1, avance * 20)
                    visible: intro.impacto && avance > 0 && avance < 1

                    ShapePath {
                        strokeColor: onda.index % 2 === 0 ? "#A9CCF7" : "white"
                        strokeWidth: 2.5 - onda.avance * 2.2
                        fillColor: "transparent"
                        PathAngleArc {
                            radiusX: onda.radio
                            radiusY: onda.radio * 0.16
                            sweepAngle: 360
                        }
                    }

                    SequentialAnimation {
                        running: intro.impacto
                        PauseAnimation { duration: onda.index * 160 }
                        NumberAnimation {
                            target: onda; property: "avance"; to: 1
                            duration: 1400; easing.type: Easing.OutQuad
                        }
                    }
                }
            }
        }

        Shape {
            id: marea
            property real progreso: 0
            visible: progreso > 0 && !intro.mareaLista

            ShapePath {
                fillColor: "#A9CCF7"
                strokeColor: "#8cffffff"
                strokeWidth: 3 - marea.progreso * 2.7
                joinStyle: ShapePath.RoundJoin

                PathPolyline {
                    path: {
                        // Se actualiza solo durante el segundo de la expansión.
                        const radio = escena.radioMaximo * marea.progreso
                        const amplitud = Math.min(radio * 0.035, 16) * (1 - marea.progreso) + 2
                        const puntos = []
                        for (let i = 0; i < 128; ++i) {
                            const a = i * Math.PI / 64
                            const ondulacion = 0.65 * Math.sin(7 * a + marea.progreso * 4)
                                              + 0.35 * Math.sin(11 * a - marea.progreso * 3)
                            const r = Math.max(0, radio + amplitud * ondulacion)
                            puntos.push(Qt.point(escena.estrellaX + r * Math.cos(a),
                                                 escena.horizonteY + r * Math.sin(a)))
                        }
                        puntos.push(puntos[0])
                        return puntos
                    }
                }
            }
        }

        Rectangle {
            anchors.fill: parent
            color: "#A9CCF7"
            visible: intro.mareaLista

            Halo {
                anchors.centerIn: parent
                width: 1280
                height: 780
                luz: "#70ffffff"
            }

            Row {
                anchors.horizontalCenter: parent.horizontalCenter
                anchors.bottom: parent.bottom
                anchors.bottomMargin: 67
                spacing: 12
                visible: !intro.calamaresVisible

                Text {
                    text: "Preparando el instalador…"
                    color: "#9916213A"
                    font.family: "Inter"
                    font.pixelSize: 20
                    font.weight: Font.Medium
                }

                Row {
                    anchors.verticalCenter: parent.verticalCenter
                    spacing: 5

                    Repeater {
                        model: 3
                        Rectangle {
                            id: punto
                            required property int index
                            width: 4; height: 4; radius: 2
                            color: "#16213A"
                            opacity: 0.22

                            SequentialAnimation on opacity {
                                running: intro.mareaLista
                                loops: Animation.Infinite
                                PauseAnimation { duration: punto.index * 130 }
                                NumberAnimation { to: 0.62; duration: 390; easing.type: Easing.InOutSine }
                                NumberAnimation { to: 0.22; duration: 390; easing.type: Easing.InOutSine }
                                PauseAnimation { duration: (2 - punto.index) * 130 }
                            }
                        }
                    }
                }
            }
        }
    }

    ParallelAnimation {
        running: true

        SequentialAnimation {
            PauseAnimation { duration: 300 }
            NumberAnimation { target: horizonte; property: "extension"; to: 1; duration: 1400; easing.type: Easing.OutCubic }
        }

        SequentialAnimation {
            PauseAnimation { duration: 1200 }
            NumberAnimation { target: nave; property: "salida"; to: 1; duration: 1600; easing.type: Easing.OutCubic }
            ScriptAction {
                script: {
                    intro.inicioFlotacion = reloj.elapsedTime
                    intro.estrellaLista = true
                }
            }
        }
    }

    NumberAnimation {
        id: fundirTexto
        target: textos
        property: "opacity"
        to: 0
        duration: 350
    }

    SequentialAnimation {
        id: gota

        ParallelAnimation {
            NumberAnimation { target: nave; property: "yGota"; to: -25; duration: 300; easing.type: Easing.OutCubic }
            NumberAnimation { target: nave; property: "escalaGota"; to: 0.8; duration: 300; easing.type: Easing.OutCubic }
            NumberAnimation { target: nave; property: "giroGota"; to: 90; duration: 300; easing.type: Easing.OutCubic }
        }

        ParallelAnimation {
            NumberAnimation {
                target: nave; property: "yGota"; to: escena.horizonteY - nave.yInicial
                duration: 350; easing.type: Easing.InCubic
            }
            NumberAnimation {
                target: nave; property: "escalaGota"; to: 0.55 / nave.escalaInicial
                duration: 350; easing.type: Easing.InCubic
            }
        }

        ScriptAction {
            script: {
                intro.impacto = true
                horizonte.destello = 1
                apagarDestello.start()
            }
        }
        PauseAnimation { duration: 200 }
        NumberAnimation { target: marea; property: "progreso"; to: 1; duration: 1000; easing.type: Easing.InOutCubic }
        ScriptAction {
            script: {
                intro.mareaLista = true
                intro.mareaTerminada()
            }
        }
    }

    NumberAnimation {
        id: apagarDestello
        target: horizonte
        property: "destello"
        to: 0
        duration: 420
        easing.type: Easing.OutCubic
    }
}
