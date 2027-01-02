import QtQuick
import QtQuick.Layouts
import Quickshell
import Quickshell.Wayland
import qs.services
import qs.components

// Barra superior: app activa | bandeja, estado, hora y apagado. Flotante (secciones
// sueltas) o pegada (franja completa), según Personalizar. Con el modo «una sola
// barra» no se muestra: todo va en la barra de tareas (Dock.qml).
Variants {
    model: Wm.screens

    PanelWindow {
        id: bar

        required property ShellScreen modelData

        readonly property bool floating: Settings.layout.topBar.floating
        // Ocultar automáticamente: se asoma al llevar el mouse al borde de arriba (las ventanas usan toda la altura)
        readonly property bool autohide: Settings.layout.topBar.autohide ?? false
        property bool hovering: false
        readonly property bool revealed: !autohide || hovering || Shell.controlCenterOpen || Shell.dashboardOpen
        // transparencia elegida (0 = invisible) o la del vidrio
        readonly property real bgOpacity: (Settings.layout.topBar.opacity ?? -1) >= 0 ? Settings.layout.topBar.opacity : Theme.glassOpacity("bar")

        // Variants difiere la destrucción hasta el final del evento.
        readonly property bool hasOutput: Wm.screens.includes(modelData)
        screen: hasOutput ? modelData : null
        visible: hasOutput && Settings.layout.style !== "single" && Settings.dock.position !== "top"
        readonly property bool fsHidden: Wm.fullscreenOn(screen)
        contentItem.opacity: fsHidden ? 0 : 1
        WlrLayershell.layer: WlrLayer.Top
        WlrLayershell.namespace: "quantum-bar"
        anchors { top: true; left: true; right: true }
        implicitHeight: floating ? 54 : 46
        // La reserva NO cambia con la pantalla completa: si se soltaba, el área de trabajo cambiaba y Wayfire le
        // quitaba la pantalla completa a la ventana maximizada (F11 o videos que no volvían a pantalla completa).
        exclusiveZone: autohide ? 0 : implicitHeight
        color: "transparent"
        mask: Region { item: bar.fsHidden ? null : bar.revealed ? fullArea : peek }
        Item { id: fullArea; anchors.fill: parent }
        // franja invisible de 3 px arriba para asomar la barra oculta
        Item {
            id: peek
            anchors.left: parent.left; anchors.right: parent.right; anchors.top: parent.top
            height: 3
            HoverHandler { enabled: !bar.fsHidden; onHoveredChanged: if (hovered) { bar.hovering = true; hideTimer.interval = 1500; hideTimer.restart(); } }
        }
        // franja invisible de 4 px al centro arriba: sustituye el PanelWindow de DashboardZone cuando la barra está visible
        Item {
            anchors.horizontalCenter: parent.horizontalCenter
            anchors.top: parent.top
            width: Math.min(700, bar.width - 40)
            height: 4
            HoverHandler {
                enabled: !bar.fsHidden && !bar.autohide
                onHoveredChanged: {
                    Shell.dashboardZoneHovered = hovered;
                    if (hovered) dashHoverDelay.restart(); else dashHoverDelay.stop();
                }
            }
            Timer {
                id: dashHoverDelay
                interval: 250
                onTriggered: if (!bar.fsHidden) Shell.hoverDashboard()
            }
        }
        Timer { id: hideTimer; interval: 700; onTriggered: bar.hovering = false }

        Item {
            id: content
            anchors.fill: parent
            opacity: bar.revealed ? 1 : 0
            Behavior on opacity { NumberAnimation { duration: Theme.anim } }
            transform: Translate {
                y: bar.revealed ? 0 : -(bar.implicitHeight + 6)
                Behavior on y { NumberAnimation { duration: Theme.anim; easing.type: Easing.OutCubic } }
            }
            HoverHandler {
                enabled: !bar.fsHidden && bar.autohide
                onHoveredChanged: { if (hovered) { hideTimer.stop(); bar.hovering = true; } else { hideTimer.interval = 700; hideTimer.restart(); } }
            }

        // franja completa (modo pegada)
        Rectangle {
            anchors.fill: parent
            visible: !bar.floating
            color: Theme.alpha(Theme.panelBase, bar.bgOpacity)
            Rectangle { anchors.bottom: parent.bottom; width: parent.width; height: 1; color: Theme.alpha(Theme.fg, 0.08 * Math.min(1, bar.bgOpacity * 2)) }
        }

        component Section: Card {
            radius: height / 2
            color: bar.floating ? Theme.alpha(Theme.panelBase, bar.bgOpacity) : "transparent"
            border.width: bar.floating && bar.bgOpacity > 0.05 ? 1 : 0
            implicitHeight: 42
            implicitWidth: row.implicitWidth + 12
            default property alias content: row.data
            RowLayout {
                id: row
                anchors.centerIn: parent
                spacing: 4
            }
        }

        // Izquierda: botón compacto de panel/ventanas (solo icono; el nombre de la app
        // ya está en la barra de título y en la barra de tareas, no se repite aquí).
        Rectangle {
            id: activeApp
            readonly property var win: Wm.active && !Wm.active.minimized ? Wm.active : null
            readonly property string appLabel: win ? Wm.nameFor(win.appId) : I18n.t("Quantum")
            visible: Settings.layout.topBar.showApp
            anchors.left: parent.left
            anchors.leftMargin: bar.floating ? 10 : 6
            anchors.verticalCenter: parent.verticalCenter
            anchors.verticalCenterOffset: bar.floating ? 3 : 0
            implicitWidth: 42
            implicitHeight: 42
            radius: width / 2
            color: bar.floating ? Theme.alpha(Theme.panelBase, bar.bgOpacity) : "transparent"
            border.width: activeFocus ? 2 : (bar.floating && bar.bgOpacity > 0.05 ? 1 : 0)
            border.color: activeFocus ? Theme.primary
                        : appArea.containsMouse ? Theme.alpha(Theme.primary, 0.55) : Theme.alpha(Theme.fg, 0.08)
            activeFocusOnTab: true
            Accessible.role: Accessible.Button
            Accessible.name: activeApp.win
                ? I18n.t("Ventana activa: ") + activeApp.appLabel + I18n.t(". Abrir panel de ventanas")
                : I18n.t("Quantum: abrir panel")
            Keys.onReturnPressed: Shell.toggleDashboard()
            Keys.onSpacePressed: Shell.toggleDashboard()
            Item {
                anchors.centerIn: parent
                width: 26
                height: 26
                Image {
                    anchors.fill: parent
                    visible: !activeApp.win
                    source: Quickshell.shellDir + "/assets/quantum-mark.svg"
                    sourceSize: Qt.size(52, 52)
                }
                AppIcon {
                    anchors.fill: parent
                    visible: !!activeApp.win
                    size: 22
                    name: activeApp.win ? Wm.iconFor(activeApp.win.appId) : ""
                }
            }
            MouseArea {
                id: appArea
                anchors.fill: parent
                hoverEnabled: true
                cursorShape: Qt.PointingHandCursor
                onClicked: Shell.toggleDashboard()
            }
        }

        // Derecha: bandeja, estado, hora, notificaciones y apagado
        Section {
            anchors.right: parent.right
            anchors.rightMargin: bar.floating ? 10 : 6
            anchors.verticalCenter: parent.verticalCenter
            anchors.verticalCenterOffset: bar.floating ? 3 : 0
            SystemArea { window: bar; compact: bar.width < 1300 }
        }
        }
    }
}
