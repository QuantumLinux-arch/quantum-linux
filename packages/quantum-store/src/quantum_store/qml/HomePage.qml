import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import QtQuick.Shapes
import QtQuick.Effects

// Explorar: «¿Qué quieres hacer hoy?», un buscador grande que entiende lo que quieres hacer,
// categorías en mosaico y abajo las filas de apps de Flathub.
// Mientras carga muestra esqueletos y, si no hay conexión, tarjeta con botón de reintentar.
Flickable {
    id: pg
    objectName: "flick-inicio"
    contentHeight: col.implicitHeight + 60
    clip: true
    boundsBehavior: Flickable.StopAtBounds
    ScrollBar.vertical: ScrollBar {}

    readonly property var h: store?.home ?? ({})
    readonly property var ejemplos: [tr.t("algo como Photoshop"), tr.t("un programa para editar videos"), tr.t("hablar con mis amigos"),
                                     tr.t("hacer una presentación"), tr.t("grabar mi pantalla"), tr.t("dibujar con mi tableta")]
    property int ej: 0
    Timer { interval: 3200; repeat: true; running: window.page === "inicio" && !campo.text && pg.contentY < 300 && Qt.application.state === Qt.ApplicationActive; onTriggered: pg.ej = (pg.ej + 1) % pg.ejemplos.length }
    onVisibleChanged: if (visible) { campo.text = ""; contentY = 0; }
    readonly property bool loading: (store?.busy ?? []).indexOf("home") >= 0
    readonly property bool hasContent: ["popular", "games", "create", "office", "trending"].some(k => (pg.h[k] || []).length > 0)
    readonly property bool failed: !loading && !hasContent && !!(store?.homeError ?? false)

    ColumnLayout {
        id: col
        x: 40; y: 34
        width: pg.width - 80
        spacing: 0

        // ------------------------------------------------------------ título
        Row {
            id: titulo
            Layout.alignment: Qt.AlignHCenter
            spacing: 14
            opacity: 0
            Component.onCompleted: tituloIn.start()
            ParallelAnimation {
                id: tituloIn
                NumberAnimation { target: titulo; property: "opacity"; to: 1; duration: 700; easing.type: Easing.OutCubic }
                NumberAnimation { target: tituloY; property: "y"; from: 24; to: 0; duration: 900; easing.type: Easing.OutQuint }
            }
            transform: Translate { id: tituloY }
            T { text: tr.t("¿Qué quieres"); font.pixelSize: 46; font.weight: Font.Black; font.letterSpacing: -1.4 }
            // «hacer» con el degradado de Quantum
            Item {
                width: hacer.implicitWidth; height: hacer.implicitHeight
                T { id: hacer; text: tr.t("hacer"); font.pixelSize: 46; font.weight: Font.Black; font.letterSpacing: -1.4; visible: false; layer.enabled: true }
                Rectangle {
                    id: degr
                    anchors.fill: parent; visible: false; layer.enabled: true
                    gradient: Gradient {
                        orientation: Gradient.Horizontal
                        GradientStop { position: 0; color: theme.cyan }
                        GradientStop { position: 0.5; color: theme.indigo }
                        GradientStop { position: 1; color: theme.violet }
                    }
                }
                MultiEffect { anchors.fill: parent; source: degr; maskEnabled: true; maskSource: hacer }
            }
            T { text: tr.t("hoy?"); font.pixelSize: 46; font.weight: Font.Black; font.letterSpacing: -1.4 }
        }

        // ------------------------------------------------------------ buscador grande
        Item {
            id: grande
            Layout.alignment: Qt.AlignHCenter
            Layout.topMargin: 26
            Layout.preferredWidth: Math.min(720, col.width)
            Layout.preferredHeight: 64
            opacity: 0
            Component.onCompleted: grandeIn.start()
            SequentialAnimation {
                id: grandeIn
                PauseAnimation { duration: 150 }
                ParallelAnimation {
                    NumberAnimation { target: grande; property: "opacity"; to: 1; duration: 600 }
                    NumberAnimation { target: grande; property: "scale"; from: 0.94; to: 1; duration: 700; easing.type: Easing.OutBack }
                }
            }
            // aro de colores que gira
            Shape {
                anchors.fill: parent
                anchors.margins: -1.5
                opacity: campo.activeFocus ? 1 : 0.55
                Behavior on opacity { NumberAnimation { duration: 300 } }
                ShapePath {
                    strokeColor: "transparent"
                    fillGradient: ConicalGradient {
                        centerX: grande.width / 2 + 1.5; centerY: 33.5
                        angle: aro.a
                        GradientStop { position: 0; color: "#4FD8FF" }
                        GradientStop { position: 0.33; color: "#6A5CFF" }
                        GradientStop { position: 0.66; color: "#B14DFF" }
                        GradientStop { position: 0.85; color: "#FF8A5B" }
                        GradientStop { position: 1; color: "#4FD8FF" }
                    }
                    PathRectangle { x: 0; y: 0; width: grande.width + 3; height: 67; radius: 33.5 }
                }
            }
            // el aro da una vuelta al tomar el foco y avanza un poco con cada tecla; quieto no anima nada
            QtObject { id: aro; property real a: 0
                Behavior on a { NumberAnimation { duration: 1200; easing.type: Easing.OutCubic } } }
            Connections { target: campo
                function onActiveFocusChanged() { if (campo.activeFocus) aro.a += 360 }
                function onTextChanged() { aro.a += 24 } }
            Connections { target: pg; function onVisibleChanged() { if (pg.visible) aro.a += 180 } }
            Rectangle {
                anchors.fill: parent
                radius: 32
                color: Qt.tint(theme.bg, theme.alpha(theme.card, 0.9))
                layer.enabled: campo.activeFocus
                layer.effect: MultiEffect { shadowEnabled: true; shadowColor: theme.indigo; shadowBlur: 1; shadowOpacity: 0.5 }
            }
            RowLayout {
                anchors.fill: parent
                anchors.leftMargin: 24
                anchors.rightMargin: 9
                spacing: 14
                Sym { text: "search"; size: 26; color: theme.primary }
                TextInput {
                    id: campo
                    objectName: "search"
                    Layout.fillWidth: true
                    font.family: theme.font
                    font.pixelSize: 18
                    color: theme.fg
                    clip: true
                    selectionColor: theme.primary
                    onTextEdited: campoTimer.restart()
                    Keys.onReturnPressed: { campoTimer.stop(); pg.ir(); }
                    // ejemplo que va cambiando
                    T {
                        id: ejemplo
                        anchors.verticalCenter: parent.verticalCenter
                        visible: !campo.text
                        text: tr.t("Prueba: «") + pg.ejemplos[pg.ej] + "»"
                        font.pixelSize: 18
                        color: theme.muted
                        onTextChanged: ejIn.restart()
                        transform: Translate { id: ejY }
                        ParallelAnimation {
                            id: ejIn
                            NumberAnimation { target: ejemplo; property: "opacity"; from: 0; to: 1; duration: 500 }
                            NumberAnimation { target: ejY; property: "y"; from: 12; to: 0; duration: 600; easing.type: Easing.OutQuint }
                        }
                    }
                }
                Rectangle {
                    implicitWidth: 46; implicitHeight: 46; radius: 23
                    scale: irArea.pressed ? 0.9 : irArea.containsMouse ? 1.08 : 1
                    Behavior on scale { NumberAnimation { duration: 300; easing.type: Easing.OutBack } }
                    gradient: Gradient {
                        orientation: Gradient.Horizontal
                        GradientStop { position: 0; color: theme.cyan }
                        GradientStop { position: 0.5; color: theme.indigo }
                        GradientStop { position: 1; color: theme.violet }
                    }
                    Sym { anchors.centerIn: parent; text: "arrow_forward"; size: 22; color: "white" }
                    MouseArea { id: irArea; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: pg.ir(campo.text || pg.ejemplos[pg.ej]) }
                }
            }
            Timer { id: campoTimer; interval: 700; onTriggered: pg.ir() }
        }
        // sugerencias
        Flow {
            Layout.alignment: Qt.AlignHCenter
            Layout.topMargin: 16
            Layout.preferredWidth: Math.min(col.width, sugRow.implicitWidth)
            Row {
                id: sugRow
                spacing: 8
                Repeater {
                    model: [{ i: "auto_awesome", t: tr.t("algo como Photoshop") }, { i: "movie", t: tr.t("editar videos para TikTok") },
                            { i: "school", t: tr.t("trabajos del colegio") }, { i: "forum", t: tr.t("hablar con amigos") }]
                    Rectangle {
                        id: sug
                        required property var modelData
                        required property int index
                        implicitWidth: sugIn.implicitWidth + 28; implicitHeight: 34; radius: 17
                        color: sugArea.containsMouse ? theme.alpha(theme.indigo, 0.18) : theme.alpha(theme.fg, 0.03)
                        border.width: 1; border.color: sugArea.containsMouse ? theme.alpha(theme.indigo, 0.6) : theme.alpha(theme.fg, 0.1)
                        y: sugArea.containsMouse ? -3 : 0
                        Behavior on y { NumberAnimation { duration: 300; easing.type: Easing.OutBack } }
                        Behavior on color { ColorAnimation { duration: 200 } }
                        opacity: 0
                        Component.onCompleted: sugAnim.start()
                        SequentialAnimation { id: sugAnim; PauseAnimation { duration: 350 + sug.index * 70 } NumberAnimation { target: sug; property: "opacity"; to: 1; duration: 400 } }
                        Row {
                            id: sugIn
                            anchors.centerIn: parent; spacing: 6
                            Sym { text: sug.modelData.i; size: 16; color: theme.muted; anchors.verticalCenter: parent.verticalCenter }
                            T { text: sug.modelData.t; font.pixelSize: 13; color: sugArea.containsMouse ? theme.fg : theme.muted; anchors.verticalCenter: parent.verticalCenter }
                        }
                        MouseArea { id: sugArea; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: pg.ir(sug.modelData.t) }
                    }
                }
            }
        }

        // ------------------------------------------------------------ mosaico de categorías
        GridLayout {
            Layout.fillWidth: true
            Layout.topMargin: 40
            Layout.preferredHeight: 380
            columns: 4
            rowSpacing: 14; columnSpacing: 14
            BentoTile {
                Layout.rowSpan: 2
                big: true; order: 0
                label: tr.t("COLECCIÓN")
                title: tr.t("Para crear"); sub: tr.t("Dibujo, fotos, 3D y video. Lo que usan los profesionales, gratis.")
                a: "#3a2a9e"; b: "#8a3fd6"
                icons: ["org.kde.krita", "org.blender.Blender", "org.kde.kdenlive"]
                onClicked: window.buscarIntent("crear", tr.t("para crear"))
            }
            BentoTile { order: 1; title: tr.t("Jugar"); sub: tr.t("Steam, Epic y GOG"); a: "#ff8a5b"; b: "#e0407b"
                icons: ["steam", "heroic", "com.usebottles.bottles"]; onClicked: window.go("juegos") }
            BentoTile { order: 2; title: tr.t("Estudiar"); sub: tr.t("Documentos y apuntes"); a: "#1f9e6e"; b: "#0e5d6b"
                icons: ["libreoffice-main", "onlyoffice-desktopeditors", "obsidian"]; onClicked: window.buscarIntent("oficina", tr.t("trabajos del colegio")) }
            BentoTile { order: 3; title: tr.t("Conversar"); sub: tr.t("Chat, voz y llamadas"); a: "#5865F2"; b: "#3b2a9e"
                icons: ["com.discordapp.Discord", "org.telegram.desktop", "signal-desktop"]; onClicked: window.buscarIntent("chat", tr.t("hablar con amigos")) }
            BentoTile { order: 4; title: tr.t("Apps de Windows"); sub: tr.t("Abre .exe con un doble clic"); a: "#2a2935"; b: "#191820"
                icons: ["com.usebottles.bottles"]; onClicked: window.buscarIntent("windows", tr.t("programas de Windows")) }
            BentoTile { order: 5; title: tr.t("Streamear"); sub: tr.t("Graba y transmite"); a: "#ea7600"; b: "#a33d00"
                icons: ["com.obsproject.Studio", "audacity"]; onClicked: window.buscarIntent("stream", tr.t("grabar o transmitir")) }
            BentoTile { order: 6; title: tr.t("Música y video"); sub: tr.t("Escucha y mira"); a: "#1DB954"; b: "#0a6b31"
                icons: ["spotify-client", "org.videolan.VLC"]; onClicked: window.buscarIntent("musica", tr.t("música y video")) }
        }

        // carga inicial: esqueletos con la forma del contenido real
        ColumnLayout {
            visible: pg.loading && !pg.hasContent
            Layout.fillWidth: true
            Layout.topMargin: 32
            spacing: 24
            Repeater {
                model: 2
                ColumnLayout {
                    Layout.fillWidth: true
                    spacing: 12
                    Skeleton { Layout.preferredWidth: 210; Layout.preferredHeight: 26; radius: 8 }
                    RowLayout {
                        Layout.fillWidth: true
                        spacing: 14
                        Repeater {
                            model: 4
                            Skeleton { Layout.fillWidth: true; Layout.preferredHeight: 128; radius: theme.radiusLarge }
                        }
                    }
                }
            }
        }

        // sin conexión: estado vacío útil y botón de reintentar
        Rectangle {
            visible: pg.failed
            Layout.fillWidth: true
            Layout.topMargin: 32
            Layout.preferredHeight: 280
            radius: theme.radiusLarge
            color: theme.card
            border.width: 1
            border.color: theme.alpha(theme.fg, 0.08)
            ColumnLayout {
                anchors.centerIn: parent
                width: Math.min(parent.width - 60, 520)
                spacing: 12
                Sym { Layout.alignment: Qt.AlignHCenter; text: "cloud_off"; size: 56; fill: 1; color: theme.primary }
                T { Layout.fillWidth: true; horizontalAlignment: Text.AlignHCenter; text: tr.t("No pudimos cargar la tienda"); font.pixelSize: 22; font.weight: Font.ExtraBold }
                T { Layout.fillWidth: true; horizontalAlignment: Text.AlignHCenter; wrapMode: Text.WordWrap; color: theme.muted; font.pixelSize: 14
                    text: tr.t("Revisa tu conexión a internet y vuelve a intentarlo. Mientras tanto puedes usar la búsqueda.") }
                Btn {
                    Layout.alignment: Qt.AlignHCenter
                    Layout.topMargin: 6
                    icon: "refresh"; text: tr.t("Reintentar")
                    onClicked: store.loadHome()
                }
            }
        }

        ColumnLayout {
            Layout.fillWidth: true
            Layout.topMargin: 40
            spacing: 30
            Shelf { title: tr.t("Lo más popular"); icon: "local_fire_department"; apps: pg.h.popular || [] }
            Shelf { title: tr.t("Juegos"); icon: "sports_esports"; apps: pg.h.games || [] }
            Shelf { title: tr.t("Para crear"); icon: "movie"; apps: pg.h.create || [] }
            Shelf { title: tr.t("Oficina y estudio"); icon: "description"; apps: pg.h.office || [] }
            Shelf { title: tr.t("En tendencia"); icon: "trending_up"; apps: pg.h.trending || [] }
        }
    }

    function ir(t) {
        const texto = t !== undefined ? t : campo.text;
        if (texto.trim().length < 2) return;
        window.buscar(texto);
        search.forceActiveFocus();
        search.cursorPosition = search.text.length;
    }
}
