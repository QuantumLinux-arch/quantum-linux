// SPDX-License-Identifier: GPL-3.0-or-later
import io.calamares.ui 1.0
import io.calamares.core 1.0
import QtQuick
import "i18n.js" as T

Rectangle {
    id: sidebar
    color: "#A9CCF7"
    clip: true

    readonly property color ink: "#16213A"
    readonly property color accent: "#3A6DB5"
    readonly property var titles: ["Idioma", "Ubicación", "Teclado", "Disco",
                                   "Tu cuenta", "Apps", "Resumen", "Instalar"]
    readonly property var icons: ["translate", "public", "keyboard", "hard_drive",
                                  "person", "apps", "checklist", "download"]
    readonly property int stepIndex: ViewManager.currentStepIndex
    readonly property bool installed: (steps.count > 1 && ViewManager.quitIcon === "dialog-ok-apply")
                                      || (steps.count === 1 && stepIndex === 0
                                          && steps.itemAt(0)?.display === qsTranslate("FinishedQmlViewStep", "Finish", "@label"))
    readonly property bool installing: !ViewManager.backAndNextVisible
    // La secuencia real incluye una vista interna de ejecución antes de finishedq.
    readonly property bool nimbusSteps: steps.count === 8 || steps.count === 9
    readonly property int rowCount: nimbusSteps ? titles.length : steps.count
    readonly property int activeRow: nimbusSteps ? Math.min(stepIndex, 7) : stepIndex
    readonly property bool compact: width < 160
    readonly property real inset: Math.min(28, width * 0.105)
    readonly property real rowsTop: Math.min(250, Math.max(120, height - rowCount * 58 - 106))
    readonly property real rowHeight: Math.min(58, Math.max(28, (height - rowsTop - 80) / Math.max(1, rowCount)))
    readonly property real tongueHeight: Math.min(50, rowHeight - 6)
    property bool started: false

    function showStep() {
        if (activeRow < 0)
            return;
        const top = rowsTop + activeRow * rowHeight + (rowHeight - tongueHeight) / 2;
        const bottom = top + tongueHeight;
        const movingUp = top < tongue.topEdge;
        slide.stop();
        front.target = tongue;
        front.property = movingUp ? "topEdge" : "bottomEdge";
        front.to = movingUp ? top : bottom;
        rear.target = tongue;
        rear.property = movingUp ? "bottomEdge" : "topEdge";
        rear.to = movingUp ? bottom : top;

        if (!started) {
            tongue.topEdge = top;
            tongue.bottomEdge = bottom;
            started = true;
        } else {
            slide.start();
        }
    }

    onActiveRowChanged: { if (tongue) showStep(); }
    Component.onCompleted: showStep()
    onRowsTopChanged: { if (started) showStep(); }
    onRowHeightChanged: { if (started) showStep(); }

    Image {
        id: logo
        x: sidebar.inset
        y: sidebar.compact ? Math.max(8, sidebar.rowsTop - 134)
                           : Math.min(79, Math.max(20, sidebar.rowsTop - 108))
        z: 1
        width: Math.min(52, sidebar.width * 0.23)
        height: width
        source: "file://" + Branding.imagePath(Branding.ProductLogo)
        fillMode: Image.PreserveAspectFit
        mipmap: true
    }

    Column {
        x: sidebar.compact ? logo.x : logo.x + logo.width + 8
        y: sidebar.compact ? logo.y + logo.height + 4 : logo.y + (logo.height - height) / 2
        width: sidebar.width - x - (sidebar.compact ? 9 : 34)
        z: 1
        Text {
            width: parent.width
            text: T.t("Instalar")
            fontSizeMode: Text.HorizontalFit
            minimumPixelSize: 12
            color: sidebar.ink
            font.family: "Inter"
            font.weight: Font.ExtraBold
            font.pixelSize: 26
        }
        Text {
            width: parent.width
            text: "Quantum Linux"
            elide: Text.ElideRight
            color: Qt.rgba(22/255, 33/255, 58/255, 0.65)
            font.family: "Inter"
            font.pixelSize: 17
            fontSizeMode: Text.HorizontalFit
            minimumPixelSize: 11
        }
    }

    Rectangle {
        x: sidebar.inset
        y: sidebar.rowsTop - (sidebar.compact ? 41 : 51)
        width: parent.width - 2 * x
        height: 1
        color: Qt.rgba(22/255, 33/255, 58/255, 0.12)
    }

    Text {
        x: sidebar.inset
        y: sidebar.rowsTop - 33
        text: T.t("PASOS")
        color: Qt.rgba(22/255, 33/255, 58/255, 0.55)
        font.family: "Inter"
        font.pixelSize: 13
        font.weight: Font.Bold
        font.letterSpacing: 1.4
    }

    ParallelAnimation {
        id: slide
        NumberAnimation { id: front; duration: 500; easing.type: Easing.OutBack }
        SequentialAnimation {
            PauseAnimation { duration: 100 }
            NumberAnimation { id: rear; duration: 650; easing.type: Easing.OutCubic }
        }
    }

    // La franja y las orejas dibujan un borde continuo con el panel blanco.
    Canvas {
        id: tongue
        anchors.fill: parent
        property real topEdge: 0
        property real bottomEdge: 0
        property real entrance: sidebar.started ? 0 : 1
        Behavior on entrance { NumberAnimation { duration: 450; easing.type: Easing.OutCubic } }
        onTopEdgeChanged: requestPaint()
        onBottomEdgeChanged: requestPaint()
        onEntranceChanged: requestPaint()
        onWidthChanged: requestPaint()
        onHeightChanged: requestPaint()

        onPaint: {
            const ctx = getContext("2d");
            ctx.clearRect(0, 0, width, height);
            ctx.fillStyle = "#FFFFFF";
            const seam = Math.min(34, width);
            ctx.beginPath();
            ctx.moveTo(width, 0);
            ctx.quadraticCurveTo(width - seam, 0, width - seam, seam);
            ctx.lineTo(width - seam, height - seam);
            ctx.quadraticCurveTo(width - seam, height, width, height);
            ctx.closePath();
            ctx.fill();

            if (bottomEdge <= topEdge)
                return;
            const stretch = Math.max(0, bottomEdge - topEdge - sidebar.tongueHeight);
            const x = 14 - Math.min(40, stretch * 0.32) + entrance * width;
            const right = width + entrance * width;
            const top = topEdge;
            const bottom = bottomEdge;
            const r = Math.min(18, (bottom - top) / 2);
            const ear = 20;
            const join = right - seam;
            const earLeft = Math.max(x + r, join - ear);

            ctx.beginPath();
            ctx.moveTo(x + r, top);
            ctx.lineTo(earLeft, top);
            ctx.quadraticCurveTo(join, top, join, top - ear);
            ctx.lineTo(right, top - ear);
            ctx.lineTo(right, bottom + ear);
            ctx.lineTo(join, bottom + ear);
            ctx.quadraticCurveTo(join, bottom, earLeft, bottom);
            ctx.lineTo(x + r, bottom);
            ctx.quadraticCurveTo(x, bottom, x, bottom - r);
            ctx.lineTo(x, top + r);
            ctx.quadraticCurveTo(x, top, x + r, top);
            ctx.closePath();
            ctx.fill();
        }
    }

    Repeater {
        id: steps
        model: ViewManager

        Item {
            id: row
            required property int index
            required property string display
            readonly property bool done: index < sidebar.activeRow
                                         || (index === sidebar.activeRow && sidebar.installed)
            readonly property bool current: index === sidebar.activeRow && !sidebar.installed
            visible: index < sidebar.rowCount
            width: sidebar.width
            height: sidebar.rowHeight
            y: sidebar.rowsTop + index * height
            x: -44
            opacity: 0

            SequentialAnimation {
                running: sidebar.started && row.visible
                PauseAnimation { duration: row.index * 60 }
                ParallelAnimation {
                    NumberAnimation { target: row; property: "x"; to: 0; duration: 400; easing.type: Easing.OutCubic }
                    NumberAnimation { target: row; property: "opacity"; to: 1; duration: 400; easing.type: Easing.OutCubic }
                }
            }

            Rectangle {
                id: dot
                x: sidebar.inset
                anchors.verticalCenter: parent.verticalCenter
                width: Math.min(30, row.height - 4, sidebar.width * 0.17)
                height: width
                radius: width / 2
                color: row.done || row.current ? sidebar.accent : Qt.rgba(22/255, 33/255, 58/255, 0.18)
                Text {
                    anchors.centerIn: parent
                    visible: !row.done
                    text: row.index + 1
                    color: row.current ? "#FFFFFF" : sidebar.ink
                    font.family: "Inter"
                    font.pixelSize: 14
                    font.weight: Font.Bold
                }
                Text {
                    anchors.centerIn: parent
                    visible: row.done
                    text: "check"
                    color: "#FFFFFF"
                    font.family: "Material Symbols Rounded"
                    font.pixelSize: 20
                    scale: row.done ? 1 : 0
                    Behavior on scale { NumberAnimation { duration: 300; easing.type: Easing.OutBack } }
                }
            }

            Text {
                id: icon
                anchors.left: dot.right
                anchors.leftMargin: 7
                anchors.verticalCenter: parent.verticalCenter
                width: visible ? 24 : 0
                visible: sidebar.nimbusSteps && !sidebar.compact
                text: sidebar.icons[row.index] || ""
                color: sidebar.ink
                font.family: "Material Symbols Rounded"
                font.pixelSize: 24
            }

            Text {
                anchors.left: icon.right
                anchors.leftMargin: icon.visible ? 7 : 0
                anchors.right: parent.right
                anchors.rightMargin: !sidebar.compact ? 34 : 9
                anchors.verticalCenter: parent.verticalCenter
                text: sidebar.nimbusSteps ? T.t(sidebar.titles[row.index] || "") : row.display
                elide: Text.ElideRight
                font.family: "Inter"
                font.pixelSize: 18
                minimumPixelSize: 12
                fontSizeMode: Text.HorizontalFit
                font.weight: row.current ? Font.Bold : Font.DemiBold
                color: row.current ? sidebar.ink : Qt.rgba(22/255, 33/255, 58/255, 0.78)
            }
        }
    }

    Column {
        anchors.left: parent.left
        anchors.leftMargin: sidebar.inset
        anchors.right: parent.right
        anchors.rightMargin: 42
        anchors.bottom: parent.bottom
        anchors.bottomMargin: 21
        spacing: 8

        Text {
            width: parent.width
            text: sidebar.installed ? T.t("Instalado") : sidebar.installing ? T.t("Instalando…")
                  : T.t("Paso %1 de %2").arg(Math.max(1, sidebar.activeRow + 1)).arg(sidebar.rowCount)
            color: Qt.rgba(22/255, 33/255, 58/255, 0.7)
            font.family: "Inter"
            font.pixelSize: 15
            font.weight: Font.DemiBold
            elide: Text.ElideRight
        }

        Rectangle {
            width: parent.width
            height: 8
            radius: 4
            color: Qt.rgba(1, 1, 1, 0.55)
            Rectangle {
                width: parent.width * (sidebar.activeRow + 1) / Math.max(1, sidebar.rowCount)
                height: parent.height
                radius: 4
                color: sidebar.accent
                Behavior on width { NumberAnimation { duration: 450; easing.type: Easing.OutCubic } }
            }
        }

        Text {
            visible: typeof debug !== "undefined" && debug.enabled
            text: T.t("Depurar")
            color: sidebar.ink
            font.family: "Inter"
            font.pixelSize: 12
            font.underline: true
            MouseArea {
                anchors.fill: parent
                cursorShape: Qt.PointingHandCursor
                onClicked: debug.toggle()
            }
        }
    }
}
