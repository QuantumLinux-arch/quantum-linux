// SPDX-License-Identifier: GPL-3.0-or-later
import QtQuick
import calamares.slideshow 1.0
import io.calamares.core 1.0
import "components"
import "components/Theme.js" as Theme
import "i18n.js" as T

Presentation {
    id: presentation
    readonly property real inset: Theme.inset(width)
    readonly property real topInset: Math.min(70, Math.max(18, height * 0.075))
    readonly property real typeScale: Math.max(0.58, Math.min(1, width / 1120, height / 780))
    readonly property real rowTop: header.y + header.height + 30 * typeScale
    readonly property real rowHeight: Math.max(120, height - rowTop - 34)
    readonly property real slideWidth: Math.max(100, Math.min(840, (width - 2 * inset) * 0.61))
    readonly property real slideX: width - inset - slideWidth
    readonly property real gaugeWidth: Math.max(80, slideX - inset - 28)
    readonly property var messages: [
        "Preparando el disco…", "Copiando Quantum a tu PC…", "Instalando tus apps…",
        "Configurando tu escritorio…", "Dando los últimos toques…"
    ]

    property real startedAt: 0
    property real elapsed: 0
    property real actualProgress: -1
    property string jobMessage: ""
    readonly property real fraction: actualProgress >= 0
                                     ? actualProgress : Math.min(0.95, elapsed / 480000 * 0.95)

    function refreshProgress() {
        const progress = Global.value("quantumProgress");
        actualProgress = typeof progress === "number" && isFinite(progress)
                         ? Math.max(0, Math.min(1, progress)) : -1;
        jobMessage = Global.value("quantumMessage") || "";
    }

    Component.onCompleted: refreshProgress()

    Connections {
        target: Global
        // GlobalStorage emite changed() antes de soltar su mutex.
        function onChanged() { Qt.callLater(presentation.refreshProgress); }
    }

    function switchSlides(from, to, forward) {
        if (from === to) return true;
        from.retire();
        to.visible = true;
        to.reveal();
        return true;
    }

    function onActivate() {
        elapsed = 0;
        startedAt = Date.now();
        if (slides.length > 0) {
            currentSlide = 0;
            slides[0].reveal();
        }
    }

    function onLeave() {
        for (const slide of slides)
            slide.stopAnimations();
    }

    Timer {
        interval: 40
        running: presentation.activatedInCalamares
        repeat: true
        onTriggered: presentation.elapsed = Math.max(0, Date.now() - presentation.startedAt)
    }
    Timer {
        interval: 9000
        running: presentation.activatedInCalamares
        repeat: true
        onTriggered: presentation.goToNextSlide()
    }

    Rectangle {
        anchors.fill: parent
        z: -2
        color: "white"
    }

    Cabecera {
        id: header
        x: presentation.inset
        y: presentation.topInset
        width: presentation.width - 2 * x
        step: "CASI LISTO"
        title: "Instalando Quantum"
        subtitle: "Toma unos minutos. Mientras tanto, mira lo que te espera."
        scaleFactor: presentation.typeScale
    }

    Column {
        id: gauge
        x: presentation.inset
        y: presentation.rowTop + Math.max(0, (presentation.rowHeight - height) / 2)
        width: presentation.gaugeWidth
        spacing: 8

        Canvas {
            id: liquid
            anchors.horizontalCenter: parent.horizontalCenter
            width: Math.max(58, Math.min(390, gauge.width, presentation.rowHeight - 145 * presentation.typeScale))
            height: width
            property real elapsed: presentation.elapsed
            property real fillLevel: presentation.fraction
            onElapsedChanged: requestPaint()
            onFillLevelChanged: requestPaint()

            Behavior on fillLevel {
                enabled: presentation.actualProgress >= 0
                NumberAnimation { duration: 600; easing.type: Easing.OutCubic }
            }

            function wave(ctx, radius, amplitude, phase) {
                const level = radius * (1 - 2 * fillLevel);
                ctx.beginPath();
                for (let x = -radius - 1; x <= radius + 2; x += 2) {
                    const y = level + amplitude * Math.sin(x / radius * Math.PI * 1.4 + phase);
                    if (x === -radius - 1) ctx.moveTo(x, y);
                    else ctx.lineTo(x, y);
                }
                ctx.lineTo(radius + 2, radius + 2);
                ctx.lineTo(-radius - 1, radius + 2);
                ctx.closePath();
            }

            onPaint: {
                const ctx = getContext("2d");
                const r = width / 2 - 5;
                if (r < 1) return;
                const t = elapsed / 1000;
                const amplitude = width / 390 * Math.min(1, fillLevel * 12, (1 - fillLevel) * 12);

                ctx.reset();
                ctx.translate(width / 2, height / 2);
                ctx.beginPath();
                ctx.arc(0, 0, r, 0, 2 * Math.PI);
                ctx.fillStyle = Theme.card;
                ctx.fill();

                ctx.save();
                ctx.clip();
                wave(ctx, r, 10 * amplitude, -t * 1.8);
                ctx.fillStyle = Theme.az3;
                ctx.fill();
                wave(ctx, r, 8 * amplitude, t * 2);
                ctx.fillStyle = Theme.az;
                ctx.fill();

                ctx.restore();
                ctx.beginPath();
                ctx.arc(0, 0, r, 0, 2 * Math.PI);
                ctx.lineWidth = 3;
                ctx.strokeStyle = Theme.az;
                ctx.stroke();
            }

            Image {
                anchors.centerIn: parent
                anchors.verticalCenterOffset: 4 * Math.sin(liquid.elapsed / 730)
                width: liquid.width * 0.44
                height: width
                source: "quantum-mark.svg"
                sourceSize: Qt.size(512, 512)
                fillMode: Image.PreserveAspectFit
                mipmap: true
                rotation: 8 * Math.sin(liquid.elapsed / 1400)
            }
        }

        Texto {
            width: parent.width
            text: Math.floor(presentation.fraction * 100) + " %"
            horizontalAlignment: Text.AlignHCenter
            font.pixelSize: Math.round(60 * presentation.typeScale)
            font.weight: Font.ExtraBold
        }
        Texto {
            width: parent.width
            text: "Avance"
            horizontalAlignment: Text.AlignHCenter
            font.pixelSize: Math.round(16 * presentation.typeScale)
            color: Theme.muted
        }
        Texto {
            width: parent.width
            text: presentation.jobMessage.trim() ||
                  presentation.messages[Math.floor(presentation.elapsed / 12000) % presentation.messages.length]
            textFormat: Text.PlainText
            maximumLineCount: 3
            elide: Text.ElideRight
            horizontalAlignment: Text.AlignHCenter
            font.pixelSize: Math.round(20 * presentation.typeScale)
            color: Theme.muted
            wrapMode: Text.WordWrap
        }
    }

    component QuantumSlide: Slide {
        id: slide
        property string icon
        property string heading
        property string body
        property string image: ""
        property real enter: 0
        property real zoom: 1.04

        function reveal() {
            exitAnimation.stop();
            enter = 0;
            zoom = 1.04;
            if (presentation.activatedInCalamares) {
                entrance.restart();
                zoomOut.restart();
            }
        }

        function retire() {
            entrance.stop();
            zoomOut.stop();
            if (presentation.activatedInCalamares)
                exitAnimation.restart();
            else
                visible = false;
        }

        function stopAnimations() {
            entrance.stop();
            zoomOut.stop();
            exitAnimation.stop();
        }

        x: presentation.slideX
        y: presentation.rowTop + Math.max(0, (presentation.rowHeight - slideContent.height - 24) / 2)
        width: presentation.slideWidth
        height: slideContent.height
        onVisibleChanged: if (visible) reveal(); else stopAnimations()

        Connections {
            target: presentation
            function onActivatedInCalamaresChanged() {
                if (presentation.activatedInCalamares && slide.visible) slide.reveal();
                else slide.stopAnimations();
            }
        }

        NumberAnimation { id: entrance; target: slide; property: "enter"; to: 1; duration: 620; easing.type: Easing.OutCubic }
        NumberAnimation { id: zoomOut; target: slide; property: "zoom"; to: 1; duration: 9000 }
        NumberAnimation {
            id: exitAnimation
            target: slide
            property: "enter"
            to: 0
            duration: 300
            easing.type: Easing.OutCubic
            onFinished: slide.visible = false
        }

        Column {
            id: slideContent
            width: slide.width
            spacing: 11 * presentation.typeScale
            opacity: slide.enter
            transform: Translate { y: (1 - slide.enter) * 22 }

            Item {
                width: parent.width
                height: frame.height

                Sombra {
                    anchors.fill: frame
                    corner: 24
                    spread: 12
                    offset: 5
                }

                Rectangle {
                    id: frame
                    width: parent.width
                    height: Math.min(width * 9 / 16, presentation.rowHeight * 0.69)
                    color: "white"
                    radius: 24
                    border.color: Theme.az3


                    Item {
                        anchors.fill: parent
                        anchors.margins: 12
                        clip: true

                        Image {
                            anchors.fill: parent
                            visible: slide.image.length > 0
                            source: slide.image ? "slides/" + slide.image : ""
                            fillMode: Image.PreserveAspectFit
                            scale: slide.zoom
                            mipmap: true
                        }
                        Burbuja {
                            anchors.centerIn: parent
                            visible: !slide.image
                            width: Math.min(145, frame.height * 0.53)
                            symbol: slide.icon
                        }
                    }
                }
            }
            Texto {
                width: parent.width
                text: slide.heading
                font.pixelSize: Math.round(30 * presentation.typeScale)
                font.weight: Font.ExtraBold
                wrapMode: Text.WordWrap
            }
            Texto {
                width: parent.width
                text: slide.body
                color: Theme.muted
                font.pixelSize: Math.round(20 * presentation.typeScale)
                wrapMode: Text.WordWrap
            }

            Row {
                spacing: 8
                Repeater {
                    model: presentation.slides.length
                    Rectangle {
                        required property int index
                        width: index === presentation.currentSlide ? 24 : 12
                        height: 12
                        radius: 6
                        color: index === presentation.currentSlide ? Theme.accent : Theme.az3
                        Behavior on width { NumberAnimation { duration: 200; easing.type: Easing.OutCubic } }
                    }
                }
            }
        }
    }

    QuantumSlide {
        icon: "rocket_launch"
        heading: T.t("Bienvenido a Quantum")
        body: T.t("En unos minutos tendrás un sistema rápido, bonito y listo para jugar. Como Windows, pero mejor. Hecho con la comunidad.")
    }
    QuantumSlide {
        icon: "stadia_controller"
        heading: T.t("Fotón: todos tus juegos")
        body: T.t("Steam, Epic, GOG y Amazon juntos en una biblioteca, con modo juego, FPS en pantalla y Proton-GE con un clic.")
        image: "foton.jpg"
    }
    QuantumSlide {
        icon: "storefront"
        heading: T.t("Quantum Store")
        body: T.t("Miles de apps de Arch, Flathub y la comunidad. Buscas, haces clic y listo: sin terminal.")
        image: "store.jpg"
    }
    QuantumSlide {
        icon: "palette"
        heading: T.t("Tu estilo, al instante")
        body: T.t("Modo claro u oscuro, fondos y colores que se adaptan a tu fondo de pantalla en todo el sistema.")
        image: "colores.jpg"
    }
    QuantumSlide {
        icon: "grid_view"
        heading: T.t("Fácil si vienes de Windows")
        body: T.t("Menú Inicio, barra de tareas, Alt+Tab, Win+E y ventanas en mosaico. Y los .exe se abren con doble clic.")
        image: "inicio.jpg"
    }
    QuantumSlide {
        icon: "history"
        heading: T.t("Seguro ante errores")
        body: T.t("Antes de cada actualización se guarda una copia del sistema. Si algo falla, eliges la anterior al arrancar.")
        image: "mosaico.jpg"
    }
    QuantumSlide {
        icon: "favorite"
        heading: T.t("Hecho con la comunidad")
        body: T.t("Sigue el proyecto y propone ideas en TikTok (@quantum.os) y en quantumlinux-arch.github.io")
    }
}
