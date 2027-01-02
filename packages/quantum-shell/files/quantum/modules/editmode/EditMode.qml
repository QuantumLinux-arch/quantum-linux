import QtQuick
import QtQuick.Layouts
import Quickshell
import Quickshell.Wayland
import qs.services
import qs.components
import "../personalize"

// «Editar escritorio» (clic derecho en el escritorio), como en KDE Plasma: cada parte del escritorio se marca y,
// al tocarla, aparece al lado un cuadro para cambiarla por la de otro estilo (Caelestial, Serpantium, Nimbus,
// Aurora…). El dock se arrastra arriba o abajo; los widgets se mueven libremente (los clics fuera de las partes
// pasan al escritorio) y se agregan desde la barra de arriba del editor.
PanelWindow {
    id: win

    readonly property bool fsHidden: Wm.fullscreenOn(screen)
    readonly property bool open: Shell.editMode && !fsHidden
    property real progress: 0
    visible: !fsHidden && (open || progress > 0.01)
    screen: Wm.screen
    WlrLayershell.layer: WlrLayer.Overlay
    WlrLayershell.namespace: "quantum-editmode"
    WlrLayershell.keyboardFocus: open ? WlrKeyboardFocus.OnDemand : WlrKeyboardFocus.None
    exclusionMode: ExclusionMode.Ignore
    anchors { top: true; bottom: true; left: true; right: true }
    color: "transparent"
    onOpenChanged: { fade.to = open ? 1 : 0; fade.restart(); if (open) { win.part = ""; keys.forceActiveFocus(); } }
    NumberAnimation { id: fade; target: win; property: "progress"; duration: 260; easing.type: Easing.OutCubic }
    Component.onCompleted: if (open) { fade.to = 1; fade.restart(); keys.forceActiveFocus(); }   // se crea ya abierto (LazyLoader)

    readonly property color teal: "#9FE0CC"
    readonly property color pill: Qt.rgba(0.086, 0.118, 0.118, 0.96)
    property string part: ""                     // la parte abierta: top | dock | cc | launcher | desk

    // solo las partes, el cuadro abierto y la barra del editor reciben clics: lo demás pasa al escritorio (widgets)
    mask: Region {
        item: toolbar
        Region { item: hTop.visible ? hTop : null } Region { item: hDock } Region { item: hCc } Region { item: hLauncher } Region { item: hDesk }
        Region { item: win.part !== "" ? popup : null }
    }

    Item { id: keys; focus: true; Keys.onEscapePressed: { if (win.part !== "") win.part = ""; else Shell.editMode = false; } }

    // un velo suave para que se note que estás editando
    Rectangle { anchors.fill: parent; color: Qt.rgba(0.02, 0.04, 0.05, 0.38 * win.progress) }

    // ------------------------------------------------------------ una parte marcada
    component Spot: Rectangle {
        id: sp
        property string key: ""
        property string title: ""
        property string icon: ""
        property bool empty: false                // la parte no está (p. ej. sin dock): se ve punteada
        readonly property bool on: win.part === key
        radius: 18
        color: on ? Theme.alpha(win.teal, 0.20) : ma.containsMouse ? Theme.alpha(win.teal, 0.12) : Theme.alpha(win.teal, 0.05)
        border.width: on ? 3 : 2
        border.color: Theme.alpha(win.teal, on ? 1 : ma.containsMouse ? 0.85 : 0.55)
        opacity: win.progress
        Behavior on color { ColorAnimation { duration: 160 } }
        // el borde respira para invitar a tocar
        SequentialAnimation on border.width { running: win.open && !sp.on; loops: Animation.Infinite
            NumberAnimation { to: 3; duration: 900; easing.type: Easing.InOutSine } NumberAnimation { to: 2; duration: 900; easing.type: Easing.InOutSine } }
        Rectangle {
            anchors.left: parent.left; anchors.top: parent.top; anchors.margins: 8
            width: lr.implicitWidth + 22; height: 34; radius: 17
            color: sp.on ? win.teal : win.pill
            RowLayout {
                id: lr
                anchors.centerIn: parent
                spacing: 7
                Icon { text: sp.icon; size: 18; color: sp.on ? "#0E221E" : win.teal; fill: 1 }
                Txt { text: sp.title + (sp.empty ? " · " + I18n.t("tocar para agregar") : ""); color: sp.on ? "#0E221E" : "#E8F1EE"; font.weight: Font.DemiBold }
            }
        }
        MouseArea { id: ma; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: win.part = sp.on ? "" : sp.key }
    }

    // ------------------------------------------------------------ las partes
    Spot {
        id: hTop
        key: "top"; title: I18n.t("Barra de arriba"); icon: "top_panel_open"
        empty: Parts.top === "none"
        visible: !hDock.atTop                     // con el dock arriba, ese lugar es del dock
        x: 8; y: 6; width: win.width - 16; height: 76
    }
    Spot {
        id: hDock
        key: "dock"; title: I18n.t("Dock"); icon: "dock_to_bottom"
        empty: Parts.dock === "none"
        readonly property bool atTop: Parts.dock === "quantum" && Settings.dock.position === "top"
        width: Math.min(820, win.width * 0.5); height: 104
        x: (win.width - width) / 2 + dragX
        y: (atTop ? 6 : win.height - height - 8) + dragY
        property real dragX: 0
        property real dragY: 0
        // arrastrar el dock arriba o abajo (el de Quantum; arriba solo sin otra barra arriba)
        readonly property bool canTop: Parts.dock === "quantum" && (Parts.top === "caelestial" || Parts.top === "none")
        MouseArea {
            anchors.fill: parent
            enabled: hDock.canTop
            cursorShape: pressed ? Qt.ClosedHandCursor : Qt.OpenHandCursor
            hoverEnabled: true
            property real g0: 0          // posición en la pantalla al presionar (el recuadro se mueve con el mouse)
            property bool moved: false
            onPressed: e => { g0 = mapToItem(win.contentItem, e.x, e.y).y - hDock.dragY; moved = false; }
            onPositionChanged: e => { if (!pressed) return; hDock.dragY = mapToItem(win.contentItem, e.x, e.y).y - hDock.dragY - g0 + hDock.dragY; if (Math.abs(hDock.dragY) > 12) moved = true; }
            onReleased: e => {
                if (!moved) { win.part = win.part === "dock" ? "" : "dock"; hDock.dragY = 0; return; }
                const mid = hDock.y + hDock.height / 2;
                Settings.set("dock", "position", mid < win.height / 2 ? "top" : "bottom");
                if (mid < win.height / 2 && Settings.layout.style !== "single") Settings.set("layout", "style", "single");
                hDock.dragY = 0;
            }
        }
        Behavior on y { enabled: hDock.dragY === 0; NumberAnimation { duration: 260; easing.type: Easing.OutCubic } }
        Txt {
            visible: hDock.canTop
            anchors.right: parent.right; anchors.bottom: parent.bottom; anchors.margins: 12
            text: I18n.t("Arrástralo arriba o abajo"); color: Theme.alpha("#E8F1EE", 0.7); font.pixelSize: Theme.textSmall
        }
    }
    Spot {
        id: hCc
        key: "cc"; title: I18n.t("Centro de control"); icon: "toggle_on"
        x: win.width - width - 24; y: 88; width: 240; height: 46       // chico, bajo la barra (no tapa los widgets)
    }
    Spot {
        id: hLauncher
        key: "launcher"; title: I18n.t("Menú Inicio"); icon: "apps"
        x: 150; y: win.height - height - 140; width: 300; height: 110
    }
    Spot {
        id: hDesk
        key: "desk"; title: I18n.t("Íconos"); icon: "folder"
        x: 8; y: 104; width: 130; height: Math.max(200, win.height - 470)
    }

    // ------------------------------------------------------------ la barra del editor
    Rectangle {
        id: toolbar
        anchors.horizontalCenter: parent.horizontalCenter
        y: Math.round(win.height * 0.42 - height / 2)
        width: trow.implicitWidth + 28; height: 64; radius: 32
        color: win.pill
        border.width: 1; border.color: Qt.rgba(1, 1, 1, 0.1)
        opacity: win.progress
        scale: 0.9 + 0.1 * win.progress
        RowLayout {
            id: trow
            anchors.centerIn: parent
            spacing: 10
            Icon { text: "dashboard_customize"; size: 22; color: win.teal; fill: 1 }
            Txt { text: I18n.t("Editar escritorio"); color: "#E8F1EE"; font.weight: Font.Bold; font.pixelSize: Theme.textLarge }
            Txt { text: I18n.t("Toca una parte para cambiarla · arrastra los widgets"); color: Theme.alpha("#E8F1EE", 0.6) }
            Item { width: 6 }
            TBtn { icon: "widgets"; text: I18n.t("Agregar widget"); onClicked: win.part = win.part === "widgets" ? "" : "widgets" }
            TBtn { icon: "restart_alt"; text: I18n.t("Volver al estilo"); visible: Parts.mixed; onClicked: Parts.reset() }
            TBtn { icon: "check"; text: I18n.t("Listo"); primary: true; onClicked: Shell.editMode = false }
        }
    }
    component TBtn: Rectangle {
        id: tb
        property string icon: ""
        property string text: ""
        property bool primary: false
        signal clicked
        implicitWidth: tbr.implicitWidth + 26; implicitHeight: 42; radius: 21
        color: primary ? (tba.containsMouse ? Qt.lighter(win.teal, 1.08) : win.teal) : (tba.containsMouse ? Qt.rgba(1, 1, 1, 0.14) : Qt.rgba(1, 1, 1, 0.07))
        RowLayout {
            id: tbr
            anchors.centerIn: parent
            spacing: 7
            Icon { text: tb.icon; size: 18; color: tb.primary ? "#0E221E" : "#E8F1EE" }
            Txt { text: tb.text; color: tb.primary ? "#0E221E" : "#E8F1EE"; font.weight: Font.DemiBold }
        }
        MouseArea { id: tba; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: tb.clicked() }
    }

    // ------------------------------------------------------------ el cuadro de una parte
    // opción = una tarjeta chica con nombre; la elegida en verde agua
    component Opt: Rectangle {
        id: op
        property string label: ""
        property string sub: ""
        property bool on: false
        signal picked
        implicitWidth: Math.max(130, ol.implicitWidth + 30); implicitHeight: sub ? 64 : 48; radius: 16
        color: on ? win.teal : oa.containsMouse ? Qt.rgba(1, 1, 1, 0.12) : Qt.rgba(1, 1, 1, 0.06)
        border.width: on ? 0 : 1; border.color: Qt.rgba(1, 1, 1, 0.1)
        scale: oa.pressed ? 0.95 : 1
        Behavior on scale { NumberAnimation { duration: 120 } }
        Behavior on color { ColorAnimation { duration: 160 } }
        ColumnLayout {
            id: ol
            anchors.centerIn: parent
            spacing: 1
            Txt { Layout.alignment: Qt.AlignHCenter; text: op.label; color: op.on ? "#0E221E" : "#E8F1EE"; font.weight: Font.DemiBold }
            Txt { visible: op.sub !== ""; Layout.alignment: Qt.AlignHCenter; text: op.sub; color: op.on ? "#1D4A40" : Theme.alpha("#E8F1EE", 0.55); font.pixelSize: Theme.textSmall }
        }
        MouseArea { id: oa; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: { op.picked(); Sounds.play("nimbus-tab"); } }
    }

    Rectangle {
        id: popup
        visible: win.part !== ""
        width: Math.min(win.width - 40, Math.max(420, body.implicitWidth + 40)); height: body.implicitHeight + 40
        radius: 26
        color: win.pill
        border.width: 1; border.color: Qt.rgba(1, 1, 1, 0.12)
        // al lado de la parte tocada (sin salirse de la pantalla)
        readonly property Item anchorItem: ({ top: hTop, dock: hDock, cc: hCc, launcher: hLauncher, desk: hDesk, widgets: toolbar })[win.part] ?? toolbar
        x: {
            const a = anchorItem;
            let px = win.part === "desk" ? a.x + a.width + 14 : win.part === "cc" ? a.x + a.width - width : a.x + a.width / 2 - width / 2;
            return Math.max(20, Math.min(win.width - width - 20, px));
        }
        y: {
            const a = anchorItem;
            let py = win.part === "dock" && !hDock.atTop ? a.y - height - 14 : win.part === "desk" ? a.y : win.part === "launcher" ? a.y - height - 14 : a.y + a.height + 14;
            return Math.max(20, Math.min(win.height - height - 20, py));
        }
        scale: visible ? 1 : 0.9
        Behavior on scale { NumberAnimation { duration: 220; easing.type: Easing.OutBack } }
        MouseArea { anchors.fill: parent }       // los clics dentro no lo cierran

        ColumnLayout {
            id: body
            x: 20; y: 20
            width: popup.width - 40
            spacing: 14

            // --- barra de arriba
            ColumnLayout {
                visible: win.part === "top"
                spacing: 10
                Txt { text: I18n.t("Barra de arriba"); color: "#E8F1EE"; font.weight: Font.Bold; font.pixelSize: Theme.textLarge }
                Flow {
                    Layout.preferredWidth: 760; spacing: 10
                    Repeater {
                        model: [{ v: "caelestial", t: "Caelestial", s: I18n.t("Barra y paneles") }, { v: "nimbus", t: "Nimbus", s: I18n.t("Píldoras") },
                                { v: "serpantium", t: "Serpantium", s: I18n.t("Píldoras rosadas") }, { v: "aurora", t: "Aurora", s: I18n.t("Barra de menú") },
                                { v: "none", t: I18n.t("Ninguna"), s: I18n.t("Sin barra") }]
                        Opt { required property var modelData; label: modelData.t; sub: modelData.s; on: Parts.top === modelData.v
                              onPicked: Settings.setUi("mixTop", modelData.v === Settings.ui.shell ? "" : modelData.v) }
                    }
                }
            }
            // --- dock
            ColumnLayout {
                visible: win.part === "dock"
                spacing: 10
                Txt { text: I18n.t("Dock"); color: "#E8F1EE"; font.weight: Font.Bold; font.pixelSize: Theme.textLarge }
                Flow {
                    Layout.preferredWidth: 760; spacing: 10
                    Repeater {
                        model: [{ v: "quantum", t: I18n.t("Dock de Quantum"), s: I18n.t("Con tus apps y botones") }, { v: "aurora", t: I18n.t("Dock de Aurora"), s: I18n.t("De cristal, con aumento") },
                                { v: "none", t: I18n.t("Ninguno"), s: I18n.t("Sin dock") }]
                        Opt { required property var modelData; label: modelData.t; sub: modelData.s; on: Parts.dock === modelData.v; onPicked: Settings.setUi("mixDock", modelData.v) }
                    }
                }
                Txt { visible: Parts.dock === "quantum"; text: I18n.t("Qué aparece en el dock (toca para mostrar u ocultar, arrastra para ordenar)"); color: Theme.alpha("#E8F1EE", 0.7) }
                OrderChips { visible: Parts.dock === "quantum"; Layout.preferredWidth: 760 }
            }
            // --- centro de control
            ColumnLayout {
                visible: win.part === "cc"
                spacing: 10
                Txt { text: I18n.t("Centro de control"); color: "#E8F1EE"; font.weight: Font.Bold; font.pixelSize: Theme.textLarge }
                Row {
                    spacing: 10
                    Opt { label: I18n.t("De Quantum"); sub: I18n.t("Tarjetas y notificaciones"); on: Parts.cc === "quantum"; onPicked: Settings.setUi("mixCc", "quantum") }
                    Opt { label: I18n.t("De Aurora"); sub: I18n.t("Como el de macOS"); on: Parts.cc === "aurora"; onPicked: Settings.setUi("mixCc", "aurora") }
                }
                TBtn { icon: "visibility"; text: I18n.t("Verlo"); onClicked: { Shell.editMode = false; Shell.toggleControlCenter(); } }
            }
            // --- menú Inicio
            ColumnLayout {
                visible: win.part === "launcher"
                spacing: 10
                Txt { text: I18n.t("Menú Inicio"); color: "#E8F1EE"; font.weight: Font.Bold; font.pixelSize: Theme.textLarge }
                Flow {
                    Layout.preferredWidth: 760; spacing: 10
                    Repeater {
                        model: [{ v: "quantum", t: "Quantum" }, { v: "windows", t: I18n.t("Como Windows") }, { v: "full", t: I18n.t("Pantalla completa") },
                                { v: "spotlight", t: I18n.t("Barra de búsqueda") }, { v: "side", t: I18n.t("Panel lateral") }, { v: "top", t: I18n.t("Desde arriba") }]
                        Opt { required property var modelData; label: modelData.t; on: Parts.launcher === "quantum" && (Settings.layout.launcher || "quantum") === modelData.v
                              onPicked: Settings.setMany({ layout: { launcher: modelData.v }, ui: { mixLauncher: "quantum" } }) }
                    }
                    Opt { label: I18n.t("Spotlight de Aurora"); on: Parts.launcher === "aurora"; onPicked: Settings.setUi("mixLauncher", "aurora") }
                }
                TBtn { icon: "visibility"; text: I18n.t("Verlo"); onClicked: { Shell.editMode = false; Shell.toggleLauncher(false); } }
            }
            // --- íconos del escritorio
            ColumnLayout {
                visible: win.part === "desk"
                spacing: 10
                Txt { text: I18n.t("Íconos del escritorio"); color: "#E8F1EE"; font.weight: Font.Bold; font.pixelSize: Theme.textLarge }
                Row {
                    spacing: 10
                    Opt { label: I18n.t("De Quantum"); on: Parts.desk === "quantum" && Desktop.enabled; onPicked: Settings.setMany({ ui: { mixDesk: "quantum" }, appearance: { desktopIcons: true } }) }
                    Opt { label: I18n.t("De Aurora"); on: Parts.desk === "aurora"; onPicked: Settings.setUi("mixDesk", "aurora") }
                    Opt { label: I18n.t("Ocultos"); on: Parts.desk === "quantum" && !Desktop.enabled; onPicked: Settings.setMany({ ui: { mixDesk: "quantum" }, appearance: { desktopIcons: false } }) }
                }
            }
            // --- agregar widget
            ColumnLayout {
                visible: win.part === "widgets"
                spacing: 10
                Txt { text: I18n.t("Agregar widget"); color: "#E8F1EE"; font.weight: Font.Bold; font.pixelSize: Theme.textLarge }
                Txt { text: I18n.t("Aparece en el centro: después arrástralo donde quieras."); color: Theme.alpha("#E8F1EE", 0.7) }
                Row {
                    spacing: 10
                    Repeater {
                        model: [{ type: "clock", t: I18n.t("Reloj") }, { type: "weather", t: I18n.t("Clima") }, { type: "notes", t: I18n.t("Notas") }, { type: "sysmon", t: I18n.t("Uso del PC") }]
                        Opt { required property var modelData; label: modelData.t
                              onPicked: { const l = (Settings.appearance.desktopWidgets ?? []).slice();
                                          l.push({ id: modelData.type + Date.now(), type: modelData.type, x: 0.42, y: 0.62, text: "" });   // bajo la barra del editor
                                          Settings.set("appearance", "desktopWidgets", l); win.part = ""; } }
                    }
                }
            }
        }
    }
}
