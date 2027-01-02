import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

// Fotón: biblioteca de juegos de Quantum Linux.
ApplicationWindow {
    id: window
    width: 1320
    height: 840
    minimumWidth: 980
    minimumHeight: 640
    visible: true
    title: tr.t("Fotón")
    color: theme.bg

    Theme { id: theme }

    property string tab: startTab || ((foton.games || []).length ? "library" : "store")
    readonly property bool compact: width < 1700          // botones de arriba solo con ícono
    property string filter: "all"
    property string selKey: ""                            // juego elegido en el escenario de la biblioteca
    function launch(g) { if (g) launcher.go(g); }
    readonly property string query: search.text.toLowerCase()
    readonly property var sources: [
        { id: "all", text: tr.t("Todos") }, { id: "fav", text: tr.t("Favoritos") }, { id: "steam", text: tr.t("Steam") }, { id: "foton", text: tr.t("Tienda Fotón") },
        { id: "windows", text: tr.t("Windows") }, { id: "epic", text: tr.t("Epic") }, { id: "gog", text: "GOG" },
        { id: "amazon", text: tr.t("Amazon") }, { id: "local", text: tr.t("Otros") },
    ]
    readonly property var all: foton.games || []
    readonly property var prefs: foton.prefs || ({ view: "grid", size: "m", sort: "recent", minimal: false, showHidden: false })
    readonly property int hiddenCount: all.filter(g => g.hidden).length
    readonly property var shown: {
        const list = all.filter(g => (filter === "all" || (filter === "fav" ? g.fav : g.source === filter))
            && (prefs.showHidden || !g.hidden)
            && (!search.text || g.name.toLowerCase().indexOf(search.text.toLowerCase()) >= 0));
        // orden: recientes (como viene), por nombre, o favoritos primero
        if (prefs.sort === "name") list.sort((a, b) => a.name.localeCompare(b.name));
        else if (prefs.sort === "fav") list.sort((a, b) => (b.fav - a.fav) || (b.lastPlayed - a.lastPlayed));
        return list;
    }
    readonly property var featured: all.find(g => !g.hidden) || null
    function srcName(s) {
        if (s === "fav") return tr.t("Favoritos"); return { steam: "Steam", epic: "Epic", gog: "GOG", amazon: "Amazon", local: tr.t("Instalado"), windows: "Windows", foton: "Fotón" }[s] || s; }
    function specName(s) { return { bajo: tr.t("Corre en PCs modestas"), medio: tr.t("Pide una PC intermedia"), alto: tr.t("Pide una PC potente") }[s] || ""; }
    function img(u) { return u ? (u.indexOf("http") === 0 ? theme.web(u) : u) : ""; }
    function ago(ts) {
        if (!ts) return "";
        const d = Math.floor((Date.now() / 1000 - ts) / 86400);
        return d <= 0 ? tr.t("Jugaste hoy") : d === 1 ? tr.t("Jugaste ayer") : d < 30 ? tr.t("Jugaste hace ") + d + tr.t(" días") : tr.t("Hace tiempo que no juegas");
    }

    Flickable {
        id: page
        anchors.fill: parent
        contentHeight: col.implicitHeight + 40
        clip: true
        boundsBehavior: Flickable.StopAtBounds
        ScrollBar.vertical: ScrollBar {}

        Stage {
            id: stage
            x: 28; y: 22
            width: page.width - 56
            visible: window.tab === "library" && window.all.length > 0 && !window.prefs.minimal
        }

        ColumnLayout {
            id: col
            x: 28; y: 22
            width: page.width - 56
            spacing: 24

            // ------------------------------------------------ cabecera
            RowLayout {
                Layout.fillWidth: true
                spacing: 12
                // La marca va solo con su símbolo: el nombre ya está en la barra de título.
                Rectangle {
                    implicitWidth: 44; implicitHeight: 44; radius: 14
                    gradient: Gradient {
                        orientation: Gradient.Horizontal
                        GradientStop { position: 0; color: theme.cyan }
                        GradientStop { position: 0.5; color: theme.indigo }
                        GradientStop { position: 1; color: theme.violet }
                    }
                    Mark { anchors.centerIn: parent; implicitWidth: 30; implicitHeight: 30; color: "white" }
                }
                Item { Layout.preferredWidth: 8 }
                // pestañas: una píldora blanca se desliza a la elegida
                Rectangle {
                    implicitWidth: tabsRow.implicitWidth + 8; implicitHeight: 48; radius: theme.radiusLarge
                    color: stage.visible ? Qt.rgba(1, 1, 1, 0.08) : theme.card
                    border.width: 1; border.color: Qt.rgba(1, 1, 1, 0.06)
                    Rectangle {
                        id: tabInd
                        y: 4; height: 40; radius: 20
                        color: "white"
                        Behavior on x { NumberAnimation { duration: 480; easing.type: Easing.OutBack } }
                        Behavior on width { NumberAnimation { duration: 480; easing.type: Easing.OutBack } }
                    }
                    Row {
                        id: tabsRow
                        anchors.centerIn: parent
                        spacing: 4
                        Repeater {
                            model: [{ id: "library", t: tr.t("Biblioteca"), i: "grid_view" }, { id: "store", t: tr.t("Tienda"), i: "storefront" }]
                            Item {
                                id: tabBtn
                                required property var modelData
                                readonly property bool on: window.tab === modelData.id
                                width: tabTxt.implicitWidth + 64; height: 40; radius: 20
                                onOnChanged: if (on) { tabInd.x = x + tabsRow.x; tabInd.width = width; }
                                Component.onCompleted: if (on) { tabInd.x = Qt.binding(() => tabBtn.x + tabsRow.x); tabInd.width = width; }
                                activeFocusOnTab: true
                                Accessible.role: Accessible.Button; Accessible.name: tabBtn.modelData.t + (tabBtn.on ? tr.t(", pestaña activa") : "")
                                Accessible.onPressAction: { window.tab = tabBtn.modelData.id; page.contentY = 0; }
                                Keys.onReturnPressed: { window.tab = tabBtn.modelData.id; page.contentY = 0; }
                                Keys.onSpacePressed: { window.tab = tabBtn.modelData.id; page.contentY = 0; }
                                Rectangle { anchors.fill: parent; radius: parent.radius; color: "transparent"; border.width: tabBtn.activeFocus ? 2 : 0; border.color: theme.primary; z: 5; visible: tabBtn.activeFocus }
                                Row {
                                    anchors.centerIn: parent; spacing: 8
                                    Sym { text: tabBtn.modelData.i; size: 20; fill: tabBtn.on ? 1 : 0; color: tabBtn.on ? "#14121c" : (stage.visible ? "white" : theme.fg); anchors.verticalCenter: parent.verticalCenter
                                          Behavior on color { ColorAnimation { duration: 200 } } }
                                    T { id: tabTxt; text: tabBtn.modelData.t; font.weight: Font.Bold; color: tabBtn.on ? "#14121c" : (stage.visible ? "white" : theme.fg); anchors.verticalCenter: parent.verticalCenter
                                        Behavior on color { ColorAnimation { duration: 200 } } }
                                }
                                MouseArea { id: tabArea; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: { window.tab = tabBtn.modelData.id; page.contentY = 0; } }
                            }
                        }
                    }
                }
                Item { Layout.preferredWidth: 6 }
                Rectangle {
                    Layout.fillWidth: true
                    Layout.minimumWidth: 200
                    Layout.maximumWidth: 460
                    implicitHeight: 48; radius: theme.radiusLarge
                    color: stage.visible ? Qt.rgba(1, 1, 1, 0.08) : theme.card
                    border.width: search.activeFocus ? 2 : 1
                    border.color: search.activeFocus ? theme.primary : theme.alpha(theme.fg, 0.06)
                    RowLayout {
                        anchors.fill: parent; anchors.leftMargin: 18; anchors.rightMargin: 16; spacing: 10
                        Sym { text: "search"; color: theme.muted }
                        TextInput {
                            id: search
                            Layout.fillWidth: true
                            Accessible.name: window.tab === "store" ? tr.t("Buscar en la tienda") : tr.t("Buscar en tus juegos")
                            font.family: theme.font; font.pixelSize: 15; color: theme.fg; clip: true
                            selectionColor: theme.primary
                            T { anchors.verticalCenter: parent.verticalCenter; visible: !search.text; text: window.tab === "store" ? tr.t("Buscar en la tienda…") : tr.t("Buscar en tus juegos…"); color: theme.muted; font.pixelSize: 15 }
                        }
                    }
                }
                Item { Layout.fillWidth: true; Layout.maximumWidth: 200 }
                // herramientas
                ToolPill {
                    icon: "add"; text: "Agregar juego"
                    onClicked: addGame.open()
                }
                ToolPill {
                    icon: "gamepad"; text: tr.t("Controles")
                    on: (foton.pads || []).length > 0
                    onClicked: controls.open()
                }
                ToolPill {
                    visible: !stage.visible
                    icon: "sports_esports"; text: "Modo juego"
                    on: foton.tools.gamemode
                    onClicked: foton.setGamemode(!on)
                }
                ToolPill {
                    visible: !stage.visible
                    icon: "speed"; text: "Mostrar FPS"
                    on: foton.tools.fps
                    onClicked: foton.setFps(!on)
                }
                ToolPill {
                    // Roblox (Sober) con las fast flags permitidas al mínimo: más FPS en PCs modestos
                    visible: (foton.games || []).some(g => g.roblox && g.installed)
                    icon: "bolt"; text: tr.t("Roblox: gráficos papa")
                    on: foton.tools.potato
                    onClicked: foton.setPotato(!on)
                }
                ToolPill {
                    visible: foton.tools.steam
                    icon: foton.tools.ge.busy ? "downloading" : "rocket_launch"
                    text: foton.tools.ge.busy ? tr.t("Proton-GE ") + Math.round(foton.tools.ge.progress * 100) + "%"
                        : foton.tools.ge.installed ? foton.tools.ge.installed : tr.t("Instalar Proton-GE")
                    on: !!foton.tools.ge.installed
                    onClicked: foton.installGe()
                }
            }

            Library { visible: window.tab === "library"; Layout.fillWidth: true }
            Store { visible: window.tab === "store"; Layout.fillWidth: true }
        }
    }

    GameDetail { id: detail; anchors.fill: parent }
    EditGame { id: editGame; anchors.fill: parent }
    Component.onCompleted: {
        if (startOpen.indexOf("detail:") === 0) detail.show({ id: startOpen.slice(7) });
        else if (startOpen === "add") addGame.open();
        else if (startOpen === "controls") controls.open();
        else if (startOpen.indexOf("sel:") === 0) selTimer.start();
        else if (startOpen === "launch") launchTimer.start();
        else if (startOpen.indexOf("edit:") === 0) editTimer.start();
        if (startScroll) scrollTimer.start();
    }
    Timer { id: selTimer; interval: 1200; onTriggered: window.selKey = stage.recent[+startOpen.slice(4)].key }
    Timer { id: launchTimer; interval: 1500; onTriggered: window.launch(stage.g) }
    Timer { id: scrollTimer; interval: 1500; onTriggered: page.contentY = startScroll }
    Timer { id: editTimer; interval: 900; onTriggered: editGame.show(window.all.find(g => g.key === startOpen.slice(5)) || window.all[0]) }
    AddGame { id: addGame; anchors.fill: parent }
    Launch { id: launcher }

    // teclado en la biblioteca: ← → cambian de juego, Enter juega
    readonly property bool libraryKeys: tab === "library" && stage.visible && !search.activeFocus
        && !detail.shown && !editGame.shown && !addGame.shown && !controls.shown && !launcher.visible
    Shortcut { sequences: ["Right"]; enabled: window.libraryKeys; onActivated: stage.step(1) }
    Shortcut { sequences: ["Left"]; enabled: window.libraryKeys; onActivated: stage.step(-1) }
    Shortcut { sequences: ["Return", "Enter"]; enabled: window.libraryKeys; onActivated: window.launch(stage.g) }
    Controls { id: controls; anchors.fill: parent }

    // aviso flotante
    Rectangle {
        id: toast
        property string msg: ""
        property bool shown: false
        anchors.horizontalCenter: parent.horizontalCenter
        anchors.bottom: parent.bottom
        anchors.bottomMargin: shown ? 28 : -70
        width: Math.min(parent.width - 60, toastText.implicitWidth + 56)
        height: 52; radius: 26
        color: theme.highest
        Behavior on anchors.bottomMargin { NumberAnimation { duration: 260; easing.type: Easing.OutCubic } }
        RowLayout {
            anchors.centerIn: parent
            spacing: 10
            Sym { text: "rocket_launch"; fill: 1; color: theme.primary }
            T { id: toastText; text: toast.msg; font.weight: Font.DemiBold; Layout.maximumWidth: window.width - 140 }
        }
        Timer { id: toastTimer; interval: 4000; onTriggered: toast.shown = false }
        Connections { target: foton; function onToast(m) { toast.msg = m; toast.shown = true; toastTimer.restart(); } }
    }
}
