import QtQuick
import QtQuick.Window
import QtQuick.Controls

// Actualizaciones: una sola pantalla que cambia según el estado (buscando, al día, hay, actualizando, listo, error).
// Arriba, el emblema (un anillo que gira mientras busca y se llena mientras actualiza) y el título; abajo, el detalle.
// Las animaciones solo corren mientras pasa algo: quieta, la ventana no se redibuja.
ApplicationWindow {
    id: win
    width: 960
    height: 680
    minimumWidth: 760
    minimumHeight: 560
    visible: true
    title: tr.t("Actualizaciones")
    color: theme.bg
    font.family: theme.font

    property Theme theme: Theme {}
    readonly property string st: act.estado
    readonly property bool trabajando: st === "buscando" || st === "actualizando"
    property bool detalles: false
    property bool avisoCerrar: false

    onClosing: close => {
        if (act.ocupado()) { close.accepted = false; win.avisoCerrar = true; avisoTimer.restart(); }
    }
    Timer { id: avisoTimer; interval: 3500; onTriggered: win.avisoCerrar = false }
    onStChanged: if (st === "buscando" || st === "hay" || st === "aldia") detalles = false

    // ---------------------------------------------------------------- piezas
    component Btn: Rectangle {
        id: b
        property string text
        property string icon: ""
        property bool primary: false
        signal clicked()
        implicitWidth: row.implicitWidth + 40
        implicitHeight: 44
        radius: 22
        color: primary ? "transparent" : (ma.containsMouse ? theme.cardHi : theme.card)
        border.width: primary ? 0 : 1
        border.color: theme.line
        scale: ma.pressed ? 0.96 : (ma.containsMouse ? 1.03 : 1)
        Behavior on scale { NumberAnimation { duration: 160; easing.type: Easing.OutCubic } }
        Behavior on color { ColorAnimation { duration: 150 } }
        Rectangle {
            anchors.fill: parent; radius: parent.radius; visible: b.primary
            gradient: Gradient {
                orientation: Gradient.Horizontal
                GradientStop { position: 0; color: theme.cyan }
                GradientStop { position: 0.55; color: theme.indigo }
                GradientStop { position: 1; color: theme.violet }
            }
            opacity: ma.containsMouse ? 1 : 0.92
        }
        Row {
            id: row
            anchors.centerIn: parent
            spacing: 8
            Sym { visible: b.icon !== ""; text: b.icon; size: 19; color: b.primary ? "#ffffff" : theme.fg; anchors.verticalCenter: parent.verticalCenter }
            T { text: b.text; font.pixelSize: 14; font.weight: Font.DemiBold; color: b.primary ? "#ffffff" : theme.fg; anchors.verticalCenter: parent.verticalCenter }
        }
        MouseArea { id: ma; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: b.clicked() }
    }

    // aparece subiendo un poco (para las tarjetas, una tras otra)
    component Entra: Item {
        id: en
        property int orden: 0
        opacity: 0
        transform: Translate { id: sube; y: 18 }
        Component.onCompleted: entra.start()
        SequentialAnimation {
            id: entra
            PauseAnimation { duration: 70 * en.orden }
            ParallelAnimation {
                NumberAnimation { target: en; property: "opacity"; to: 1; duration: 380; easing.type: Easing.OutCubic }
                NumberAnimation { target: sube; property: "y"; to: 0; duration: 520; easing.type: Easing.OutBack; easing.overshoot: 1.2 }
            }
        }
    }

    component Tarjeta: Rectangle {
        radius: theme.r
        color: theme.card
        border.width: 1
        border.color: theme.line
    }

    // ---------------------------------------------------------------- cabecera: emblema + título
    Item {
        id: cabecera
        anchors { left: parent.left; right: parent.right; top: parent.top; margins: 40 }
        height: 160

        // el emblema
        Item {
            id: emblema
            width: 150; height: 150
            anchors.verticalCenter: parent.verticalCenter

            // halo
            Rectangle {
                anchors.centerIn: parent
                width: 150; height: 150; radius: 75
                opacity: win.st === "error" || win.st === "sinred" ? 0.10 : 0.16
                gradient: Gradient {
                    GradientStop { position: 0; color: win.st === "error" || win.st === "sinred" ? theme.danger : theme.cyan }
                    GradientStop { position: 1; color: win.st === "error" || win.st === "sinred" ? theme.danger : theme.violet }
                }
            }
            // anillo: pista + arco con degradado (Canvas: se vuelve a pintar solo cuando cambia el avance)
            Canvas {
                id: anillo
                anchors.centerIn: parent
                width: 132; height: 132
                property real valor: win.st === "actualizando" ? act.progreso
                                     : (win.st === "listo" || win.st === "aldia" || win.st === "hay") ? 1
                                     : win.st === "buscando" ? 0.28 : 1
                property bool error: win.st === "error" || win.st === "sinred"
                Behavior on valor { NumberAnimation { duration: 650; easing.type: Easing.OutCubic } }
                onValorChanged: requestPaint()
                onErrorChanged: requestPaint()
                onPaint: {
                    const g = getContext("2d");
                    g.reset();
                    const c = width / 2, r = c - 8;
                    g.lineWidth = 9; g.lineCap = "round";
                    g.strokeStyle = theme.alpha(theme.fg, 0.08);
                    g.beginPath(); g.arc(c, c, r, 0, Math.PI * 2); g.stroke();
                    if (valor <= 0.001) return;
                    let grad;
                    if (error) grad = theme.danger;
                    else {
                        grad = g.createConicalGradient(c, c, Math.PI / 2);
                        grad.addColorStop(0, theme.cyan); grad.addColorStop(0.5, theme.indigo); grad.addColorStop(1, theme.violet);
                    }
                    g.strokeStyle = grad;
                    g.beginPath(); g.arc(c, c, r, -Math.PI / 2, -Math.PI / 2 + Math.PI * 2 * Math.min(1, valor), false); g.stroke();
                }
                // gira mientras busca
                RotationAnimation on rotation { running: win.st === "buscando"; from: 0; to: 360; duration: 1100; loops: Animation.Infinite }
                Connections { target: win; function onStChanged() { if (win.st !== "buscando") anillo.rotation = 0; } }
            }
            // centro: ícono o porcentaje
            Sym {
                id: icono
                anchors.centerIn: parent
                visible: win.st !== "actualizando"
                size: 54
                fill: 1
                color: win.st === "error" || win.st === "sinred" ? theme.danger : theme.fg
                text: win.st === "buscando" ? "travel_explore" : win.st === "hay" ? "downloading"
                      : win.st === "sinred" ? "wifi_off" : win.st === "error" ? "error" : "check"
                onTextChanged: pop.restart()
                SequentialAnimation {
                    id: pop
                    NumberAnimation { target: icono; property: "scale"; to: 0.4; duration: 90 }
                    NumberAnimation { target: icono; property: "scale"; to: 1; duration: 520; easing.type: Easing.OutBack; easing.overshoot: 2.2 }
                }
            }
            T {
                anchors.centerIn: parent
                visible: win.st === "actualizando"
                text: Math.round(act.progreso * 100) + "%"
                font.pixelSize: 32; font.weight: Font.Bold
            }
            // destello de estrellas al terminar
            Repeater {
                model: 8
                Sym {
                    id: chispa
                    required property int index
                    text: "star"; fill: 1; size: 14 + (index % 3) * 4
                    color: index % 2 ? theme.cyan : "#5CE1B9"
                    x: emblema.width / 2 - width / 2; y: emblema.height / 2 - height / 2
                    opacity: 0
                    property real ang: index / 8 * Math.PI * 2 + 0.3
                    Connections {
                        target: win
                        function onStChanged() { if (win.st === "listo") vuela.restart(); }
                    }
                    ParallelAnimation {
                        id: vuela
                        NumberAnimation { target: chispa; property: "x"; from: emblema.width / 2 - chispa.width / 2; to: emblema.width / 2 - chispa.width / 2 + Math.cos(chispa.ang) * 108; duration: 900; easing.type: Easing.OutCubic }
                        NumberAnimation { target: chispa; property: "y"; from: emblema.height / 2 - chispa.height / 2; to: emblema.height / 2 - chispa.height / 2 + Math.sin(chispa.ang) * 108; duration: 900; easing.type: Easing.OutCubic }
                        SequentialAnimation {
                            NumberAnimation { target: chispa; property: "opacity"; to: 1; duration: 120 }
                            NumberAnimation { target: chispa; property: "opacity"; to: 0; duration: 780; easing.type: Easing.InCubic }
                        }
                        NumberAnimation { target: chispa; property: "rotation"; from: 0; to: 180; duration: 900 }
                    }
                }
            }
        }

        // título, subtítulo y botones
        Column {
            id: textos
            anchors { left: emblema.right; leftMargin: 36; right: parent.right; verticalCenter: parent.verticalCenter }
            spacing: 8
            T {
                id: titulo
                width: parent.width
                font.pixelSize: 32; font.weight: Font.Bold
                text: win.st === "buscando" ? tr.t("Buscando actualizaciones…")
                      : win.st === "aldia" ? tr.t("Tu Quantum está al día")
                      : win.st === "hay" ? (act.total === 1 ? tr.t("Hay 1 actualización") : tr.t("Hay %1 actualizaciones").arg(act.total))
                      : win.st === "actualizando" ? tr.t("Actualizando tu Quantum")
                      : win.st === "listo" ? (act.reinicio.length ? tr.t("Listo. Reinicia para terminar") : tr.t("Todo quedó al día"))
                      : win.st === "sinred" ? tr.t("Sin conexión") : tr.t("Algo no salió bien")
                onTextChanged: cambioTitulo.restart()
            }
            T {
                id: sub
                width: parent.width
                wrapMode: Text.WordWrap; maximumLineCount: 2
                font.pixelSize: 15; color: theme.muted
                text: {
                    if (win.st === "buscando") return tr.t("Revisando Quantum, el sistema y tus apps. No hace falta la contraseña.");
                    if (win.st === "aldia") return act.revisado + ". " + tr.t("Quantum revisa solo cada 3 horas y te avisa.");
                    if (win.st === "hay") {
                        const p = [];
                        if (act.quantum.length) p.push(tr.t("%1 de Quantum").arg(act.quantum.length));
                        if (act.sistema.length) p.push(tr.t("%1 del sistema").arg(act.sistema.length));
                        if (act.apps.length) p.push(act.apps.length === 1 ? tr.t("1 app") : tr.t("%1 apps").arg(act.apps.length));
                        return p.join(" · ") + (act.tamano ? "  ·  " + tr.t("%1 para descargar").arg(act.tamano) : "");
                    }
                    if (win.st === "actualizando") return act.actual;
                    if (win.st === "listo") return act.reinicio.length ? tr.t("Se actualizó %1. Los cambios se aplican al reiniciar.").arg(act.reinicio.map(n => /^(El|La|Los|Las) /.test(n) ? n.charAt(0).toLowerCase() + n.slice(1) : n).join(", "))
                                                                       : tr.t("Ya tienes lo último de Quantum, del sistema y de tus apps.");
                    return act.error;
                }
            }
            Item { width: 1; height: 8 }
            Row {
                spacing: 10
                Btn { visible: win.st === "hay"; primary: true; icon: "download"; text: tr.t("Actualizar todo"); onClicked: act.actualizar() }
                Btn { visible: win.st === "hay" || win.st === "aldia"; icon: "refresh"; text: tr.t("Buscar de nuevo"); onClicked: act.buscar() }
                Btn { visible: win.st === "listo" && act.reinicio.length > 0; primary: true; icon: "restart_alt"; text: tr.t("Reiniciar ahora"); onClicked: act.reiniciar() }
                Btn { visible: win.st === "listo"; text: act.reinicio.length ? tr.t("Más tarde") : tr.t("Cerrar"); onClicked: act.cerrar() }
                Btn { visible: win.st === "error" || win.st === "sinred"; primary: true; icon: "refresh"; text: tr.t("Reintentar"); onClicked: act.buscar() }
                Btn { visible: win.st === "aldia" && act.reinicio.length > 0; primary: true; icon: "restart_alt"; text: tr.t("Reiniciar ahora"); onClicked: act.reiniciar() }
                Btn {
                    visible: win.st === "actualizando" || win.st === "listo" || win.st === "error"
                    icon: win.detalles ? "expand_more" : "terminal"
                    text: win.detalles ? tr.t("Ocultar detalles") : tr.t("Ver detalles")
                    onClicked: win.detalles = !win.detalles
                }
            }
        }
        // el título entra de nuevo cuando cambia el estado
        ParallelAnimation {
            id: cambioTitulo
            NumberAnimation { target: textos; property: "opacity"; from: 0.2; to: 1; duration: 380; easing.type: Easing.OutCubic }
            NumberAnimation { target: textos; property: "anchors.leftMargin"; from: 52; to: 36; duration: 520; easing.type: Easing.OutCubic }
        }
    }

    // ---------------------------------------------------------------- contenido
    Item {
        id: cuerpo
        anchors { left: parent.left; right: parent.right; top: cabecera.bottom; bottom: parent.bottom; leftMargin: 40; rightMargin: 40; topMargin: 24; bottomMargin: 32 }

        // --- hay: la lista en grupos
        Loader {
            anchors.fill: parent
            active: win.st === "hay"
            sourceComponent: Flickable {
                id: fl
                contentHeight: col.height
                clip: true
                boundsBehavior: Flickable.StopAtBounds
                ScrollBar.vertical: ScrollBar { policy: fl.contentHeight > fl.height ? ScrollBar.AsNeeded : ScrollBar.AlwaysOff }
                Column {
                    id: col
                    width: fl.width - 14
                    spacing: 14

                    // Quantum, con sus novedades
                    Entra {
                        orden: 0; width: col.width; height: tq.height; visible: act.quantum.length > 0
                        Tarjeta {
                            id: tq
                            width: parent.width; height: cq.height + 40
                            border.color: theme.alpha(theme.indigo, 0.45)
                            Rectangle {     // filo de color arriba
                                anchors { left: parent.left; right: parent.right; top: parent.top; leftMargin: theme.r; rightMargin: theme.r; topMargin: 0 }
                                height: 2; radius: 1
                                gradient: Gradient { orientation: Gradient.Horizontal
                                    GradientStop { position: 0; color: theme.cyan } GradientStop { position: 0.5; color: theme.indigo } GradientStop { position: 1; color: theme.violet } }
                            }
                            Column {
                                id: cq
                                anchors { left: parent.left; right: parent.right; top: parent.top; margins: 22 }
                                spacing: 14
                                Row {
                                    spacing: 12
                                    Image { source: "file:///usr/share/icons/hicolor/scalable/apps/quantum-center.svg"; width: 34; height: 34; sourceSize: Qt.size(68, 68)
                                        onStatusChanged: if (status === Image.Error) source = assetsDir + "/quantum-actualizaciones.svg" }
                                    Column {
                                        anchors.verticalCenter: parent.verticalCenter
                                        T { text: tr.t("Quantum"); font.pixelSize: 17; font.weight: Font.DemiBold }
                                        T { text: tr.t("Mejoras de Quantum Linux, hechas con la comunidad"); font.pixelSize: 13; color: theme.muted }
                                    }
                                }
                                Repeater {
                                    model: act.quantum
                                    Column {
                                        required property var modelData
                                        width: cq.width
                                        spacing: 6
                                        Row {
                                            spacing: 10
                                            T { text: modelData.nombre; font.pixelSize: 15; font.weight: Font.DemiBold }
                                            Rectangle {
                                                anchors.verticalCenter: parent.verticalCenter
                                                height: 22; radius: 11; width: ver.implicitWidth + 16
                                                color: theme.alpha(theme.indigo, 0.18)
                                                T { id: ver; anchors.centerIn: parent; font.pixelSize: 12; color: theme.accent
                                                    text: modelData.de.replace(/^1\.0\.0-/, "") + "  →  " + modelData.a.replace(/^1\.0\.0-/, "") }
                                            }
                                        }
                                        Repeater {
                                            model: modelData.novedades && modelData.novedades.length ? modelData.novedades : [modelData.desc || tr.t("Arreglos y mejoras.")]
                                            Row {
                                                required property var modelData
                                                spacing: 10
                                                leftPadding: 2
                                                Rectangle { width: 6; height: 6; radius: 3; color: theme.cyan; anchors.top: parent.top; anchors.topMargin: 8 }
                                                T { width: cq.width - 30; text: modelData; wrapMode: Text.WordWrap; font.pixelSize: 14; color: theme.muted; elide: Text.ElideNone }
                                            }
                                        }
                                    }
                                }
                            }
                        }
                    }

                    // Sistema: lo importante con nombre, el resto plegado
                    Entra {
                        orden: 1; width: col.width; height: ts.height; visible: act.sistema.length > 0
                        Tarjeta {
                            id: ts
                            width: parent.width; height: cs.height + 40
                            property bool abierto: false
                            Behavior on height { NumberAnimation { duration: 320; easing.type: Easing.OutCubic } }
                            Column {
                                id: cs
                                anchors { left: parent.left; right: parent.right; top: parent.top; margins: 22 }
                                spacing: 14
                                Row {
                                    spacing: 12
                                    Rectangle { width: 34; height: 34; radius: 10; color: theme.alpha(theme.cyan, 0.15)
                                        Sym { anchors.centerIn: parent; text: "deployed_code"; size: 20; color: theme.cyan } }
                                    Column {
                                        anchors.verticalCenter: parent.verticalCenter
                                        T { text: tr.t("Sistema"); font.pixelSize: 17; font.weight: Font.DemiBold }
                                        T { text: act.sistema.length === 1 ? tr.t("1 paquete de Arch Linux") : tr.t("%1 paquetes de Arch Linux").arg(act.sistema.length); font.pixelSize: 13; color: theme.muted }
                                    }
                                }
                                Flow {
                                    width: cs.width
                                    spacing: 8
                                    Repeater {
                                        model: {
                                            const vistos = [], out = [];
                                            for (const p of act.sistema) if (p.nombre && !vistos.includes(p.nombre)) { vistos.push(p.nombre); out.push(p); }
                                            return out.slice(0, 8);
                                        }
                                        Rectangle {
                                            required property var modelData
                                            height: 34; radius: 17; width: chip.implicitWidth + 28
                                            color: theme.cardHi
                                            Row {
                                                id: chip
                                                anchors.centerIn: parent
                                                spacing: 8
                                                T { text: modelData.nombre; font.pixelSize: 13; font.weight: Font.Medium }
                                                T { text: modelData.a.replace(/^\d+:/, "").replace(/-\d+$/, "").replace(/\+.*$/, ""); font.pixelSize: 12; color: theme.muted }
                                            }
                                        }
                                    }
                                }
                                T {
                                    text: (ts.abierto ? tr.t("Ocultar la lista") : tr.t("Ver los %1 paquetes").arg(act.sistema.length)) + (ts.abierto ? "  ▴" : "  ▾")
                                    font.pixelSize: 13; font.weight: Font.DemiBold; color: theme.accent
                                    MouseArea { anchors.fill: parent; cursorShape: Qt.PointingHandCursor; onClicked: ts.abierto = !ts.abierto }
                                }
                                Column {
                                    visible: ts.abierto
                                    width: cs.width
                                    spacing: 2
                                    Repeater {
                                        model: ts.abierto ? act.sistema : []
                                        Item {
                                            required property var modelData
                                            width: cs.width; height: 26
                                            T { anchors.left: parent.left; text: modelData.paquete; font.pixelSize: 13; width: parent.width * 0.45 }
                                            T { anchors.right: parent.right; text: modelData.de + "  →  " + modelData.a; font.pixelSize: 12; color: theme.muted }
                                        }
                                    }
                                }
                            }
                        }
                    }

                    // Apps de Flatpak
                    Entra {
                        orden: 2; width: col.width; height: ta.height; visible: act.apps.length > 0
                        Tarjeta {
                            id: ta
                            width: parent.width; height: ca.height + 40
                            Column {
                                id: ca
                                anchors { left: parent.left; right: parent.right; top: parent.top; margins: 22 }
                                spacing: 12
                                Row {
                                    spacing: 12
                                    Rectangle { width: 34; height: 34; radius: 10; color: theme.alpha("#5CE1B9", 0.15)
                                        Sym { anchors.centerIn: parent; text: "apps"; size: 20; color: "#5CE1B9" } }
                                    Column {
                                        anchors.verticalCenter: parent.verticalCenter
                                        T { text: tr.t("Apps"); font.pixelSize: 17; font.weight: Font.DemiBold }
                                        T { text: tr.t("De Flathub, instaladas desde Quantum Store"); font.pixelSize: 13; color: theme.muted }
                                    }
                                }
                                Repeater {
                                    model: act.apps
                                    Item {
                                        required property var modelData
                                        width: ca.width; height: 28
                                        T { anchors.left: parent.left; text: modelData.nombre; font.pixelSize: 14 }
                                        T { anchors.right: parent.right; text: modelData.a; font.pixelSize: 12; color: theme.muted }
                                    }
                                }
                            }
                        }
                    }
                    Item { width: 1; height: 4 }
                }
            }
        }

        // --- actualizando: las etapas y la barra
        Loader {
            id: progresoL
            anchors { left: parent.left; right: parent.right; top: parent.top }
            active: win.st === "actualizando" || win.st === "listo" || (win.st === "error" && act.etapa > 0)
            sourceComponent: Entra {
                orden: 0
                height: 170
                Tarjeta {
                    anchors.fill: parent
                    Column {
                        anchors { left: parent.left; right: parent.right; verticalCenter: parent.verticalCenter; margins: 26 }
                        spacing: 22
                        // etapas
                        Item {
                            id: etapas
                            width: parent.width; height: 62
                            readonly property var nombres: [tr.t("Preparar"), tr.t("Descargar"), tr.t("Copia de seguridad"), tr.t("Instalar"), tr.t("Terminar"), tr.t("Apps")]
                            readonly property var iconos: ["tune", "download", "shield", "install_desktop", "settings", "apps"]
                            // línea que une las etapas, se llena con el avance
                            Rectangle { id: linea; x: etapas.width / 12; width: etapas.width * 10 / 12; y: 17; height: 3; radius: 2; color: theme.alpha(theme.fg, 0.08) }
                            Rectangle {
                                x: linea.x; y: linea.y; height: 3; radius: 2
                                width: linea.width * Math.min(1, act.etapa / 5)
                                Behavior on width { NumberAnimation { duration: 600; easing.type: Easing.OutCubic } }
                                gradient: Gradient { orientation: Gradient.Horizontal
                                    GradientStop { position: 0; color: theme.cyan } GradientStop { position: 1; color: theme.indigo } }
                            }
                            Repeater {
                                model: 6
                                Item {
                                    id: et
                                    required property int index
                                    readonly property bool hecha: act.etapa > index || win.st === "listo"
                                    readonly property bool actual: act.etapa === index && win.st === "actualizando"
                                    readonly property bool fallo: act.etapa === index && win.st === "error"
                                    x: etapas.width * (index * 2 + 1) / 12 - width / 2
                                    width: etapas.width / 6; height: 62
                                    Rectangle {
                                        id: bola
                                        anchors.horizontalCenter: parent.horizontalCenter
                                        width: 36; height: 36; radius: 18
                                        color: et.fallo ? theme.danger : et.hecha ? "transparent" : et.actual ? theme.cardHi : theme.card
                                        border.width: et.hecha || et.fallo ? 0 : 2
                                        border.color: et.actual ? theme.cyan : theme.alpha(theme.fg, 0.14)
                                        Behavior on color { ColorAnimation { duration: 300 } }
                                        Rectangle {
                                            anchors.fill: parent; radius: 18; visible: et.hecha && !et.fallo
                                            gradient: Gradient { GradientStop { position: 0; color: theme.cyan } GradientStop { position: 1; color: theme.indigo } }
                                        }
                                        Sym {
                                            anchors.centerIn: parent; size: 19; fill: 1
                                            text: et.fallo ? "close" : et.hecha ? "check" : etapas.iconos[et.index]
                                            color: et.hecha || et.fallo ? "#ffffff" : et.actual ? theme.cyan : theme.muted
                                        }
                                        // late mientras es la etapa en curso
                                        SequentialAnimation on scale {
                                            running: et.actual; loops: Animation.Infinite
                                            NumberAnimation { to: 1.1; duration: 700; easing.type: Easing.InOutSine }
                                            NumberAnimation { to: 1.0; duration: 700; easing.type: Easing.InOutSine }
                                            onRunningChanged: if (!running) bola.scale = 1
                                        }
                                    }
                                    T {
                                        anchors { horizontalCenter: parent.horizontalCenter; bottom: parent.bottom }
                                        text: etapas.nombres[et.index]; font.pixelSize: 12
                                        font.weight: et.actual ? Font.DemiBold : Font.Normal
                                        color: et.actual || et.hecha ? theme.fg : theme.muted
                                    }
                                }
                            }
                        }
                        // barra de avance con brillo que corre mientras actualiza
                        Rectangle {
                            id: pista
                            width: parent.width; height: 10; radius: 5
                            color: theme.alpha(theme.fg, 0.08)
                            clip: true
                            Rectangle {
                                id: relleno
                                height: parent.height; radius: 5
                                width: Math.max(10, pista.width * act.progreso)
                                Behavior on width { NumberAnimation { duration: 600; easing.type: Easing.OutCubic } }
                                color: win.st === "error" ? theme.danger : "transparent"
                                gradient: win.st === "error" ? null : grad
                                Gradient { id: grad; orientation: Gradient.Horizontal
                                    GradientStop { position: 0; color: theme.cyan } GradientStop { position: 0.6; color: theme.indigo } GradientStop { position: 1; color: theme.violet } }
                                Rectangle {
                                    id: brillo
                                    width: 90; height: parent.height; visible: win.st === "actualizando"
                                    gradient: Gradient { orientation: Gradient.Horizontal
                                        GradientStop { position: 0; color: "#00ffffff" } GradientStop { position: 0.5; color: "#66ffffff" } GradientStop { position: 1; color: "#00ffffff" } }
                                    NumberAnimation on x { running: win.st === "actualizando"; from: -90; to: relleno.width; duration: 1400; loops: Animation.Infinite }
                                }
                            }
                        }
                    }
                }
            }
        }

        // nota mientras actualiza / aviso al cerrar
        T {
            anchors { left: parent.left; top: progresoL.bottom; topMargin: 16 }
            visible: win.st === "actualizando" && !win.detalles
            width: parent.width; wrapMode: Text.WordWrap
            font.pixelSize: 13; color: win.avisoCerrar ? theme.accent : theme.muted
            text: win.avisoCerrar ? tr.t("Espera a que termine: cerrar ahora podría dejar la actualización a medias.")
                                  : tr.t("Puedes seguir usando tu PC mientras tanto. Antes de instalar se guarda una copia del sistema, por si algo falla.")
        }

        // --- al día / listo / error: una tarjeta tranquila con lo que sigue
        Loader {
            anchors { left: parent.left; right: parent.right; top: parent.top; topMargin: win.st === "listo" || win.st === "error" && act.etapa > 0 ? 190 : 0 }
            active: (win.st === "aldia" || win.st === "listo" || win.st === "error" || win.st === "sinred") && !win.detalles
            sourceComponent: Entra {
                orden: 1
                height: 120
                Tarjeta {
                    anchors.fill: parent
                    Row {
                        anchors { left: parent.left; verticalCenter: parent.verticalCenter; leftMargin: 26 }
                        spacing: 18
                        Rectangle {
                            width: 52; height: 52; radius: 16
                            color: theme.alpha(win.st === "error" || win.st === "sinred" ? theme.danger : (act.reinicio.length ? theme.indigo : "#5CE1B9"), 0.16)
                            Sym {
                                anchors.centerIn: parent; size: 28; fill: 1
                                color: win.st === "error" || win.st === "sinred" ? theme.danger : (act.reinicio.length ? theme.accent : "#5CE1B9")
                                text: win.st === "sinred" ? "wifi_off" : win.st === "error" ? "build" : act.reinicio.length ? "restart_alt" : "verified"
                            }
                        }
                        Column {
                            anchors.verticalCenter: parent.verticalCenter
                            spacing: 4
                            width: cuerpo.width - 140
                            T {
                                font.pixelSize: 16; font.weight: Font.DemiBold
                                text: win.st === "sinred" ? tr.t("Conéctate a internet")
                                      : win.st === "error" && act.etapa === 0 ? tr.t("No se cambió nada")
                                      : win.st === "error" ? tr.t("Tu sistema está a salvo")
                                      : act.reinicio.length ? tr.t("Falta reiniciar")
                                      : win.st === "listo" ? tr.t("Todo actualizado") : tr.t("Nada que hacer por ahora")
                            }
                            T {
                                width: parent.width; wrapMode: Text.WordWrap; maximumLineCount: 2
                                font.pixelSize: 14; color: theme.muted
                                text: win.st === "sinred" ? tr.t("Con Wi-Fi o cable, toca Reintentar.")
                                      : win.st === "error" && act.etapa === 0 ? tr.t("Tu sistema sigue igual que antes. Toca Reintentar en un momento.")
                                      : win.st === "error" ? tr.t("Si algo se instaló a medias, puedes volver al estado de antes desde el menú de arranque (Instantáneas). Los detalles quedaron guardados para Ayuda.")
                                      : act.reinicio.length ? tr.t("Guarda lo que estés haciendo y reinicia cuando quieras. Quantum te lo volverá a recordar.")
                                      : win.st === "listo" ? tr.t("Ya puedes cerrar esta ventana.") : tr.t("Cuando haya algo nuevo, verás un aviso en la barra.")
                            }
                        }
                    }
                }
            }
        }

        // --- detalles: el registro de pacman, en vivo
        Rectangle {
            id: panelDetalles
            anchors { left: parent.left; right: parent.right; bottom: parent.bottom }
            height: win.detalles ? Math.max(120, cuerpo.height - (progresoL.active ? 186 : 0)) : 0
            visible: height > 1
            clip: true
            radius: theme.r
            color: Qt.darker(theme.bg, 1.25)
            border.width: 1; border.color: theme.line
            Behavior on height { NumberAnimation { duration: 380; easing.type: Easing.OutCubic } }
            Flickable {
                id: flLog
                anchors { fill: parent; margins: 16; rightMargin: 100 }
                contentHeight: logText.height
                clip: true
                boundsBehavior: Flickable.StopAtBounds
                ScrollBar.vertical: ScrollBar {}
                Text {
                    id: logText
                    width: flLog.width
                    text: act.log || tr.t("Todavía no hay nada que mostrar.")
                    color: theme.muted
                    font.family: "JetBrains Mono"; font.pixelSize: 12
                    wrapMode: Text.WrapAnywhere
                    onTextChanged: if (win.detalles) Qt.callLater(() => flLog.contentY = Math.max(0, flLog.contentHeight - flLog.height))
                }
            }
            Btn {
                anchors { top: parent.top; right: parent.right; margins: 12 }
                implicitHeight: 34; text: tr.t("Copiar"); icon: "content_copy"
                onClicked: act.copiarDetalles()
            }
        }
    }
}
