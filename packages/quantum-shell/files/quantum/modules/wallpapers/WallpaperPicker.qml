import QtQuick
import QtQuick.Layouts
import Quickshell
import Quickshell.Io
import Quickshell.Wayland
import qs.services
import qs.components

// Selector de fondos (Super + W): una tira flotante sobre la barra de tareas con
// los fondos de Quantum y de tu carpeta Imágenes/Fondos, más claro/oscuro y
// colores del fondo. Elegir uno cambia todo el sistema al instante.
PanelWindow {
    id: win

    readonly property bool open: Shell.wallpapersOpen
    property real progress: 0
    property var walls: []

    visible: open || progress > 0.001
    screen: Wm.screen
    WlrLayershell.layer: WlrLayer.Overlay
    WlrLayershell.namespace: "quantum-wallpapers"
    WlrLayershell.keyboardFocus: open ? WlrKeyboardFocus.OnDemand : WlrKeyboardFocus.None
    anchors { top: true; bottom: true; left: true; right: true }
    exclusionMode: ExclusionMode.Normal
    color: "transparent"

    onOpenChanged: {
        anim.to = open ? 1 : 0;
        anim.duration = open ? 420 : 190;
        anim.easing.type = open ? Easing.OutBack : Easing.InCubic;
        anim.restart();
        if (open) lister.running = true;
    }
    NumberAnimation { id: anim; target: win; property: "progress"; easing.overshoot: 1.15 }

    readonly property string current: Settings.appearance.wallpaper
    readonly property string sysDir: "/usr/share/backgrounds/quantum"
    readonly property var custom: Settings.appearance.customWallpapers ?? []
    onCustomChanged: if (open) lister.running = true

    // fondos del sistema + ~/Imágenes/Fondos (si existe) + los propios que elegiste (quedan guardados)
    Process {
        id: lister
        // primero tus fondos propios, después los de Quantum
        command: ["bash", "-c", Settings.wallListScript, "bash"].concat(win.custom).concat([win.sysDir, Quickshell.env("QUANTUM_WALLPAPERS") || "/usr/share/backgrounds/quantum",
                  (Quickshell.env("QUANTUM_WALLPAPERS") || "/usr/share/backgrounds/quantum") + "/animados",
                  Quickshell.env("HOME") + "/Imágenes/Fondos", Quickshell.env("HOME") + "/Pictures/Wallpapers"])
        stdout: StdioCollector {
            onStreamFinished: win.walls = text.trim().split("\n").filter(s => s.length)
        }
    }

    function thumb(path: string): string {
        // miniatura pre-generada si existe (thumbs/<nombre>.jpg), si no la imagen misma
        const dir = path.substring(0, path.lastIndexOf("/"));
        const name = path.substring(path.lastIndexOf("/") + 1).replace(/\.[^.]+$/, "");
        return "file://" + dir + "/thumbs/" + name + ".jpg";
    }

    MouseArea {
        anchors.fill: parent
        enabled: win.open
        onClicked: Shell.wallpapersOpen = false
    }

    Card {
        id: card
        anchors.horizontalCenter: parent.horizontalCenter
        anchors.bottom: parent.bottom
        anchors.bottomMargin: 80
        width: Math.min(parent.width - 40, Math.max(640, row.implicitWidth + 48))
        height: 228
        color: Theme.alpha(Theme.surface, 0.94)
        opacity: Math.min(1, win.progress * 1.4)
        scale: 0.94 + 0.06 * win.progress
        transformOrigin: Item.Bottom
        transform: Translate { y: (1 - win.progress) * 40 }
        focus: win.open
        Keys.onEscapePressed: Shell.wallpapersOpen = false
        // flechas: de a un fondo
        Keys.onLeftPressed: strip.scrollBy(-254)
        Keys.onRightPressed: strip.scrollBy(254)

        MouseArea { anchors.fill: parent }
        // avisos de que hay más fondos a los lados (degradados en los bordes de la tira)
        Rectangle {
            z: 2; x: 18; width: 46; y: card.height - 18 - 140 - 6; height: 152
            visible: strip.contentX > 4
            gradient: Gradient { orientation: Gradient.Horizontal
                GradientStop { position: 0; color: Theme.alpha(Theme.surface, 0.95) } GradientStop { position: 1; color: "transparent" } }
        }
        Rectangle {
            z: 2; x: card.width - 18 - 46; width: 46; y: card.height - 18 - 140 - 6; height: 152
            visible: strip.contentX < strip.maxX - 4
            gradient: Gradient { orientation: Gradient.Horizontal
                GradientStop { position: 0; color: "transparent" } GradientStop { position: 1; color: Theme.alpha(Theme.surface, 0.95) } }
        }

        ColumnLayout {
            anchors.fill: parent
            anchors.margins: 18
            spacing: 14

            RowLayout {
                Layout.fillWidth: true
                spacing: 10
                Icon { text: "wallpaper"; size: 22; fill: 1; color: Theme.primary }
                Txt { text: I18n.t("Fondo de pantalla"); font.weight: Font.Bold; font.pixelSize: Theme.textLarge }
                Item { Layout.fillWidth: true }
                // claro / oscuro
                Rectangle {
                    implicitWidth: modeRow.implicitWidth + 24; implicitHeight: 36; radius: 18
                    color: Theme.surfaceHigh
                    RowLayout {
                        id: modeRow
                        anchors.centerIn: parent
                        spacing: 4
                        Repeater {
                            model: [{ m: "dark", i: "dark_mode", t: I18n.t("Oscuro") }, { m: "light", i: "light_mode", t: I18n.t("Claro") }]
                            Rectangle {
                                required property var modelData
                                readonly property bool on: Settings.appearance.mode === modelData.m
                                implicitWidth: mr.implicitWidth + 20; implicitHeight: 28; radius: 14
                                color: on ? Theme.primaryContainer : "transparent"
                                Behavior on color { ColorAnimation { duration: Theme.animFast } }
                                RowLayout {
                                    id: mr
                                    anchors.centerIn: parent
                                    spacing: 6
                                    Icon { text: modelData.i; size: 16; fill: parent.parent.on ? 1 : 0; color: parent.parent.on ? Theme.primaryContainerFg : Theme.fg }
                                    Txt { text: modelData.t; font.pixelSize: Theme.textSmall; font.weight: Font.DemiBold; color: parent.parent.on ? Theme.primaryContainerFg : Theme.fg }
                                }
                                MouseArea { anchors.fill: parent; cursorShape: Qt.PointingHandCursor; onClicked: Settings.set("appearance", "mode", modelData.m) }
                            }
                        }
                    }
                }
                // colores del fondo
                Rectangle {
                    readonly property bool on: Settings.appearance.dynamicColors
                    implicitWidth: dynRow.implicitWidth + 24; implicitHeight: 36; radius: 18
                    color: on ? Theme.alpha(Theme.primary, 0.18) : Theme.surfaceHigh
                    border.width: on ? 1 : 0
                    border.color: Theme.alpha(Theme.primary, 0.5)
                    RowLayout {
                        id: dynRow
                        anchors.centerIn: parent
                        spacing: 6
                        Icon { text: "palette"; size: 16; fill: parent.parent.on ? 1 : 0; color: parent.parent.on ? Theme.primary : Theme.fg }
                        Txt { text: I18n.t("Colores del fondo"); font.pixelSize: Theme.textSmall; font.weight: Font.DemiBold }
                    }
                    MouseArea { anchors.fill: parent; cursorShape: Qt.PointingHandCursor; onClicked: Settings.set("appearance", "dynamicColors", !parent.on) }
                }
            }

            // miniaturas: se arrastran, o se deslizan con la ruedita del mouse / dos dedos en el touchpad
            Flickable {
                id: strip
                Layout.fillWidth: true
                Layout.fillHeight: true
                contentWidth: row.implicitWidth
                clip: true
                boundsBehavior: Flickable.StopAtBounds
                readonly property real maxX: Math.max(0, contentWidth - width)
                // destino del desplazamiento suave (la rueda acumula: varios giros seguidos avanzan más)
                property real goal: 0
                function scrollBy(dx: real): void { touched = true; scrollTo((slide.running ? goal : contentX) + dx); }
                function scrollTo(x: real): void {
                    goal = Math.max(0, Math.min(maxX, x));
                    slide.stop(); slide.to = goal; slide.start();
                }
                NumberAnimation { id: slide; target: strip; property: "contentX"; duration: 320; easing.type: Easing.OutCubic }
                onMovementStarted: { slide.stop(); touched = true; }
                // mientras no la muevas, se mantiene centrada en el fondo actual (la lista y las miniaturas cargan después)
                property bool touched: false
                onContentWidthChanged: if (win.open && !touched) showCurrent()
                WheelHandler {
                    target: null
                    acceptedDevices: PointerDevice.Mouse | PointerDevice.TouchPad
                    onWheel: ev => {
                        // touchpad: píxeles exactos (horizontal o vertical); mouse: cada muesca avanza ~un fondo
                        const px = ev.pixelDelta.x || ev.pixelDelta.y;
                        if (px) { strip.touched = true; slide.stop(); strip.contentX = Math.max(0, Math.min(strip.maxX, strip.contentX - px * 1.4)); strip.goal = strip.contentX; }
                        else strip.scrollBy(-(ev.angleDelta.y || ev.angleDelta.x) / 120 * 254);
                    }
                }
                // al abrir: centrar el fondo que tienes puesto
                Connections {
                    target: win
                    function onWallsChanged(): void { Qt.callLater(strip.showCurrent); }
                    function onOpenChanged(): void { if (win.open) { strip.touched = false; Qt.callLater(strip.showCurrent); } }
                }
                // qs -c quantum ipc call wallpapers scroll 254   (lo mismo que un giro de la rueda; sirve para grabar videos)
                IpcHandler {
                    target: "wallpapers"
                    function scroll(dx: real): void { strip.scrollBy(dx); }
                }
                function showCurrent(): void {
                    const i = win.current === "quantum:live" ? -1 : win.walls.indexOf(win.current);
                    const x = (i + 1) * 254 + 120 - width / 2;
                    slide.stop(); contentX = Math.max(0, Math.min(maxX, x)); goal = contentX;
                }
                Row {
                    id: row
                    spacing: 14
                    // Fondo vivo: el átomo de Quantum animado
                    Rectangle {
                        id: liveTile
                        readonly property bool on: Settings.appearance.wallpaper === "quantum:live"
                        width: 240; height: 140; radius: 18
                        color: "#0B0820"
                        border.width: on ? 3 : 0
                        border.color: Theme.primary
                        clip: true
                        opacity: Math.min(1, Math.max(0, win.progress * 3))
                        scale: (liveArea.containsMouse ? 1.05 : 1) * (0.9 + 0.1 * Math.min(1, win.progress))
                        Behavior on scale { NumberAnimation { duration: 180; easing.type: Easing.OutCubic } }
                        LiveWallpaper { anchors.fill: parent; anchors.margins: liveTile.on ? 3 : 0; running: win.open }
                        Rectangle {
                            anchors.left: parent.left; anchors.bottom: parent.bottom; anchors.margins: 8
                            width: liveT.implicitWidth + 16; height: 24; radius: 12
                            color: Qt.rgba(0, 0, 0, 0.55)
                            Txt { id: liveT; anchors.centerIn: parent; text: I18n.t("Fondo vivo"); font.pixelSize: Theme.textSmall; font.weight: Font.Bold; color: "white" }
                        }
                        MouseArea {
                            id: liveArea
                            anchors.fill: parent
                            hoverEnabled: true
                            cursorShape: Qt.PointingHandCursor
                            onClicked: Settings.set("appearance", "wallpaper", "quantum:live")
                        }
                    }
                    Repeater {
                        model: win.walls
                        Rectangle {
                            id: tile
                            required property string modelData
                            required property int index
                            readonly property bool on: modelData === win.current
                            width: 240; height: 140; radius: 18
                            color: Theme.surfaceHigh
                            border.width: on ? 3 : 0
                            border.color: Theme.primary
                            clip: true
                            // entrada escalonada (solo los primeros: con muchos fondos, los del final quedaban invisibles)
                            opacity: Math.min(1, Math.max(0, win.progress * 3 - Math.min(index, 8) * 0.25))
                            scale: (tileArea.containsMouse ? 1.05 : 1) * (0.9 + 0.1 * Math.min(1, win.progress))
                            Behavior on scale { NumberAnimation { duration: 180; easing.type: Easing.OutCubic } }
                            Image {
                                id: th
                                anchors.fill: parent
                                anchors.margins: tile.on ? 3 : 0
                                source: win.thumb(tile.modelData)
                                sourceSize: Qt.size(480, 280)
                                fillMode: Image.PreserveAspectCrop
                                asynchronous: true
                                onStatusChanged: if (status === Image.Error) source = Settings.wallThumbFallback(tile.modelData)
                            }
                            Rectangle {
                                visible: Settings.isAnimated(tile.modelData)
                                anchors.left: parent.left; anchors.bottom: parent.bottom; anchors.margins: 10
                                width: 30; height: 30; radius: 15; color: Qt.rgba(0, 0, 0, 0.55)
                                Icon { anchors.centerIn: parent; text: "play_circle"; size: 20; fill: 1; color: "white" }
                            }
                            Rectangle {
                                visible: tile.on
                                anchors.right: parent.right; anchors.top: parent.top; anchors.margins: 10
                                width: 30; height: 30; radius: 15; color: Theme.primary
                                Icon { anchors.centerIn: parent; text: "check"; size: 20; color: Theme.primaryFg }
                            }
                            MouseArea {
                                id: tileArea
                                anchors.fill: parent
                                hoverEnabled: true
                                cursorShape: Qt.PointingHandCursor
                                onClicked: Settings.set("appearance", "wallpaper", tile.modelData)
                            }
                            // los fondos propios se pueden quitar de la lista (el archivo no se borra)
                            Rectangle {
                                readonly property bool mine: win.custom.indexOf(tile.modelData) >= 0
                                visible: mine && !tile.on && (tileArea.containsMouse || rmArea.containsMouse)
                                anchors.right: parent.right; anchors.top: parent.top; anchors.margins: 10
                                width: 30; height: 30; radius: 15
                                color: rmArea.containsMouse ? Theme.error : Qt.rgba(0, 0, 0, 0.6)
                                Icon { anchors.centerIn: parent; text: "close"; size: 18; color: "white" }
                                MouseArea {
                                    id: rmArea
                                    anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor
                                    onClicked: Settings.forgetWallpaper(tile.modelData)
                                }
                            }
                        }
                    }
                }
            }
        }
    }
}
