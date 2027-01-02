import QtQuick
import QtQuick.Window
import QtQuick.Controls as Controls

Rectangle {
    id: root
    width: 1920
    height: 1080
    color: "#000000"
    clip: true

    readonly property color blue: config.accent || "#A9CCF7"
    readonly property color ink: config.accentText || "#16213A"
    readonly property color pale: "#D7E7FB"
    readonly property color pink: "#FFB8C6"
    readonly property real unit: width / 1920
    property real introMs: 0
    property real exitMs: 0
    readonly property bool ready: introMs >= 2750
    property bool busy: false
    property bool success: false
    property bool closePending: false
    property bool allowClose: false
    property bool failed: false
    property int fadingDots: 0
    property string menu: ""
    property int userIndex: Math.max(0, userModel.lastIndex)
    property int sessionIndex: Math.max(0, sessionModel.lastIndex)
    readonly property var current: users.count ? users.itemAt(Math.min(userIndex, users.count - 1)) : null
    readonly property var session: sessions.count ? sessions.itemAt(Math.min(sessionIndex, sessions.count - 1)) : null
    readonly property string loginName: current?.login || userModel.lastUser || ""
    readonly property string displayName: current?.realName || loginName
    readonly property real flight: smooth(stage(introMs, 1460, 1080))
    readonly property real departure: smooth(stage(exitMs, 140, 520))
    readonly property real centering: smooth(stage(exitMs, 160, 630))
    readonly property real fromBoot: out(stage(introMs, 1400, 360))
    readonly property real bootUnit: mix(height / 1080 / unit, 1, fromBoot)

    function stage(t: real, start: real, duration: real): real {
        return Math.max(0, Math.min(1, (t - start) / duration));
    }
    function mix(a: real, b: real, t: real): real { return a + (b - a) * t; }
    function out(t: real): real { return 1 - Math.pow(1 - t, 3); }
    function smooth(t: real): real { return t * t * (3 - 2 * t); }
    function back(t: real): real {
        const q = t - 1;
        return 1 + 2.15 * q * q * q + 1.15 * q * q;
    }
    function spring(t: real): real {
        return t === 1 ? 1 : 1 - Math.exp(-6.6 * t) * Math.cos(8.4 * t);
    }
    function submit(): void {
        if (!ready || busy || success || !loginName || !session)
            return;
        dismissMenu();
        failed = false;
        busy = true;
        sddm.login(loginName, password.text, session.index);
    }
    function selectUser(index: int): void {
        userIndex = index;
        failed = false;
        password.clear();
        fadeDots.complete();
        dismissMenu();
    }
    function dismissMenu(): void {
        menu = "";
        password.forceActiveFocus();
    }
    function toggleMenu(name: string): void {
        if (menu === name)
            dismissMenu();
        else
            menu = name;
    }

    NumberAnimation on introMs {
        from: 0
        to: 3350
        duration: 3350
    }
    NumberAnimation {
        id: exitAnimation
        target: root
        property: "exitMs"
        to: 1080
        duration: 1080
        onFinished: {
            if (root.closePending)
                root.Window.window.close();
        }
    }
    Connections {
        target: sddm
        function onLoginFailed() {
            if (!root.busy || root.success)
                return;
            root.fadingDots = Math.min(password.text.length, 12);
            password.clear();
            root.failed = true;
            root.busy = false;
            password.forceActiveFocus();
            fadeDots.restart();
            shake.restart();
        }
        function onLoginSucceeded() {
            root.success = true;
            root.busy = false;
            root.menu = "";
            password.clear();
            exitAnimation.start();
        }
    }
    Connections {
        target: root.Window.window
        function onClosing(event) {
            // SDDM pide cerrar la ventana en la misma emisión de loginSucceeded.
            if (!root.allowClose && root.exitMs < 1080 && (root.busy || root.success)) {
                event.accepted = false;
                root.closePending = true;
                Qt.callLater(() => {
                    if (!root.success && root.closePending) {
                        root.closePending = false;
                        root.allowClose = true;
                        root.Window.window?.close();
                    }
                });
            }
        }
    }

    // Coordenadas del boceto. Plymouth usa escala por altura hasta el despegue.
    Item {
        id: scene
        width: 1920
        height: root.height / root.unit
        scale: root.unit
        transformOrigin: Item.TopLeft
        readonly property real starY: height * (640 / 1080)
        readonly property real formCenter: height / 2
        readonly property real accountScale: Math.min(1, height / 900)

        Item {
            anchors.fill: parent
            opacity: root.out(root.stage(root.introMs, 1380, 950))
            visible: opacity > 0 && root.departure < 1
            Image {
                anchors.fill: parent
                source: config.background || "nebulosas.svg"
                sourceSize: Qt.size(1000, 720)
                fillMode: Image.Stretch
            }
            Repeater {
                model: 38
                Rectangle {
                    id: dust
                    required property int index
                    function noise(salt: int): real {
                        const n = Math.sin(index * 12.9898 + salt * 78.233) * 43758.5453;
                        return n - Math.floor(n);
                    }
                    x: noise(1) * 1105
                    y: noise(2) * scene.height
                    width: 1.4 + noise(3) * 2.1
                    height: width
                    radius: width / 2
                    color: "#D7E7FB"
                    opacity: .06
                    SequentialAnimation on opacity {
                        running: root.ready && !root.success
                        loops: Animation.Infinite
                        NumberAnimation { to: .11 + dust.noise(4) * .18; duration: 1400 + dust.noise(5) * 3900; easing.type: Easing.InOutSine }
                        NumberAnimation { to: .045; duration: 2000 + dust.noise(6) * 3800; easing.type: Easing.InOutSine }
                    }
                }
            }
        }

        Item {
            id: blueSide
            readonly property real entry: root.spring(root.stage(root.introMs, 1510, 1090))
            x: root.mix(root.mix(2070, 1090, entry), -82, root.departure)
            width: 2052
            height: 1080
            visible: x < 1970
            transformOrigin: Item.TopLeft
            transform: Scale { yScale: scene.height / 1080 }
            Item {
                anchors.fill: parent
                property real drift: 0
                y: drift
                SequentialAnimation on drift {
                    running: root.ready && root.exitMs < 1000
                    loops: Animation.Infinite
                    NumberAnimation { to: 17; duration: 4200; easing.type: Easing.InOutSine }
                    NumberAnimation { to: -17; duration: 8400; easing.type: Easing.InOutSine }
                    NumberAnimation { to: 0; duration: 4200; easing.type: Easing.InOutSine }
                }
                Image {
                    x: -48
                    y: -60
                    source: "panel-azul.svg"
                }
                Image {
                    x: 3
                    y: 817
                    source: "ondas.svg"
                    SequentialAnimation on x {
                        running: root.ready && root.exitMs < 1000
                        loops: Animation.Infinite
                        NumberAnimation { to: 52; duration: 6200; easing.type: Easing.InOutSine }
                        NumberAnimation { to: -10; duration: 9000; easing.type: Easing.InOutSine }
                        NumberAnimation { to: 3; duration: 2800; easing.type: Easing.InOutSine }
                    }
                }
            }
        }

        Item {
            id: clock
            property date now: new Date()
            readonly property real entry: root.out(root.stage(root.introMs, 2260, 590))
            x: 1505 + (blueSide.x - 1090) * .51
            y: scene.height * (350 / 1080) + (1 - entry) * 28
            scale: scene.accountScale
            opacity: entry * (1 - root.stage(root.exitMs, 25, 260))
            visible: opacity > 0
            Timer { interval: 1000; repeat: true; running: clock.visible; onTriggered: clock.now = new Date() }
            Label {
                anchors.centerIn: parent
                text: Qt.formatTime(clock.now, "HH:mm")
                color: root.ink
                font.pixelSize: 132
                font.weight: Font.ExtraLight
                font.letterSpacing: -3
            }
            Label {
                anchors.horizontalCenter: parent.horizontalCenter
                y: 69
                text: clock.now.toLocaleDateString(Qt.locale("es_CL"), "dddd, d 'de' MMMM")
                font.pixelSize: 26
                font.weight: Font.Medium
                color: Qt.alpha(root.ink, .70)
            }
        }

        Repeater {
            model: 4
            Image {
                required property int index
                readonly property real p: root.smooth(root.stage(root.introMs, 1460 + (index + 1) * 36, 1080))
                x: root.mix(960, 1505, p) - width / 2
                y: root.mix(scene.height / 2 - 40 * root.bootUnit, scene.starY, p) - Math.sin(p * Math.PI) * 120 - height / 2
                width: 170 - index * 20
                height: width
                source: "arranque-giro-0.png"
                rotation: star.rotation
                opacity: .16 * (1 - index / 4) * Math.sin(root.flight * Math.PI)
                visible: opacity > 0
            }
        }

        Item {
            id: star
            property real hoverY: 0
            property real tilt: 0
            readonly property real swell: root.out(root.stage(root.exitMs, 430, 610))
            x: root.mix(root.mix(960, 1505, root.flight), 960, root.centering)
            y: root.mix(root.mix(scene.height / 2 - 40 * root.bootUnit, scene.starY, root.flight)
                        - Math.sin(root.flight * Math.PI) * 120 + hoverY, scene.height / 2, root.centering)
            scale: root.mix(root.bootUnit, .91 * scene.accountScale, root.flight) * (1 + 1.7 * swell)
            rotation: root.flight * 115 + tilt + root.centering * 75
            SequentialAnimation on hoverY {
                running: root.ready && !root.success
                loops: Animation.Infinite
                NumberAnimation { to: -8; duration: 1500; easing.type: Easing.InOutSine }
                NumberAnimation { to: 8; duration: 3000; easing.type: Easing.InOutSine }
                NumberAnimation { to: 0; duration: 1500; easing.type: Easing.InOutSine }
            }
            SequentialAnimation on tilt {
                running: root.ready && !root.success
                loops: Animation.Infinite
                NumberAnimation { to: 8; duration: 2300; easing.type: Easing.InOutSine }
                NumberAnimation { to: -8; duration: 4600; easing.type: Easing.InOutSine }
                NumberAnimation { to: 0; duration: 2300; easing.type: Easing.InOutSine }
            }
            Image {
                anchors.centerIn: parent
                source: "arranque-glow.png"
                opacity: root.mix(.82, .58, root.flight) + star.swell * .4
            }
            Rectangle {
                id: pulse
                anchors.centerIn: parent
                width: 180
                height: width
                radius: width / 2
                color: "transparent"
                border.color: "white"
                border.width: 1
                visible: root.ready && !root.success
                opacity: 0
                SequentialAnimation {
                    running: pulse.visible
                    loops: Animation.Infinite
                    ParallelAnimation {
                        NumberAnimation { target: pulse; property: "scale"; from: .82; to: 2.55; duration: 2000; easing.type: Easing.OutCubic }
                        NumberAnimation { target: pulse; property: "opacity"; from: .65; to: 0; duration: 2000; easing.type: Easing.OutQuad }
                    }
                }
            }
            Image { anchors.centerIn: parent; source: "arranque-giro-0.png" }
        }

        Image {
            anchors.horizontalCenter: parent.horizontalCenter
            y: scene.height / 2 + 95 * root.bootUnit - height / 2
            width: implicitWidth * root.bootUnit
            height: implicitHeight * root.bootUnit
            source: "arranque-titulo.png"
            opacity: 1 - root.out(root.stage(root.introMs, 1400, 300))
            visible: opacity > 0
        }
        Item {
            id: loading
            readonly property real complete: root.out(root.stage(root.introMs, 100, 1090))
            readonly property real retract: root.smooth(root.stage(root.introMs, 1410, 330))
            anchors.horizontalCenter: parent.horizontalCenter
            y: scene.height / 2 + 160 * root.bootUnit - height / 2
            width: root.mix(180 * root.bootUnit, 220, complete) * (1 - retract)
            height: root.mix(2 * root.bootUnit, 4, complete)
            visible: width > 0
            Image { anchors.fill: parent; source: "arranque-pista.png"; visible: loading.complete < 1 }
            Image {
                x: (loading.width - width) * .5 * (1 - loading.complete)
                width: Math.min(loading.width, root.mix(56 * root.bootUnit, loading.width, loading.complete))
                height: parent.height
                source: "arranque-segmento.png"
                opacity: 1 - loading.complete
                visible: opacity > 0
            }
            Rectangle {
                width: Math.min(parent.width, 220 * loading.complete)
                height: parent.height
                radius: height / 2
                color: root.blue
                opacity: loading.complete
            }
        }

        Item {
            id: account
            x: 520 - 740 * root.departure
            y: scene.formCenter
            scale: scene.accountScale
            opacity: 1 - root.departure
            visible: opacity > 0
            enabled: root.ready && !root.success
            Keys.onEscapePressed: root.dismissMenu()

            Entrance {
                delay: 0
                FaceAvatar {
                    x: -80
                    y: -290
                    initials: root.displayName.charAt(0).toLocaleUpperCase(Qt.locale("es_CL"))
                    readonly property string iconPath: root.current?.icon || ""
                    readonly property string localPath: iconPath.replace(/^file:\/\//, "")
                    readonly property bool sddmPlaceholder: /\/default\.face\.icon(?:\.png)?$/.test(iconPath)
                        || (localPath.startsWith("/usr/share/sddm/faces/") && localPath.endsWith("/.face.icon"))
                    photo: sddmPlaceholder ? "" : iconPath.startsWith("/") ? "file://" + iconPath : iconPath
                    ink: root.ink
                    busy: root.busy
                    completion: root.out(root.stage(root.exitMs, 0, 165))
                }
            }

            Entrance {
                delay: 100
                Label {
                    anchors.horizontalCenter: parent.horizontalCenter
                    y: -101
                    width: 680
                    horizontalAlignment: Text.AlignHCenter
                    text: root.displayName ? "Hola, " + root.displayName : "Inicia sesión"
                    font.pixelSize: 44
                    font.weight: Font.Bold
                    elide: Text.ElideRight
                }
                Label {
                    anchors.horizontalCenter: parent.horizontalCenter
                    y: -37
                    text: "Escribe tu contraseña para entrar"
                    font.pixelSize: 20
                    font.weight: Font.Medium
                    color: Qt.alpha(root.pale, .60)
                }
            }

            Entrance {
                delay: 200
                Rectangle {
                    id: field
                    x: -230
                    y: 26
                    width: 460
                    height: 68
                    radius: height / 2
                    color: Qt.rgba(1, 1, 1, .08)
                    border.width: 2
                    border.color: root.failed ? root.pink : Qt.alpha(root.blue, password.activeFocus ? .75 : .27)
                    Behavior on border.color { ColorAnimation { duration: 135 } }
                    transform: Translate { id: tremor }

                    TextInput {
                        id: password
                        objectName: "password"
                        x: 32
                        width: 355
                        height: parent.height
                        verticalAlignment: TextInput.AlignVCenter
                        font.family: "Inter"
                        font.pixelSize: 21
                        echoMode: TextInput.Password
                        color: "transparent"
                        selectionColor: "transparent"
                        selectedTextColor: "transparent"
                        cursorDelegate: Item {}
                        readOnly: root.busy || root.success
                        activeFocusOnTab: true
                        Accessible.name: "Contraseña"
                        onAccepted: root.submit()
                        onTextEdited: {
                            root.failed = false;
                            fadeDots.complete();
                        }
                        Keys.onUpPressed: {
                            if (!root.busy && users.count > 1)
                                root.selectUser((root.userIndex + users.count - 1) % users.count);
                        }
                        Keys.onDownPressed: {
                            if (!root.busy && users.count > 1)
                                root.selectUser((root.userIndex + 1) % users.count);
                        }
                    }
                    Label {
                        x: 32
                        anchors.verticalCenter: parent.verticalCenter
                        text: root.busy ? "Verificando…" : "Contraseña"
                        visible: !password.length && !root.fadingDots && !root.success
                        color: Qt.rgba(1, 1, 1, .45)
                        font.pixelSize: 21
                    }
                    Row {
                        x: 35
                        anchors.verticalCenter: parent.verticalCenter
                        spacing: 16
                        Repeater {
                            model: Math.min(password.length, 12)
                            Rectangle {
                                width: 14
                                height: 14
                                radius: 7
                                color: "white"
                                NumberAnimation on scale {
                                    from: 0
                                    to: 1
                                    duration: 225
                                    easing.type: Easing.OutBack
                                }
                            }
                        }
                    }
                    Row {
                        id: rejectedDots
                        x: 35
                        anchors.verticalCenter: parent.verticalCenter
                        spacing: 16
                        opacity: 0
                        Repeater {
                            model: root.fadingDots
                            Rectangle { width: 14; height: 14; radius: 7; color: "white" }
                        }
                        NumberAnimation {
                            id: fadeDots
                            target: rejectedDots
                            property: "opacity"
                            from: 1
                            to: 0
                            duration: 260
                            onFinished: root.fadingDots = 0
                        }
                    }
                    GlassButton {
                        objectName: "submit"
                        x: 400
                        anchors.verticalCenter: parent.verticalCenter
                        width: 50
                        height: 50
                        solid: true
                        enabled: !root.busy && !root.success && root.loginName !== "" && root.session !== null
                        iconName: root.busy ? "progress_activity" : root.success ? "check" : "arrow_forward"
                        description: root.busy ? "Verificando…" : "Entrar"
                        onClicked: root.submit()
                    }
                    SequentialAnimation {
                        id: shake
                        NumberAnimation { target: tremor; property: "x"; to: 16; duration: 46; easing.type: Easing.OutQuad }
                        NumberAnimation { target: tremor; property: "x"; to: -12; duration: 85; easing.type: Easing.InOutSine }
                        NumberAnimation { target: tremor; property: "x"; to: 8; duration: 86; easing.type: Easing.InOutSine }
                        NumberAnimation { target: tremor; property: "x"; to: -5; duration: 82; easing.type: Easing.InOutSine }
                        NumberAnimation { target: tremor; property: "x"; to: 2; duration: 79; easing.type: Easing.InOutSine }
                        NumberAnimation { target: tremor; property: "x"; to: 0; duration: 85; easing.type: Easing.OutQuad }
                    }
                }
                Label {
                    anchors.horizontalCenter: parent.horizontalCenter
                    y: 117
                    text: "Esa no es. Inténtalo de nuevo."
                    color: root.pink
                    font.pixelSize: 20
                    font.weight: Font.Medium
                    opacity: root.failed ? 1 : 0
                    Behavior on opacity { NumberAnimation { duration: 160 } }
                }
                Label {
                    anchors.horizontalCenter: parent.horizontalCenter
                    y: root.failed ? 145 : 117
                    text: "Bloq Mayús está activado"
                    color: root.pale
                    font.pixelSize: root.failed ? 16 : 20
                    visible: keyboard.capsLock
                }
            }

            Entrance {
                delay: 300
                Rectangle {
                    x: -230
                    y: 184
                    width: 460
                    height: 1
                    color: Qt.rgba(1, 1, 1, .10)
                }
                GlassButton {
                    objectName: "usersButton"
                    x: -230
                    y: 206
                    width: 180
                    height: 48
                    visible: users.count > 1
                    enabled: !root.busy
                    flat: true
                    iconName: "group"
                    label: "Otro usuario"
                    description: label
                    onClicked: root.toggleMenu("users")
                }
                GlassButton {
                    objectName: "sessionsButton"
                    x: 70
                    y: 206
                    width: 160
                    height: 48
                    visible: sessions.count > 0
                    enabled: !root.busy
                    starIcon: true
                    arrow: true
                    label: root.session?.name || "Quantum"
                    description: "Sesión: " + label
                    onClicked: root.toggleMenu("sessions")
                }
            }
        }

        Entrance {
            delay: 400
            x: 70 - 740 * root.departure
            y: scene.height - 100 * scale
            scale: Math.min(1, scene.height / 760)
            transformOrigin: Item.TopLeft
            opacity: reveal * (1 - root.departure)
            enabled: root.ready && !root.busy && !root.success
            Row {
                spacing: 12
                GlassButton {
                    objectName: "layoutButton"
                    width: Math.max(104, 63 + label.length * 11)
                    iconName: "keyboard"
                    readonly property var layout: keyboard.layouts[keyboard.currentLayout]
                    label: (layout?.shortName || "").toUpperCase()
                    description: layout?.longName || "Distribución del teclado"
                    // con una sola distribución SDDM informa «us» aunque Xorg use otra (es, latam…): solo
                    // confundía. Se muestra cuando hay varias para elegir
                    visible: label !== "" && keyboard.layouts.length > 1
                    onClicked: {
                        if (keyboard.layouts.length > 1)
                            keyboard.currentLayout = (keyboard.currentLayout + 1) % keyboard.layouts.length;
                        root.dismissMenu();
                    }
                }
                GlassButton { iconName: "restart_alt"; description: "Reiniciar"; visible: sddm.canReboot; onClicked: sddm.reboot() }
                GlassButton { iconName: "power_settings_new"; description: "Apagar"; visible: sddm.canPowerOff; onClicked: sddm.powerOff() }
                GlassButton { iconName: "bedtime"; description: "Suspender"; visible: sddm.canSuspend; onClicked: sddm.suspend() }
            }
        }

        MouseArea {
            anchors.fill: parent
            visible: root.menu !== ""
            onClicked: root.dismissMenu()
        }
        Rectangle {
            id: chooser
            readonly property bool userMenu: root.menu === "users"
            x: 520 + (userMenu ? -230 : -22) * scene.accountScale
            y: Math.min(scene.height - height - 18, scene.formCenter + 262 * scene.accountScale)
            width: 252
            height: options.height + 12
            radius: 20
            color: "#111924"
            border.color: Qt.alpha(root.blue, .26)
            visible: root.menu !== ""
            onVisibleChanged: {
                if (visible) {
                    options.currentIndex = userMenu ? root.userIndex : root.sessionIndex;
                    options.forceActiveFocus();
                }
            }
            ListView {
                id: options
                x: 6
                y: 6
                width: parent.width - 12
                height: Math.min(count, 4) * 43
                clip: true
                model: chooser.visible ? (chooser.userMenu ? userModel : sessionModel) : 0
                keyNavigationEnabled: true
                Keys.onEscapePressed: root.dismissMenu()
                Keys.onReturnPressed: choose(currentIndex)
                Keys.onEnterPressed: choose(currentIndex)
                function choose(index: int): void {
                    if (index < 0 || index >= count)
                        return;
                    if (chooser.userMenu) {
                        root.selectUser(index);
                    } else {
                        root.sessionIndex = index;
                        root.dismissMenu();
                    }
                }
                delegate: GlassButton {
                    required property int index
                    required property var model
                    width: options.width
                    height: 43
                    flat: !ListView.isCurrentItem
                    label: chooser.userMenu ? (model.realName || model.name) : model.name
                    description: label
                    onClicked: options.choose(index)
                }
            }
        }

        Rectangle {
            anchors.fill: parent
            color: "#000000"
            opacity: root.smooth(root.stage(root.exitMs, 720, 360))
            visible: opacity > 0
        }
    }

    Repeater {
        id: users
        model: userModel
        Item {
            required property string name
            required property string realName
            required property string icon
            readonly property string login: name
        }
    }

    Repeater {
        id: sessions
        model: sessionModel
        Item {
            required property int index
            required property string name
        }
    }

    onReadyChanged: if (ready) password.forceActiveFocus()

    component Entrance: Item {
        id: entrance
        property int delay: 0
        readonly property real t: root.stage(root.introMs, 2380 + delay, 570)
        readonly property real reveal: root.out(t)
        opacity: reveal
        visible: opacity > 0
        transform: Translate { x: -62 * (1 - root.back(entrance.t)) }
    }

    component Label: Text {
        textFormat: Text.PlainText
        font.family: "Inter"
        color: "white"
    }

    component GlassButton: Controls.AbstractButton {
        id: button
        property string iconName: ""
        property string label: ""
        property string description: ""
        property bool starIcon: false
        property bool arrow: false
        property bool solid: false
        property bool flat: false
        readonly property bool spinning: iconName === "progress_activity"
        width: 52
        height: 52
        hoverEnabled: true
        leftPadding: 10
        rightPadding: 10
        Accessible.name: description
        scale: down ? .93 : 1
        Behavior on scale { NumberAnimation { duration: 140; easing.type: Easing.OutCubic } }

        background: Rectangle {
            radius: height / 2
            color: button.solid ? (root.success ? "white" : button.spinning ? "#3A6DB5" : root.blue)
                                : button.hovered || button.activeFocus ? Qt.rgba(1, 1, 1, .15)
                                : Qt.rgba(1, 1, 1, button.flat ? 0 : .075)
            border.width: button.solid || button.flat ? 0 : 1
            border.color: Qt.alpha(root.blue, button.activeFocus ? .74 : .24)
        }
        contentItem: Item {
            readonly property bool hasIcon: button.iconName !== "" || button.starIcon
            Label {
                id: glyph
                anchors.verticalCenter: parent.verticalCenter
                x: button.label ? 0 : (parent.width - width) / 2
                visible: button.iconName !== ""
                text: button.iconName
                font.family: "Material Symbols Rounded"
                font.pixelSize: button.solid ? 26 : 23
                color: button.spinning ? "white" : button.solid ? (root.success ? "#3A6DB5" : root.ink)
                                       : Qt.rgba(1, 1, 1, button.flat ? .72 : 1)
                RotationAnimation on rotation {
                    from: 0; to: 360; duration: 850
                    loops: Animation.Infinite
                    running: button.spinning
                    onStopped: glyph.rotation = 0
                }
            }
            Image {
                x: 1
                anchors.verticalCenter: parent.verticalCenter
                width: 24
                height: 24
                source: "estrella-sesion.svg"
                visible: button.starIcon
            }
            Label {
                x: parent.hasIcon ? 34 : 9
                width: parent.width - x - (button.arrow ? 22 : 2)
                anchors.verticalCenter: parent.verticalCenter
                text: button.label
                font.pixelSize: button.flat ? 19 : 17
                font.weight: button.flat ? Font.Medium : Font.DemiBold
                color: Qt.rgba(1, 1, 1, button.flat ? .82 : 1)
                elide: Text.ElideRight
            }
            Label {
                anchors.verticalCenter: parent.verticalCenter
                anchors.right: parent.right
                visible: button.arrow
                text: "expand_more"
                font.family: "Material Symbols Rounded"
                font.pixelSize: 20
                color: Qt.rgba(1, 1, 1, .72)
            }
        }
        Controls.ToolTip.visible: hovered && description !== "" && !solid && (label === "" || iconName === "keyboard")
        Controls.ToolTip.delay: 500
        Controls.ToolTip.text: description
    }
}
