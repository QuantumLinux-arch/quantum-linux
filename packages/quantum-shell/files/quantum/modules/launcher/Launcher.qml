pragma ComponentBehavior: Bound

import QtQuick
import QtQuick.Layouts
import QtQuick.Effects
import Quickshell
import Quickshell.Wayland
import qs.services
import qs.components

// Menú de apps (Super) y historial del portapapeles (Super + V).
// Seis estilos (Personalizar → Barra de tareas → Menú de apps):
//   quantum   tarjeta sobre la barra, al centro (como Windows 11)
//   windows   desde la esquina, como Windows 10: lista A-Z, fijadas en cuadros y el buscador abajo
//   full      pantalla completa con las apps en grande (como el Launchpad)
//   spotlight solo una barra de búsqueda al centro, con resultados en lista
//   side      panel alto desde el borde izquierdo
//   top       baja desde arriba como una cortina
// El portapapeles siempre usa el estilo quantum.
PanelWindow {
    id: win

    readonly property bool clipMode: Shell.clipboardMode
    readonly property string style: clipMode ? "quantum" : (Settings.layout.launcher || "quantum")
    readonly property bool listMode: clipMode || style === "windows" || style === "spotlight" || style === "side"
    readonly property bool dockTop: !Serp.on && Settings.dock.position === "top"
    readonly property int barSpace: Math.round(56 * Theme.dockScale) + 22     // alto de la barra + aire

    // con Serpantium, el menú de apps es SerpLauncher (aquí queda el portapapeles)
    readonly property bool open: Shell.launcherOpen && (!Serp.on || Shell.clipboardMode)
    visible: open || (openP > 0 && closeP < 1) || sparks.running
    screen: Wm.screen
    WlrLayershell.layer: WlrLayer.Overlay
    WlrLayershell.namespace: "quantum-launcher"
    WlrLayershell.keyboardFocus: open ? WlrKeyboardFocus.Exclusive : WlrKeyboardFocus.None
    exclusionMode: ExclusionMode.Ignore
    anchors { top: true; bottom: true; left: true; right: true }
    mask: open ? null : closedRegion
    color: Theme.alpha(Theme.scrim, style === "full" ? 0 : .18 * enter)

    readonly property string user: Quickshell.env("USER") ?? ""
    readonly property color accBase: Settings.appearance.dynamicColors ? Theme.primaryContainer : Settings.appearance.accent
    property color acc: Qt.hsla(accBase.hslHue, Math.max(.45, accBase.hslSaturation), .58, 1)
    // Modo claro u oscuro (Personalizar → Fondo y colores): en oscuro los tonos pastel se mezclan con un fondo casi negro
    readonly property bool dark: Theme.dark
    readonly property color base: dark ? "#14131D" : "white"
    readonly property color ink: dark ? "#ECEAF7" : "#18213A"
    readonly property color mut: dark ? "#A6A3BA" : "#66728A"
    readonly property bool animated: Theme.animMult !== 0
    Behavior on acc { enabled: win.animated; ColorAnimation { duration: 600 } }

    function clamp(x: real): real { return Math.max(0, Math.min(1, x)) }
    function lerp(a: real, b: real, k: real): real { return a + (b - a) * k }
    function eOut(x: real): real { return 1 - Math.pow(1 - clamp(x), 3) }
    function eIn(x: real): real { return Math.pow(clamp(x), 3) }
    function eIO(x: real): real { return x < .5 ? 4 * eIn(x) : 1 - 4 * eIn(1 - x) }
    function back(x: real): real {
        const d = clamp(x) - 1
        return 1 + 2.25 * d * d * d + 1.25 * d * d
    }
    function spring(x: real): real { return x <= 0 ? 0 : 1 - Math.exp(-6.5 * x) * Math.cos(10 * x) }
    function mix(a: color, b: color, k: real): color {
        return Qt.rgba(lerp(a.r, b.r, k), lerp(a.g, b.g, k), lerp(a.b, b.b, k), lerp(a.a, b.a, k))
    }
    function past(k: real): color { return mix(acc, base, k) }
    // superficies «blancas» del modo claro (buscador, menú, ícono elegido); en oscuro, un tono del acento sobre el fondo
    function card(a: real): color { return dark ? Theme.alpha(mix(acc, base, .78), Math.min(1, a + .05)) : Qt.rgba(1, 1, 1, a) }
    // bordes claros: en oscuro, apenas una línea
    function edge(a: real): color { return dark ? Qt.rgba(1, 1, 1, a * .13) : Qt.rgba(1, 1, 1, a) }

    property real openP: 0
    property real closeP: 1
    property real clock: 2
    readonly property real remaining: 1 - eIn(closeP)
    readonly property real enter: openP * remaining
    readonly property real itemFade: 1 - clamp(closeP * 2.6)
    property int openingNumber: 0
    property bool staggerResults: false
    property int favoriteIndex: 0
    property bool ready: false
    property string today: ""

    function entrance(delay: real): real {
        return animated ? eOut((clock - delay) / .42) : 1
    }

    function updateOpen(): void {
        if (!ready)
            return
        closeMenu()
        launchClose.stop()
        opening.stop()
        closing.stop()
        intro.stop()
        if (!open) {
            if (animated && openP > 0)
                closing.restart()
            else
                closeP = 1
            return
        }

        sparks.stop()
        const date = new Date().toLocaleDateString(Qt.locale("es_CL"), "dddd d 'de' MMMM")
        today = date.charAt(0).toUpperCase() + date.slice(1)
        search.clear()
        search.forceActiveFocus()
        if (clipMode)
            Clipboard.refresh()
        resetSelection()
        openingNumber++
        staggerResults = true
        closeP = 0
        openP = animated ? 0 : 1
        clock = animated ? 0 : 2
        if (animated) {
            opening.start()
            intro.start()
        }
    }

    onOpenChanged: updateOpen()
    onAnimatedChanged: {
        if (!ready || animated)
            return
        if (launchClose.running)
            Shell.launcherOpen = false
        opening.stop()
        closing.stop()
        intro.stop()
        sparks.stop()
        openP = open ? 1 : 0
        closeP = open ? 0 : 1
        clock = 2
    }
    Component.onCompleted: {
        ready = true
        syncResults()
        updateOpen()
    }

    NumberAnimation { id: opening; target: win; property: "openP"; to: 1; duration: 600 }
    NumberAnimation { id: closing; target: win; property: "closeP"; to: 1; duration: 260 }
    NumberAnimation { id: intro; target: win; property: "clock"; to: 2; duration: 2000 }
    Timer { id: launchClose; interval: 120; onTriggered: Shell.launcherOpen = false }
    Region { id: closedRegion }

    property string query: ""
    readonly property var results: clipMode
        ? Clipboard.entries.filter(e => Apps.normalize(e.text).includes(Apps.normalize(query)))
        : Apps.search(query)
    readonly property var pinnedApps: (Settings.dock.pinned ?? []).map(id => Apps.all.find(a => a.id === id)).filter(a => !!a)
    readonly property var spotlightApps: (pinnedApps.length ? pinnedApps : Apps.all).slice(0, 5)
    onSpotlightAppsChanged: favoriteIndex = Math.max(0, Math.min(favoriteIndex, spotlightApps.length - 1))

    // El modelo conserva las filas que siguen presentes para animar sus desplazamientos.
    readonly property var appsByKey: {
        const entries = new Map()
        for (const app of Apps.all)
            entries.set(appKey(app), app)
        return entries
    }
    function appKey(app: var): string { return app.id || app.name }
    ListModel { id: shown }

    function syncResults(): void {
        if (!ready || clipMode)
            return
        const keys = results.map(appKey)
        const wanted = new Set(keys)
        for (let i = shown.count - 1; i >= 0; --i) {
            if (wanted.has(shown.get(i).key))
                continue
            const end = i
            while (i > 0 && !wanted.has(shown.get(i - 1).key))
                --i
            shown.remove(i, end - i + 1)
        }
        for (let i = 0; i < keys.length; ++i) {
            let j = i
            while (j < shown.count && shown.get(j).key !== keys[i])
                ++j
            if (j === shown.count)
                shown.insert(i, { key: keys[i] })
            else if (j !== i)
                shown.move(j, i, 1)
        }
    }
    onResultsChanged: {
        syncResults()
        if (ready && grid.currentIndex >= results.length)
            grid.currentIndex = results.length - 1
    }

    function resetSelection(): void {
        // GridView aplica los movimientos del modelo antes de seleccionar la primera fila.
        grid.forceLayout()
        grid.currentIndex = grid.count ? 0 : -1
        grid.positionViewAtBeginning()
        favoriteIndex = 0
    }

    property int menuIndex: -1
    property var menuEntry: null
    property point menuPos: Qt.point(0, 0)
    readonly property var menuApp: menuEntry ?? (menuIndex >= 0 && !clipMode ? (results[menuIndex] ?? null) : null)

    function openMenu(item: Item, x: real, y: real, index: int, entry: var): void {
        menuPos = item.mapToItem(card, x, y)
        menuIndex = index
        menuEntry = entry ?? null
    }
    function closeMenu(): void {
        menuIndex = -1
        menuEntry = null
    }

    function launchApp(app: var, item: Item, x: real, y: real): void {
        if (!app || launchClose.running)
            return
        closeMenu()
        if (animated && item) {
            sparks.play(item.mapToItem(sparks, x, y))
            launchClose.start()
        } else {
            Shell.launcherOpen = false
        }
        Apps.launch(app)
    }

    function launchFromCenter(entry: var, item: Item): void {
        launchApp(entry, item, item ? item.width / 2 : 0, item ? item.height / 2 : 0)
    }

    function activate(index: int): void {
        if (style === "spotlight" && !search.text) {
            launchFromCenter(spotlightApps[favoriteIndex], favoriteItems.itemAt(favoriteIndex))
            return
        }
        const entry = results[index]
        if (!entry)
            return
        if (clipMode) {
            Clipboard.copy(entry)
            Shell.launcherOpen = false
        } else {
            launchFromCenter(entry, grid.currentItem)
        }
    }

    Loader {
        anchors.fill: parent
        active: win.visible && win.style === "full"
        sourceComponent: LauncherAurora {
            baseColor: win.past(.9)
            colors: [win.past(.35), win.past(.55), "#99D9FF", win.past(.2)]
            opacity: win.enter
            running: win.open && win.animated
        }
    }

    MouseArea {
        anchors.fill: parent
        enabled: win.open
        onClicked: Shell.launcherOpen = false
    }

    Item {
        id: surface

        readonly property real sw: win.width
        readonly property real sh: win.height
        // dónde y de qué tamaño, según el estilo
        readonly property rect box: {
            switch (win.style) {
            case "windows": {
                const w = Math.min(680, sw - 24), h = Math.min(620, sh - win.barSpace - 40);
                return Qt.rect(10, win.dockTop ? win.barSpace : sh - h - win.barSpace, w, h);
            }
            case "full":
                return Qt.rect(0, 0, sw, sh);
            case "spotlight": {
                const w = Math.min(680, sw - 40);
                const rows = Math.max(1, Math.min(8, win.results.length));
                const h = search.text ? 72 + 14 + rows * 50 + 12 : 72 + 132;
                return Qt.rect((sw - w) / 2, sh * .2, w, Math.min(h, sh * .8 - 12));
            }
            case "side": {
                const w = Math.min(420, sw - 20);
                return Qt.rect(10, win.dockTop ? win.barSpace : 10, w, sh - win.barSpace - 20);
            }
            case "top": {
                const w = Math.min(1180, sw - 40);
                return Qt.rect((sw - w) / 2, win.dockTop ? win.barSpace : 10, w, Math.min(500, sh * 0.55));
            }
            default: {
                const w = Math.min(720, sw - 40), h = Math.min(640, sh - 78 - 70);
                return Qt.rect((sw - w) / 2, win.dockTop ? 78 : sh - h - 78, w, h);
            }
            }
        }
        readonly property real p: win.openP
        readonly property real c: win.remaining
        readonly property real sideTravel: win.animated && p < 1 ? win.spring(p / .85) : 1
        readonly property real spotlightTravel: win.animated && p < 1 ? win.spring(p / .9) : 1
        property real targetHeight: box.height
        Behavior on targetHeight {
            enabled: win.animated && win.open && win.style === "spotlight"
            NumberAnimation { duration: Theme.animFast; easing.type: Easing.OutCubic }
        }

        x: win.style === "side" ? win.lerp(-box.width - 30, box.x, sideTravel * c)
            : box.x + (box.width - width) / 2
        y: win.style === "quantum" && !win.dockTop ? box.y + box.height - height : box.y
        width: {
            if (win.style === "quantum")
                return win.lerp(56, box.width, win.eOut(p / .8) * c)
            if (win.style === "spotlight")
                return win.lerp(72, box.width, spotlightTravel * c)
            return box.width
        }
        height: {
            if (win.style === "quantum")
                return win.lerp(56, box.height, win.back((p - .05) / .9) * c)
            if (win.style === "spotlight")
                return win.lerp(72, targetHeight, win.eOut((p - .25) / .6) * c)
            if (win.style === "top")
                return box.height * sideTravel * c
            return box.height
        }
        scale: win.style === "spotlight" ? win.lerp(.9, 1, win.enter) : 1
        transformOrigin: Item.Top
        readonly property real corner: win.style === "windows" ? 24 : win.style === "spotlight" ? 36
            : win.style === "quantum" ? win.lerp(28, 30, win.eOut(p / .8) * c) : 30
        readonly property bool revealing: win.style === "windows" && win.animated && (p < 1 || c < 1)
        readonly property real revealRadius: 1.15 * Math.hypot(width, height) * win.eOut(p) * c

        visible: win.open || win.enter > 0
        opacity: win.style === "full" ? 1 : win.eIO(p * 2) * c
        layer.enabled: visible && win.style !== "full"
        layer.effect: MultiEffect {
            shadowEnabled: true
            shadowColor: Theme.alpha(win.mix(win.acc, "black", .35), .45)
            shadowBlur: 1
            shadowVerticalOffset: 18
        }

        Item {
            id: revealMask
            anchors.fill: parent
            visible: false
            layer.enabled: surface.revealing
            Rectangle {
                x: -surface.revealRadius
                y: (win.dockTop ? 0 : parent.height) - surface.revealRadius
                width: surface.revealRadius * 2
                height: width
                radius: width / 2
                color: "white"
            }
        }

        Item {
            id: card
            anchors.fill: parent
            clip: win.style !== "full"
            layer.enabled: surface.revealing
            layer.effect: MultiEffect { maskEnabled: true; maskSource: revealMask }

            Rectangle {
                id: panel
                anchors.fill: parent
                visible: win.style !== "full"
                radius: surface.corner
                gradient: Gradient {
                    GradientStop { position: 0; color: win.past(.94) }
                    GradientStop { position: 1; color: win.past(.8) }
                }
            }

            HoverHandler { id: lightPointer; enabled: win.open && panel.visible }

            Loader {
                anchors.fill: parent
                active: lightPointer.hovered
                sourceComponent: Item {
                    Rectangle {
                        id: lightMask
                        anchors.fill: parent
                        radius: panel.radius
                        visible: false
                        layer.enabled: true
                    }
                    Item {
                        id: lightSource
                        anchors.fill: parent
                        visible: false
                        layer.enabled: true
                        Rectangle {
                            width: 520
                            height: width
                            radius: width / 2
                            x: lightPointer.point.position.x - radius
                            y: lightPointer.point.position.y - radius
                            color: win.past(.55)
                        }
                    }
                    MultiEffect {
                        anchors.fill: parent
                        source: lightSource
                        maskEnabled: true
                        maskSource: lightMask
                        blurEnabled: true
                        blur: 1
                        blurMax: 64
                        autoPaddingEnabled: false
                        opacity: .22
                    }
                }
            }

            // El espacio vacío en pantalla completa cierra el menú.
            MouseArea {
                anchors.fill: parent
                enabled: win.open
                onClicked: {
                    win.closeMenu()
                    if (win.style === "full")
                        Shell.launcherOpen = false
                }
            }

            // Mantiene estables las celdas durante el cambio de tamaño de la tarjeta.
            Item {
                id: layoutFrame
                width: surface.box.width
                height: surface.targetHeight
                anchors.horizontalCenter: parent.horizontalCenter
                enabled: win.open
                // ------------------------------------------------------------ disposición
                RowLayout {
                    anchors.fill: parent
                    anchors.margins: win.style === "full" || win.style === "windows" || win.style === "spotlight" ? 0 : 18
                    spacing: 0

                    // Windows 10: franja con usuario, ajustes y apagado
                    Rectangle {
                        visible: win.style === "windows"
                        Layout.fillHeight: true
                        Layout.preferredWidth: 52
                        color: Theme.alpha(win.past(.78), .8)
                        topLeftRadius: surface.corner; bottomLeftRadius: surface.corner
                        ColumnLayout {
                            anchors.fill: parent; anchors.topMargin: 10; anchors.bottomMargin: 10
                            spacing: 4
                            PastelButton { Layout.alignment: Qt.AlignHCenter; icon: "menu" }
                            Item { Layout.fillHeight: true }
                            ProfileAvatar { Layout.alignment: Qt.AlignHCenter; size: 30 }
                            PastelButton { Layout.alignment: Qt.AlignHCenter; icon: "folder"; onClicked: { Shell.launcherOpen = false; Quickshell.execDetached(["quantum-files"]); } }
                            PastelButton { Layout.alignment: Qt.AlignHCenter; icon: "settings"; onClicked: { Shell.launcherOpen = false; Quickshell.execDetached(["quantum-center", "--page", "ajustes"]); } }
                            PastelButton { Layout.alignment: Qt.AlignHCenter; icon: "power_settings_new"; onClicked: { Shell.launcherOpen = false; Shell.toggleSession(); } }
                        }
                    }

                    ColumnLayout {
                        Layout.fillWidth: true
                        Layout.fillHeight: true
                        Layout.margins: win.style === "windows" ? 14 : 0
                        // pantalla completa: todo al centro
                        Layout.leftMargin: win.style === "full" ? Math.max(60, (layoutFrame.width - 1200) / 2) : Layout.margins
                        Layout.rightMargin: win.style === "full" ? Math.max(60, (layoutFrame.width - 1200) / 2) : Layout.margins
                        Layout.topMargin: win.style === "full" ? Math.max(60, layoutFrame.height * 0.1) : win.style === "windows" ? 14 : 0
                        spacing: 14

                        RowLayout {
                            id: greeting
                            visible: win.style === "side"
                            Layout.fillWidth: true
                            spacing: 12
                            readonly property real k: win.entrance(.14)
                            opacity: k * win.itemFade
                            transform: Translate { x: (1 - greeting.k) * -40 }
                            ProfileAvatar { size: 58 }
                            ColumnLayout {
                                Layout.fillWidth: true
                                spacing: 2
                                PastelText {
                                    Layout.fillWidth: true
                                    text: I18n.t("Hola, %1").arg(win.user)
                                    font.pixelSize: 28
                                    font.weight: Font.Bold
                                }
                                PastelText {
                                    Layout.fillWidth: true
                                    text: win.today
                                    font.pixelSize: 16
                                    color: win.mut
                                }
                            }
                        }

                        // Buscador arriba en todos los estilos salvo Windows.
                        Item {
                            id: topSearch
                            visible: win.style !== "windows"
                            Layout.fillWidth: true
                            Layout.leftMargin: win.style === "full" ? Math.max(0, (parent.width - 640) / 2) : 0
                            Layout.rightMargin: win.style === "full" ? Math.max(0, (parent.width - 640) / 2) : 0
                            implicitHeight: win.style === "spotlight" ? 72 : win.style === "full" || win.style === "top" ? 60 : 50
                        }

                        ColumnLayout {
                            visible: win.style === "spotlight" && !search.text
                            Layout.fillWidth: true
                            Layout.fillHeight: true
                            Layout.leftMargin: 18
                            Layout.rightMargin: 18
                            Layout.bottomMargin: 12
                            spacing: 6

                            SectionTitle { text: I18n.t("Fijadas") }
                            RowLayout {
                                Layout.fillWidth: true
                                Layout.fillHeight: true
                                spacing: 4
                                Repeater {
                                    id: favoriteItems
                                    model: win.spotlightApps
                                    Item {
                                        id: favorite
                                        required property var modelData
                                        required property int index
                                        readonly property real k: win.entrance(.3 + index * .05)
                                        Layout.fillWidth: true
                                        Layout.fillHeight: true
                                        Layout.minimumWidth: 0
                                        opacity: k * win.itemFade
                                        scale: win.lerp(.86, 1, k)
                                        transform: Translate { y: (1 - favorite.k) * 26 }
                                        Column {
                                            anchors.centerIn: parent
                                            width: parent.width
                                            spacing: 5
                                            IconTile {
                                                anchors.horizontalCenter: parent.horizontalCenter
                                                width: Math.min(64, favorite.width)
                                                height: width
                                                radius: width * .3
                                                iconSize: Math.round(width * .72)
                                                name: favorite.modelData.icon
                                                selected: win.favoriteIndex === favorite.index
                                                baseColor: win.past(.9)
                                            }
                                            PastelText {
                                                width: parent.width
                                                text: favorite.modelData.name
                                                horizontalAlignment: Text.AlignHCenter
                                                font.pixelSize: 14
                                                font.weight: Font.DemiBold
                                            }
                                        }
                                        MouseArea {
                                            id: favoriteArea
                                            anchors.fill: parent
                                            hoverEnabled: true
                                            cursorShape: Qt.PointingHandCursor
                                            acceptedButtons: Qt.LeftButton | Qt.RightButton
                                            onEntered: win.favoriteIndex = favorite.index
                                            onClicked: e => {
                                                if (e.button === Qt.RightButton)
                                                    win.openMenu(favoriteArea, e.x, e.y, -1, favorite.modelData)
                                                else
                                                    win.launchApp(favorite.modelData, favoriteArea, e.x, e.y)
                                            }
                                        }
                                    }
                                }
                            }
                        }

                        RowLayout {
                            Layout.fillWidth: true
                            Layout.fillHeight: true
                            visible: win.style !== "spotlight" || search.text !== ""
                            Layout.leftMargin: win.style === "spotlight" ? 14 : 0
                            Layout.rightMargin: win.style === "spotlight" ? 14 : 0
                            Layout.bottomMargin: win.style === "spotlight" ? 12 : 0
                            spacing: 14

                            // Resultados (cuadrícula o lista)
                            ColumnLayout {
                                Layout.fillWidth: true
                                Layout.fillHeight: true
                                Layout.preferredWidth: win.style === "windows" ? 260 : -1
                                spacing: 6
                                SectionTitle {
                                    visible: win.style === "side" || (win.style === "windows" && !search.text)
                                    text: win.style === "side" ? I18n.t("Tus apps") : I18n.t("Todas las apps")
                                }
                                GridView {
                                    id: grid

                                    readonly property int columns: win.listMode ? 1 : Math.max(1, Math.floor(width / (win.style === "full" ? 150 : 132)))

                                    Layout.fillWidth: true
                                    Layout.fillHeight: true
                                    clip: true
                                    model: win.clipMode ? win.results : shown
                                    cacheBuffer: 0
                                    cellWidth: win.listMode ? width : width / columns
                                    cellHeight: win.clipMode ? 52 : win.listMode ? 50 : win.style === "full" ? 140 : 118
                                    currentIndex: 0
                                    highlightFollowsCurrentItem: false
                                    boundsBehavior: Flickable.StopAtBounds
                                    readonly property bool reflow: win.open && win.animated && !win.clipMode

                                    function cellAt(position: point): ResultCell {
                                        const pos = grid.contentItem.mapFromItem(grid, position)
                                        return grid.itemAt(pos.x, pos.y) as ResultCell
                                    }

                                    TapHandler {
                                        enabled: win.open && win.style === "full"
                                        onTapped: (eventPoint) => {
                                            const cell = grid.cellAt(eventPoint.position)
                                            if (!cell || cell.index < 0)
                                                Shell.launcherOpen = false
                                        }
                                    }

                                    HoverHandler {
                                        property point lastPosition: Qt.point(-1, -1)
                                        onPointChanged: {
                                            // Un resultado que se mueve bajo el puntero no cambia la selección del teclado.
                                            const scene = point.scenePosition
                                            if (!hovered || (scene.x === lastPosition.x && scene.y === lastPosition.y))
                                                return
                                            lastPosition = scene
                                            if (win.menuApp)
                                                return
                                            const cell = grid.cellAt(point.position)
                                            if (cell && cell.k > 0 && cell.index >= 0)
                                                grid.currentIndex = cell.index
                                        }
                                    }

                                    function delay(index: int): real {
                                        if (index < 0 || index >= 40)
                                            return 0
                                        const row = Math.floor(index / columns)
                                        const col = index % columns
                                        switch (win.style) {
                                        case "windows": return .12 + row * .028
                                        case "full": {
                                            const pos = grid.mapToItem(sparks, (col + .5) * cellWidth, (row + .5) * cellHeight)
                                            return .08 + Math.hypot(pos.x - win.width / 2, pos.y - win.height / 2) * .00045
                                        }
                                        case "spotlight": return .30 + row * .05
                                        case "side": return .18 + row * .03
                                        case "top": return .16 + col * .025 + row * .06
                                        default: return .20 + row * .05 + col * .02
                                        }
                                    }

                                    highlight: Rectangle {
                                        readonly property ResultCell selected: grid.currentItem as ResultCell
                                        readonly property real inset: win.listMode ? 0 : 6
                                        x: selected ? selected.x + inset : 0
                                        y: selected ? selected.y + inset : 0
                                        width: Math.max(0, grid.cellWidth - inset * 2)
                                        height: grid.cellHeight - inset * 2
                                        radius: win.listMode ? 14 : 22
                                        color: win.past(.7)
                                        border.width: 1.5
                                        border.color: win.past(.45)
                                        opacity: selected ? selected.k * win.itemFade : 0
                                        Behavior on x {
                                            enabled: win.animated && win.open
                                            SpringAnimation { spring: 4; damping: .32; epsilon: .25 }
                                        }
                                        Behavior on y {
                                            enabled: win.animated && win.open
                                            SpringAnimation { spring: 4; damping: .32; epsilon: .25 }
                                        }
                                    }

                                    add: Transition {
                                        enabled: grid.reflow && !win.staggerResults
                                        NumberAnimation { property: "opacity"; from: 0; to: 1; duration: 220 }
                                        NumberAnimation { property: "scale"; from: .8; to: 1; duration: 260; easing.type: Easing.OutBack }
                                    }
                                    remove: Transition {
                                        enabled: grid.reflow
                                        NumberAnimation { property: "opacity"; to: 0; duration: 160 }
                                        NumberAnimation { property: "scale"; to: .8; duration: 160 }
                                    }
                                    move: Reflow {}
                                    displaced: Reflow {}

                                    delegate: ResultCell {}

                                    // Sin resultados
                                    PastelText {
                                        anchors.centerIn: parent
                                        visible: win.results.length === 0
                                        text: win.clipMode ? I18n.t("Aún no has copiado nada") : I18n.t("No encontré nada con «") + search.text + I18n.t("»… supongo")
                                        color: win.mut
                                    }
                                }
                            }

                            // Windows 10: las apps fijadas en cuadros
                            ColumnLayout {
                                visible: win.style === "windows" && !search.text
                                Layout.fillHeight: true
                                Layout.preferredWidth: 3 * 104 + 2 * 6
                                spacing: 6
                                SectionTitle { text: I18n.t("Fijadas") }
                                Flickable {
                                    visible: win.pinnedApps.length > 0
                                    Layout.fillWidth: true
                                    Layout.fillHeight: true
                                    Layout.preferredWidth: 324
                                    clip: true
                                    boundsBehavior: Flickable.StopAtBounds
                                    contentHeight: pinnedGrid.implicitHeight

                                    Grid {
                                        id: pinnedGrid
                                        width: parent.width
                                        columns: 3
                                        spacing: 6
                                        Repeater {
                                            model: win.pinnedApps
                                            Rectangle {
                                                id: tile
                                                required property var modelData
                                                required property int index
                                                readonly property real k: win.entrance(.22 + (index % 3) * .05 + Math.floor(index / 3) * .07)
                                                width: Math.max(0, Math.min(104, (pinnedGrid.width - 12) / 3))
                                                height: 96
                                                radius: 18
                                                color: tileArea.containsMouse ? win.past(.45)
                                                    : win.past([.55, .72, .64, .8, .6, .76, .68, .58, .74][index % 9])
                                                opacity: k * win.itemFade
                                                transform: Translate { y: (1 - tile.k) * 26 }
                                                AppIcon { anchors.centerIn: parent; anchors.verticalCenterOffset: -10; size: 38; name: tile.modelData.icon }
                                                PastelText {
                                                    anchors.bottom: parent.bottom; anchors.bottomMargin: 8; x: 8; width: parent.width - 16
                                                    text: tile.modelData.name; font.pixelSize: Theme.textSmall; elide: Text.ElideRight
                                                }
                                                MouseArea {
                                                    id: tileArea
                                                    anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor
                                                    acceptedButtons: Qt.LeftButton | Qt.RightButton
                                                    onClicked: e => {
                                                        if (e.button === Qt.RightButton) win.openMenu(tileArea, e.x, e.y, -1, tile.modelData);
                                                        else win.launchApp(tile.modelData, tileArea, e.x, e.y)
                                                    }
                                                }
                                            }
                                        }
                                    }
                                }
                                PastelText {
                                    visible: win.pinnedApps.length === 0
                                    Layout.preferredWidth: 300
                                    text: I18n.t("Fija apps con clic derecho → «Fijar en la barra».")
                                    color: win.mut; wrapMode: Text.WordWrap
                                }
                                Item { visible: win.pinnedApps.length === 0; Layout.fillHeight: true }
                            }
                        }

                        // Windows 10: buscador abajo
                        Item {
                            id: bottomSearch
                            visible: win.style === "windows"
                            Layout.fillWidth: true
                            implicitHeight: 50
                        }

                        // Pie: usuario, ayuda y apagado (quantum, panel lateral y desde arriba)
                        Rectangle {
                            visible: win.style === "quantum" || win.style === "side" || win.style === "top"
                            Layout.fillWidth: true
                            Layout.leftMargin: -18
                            Layout.rightMargin: -18
                            Layout.bottomMargin: -18
                            implicitHeight: 60
                            id: footer
                            readonly property real k: win.entrance(.24)
                            color: win.past(.8)
                            opacity: k * win.itemFade
                            transform: Translate { y: (1 - footer.k) * 20 }
                            bottomLeftRadius: surface.corner
                            bottomRightRadius: surface.corner
                            RowLayout {
                                anchors.fill: parent
                                anchors.leftMargin: 20
                                anchors.rightMargin: 14
                                spacing: 10
                                ProfileAvatar { size: 34 }
                                PastelText { text: win.user; font.weight: Font.DemiBold }
                                PastelText {
                                    Layout.fillWidth: true
                                    horizontalAlignment: Text.AlignHCenter
                                    text: win.clipMode ? I18n.t("Enter para copiar · Esc para cerrar") : I18n.t("Enter para abrir · Esc para cerrar")
                                    font.pixelSize: Theme.textSmall
                                    color: win.mut
                                    elide: Text.ElideRight
                                }
                                PastelButton {
                                    icon: "settings"
                                    onClicked: { Shell.launcherOpen = false; Quickshell.execDetached(["quantum-center", "--page", "ajustes"]); }
                                }
                                PastelButton {
                                    icon: "power_settings_new"
                                    onClicked: { Shell.launcherOpen = false; Shell.toggleSession(); }
                                }
                            }
                        }
                    }
                }
            }

            Rectangle {
                anchors.fill: parent
                visible: panel.visible
                radius: panel.radius
                color: "transparent"
                border.width: 1.5
                border.color: win.edge(.9)
            }

            // Menú de clic derecho de una app.
            Rectangle {
                id: appMenu
                visible: win.menuApp !== null
                x: Math.max(4, Math.min(win.menuPos.x, card.width - width - 10))
                y: Math.max(4, Math.min(win.menuPos.y, card.height - height - 10))
                z: 50
                width: 240
                height: amCol.implicitHeight + 12
                radius: 18
                color: win.card(.98)
                border.width: 1
                border.color: win.past(.6)
                readonly property bool pinned: win.menuApp ? (Settings.dock.pinned ?? []).indexOf(win.menuApp.id) >= 0 : false
                Column {
                    id: amCol
                    x: 6; y: 6; width: parent.width - 12
                    Repeater {
                        model: [
                            { i: "desktop_windows", t: I18n.t("Anclar al escritorio"),
                              f: () => { Desktop.pinApp(win.menuApp.id); Shell.launcherOpen = false; } },
                            { i: appMenu.pinned ? "keep_off" : "keep", t: appMenu.pinned ? I18n.t("Quitar de la barra") : I18n.t("Fijar en la barra"),
                              f: () => Wm.togglePin(win.menuApp.id) },
                            { i: "visibility_off", t: I18n.t("Quitar del menú"),
                              f: () => Apps.hide(win.menuApp.id) },
                        ]
                        Rectangle {
                            id: amRow
                            required property var modelData
                            width: amCol.width; height: 38; radius: 12
                            color: amArea.containsMouse ? win.past(.85) : "transparent"
                            Icon { x: 12; anchors.verticalCenter: parent.verticalCenter; text: amRow.modelData.i; size: 19; color: win.ink }
                            PastelText { x: 42; anchors.verticalCenter: parent.verticalCenter; text: amRow.modelData.t }
                            MouseArea {
                                id: amArea
                                anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor
                                onClicked: { const f = amRow.modelData.f; f(); win.closeMenu(); }
                            }
                        }
                    }
                }
            }
        }
    }

    // Un solo campo conserva el foco y la edición al moverlo de lugar.
    Item {
        id: searchSlot
        parent: win.style === "windows" ? bottomSearch : topSearch
        anchors.fill: parent
        readonly property bool plain: win.style === "spotlight"
        readonly property real k: win.entrance(.12)
        opacity: k * win.itemFade
        transform: Translate { y: (1 - searchSlot.k) * 16 }

        Rectangle {
            anchors.fill: parent
            anchors.margins: -5
            radius: height / 2
            color: "transparent"
            border.width: 4
            border.color: win.past(.7)
            opacity: .6
            visible: !searchSlot.plain
            SequentialAnimation on opacity {
                running: win.open && win.animated && !searchSlot.plain
                loops: Animation.Infinite
                NumberAnimation { from: .6; to: .9; duration: 800; easing.type: Easing.InOutCubic }
                NumberAnimation { from: .9; to: .6; duration: 800; easing.type: Easing.InOutCubic }
            }
        }
        Rectangle {
            anchors.fill: parent
            visible: !searchSlot.plain
            radius: height / 2
            color: win.card(.9)
            border.width: 2
            border.color: win.past(.45)
        }
        RowLayout {
            anchors.fill: parent
            anchors.leftMargin: 8
            anchors.rightMargin: 18
            spacing: 14
            Rectangle {
                readonly property int size: searchSlot.height - 16
                Layout.preferredWidth: size
                Layout.preferredHeight: size
                radius: size / 2
                color: win.past(.75)
                Icon {
                    anchors.centerIn: parent
                    text: win.clipMode ? "content_paste" : "search"
                    size: Math.round(parent.width * .55)
                    color: win.ink
                    rotation: searchSlot.plain && win.animated && win.openP < 1
                        ? -120 * (1 - win.spring(win.openP / .9)) : 0
                }
            }
            TextInput {
                id: search
                Layout.fillWidth: true
                font.family: Theme.font
                font.pixelSize: searchSlot.height > 55 ? Theme.textLarge + 3 : Theme.textLarge
                color: win.ink
                selectionColor: win.past(.6)
                selectedTextColor: win.ink
                clip: true
                cursorDelegate: Rectangle {
                    width: 2
                    height: search.cursorRectangle.height
                    color: win.acc
                }
                onTextChanged: {
                    if (text)
                        win.staggerResults = false
                    win.closeMenu()
                    // Actualiza el filtro antes de fijar la selección del GridView.
                    win.query = text
                    if (win.ready)
                        win.resetSelection()
                }
                ShinyText {
                    anchors.verticalCenter: parent.verticalCenter
                    visible: !search.text
                    text: win.clipMode ? I18n.t("Busca en lo que copiaste…") : win.style === "windows" ? I18n.t("Escribe aquí para buscar")
                                                                                  : I18n.t("Busca apps, juegos o ajustes…")
                    font: search.font
                    baseColor: win.mut
                    accent: win.acc
                    running: win.open && win.animated && visible
                }
                Keys.onEscapePressed: Shell.launcherOpen = false
                Keys.onReturnPressed: win.activate(grid.currentIndex)
                Keys.onEnterPressed: win.activate(grid.currentIndex)
                Keys.onPressed: e => {
                    if (win.style === "spotlight" && !search.text) {
                        if (e.key === Qt.Key_Right || e.key === Qt.Key_Down)
                            win.favoriteIndex = Math.min(Math.max(0, win.spotlightApps.length - 1), win.favoriteIndex + 1)
                        else if (e.key === Qt.Key_Left || e.key === Qt.Key_Up)
                            win.favoriteIndex = Math.max(0, win.favoriteIndex - 1)
                        else
                            return
                        e.accepted = true
                        return
                    }
                    const cols = grid.columns
                    let next = grid.currentIndex
                    if (e.key === Qt.Key_Down) next += cols
                    else if (e.key === Qt.Key_Up) next -= cols
                    else if (e.key === Qt.Key_Right && !win.listMode && search.cursorPosition === search.text.length) next++
                    else if (e.key === Qt.Key_Left && !win.listMode && search.cursorPosition === 0) next--
                    else return
                    if (grid.visible && win.results.length > 0) {
                        grid.currentIndex = Math.max(0, Math.min(win.results.length - 1, next))
                        grid.positionViewAtIndex(grid.currentIndex, GridView.Contain)
                    }
                    e.accepted = true
                }
            }
            PastelText {
                visible: win.clipMode && Clipboard.entries.length > 0
                text: I18n.t("Borrar todo")
                color: win.acc
                font.weight: Font.DemiBold
                MouseArea { anchors.fill: parent; cursorShape: Qt.PointingHandCursor; onClicked: Clipboard.clear() }
            }
        }
    }

    ClickSpark {
        id: sparks
        anchors.fill: parent
        color: win.acc
    }

    component ResultCell: Item {
        id: cell
        required property var model
        required property int index
        readonly property var entry: win.clipMode ? model.modelData : win.appsByKey.get(model.key)
        property var lastEntry: null
        readonly property var dataEntry: entry ?? lastEntry
        onEntryChanged: { if (entry) lastEntry = entry }
        readonly property bool selected: GridView.isCurrentItem
        property int skippedOpening: -1
        readonly property real k: win.staggerResults && skippedOpening !== win.openingNumber
            ? win.entrance(grid.delay(index)) : 1
        Component.onCompleted: {
            lastEntry = entry ?? null
            if (win.clock > .12 || grid.moving)
                skippedOpening = win.openingNumber
        }
        width: grid.cellWidth
        height: grid.cellHeight

        readonly property string letter: win.clipMode ? "" : (dataEntry?.name ?? "").charAt(0).toUpperCase()
        readonly property bool firstOfLetter: win.style === "windows" && !search.text && index >= 0
            && (index === 0 || (win.results[index - 1]?.name ?? "").charAt(0).toUpperCase() !== letter)

        Item {
            anchors.fill: parent
            opacity: cell.k * win.itemFade
            scale: win.lerp(win.style === "full" ? 1.3 : .86, 1, cell.k)
            transform: Translate {
                x: win.style === "side" || win.style === "windows" ? -(1 - cell.k) * 40 : 0
                y: win.style === "top" ? -(1 - cell.k) * 70
                    : win.style === "quantum" || win.style === "spotlight" ? (1 - cell.k) * 26 : 0
            }
            layer.enabled: cell.k < 1
            layer.effect: MultiEffect { blurEnabled: true; blurMax: 32; blur: 1 - cell.k }

            ColumnLayout {
                visible: !win.listMode
                anchors.centerIn: parent
                width: parent.width - 16
                spacing: 6
                IconTile {
                    Layout.alignment: Qt.AlignHCenter
                    Layout.preferredWidth: win.style === "full" ? 104 : 72
                    Layout.preferredHeight: Layout.preferredWidth
                    radius: width * .3
                    iconSize: win.style === "full" ? 76 : 52
                    name: cell.dataEntry?.icon ?? ""
                    selected: cell.selected
                    baseColor: win.style === "full" ? win.edge(.55) : win.past(.9)
                    border.width: 1
                    border.color: win.edge(.9)
                }
                PastelText {
                    Layout.fillWidth: true
                    horizontalAlignment: Text.AlignHCenter
                    text: cell.dataEntry?.name ?? ""
                    font.pixelSize: win.style === "full" ? 17 : 14
                    font.weight: Font.DemiBold
                    wrapMode: Text.Wrap
                    maximumLineCount: 2
                }
            }

            RowLayout {
                visible: win.listMode && !win.clipMode
                anchors.fill: parent
                anchors.leftMargin: 10
                anchors.rightMargin: 12
                spacing: 12
                PastelText {
                    visible: win.style === "windows" && !search.text
                    Layout.preferredWidth: 14
                    text: cell.firstOfLetter ? cell.letter : ""
                    font.weight: Font.Bold
                    color: win.acc
                }
                IconTile {
                    Layout.preferredWidth: 38
                    Layout.preferredHeight: 38
                    radius: 12
                    iconSize: 28
                    name: cell.dataEntry?.icon ?? ""
                    selected: cell.selected
                    baseColor: win.past(.88)
                }
                ColumnLayout {
                    Layout.fillWidth: true
                    spacing: 0
                    PastelText {
                        Layout.fillWidth: true
                        text: cell.dataEntry?.name ?? ""
                        font.pixelSize: 16
                        font.weight: Font.DemiBold
                    }
                    PastelText {
                        Layout.fillWidth: true
                        visible: win.style !== "windows" && text !== ""
                        text: cell.dataEntry?.genericName || cell.dataEntry?.comment || ""
                        font.pixelSize: 13
                        color: win.mut
                    }
                }
            }

            RowLayout {
                visible: win.clipMode
                anchors.fill: parent
                anchors.leftMargin: 16
                anchors.rightMargin: 16
                spacing: 12
                Icon { text: cell.dataEntry?.isImage ? "image" : "notes"; color: win.mut }
                PastelText {
                    Layout.fillWidth: true
                    text: cell.dataEntry?.isImage ? I18n.t("Imagen") : cell.dataEntry?.text ?? ""
                    maximumLineCount: 1
                }
            }

            MouseArea {
                id: cellArea
                anchors.fill: parent
                anchors.margins: 3
                enabled: cell.index >= 0 && cell.k > 0 && cell.entry !== undefined && cell.entry !== null
                hoverEnabled: true
                cursorShape: Qt.PointingHandCursor
                acceptedButtons: Qt.LeftButton | Qt.RightButton
                onClicked: e => {
                    if (e.button === Qt.RightButton && !win.clipMode)
                        win.openMenu(cellArea, e.x, e.y, cell.index, cell.entry)
                    else if (win.clipMode)
                        win.activate(cell.index)
                    else
                        win.launchApp(cell.entry, cellArea, e.x, e.y)
                }
            }
        }
    }

    component Reflow: Transition {
        enabled: grid.reflow
        NumberAnimation { properties: "x,y"; duration: 300; easing.type: Easing.OutCubic }
    }

    component PastelText: Txt { color: win.ink }

    component SectionTitle: Txt {
        id: title
        color: win.ink
        readonly property real k: win.entrance(.18)
        font.pixelSize: 16
        font.weight: Font.Bold
        opacity: k * win.itemFade
        transform: Translate { y: (1 - title.k) * 12 }
    }

    component PastelButton: IconButton {
        id: button
        implicitWidth: 40
        implicitHeight: 40
        iconColor: win.ink
        color: hover.hovered ? win.past(.45) : win.style === "windows" ? "transparent" : win.past(.6)
        HoverHandler { id: hover }
    }

    component IconTile: Rectangle {
        id: plate
        required property string name
        required property int iconSize
        required property color baseColor
        property bool selected: false

        color: selected ? win.card(.9) : baseColor
        scale: selected ? 1.06 : 1
        Behavior on color { enabled: win.animated; ColorAnimation { duration: 160 } }
        Behavior on scale { enabled: win.animated; NumberAnimation { duration: 160; easing.type: Easing.OutBack } }
        AppIcon { anchors.centerIn: parent; name: plate.name; size: plate.iconSize }
    }

    component ProfileAvatar: UserAvatar {
        Accessible.role: Accessible.Button
        Accessible.name: I18n.t("Tu foto")
        Accessible.onPressAction: Shell.personalizePage("profile")
        MouseArea {
            anchors.fill: parent
            cursorShape: Qt.PointingHandCursor
            onClicked: Shell.personalizePage("profile")
        }
    }
}
