import QtQuick
import QtQuick.Layouts
import QtQuick.Controls.Basic
import QtQuick.Window

// Quantum Salud: a la izquierda la salud del sistema y lo que hay que arreglar; a la derecha el almacenamiento,
// la salud del disco, Cronos y la revisión diaria. Botones al estilo Nimbus: menta sólido con texto oscuro.
Window {
    id: win
    width: 1280
    height: 840
    minimumWidth: 1000
    minimumHeight: 660
    visible: true
    title: tr.t("Quantum Salud")
    color: theme.bg

    Theme { id: theme }
    readonly property color mint: "#5ce1b9"
    readonly property color mint2: "#8aeccd"
    readonly property color ink: "#0f1a17"
    readonly property var dotColor: ({ ok: "#5ce1b9", warn: "#ffc76b", error: "#ff6b6b", info: "#7b9cff" })

    // botón Nimbus: principal (menta) o normal (panel); se eleva al pasar el mouse y se hunde al presionar
    component Btn: Rectangle {
        id: b
        property string text: ""
        property bool primary: false
        property bool enabledB: true
        signal clicked()
        implicitWidth: lbl.implicitWidth + 34
        implicitHeight: 40
        radius: 13
        opacity: enabledB ? 1 : 0.45
        color: primary ? (ma.containsMouse ? win.mint2 : win.mint) : (ma.containsMouse ? theme.alpha(theme.fg, 0.14) : theme.alpha(theme.fg, 0.08))
        border.width: primary ? 0 : 1
        border.color: theme.line
        transform: Translate { y: ma.pressed ? 1 : (ma.containsMouse ? -1 : 0) }
        scale: ma.pressed ? 0.97 : 1
        Behavior on color { ColorAnimation { duration: 140 } }
        Behavior on scale { NumberAnimation { duration: 120 } }
        T { id: lbl; anchors.centerIn: parent; text: b.text; font.pixelSize: 14; font.weight: Font.DemiBold; color: b.primary ? win.ink : theme.fg }
        MouseArea { id: ma; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; enabled: b.enabledB; onClicked: b.clicked() }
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
    component Dot: Rectangle { property string st: "ok"; width: 12; height: 12; radius: 6; color: win.dotColor[st] || win.dotColor.info }
    component Bar: Rectangle {
        property real value: 0
        height: 10; radius: 5; color: theme.alpha(theme.fg, 0.08)
        property bool alarm: false
        Rectangle { width: parent.width * Math.max(0.02, Math.min(1, parent.value)); height: parent.height; radius: 5
            color: !parent.alarm ? win.mint : parent.value > 0.9 ? "#ff6b6b" : parent.value > 0.8 ? "#ffc76b" : win.mint }
    }

    RowLayout { Layout.fillWidth: true
        anchors.fill: parent
        anchors.margins: 26
        spacing: 22

        // ---------------------------------------------------------------- izquierda
        Flickable {
            Layout.fillWidth: true
            Layout.fillHeight: true
            contentHeight: left.implicitHeight
            clip: true
            boundsBehavior: Flickable.StopAtBounds
            ScrollBar.vertical: ScrollBar { policy: ScrollBar.AsNeeded }
            ColumnLayout {
                id: left
                width: parent.width
                spacing: 14

                // encabezado: anillo de salud + resumen
                Rectangle {
                    Layout.fillWidth: true
                    implicitHeight: 220
                    radius: 22
                    border.width: 1; border.color: theme.line
                    gradient: Gradient {
                        orientation: Gradient.Horizontal
                        GradientStop { position: 0; color: theme.serp ? "#2a1c26" : "#2a2170" }
                        GradientStop { position: 0.6; color: theme.serp ? "#1f171d" : "#1b1840" }
                        GradientStop { position: 1; color: theme.card }
                    }
                    RowLayout { Layout.fillWidth: true
                        anchors.fill: parent
                        anchors.margins: 28
                        spacing: 28
                        Item {
                            Layout.preferredWidth: 164; Layout.preferredHeight: 164
                            Canvas {
                                id: ring
                                anchors.fill: parent
                                property real v: salud.checking ? 0 : salud.score / 100
                                Behavior on v { NumberAnimation { duration: 900; easing.type: Easing.OutCubic } }
                                onVChanged: requestPaint()
                                onPaint: {
                                    const c = getContext("2d"); c.reset();
                                    c.lineWidth = 16; c.lineCap = "round";
                                    c.strokeStyle = Qt.rgba(1, 1, 1, 0.1); c.beginPath(); c.arc(82, 82, 70, 0, Math.PI * 2); c.stroke();
                                    c.strokeStyle = salud.score >= 85 ? "#5ce1b9" : salud.score >= 60 ? "#ffc76b" : "#ff6b6b";
                                    c.beginPath(); c.arc(82, 82, 70, -Math.PI / 2, -Math.PI / 2 + Math.PI * 2 * v); c.stroke();
                                }
                            }
                            ColumnLayout {
                                anchors.centerIn: parent
                                spacing: 0
                                T { Layout.alignment: Qt.AlignHCenter; text: salud.checking ? "…" : salud.score + "%"; font.pixelSize: 40; font.weight: Font.Black }
                                T { Layout.alignment: Qt.AlignHCenter; text: tr.t("salud"); color: theme.muted; font.pixelSize: 13 }
                            }
                        }
                        ColumnLayout {
                            Layout.fillWidth: true
                            spacing: 8
                            T {
                                Layout.fillWidth: true
                                text: salud.checking ? tr.t("Revisando tu PC…") : salud.todo === 0 ? tr.t("Tu PC está sano") :
                                      salud.todo === 1 ? tr.t("Encontramos 1 cosa por mejorar") : tr.t("Encontramos %1 cosas por mejorar").arg(salud.todo)
                                font.pixelSize: 30; font.weight: Font.Black
                            }
                            T {
                                Layout.fillWidth: true
                                wrapMode: Text.WordWrap
                                text: tr.t("Quantum revisa actualizaciones, servidores, claves de firma, servicios, espacio, teclado y errores del disco.")
                                color: theme.muted; font.pixelSize: 14
                            }
                            RowLayout { Layout.fillWidth: true
                                Layout.topMargin: 8
                                spacing: 10
                                Btn { text: tr.t("Reparar todo"); primary: true; visible: salud.canFixAll; enabledB: !salud.live && salud.work !== "running"; onClicked: salud.fixAll() }
                                Btn { text: tr.t("Revisar de nuevo"); enabledB: !salud.checking; onClicked: salud.check() }
                                T { text: salud.lastText; color: theme.muted; font.pixelSize: 13 }
                            }
                        }
                    }
                }

                // avance de una reparación
                Card {
                    Layout.fillWidth: true
                    visible: salud.work !== ""
                    RowLayout { Layout.fillWidth: true
                        spacing: 12
                        BusyIndicator { running: salud.work === "running"; visible: running; Layout.preferredWidth: 28; Layout.preferredHeight: 28 }
                        Dot { visible: salud.work !== "running"; st: salud.work === "done" ? "ok" : "error" }
                        T { Layout.fillWidth: true; text: salud.workText; font.pixelSize: 16; font.weight: Font.DemiBold }
                        Btn { text: tr.t("Cerrar"); visible: salud.work !== "running"; onClicked: salud.closeWork() }
                    }
                    T { Layout.fillWidth: true; visible: salud.workLog !== ""; text: salud.workLog; color: theme.muted; font.pixelSize: 13; font.family: "JetBrains Mono"; wrapMode: Text.Wrap; elide: Text.ElideNone }
                }

                Card {
                    id: diskCard
                    Layout.fillWidth: true
                    readonly property bool hasErrors: salud.diskStatus.state === "error"
                    property bool showMemoryHelp: false

                    RowLayout {
                        Layout.fillWidth: true
                        spacing: 14
                        Dot { st: salud.diskStatus.state; Layout.alignment: Qt.AlignTop; Layout.topMargin: 6 }
                        ColumnLayout {
                            Layout.fillWidth: true
                            spacing: 4
                            T { text: tr.t("Estado del disco"); font.pixelSize: 17; font.weight: Font.Bold }
                            T { Layout.fillWidth: true; text: salud.diskStatus.detail; color: theme.muted; font.pixelSize: 14; wrapMode: Text.WordWrap; elide: Text.ElideNone }
                        }
                    }
                    Flow {
                        Layout.fillWidth: true
                        visible: diskCard.hasErrors
                        spacing: 8
                        Btn { text: tr.t("Revisar el disco"); primary: true; enabledB: !salud.live && salud.work !== "running"; onClicked: salud.scrubDisk() }
                        Btn { text: tr.t("Cómo probar la memoria"); onClicked: diskCard.showMemoryHelp = !diskCard.showMemoryHelp }
                    }
                    T {
                        Layout.fillWidth: true
                        visible: diskCard.hasErrors && diskCard.showMemoryHelp
                        text: tr.t("Reinicia y elige la prueba de memoria si aparece en el menú de arranque. Si no aparece, inicia Memtest86+ desde un USB.")
                        color: theme.muted
                        font.pixelSize: 14
                        wrapMode: Text.WordWrap
                        elide: Text.ElideNone
                    }
                }

                // problemas
                Repeater {
                    model: salud.problems
                    delegate: Card {
                        required property var modelData
                        Layout.fillWidth: true
                        RowLayout { Layout.fillWidth: true
                            spacing: 14
                            Dot { st: modelData.state; Layout.alignment: Qt.AlignTop; Layout.topMargin: 6 }
                            ColumnLayout {
                                Layout.fillWidth: true
                                spacing: 4
                                T { Layout.fillWidth: true; text: modelData.title; font.pixelSize: 17; font.weight: Font.Bold; wrapMode: Text.WordWrap; elide: Text.ElideNone }
                                T { Layout.fillWidth: true; text: modelData.detail; color: theme.muted; font.pixelSize: 14; wrapMode: Text.WordWrap; elide: Text.ElideNone }
                            }
                            Btn {
                                visible: modelData.fix !== ""
                                text: modelData.label
                                primary: modelData.state === "error"
                                enabledB: !(salud.live && modelData.root) && salud.work !== "running"
                                onClicked: salud.fix([modelData.fix])
                            }
                        }
                    }
                }

                // en orden
                Card {
                    Layout.fillWidth: true
                    visible: salud.oks.length > 0
                    T { text: tr.t("En orden"); font.pixelSize: 17; font.weight: Font.Bold }
                    Repeater {
                        model: salud.oks
                        delegate: RowLayout { Layout.fillWidth: true
                            required property var modelData
                            spacing: 10
                            Dot { st: "ok"; width: 10; height: 10 }
                            T { text: modelData; color: theme.muted; font.pixelSize: 14 }
                        }
                    }
                }
                Item { implicitHeight: 6 }
            }
        }

        // ---------------------------------------------------------------- derecha
        Flickable {
            Layout.preferredWidth: 440
            Layout.fillHeight: true
            contentHeight: right.implicitHeight
            clip: true
            boundsBehavior: Flickable.StopAtBounds
            ColumnLayout {
                id: right
                width: parent.width
                spacing: 14

                Card {
                    Layout.fillWidth: true
                    T { text: tr.t("ALMACENAMIENTO"); color: theme.muted; font.pixelSize: 12; font.weight: Font.DemiBold; font.letterSpacing: 1 }
                    Repeater {
                        model: salud.disks
                        delegate: RowLayout { Layout.fillWidth: true
                            required property var modelData
                            spacing: 12
                            T { text: modelData.name; Layout.preferredWidth: 96; font.pixelSize: 15 }
                            Bar { Layout.fillWidth: true; value: modelData.used; alarm: true }
                            T { text: modelData.free; color: theme.muted; font.pixelSize: 13 }
                        }
                    }
                    // archivos repetidos
                    RowLayout { Layout.fillWidth: true
                        Layout.topMargin: 6
                        spacing: 12
                        Sym { text: "file_copy"; size: 24; color: theme.muted }
                        ColumnLayout {
                            Layout.fillWidth: true
                            spacing: 0
                            T { text: !salud.dupes ? tr.t("Archivos repetidos") : salud.dupes.count === 0 ? tr.t("Sin archivos repetidos") : tr.t("%1 archivos repetidos").arg(salud.dupes.count); font.pixelSize: 15; font.weight: Font.DemiBold }
                            T { Layout.fillWidth: true; text: salud.scanning === "dupes" ? tr.t("Buscando…") : !salud.dupes ? tr.t("Copias de 1 MB o más en tu carpeta") : salud.dupes.count === 0 ? tr.t("Nada que limpiar") : tr.t("Ocupan %1 de más").arg(salud.dupes.wasted); color: theme.muted; font.pixelSize: 13 }
                        }
                        Btn { text: !salud.dupes ? tr.t("Buscar") : tr.t("Buscar de nuevo"); enabledB: salud.scanning === ""; onClicked: salud.findDupes() }
                    }
                    ColumnLayout {
                        visible: !!salud.dupes && salud.dupes.count > 0
                        spacing: 6
                        Repeater {
                            model: salud.dupes ? salud.dupes.groups : []
                            delegate: T { required property var modelData; Layout.fillWidth: true; text: modelData.size + " · " + modelData.files.join("  ·  ") + (modelData.more ? " …" : ""); color: theme.muted; font.pixelSize: 12 }
                        }
                        Btn { text: tr.t("Enviar las copias a la papelera"); onClicked: salud.trashDupes() }
                    }
                    // lo que más ocupa
                    RowLayout { Layout.fillWidth: true
                        Layout.topMargin: 6
                        spacing: 12
                        Sym { text: "folder_open"; size: 24; color: theme.muted }
                        ColumnLayout {
                            Layout.fillWidth: true
                            spacing: 0
                            T { text: tr.t("Lo que más ocupa"); font.pixelSize: 15; font.weight: Font.DemiBold }
                            T { Layout.fillWidth: true; text: salud.scanning === "du" ? tr.t("Midiendo tus carpetas…") : salud.du.length ? salud.du.slice(0, 3).map(d => d.name + " " + d.size).join(" · ") : tr.t("Tus carpetas, de mayor a menor"); color: theme.muted; font.pixelSize: 13 }
                        }
                        Btn { text: tr.t("Ver"); enabledB: salud.scanning === ""; onClicked: salud.measure() }
                    }
                    Repeater {
                        model: salud.du
                        delegate: RowLayout { Layout.fillWidth: true
                            required property var modelData
                            spacing: 10
                            T { text: modelData.name; Layout.preferredWidth: 110; font.pixelSize: 13 }
                            Bar { Layout.fillWidth: true; value: modelData.part; height: 8 }
                            T { text: modelData.size; color: theme.muted; font.pixelSize: 12 }
                            Btn { text: tr.t("Abrir"); implicitHeight: 30; onClicked: salud.openPath(modelData.path) }
                        }
                    }
                }

                Card {
                    Layout.fillWidth: true
                    RowLayout { Layout.fillWidth: true
                        spacing: 14
                        Sym { text: "hard_drive"; size: 30; color: theme.muted }
                        ColumnLayout {
                            Layout.fillWidth: true
                            spacing: 2
                            T { text: tr.t("Salud del disco"); font.pixelSize: 17; font.weight: Font.Bold }
                            T { Layout.fillWidth: true; text: salud.diskModel + " · " + salud.diskHealth.when; color: theme.muted; font.pixelSize: 13 }
                        }
                        Rectangle {
                            visible: salud.diskHealth.state === "ok" || salud.diskHealth.state === "fail"
                            radius: 999; implicitHeight: 28; implicitWidth: hl.implicitWidth + 24
                            color: salud.diskHealth.state === "ok" ? theme.alpha(win.mint, 0.15) : Qt.rgba(1, 0.42, 0.42, 0.15)
                            T { id: hl; anchors.centerIn: parent; text: salud.diskHealth.state === "ok" ? tr.t("Sano") : tr.t("Fallando"); font.pixelSize: 13; font.weight: Font.DemiBold; color: salud.diskHealth.state === "ok" ? win.mint : "#ff6b6b" }
                        }
                        Btn { visible: salud.diskHealth.state !== "ok" && salud.diskHealth.state !== "fail"; text: tr.t("Revisar"); enabledB: !salud.live && salud.work !== "running"; onClicked: salud.checkDisk() }
                    }
                }

                Card {
                    Layout.fillWidth: true
                    RowLayout { Layout.fillWidth: true
                        spacing: 14
                        Image { source: "file:///usr/share/icons/hicolor/scalable/apps/quantum-cronos.svg"; sourceSize: Qt.size(104, 104); Layout.preferredWidth: 52; Layout.preferredHeight: 52; visible: status === Image.Ready }
                        ColumnLayout {
                            Layout.fillWidth: true
                            spacing: 2
                            T { text: tr.t("¿Nada funcionó?"); font.pixelSize: 17; font.weight: Font.Bold }
                            T { Layout.fillWidth: true; wrapMode: Text.WordWrap; elide: Text.ElideNone; text: tr.t("Vuelve a como estaba antes de la última actualización, sin perder tus archivos."); color: theme.muted; font.pixelSize: 13 }
                        }
                    }
                    Btn { text: tr.t("Abrir Cronos"); onClicked: salud.openCronos() }
                }

                Card {
                    Layout.fillWidth: true
                    T { text: tr.t("REVISIÓN AUTOMÁTICA"); color: theme.muted; font.pixelSize: 12; font.weight: Font.DemiBold; font.letterSpacing: 1 }
                    RowLayout { Layout.fillWidth: true
                        spacing: 12
                        ColumnLayout {
                            Layout.fillWidth: true
                            spacing: 2
                            T { text: tr.t("Avisarme si algo falla"); font.pixelSize: 15; font.weight: Font.DemiBold }
                            T { Layout.fillWidth: true; text: tr.t("Revisa una vez al día, en silencio."); color: theme.muted; font.pixelSize: 13 }
                        }
                        // interruptor Nimbus
                        Rectangle {
                            width: 46; height: 26; radius: 13
                            color: salud.auto ? win.mint : theme.alpha(theme.fg, 0.14)
                            Behavior on color { ColorAnimation { duration: 160 } }
                            Rectangle { width: 20; height: 20; radius: 10; y: 3; x: salud.auto ? 23 : 3; color: salud.auto ? win.ink : theme.fg
                                Behavior on x { NumberAnimation { duration: 220; easing.type: Easing.OutBack } } }
                            MouseArea { anchors.fill: parent; cursorShape: Qt.PointingHandCursor; onClicked: salud.setAuto(!salud.auto) }
                        }
                    }
                }
            }
        }
    }

    // aviso breve abajo al centro
    Rectangle {
        id: toast
        property string msg: ""
        anchors.horizontalCenter: parent.horizontalCenter
        y: parent.height - (shown ? 70 : -10)
        property bool shown: false
        Behavior on y { NumberAnimation { duration: 260; easing.type: Easing.OutCubic } }
        radius: 14; color: "#173328"; implicitHeight: 44; implicitWidth: tm.implicitWidth + 36
        T { id: tm; anchors.centerIn: parent; text: toast.msg; color: win.mint; font.pixelSize: 14; font.weight: Font.DemiBold }
        Timer { id: th; interval: 3200; onTriggered: toast.shown = false }
        Connections { target: salud; function onToast(m) { toast.msg = m; toast.shown = true; th.restart(); } }
    }
}
