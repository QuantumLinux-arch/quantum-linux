import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import QtQuick.Window
import QtQuick.Shapes
import QtQuick.Effects
import "intents.js" as Intents

ApplicationWindow {
    id: window
    width: 1280
    height: 820
    minimumWidth: 980
    minimumHeight: 640
    visible: true
    title: tr.t("Quantum Store")
    color: theme.bg
    onClosing: store.quitWhenIdle()

    property string page: startPage
    property string prevPage: "inicio"
    property var intent: null              // lo que entendimos de la búsqueda («algo como Photoshop»)
    property string query: ""
    function go(p) { if (p !== page) { prevPage = page; page = p; } }
    function openApp(key) { store.openDetails(key); go("detalle"); }
    // busca un texto: si es una intención conocida, busca con las palabras correctas y recomienda apps
    function buscar(texto) {
        texto = (texto || "").trim();
        if (texto.length < 2) return;
        intent = Intents.buscar(texto);
        query = texto;
        store.search(intent ? intent.q : texto);
        if (search.text !== texto) search.text = texto;
        go("buscar");
    }
    function buscarIntent(id, frase) {
        intent = Intents.porId(id);
        query = frase;
        search.text = frase;
        store.search(intent.q);
        go("buscar");
    }

    Theme { id: theme }

    readonly property var nav: [
        { id: "inicio", icon: "explore", text: tr.t("Explorar") },
        { id: "juegos", icon: "sports_esports", text: tr.t("Juegos") },
        { id: "instaladas", icon: "apps", text: tr.t("Tus apps") },
    ]

    // ------------------------------------------------------- aura de colores que gira detrás de todo
    Item {
        id: aura
        anchors.horizontalCenter: parent.horizontalCenter
        y: -300
        width: 1100; height: 640
        opacity: window.page === "inicio" ? 0.55 : 0.22
        Behavior on opacity { NumberAnimation { duration: 600 } }
        Shape {
            id: auraShape
            anchors.fill: parent
            visible: false
            ShapePath {
                strokeColor: "transparent"
                fillGradient: ConicalGradient {
                    centerX: 550; centerY: 320
                    angle: auraGiro.a
                    GradientStop { position: 0; color: "#4FD8FF" }
                    GradientStop { position: 0.3; color: "#6A5CFF" }
                    GradientStop { position: 0.6; color: "#B14DFF" }
                    GradientStop { position: 0.8; color: "#FF8A5B" }
                    GradientStop { position: 1; color: "#4FD8FF" }
                }
                PathAngleArc { centerX: 550; centerY: 320; radiusX: 540; radiusY: 310; startAngle: 0; sweepAngle: 360 }
            }
        }
        // gira al abrir y un poco en cada cambio de página; quieta no se vuelve a desenfocar (antes giraba sin parar y la
        // ventana se redibujaba 60 veces por segundo con un desenfoque enorme: todo se sentía pesado)
        QtObject { id: auraGiro; property real a: -80
            Component.onCompleted: a = 0
            Behavior on a { NumberAnimation { duration: 2600; easing.type: Easing.OutCubic } } }
        Connections { target: window; function onPageChanged() { auraGiro.a += 50 } }
        MultiEffect {
            anchors.fill: parent
            source: auraShape
            blurEnabled: true; blur: 1; blurMax: 64
            opacity: 0.6
        }
    }

    ColumnLayout {
        anchors.fill: parent
        spacing: 0

        // ------------------------------------------------------- barra superior
        Item {
            Layout.fillWidth: true
            Layout.preferredHeight: 76

            RowLayout {
                anchors.left: parent.left; anchors.leftMargin: 26
                anchors.verticalCenter: parent.verticalCenter
                spacing: 10
                Image {
                    source: "../assets/store.svg"
                    sourceSize: Qt.size(72, 72)
                    Layout.preferredWidth: 34; Layout.preferredHeight: 34
                }
                T { text: tr.t("Quantum Store"); font.pixelSize: 17; font.weight: Font.ExtraBold }
                Rectangle {
                    visible: (store?.dryrun ?? false) && !demoMode
                    implicitWidth: simTxt.implicitWidth + 16; implicitHeight: 22; radius: 11
                    color: theme.alpha(theme.tertiary, 0.15)
                    T { id: simTxt; anchors.centerIn: parent; text: tr.t("Modo simulación"); font.pixelSize: 11; font.weight: Font.Bold; color: theme.tertiary }
                }
            }

            // pestañas al centro, con una píldora que se desliza
            Rectangle {
                id: tabs
                anchors.centerIn: parent
                width: tabsRow.implicitWidth + 8; height: 44; radius: 22
                color: theme.alpha(theme.fg, 0.05)
                border.width: 1; border.color: theme.alpha(theme.fg, 0.07)
                readonly property string actual: window.page === "detalle" || window.page === "buscar" ? window.prevPage : window.page
                Rectangle {
                    id: tabInd
                    y: 4; height: 36; radius: 18
                    color: theme.alpha(theme.fg, 0.12)
                    Behavior on x { NumberAnimation { duration: 480; easing.type: Easing.OutBack } }
                    Behavior on width { NumberAnimation { duration: 480; easing.type: Easing.OutBack } }
                }
                Row {
                    id: tabsRow
                    anchors.centerIn: parent
                    spacing: 2
                    Repeater {
                        model: window.nav
                        Item {
                            id: navItem
                            required property var modelData
                            objectName: "nav-" + modelData.id
                            readonly property bool on: tabs.actual === modelData.id
                            width: navRow.implicitWidth + 32; height: 36
                            activeFocusOnTab: true
                            Accessible.role: Accessible.Button
                            Accessible.name: navItem.modelData.text + (navItem.on ? tr.t(", sección activa") : "")
                            Accessible.onPressAction: { window.go(navItem.modelData.id); search.text = ""; }
                            Keys.onReturnPressed: { window.go(navItem.modelData.id); search.text = ""; }
                            Keys.onSpacePressed: { window.go(navItem.modelData.id); search.text = ""; }
                            Rectangle { anchors.fill: parent; radius: 18; color: "transparent"; border.width: navItem.activeFocus ? 2 : 0; border.color: theme.primary; visible: navItem.activeFocus }
                            function marcar() { tabInd.x = x + tabsRow.x; tabInd.width = width; }
                            onOnChanged: if (on) marcar()
                            onXChanged: if (on) marcar()
                            Component.onCompleted: if (on) marcar()
                            Row {
                                id: navRow
                                anchors.centerIn: parent; spacing: 8
                                Sym { text: navItem.modelData.icon; size: 19; fill: navItem.on ? 1 : 0; anchors.verticalCenter: parent.verticalCenter
                                      color: navItem.on ? theme.fg : theme.muted }
                                T { text: navItem.modelData.text; font.pixelSize: 14; font.weight: Font.DemiBold; anchors.verticalCenter: parent.verticalCenter
                                    color: navItem.on ? theme.fg : theme.muted }
                            }
                            MouseArea { anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor
                                onClicked: { window.go(navItem.modelData.id); search.text = ""; } }
                        }
                    }
                }
            }

            // a la derecha: volver y buscador compacto (en Explorar el buscador grande está en la página)
            RowLayout {
                anchors.right: parent.right; anchors.rightMargin: 22
                anchors.verticalCenter: parent.verticalCenter
                spacing: 10
                Rectangle {
                    visible: window.page === "detalle" || window.page === "buscar"
                    implicitWidth: 42; implicitHeight: 42; radius: 21
                    color: backArea.containsMouse ? theme.high : theme.alpha(theme.fg, 0.05)
                    Sym { anchors.centerIn: parent; text: "arrow_back"; size: 20 }
                    activeFocusOnTab: true
                    Accessible.role: Accessible.Button; Accessible.name: tr.t("Volver")
                    Keys.onReturnPressed: { window.page = window.prevPage === "detalle" || window.prevPage === "buscar" ? "inicio" : window.prevPage; search.text = ""; }
                    MouseArea { id: backArea; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor
                        onClicked: { window.page = window.prevPage === "detalle" || window.prevPage === "buscar" ? "inicio" : window.prevPage; search.text = ""; } }
                }
                Rectangle {
                    id: caja
                    visible: window.page !== "inicio"
                    implicitWidth: search.activeFocus || search.text ? 340 : 250
                    implicitHeight: 42
                    radius: 21
                    color: theme.alpha(theme.fg, 0.05)
                    border.width: search.activeFocus ? 2 : 1
                    border.color: search.activeFocus ? theme.primary : theme.alpha(theme.fg, 0.07)
                    Behavior on implicitWidth { NumberAnimation { duration: 420; easing.type: Easing.OutBack } }
                    RowLayout {
                        anchors.fill: parent
                        anchors.leftMargin: 14
                        anchors.rightMargin: 12
                        spacing: 8
                        Sym { text: "search"; size: 19; color: theme.muted }
                        TextInput {
                            id: search
                            objectName: "search"
                            Layout.fillWidth: true
                            font.family: theme.font
                            font.pixelSize: 14
                            color: theme.fg
                            clip: true
                            selectionColor: theme.primary
                            onTextEdited: searchTimer.restart()
                            Keys.onReturnPressed: { searchTimer.stop(); window.buscar(text); }
                            T {
                                anchors.verticalCenter: parent.verticalCenter
                                visible: !search.text
                                text: tr.t("Buscar apps")
                                font.pixelSize: 14
                                color: theme.muted
                            }
                        }
                        Sym { visible: search.text !== ""; text: "close"; size: 18; color: theme.muted
                            MouseArea { anchors.fill: parent; cursorShape: Qt.PointingHandCursor; onClicked: { search.text = ""; window.page = window.prevPage === "buscar" ? "inicio" : window.prevPage; } } }
                    }
                    Timer {
                        id: searchTimer
                        interval: 500
                        onTriggered: window.buscar(search.text)
                    }
                }
            }
        }

        StackLayout {
            Layout.fillWidth: true
            Layout.fillHeight: true
            currentIndex: ["inicio", "juegos", "instaladas", "buscar", "detalle"].indexOf(window.page)
            HomePage {}
            GamesPage {}
            InstalledPage {}
            SearchPage {}
            DetailsPage {}
        }
    }

    // ------------------------------------------------------- isla de descargas
    // Una píldora negra abajo al centro: crece cuando algo empieza o termina, y se achica mientras avanza.
    Rectangle {
        id: isla
        readonly property var jobs: store?.jobs ?? []
        readonly property var actual: jobs.find(j => j.state === "running") || jobs[jobs.length - 1] || null
        property var job: null              // el último trabajo (se queda mientras la isla se esconde)
        onActualChanged: if (actual) job = actual
        readonly property bool shown: !!actual
        property bool grande: false
        property string ultimo: ""
        readonly property real p: job ? job.progress : 0
        anchors.horizontalCenter: parent.horizontalCenter
        anchors.bottom: parent.bottom
        anchors.bottomMargin: shown ? 18 : -80
        Behavior on anchors.bottomMargin { NumberAnimation { duration: 600; easing.type: Easing.OutBack } }
        height: grande ? 62 : 46
        width: islaRow.implicitWidth + (grande ? 34 : 22)
        radius: height / 2
        color: "#000000"
        border.width: 1; border.color: Qt.rgba(1, 1, 1, 0.08)
        clip: true
        z: 40
        Behavior on height { NumberAnimation { duration: 500; easing.type: Easing.OutBack } }
        onJobChanged: {
            const sig = job ? job.key + ":" + job.state : "";
            if (sig !== ultimo) { ultimo = sig; grande = true; achica.restart(); }
        }
        Timer { id: achica; interval: 2600; onTriggered: isla.grande = false }
        MouseArea { anchors.fill: parent; cursorShape: Qt.PointingHandCursor; onClicked: if (isla.job) window.openApp(isla.job.key) }
        RowLayout {
            id: islaRow
            anchors.centerIn: parent
            spacing: 10
            // anillo de avance
            Item {
                implicitWidth: 28; implicitHeight: 28
                Shape {
                    anchors.fill: parent
                    preferredRendererType: Shape.CurveRenderer
                    ShapePath { strokeColor: Qt.rgba(1, 1, 1, 0.14); strokeWidth: 3; fillColor: "transparent"
                        PathAngleArc { centerX: 14; centerY: 14; radiusX: 11; radiusY: 11; startAngle: 0; sweepAngle: 360 } }
                    ShapePath { strokeColor: isla.job && isla.job.state === "error" ? theme.error : "#7d70ff"; strokeWidth: 3; fillColor: "transparent"; capStyle: ShapePath.RoundCap
                        PathAngleArc { centerX: 14; centerY: 14; radiusX: 11; radiusY: 11; startAngle: isla.p < 0 ? giro.a : -90
                                       sweepAngle: isla.job && isla.job.state === "done" ? 360 : isla.p < 0 ? 90 : 360 * isla.p
                                       Behavior on sweepAngle { NumberAnimation { duration: 250 } } } }
                }
                Sym { anchors.centerIn: parent; visible: !!isla.job && isla.job.state !== "running"; size: 16; fill: 1
                      text: isla.job && isla.job.state === "error" ? "close" : "check"; color: isla.job && isla.job.state === "error" ? theme.error : "#5ce1b9" }
                QtObject { id: giro; property real a: 0; NumberAnimation on a { from: 0; to: 360; duration: 1100; loops: Animation.Infinite; running: isla.p < 0 } }
            }
            T {
                text: !isla.job ? "" : isla.job.state === "done" ? (isla.job.kind === "remove" ? tr.t("Se quitó ") : "") + isla.job.name + (isla.job.kind === "remove" ? "" : tr.t(" está lista"))
                    : isla.job.state === "error" ? tr.t("No se pudo: ") + isla.job.name
                    : (isla.job.kind === "remove" ? tr.t("Quitando ") : tr.t("Instalando ")) + isla.job.name
                color: "white"; font.pixelSize: 13; font.weight: Font.DemiBold
            }
            T {
                visible: isla.grande && !!isla.job
                text: !isla.job ? "" : isla.job.state === "running" ? (isla.p >= 0 ? Math.round(isla.p * 100) + " %" : tr.t("preparando…"))
                    : isla.job.state === "done" && isla.job.kind !== "remove" ? tr.t("Ábrela desde Inicio") : ""
                color: Qt.rgba(1, 1, 1, 0.5); font.pixelSize: 12
            }
        }
        Rectangle {      // barra fina de avance en el borde inferior
            anchors.left: parent.left; anchors.leftMargin: isla.height / 2
            anchors.bottom: parent.bottom; anchors.bottomMargin: 3
            height: 2; radius: 1
            width: isla.p > 0 && isla.job && isla.job.state === "running" ? (parent.width - isla.height) * isla.p : 0
            gradient: Gradient {
                orientation: Gradient.Horizontal
                GradientStop { position: 0; color: theme.cyan }
                GradientStop { position: 1; color: theme.violet }
            }
        }
    }

    // aviso flotante (sube más si la isla está abajo)
    Rectangle {
        id: toast
        property string msg: ""
        anchors.horizontalCenter: parent.horizontalCenter
        anchors.bottom: parent.bottom
        anchors.bottomMargin: shown ? (isla.shown ? 84 : 28) : -60
        property bool shown: false
        width: toastText.implicitWidth + 48
        height: 48
        radius: 24
        color: theme.highest
        z: 41
        Behavior on anchors.bottomMargin { NumberAnimation { duration: 260; easing.type: Easing.OutCubic } }
        T { id: toastText; anchors.centerIn: parent; text: toast.msg; font.weight: Font.DemiBold }
        Timer { id: toastTimer; interval: 3200; onTriggered: toast.shown = false }
        Connections {
            target: store
            function onToast(m) { toast.msg = m; toast.shown = true; toastTimer.restart(); }
        }
    }

    // demostración guiada para los videos (QUANTUM_STORE_DEMO=1)
    Loader { anchors.fill: parent; active: demoMode; source: "Demo.qml"; z: 100 }
}
