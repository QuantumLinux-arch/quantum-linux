import QtQuick
import QtQuick.Layouts
import QtQuick.Window
import QtQuick.Dialogs

// Quantum Link: tu celular conectado al PC. Botones al estilo Nimbus (menta sólido el principal).
Window {
    id: win
    width: 1180
    height: 780
    minimumWidth: 940
    minimumHeight: 640
    visible: true
    title: tr.t("Quantum Link")
    color: theme.bg

    Theme { id: theme }
    readonly property color mint: theme.serp ? "#F4A7C9" : "#5ce1b9"
    readonly property color mint2: theme.serp ? "#F8C3DA" : "#8aeccd"
    readonly property color ink: "#0f1a17"
    readonly property var dev: link.device
    readonly property string screen_: !link.enabled ? "intro" : dev ? "device" : "setup"

    component Btn: Rectangle {
        id: b
        property string text: ""
        property string icon: ""
        property bool primary: false
        signal clicked()
        implicitWidth: row.implicitWidth + 34
        implicitHeight: 40
        radius: 13
        color: primary ? (ma.containsMouse ? win.mint2 : win.mint) : (ma.containsMouse ? theme.alpha(theme.fg, 0.14) : theme.alpha(theme.fg, 0.08))
        border.width: primary ? 0 : 1
        border.color: theme.line
        transform: Translate { y: ma.pressed ? 1 : (ma.containsMouse ? -1 : 0) }
        scale: ma.pressed ? 0.97 : 1
        Behavior on color { ColorAnimation { duration: 140 } }
        Behavior on scale { NumberAnimation { duration: 120 } }
        RowLayout {
            id: row
            anchors.centerIn: parent
            spacing: 8
            Sym { visible: b.icon !== ""; text: b.icon; size: 18; color: b.primary ? win.ink : theme.fg }
            T { text: b.text; font.pixelSize: 14; font.weight: Font.DemiBold; color: b.primary ? win.ink : theme.fg }
        }
        MouseArea { id: ma; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: b.clicked() }
    }
    component Card: Rectangle {
        default property alias content: inner.data
        property int pad: 22
        color: theme.card
        radius: 18
        border.width: 1
        border.color: theme.line
        implicitHeight: inner.implicitHeight + pad * 2
        ColumnLayout { id: inner; anchors.fill: parent; anchors.margins: parent.pad; spacing: 10 }
    }
    component Kicker: T { font.pixelSize: 12; font.weight: Font.Bold; font.letterSpacing: 1.6; color: theme.muted }
    // una acción grande con ícono (Enviar archivos, Hacer sonar…)
    component Tile: Rectangle {
        id: tl
        property string icon: ""
        property string title: ""
        property string sub: ""
        signal clicked()
        Layout.fillWidth: true
        implicitHeight: 104
        radius: 16
        color: tma.containsMouse ? theme.cardHi : theme.alpha(theme.fg, 0.04)
        border.width: 1; border.color: theme.line
        transform: Translate { y: tma.pressed ? 1 : (tma.containsMouse ? -2 : 0) }
        Behavior on color { ColorAnimation { duration: 140 } }
        ColumnLayout {
            anchors.fill: parent; anchors.margins: 16
            spacing: 4
            Rectangle {
                implicitWidth: 40; implicitHeight: 40; radius: 12
                color: theme.alpha(win.mint, 0.16)
                Sym { anchors.centerIn: parent; text: tl.icon; size: 22; fill: 1; color: win.mint }
            }
            Item { Layout.fillHeight: true }
            T { Layout.fillWidth: true; text: tl.title; font.pixelSize: 15; font.weight: Font.Bold }
            T { Layout.fillWidth: true; text: tl.sub; font.pixelSize: 12; color: theme.muted }
        }
        MouseArea { id: tma; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: tl.clicked() }
    }
    // dibujo de un celular (o tablet) con la batería
    component Phone: Item {
        property bool tablet: false
        property int battery: -1
        property bool online: true
        implicitWidth: tablet ? 104 : 76; implicitHeight: 132
        Rectangle {
            anchors.fill: parent
            radius: 18
            color: "transparent"
            border.width: 5; border.color: parent.online ? win.ink : theme.alpha(win.ink, 0.45)
            Rectangle { anchors.horizontalCenter: parent.horizontalCenter; y: 10; width: 22; height: 5; radius: 3; color: win.ink; opacity: 0.6 }
            // la carga, como líquido que llena el celular
            Rectangle {
                visible: parent.parent.battery >= 0
                anchors.left: parent.left; anchors.right: parent.right; anchors.bottom: parent.bottom; anchors.margins: 11
                height: (parent.height - 34) * Math.max(0.06, parent.parent.battery / 100)
                radius: 8
                color: theme.alpha(win.ink, 0.22)
            }
        }
    }

    // ------------------------------------------------------------------ 1. presentar y activar
    Item {
        anchors.fill: parent
        visible: win.screen_ === "intro"
        ColumnLayout {
            anchors.centerIn: parent
            width: Math.min(parent.width - 80, 860)
            spacing: 22
            Image { Layout.alignment: Qt.AlignHCenter; source: assetsDir + "/quantum-link.svg"; sourceSize: Qt.size(220, 220); Layout.preferredWidth: 110; Layout.preferredHeight: 110 }
            T { Layout.fillWidth: true; horizontalAlignment: Text.AlignHCenter; text: tr.t("Conecta tu celular a tu PC"); font.pixelSize: 38; font.weight: Font.Black }
            T { Layout.fillWidth: true; horizontalAlignment: Text.AlignHCenter; wrapMode: Text.Wrap; color: theme.muted; font.pixelSize: 16
                text: tr.t("Como «Vínculo móvil» de Windows, pero sin cuentas: todo pasa por tu Wi-Fi, directo entre tu celular y tu PC.") }
            GridLayout {
                Layout.fillWidth: true
                columns: 2; columnSpacing: 12; rowSpacing: 12
                Repeater {
                    model: [
                        { i: "notifications", t: tr.t("Las notificaciones del celular en tu PC") },
                        { i: "swap_horiz", t: tr.t("Archivos y fotos de ida y vuelta") },
                        { i: "content_paste", t: tr.t("Copia en uno y pega en el otro") },
                        { i: "ring_volume", t: tr.t("Hazlo sonar si no lo encuentras") }
                    ]
                    Rectangle {
                        required property var modelData
                        Layout.fillWidth: true; implicitHeight: 58; radius: 16
                        color: theme.card; border.width: 1; border.color: theme.line
                        RowLayout {
                            anchors.fill: parent; anchors.margins: 14; spacing: 12
                            Sym { text: modelData.i; size: 22; fill: 1; color: win.mint }
                            T { Layout.fillWidth: true; text: modelData.t; font.pixelSize: 14; font.weight: Font.DemiBold }
                        }
                    }
                }
            }
            Btn { Layout.alignment: Qt.AlignHCenter; primary: true; icon: "link"; text: tr.t("Activar Quantum Link"); implicitHeight: 48; onClicked: link.enable() }
            T { Layout.fillWidth: true; horizontalAlignment: Text.AlignHCenter; color: theme.muted; font.pixelSize: 12; wrapMode: Text.Wrap
                text: tr.t("Usa KDE Connect, de código abierto. Tu PC se deja ver solo en tu red de casa, y nada se vincula sin que lo aceptes.") }
        }
    }

    // ------------------------------------------------------------------ solicitudes de vincular (arriba, en cualquier pantalla)
    Column {
        id: reqs
        z: 20
        anchors.horizontalCenter: parent.horizontalCenter
        y: 18
        spacing: 10
        Repeater {
            model: link.enabled ? link.requests : []
            Rectangle {
                required property var modelData
                width: Math.min(win.width - 60, 720); height: 64; radius: 18
                color: theme.cardHi; border.width: 2; border.color: win.mint
                RowLayout {
                    anchors.fill: parent; anchors.leftMargin: 18; anchors.rightMargin: 12; spacing: 12
                    Sym { text: modelData.type === "tablet" ? "tablet_android" : "smartphone"; size: 26; fill: 1; color: win.mint }
                    T { Layout.fillWidth: true; text: "«" + modelData.name + "» " + tr.t("quiere vincularse con este PC"); font.weight: Font.DemiBold; font.pixelSize: 15 }
                    Btn { text: tr.t("Rechazar"); onClicked: link.reject(modelData.id) }
                    Btn { primary: true; text: tr.t("Aceptar"); onClicked: link.accept(modelData.id) }
                }
            }
        }
    }

    // ------------------------------------------------------------------ 2. vincular
    Flickable {
        anchors.fill: parent
        visible: win.screen_ === "setup"
        contentHeight: setupCol.implicitHeight + 60
        clip: true
        ColumnLayout {
            id: setupCol
            x: 36; y: 30 + (link.requests.length ? 80 : 0); width: parent.width - 72
            spacing: 18
            RowLayout {
                Layout.fillWidth: true
                T { Layout.fillWidth: true; text: tr.t("Vincula tu celular"); font.pixelSize: 30; font.weight: Font.Black }
                Btn { visible: link.hasPaired; icon: "arrow_back"; text: tr.t("Volver"); onClicked: link.adding(false) }
            }
            T { Layout.fillWidth: true; wrapMode: Text.Wrap; color: theme.muted; font.pixelSize: 15
                text: tr.t("Solo se hace una vez. Tu celular y tu PC tienen que estar conectados al mismo Wi-Fi.") }
            RowLayout {
                Layout.fillWidth: true
                spacing: 18
                // paso 1: instalar KDE Connect
                Card {
                    Layout.fillWidth: true
                    Layout.alignment: Qt.AlignTop
                    Kicker { text: tr.t("PASO 1") }
                    T { text: tr.t("Instala KDE Connect en tu celular"); font.pixelSize: 18; font.weight: Font.Bold }
                    T { Layout.fillWidth: true; wrapMode: Text.Wrap; color: theme.muted; text: tr.t("Apunta la cámara del celular a uno de estos códigos:") }
                    RowLayout {
                        Layout.fillWidth: true
                        spacing: 14
                        Repeater {
                            model: link.stores
                            ColumnLayout {
                                required property var modelData
                                Layout.fillWidth: true
                                spacing: 6
                                Rectangle {
                                    Layout.alignment: Qt.AlignHCenter
                                    implicitWidth: 136; implicitHeight: 136; radius: 14; color: "white"
                                    Image { anchors.fill: parent; anchors.margins: 10; source: modelData.qr; smooth: false; fillMode: Image.PreserveAspectFit }
                                    MouseArea { anchors.fill: parent; cursorShape: Qt.PointingHandCursor; onClicked: Qt.openUrlExternally(modelData.url) }
                                }
                                T { Layout.alignment: Qt.AlignHCenter; text: modelData.name; font.weight: Font.Bold }
                                T { Layout.alignment: Qt.AlignHCenter; text: modelData.sub; font.pixelSize: 12; color: theme.muted }
                            }
                        }
                    }
                }
                // paso 2: elegirlo aquí
                Card {
                    Layout.preferredWidth: 400
                    Layout.alignment: Qt.AlignTop
                    Kicker { text: tr.t("PASO 2") }
                    T { text: tr.t("Ábrelo y elige tu celular aquí"); font.pixelSize: 18; font.weight: Font.Bold }
                    RowLayout {
                        spacing: 10
                        Rectangle {
                            implicitWidth: 12; implicitHeight: 12; radius: 6; color: win.mint
                            SequentialAnimation on opacity { loops: Animation.Infinite; running: win.screen_ === "setup"
                                NumberAnimation { to: 0.25; duration: 700 } NumberAnimation { to: 1; duration: 700 } }
                        }
                        T { text: link.ready ? tr.t("Buscando celulares en tu Wi-Fi…") : tr.t("Iniciando…"); color: theme.muted }
                    }
                    Repeater {
                        model: link.nearby
                        Rectangle {
                            required property var modelData
                            Layout.fillWidth: true; implicitHeight: 62; radius: 14
                            color: theme.alpha(theme.fg, 0.05)
                            RowLayout {
                                anchors.fill: parent; anchors.margins: 12; spacing: 12
                                Sym { text: modelData.type === "tablet" ? "tablet_android" : "smartphone"; size: 26; color: win.mint }
                                T { Layout.fillWidth: true; text: modelData.name; font.weight: Font.DemiBold }
                                Btn { primary: modelData.pairState === 0; text: modelData.pairState === 1 ? tr.t("Esperando…") : tr.t("Vincular"); onClicked: link.pair(modelData.id) }
                            }
                        }
                    }
                    T { Layout.fillWidth: true; wrapMode: Text.Wrap; font.pixelSize: 12; color: theme.muted
                        text: tr.t("¿No aparece? Revisa que los dos estén en el mismo Wi-Fi y abre KDE Connect en el celular. Tu PC aparece allá como «") + link.myName + "»." }
                }
            }
        }
    }

    // ------------------------------------------------------------------ 3. el celular vinculado
    Item {
        id: devView
        anchors.fill: parent
        anchors.margins: 26
        anchors.topMargin: 26 + (link.requests.length ? 80 : 0)
        visible: win.screen_ === "device"
        RowLayout {
            anchors.fill: parent
            spacing: 20
            // izquierda: el celular y lo que puedes hacer
            ColumnLayout {
                Layout.fillWidth: true
                Layout.minimumWidth: 480
                Layout.fillHeight: true
                spacing: 18
                Rectangle {
                    Layout.fillWidth: true
                    implicitHeight: 200
                    radius: 24
                    gradient: Gradient {
                        orientation: Gradient.Horizontal
                        GradientStop { position: 0; color: win.mint }
                        GradientStop { position: 1; color: Qt.lighter(win.mint, 1.25) }
                    }
                    RowLayout {
                        anchors.fill: parent; anchors.margins: 32; spacing: 30
                        Phone { tablet: !!win.dev && win.dev.type === "tablet"; battery: win.dev ? win.dev.battery : -1; online: !!win.dev && win.dev.reachable }
                        ColumnLayout {
                            Layout.fillWidth: true
                            spacing: 6
                            RowLayout {
                                spacing: 8
                                Rectangle { implicitWidth: 10; implicitHeight: 10; radius: 5; color: !!win.dev && win.dev.reachable ? "#0f6b4f" : theme.alpha(win.ink, 0.4) }
                                T { text: !!win.dev && win.dev.reachable ? tr.t("Conectado") : tr.t("Fuera de alcance"); color: win.ink; font.weight: Font.Bold; font.pixelSize: 13 }
                            }
                            T { Layout.fillWidth: true; text: win.dev ? win.dev.name : ""; color: win.ink; font.pixelSize: 32; font.weight: Font.Black }
                            T {
                                visible: !!win.dev && win.dev.battery >= 0
                                text: win.dev ? (win.dev.battery + "% " + (win.dev.charging ? tr.t("· cargando") : tr.t("de batería"))) : ""
                                color: win.ink; font.pixelSize: 16; opacity: 0.8
                            }
                            T {
                                visible: !!win.dev && !win.dev.reachable
                                Layout.fillWidth: true; wrapMode: Text.Wrap
                                text: tr.t("Conecta el celular al mismo Wi-Fi y abre KDE Connect.")
                                color: win.ink; opacity: 0.8
                            }
                        }
                    }
                }
                Kicker { text: tr.t("CON TU CELULAR") }
                GridLayout {
                    Layout.fillWidth: true
                    columns: 3; columnSpacing: 14; rowSpacing: 14
                    enabled: !!win.dev && win.dev.reachable
                    opacity: enabled ? 1 : 0.45
                    Tile { icon: "upload_file"; title: tr.t("Enviar archivos"); sub: tr.t("O suéltalos en esta ventana"); onClicked: fileDlg.open() }
                    Tile { icon: "chat"; title: tr.t("Enviar texto o enlace"); sub: tr.t("Llega a su portapapeles"); onClicked: { textBox.visible = true; textIn.forceActiveFocus(); } }
                    Tile { icon: "content_paste"; title: tr.t("Pasar lo copiado"); sub: tr.t("Lo que copiaste en el PC"); onClicked: link.sendClipboard() }
                    Tile { icon: "ring_volume"; title: tr.t("Hacerlo sonar"); sub: tr.t("Aunque esté en silencio"); onClicked: link.ring() }
                    Tile { icon: "folder_open"; title: tr.t("Ver sus archivos"); sub: tr.t("Fotos, descargas, música…"); onClicked: link.browse() }
                    Tile { icon: "notifications_active"; title: tr.t("Mandarle un aviso"); sub: tr.t("Para saber que funciona"); onClicked: link.ping() }
                }
                // enviar un texto
                Card {
                    id: textBox
                    visible: false
                    Layout.fillWidth: true
                    pad: 14
                    RowLayout {
                        Layout.fillWidth: true
                        spacing: 10
                        Rectangle {
                            Layout.fillWidth: true; implicitHeight: 42; radius: 21
                            color: theme.alpha(theme.fg, 0.06); border.width: 2; border.color: textIn.activeFocus ? win.mint : "transparent"
                            TextInput {
                                id: textIn
                                anchors.fill: parent; anchors.leftMargin: 18; anchors.rightMargin: 18
                                verticalAlignment: TextInput.AlignVCenter; clip: true
                                font.family: theme.font; font.pixelSize: 14; color: theme.fg; selectionColor: win.mint
                                onAccepted: sendT.clicked()
                                T { anchors.verticalCenter: parent.verticalCenter; visible: !textIn.text; text: tr.t("Escribe o pega un texto o un enlace"); color: theme.muted }
                            }
                        }
                        Btn { id: sendT; primary: true; icon: "send"; text: tr.t("Enviar"); onClicked: { link.sendText(textIn.text); textIn.text = ""; textBox.visible = false; } }
                        Btn { text: tr.t("Cancelar"); onClicked: textBox.visible = false }
                    }
                }
                Item { Layout.fillHeight: true }
            }
            // derecha: notificaciones, música y ajustes
            ColumnLayout {
                Layout.preferredWidth: 380
                Layout.maximumWidth: 380
                Layout.minimumWidth: 380
                Layout.fillHeight: true
                spacing: 16
                Card {
                    Layout.fillWidth: true
                    Layout.fillHeight: true
                    Kicker { text: tr.t("NOTIFICACIONES DEL CELULAR") }
                    T { visible: link.notifs.length === 0; Layout.fillWidth: true; wrapMode: Text.Wrap; color: theme.muted
                        text: tr.t("Aquí aparecen las notificaciones de tu celular. También te llegan como notificación del escritorio.") }
                    ListView {
                        Layout.fillWidth: true
                        Layout.fillHeight: true
                        clip: true
                        spacing: 8
                        model: link.notifs
                        delegate: Rectangle {
                            required property var modelData
                            width: ListView.view.width; height: nc.implicitHeight + 20; radius: 12
                            color: theme.alpha(theme.fg, 0.05)
                            ColumnLayout {
                                id: nc
                                x: 12; y: 10; width: parent.width - 48
                                spacing: 2
                                T { text: modelData.app; font.pixelSize: 11; font.weight: Font.Bold; color: win.mint }
                                T { Layout.fillWidth: true; text: modelData.title; font.weight: Font.DemiBold }
                                T { Layout.fillWidth: true; text: modelData.text; color: theme.muted; font.pixelSize: 13; wrapMode: Text.Wrap; maximumLineCount: 2 }
                            }
                            Sym {
                                visible: modelData.dismissable
                                anchors.right: parent.right; anchors.top: parent.top; anchors.margins: 8
                                text: "close"; size: 18; color: theme.muted
                                MouseArea { anchors.fill: parent; anchors.margins: -6; cursorShape: Qt.PointingHandCursor; onClicked: link.dismiss(modelData.id) }
                            }
                        }
                    }
                }
                Card {
                    visible: !!link.media.title
                    Layout.fillWidth: true
                    Kicker { text: tr.t("SONANDO EN EL CELULAR") + (link.media.player ? " · " + link.media.player : "") }
                    RowLayout {
                        Layout.fillWidth: true
                        spacing: 12
                        Rectangle { implicitWidth: 46; implicitHeight: 46; radius: 12; color: theme.alpha(win.mint, 0.16)
                                    Sym { anchors.centerIn: parent; text: "music_note"; size: 24; fill: 1; color: win.mint } }
                        ColumnLayout {
                            Layout.fillWidth: true; spacing: 0
                            T { Layout.fillWidth: true; text: link.media.title || ""; font.weight: Font.Bold }
                            T { Layout.fillWidth: true; text: link.media.artist || ""; color: theme.muted; font.pixelSize: 13 }
                        }
                        Repeater {
                            model: [{ i: "skip_previous", a: "Previous" }, { i: link.media.playing ? "pause" : "play_arrow", a: "PlayPause" }, { i: "skip_next", a: "Next" }]
                            Rectangle {
                                required property var modelData
                                implicitWidth: 38; implicitHeight: 38; radius: 19
                                color: modelData.a === "PlayPause" ? win.mint : (mma.containsMouse ? theme.alpha(theme.fg, 0.12) : "transparent")
                                Sym { anchors.centerIn: parent; text: modelData.i; size: 22; fill: 1; color: modelData.a === "PlayPause" ? win.ink : theme.fg }
                                MouseArea { id: mma; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: link.media_(modelData.a) }
                            }
                        }
                    }
                }
                Card {
                    Layout.fillWidth: true
                    Kicker { text: tr.t("AJUSTES") }
                    RowLayout {
                        Layout.fillWidth: true
                        T { Layout.fillWidth: true; text: tr.t("Tu PC se ve como «") + link.myName + "»"; color: theme.muted; font.pixelSize: 13 }
                        Btn { text: tr.t("Cambiar"); onClicked: { nameBox.visible = !nameBox.visible; nameIn.text = link.myName; nameIn.forceActiveFocus(); } }
                    }
                    RowLayout {
                        id: nameBox
                        visible: false
                        Layout.fillWidth: true
                        Rectangle {
                            Layout.fillWidth: true; implicitHeight: 38; radius: 19
                            color: theme.alpha(theme.fg, 0.06); border.width: 2; border.color: nameIn.activeFocus ? win.mint : "transparent"
                            TextInput { id: nameIn; anchors.fill: parent; anchors.leftMargin: 14; anchors.rightMargin: 14; verticalAlignment: TextInput.AlignVCenter
                                        clip: true; maximumLength: 40; font.family: theme.font; font.pixelSize: 14; color: theme.fg
                                        onAccepted: { link.setName(text); nameBox.visible = false; } }
                        }
                        Btn { primary: true; text: tr.t("Guardar"); onClicked: { link.setName(nameIn.text); nameBox.visible = false; } }
                    }
                    RowLayout {
                        Layout.fillWidth: true
                        T { Layout.fillWidth: true; text: tr.t("Lo que mande el celular llega a Descargas"); color: theme.muted; font.pixelSize: 13 }
                        Btn { text: tr.t("Abrir"); onClicked: link.openDownloads() }
                    }
                    RowLayout {
                        Layout.fillWidth: true
                        spacing: 8
                        Btn { icon: "add"; text: tr.t("Otro celular"); onClicked: link.adding(true) }
                        Item { Layout.fillWidth: true }
                        Btn { icon: "link_off"; text: tr.t("Desvincular"); onClicked: link.unpair(win.dev.id) }
                    }
                }
            }
        }
    }

    // soltar archivos en la ventana: se envían al celular
    DropArea {
        id: drop
        anchors.fill: parent
        enabled: win.screen_ === "device" && !!win.dev && win.dev.reachable
        onDropped: d => {
            const paths = d.formats.indexOf("application/x-quantum-paths") >= 0
                ? d.getDataAsString("application/x-quantum-paths").split("\n").filter(p => p.indexOf("/") === 0) : d.urls;
            link.sendFiles(paths);
            d.acceptProposedAction();
        }
    }
    Rectangle {
        anchors.fill: parent
        visible: drop.containsDrag
        color: theme.alpha(theme.bg, 0.86)
        z: 50
        Rectangle {
            anchors.fill: parent; anchors.margins: 24; radius: 26
            color: "transparent"; border.width: 3; border.color: win.mint
            ColumnLayout {
                anchors.centerIn: parent; spacing: 12
                Sym { Layout.alignment: Qt.AlignHCenter; text: "send_to_mobile"; size: 64; fill: 1; color: win.mint }
                T { Layout.alignment: Qt.AlignHCenter; text: tr.t("Suelta para enviar a ") + (win.dev ? win.dev.name : ""); font.pixelSize: 22; font.weight: Font.Bold }
            }
        }
    }

    FileDialog {
        id: fileDlg
        title: tr.t("Enviar archivos al celular")
        fileMode: FileDialog.OpenFiles
        onAccepted: link.sendFiles(selectedFiles)
    }

    // aviso abajo
    Rectangle {
        id: toast
        property string text: ""
        anchors.horizontalCenter: parent.horizontalCenter
        y: parent.height - (opacity > 0 ? 76 : 50)
        width: tt.implicitWidth + 40; height: 44; radius: 22
        color: theme.cardHi; border.width: 1; border.color: theme.line
        opacity: 0
        z: 60
        Behavior on opacity { NumberAnimation { duration: 200 } }
        Behavior on y { NumberAnimation { duration: 220; easing.type: Easing.OutCubic } }
        T { id: tt; anchors.centerIn: parent; text: toast.text; font.weight: Font.DemiBold }
        Timer { id: toastT; interval: 3200; onTriggered: toast.opacity = 0 }
    }
    Connections {
        target: link
        function onToast(t) { toast.text = t; toast.opacity = 1; toastT.restart(); }
    }
}
