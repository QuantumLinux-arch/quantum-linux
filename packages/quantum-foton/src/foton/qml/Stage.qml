import QtQuick
import QtQuick.Layouts
import QtQuick.Effects

// Escenario de la biblioteca: el juego elegido llena la parte de arriba, el fondo toma su color,
// y abajo un carrusel con tus juegos recientes (← → para cambiar, Enter para jugar).
Item {
    id: st
    readonly property var recent: window.all.filter(x => !x.hidden).slice(0, 12)
    readonly property var g: recent.find(x => x.key === window.selKey) || recent[0] || null
    readonly property int sel: g ? recent.findIndex(x => x.key === g.key) : -1
    readonly property bool carousel: recent.length > 1
    height: carousel ? 720 : 500
    clip: false

    function step(d) {
        if (!recent.length) return;
        const i = Math.max(0, Math.min(recent.length - 1, sel + d));
        window.selKey = recent[i].key;
    }

    // ---------------------------------------------------------- imagen con fundido entre dos capas
    property int capa: 0
    property string actual: ""
    readonly property string fuente: g ? window.img(g.hero || g.cover) : ""
    onFuenteChanged: {
        if (fuente === actual) return;
        actual = fuente;
        capa = 1 - capa;
        (capa === 0 ? imgA : imgB).source = fuente;
        (capa === 0 ? ambA : ambB).source = fuente;
    }

    // fondo ambiente: la misma imagen, muy desenfocada, se derrama por toda la ventana
    Item {
        id: ambiente
        x: -40; y: -60
        width: parent.width + 80; height: parent.height + 320
        opacity: 0.55
        Image { id: ambA; anchors.fill: parent; fillMode: Image.PreserveAspectCrop; sourceSize: Qt.size(320, 180); asynchronous: true
                opacity: st.capa === 0 && status === Image.Ready ? 1 : 0; Behavior on opacity { NumberAnimation { duration: 1100 } } }
        Image { id: ambB; anchors.fill: parent; fillMode: Image.PreserveAspectCrop; sourceSize: Qt.size(320, 180); asynchronous: true
                opacity: st.capa === 1 && status === Image.Ready ? 1 : 0; Behavior on opacity { NumberAnimation { duration: 1100 } } }
        layer.enabled: true
        layer.effect: MultiEffect { blurEnabled: true; blur: 1; blurMax: 64; saturation: 0.35; autoPaddingEnabled: false }
    }
    Rectangle {      // el ambiente se funde con el fondo de la ventana
        x: -40; y: -60
        width: parent.width + 80; height: parent.height + 320
        gradient: Gradient {
            GradientStop { position: 0; color: theme.alpha(theme.bg, 0.15) }
            GradientStop { position: 0.55; color: theme.alpha(theme.bg, 0.8) }
            GradientStop { position: 0.85; color: theme.bg }
        }
    }

    // imagen nítida a la derecha, con zoom lento
    Item {
        id: escena
        anchors.right: parent.right; anchors.rightMargin: -28
        y: -22
        width: parent.width + 56; height: 600
        clip: true
        Item {
            id: kb
            anchors.fill: parent
            // cada imagen nueva entra con un zoom que se asienta y queda quieta (antes el zoom no paraba nunca y la
            // ventana se redibujaba 60 veces por segundo: Fotón se sentía pesado)
            Image { id: imgA; anchors.fill: parent; fillMode: Image.PreserveAspectCrop; asynchronous: true
                    opacity: st.capa === 0 && status === Image.Ready ? 1 : 0; Behavior on opacity { NumberAnimation { duration: 900 } }
                    onStatusChanged: if (status === Image.Ready && st.capa === 0) zA.restart()
                    NumberAnimation { id: zA; target: imgA; property: "scale"; from: 1.09; to: 1.02; duration: 2600; easing.type: Easing.OutCubic } }
            Image { id: imgB; anchors.fill: parent; fillMode: Image.PreserveAspectCrop; asynchronous: true
                    opacity: st.capa === 1 && status === Image.Ready ? 1 : 0; Behavior on opacity { NumberAnimation { duration: 900 } }
                    onStatusChanged: if (status === Image.Ready && st.capa === 1) zB.restart()
                    NumberAnimation { id: zB; target: imgB; property: "scale"; from: 1.09; to: 1.02; duration: 2600; easing.type: Easing.OutCubic } }
        }
        Rectangle {
            anchors.fill: parent
            gradient: Gradient {
                orientation: Gradient.Horizontal
                GradientStop { position: 0; color: theme.alpha(theme.bg, 0.94) }
                GradientStop { position: 0.32; color: theme.alpha(theme.bg, 0.78) }
                GradientStop { position: 0.68; color: "transparent" }
            }
        }
        Rectangle {
            anchors.fill: parent
            gradient: Gradient {
                GradientStop { position: 0; color: theme.alpha(theme.bg, 0.35) }
                GradientStop { position: 0.18; color: "transparent" }
                GradientStop { position: 0.6; color: "transparent" }
                GradientStop { position: 1; color: theme.bg }
            }
        }
    }

    // ---------------------------------------------------------- información del juego
    ColumnLayout {
        id: info
        x: 0; y: 84
        width: Math.min(600, parent.width * 0.48)
        spacing: 0
        Row {
            spacing: 8
            Rectangle {
                id: punto
                width: 7; height: 7; radius: 4; anchors.verticalCenter: parent.verticalCenter
                color: "#5ce1b9"
                // late tres veces al cambiar de juego y queda encendido
                SequentialAnimation on opacity { id: latePunto; loops: 3; NumberAnimation { to: 0.3; duration: 700; easing.type: Easing.InOutSine } NumberAnimation { to: 1; duration: 700; easing.type: Easing.InOutSine } }
                Connections { target: st; function onGChanged() { latePunto.restart() } }
            }
            T {
                text: (st.g && st.g.lastPlayed ? tr.t("Sigue jugando") : tr.t("En tu biblioteca")).toUpperCase()
                color: Qt.rgba(1, 1, 1, 0.62); font.pixelSize: 12; font.weight: Font.DemiBold; font.letterSpacing: 2.4
            }
        }
        // título que aparece letra por letra
        Flow {
            id: titulo
            Layout.fillWidth: true
            Layout.topMargin: 12
            spacing: 0
            readonly property string nombre: st.g ? st.g.name : ""
            readonly property int tam: nombre.length > 22 ? 44 : nombre.length > 14 ? 52 : 64
            readonly property var palabras: {
                const out = []; let i = 0;
                for (const w of nombre.split(" ")) { out.push({ w: w, i: i }); i += w.length + 1; }
                return out;
            }
            Repeater {
                model: titulo.palabras
                Row {
                    id: palabra
                    required property var modelData
                    required property int index
                    Repeater {
                        model: palabra.modelData.w.split("").concat(palabra.index < titulo.palabras.length - 1 ? ["\u00a0"] : [])
                        T {
                            id: letra
                            required property string modelData
                            required property int index
                            text: modelData
                            color: "white"
                            font.pixelSize: titulo.tam; font.weight: Font.Black; font.letterSpacing: -titulo.tam * 0.03
                            opacity: 0
                            transform: Translate { id: sube; y: 22 }
                            Component.onCompleted: aparece.start()
                            SequentialAnimation {
                                id: aparece
                                PauseAnimation { duration: (palabra.modelData.i + letra.index) * 26 }
                                ParallelAnimation {
                                    NumberAnimation { target: letra; property: "opacity"; to: 1; duration: 600; easing.type: Easing.OutQuint }
                                    NumberAnimation { target: sube; property: "y"; to: 0; duration: 700; easing.type: Easing.OutQuint }
                                }
                            }
                        }
                    }
                }
            }
        }
        // datos
        Flow {
            id: meta
            Layout.fillWidth: true
            Layout.topMargin: 14
            spacing: 8
            Repeater {
                model: st.g ? [
                    { i: "deployed_code", t: window.srcName(st.g.source) },
                    { i: "category", t: st.g.genre || "" },
                    { i: "terminal", t: st.g.source === "windows" ? tr.t("Windows · Proton") : st.g.source === "steam" ? "" : tr.t("Linux nativo") },
                    { i: "history", t: st.g.lastPlayed ? window.ago(st.g.lastPlayed) : "" },
                ].filter(x => x.t) : []
                Rectangle {
                    id: chip
                    required property var modelData
                    required property int index
                    implicitWidth: chipRow.implicitWidth + 22; implicitHeight: 30; radius: 15
                    color: Qt.rgba(1, 1, 1, 0.09)
                    border.width: 1; border.color: Qt.rgba(1, 1, 1, 0.08)
                    opacity: 0; scale: 0.8
                    Component.onCompleted: pop.start()
                    SequentialAnimation {
                        id: pop
                        PauseAnimation { duration: 200 + chip.index * 60 }
                        ParallelAnimation {
                            NumberAnimation { target: chip; property: "opacity"; to: 1; duration: 300 }
                            NumberAnimation { target: chip; property: "scale"; to: 1; duration: 450; easing.type: Easing.OutBack }
                        }
                    }
                    Row {
                        id: chipRow
                        anchors.centerIn: parent; spacing: 6
                        Sym { text: chip.modelData.i; size: 15; color: Qt.rgba(1, 1, 1, 0.75); anchors.verticalCenter: parent.verticalCenter }
                        T { text: chip.modelData.t; color: Qt.rgba(1, 1, 1, 0.88); font.pixelSize: 13; font.weight: Font.DemiBold; anchors.verticalCenter: parent.verticalCenter }
                    }
                }
            }
        }
        T {
            id: desc
            Layout.fillWidth: true
            Layout.maximumWidth: 480
            Layout.topMargin: 16
            visible: text !== ""
            text: st.g && st.g.desc ? st.g.desc : ""
            color: Qt.rgba(1, 1, 1, 0.72); font.pixelSize: 15; lineHeight: 1.25
            wrapMode: Text.WordWrap; maximumLineCount: 3
            onTextChanged: { opacity = 0; descIn.restart(); }
            NumberAnimation on opacity { id: descIn; from: 0; to: 1; duration: 700; easing.type: Easing.OutCubic }
        }
        RowLayout {
            Layout.topMargin: 26
            spacing: 10
            PlayButton { big: true; hint: "Enter"; onClicked: window.launch(st.g) }
            Redondo { icon: "info"; tip: tr.t("Detalles"); onClicked: detail.show(st.g) }
            Redondo { icon: "star"; filled: st.g && st.g.fav; tint: st.g && st.g.fav ? "#F5C542" : "white"; tip: tr.t("Favorito"); onClicked: foton.toggleFav(st.g.key) }
            Redondo { icon: "tune"; tip: tr.t("Editar portada y nombre"); onClicked: editGame.show(st.g) }
        }
    }

    // ---------------------------------------------------------- herramientas del juego (vidrio)
    Rectangle {
        id: herr
        anchors.right: parent.right
        y: info.y + info.height - height + 4
        width: 290
        height: herrCol.implicitHeight + 32
        radius: 20
        color: Qt.rgba(0.08, 0.075, 0.11, 0.62)
        border.width: 1; border.color: Qt.rgba(1, 1, 1, 0.1)
        visible: st.width > 1000
        ColumnLayout {
            id: herrCol
            x: 18; y: 16; width: parent.width - 36
            spacing: 12
            RowLayout {
                spacing: 12
                Rectangle {
                    implicitWidth: 36; implicitHeight: 36; radius: 11
                    color: Qt.rgba(0.36, 0.88, 0.72, 0.15)
                    Sym { anchors.centerIn: parent; text: "verified"; fill: 1; size: 20; color: "#5ce1b9" }
                }
                ColumnLayout {
                    spacing: 1
                    T { text: tr.t("Listo para jugar"); font.pixelSize: 14; font.weight: Font.Bold; color: "white" }
                    T { text: st.g && st.g.source === "windows" ? tr.t("Juego de Windows · corre con Proton") : tr.t("Se abre con todo lo que necesita");
                        font.pixelSize: 12; color: Qt.rgba(1, 1, 1, 0.55) }
                }
            }
            Fila { text: tr.t("Mostrar FPS"); on: foton.tools.fps; onClicked: foton.setFps(!on) }
            Fila { text: tr.t("Modo juego"); sub: tr.t("sin avisos"); on: foton.tools.gamemode; onClicked: foton.setGamemode(!on) }
            Fila { visible: !!(st.g && st.g.roblox); text: tr.t("Gráficos papa"); sub: tr.t("PC modesto"); on: foton.tools.potato; onClicked: foton.setPotato(!on) }
        }
    }

    // ---------------------------------------------------------- carrusel
    T {
        visible: st.carousel
        x: 0; y: 470
        text: tr.t("Recientes"); font.pixelSize: 18; font.weight: Font.ExtraBold; color: "white"
    }
    ListView {
        id: lista
        visible: st.carousel
        x: -28; y: 500
        width: parent.width + 56; height: 230
        orientation: ListView.Horizontal
        spacing: 18
        leftMargin: 28; rightMargin: 60
        model: st.recent
        currentIndex: st.sel
        highlightRangeMode: ListView.ApplyRange
        preferredHighlightBegin: 28
        preferredHighlightEnd: width * 0.62
        highlightMoveDuration: 650
        boundsBehavior: Flickable.StopAtBounds
        delegate: Item {
            id: por
            required property var modelData
            required property int index
            readonly property bool on: index === st.sel
            width: 124; height: 230
            z: on ? 2 : 1
            opacity: 0
            Component.onCompleted: entra.start()
            SequentialAnimation {
                id: entra
                PauseAnimation { duration: 300 + por.index * 45 }
                NumberAnimation { target: por; property: "opacity"; to: 1; duration: 400 }
            }
            Item {
                id: tapa
                width: 124; height: 186
                y: por.on ? 4 : 18
                scale: por.on ? 1.14 : porArea.containsMouse ? 1.05 : 1
                Behavior on y { NumberAnimation { duration: 500; easing.type: Easing.OutBack } }
                Behavior on scale { NumberAnimation { duration: 500; easing.type: Easing.OutBack } }
                transform: [
                    Rotation { origin.x: 62; origin.y: 93; axis { x: 0; y: 1; z: 0 } angle: porArea.containsMouse && !por.on ? (porArea.mouseX / 124 - 0.5) * 18 : 0
                               Behavior on angle { NumberAnimation { duration: 200 } } },
                    Rotation { origin.x: 62; origin.y: 93; axis { x: 1; y: 0; z: 0 } angle: porArea.containsMouse && !por.on ? (0.5 - porArea.mouseY / 186) * 18 : 0
                               Behavior on angle { NumberAnimation { duration: 200 } } }
                ]
                Rectangle {        // aro blanco y brillo del elegido
                    anchors.fill: parent; anchors.margins: -3
                    radius: 17
                    color: "white"
                    opacity: por.on ? 1 : 0
                    Behavior on opacity { NumberAnimation { duration: 250 } }
                    layer.enabled: por.on
                    layer.effect: MultiEffect { shadowEnabled: true; shadowColor: theme.indigo; shadowBlur: 1; shadowOpacity: 0.9; shadowVerticalOffset: 14 }
                }
                Rectangle { anchors.fill: parent; radius: 14; color: theme.card }
                RoundImage {
                    anchors.fill: parent
                    radius: 14
                    source: window.img(por.modelData.cover)
                    sourceSize: Qt.size(250, 375)
                    opacity: por.on || porArea.containsMouse ? 1 : 0.62
                    Behavior on opacity { NumberAnimation { duration: 300 } }
                }
                T {     // sin portada: el nombre
                    anchors.fill: parent; anchors.margins: 10
                    visible: !por.modelData.cover
                    text: por.modelData.name; wrapMode: Text.WordWrap; horizontalAlignment: Text.AlignHCenter
                    font.weight: Font.Bold; color: "white"
                }
            }
            T {
                anchors.horizontalCenter: tapa.horizontalCenter
                y: 216; width: 160
                horizontalAlignment: Text.AlignHCenter
                text: por.modelData.name
                font.pixelSize: 12; font.weight: Font.DemiBold; color: Qt.rgba(1, 1, 1, 0.7)
                opacity: por.on ? 1 : 0
                Behavior on opacity { NumberAnimation { duration: 300 } }
            }
            MouseArea {
                id: porArea
                anchors.fill: tapa
                hoverEnabled: true
                cursorShape: Qt.PointingHandCursor
                onClicked: por.on ? window.launch(por.modelData) : (window.selKey = por.modelData.key)
            }
        }
    }

    component Redondo: Rectangle {
        id: rd
        property string icon
        property string tip
        property bool filled: false
        property color tint: "white"
        signal clicked
        implicitWidth: 56; implicitHeight: 56; radius: 28
        color: rdArea.containsMouse ? Qt.rgba(1, 1, 1, 0.18) : Qt.rgba(1, 1, 1, 0.1)
        border.width: 1; border.color: Qt.rgba(1, 1, 1, 0.08)
        scale: rdArea.pressed ? 0.9 : rdArea.containsMouse ? 1.08 : 1
        Behavior on scale { NumberAnimation { duration: 350; easing.type: Easing.OutBack } }
        Behavior on color { ColorAnimation { duration: 150 } }
        Sym { anchors.centerIn: parent; text: rd.icon; size: 24; fill: rd.filled ? 1 : 0; color: rd.tint }
        MouseArea { id: rdArea; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: rd.clicked() }
    }
    component Fila: RowLayout {
        id: fl
        property string text
        property string sub: ""
        property bool on: false
        signal clicked
        Layout.fillWidth: true
        T { text: fl.text; font.pixelSize: 13; color: Qt.rgba(1, 1, 1, 0.8) }
        T { visible: fl.sub !== ""; text: fl.sub; font.pixelSize: 12; color: Qt.rgba(1, 1, 1, 0.4) }
        Item { Layout.fillWidth: true }
        Toggle { on: fl.on; onClicked: fl.clicked() }
    }
}
