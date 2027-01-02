import QtQuick
import QtQuick.Layouts
import QtQuick.Effects
import Quickshell
import Quickshell.Wayland
import Quickshell.Widgets
import qs.services
import qs.components

// Nimbus: tres píldoras flotantes arriba. La del centro se estira como una gota y se vuelve el panel
// (Hoy, Sistema, Acerca de, Música). Al iniciar sesión las píldoras caen una a una.
PanelWindow {
    id: win

    screen: Wm.firstScreen
    WlrLayershell.namespace: "quantum-bar"
    WlrLayershell.layer: WlrLayer.Top
    WlrLayershell.keyboardFocus: !fsHidden && Nimbus.open ? WlrKeyboardFocus.OnDemand : WlrKeyboardFocus.None
    anchors { top: true; left: true; right: true }
    implicitHeight: 700
    // La reserva NO cambia con la pantalla completa: si se soltaba, el área de trabajo cambiaba y Wayfire le
    // quitaba la pantalla completa a la ventana maximizada (F11 o videos que no volvían a pantalla completa).
    exclusiveZone: autohide ? 0 : Nimbus.pillH + 22
    // Esconder mientras usas una ventana (Personalizar → Barra de tareas, #53, #107): las píldoras suben y la
    // franja no se reserva; vuelven en el escritorio vacío, al abrir la gota o al llevar el mouse arriba.
    readonly property bool autohide: Settings.layout.topBar.nimbusHide ?? false
    property bool hovering: false
    readonly property bool tucked: autohide && !!Wm.active && !Wm.active.minimized
                                   && Wm.active.screens.includes(screen) && !hovering && !Nimbus.open
    readonly property var kept: Settings.layout.topBar.nimbusKeep ?? []
    function hidePill(pillId: string): bool {
        return tucked && !kept.includes(pillId);
    }
    component PillSlide: NumberAnimation {
        required property bool hiding
        duration: hiding ? 220 : 380
        easing.type: hiding ? Easing.InCubic : Easing.OutBack
    }
    Timer { id: hideTimer; interval: 700; onTriggered: win.hovering = false }
    color: "transparent"
    readonly property bool fsHidden: Wm.fullscreenOn(screen)
    onFsHiddenChanged: if (fsHidden) Nimbus.close()
    contentItem.opacity: fsHidden ? 0 : 1
    // abierto: toda la franja recibe clics (un clic fuera del panel lo cierra); cerrado, solo las píldoras
    mask: Region {
        item: win.fsHidden ? null : Nimbus.open ? catcher : win.tucked ? peek : null
        Region { item: win.fsHidden || left.hiding ? null : left }
        Region { item: win.fsHidden || blob.hiding ? null : blob }
        Region { item: win.fsHidden || right.hiding ? null : right }
    }

    // ------------------------------------------------------------ entrada al iniciar sesión
    property real e0: Nimbus.entered ? 1 : 0
    property real e1: Nimbus.entered ? 1 : 0
    property real e2: Nimbus.entered ? 1 : 0
    SequentialAnimation {
        running: !Nimbus.entered
        PauseAnimation { duration: 450 }
        ParallelAnimation {
            NumberAnimation { target: win; property: "e0"; to: 1; duration: 700; easing.type: Easing.OutBack; easing.overshoot: 1.4 }
            SequentialAnimation { PauseAnimation { duration: 130 }
                NumberAnimation { target: win; property: "e1"; to: 1; duration: 700; easing.type: Easing.OutBack; easing.overshoot: 1.4 } }
            SequentialAnimation { PauseAnimation { duration: 260 }
                NumberAnimation { target: win; property: "e2"; to: 1; duration: 700; easing.type: Easing.OutBack; easing.overshoot: 1.4 } }
        }
        ScriptAction { script: Nimbus.entered = true }
    }

    MouseArea { id: catcher; anchors.fill: parent; onClicked: Nimbus.close() }
    // franja invisible de 3 px arriba para asomar las píldoras escondidas
    Item {
        id: peek
        anchors.left: parent.left; anchors.right: parent.right; anchors.top: parent.top
        height: 3
        HoverHandler { enabled: !win.fsHidden; onHoveredChanged: if (hovered) { win.hovering = true; hideTimer.interval = 1500; hideTimer.restart(); } }
    }
    // con el mouse sobre la franja de las píldoras no se esconden (no se come los clics)
    Item {
        anchors.left: parent.left; anchors.right: parent.right; anchors.top: parent.top
        height: Nimbus.pillH + 28
        HoverHandler {
            enabled: !win.fsHidden && win.autohide
            onHoveredChanged: {
                if (hovered && !win.tucked) {
                    hideTimer.stop();
                    win.hovering = true;
                } else if (!hovered && win.hovering) {
                    hideTimer.interval = 700;
                    hideTimer.restart();
                }
            }
        }
    }
    Shortcut { sequence: "Escape"; enabled: Nimbus.open; onActivated: Nimbus.close() }

    component Pill: Rectangle {
        id: pl
        required property string pillId
        readonly property bool hiding: win.hidePill(pillId)
        property real enter: 1
        height: Nimbus.pillH
        radius: 18
        color: Nimbus.bg
        y: hiding ? -(Nimbus.pillH + 36) : 14
        Behavior on y { PillSlide { hiding: pl.hiding } }
        opacity: enter
        // gelatina: con el mouse encima la píldora se estira y se inclina hacia él; al soltarla vuelve con un rebote
        readonly property real jx: jh.hovered ? Math.max(-1, Math.min(1, jh.point.position.x / Math.max(1, width) * 2 - 1)) : 0
        readonly property real jy: jh.hovered ? Math.max(-1, Math.min(1, jh.point.position.y / Math.max(1, height) * 2 - 1)) : 0
        property real sx: 1 + Math.abs(jx) * 0.035 - (press.active ? 0.03 : 0)
        property real sy: 1 + Math.abs(jy) * 0.05 - Math.abs(jx) * 0.025 - (press.active ? 0.07 : 0)
        property real tx: jx * 5
        property real ty: jy * 3
        Behavior on sx { SpringAnimation { spring: 4.5; damping: 0.16; epsilon: 0.001 } }
        Behavior on sy { SpringAnimation { spring: 4.5; damping: 0.16; epsilon: 0.001 } }
        Behavior on tx { SpringAnimation { spring: 3.5; damping: 0.2; epsilon: 0.05 } }
        Behavior on ty { SpringAnimation { spring: 3.5; damping: 0.2; epsilon: 0.05 } }
        transform: [
            Translate { y: -(1 - pl.enter) * 90 },
            Scale { origin.x: pl.width / 2; origin.y: pl.height / 2; xScale: pl.sx; yScale: pl.sy },
            Translate { x: pl.tx; y: pl.ty }
        ]
        HoverHandler { id: jh }
        PointHandler { id: press; acceptedButtons: Qt.LeftButton }
        NimbusRipple { radius: pl.radius }
        layer.enabled: true
        layer.effect: MultiEffect { shadowEnabled: true; shadowBlur: 0.8; shadowOpacity: 0.45; shadowVerticalOffset: 6 }
    }
    component Ico: Icon { size: 20; color: Nimbus.fg }

    // ------------------------------------------------------------ izquierda: logo y escritorios
    Pill {
        id: left
        pillId: "workspaces"
        x: 14
        enter: win.e0
        width: lrow.implicitWidth + 22
        RowLayout {
            id: lrow
            anchors.centerIn: parent
            spacing: 12
            Gear {
                id: logoGear
                implicitWidth: 36; implicitHeight: 36
                hovered: lgArea.containsMouse
                Image { anchors.centerIn: parent; width: 22; height: 22; source: Quickshell.shellDir + "/assets/quantum-mark.svg"; sourceSize: Qt.size(44, 44)
                        layer.enabled: true; layer.effect: MultiEffect { brightness: -0.85; saturation: -1 } }
                MouseArea { id: lgArea; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: Shell.toggleLauncher(false) }
            }
            Item {
                id: wsBox
                readonly property int slot: 34
                implicitWidth: Nimbus.wsCount * slot - 6; implicitHeight: 26
                // el puntito del escritorio actual: sus bordes viajan a distinta velocidad (se estira como líquido)
                readonly property real tl: Nimbus.ws * slot
                property real l: 0
                property real r: slot - 6
                property int dir: 1
                Component.onCompleted: { l = tl; r = tl + slot - 6; }
                onTlChanged: {
                    dir = tl > l ? 1 : -1;
                    ghost.x = l; ghost.width = r - l; ghostAnim.restart();
                    l = tl; r = tl + slot - 6;
                }
                Behavior on l { NumberAnimation { duration: wsBox.dir > 0 ? 520 : 260; easing.type: wsBox.dir > 0 ? Easing.OutBack : Easing.OutCubic } }
                Behavior on r { NumberAnimation { duration: wsBox.dir > 0 ? 260 : 520; easing.type: wsBox.dir > 0 ? Easing.OutCubic : Easing.OutBack } }
                Repeater {
                    model: Nimbus.wsCount
                    Rectangle {
                        id: wsDot
                        required property int index
                        readonly property int wins: Nimbus.wsWins[index] ?? 0
                        x: index * wsBox.slot; width: wsBox.slot - 6
                        height: 14; anchors.verticalCenter: parent.verticalCenter; radius: 7
                        // con ventanas: más claro y con una rayita; vacío: apenas se ve
                        color: wsArea.containsMouse ? Qt.rgba(1, 1, 1, 0.3) : wins > 0 ? Qt.rgba(1, 1, 1, 0.22) : Qt.rgba(1, 1, 1, 0.09)
                        Behavior on color { ColorAnimation { duration: 220 } }
                        Rectangle { visible: wsDot.wins > 0; anchors.centerIn: parent; width: 10; height: 3; radius: 1.5; color: Qt.rgba(1, 1, 1, 0.75) }
                        MouseArea { id: wsArea; anchors.fill: parent; anchors.margins: -6; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: Nimbus.goWs(wsDot.index) }
                    }
                }
                // la estela: una copia del puntito que se queda atrás y se desvanece
                Rectangle {
                    id: ghost
                    height: 26; y: 0; radius: 13; color: Nimbus.accent; opacity: 0
                    NumberAnimation on opacity { id: ghostAnim; running: false; from: 0.45; to: 0; duration: 520; easing.type: Easing.OutCubic }
                }
                Rectangle {
                    x: wsBox.l; width: wsBox.r - wsBox.l; height: 26; radius: 13
                    color: Nimbus.accent
                    Txt { anchors.centerIn: parent; text: Nimbus.ws + 1; color: Nimbus.accentFg; font.weight: Font.Black; font.pixelSize: 12 }
                }
            }
        }
    }

    // aviso al cambiar de escritorio: «Escritorio 2 · sin ventanas» (así se nota el cambio aunque se vea igual)
    Rectangle {
        id: wsToast
        x: left.x; y: left.y + left.height + 10
        width: wtr.implicitWidth + 28; height: 38; radius: 19
        color: Nimbus.bg
        property real show: 0
        opacity: show
        transform: [ Translate { y: -(1 - wsToast.show) * 14 }, Scale { origin.x: 0; origin.y: 0; xScale: 0.85 + 0.15 * wsToast.show; yScale: xScale } ]
        visible: show > 0.01
        property bool armed: false        // no avisa el primer valor al iniciar sesión
        Timer { running: Nimbus.entered; interval: 1500; onTriggered: wsToast.armed = true }
        Connections {
            target: Nimbus
            function onWsSwitched(n: int): void { if (wsToast.armed && !win.fsHidden) { toastAnim.restart(); Sounds.play("nimbus-ws"); } }
        }
        SequentialAnimation {
            id: toastAnim
            NumberAnimation { target: wsToast; property: "show"; to: 1; duration: 320; easing.type: Easing.OutBack; easing.overshoot: 1.6 }
            PauseAnimation { duration: 1300 }
            NumberAnimation { target: wsToast; property: "show"; to: 0; duration: 260; easing.type: Easing.InCubic }
        }
        RowLayout {
            id: wtr
            anchors.centerIn: parent
            spacing: 8
            Icon { text: "desktop_windows"; size: 18; color: Nimbus.accent; fill: 1 }
            Txt { text: I18n.t("Escritorio {0}").replace("{0}", Nimbus.ws + 1); color: Nimbus.fg; font.weight: Font.Bold }
            Txt {
                readonly property int n: Nimbus.wsWins[Nimbus.ws] ?? 0
                text: n === 0 ? I18n.t("sin ventanas") : n === 1 ? I18n.t("1 ventana") : I18n.t("{0} ventanas").replace("{0}", n)
                color: Nimbus.muted
            }
        }
    }

    // ------------------------------------------------------------ derecha: estado
    Pill {
        id: right
        pillId: "status"
        x: win.width - width - 14
        enter: win.e2
        width: rrow.implicitWidth + 30
        RowLayout {
            id: rrow
            anchors.centerIn: parent
            spacing: 16
            Ico { text: Audio.muted ? "volume_off" : "volume_up" }
            Ico { text: Bt.icon; visible: Bt.enabled }
            Ico { text: Net.icon }
            RowLayout {
                visible: Battery.present
                spacing: 4
                Ico { text: Battery.icon }
                Txt { text: Battery.label; color: Nimbus.fg; font.weight: Font.DemiBold; font.pixelSize: Theme.textSmall }
            }
            Ico { text: "sports_esports"; visible: Shell.gameMode; color: Nimbus.accent; fill: 1 }
            Item {
                implicitWidth: 22; implicitHeight: 22
                Ico { anchors.centerIn: parent; text: Notifs.count > 0 ? "notifications_unread" : "notifications" }
                MouseArea { anchors.fill: parent; cursorShape: Qt.PointingHandCursor; onClicked: Shell.toggleNotifications() }
            }
            Item {
                implicitWidth: 22; implicitHeight: 22
                Ico { anchors.centerIn: parent; text: "power_settings_new" }
                MouseArea { anchors.fill: parent; cursorShape: Qt.PointingHandCursor; onClicked: Shell.toggleSession() }
            }
        }
        MouseArea { anchors.fill: parent; z: -1; onClicked: Shell.toggleControlCenter() }
    }

    // ------------------------------------------------------------ aura de la música (detrás de la gota)
    Item {
        id: aura
        anchors.centerIn: blob
        width: blob.width + 120; height: blob.height + 80
        opacity: Nimbus.playing ? 0.75 * win.e1 : 0
        Behavior on opacity { NumberAnimation { duration: 900 } }
        visible: opacity > 0.01
        property real beat: 0
        SequentialAnimation on beat {
            running: Nimbus.playing && aura.visible
            loops: Animation.Infinite
            NumberAnimation { to: 1; duration: 220; easing.type: Easing.OutQuad }
            NumberAnimation { to: 0; duration: 380; easing.type: Easing.InOutSine }
            PauseAnimation { duration: 120 }
        }
        Image {
            anchors.centerIn: parent
            width: parent.width; height: parent.height
            scale: 0.92 + 0.08 * aura.beat
            source: Nimbus.player?.trackArtUrl ?? ""
            fillMode: Image.Stretch
            sourceSize: Qt.size(64, 64)
            layer.enabled: true
            layer.effect: MultiEffect { blurEnabled: true; blur: 1; blurMax: 64; saturation: 0.4; brightness: 0.1 }
        }
    }

    // ------------------------------------------------------------ centro: la gota (píldora ↔ panel)
    Rectangle {
        id: blob
        readonly property real closedW: crow.implicitWidth + 32
        readonly property real openW: Math.min(780, win.width - 40)
        readonly property real openH: tabs.height + 22 + 20 + pages.currentH + 28
        width: Nimbus.open ? openW : closedW
        height: Nimbus.open ? openH : Nimbus.pillH
        radius: Nimbus.open ? 34 : 18
        x: (win.width - width) / 2
        readonly property bool hiding: win.hidePill("clock")
        y: hiding ? -(Nimbus.pillH + 36) : 14
        Behavior on y { PillSlide { hiding: blob.hiding } }
        color: Nimbus.bg
        opacity: win.e1
        // gelatina (cerrada) y el rebote al absorberse cuando se cierra
        readonly property real jx: bh.hovered && !Nimbus.open ? Math.max(-1, Math.min(1, bh.point.position.x / Math.max(1, width) * 2 - 1)) : 0
        property real hsx: 1 + Math.abs(jx) * 0.03 - (blobArea.pressed ? 0.02 : 0)
        property real hsy: 1 - Math.abs(jx) * 0.02 - (blobArea.pressed ? 0.06 : 0)
        Behavior on hsx { SpringAnimation { spring: 4.5; damping: 0.16; epsilon: 0.001 } }
        Behavior on hsy { SpringAnimation { spring: 4.5; damping: 0.16; epsilon: 0.001 } }
        property real bsx: 1
        property real bsy: 1
        transform: [
            Translate { y: -(1 - win.e1) * 90 },
            Scale { origin.x: blob.width / 2; origin.y: 0; xScale: blob.hsx * blob.bsx; yScale: blob.hsy * blob.bsy },
            Translate { x: blob.jx * 4 }
        ]
        HoverHandler { id: bh }
        clip: true

        // mantener presionado: se llena de verde agua de izquierda a derecha y, al llenarse, revienta en el panel
        property real fill: 0
        NumberAnimation { id: fillAnim; target: blob; property: "fill" }
        function startHold(): void {
            fillAnim.stop(); fillAnim.to = 1; fillAnim.duration = 650 * (1 - fill); fillAnim.easing.type = Easing.InQuad; fillAnim.start();
        }
        function cancelHold(): void {
            fillAnim.stop(); fillAnim.to = 0; fillAnim.duration = 300 * fill; fillAnim.easing.type = Easing.OutCubic; fillAnim.start();
        }
        onFillChanged: if (fill >= 1 && !Nimbus.open) { win.splashPower = 1.9; Nimbus.show("today"); }
        Rectangle {
            visible: blob.fill > 0.001 && !Nimbus.open
            width: blob.width * blob.fill; height: Nimbus.pillH
            color: Qt.rgba(Nimbus.accent.r, Nimbus.accent.g, Nimbus.accent.b, 0.32)
            Rectangle { anchors.right: parent.right; width: 3; height: parent.height; color: Nimbus.accent; visible: blob.fill < 0.99 }
        }
        NimbusRipple { radius: blob.radius }

        // al cerrarse: se aplasta y vuelve con un rebote, como una gota que cae al agua
        SequentialAnimation {
            id: absorb
            PauseAnimation { duration: 230 }
            ParallelAnimation {
                NumberAnimation { target: blob; property: "bsx"; to: 1.12; duration: 130; easing.type: Easing.OutQuad }
                NumberAnimation { target: blob; property: "bsy"; to: 0.8; duration: 130; easing.type: Easing.OutQuad }
            }
            ParallelAnimation {
                SpringAnimation { target: blob; property: "bsx"; to: 1; spring: 4; damping: 0.14; epsilon: 0.002 }
                SpringAnimation { target: blob; property: "bsy"; to: 1; spring: 4; damping: 0.14; epsilon: 0.002 }
            }
        }
        // la gota: se estira con un resorte y se asienta
        Behavior on width { SpringAnimation { spring: 3.2; damping: 0.26; epsilon: 0.4 } }
        Behavior on height { SpringAnimation { spring: 3.2; damping: 0.3; epsilon: 0.4 } }
        Behavior on radius { NumberAnimation { duration: 300; easing.type: Easing.OutCubic } }
        layer.enabled: true
        layer.effect: MultiEffect { shadowEnabled: true; shadowBlur: 1; shadowOpacity: 0.5; shadowVerticalOffset: 8 }

        // ---- cerrada: música, hora, clima y barras de audio
        RowLayout {
            id: crow
            anchors.horizontalCenter: parent.horizontalCenter
            y: (Nimbus.pillH - height) / 2
            spacing: 12
            opacity: Nimbus.open ? 0 : 1
            Behavior on opacity { NumberAnimation { duration: Nimbus.open ? 120 : 380 } }
            ClippingRectangle {
                implicitWidth: 28; implicitHeight: 28; radius: 14
                color: Nimbus.card
                Image { anchors.fill: parent; source: Nimbus.player?.trackArtUrl ?? ""; sourceSize: Qt.size(56, 56); fillMode: Image.PreserveAspectCrop }
                Icon { anchors.centerIn: parent; visible: !(Nimbus.player?.trackArtUrl); text: "album"; size: 18; color: Nimbus.accent; fill: 1 }
                RotationAnimation on rotation { running: Nimbus.playing; from: 0; to: 360; duration: 8000; loops: Animation.Infinite }
                MouseArea { anchors.fill: parent; cursorShape: Qt.PointingHandCursor; onClicked: Nimbus.show("music") }
            }
            Txt { text: Qt.formatTime(clock.date, (Settings.clock.format24h ? "HH:mm" : "h:mm") + (Settings.clock.showSeconds ? ":ss" : "") + (Settings.clock.format24h ? "" : " AP")); color: Nimbus.fg; font.weight: Font.Black; font.pixelSize: 19 }
            Icon { visible: Weather.ready; text: Weather.icon; size: 19; color: Nimbus.muted }
            Txt { visible: Weather.ready; text: Math.round(Weather.temp) + "°"; color: Nimbus.muted; font.weight: Font.DemiBold }
            Row {
                spacing: 3
                Layout.alignment: Qt.AlignVCenter
                Repeater {
                    model: 4
                    Rectangle {
                        required property int index
                        property real lv: 0.4
                        width: 4; radius: 2; color: Nimbus.fg
                        height: 6 + 12 * lv
                        anchors.bottom: parent.bottom
                        SequentialAnimation on lv {
                            running: Nimbus.playing; loops: Animation.Infinite
                            NumberAnimation { to: 1; duration: 260 + index * 70; easing.type: Easing.InOutSine }
                            NumberAnimation { to: 0.15; duration: 300 + index * 50; easing.type: Easing.InOutSine }
                        }
                    }
                }
            }
        }
        MouseArea {
            id: blobArea
            anchors.fill: parent
            z: -1
            enabled: !Nimbus.open
            cursorShape: Qt.PointingHandCursor
            property real t0: 0
            onPressed: { t0 = Date.now(); blob.startHold(); fillSnd.restart(); }
            // el tono de llenado suena solo si de verdad se mantiene (no en un clic rápido)
            Timer { id: fillSnd; interval: 150; onTriggered: if (blobArea.pressed) Sounds.play("nimbus-fill") }
            onReleased: {
                if (blob.fill >= 1) return;
                const quick = Date.now() - t0 < 260;
                blob.cancelHold();
                if (quick) Nimbus.show("today");          // un clic normal también abre
            }
            onCanceled: blob.cancelHold()
        }
        MouseArea { anchors.fill: parent; z: -2; enabled: Nimbus.open }   // los clics dentro del panel no lo cierran

        // ---- abierta: pestañas y páginas
        Item {
            id: openBox
            anchors.fill: parent
            opacity: Nimbus.open ? 1 : 0
            visible: opacity > 0.01
            Behavior on opacity { SequentialAnimation { PauseAnimation { duration: Nimbus.open ? 140 : 0 } NumberAnimation { duration: Nimbus.open ? 320 : 120 } } }

            // pestañas con un indicador que se desliza
            Rectangle {
                id: tabs
                anchors.horizontalCenter: parent.horizontalCenter
                y: 22
                width: trow.implicitWidth + 10; height: 46; radius: 23
                color: Qt.rgba(1, 1, 1, 0.06)
                readonly property var list: [{ k: "today", t: I18n.t("Hoy"), i: "today" }, { k: "system", t: I18n.t("Sistema"), i: "memory" },
                                             { k: "about", t: I18n.t("Acerca de"), i: "info" }, { k: "music", t: I18n.t("Música"), i: "music_note" }]
                Rectangle {
                    id: ind
                    readonly property Item cur: { trep.count; return trep.itemAt(tabs.list.findIndex(t => t.k === Nimbus.tab)); }
                    // los bordes viajan a distinta velocidad: el de adelante corre, el de atrás llega después (líquido)
                    readonly property real tl: cur ? cur.x + trow.x : 5
                    readonly property real tr: cur ? cur.x + trow.x + cur.width : 5
                    property real l: 5
                    property real r: 5
                    property int dir: 1
                    Component.onCompleted: { l = tl; r = tr; }
                    onTlChanged: { if (Nimbus.open && l !== 5) Sounds.play("nimbus-tab"); dir = tl > l ? 1 : -1; l = tl; }
                    onTrChanged: r = tr
                    Behavior on l { NumberAnimation { duration: ind.dir > 0 ? 560 : 240; easing.type: ind.dir > 0 ? Easing.OutBack : Easing.OutCubic; easing.overshoot: 1.2 } }
                    Behavior on r { NumberAnimation { duration: ind.dir > 0 ? 240 : 560; easing.type: ind.dir > 0 ? Easing.OutCubic : Easing.OutBack; easing.overshoot: 1.2 } }
                    x: l; width: Math.max(0, r - l)
                    y: 5; height: 36; radius: 18
                    color: Nimbus.accent
                }
                Row {
                    id: trow
                    x: 5; y: 5
                    Repeater {
                        id: trep
                        model: tabs.list
                        Item {
                            id: tb
                            required property var modelData
                            readonly property bool on: Nimbus.tab === modelData.k
                            width: tbr.implicitWidth + 32; height: 36
                            RowLayout {
                                id: tbr
                                anchors.centerIn: parent
                                spacing: 8
                                Icon { text: tb.modelData.i; size: 18; color: tb.on ? Nimbus.accentFg : Nimbus.fg; fill: tb.on ? 1 : 0 }
                                Txt { text: tb.modelData.t; color: tb.on ? Nimbus.accentFg : Nimbus.fg; font.weight: Font.DemiBold }
                            }
                            MouseArea { anchors.fill: parent; cursorShape: Qt.PointingHandCursor; onClicked: Nimbus.tab = tb.modelData.k }
                        }
                    }
                }
            }

            // páginas: la nueva entra deslizándose desde el lado de su pestaña
            Item {
                id: pages
                x: 28; y: tabs.y + tabs.height + 20
                width: parent.width - 56
                readonly property int idx: tabs.list.findIndex(t => t.k === Nimbus.tab)
                readonly property real currentH: [pToday, pSystem, pAbout, pMusic][Math.max(0, idx)].implicitHeight
                height: currentH
                NimbusToday { id: pToday; n: 0; current: pages.idx }
                NimbusSystem { id: pSystem; n: 1; current: pages.idx }
                NimbusAbout { id: pAbout; n: 2; current: pages.idx }
                NimbusMusic { id: pMusic; n: 3; current: pages.idx }
            }
        }
    }

    // gotitas que saltan al abrirse la gota (más fuertes si se mantuvo presionada)
    property real splashPower: 1
    NimbusSplash { id: splash; anchors.fill: parent; z: 50 }
    Connections {
        target: Nimbus
        function onOpenChanged(): void {
            if (Nimbus.open) {
                Sounds.play("nimbus-pop");
                splash.burst(win.width / 2, 14 + Nimbus.pillH * 0.7, win.splashPower);
                win.splashPower = 1;
                blob.fill = 0;
                absorb.stop(); blob.bsx = 1; blob.bsy = 1;
            } else {
                absorb.restart();
                Sounds.play("nimbus-absorb");
            }
        }
    }

    SystemClock { id: clock; precision: Settings.clock.showSeconds ? SystemClock.Seconds : SystemClock.Minutes }
}
