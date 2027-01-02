pragma ComponentBehavior: Bound

import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import Quickshell
import Quickshell.Io
import Quickshell.Wayland
import qs.components
import qs.services

PanelWindow {
    id: win

    signal panelClosed

    property ShellScreen openingScreen: null
    property var previousWindow: null
    property bool presented: false
    property bool initialized: false
    property string chosen: ""
    property real reveal: 0
    readonly property bool open: Shell.emojiOpen

    screen: openingScreen
    visible: presented && !Shell.locked && openingScreen !== null
    WlrLayershell.layer: WlrLayer.Overlay
    WlrLayershell.namespace: "quantum-emojis"
    WlrLayershell.keyboardFocus: visible ? WlrKeyboardFocus.Exclusive : WlrKeyboardFocus.None
    exclusionMode: ExclusionMode.Ignore
    anchors { top: true; bottom: true; left: true; right: true }
    color: Theme.alpha(Theme.scrim, 0.16 * Math.min(1, reveal))

    function showPanel(): void {
        closing.stop();
        openingScreen = Wm.screen;
        previousWindow = Wm.active;
        categoryIndex = recentEmojis.length ? 0 : 1;
        search.clear();
        presented = true;
        search.forceActiveFocus();
        opening.restart();
    }

    function finishClose(): void {
        presented = false;
        if (chosen)
            Shell.sendEmoji(chosen, previousWindow);
        panelClosed();
    }

    onOpenChanged: {
        if (!initialized)
            return;
        if (open) {
            if (chosen)
                Shell.sendEmoji(chosen, null);
            chosen = "";
            showPanel();
        } else {
            opening.stop();
            closing.restart();
        }
    }
    Component.onCompleted: {
        initialized = true;
        if (open)
            showPanel();
    }

    Connections {
        target: Wm
        function onScreensChanged(): void {
            if (!Wm.screens.includes(win.openingScreen))
                Shell.emojiOpen = false;
        }
    }
    Connections {
        target: Shell
        function onLockedChanged(): void {
            if (Shell.locked)
                Shell.emojiOpen = false;
        }
    }

    NumberAnimation {
        id: opening
        target: win
        property: "reveal"
        to: 1
        duration: Theme.animSlow
        easing.type: Easing.OutBack
    }
    NumberAnimation {
        id: closing
        target: win
        property: "reveal"
        to: 0
        duration: Theme.anim
        easing.type: Easing.InCubic
        onFinished: win.finishClose()
    }

    readonly property var categories: [
        { id: "recientes", name: "Recientes", icon: "history" },
        { id: "caras", name: "Caras", icon: "sentiment_satisfied" },
        { id: "personas", name: "Gestos y personas", icon: "waving_hand" },
        { id: "naturaleza", name: "Animales y naturaleza", icon: "pets" },
        { id: "comida", name: "Comida", icon: "restaurant" },
        { id: "viajes", name: "Viajes y lugares", icon: "directions_car" },
        { id: "actividades", name: "Actividades", icon: "sports_soccer" },
        { id: "objetos", name: "Objetos", icon: "lightbulb" },
        { id: "simbolos", name: "Símbolos", icon: "interests" },
        { id: "banderas", name: "Banderas", icon: "flag" }
    ]
    readonly property var recentEmojis: Array.from(Settings.ui.recentEmojis ?? [])
    property int categoryIndex: 1
    property int hoveredCategory: -1
    property int hoveredEmoji: -1
    property var catalog: []
    property bool loadError: false

    FileView {
        path: Quickshell.shellDir + "/assets/emoji/emojis.json"
        onLoaded: {
            try {
                win.catalog = JSON.parse(text()).map(entry => ({
                    e: entry.e, n: entry.n, c: entry.c,
                    search: Apps.normalize([entry.e.replace(/\uFE0F/g, ""), entry.n, ...entry.k].join(" "))
                }));
            } catch (error) {
                console.warn("No se pudo leer el catálogo de emojis:", error);
                win.loadError = true;
            }
        }
        onLoadFailed: win.loadError = true
    }

    readonly property string query: Apps.normalize(search.text.replace(/\uFE0F/g, "")).trim()
    readonly property var results: {
        if (query) {
            const words = query.split(/\s+/);
            return catalog.filter(entry => words.every(word => entry.search.includes(word)));
        }
        const category = categories[categoryIndex].id;
        if (category === "recientes") {
            return recentEmojis.map(emoji => catalog.find(entry => entry.e === emoji))
                .filter(entry => !!entry);
        }
        return catalog.filter(entry => entry.c === category);
    }
    onResultsChanged: {
        if (!grid)
            return;
        hoveredEmoji = -1;
        grid.currentIndex = results.length ? 0 : -1;
        grid.positionViewAtBeginning();
    }

    function choose(index: int): void {
        if (!open || !results[index])
            return;
        chosen = results[index].e;
        Settings.setUi("recentEmojis", [chosen, ...recentEmojis.filter(e => e !== chosen)].slice(0, 24));
        Shell.emojiOpen = false;
    }

    function moveSelection(dx: int, dy: int): void {
        if (grid.count === 0)
            return;
        grid.currentIndex = Math.max(0, Math.min(grid.count - 1, grid.currentIndex + dx + dy * grid.columns));
        grid.positionViewAtIndex(grid.currentIndex, GridView.Contain);
    }

    MouseArea {
        anchors.fill: parent
        onClicked: Shell.emojiOpen = false
    }

    Card {
        id: card
        anchors.horizontalCenter: parent.horizontalCenter
        anchors.bottom: parent.bottom
        anchors.bottomMargin: Math.min(Math.round(56 * Theme.dockScale) + 22, parent.height / 6)
        width: Math.min(420, parent.width - 24)
        height: Math.min(460, parent.height - anchors.bottomMargin - 12)
        opacity: Math.min(1, win.reveal)
        scale: 0.95 + win.reveal * 0.05
        transformOrigin: Item.Bottom
        transform: Translate { y: (1 - win.reveal) * 24 }

        MouseArea { anchors.fill: parent }

        ColumnLayout {
            anchors.fill: parent
            anchors.margins: 14
            spacing: 8

            Rectangle {
                Layout.fillWidth: true
                implicitHeight: Math.max(40, Theme.textNormal + 16)
                radius: Theme.radius
                color: Theme.alpha(Theme.fg, 0.06)
                border.width: 1
                border.color: Theme.alpha(Theme.primary, 0.4)

                Icon {
                    text: "search"
                    color: Theme.fgMuted
                    anchors.left: parent.left
                    anchors.leftMargin: 10
                    anchors.verticalCenter: parent.verticalCenter
                }

                Text {
                    anchors.fill: search
                    verticalAlignment: Text.AlignVCenter
                    visible: !search.text && !search.inputMethodComposing
                    text: "Busca emojis"
                    font: search.font
                    color: Theme.fgMuted
                }

                TextInput {
                    id: search
                    anchors.fill: parent
                    anchors.leftMargin: 38
                    anchors.rightMargin: 10
                    verticalAlignment: TextInput.AlignVCenter
                    clip: true
                    selectByMouse: true
                    font.family: Theme.font
                    font.pixelSize: Theme.textNormal
                    color: Theme.fg
                    selectionColor: Theme.primary
                    selectedTextColor: Theme.primaryFg
                    Accessible.name: "Busca emojis"

                    Keys.onPressed: event => {
                        if (event.modifiers & (Qt.ControlModifier | Qt.ShiftModifier | Qt.AltModifier))
                            return;
                        switch (event.key) {
                        case Qt.Key_Left: win.moveSelection(-1, 0); break;
                        case Qt.Key_Right: win.moveSelection(1, 0); break;
                        case Qt.Key_Up: win.moveSelection(0, -1); break;
                        case Qt.Key_Down: win.moveSelection(0, 1); break;
                        case Qt.Key_Return:
                        case Qt.Key_Enter: win.choose(grid.currentIndex); break;
                        case Qt.Key_Escape: Shell.emojiOpen = false; break;
                        default: return;
                        }
                        event.accepted = true;
                    }
                }
            }

            Row {
                id: categoryRow
                Layout.fillWidth: true
                Layout.preferredHeight: 36

                Repeater {
                    model: win.categories

                    delegate: Rectangle {
                        id: categoryButton
                        required property var modelData
                        required property int index
                        readonly property bool selected: win.categoryIndex === index && !win.query
                        width: categoryRow.width / win.categories.length
                        height: categoryRow.height
                        radius: Theme.radiusSmall
                        color: selected ? Theme.alpha(Theme.primary, 0.2)
                              : categoryMouse.containsMouse ? Theme.alpha(Theme.fg, 0.08) : "transparent"

                        function select(): void {
                            win.categoryIndex = index;
                            search.clear();
                            search.forceActiveFocus();
                        }

                        Accessible.role: Accessible.Button
                        Accessible.name: modelData.name
                        Accessible.onPressAction: select()

                        Icon {
                            anchors.centerIn: parent
                            text: categoryButton.modelData.icon
                            size: 19
                            color: categoryButton.selected ? Theme.primary : Theme.fgMuted
                        }
                        MouseArea {
                            id: categoryMouse
                            anchors.fill: parent
                            hoverEnabled: true
                            cursorShape: Qt.PointingHandCursor
                            onEntered: win.hoveredCategory = categoryButton.index
                            onExited: {
                                if (win.hoveredCategory === categoryButton.index)
                                    win.hoveredCategory = -1;
                            }
                            onClicked: categoryButton.select()
                        }
                    }
                }
            }

            GridView {
                id: grid
                Layout.fillWidth: true
                Layout.fillHeight: true
                clip: true
                boundsBehavior: Flickable.StopAtBounds
                currentIndex: 0
                model: win.results
                readonly property int columns: Math.max(1, Math.floor(width / 46))
                cellWidth: Math.floor(width / columns)
                cellHeight: 46
                ScrollBar.vertical: ScrollBar {}

                delegate: Item {
                    id: cell
                    required property var modelData
                    required property int index
                    width: grid.cellWidth
                    height: grid.cellHeight

                    Accessible.role: Accessible.Button
                    Accessible.name: modelData.n
                    Accessible.onPressAction: win.choose(index)

                    Rectangle {
                        anchors.fill: parent
                        anchors.margins: 2
                        radius: Theme.radiusSmall
                        color: cellMouse.containsMouse || cell.GridView.isCurrentItem
                               ? Theme.alpha(Theme.primary, 0.18) : "transparent"
                        border.width: cell.GridView.isCurrentItem ? 1 : 0
                        border.color: Theme.alpha(Theme.primary, 0.5)
                    }
                    Text {
                        anchors.centerIn: parent
                        text: cell.modelData.e
                        font.family: "Noto Color Emoji"
                        font.pixelSize: 25
                    }
                    MouseArea {
                        id: cellMouse
                        anchors.fill: parent
                        hoverEnabled: true
                        cursorShape: Qt.PointingHandCursor
                        onEntered: win.hoveredEmoji = cell.index
                        onExited: {
                            if (win.hoveredEmoji === cell.index)
                                win.hoveredEmoji = -1;
                        }
                        onClicked: win.choose(cell.index)
                    }
                }

                Text {
                    anchors.centerIn: parent
                    width: parent.width
                    horizontalAlignment: Text.AlignHCenter
                    wrapMode: Text.Wrap
                    visible: grid.count === 0
                    font.family: Theme.font
                    font.pixelSize: Theme.textNormal
                    color: Theme.fgMuted
                    text: win.loadError ? "No se pudo cargar el catálogo de emojis."
                        : !win.catalog.length ? "Cargando emojis…"
                        : win.query ? "No hay emojis que coincidan con tu búsqueda."
                        : "Tus emojis recientes aparecerán aquí."
                }
            }

            Rectangle {
                Layout.fillWidth: true
                implicitHeight: 1
                color: Theme.alpha(Theme.fg, 0.1)
            }

            Text {
                Layout.fillWidth: true
                Layout.preferredHeight: Theme.textSmall + 8
                verticalAlignment: Text.AlignVCenter
                elide: Text.ElideRight
                font.family: Theme.font
                font.pixelSize: Theme.textSmall
                color: Theme.fgMuted
                text: win.hoveredCategory >= 0 ? win.categories[win.hoveredCategory].name
                    : win.results[win.hoveredEmoji >= 0 ? win.hoveredEmoji : grid.currentIndex]?.n
                      ?? win.categories[win.categoryIndex].name
            }
        }
    }
}
