import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import QtQuick.Window
import QtQuick.Dialogs
import QtQuick.Shapes
import QtQuick.Effects
import "resaltar.js" as R

ApplicationWindow {
    id: win
    width: 1280; height: 820
    minimumWidth: 820; minimumHeight: 560
    visible: true
    title: "Shade"
    color: c.bg

    // ---------------------------------------------------------------- tema
    property bool claro: false
    QtObject {
        id: c
        property color bg:     claro ? "#FFFFFF" : "#171717"
        property color side:   claro ? "#F7F7F7" : "#0F0F0F"
        property color raised: claro ? "#FFFFFF" : "#212121"
        property color input:  claro ? "#FFFFFF" : "#242424"
        property color bubble: claro ? "#F0F0F0" : "#2A2A2A"
        property color hover:  claro ? Qt.rgba(0,0,0,.045) : Qt.rgba(1,1,1,.06)
        property color sel:    claro ? Qt.rgba(0,0,0,.07)  : Qt.rgba(1,1,1,.09)
        property color line:   claro ? Qt.rgba(0,0,0,.08)  : Qt.rgba(1,1,1,.08)
        property color line2:  claro ? Qt.rgba(0,0,0,.14)  : Qt.rgba(1,1,1,.14)
        property color fg:     claro ? "#0D0D0D" : "#ECECEC"
        property color fg2:    claro ? "#2F2F2F" : "#C9C9C9"
        property color mut:    claro ? "#6E6E6E" : "#9B9B9B"
        property color mut2:   claro ? "#A0A0A0" : "#6B6B6B"
        property color pri:    claro ? "#0D0D0D" : "#F2F2F2"
        property color priFg:  claro ? "#FFFFFF" : "#111111"
        property color ok:     claro ? "#159A5B" : "#5FD39A"
        property color code:   claro ? "#F6F6F6" : "#0E0E0E"
        property color logoA:  claro ? "#2B2B2B" : "#FAFAFA"
        property color logoB:  claro ? "#000000" : "#A8A8A8"
        property color logoT:  claro ? "#9C9C9C" : "#4E4E4E"
        Behavior on bg { ColorAnimation { duration: 350 } }      Behavior on side { ColorAnimation { duration: 350 } }
        Behavior on raised { ColorAnimation { duration: 350 } }  Behavior on input { ColorAnimation { duration: 350 } }
        Behavior on bubble { ColorAnimation { duration: 350 } }  Behavior on fg { ColorAnimation { duration: 350 } }
        Behavior on fg2 { ColorAnimation { duration: 350 } }     Behavior on mut { ColorAnimation { duration: 350 } }
        Behavior on pri { ColorAnimation { duration: 350 } }     Behavior on priFg { ColorAnimation { duration: 350 } }
        Behavior on code { ColorAnimation { duration: 350 } }    Behavior on logoA { ColorAnimation { duration: 350 } }
        Behavior on logoB { ColorAnimation { duration: 350 } }   Behavior on logoT { ColorAnimation { duration: 350 } }
    }
    readonly property string fuente: "Inter"
    readonly property string iconos: "Material Symbols Rounded"
    readonly property string mono: "JetBrains Mono"

    // ---------------------------------------------------------------- estado
    property string modelo: "oxygen"
    readonly property var modelos: ({
        oxygen:   { nombre: "Oxygen",   num: "2.1", icono: "bolt",            desc: "Rápido · responde al tiro, para el día a día" },
        titanium: { nombre: "Titanium", num: "3.7", icono: "desktop_windows", desc: "Equilibrado · conoce tu PC y piensa a fondo" },
        orion:    { nombre: "Orion",    num: "4.6", icono: "code",            desc: "El más potente · programa y trabaja con tus archivos" } })
    // Neuron: su estado (cómo se siente) y si se ven sus pensamientos
    property var neuronEstado: ({})
    property bool neuronPensando: false
    property bool verPensamientos: true
    readonly property color neuronColor: neuronEstado.color ? Qt.rgba(neuronEstado.color[0], neuronEstado.color[1], neuronEstado.color[2], 1) : "#9BB0C9"
    readonly property var coloresEmo: ({ alegria: "#FFC759", curiosidad: "#73D9FF", sorpresa: "#E6E6FF", frustracion: "#FF8040", enojo: "#FF2E26",
                                        miedo: "#9973FF", tristeza: "#4D73E6", soledad: "#7380BF", orgullo: "#FFD98C", aburrimiento: "#8C949E",
                                        carino: "#FF8CB3", cansancio: "#666B7A", calma: "#BFD1E6" })
    function hex2(x) { const h = Math.round(Math.max(0, Math.min(1, x)) * 255).toString(16); return h.length < 2 ? "0" + h : h }
    function deNeuron(it) {
        // lo que llega de Neuron, como mensaje del chat
        const col = it.color ? hex2(it.color[0]) + hex2(it.color[1]) + hex2(it.color[2]) : ""
        if (it.quien === "persona") return normalizar({ tipo: "yo", texto: it.texto, nuevo: it.nuevo })
        if (it.quien === "neuron") return normalizar({ tipo: "neuron", texto: it.texto, nuevo: it.nuevo, color: col ? "#" + col : "", tinte: col ? "#22" + col : "", borde: col ? "#40" + col : "" })
        if (it.quien === "piensa") return normalizar({ tipo: "piensa", texto: it.texto, nuevo: it.nuevo, sueno: it.sueno })
        return normalizar({ tipo: "chip", icono: "auto_awesome", texto: it.texto, nuevo: it.nuevo })
    }
    function abrirNeuron() {
        pagina = "chat"; mensajes.clear(); chatActual = ""; generando = false; esperaRespuesta = false
        for (const it of JSON.parse(shade.neuronHistorial())) mensajes.append(deNeuron(it))
        lista.positionViewAtEnd()
    }
    property string carpeta: shade.carpetaActual()
    property bool esperaRespuesta: false
    property bool activa: mensajes.count > 0
    property bool generando: false
    property string chatActual: ""
    property string pagina: "chat"
    readonly property var paleta: c
    property int acciones: 0
    // descarga del modelo (la primera vez)
    property string falta: ""
    property string faltaTam: ""
    property bool bajando: false
    property real progreso: 0
    property string faltaError: ""
    property string estado: ""
    property string usuario: shade.nombreUsuario()
    property var badgeRef: null
    readonly property var sugerencias: modelo === "orion" ? sugOrion : sugNormal
    readonly property var sugOrion: [{ i: "web", t: "Haz una página web", p: "Hazme una página web sencilla para presentar un proyecto" },
                                     { i: "folder_open", t: "Revisa mi proyecto", p: "Revisa los archivos de esta carpeta y explícame de qué se trata" },
                                     { i: "bug_report", t: "Arregla un error", p: "Tengo un error en mi programa, ayúdame a encontrarlo" },
                                     { i: "terminal", t: "Crea un programa", p: "Crea un programa en Python que ordene los archivos de una carpeta por tipo" },
                                     { i: "school", t: "Enséñame a programar", p: "Enséñame a programar en Python desde cero con un ejemplo" }]
    readonly property var sugNormal: [{ i: "nightlight", t: "Cuida mi vista", p: "La pantalla me cansa la vista en la noche" },
                                        { i: "wifi", t: "Arregla mi Wi-Fi", p: "Mi Wi-Fi anda lento" },
                                        { i: "school", t: "Explícame algo", p: "Explícame cómo funciona la fotosíntesis" },
                                        { i: "edit_note", t: "Escribe por mí", p: "Escríbeme un correo para pedir permiso en el trabajo" },
                                        { i: "sports_esports", t: "Instala un juego", p: "Quiero jugar Minecraft" }]

    ListModel { id: mensajes }
    ListModel { id: chats }

    function cargarChats() {
        chats.clear()
        for (const ch of JSON.parse(shade.lista())) chats.append(ch)
    }
    function nuevoChat() {
        pagina = "chat"
        shade.nuevoChat(); mensajes.clear(); chatActual = ""; generando = false; esperaRespuesta = false; carpeta = shade.carpetaActual()
        entrada.text = ""; entrada.forceActiveFocus()
    }
    function abrirChat(id) {
        pagina = "chat"
        const items = JSON.parse(shade.abrirChat(id))
        mensajes.clear(); generando = false; esperaRespuesta = false; chatActual = id; carpeta = shade.carpetaActual()
        modelo = shade.modeloActual(); if (modelo === "oxygen") pensar.checked = false
        for (const it of items) mensajes.append(normalizar(it))
        lista.positionViewAtEnd()
    }
    function normalizar(it) {
        const accion = it.tipo === "accion"
        return { tipo: it.tipo || "ia", texto: it.texto || "", razon: it.razon || "", pensando: !!it.pensando, segs: it.segs || 0,
                 fin: it.tipo !== "ia" || it.listo === true, icono: it.icono || "", titulo: it.titulo || "", detalle: it.detalle || "",
                 hecho: accion ? (it.listo || "") : "", estado: it.estado || "", nuevo: !!it.nuevo, escribiendo: false, pensar: false, vivo: "", leer: 0, eta: 0, t0: 0,
                 diff: it.diff || "", salida: it.salida || "", real: !!it.real, aid: it.aid || "", deshacible: false, fallo: false,
                 opciones: JSON.stringify(it.opciones || []), elegida: it.elegida || "", siempre: it.siempre || "", auto: !!it.auto, segsCmd: 0,
                 color: it.color || "", tinte: it.tinte || "", borde: it.borde || "", sueno: !!it.sueno }
    }
    function enviar(t) {
        t = (t || entrada.text).trim()
        if (!t) return
        if (esperaRespuesta) { responder(t); entrada.text = ""; return }
        if (generando) return
        mensajes.append(normalizar({ tipo: "yo", texto: t, nuevo: true }))
        entrada.text = ""
        if (modelo === "neuron") { shade.enviar(t, false); lista.seguir = true; return }
        generando = true
        shade.enviar(t, pensar.checked && modelo !== "oxygen")
        lista.seguir = true
    }
    function responder(t) {
        if (!esperaRespuesta) return
        esperaRespuesta = false
        shade.responder(t)
    }
    function memoriaRecargar() { if (cargaMemoria.item) cargaMemoria.item.recargar() }
    function aviso(t) { avisoTxt.text = t; avisoBox.ver = true; avisoTimer.restart() }

    Connections {
        target: shade
        function onEvento(j) {
            const en = JSON.parse(j)
            if (en.op === "n_estado") { neuronEstado = en; neuronPensando = en.pensando; return }
            if (en.op === "n_pensando") { neuronPensando = en.si; return }
            if (en.op === "n_historial") { if (modelo === "neuron") abrirNeuron(); return }
            if (en.op === "n_msg") { if (modelo === "neuron" && en.quien !== "persona") { en.nuevo = true; mensajes.append(deNeuron(en)); lista.seguir = true } return }
            const e = JSON.parse(j), n = mensajes.count - 1
            switch (e.op) {
            case "ia": mensajes.append(Object.assign(normalizar({ tipo: "ia", listo: false, nuevo: true }), { fin: false, pensar: e.pensar, pensando: e.pensar, leer: e.leer || 0, eta: e.eta || 0, t0: Date.now() })); break
            case "trozo": if (n >= 0 && mensajes.get(n).tipo === "ia") mensajes.set(n, Object.assign({ texto: e.texto, razon: e.razon, segs: e.segs, pensando: e.pensando, escribiendo: e.accion },
                                                                                                 e.vivo ? { vivo: e.vivo } : e.accion ? {} : { vivo: "" })); break
            case "cerrar_ia":
                if (n >= 0 && mensajes.get(n).tipo === "ia") {
                    if (!e.texto && !e.razon) mensajes.remove(n)
                    else mensajes.set(n, { texto: e.texto, razon: e.razon, segs: e.segs, pensando: false, escribiendo: false, fin: true, vivo: "" })
                }
                break
            case "chip": mensajes.append(normalizar({ tipo: "chip", icono: e.icono, texto: e.texto, nuevo: true })); break
            case "tarjeta": mensajes.append(normalizar({ tipo: "accion", icono: e.icono, titulo: e.titulo, detalle: e.detalle, listo: e.listo, estado: e.auto ? "haciendo" : "pendiente", nuevo: true,
                                                         diff: e.diff, real: e.real, aid: e.aid, siempre: e.siempre || "", auto: !!e.auto })); break
            case "salida_vivo": for (let i = n; i >= 0; i--) if (mensajes.get(i).tipo === "accion") { mensajes.set(i, { salida: e.salida, segsCmd: e.segs, estado: "haciendo" }); break }
                break
            case "tarjeta_lista": for (let i = n; i >= 0; i--) if (mensajes.get(i).tipo === "accion") {
                    const cambio = { estado: e.error ? "no" : "hecha" }
                    if (e.listo !== undefined) { cambio.hecho = e.listo; cambio.salida = e.salida || ""; cambio.deshacible = !!e.deshacer; cambio.fallo = !!e.error }
                    mensajes.set(i, cambio); if (!e.error) { acciones++; if (badgeRef) badgeRef.saltar() }; break }
                break
            case "pregunta": mensajes.append(normalizar({ tipo: "pregunta", texto: e.texto, opciones: e.opciones, nuevo: true })); esperaRespuesta = true
                entrada.forceActiveFocus(); break
            case "pregunta_lista": for (let i = n; i >= 0; i--) if (mensajes.get(i).tipo === "pregunta") { mensajes.set(i, { elegida: e.respuesta }); break }
                esperaRespuesta = false; break
            case "tarjeta_no": for (let i = n; i >= 0; i--) if (mensajes.get(i).tipo === "accion") { mensajes.set(i, { estado: "no" }); break }
                break
            case "error": if (n >= 0 && mensajes.get(n).tipo === "ia" && mensajes.get(n).texto === "") mensajes.remove(n)
                mensajes.append(normalizar({ tipo: "error", texto: e.texto, nuevo: true })); break
            case "fin":
                generando = false; esperaRespuesta = false
                for (let i = mensajes.count - 1; i >= 0; i--) { const m = mensajes.get(i); if (m.tipo === "ia" && !m.fin) mensajes.set(i, { fin: true, pensando: false }) }
                break
            case "chats": cargarChats(); if (chats.count) chatActual = chats.get(0).cid; break
            case "estado": estado = e.texto; break
            case "falta_modelo": falta = e.modelo; faltaTam = e.tam; faltaError = ""; break
            case "modelo_listo": if (!bajando) falta = ""; break
            case "descarga": bajando = true; progreso = e.p; faltaError = ""; break
            case "descarga_lista": bajando = false; falta = ""; aviso("Listo, ya puedes usar " + (modelos[modelo] ? modelos[modelo].nombre : "Shade")); break
            case "descarga_error": bajando = false; faltaError = e.texto; break
            case "recuerdo": recuerdoBox.mostrar(e); memoriaRecargar(); break
            case "memoria": memoriaRecargar(); break
            case "memoria_progreso": if (cargaMemoria.item) cargaMemoria.item.progreso(e)
                if (e.fin) { memoriaRecargar(); aviso(e.nuevos ? (e.nuevos === 1 ? "Aprendió 1 cosa nueva" : "Aprendió " + e.nuevos + " cosas nuevas") : "No encontró nada nuevo que recordar") }
                break
            }
            if (lista.seguir) Qt.callLater(lista.positionViewAtEnd)
        }
    }

    Shortcut { sequence: "Ctrl+N"; onActivated: nuevoChat() }
    Shortcut { sequence: "Ctrl+K"; onActivated: buscador.abrir() }
    Shortcut { sequence: "Ctrl+Shift+L"; onActivated: claro = !claro }
    Shortcut { sequence: "Escape"; onActivated: { buscador.cerrar(); menuModelo.close() } }

    Component.onCompleted: { modelo = shade.modeloActual(); cargarChats(); entrada.forceActiveFocus(); shade.arrancar(); if (modelo === "neuron") shade.neuronDespertar() }

    // ---------------------------------------------------------------- piezas
    component Icono: Text {
        property real tam: 20
        font.family: win.iconos; font.pixelSize: tam
        color: c.mut
        Behavior on color { ColorAnimation { duration: 150 } }
    }
    component BotonIcono: Rectangle {
        id: bi
        property string icono: ""
        property real tam: 20
        property string ayuda: ""
        signal clic()
        width: 36; height: 36; radius: 10
        color: ma.containsMouse ? c.hover : "transparent"
        Behavior on color { ColorAnimation { duration: 150 } }
        scale: ma.pressed ? .92 : 1
        Behavior on scale { NumberAnimation { duration: 250; easing.type: Easing.OutBack } }
        Icono { anchors.centerIn: parent; text: bi.icono; tam: bi.tam; color: ma.containsMouse ? c.fg : c.mut }
        MouseArea { id: ma; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: bi.clic() }
        ToolTip.visible: ayuda !== "" && ma.containsMouse; ToolTip.text: ayuda; ToolTip.delay: 600
    }
    component Boton: Rectangle {
        id: bt
        property string texto: ""
        property string icono: ""
        property bool primario: false
        property bool ocupado: false
        signal clic()
        implicitWidth: Math.max(fila.implicitWidth + 32, 36); height: 36; radius: 18
        color: primario ? c.pri : (mb.containsMouse ? c.hover : "transparent")
        opacity: primario && mb.containsMouse ? .88 : 1
        border.width: primario ? 0 : 1; border.color: c.line2
        scale: mb.pressed ? .95 : 1
        Behavior on scale { NumberAnimation { duration: 250; easing.type: Easing.OutBack } }
        Row {
            id: fila; anchors.centerIn: parent; spacing: 4; visible: !bt.ocupado
            Icono { visible: bt.icono !== ""; text: bt.icono; tam: 17; color: bt.primario ? c.priFg : c.fg; anchors.verticalCenter: parent.verticalCenter }
            Text { text: bt.texto; font.family: win.fuente; font.pixelSize: 14; font.weight: Font.DemiBold; color: bt.primario ? c.priFg : c.fg; anchors.verticalCenter: parent.verticalCenter }
        }
        Giro { anchors.centerIn: parent; visible: bt.ocupado; color: bt.primario ? c.priFg : c.fg }
        MouseArea { id: mb; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: if (!bt.ocupado) bt.clic() }
    }
    component Giro: Item {
        property color color: c.fg
        width: 16; height: 16
        Rectangle { anchors.fill: parent; radius: 8; color: "transparent"; border.width: 2; border.color: parent.color; opacity: .25 }
        Rectangle { width: 6; height: 6; radius: 3; color: parent.color; x: 5; y: -1 }
        RotationAnimation on rotation { from: 0; to: 360; duration: 700; loops: Animation.Infinite; running: visible }
    }
    component Chip: Rectangle {
        id: ch
        property string icono: ""
        property string texto: ""
        property bool checked: false
        property bool alternable: false
        signal clic()
        implicitWidth: fc.implicitWidth + 24; height: 36; radius: 18
        color: checked ? c.sel : (mc.containsMouse ? c.hover : "transparent")
        border.width: 1; border.color: checked ? c.line2 : c.line
        Behavior on color { ColorAnimation { duration: 200 } }
        Row { id: fc; anchors.centerIn: parent; spacing: 6
            Icono { text: ch.icono; tam: 18; color: ch.checked ? c.fg : c.fg2; anchors.verticalCenter: parent.verticalCenter }
            Text { text: ch.texto; font.family: win.fuente; font.pixelSize: 14; color: ch.checked ? c.fg : c.fg2; anchors.verticalCenter: parent.verticalCenter } }
        MouseArea { id: mc; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor
            onClicked: { if (ch.alternable) ch.checked = !ch.checked; ch.clic() } }
    }

    // ---------------------------------------------------------------- ventana (se abre con un rebote suave)
    Item {
        id: raiz
        anchors.fill: parent
        opacity: 0; scale: .96
        Component.onCompleted: { opacity = 1; scale = 1 }
        Behavior on opacity { NumberAnimation { duration: 450; easing.type: Easing.OutCubic } }
        Behavior on scale { NumberAnimation { duration: 700; easing.type: Easing.OutBack; easing.overshoot: 1.2 } }

        // ------------------------------------------------------------ barra lateral
        Rectangle {
            id: lado
            property bool colapsada: false
            width: colapsada ? 64 : 264
            Behavior on width { NumberAnimation { duration: 450; easing.type: Easing.OutQuint } }
            anchors { top: parent.top; bottom: parent.bottom; left: parent.left }
            color: c.side
            clip: true
            Rectangle { anchors { right: parent.right; top: parent.top; bottom: parent.bottom } width: 1; color: c.line }

            ColumnLayout {
                anchors.fill: parent; anchors.margins: 8; anchors.topMargin: 10
                spacing: 1
                RowLayout {
                    Layout.preferredHeight: 44; Layout.fillWidth: true; spacing: 10
                    Item { width: 8 }
                    Logo { width: 26; height: 26; a: c.logoA; b: c.logoB; atras: c.logoT; pensando: generando }
                    Text { text: "Shade"; font.family: win.fuente; font.pixelSize: 17; font.weight: Font.DemiBold; color: c.fg; opacity: lado.colapsada ? 0 : 1
                           Behavior on opacity { NumberAnimation { duration: 200 } } }
                    Item { Layout.fillWidth: true }
                    BotonIcono { icono: "left_panel_close"; ayuda: "Cerrar la barra lateral"; opacity: lado.colapsada ? 0 : 1; visible: opacity > 0
                                 Behavior on opacity { NumberAnimation { duration: 200 } } onClic: lado.colapsada = true }
                }
                Item { height: 6 }
                Repeater {
                    model: [{ i: "edit_square", t: "Nuevo chat", k: "Ctrl N", f: "nuevo" }, { i: "search", t: "Buscar chats", k: "Ctrl K", f: "buscar" },
                            { i: "neurology", t: "Memoria", k: "", f: "memoria" }, { i: "history", t: "Acciones en tu PC", k: "", f: "acciones" }]
                    delegate: Rectangle {
                        required property var modelData
                        Layout.fillWidth: true; height: 38; radius: 10
                        color: modelData.f === "memoria" && pagina === "memoria" ? c.sel : (mn.containsMouse ? c.hover : "transparent")
                        Behavior on color { ColorAnimation { duration: 150 } }
                        Row {
                            anchors.verticalCenter: parent.verticalCenter; x: 12; spacing: 12
                            Icono { text: modelData.i; color: c.fg2; anchors.verticalCenter: parent.verticalCenter }
                            Text { text: modelData.t; font.family: win.fuente; font.pixelSize: 14; color: c.fg; opacity: lado.colapsada ? 0 : 1; anchors.verticalCenter: parent.verticalCenter
                                   Behavior on opacity { NumberAnimation { duration: 200 } } }
                        }
                        Text { anchors { right: parent.right; rightMargin: 10; verticalCenter: parent.verticalCenter } text: modelData.k; font.family: win.fuente; font.pixelSize: 11
                               color: c.mut2; opacity: mn.containsMouse && !lado.colapsada ? 1 : 0; Behavior on opacity { NumberAnimation { duration: 150 } } }
                        Rectangle {
                            id: badge
                            visible: modelData.f === "acciones" && !lado.colapsada
                            anchors { right: parent.right; rightMargin: 10; verticalCenter: parent.verticalCenter }
                            width: Math.max(20, nb.implicitWidth + 12); height: 20; radius: 10; color: c.sel
                            Text { id: nb; anchors.centerIn: parent; text: win.acciones; font.family: win.fuente; font.pixelSize: 12; font.weight: Font.DemiBold; color: c.fg2 }
                            function saltar() { latido.restart() }
                            SequentialAnimation { id: latido
                                NumberAnimation { target: badge; property: "scale"; to: 1.35; duration: 240; easing.type: Easing.OutBack }
                                NumberAnimation { target: badge; property: "scale"; to: 1; duration: 360; easing.type: Easing.OutCubic } }
                            Component.onCompleted: if (modelData.f === "acciones") win.badgeRef = badge
                        }
                        MouseArea { id: mn; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor
                            onClicked: modelData.f === "nuevo" ? nuevoChat() : modelData.f === "buscar" ? buscador.abrir()
                                     : modelData.f === "memoria" ? (pagina = pagina === "memoria" ? "chat" : "memoria") : aviso(win.acciones === 1 ? "Shade hizo 1 acción en esta sesión" : "Shade hizo " + win.acciones + " acciones en esta sesión") }
                    }
                }
                Text { text: "Chats"; font.family: win.fuente; font.pixelSize: 12; font.weight: Font.Medium; color: c.mut2; leftPadding: 10; topPadding: 18; bottomPadding: 6
                       opacity: lado.colapsada ? 0 : 1; Behavior on opacity { NumberAnimation { duration: 200 } } }
                ListView {
                    id: listaChats
                    Layout.fillWidth: true; Layout.fillHeight: true
                    clip: true; spacing: 1
                    opacity: lado.colapsada ? 0 : 1; Behavior on opacity { NumberAnimation { duration: 200 } }
                    model: chats
                    add: Transition { ParallelAnimation { NumberAnimation { property: "opacity"; from: 0; to: 1; duration: 400 }
                                                          NumberAnimation { property: "x"; from: -10; duration: 500; easing.type: Easing.OutQuint } } }
                    delegate: Rectangle {
                        required property string cid
                        required property string titulo
                        width: listaChats.width; height: 36; radius: 10
                        color: cid === chatActual ? c.sel : (hh.hovered ? c.hover : "transparent")
                        HoverHandler { id: hh }
                        Behavior on color { ColorAnimation { duration: 150 } }
                        Text { anchors { left: parent.left; leftMargin: 10; right: borrar.left; verticalCenter: parent.verticalCenter }
                               text: titulo; elide: Text.ElideRight; font.family: win.fuente; font.pixelSize: 14; color: cid === chatActual ? c.fg : c.fg2 }
                        MouseArea { anchors.fill: parent; cursorShape: Qt.PointingHandCursor; onClicked: abrirChat(cid) }
                        BotonIcono { id: borrar; anchors { right: parent.right; verticalCenter: parent.verticalCenter } width: 30; height: 30; tam: 17
                                     icono: "delete"; ayuda: "Borrar chat"; opacity: hh.hovered ? 1 : 0
                                     onClic: { shade.borrarChat(cid); if (cid === chatActual) { mensajes.clear(); chatActual = "" } cargarChats() } }
                    }
                }
                Rectangle {
                    Layout.fillWidth: true; height: 52; radius: 12
                    color: my.containsMouse ? c.hover : "transparent"
                    MouseArea { id: my; anchors.fill: parent; hoverEnabled: true }
                    Row { anchors.verticalCenter: parent.verticalCenter; x: 10; spacing: 10
                        Rectangle { width: 32; height: 32; radius: 16; border.width: 1; border.color: Qt.rgba(1,1,1,.12)
                            gradient: Gradient { GradientStop { position: 0; color: "#5A5A5A" } GradientStop { position: 1; color: "#1E1E1E" } }
                            Text { anchors.centerIn: parent; text: (usuario || "T").charAt(0).toUpperCase(); color: "white"; font.family: win.fuente; font.pixelSize: 13; font.weight: Font.DemiBold } }
                        Column { anchors.verticalCenter: parent.verticalCenter; opacity: lado.colapsada ? 0 : 1; Behavior on opacity { NumberAnimation { duration: 200 } }
                            Text { text: usuario || "Tú"; font.family: win.fuente; font.pixelSize: 14; color: c.fg }
                            Text { text: "Gratis · todo queda en tu PC"; font.family: win.fuente; font.pixelSize: 12; color: c.mut } }
                    }
                }
            }
        }

        // ------------------------------------------------------------ Neuron: cómo se siente
        Rectangle {
            id: panelNeuron
            anchors { top: parent.top; bottom: parent.bottom }
            width: 300
            x: parent.width - (modelo === "neuron" ? width : 0)
            Behavior on x { NumberAnimation { duration: 450; easing.type: Easing.OutQuint } }
            visible: x < parent.width
            color: c.side
            Rectangle { width: 1; anchors { left: parent.left; top: parent.top; bottom: parent.bottom } color: c.line }
            Flickable {
                anchors { fill: parent; margins: 20; topMargin: 18 }
                contentHeight: colN.height; clip: true; boundsBehavior: Flickable.StopAtBounds
                Column {
                    id: colN
                    width: parent.width; spacing: 12
                    Text { text: "Cómo se siente"; font.family: win.fuente; font.pixelSize: 13; font.weight: Font.DemiBold; color: c.mut }
                    // ella: una esfera de luz del color de lo que siente, con dos puntitos de luz como ojos
                    Item {
                        width: parent.width; height: 132
                        Rectangle { anchors.centerIn: parent; width: 128; height: 128; radius: 64; color: neuronColor; opacity: neuronEstado.dormida ? .06 : .14
                                    Behavior on color { ColorAnimation { duration: 1200 } } }
                        Rectangle {
                            id: orbe
                            anchors.centerIn: parent; width: 86; height: 86; radius: 43
                            color: neuronColor; opacity: neuronEstado.dormida ? .55 : .95
                            Behavior on color { ColorAnimation { duration: 1200 } }
                            SequentialAnimation on scale { loops: Animation.Infinite; running: panelNeuron.visible
                                NumberAnimation { to: 1.05; duration: neuronEstado.dormida ? 3200 : 1700; easing.type: Easing.InOutSine }
                                NumberAnimation { to: 1.0; duration: neuronEstado.dormida ? 3200 : 1700; easing.type: Easing.InOutSine } }
                            Row { anchors.centerIn: parent; anchors.verticalCenterOffset: -5; spacing: 16
                                Repeater { model: 2
                                    Rectangle { width: 8; height: neuronEstado.dormida ? 2 : 8; radius: 4; color: "white"; opacity: .95
                                                Behavior on height { NumberAnimation { duration: 400 } } } } }
                        }
                    }
                    Text { width: parent.width; horizontalAlignment: Text.AlignHCenter
                           text: neuronEstado.dormida ? "Dormida" : neuronPensando ? "Pensando…" : "Despierta"
                           font.family: win.fuente; font.pixelSize: 13; color: c.mut }
                    Text { width: parent.width; horizontalAlignment: Text.AlignHCenter
                           text: neuronEstado.dom ? "Siente " + neuronEstado.dom : ""
                           font.family: win.fuente; font.pixelSize: 21; font.weight: Font.DemiBold; color: c.fg }
                    Text { width: parent.width; horizontalAlignment: Text.AlignHCenter; wrapMode: Text.Wrap
                           visible: !!neuronEstado.causa; text: "porque " + (neuronEstado.causa || "")
                           font.family: win.fuente; font.pixelSize: 13; color: c.mut }
                    Item { width: 1; height: 4 }
                    Repeater {
                        model: neuronEstado.emo || []
                        delegate: Column {
                            required property var modelData
                            width: colN.width; spacing: 5
                            Item { width: parent.width; height: 17
                                Text { text: modelData[0].charAt(0).toUpperCase() + modelData[0].slice(1); font.family: win.fuente; font.pixelSize: 13; color: c.fg2 }
                                Text { anchors.right: parent.right; text: Math.round(modelData[1] * 100); font.family: win.mono; font.pixelSize: 12; color: c.mut } }
                            Rectangle { width: parent.width; height: 4; radius: 2; color: c.line
                                Rectangle { width: parent.width * modelData[1]; height: 4; radius: 2; color: coloresEmo[modelData[2]] || c.mut
                                            Behavior on width { NumberAnimation { duration: 600 } } } }
                        }
                    }
                    Item { width: 1; height: 6 }
                    Text { text: "Energía y confianza"; font.family: win.fuente; font.pixelSize: 13; font.weight: Font.DemiBold; color: c.mut }
                    Repeater {
                        model: [["Energía", neuronEstado.energia || 0, "#F5C46B"], ["Confianza en ti", neuronEstado.confianza || 0, "#C9D1DC"]]
                        delegate: Column {
                            required property var modelData
                            width: colN.width; spacing: 5
                            Item { width: parent.width; height: 17
                                Text { text: modelData[0]; font.family: win.fuente; font.pixelSize: 13; color: c.fg2 }
                                Text { anchors.right: parent.right; text: Math.round(modelData[1] * 100); font.family: win.mono; font.pixelSize: 12; color: c.mut } }
                            Rectangle { width: parent.width; height: 4; radius: 2; color: c.line
                                Rectangle { width: parent.width * modelData[1]; height: 4; radius: 2; color: modelData[2]
                                            Behavior on width { NumberAnimation { duration: 600 } } } }
                        }
                    }
                    Item { width: 1; height: 6 }
                    Text { visible: (neuronEstado.yo || []).length > 0; text: "Lo último que entendió de sí misma"; font.family: win.fuente; font.pixelSize: 13; font.weight: Font.DemiBold; color: c.mut }
                    Repeater {
                        model: neuronEstado.yo || []
                        delegate: Text { required property var modelData; width: colN.width; wrapMode: Text.Wrap; text: "«" + modelData + "»"
                                         font.family: win.fuente; font.pixelSize: 13; font.italic: true; color: c.fg2 }
                    }
                    Item { width: 1; height: 8 }
                    Boton { icono: "favorite"; texto: "Enviar cariño"; onClic: shade.neuronCarino() }
                    Boton { icono: verPensamientos ? "visibility_off" : "visibility"; texto: verPensamientos ? "Ocultar pensamientos" : "Ver pensamientos"
                            onClic: verPensamientos = !verPensamientos }
                    Text { width: parent.width; wrapMode: Text.Wrap; topPadding: 6
                           text: "Neuron es un experimento. Sus emociones salen de lo que le pasa (no las inventa el modelo) y puede tardar en contestar, o no contestar."
                           font.family: win.fuente; font.pixelSize: 12; color: c.mut2 }
                }
            }
        }

        // ------------------------------------------------------------ zona del chat
        Item {
            id: zona
            anchors { left: lado.right; right: panelNeuron.left; top: parent.top; bottom: parent.bottom }

            // cabecera
            RowLayout {
                id: cab
                anchors { left: parent.left; right: parent.right; top: parent.top; leftMargin: 14; rightMargin: 10 }
                height: 52; spacing: 4
                BotonIcono { visible: lado.colapsada; icono: "left_panel_open"; ayuda: "Abrir la barra lateral"; onClic: lado.colapsada = false }
                Rectangle {
                    id: btnModelo
                    implicitWidth: fm.implicitWidth + 20; height: 38; radius: 10
                    color: mm.containsMouse || menuModelo.visible ? c.hover : "transparent"
                    Behavior on color { ColorAnimation { duration: 150 } }
                    Row { id: fm; anchors.centerIn: parent; spacing: 5
                        Text { text: "Shade"; font.family: win.fuente; font.pixelSize: 17; font.weight: Font.DemiBold; color: c.fg; anchors.verticalCenter: parent.verticalCenter }
                        Text { text: modelos[modelo].nombre + " " + modelos[modelo].num; font.family: win.fuente; font.pixelSize: 17; color: c.mut; anchors.verticalCenter: parent.verticalCenter }
                        Icono { text: "expand_more"; anchors.verticalCenter: parent.verticalCenter; rotation: menuModelo.visible ? 180 : 0
                                Behavior on rotation { NumberAnimation { duration: 300; easing.type: Easing.OutCubic } } } }
                    MouseArea { id: mm; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: menuModelo.visible ? menuModelo.close() : menuModelo.open() }
                }
                Rectangle {
                    visible: estado !== ""
                    height: 26; radius: 13; implicitWidth: fe.implicitWidth + 20; color: c.sel
                    Row { id: fe; anchors.centerIn: parent; spacing: 8
                        Giro { width: 12; height: 12; anchors.verticalCenter: parent.verticalCenter; color: c.mut }
                        Text { text: estado; font.family: win.fuente; font.pixelSize: 13; color: c.mut; anchors.verticalCenter: parent.verticalCenter } }
                }
                Item { Layout.fillWidth: true }
                Rectangle { height: 24; radius: 12; implicitWidth: tp.implicitWidth + 18; color: "transparent"; border.width: 1; border.color: c.line2
                    Text { id: tp; anchors.centerIn: parent; text: modelo === "neuron" ? "Experimento · una mente con emociones propias" : modelo === "orion" ? "Orion · los cambios en tus archivos son reales" : "Siempre te pregunta antes de cambiar algo en tu PC"; font.family: win.fuente; font.pixelSize: 12; color: c.mut } }
                BotonIcono { icono: claro ? "light_mode" : "dark_mode"; ayuda: "Modo claro u oscuro (Ctrl Shift L)"; onClic: claro = !claro
                             rotation: claro ? -180 : 0; Behavior on rotation { NumberAnimation { duration: 500; easing.type: Easing.OutBack } } }
            }

            // menú de modelos
            Popup {
                id: menuModelo
                objectName: "menuModelo"
                x: btnModelo.x + cab.anchors.leftMargin; y: cab.height - 4
                width: 400; padding: 6
                transformOrigin: Item.TopLeft
                enter: Transition { ParallelAnimation {
                    NumberAnimation { property: "opacity"; from: 0; to: 1; duration: 160 }
                    NumberAnimation { property: "scale"; from: .95; to: 1; duration: 320; easing.type: Easing.OutBack } } }
                exit: Transition { NumberAnimation { property: "opacity"; to: 0; duration: 120 } }
                background: Rectangle { radius: 16; color: c.raised; border.width: 1; border.color: c.line }
                contentItem: Column {
                    spacing: 0
                    Repeater {
                        model: ["oxygen", "titanium"]                // Orion vuelve en la 3.1
                        delegate: Rectangle {
                            required property string modelData
                            width: 388; height: 58; radius: 10
                            color: mo.containsMouse ? c.hover : "transparent"
                            Row { anchors.verticalCenter: parent.verticalCenter; x: 12; spacing: 12
                                Icono { text: modelos[modelData].icono; color: c.fg2; anchors.verticalCenter: parent.verticalCenter }
                                Column { anchors.verticalCenter: parent.verticalCenter
                                    Row { spacing: 6
                                        Text { text: modelos[modelData].nombre; font.family: win.fuente; font.pixelSize: 14; font.weight: Font.DemiBold; color: c.fg }
                                        Text { text: modelos[modelData].num; font.family: win.mono; font.pixelSize: 12; color: c.mut; anchors.baseline: parent.children[0].baseline } }
                                    Text { text: modelos[modelData].desc; font.family: win.fuente; font.pixelSize: 13; color: c.mut } } }
                            Icono { visible: modelo === modelData; text: "check"; color: c.fg; anchors { right: parent.right; rightMargin: 12; verticalCenter: parent.verticalCenter } }
                            MouseArea { id: mo; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor
                                onClicked: { const antes = modelo; modelo = modelData; shade.elegirModelo(modelData); if (modelData === "oxygen") pensar.checked = false; menuModelo.close()
                                             if (modelData === "neuron") abrirNeuron(); else if (antes === "neuron") nuevoChat() } }
                        }
                    }
                    Rectangle { width: 380; height: 1; color: c.line; x: 4 }
                    Text { text: "Todos son gratis y funcionan en tu PC, sin internet. Neuron es un experimento."; font.family: win.fuente; font.pixelSize: 12; color: c.mut; padding: 12; topPadding: 8 }
                }
            }

            // bienvenida
            Column {
                id: bienvenida
                anchors.horizontalCenter: parent.horizontalCenter
                y: zona.height / 2 - height - 40 + (activa ? -18 : 0)
                opacity: activa ? 0 : 1
                visible: opacity > 0
                spacing: 22
                Behavior on opacity { NumberAnimation { duration: 350 } }
                Behavior on y { NumberAnimation { duration: 500; easing.type: Easing.OutQuint } }
                Logo {
                    id: logoG
                    width: 56; height: 56; anchors.horizontalCenter: parent.horizontalCenter
                    a: c.logoA; b: c.logoB; atras: c.logoT
                    opacity: 0; scale: .5; rotation: -30
                    Component.onCompleted: entraLogo.start()
                    ParallelAnimation { id: entraLogo
                        PauseAnimation { duration: 200 }
                        NumberAnimation { target: logoG; property: "opacity"; to: 1; duration: 500 }
                        NumberAnimation { target: logoG; property: "scale"; to: 1; duration: 800; easing.type: Easing.OutBack; easing.overshoot: 2 }
                        NumberAnimation { target: logoG; property: "rotation"; to: 0; duration: 800; easing.type: Easing.OutBack } }
                }
                Text {
                    id: titulo
                    anchors.horizontalCenter: parent.horizontalCenter
                    text: usuario ? "¿Qué tienes en mente hoy, " + usuario + "?" : "¿Qué tienes en mente hoy?"
                    font.family: win.fuente; font.pixelSize: 30; font.weight: Font.DemiBold; font.letterSpacing: -.6; color: c.fg
                    opacity: 0; property real dy: 12
                    transform: Translate { y: titulo.dy }
                    Component.onCompleted: entraTitulo.start()
                    ParallelAnimation { id: entraTitulo
                        SequentialAnimation { PauseAnimation { duration: 300 } NumberAnimation { target: titulo; property: "opacity"; to: 1; duration: 600 } }
                        SequentialAnimation { PauseAnimation { duration: 300 } NumberAnimation { target: titulo; property: "dy"; to: 0; duration: 700; easing.type: Easing.OutQuint } } }
                }
            }

            // conversación
            ListView {
                id: lista
                property bool seguir: true
                anchors { top: cab.bottom; left: parent.left; right: parent.right; bottom: pie.top }
                clip: true
                opacity: activa ? 1 : 0
                Behavior on opacity { NumberAnimation { duration: 300 } }
                model: mensajes
                spacing: 22
                topMargin: 12; bottomMargin: 30
                boundsBehavior: Flickable.StopAtBounds
                onMovementStarted: seguir = false
                onAtYEndChanged: if (atYEnd) seguir = true
                ScrollBar.vertical: ScrollBar { policy: ScrollBar.AsNeeded; width: 8 }
                readonly property real col: Math.min(736, width - 48)
                delegate: Loader {
                    id: fila
                    required property int index
                    required property var model
                    width: lista.width
                    sourceComponent: model.tipo === "yo" ? cYo : model.tipo === "ia" ? cIa : model.tipo === "accion" ? cAccion : model.tipo === "chip" ? cChip
                                     : model.tipo === "neuron" ? cNeuron : model.tipo === "piensa" ? cPiensa
                                     : model.tipo === "pregunta" ? cPregunta : cError
                    opacity: 0; property real dy: 10
                    transform: Translate { y: fila.dy }
                    Component.onCompleted: { if (model.nuevo) entra.start(); else { opacity = 1; dy = 0 } }
                    ParallelAnimation { id: entra
                        NumberAnimation { target: fila; property: "opacity"; to: 1; duration: 380; easing.type: Easing.OutCubic }
                        NumberAnimation { target: fila; property: "dy"; to: 0; duration: 450; easing.type: Easing.OutQuint } }
                }
            }

            // ---- Neuron: lo que dice (burbuja teñida del color de lo que sentía al decirlo)
            Component {
                id: cNeuron
                Item {
                    property var m: parent ? parent.model : null
                    height: bn.height + 4
                    Row {
                        x: (lista.width - lista.col) / 2; spacing: 10
                        Rectangle { width: 26; height: 26; radius: 13; y: 6; color: m && m.color ? m.color : c.mut
                            Row { anchors.centerIn: parent; anchors.verticalCenterOffset: -2; spacing: 5
                                Repeater { model: 2; Rectangle { width: 3; height: 3; radius: 1.5; color: "white" } } } }
                        Rectangle {
                            id: bn
                            width: Math.min(tn.implicitWidth + 36, lista.col * .74); height: tn.height + 22; radius: 22
                            color: m && m.tinte ? m.tinte : c.bubble
                            border.width: 1; border.color: m && m.borde ? m.borde : c.line
                            TextEdit { id: tn; x: 18; y: 11; width: parent.width - 36; text: m ? m.texto : ""; wrapMode: Text.Wrap; readOnly: true; selectByMouse: true
                                       font.family: win.fuente; font.pixelSize: 16; color: c.fg; selectionColor: c.line2 }
                        }
                    }
                }
            }
            // ---- Neuron: lo que piensa (por dentro, no te lo dice)
            Component {
                id: cPiensa
                Item {
                    property var m: parent ? parent.model : null
                    height: verPensamientos ? tpz.height + 2 : 0
                    visible: verPensamientos
                    Row { x: (lista.width - lista.col) / 2 + 36; spacing: 8
                        Icono { text: m && m.sueno ? "bedtime" : "psychology_alt"; tam: 16; y: 1 }
                        Text { id: tpz; width: lista.col * .78; text: m ? m.texto : ""; wrapMode: Text.Wrap
                               font.family: win.fuente; font.pixelSize: 14; font.italic: true; color: c.mut } }
                }
            }

            // ---- mensaje de la persona
            Component {
                id: cYo
                Item {
                    property var m: parent ? parent.model : null
                    height: burbuja.height + 4
                    Rectangle {
                        id: burbuja
                        anchors.right: parent.right; anchors.rightMargin: (lista.width - lista.col) / 2
                        width: Math.min(tyo.implicitWidth + 36, lista.col * .74); height: tyo.height + 22; radius: 22; color: c.bubble
                        TextEdit { id: tyo; x: 18; y: 11; width: parent.width - 36; text: m ? m.texto : ""; wrapMode: Text.Wrap; readOnly: true; selectByMouse: true
                                   font.family: win.fuente; font.pixelSize: 16; color: c.fg; selectionColor: c.line2 }
                    }
                }
            }

            // ---- respuesta de Shade (razonamiento, texto con formato y bloques de código)
            Component {
                id: cIa
                Item {
                    id: ia
                    property var m: parent ? parent.model : null
                    property int idx: parent ? parent.index : -1
                    // las herramientas (copiar) van solo al final de la respuesta, no antes de una tarjeta
                    property bool ultimo: idx >= 0 && (idx === mensajes.count - 1 || mensajes.get(idx + 1).tipo === "yo")
                    property bool verRazon: false
                    height: colIa.height
                    Column {
                        id: colIa
                        x: (lista.width - lista.col) / 2; width: lista.col
                        spacing: 8
                        // estado mientras espera (fases, avance estimado y una cita)
                        Loader {
                            active: m && !m.fin && m.texto === "" && (m.pensando || m.razon === "") && !(m.escribiendo && m.vivo)
                            visible: active
                            width: parent.width
                            sourceComponent: cEspera
                            property var msg: m
                        }
                        // «Pensó durante N s»
                        Item {
                            visible: m && m.razon !== ""
                            width: rowP.implicitWidth; height: 24
                          Row {
                            id: rowP; anchors.verticalCenter: parent.verticalCenter
                            spacing: 4
                            Text { text: m ? (m.pensando && !m.fin ? "Pensando…" : "Pensó durante " + Math.max(1, m.segs) + " s") : ""; font.family: win.fuente; font.pixelSize: 14
                                   color: mp.containsMouse ? c.fg : c.mut }
                            Icono { text: "chevron_right"; tam: 18; rotation: ia.verRazon ? 90 : 0; color: mp.containsMouse ? c.fg : c.mut
                                    Behavior on rotation { NumberAnimation { duration: 300; easing.type: Easing.OutCubic } } }
                          }
                            MouseArea { id: mp; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: ia.verRazon = !ia.verRazon }
                        }
                        Text {
                            visible: m && m.pensando && !m.fin && m.razon !== "" && !ia.verRazon
                            width: parent.width; x: 2
                            text: { if (!m) return ""; const l = m.razon.trim().split("\n").filter(x => x.trim()); return l.length ? l[l.length - 1].slice(-160) : "" }
                            elide: Text.ElideLeft; font.family: win.fuente; font.pixelSize: 13; font.italic: true; color: c.mut2
                        }
                        Item {
                            width: parent.width; clip: true
                            height: ia.verRazon && m && m.razon !== "" ? razonTxt.height + 12 : 0
                            Behavior on height { NumberAnimation { duration: 400; easing.type: Easing.OutQuint } }
                            Rectangle { x: 9; width: 2; height: parent.height; color: c.line2 }
                            Text { id: razonTxt; x: 27; y: 4; width: parent.width - 27; text: m ? m.razon : ""; wrapMode: Text.Wrap
                                   font.family: win.fuente; font.pixelSize: 14; lineHeight: 1.4; color: c.mut }
                        }
                        // texto: se separan los bloques de código para darles su recuadro y botón de copiar
                        Column { width: parent.width; spacing: 14
                        Repeater {
                            model: m ? partes(m.texto) : []
                            delegate: Loader {
                                required property var modelData
                                width: colIa.width
                                sourceComponent: modelData.codigo ? cCodigo : cTexto
                                property var dato: modelData
                            }
                        }
                        }
                        // ---- lo que Orion está escribiendo, en vivo
                        Loader {
                            active: m && !m.fin && m.escribiendo && m.vivo !== ""
                            visible: active
                            width: parent.width
                            sourceComponent: cVivo
                            property var v: { try { return m && m.vivo ? JSON.parse(m.vivo) : null } catch (err) { return null } }
                        }
                        // herramientas de la respuesta
                        Row {
                            visible: m && m.fin && m.texto !== "" && ia.ultimo
                            spacing: 2; x: -6
                            opacity: hov.hovered || hovIa.hovered ? 1 : .0
                            Behavior on opacity { NumberAnimation { duration: 250 } }
                            HoverHandler { id: hov }
                            BotonIcono { width: 32; height: 32; tam: 18; icono: "content_copy"; ayuda: "Copiar"; onClic: { shade.copiar(m.texto); aviso("Copiado") } }
                        }
                    }
                    HoverHandler { id: hovIa }
                }
            }
            Component {
                id: cTexto
                TextEdit {
                    text: md(parent.dato.texto)
                    textFormat: TextEdit.MarkdownText
                    readOnly: true; selectByMouse: true
                    wrapMode: Text.Wrap
                    font.family: win.fuente; font.pixelSize: 16
                    color: c.fg; selectionColor: c.line2
                    onLinkActivated: (l) => Qt.openUrlExternally(l)
                }
            }
            // ---------------------------------------------------------------- espera: fases, avance estimado y citas
    Component {
        id: cEspera
        Item {
            id: esp
            property var msg: parent ? parent.msg : null
            readonly property real eta: msg ? msg.eta : 0
            readonly property bool largo: eta > 5                     // vale la pena mostrar avance
            property real seg: 0
            property int fase: 0
            property int cita: Math.floor(Math.random() * citas.length)
            readonly property var fasesLeer: ["Leyendo tu pedido", "Decodificando el contexto", "Repasando la conversación", "Cargando las ideas en memoria"]
            readonly property var fasesIdea: ["Ordenando ideas", "Conectando conceptos", "Buscando la mejor forma", "Afinando los detalles", "Dándole forma a la respuesta"]
            readonly property var fasesPensar: ["Pensando", "Razonando paso a paso", "Evaluando caminos", "Revisando su propio razonamiento"]
            readonly property var citas: [
                ["Conócete a ti mismo.", "Templo de Delfos"],
                ["Pienso, luego existo.", "René Descartes"],
                ["Nadie se baña dos veces en el mismo río.", "Heráclito"],
                ["La vida no examinada no merece ser vivida.", "Sócrates, según Platón"],
                ["Los límites de mi lenguaje son los límites de mi mundo.", "Ludwig Wittgenstein"],
                ["Hay que imaginarse a Sísifo feliz.", "Albert Camus"],
                ["Quien tiene un porqué para vivir soporta casi cualquier cómo.", "Friedrich Nietzsche"],
                ["Somos lo que hacemos repetidamente.", "Will Durant, sobre Aristóteles"],
                ["El universo está escrito en lengua matemática.", "Galileo Galilei"],
                ["La imaginación es más importante que el conocimiento.", "Albert Einstein"],
                ["Toda tecnología suficientemente avanzada es indistinguible de la magia.", "Arthur C. Clarke"],
                ["Simple es mejor que complejo.", "El Zen de Python"],
                ["Los programas deben escribirse para que los lean personas.", "Harold Abelson"],
                ["Primero resuelve el problema; después escribe el código.", "John Johnson"]
            ]
            readonly property var fases: msg && msg.pensar ? fasesPensar : (largo && seg < eta ? fasesLeer : fasesIdea)
            readonly property string textoFase: fases[fase % fases.length]
            width: parent ? parent.width : 0
            height: colE.implicitHeight
            Timer { interval: 200; repeat: true; running: true
                    onTriggered: esp.seg = esp.msg && esp.msg.t0 ? (Date.now() - esp.msg.t0) / 1000 : esp.seg + .2 }
            Timer { interval: 2600; repeat: true; running: true; onTriggered: { salida.start() } }
            Timer { interval: 8000; repeat: true; running: esp.seg > 3; onTriggered: citaSale.start() }
            SequentialAnimation { id: salida
                ParallelAnimation { NumberAnimation { target: faseT; property: "opacity"; to: 0; duration: 220 }
                                    NumberAnimation { target: faseT; property: "dy"; to: -8; duration: 220; easing.type: Easing.InCubic } }
                ScriptAction { script: { esp.fase++; faseT.dy = 8 } }
                ParallelAnimation { NumberAnimation { target: faseT; property: "opacity"; to: 1; duration: 320 }
                                    NumberAnimation { target: faseT; property: "dy"; to: 0; duration: 420; easing.type: Easing.OutBack } } }
            SequentialAnimation { id: citaSale
                NumberAnimation { target: citaT; property: "opacity"; to: 0; duration: 500 }
                ScriptAction { script: esp.cita = (esp.cita + 1) % esp.citas.length }
                NumberAnimation { target: citaT; property: "opacity"; to: 1; duration: 700 } }
            Column {
                id: colE
                width: parent.width
                spacing: 10
                Row {
                    spacing: 10; height: 28
                    Logo { width: 20; height: 20; pensando: true; a: c.logoA; b: c.logoB; atras: c.logoT; anchors.verticalCenter: parent.verticalCenter }
                    // la frase de la fase, con un brillo que la recorre
                    Item {
                        id: faseT
                        property real dy: 0
                        width: faseBase.implicitWidth; height: 28
                        transform: Translate { y: faseT.dy }
                        Text { id: faseBase; anchors.verticalCenter: parent.verticalCenter; text: esp.textoFase
                               font.family: win.fuente; font.pixelSize: 15; color: c.mut }
                        Text { id: faseLuz; anchors.verticalCenter: parent.verticalCenter; text: esp.textoFase; visible: false
                               font.family: win.fuente; font.pixelSize: 15; color: c.fg }
                        Item { id: mascaraF; anchors.fill: faseLuz; visible: false; layer.enabled: true
                            Rectangle { id: banda; width: 70; height: parent.height
                                gradient: Gradient { orientation: Gradient.Horizontal
                                    GradientStop { position: 0; color: "transparent" } GradientStop { position: .5; color: "white" } GradientStop { position: 1; color: "transparent" } }
                                NumberAnimation on x { from: -70; to: faseBase.implicitWidth + 70; duration: 1500; loops: Animation.Infinite; easing.type: Easing.InOutSine } } }
                        MultiEffect { anchors.fill: faseLuz; source: faseLuz; maskEnabled: true; maskSource: mascaraF; maskThresholdMin: 0.01; maskSpreadAtMin: 1 }
                    }
                    Text { anchors.verticalCenter: parent.verticalCenter; visible: esp.seg >= 3
                           text: "·  " + Math.floor(esp.seg) + " s"; font.family: win.mono; font.pixelSize: 12; color: c.mut2 }
                }
                // avance estimado mientras lee el contexto (lo más lento en un PC sin gráfica dedicada)
                Row {
                    visible: esp.largo && !(esp.msg && esp.msg.pensar)
                    x: 30; spacing: 12; height: 14
                    Rectangle {
                        width: 220; height: 4; radius: 2; color: c.line; anchors.verticalCenter: parent.verticalCenter; clip: true
                        Rectangle {
                            height: parent.height; radius: 2
                            width: parent.width * Math.min(.97, esp.seg / Math.max(1, esp.eta))
                            Behavior on width { NumberAnimation { duration: 260 } }
                            gradient: Gradient { orientation: Gradient.Horizontal
                                GradientStop { position: 0; color: c.mut2 } GradientStop { position: 1; color: c.fg } }
                        }
                    }
                    Text { anchors.verticalCenter: parent.verticalCenter
                           text: esp.seg < esp.eta ? "leyendo " + (esp.msg ? esp.msg.leer.toLocaleString(Qt.locale("es_CL"), "f", 0) : 0) + " tokens  ·  faltan ~" + Math.ceil(esp.eta - esp.seg) + " s"
                                                   : "casi listo"
                           font.family: win.mono; font.pixelSize: 11; color: c.mut2 }
                }
                // una cita para la espera
                Item {
                    visible: esp.seg > 3
                    x: 30; width: parent.width - 30; height: visible ? citaT.implicitHeight : 0
                    Text {
                        id: citaT
                        width: parent.width; opacity: 0
                        Component.onCompleted: opacity = 0
                        onVisibleChanged: if (visible) citaEntra.start()
                        NumberAnimation { id: citaEntra; target: citaT; property: "opacity"; from: 0; to: 1; duration: 900 }
                        textFormat: Text.StyledText; wrapMode: Text.Wrap
                        text: "<i>«" + esp.citas[esp.cita][0] + "»</i>&nbsp;&nbsp;<font color=\"" + c.mut2 + "\">— " + esp.citas[esp.cita][1] + "</font>"
                        font.family: win.fuente; font.pixelSize: 13; color: c.mut
                    }
                }
            }
        }
    }

    // ---------------------------------------------------------------- lo que Orion está escribiendo, en vivo
    Component {
        id: cVivo
        Item {
            id: viv
            property var v: parent ? parent.v : null
            readonly property bool hayCodigo: !!v && v.codigo !== ""
            readonly property var colores: ({ py: "#3776AB", html: "#E34F26", css: "#2965F1", js: "#E8C21B", ts: "#3178C6", json: "#7C8594", sh: "#4EAA25",
                                              md: "#6B7280", c: "#5C6BC0", cpp: "#00599C", rs: "#CE422B", qml: "#41CD52", java: "#E76F00", go: "#00ADD8" })
            readonly property color acento: c.fg
            property string clave: ""
            property bool cursor: true
            property real giro: 0
            width: parent ? parent.width : 0
            height: tarjeta.height + 3
            scale: 0.96; opacity: 0
            Component.onCompleted: { entra.start(); sync() }
            onVChanged: sync()
            ParallelAnimation { id: entra
                NumberAnimation { target: viv; property: "scale"; to: 1; duration: 520; easing.type: Easing.OutBack }
                NumberAnimation { target: viv; property: "opacity"; to: 1; duration: 320 } }
            NumberAnimation on giro { from: 360; to: 0; duration: 3200; loops: Animation.Infinite }
            Timer { interval: 530; repeat: true; running: true; onTriggered: viv.cursor = !viv.cursor }

            // las líneas llegan de a poco: se actualiza la última y se agregan las nuevas (cada una entra con su animación)
            function sync() {
                if (!v) return
                const k = v.herr + "|" + v.ruta
                if (k !== clave) { lm.clear(); clave = k }
                const ls = v.codigo === "" ? [] : v.codigo.split("\n")
                const desde = v.lineas - ls.length + 1
                for (let i = 0; i < ls.length; i++) {
                    const n = desde + i
                    const primero = lm.count ? lm.get(0).n : 0, ultimo = lm.count ? lm.get(lm.count - 1).n : 0
                    if (lm.count && n >= primero && n <= ultimo) { if (lm.get(n - primero).t !== ls[i]) lm.setProperty(n - primero, "t", ls[i]) }
                    else if (!lm.count || n === ultimo + 1) lm.append({ n: n, t: ls[i] })
                    else { lm.clear(); lm.append({ n: n, t: ls[i] }) }
                }
                while (lm.count > 40) lm.remove(0)
                lista.positionViewAtEnd()
            }
            ListModel { id: lm }

            // aro de colores que gira alrededor de la tarjeta, con su resplandor
            Shape {
                id: aroV
                anchors.fill: tarjeta; anchors.margins: -1.5
                visible: false
                ShapePath {
                    strokeColor: "transparent"
                    fillGradient: ConicalGradient {
                        centerX: aroV.width / 2; centerY: aroV.height / 2; angle: viv.giro
                        GradientStop { position: 0; color: Qt.rgba(c.fg.r, c.fg.g, c.fg.b, 0.95) }
                        GradientStop { position: 0.10; color: Qt.rgba(c.fg.r, c.fg.g, c.fg.b, 0.35) }
                        GradientStop { position: 0.28; color: c.line2 }
                        GradientStop { position: 0.72; color: c.line2 }
                        GradientStop { position: 0.90; color: Qt.rgba(c.fg.r, c.fg.g, c.fg.b, 0.12) }
                        GradientStop { position: 1; color: Qt.rgba(c.fg.r, c.fg.g, c.fg.b, 0.95) }
                    }
                    PathRectangle { x: 0; y: 0; width: aroV.width; height: aroV.height; radius: 18 }
                }
            }
            MultiEffect { anchors.fill: aroV; source: aroV; blurEnabled: true; blur: 1; blurMax: 40; opacity: win.claro ? .12 : .18; autoPaddingEnabled: true }
            MultiEffect { anchors.fill: aroV; source: aroV; opacity: .95 }

            Rectangle {
                id: tarjeta
                x: 1.5; y: 1.5
                width: viv.width - 3
                height: colV.implicitHeight
                radius: 16.5
                color: c.code
                clip: true
                Column {
                    id: colV
                    width: parent.width
                    // ---- encabezado
                    Item {
                        width: parent.width; height: 60
                        Rectangle {
                            id: insignia
                            x: 16; width: 34; height: 34; radius: 10; anchors.verticalCenter: parent.verticalCenter
                            color: c.sel; border.width: 1; border.color: c.line2
                            Text { anchors.centerIn: parent; text: viv.v ? (viv.v.lang === "txt" ? "TXT" : viv.v.lang.toUpperCase()) : ""
                                   font.family: win.mono; font.pixelSize: (viv.v && viv.v.lang.length > 3) ? 9 : 11; font.weight: Font.Bold
                                   color: c.fg }
                        }
                        Column {
                            x: 62; anchors.verticalCenter: parent.verticalCenter; spacing: 2
                            width: parent.width - 62 - stats.width - 28
                            Text { width: parent.width; elide: Text.ElideMiddle; textFormat: Text.StyledText
                                   text: viv.v ? "<font color=\"" + c.mut + "\">" + viv.v.accion + "</font>&nbsp; " + viv.v.archivo : ""
                                   font.family: win.fuente; font.pixelSize: 14; font.weight: Font.DemiBold; color: c.fg }
                            Text { visible: !!viv.v && viv.v.carpeta !== ""; width: parent.width; elide: Text.ElideMiddle
                                   text: viv.v ? viv.v.carpeta : ""; font.family: win.mono; font.pixelSize: 11; color: c.mut2 }
                        }
                        Row {
                            id: stats
                            anchors.right: parent.right; anchors.rightMargin: 16; anchors.verticalCenter: parent.verticalCenter
                            spacing: 10
                            Text { anchors.verticalCenter: parent.verticalCenter; visible: !!viv.v && viv.v.lineas > 0
                                   text: viv.v ? viv.v.lineas + (viv.v.lineas === 1 ? " línea" : " líneas") : ""; font.family: win.mono; font.pixelSize: 12; color: c.mut }
                            Rectangle {
                                height: 24; radius: 12; width: tpsRow.width + 18; color: c.hover; border.width: 1; border.color: c.line
                                Row { id: tpsRow; anchors.centerIn: parent; spacing: 6
                                    Rectangle { width: 6; height: 6; radius: 3; color: c.fg; anchors.verticalCenter: parent.verticalCenter
                                        SequentialAnimation on opacity { loops: Animation.Infinite
                                            NumberAnimation { to: .25; duration: 600 } NumberAnimation { to: 1; duration: 600 } } }
                                    Text { text: viv.v ? viv.v.tps.toFixed(1) + " tok/s" : ""; font.family: win.mono; font.pixelSize: 11; color: c.fg2 }
                                }
                            }
                        }
                    }
                    Rectangle { width: parent.width; height: 1; color: c.line; visible: viv.hayCodigo }
                    // ---- el código, con colores, números de línea y cada línea entrando con animación
                    Item {
                        visible: viv.hayCodigo
                        width: parent.width
                        height: visible ? lista.height + 20 : 0
                        ListView {
                            id: lista
                            y: 10; width: parent.width
                            height: Math.min(Math.max(count, 1), 14) * 20
                            interactive: false; clip: true
                            model: lm
                            Behavior on contentY { NumberAnimation { duration: 180; easing.type: Easing.OutCubic } }
                            delegate: Item {
                                id: fila
                                required property int n
                                required property string t
                                required property int index
                                readonly property bool ultima: index === lista.count - 1
                                width: lista.width; height: 20
                                opacity: 0
                                property real dx: 14
                                Component.onCompleted: llega.start()
                                ParallelAnimation { id: llega
                                    NumberAnimation { target: fila; property: "opacity"; to: 1; duration: 260 }
                                    NumberAnimation { target: fila; property: "dx"; to: 0; duration: 380; easing.type: Easing.OutCubic } }
                                Rectangle { anchors.fill: parent; color: fila.ultima ? c.hover : "transparent"
                                            Behavior on color { ColorAnimation { duration: 200 } } }
                                Rectangle { visible: fila.ultima; width: 2; height: parent.height; color: viv.acento }
                                Text { x: 12; width: 34; height: 20; verticalAlignment: Text.AlignVCenter; horizontalAlignment: Text.AlignRight
                                       text: fila.n; font.family: win.mono; font.pixelSize: 12; color: fila.ultima ? c.fg2 : c.mut2 }
                                Text {
                                    x: 60 + fila.dx; width: parent.width - 76; height: 20; verticalAlignment: Text.AlignVCenter
                                    textFormat: Text.StyledText; elide: Text.ElideRight
                                    text: R.resaltar(fila.t, viv.v ? viv.v.lang : "txt", !win.claro)
                                          + (fila.ultima ? "<font color=\"" + viv.acento + "\">" + (viv.cursor ? "▍" : "&nbsp;") + "</font>" : "")
                                    font.family: win.mono; font.pixelSize: 13; color: c.mut
                                }
                            }
                        }
                        // las de arriba se desvanecen: es una ventana a lo último que escribió
                        Rectangle {
                            visible: lista.count > 14
                            y: 1; width: parent.width; height: 46
                            gradient: Gradient { GradientStop { position: 0; color: c.code } GradientStop { position: 1; color: "transparent" } }
                        }
                    }
                    // ---- pie: tamaño y barra que fluye
                    Item {
                        width: parent.width; height: 36
                        Rectangle { width: parent.width; height: 1; color: c.line }
                        Text { x: 16; anchors.verticalCenter: parent.verticalCenter
                               text: !viv.v ? "" : (viv.v.chars >= 1024 ? (viv.v.chars / 1024).toFixed(1).replace(".", ",") + " KB" : viv.v.chars + " caracteres")
                                                   + "   ·   al terminar lo revisas antes de guardarlo"
                               font.family: win.fuente; font.pixelSize: 12; color: c.mut2 }
                        Rectangle {
                            anchors.bottom: parent.bottom; width: parent.width; height: 2; color: "transparent"; clip: true
                            Rectangle {
                                width: parent.width * .4; height: 2
                                gradient: Gradient { orientation: Gradient.Horizontal
                                    GradientStop { position: 0; color: "transparent" } GradientStop { position: .5; color: c.fg } GradientStop { position: 1; color: "transparent" } }
                                NumberAnimation on x { from: -tarjeta.width * .4; to: tarjeta.width; duration: 1600; loops: Animation.Infinite; easing.type: Easing.InOutQuad }
                            }
                        }
                    }
                }
            }
        }
    }

    Component {
                id: cCodigo
                Rectangle {
                    radius: 14; color: c.code; border.width: 1; border.color: c.line
                    height: hc.height + pre.height + 32
                    clip: true
                    Item {
                        id: hc; width: parent.width; height: 38
                        Text { x: 16; anchors.verticalCenter: parent.verticalCenter; text: parent.parent.parent.dato.lang || "código"; font.family: win.fuente; font.pixelSize: 13; color: c.mut }
                        Boton { anchors { right: parent.right; rightMargin: 6; verticalCenter: parent.verticalCenter } height: 28; texto: "Copiar"; icono: "content_copy"; border.width: 0
                                onClic: { shade.copiar(parent.parent.parent.dato.texto); aviso("Copiado") } }
                        Rectangle { anchors.bottom: parent.bottom; width: parent.width; height: 1; color: c.line }
                    }
                    TextEdit { id: pre; x: 16; y: hc.height + 16; width: parent.width - 32; text: parent.parent.dato.texto; readOnly: true; selectByMouse: true
                               wrapMode: Text.WrapAnywhere; font.family: win.mono; font.pixelSize: 14; color: c.fg; selectionColor: c.line2 }
                }
            }

            // ---- tarjeta de acción: Shade hace cosas en tu PC, siempre con permiso
            Component {
                id: cAccion
                Item {
                    property var m: parent ? parent.model : null
                    property int idx: parent ? parent.index : -1
                    height: tarjeta.height + 4
                    Rectangle {
                        id: tarjeta
                        x: (lista.width - lista.col) / 2; width: lista.col
                        height: cabeza.height + (extra.visible ? extra.height + 14 : 0)
                        Behavior on height { NumberAnimation { duration: 380; easing.type: Easing.OutQuint } }
                        radius: 18; color: c.raised; border.width: 1; border.color: c.line2; clip: true
                        scale: .97; Component.onCompleted: scale = 1
                        Behavior on scale { NumberAnimation { duration: 550; easing.type: Easing.OutBack; easing.overshoot: 2 } }
                        readonly property string st: m ? m.estado : ""
                        readonly property bool real: m ? m.real : false
                        readonly property bool fallo: m ? m.fallo : false
                        readonly property string diff: m ? m.diff : ""
                        readonly property string salida: m ? m.salida : ""
                        readonly property bool verDiff: diff !== "" && (st === "pendiente" || st === "haciendo")
                        readonly property bool verSalida: salida !== "" && (st === "hecha" || st === "no")
                        readonly property bool esTerm: m ? m.icono === "terminal" && real : false
                        Item {
                            id: cabeza; width: parent.width; height: 72
                            Rectangle {
                                id: ic; x: 16; anchors.verticalCenter: parent.verticalCenter
                                width: 42; height: 42; radius: 12
                                color: tarjeta.st === "hecha" ? Qt.rgba(c.ok.r, c.ok.g, c.ok.b, .16) : tarjeta.fallo ? Qt.rgba(.9, .28, .3, .14) : c.sel
                                Behavior on color { ColorAnimation { duration: 400 } }
                                Icono { id: icTxt; anchors.centerIn: parent; tam: 22
                                        text: tarjeta.st === "hecha" ? "check" : tarjeta.st === "deshecha" ? "undo" : tarjeta.fallo ? "error" : tarjeta.st === "no" ? "block" : (m ? m.icono : "")
                                        color: tarjeta.st === "hecha" ? c.ok : c.fg
                                        onTextChanged: if (tarjeta.st === "hecha") pop.restart()
                                        SequentialAnimation { id: pop
                                            NumberAnimation { target: icTxt; property: "scale"; from: .4; to: 1; duration: 500; easing.type: Easing.OutBack; easing.overshoot: 3 } } }
                            }
                            Column {
                                anchors { left: ic.right; leftMargin: 14; right: botones.left; rightMargin: 12; verticalCenter: parent.verticalCenter }
                                Text { font.family: win.fuente; font.pixelSize: 12; font.weight: Font.DemiBold; color: c.mut
                                       text: tarjeta.esTerm && tarjeta.st === "haciendo" ? (m && m.auto ? "Corriendo · permitido en este chat" : "Corriendo")
                                             : tarjeta.st === "hecha" ? (tarjeta.real ? "Hecho" : "Listo") : tarjeta.st === "deshecha" ? "Se deshizo"
                                             : tarjeta.fallo ? "No se pudo" : tarjeta.st === "no" ? "No se cambió nada"
                                             : tarjeta.real ? (modelo === "orion" ? "Orion quiere hacer esto" : "Shade quiere hacer esto") : "Puedo hacerlo por ti" }
                                Text { width: parent.width; elide: Text.ElideRight; font.family: win.fuente; font.pixelSize: 15; font.weight: Font.DemiBold; color: c.fg
                                       text: m ? ((tarjeta.st === "hecha" || tarjeta.fallo) && m.hecho ? (tarjeta.real ? m.hecho : m.hecho.charAt(0).toUpperCase() + m.hecho.slice(1)) : m.titulo) : "" }
                                Text { width: parent.width; elide: Text.ElideMiddle; font.family: m && (m.icono === "terminal" || tarjeta.real) ? win.mono : win.fuente
                                       font.pixelSize: m && tarjeta.real ? 12 : 13; color: c.mut
                                       visible: text !== "" && !tarjeta.esTerm
                                       text: tarjeta.st === "hecha" && !tarjeta.real ? "Modo prueba: no se cambió nada en este PC" : (m ? m.detalle : "") }
                            }
                            Row {
                                id: botones
                                anchors { right: parent.right; rightMargin: 14; verticalCenter: parent.verticalCenter }
                                spacing: 8
                                Boton { visible: tarjeta.st === "pendiente"; texto: "Ahora no"; onClic: shade.decidir(false) }
                                Boton { visible: tarjeta.st === "pendiente" && tarjeta.esTerm && m && m.siempre !== ""
                                        texto: m ? "Siempre «" + m.siempre + "»" : ""
                                        onClic: { mensajes.setProperty(idx, "estado", "haciendo"); shade.decidirSiempre() } }
                                Boton { id: hacer; visible: tarjeta.st === "pendiente" || tarjeta.st === "haciendo"; primario: true; texto: "Hacerlo"
                                        ocupado: tarjeta.st === "haciendo"; width: 92
                                        onClic: { mensajes.setProperty(idx, "estado", "haciendo"); shade.decidir(true) } }
                                Boton { visible: tarjeta.st === "hecha" && (!tarjeta.real || (m && m.deshacible)); texto: "Deshacer"; icono: "undo"
                                        onClic: {
                                            if (!tarjeta.real) { aviso("Modo prueba: no había nada que deshacer"); return }
                                            if (shade.deshacer(m.aid)) { mensajes.setProperty(idx, "estado", "deshecha"); aviso("Listo, quedó como estaba") }
                                            else aviso("No se pudo deshacer")
                                        } }
                            }
                        }
                        // cambios (verde lo nuevo, rojo lo que se quita) o la salida del comando
                        Rectangle {
                            id: extra
                            visible: tarjeta.esTerm || tarjeta.verDiff || tarjeta.verSalida
                            x: 14; y: cabeza.height; width: parent.width - 28
                            height: Math.min(lineas.implicitHeight + 20 + (estadoCmd.visible ? 24 : 0), 340)
                            radius: 12; color: c.code; clip: true
                            Flickable {
                                anchors.fill: parent; anchors.margins: 10; anchors.bottomMargin: estadoCmd.visible ? 34 : 10
                                contentHeight: lineas.implicitHeight; contentWidth: Math.max(lineas.implicitWidth, width)
                                // en un comando, siempre a la vista lo último que escribió (como una terminal)
                                onContentHeightChanged: if (tarjeta.esTerm) contentY = Math.max(0, contentHeight - height)
                                clip: true; boundsBehavior: Flickable.StopAtBounds
                                ScrollBar.vertical: ScrollBar { policy: ScrollBar.AsNeeded; width: 6 }
                                Column {
                                    id: lineas
                                    Repeater {
                                        model: (tarjeta.esTerm ? "$ " + (m ? m.detalle : "") + (tarjeta.salida !== "" ? "\n" + tarjeta.salida : "")
                                                : tarjeta.verSalida ? tarjeta.salida : tarjeta.verDiff ? tarjeta.diff : "").split("\n")
                                        delegate: Rectangle {
                                            required property string modelData
                                            required property int index
                                            readonly property int tipo: tarjeta.esTerm ? (index === 0 ? 4 : 0) : tarjeta.verSalida ? 0 : modelData.startsWith("+") ? 1 : modelData.startsWith("-") ? 2 : modelData.startsWith("@@") ? 3 : 0
                                            width: Math.max(tl.implicitWidth + 8, extra.width - 20); height: tl.implicitHeight + 2; radius: 3
                                            color: tipo === 1 ? Qt.rgba(c.ok.r, c.ok.g, c.ok.b, .13) : tipo === 2 ? Qt.rgba(.9, .28, .3, .13) : "transparent"
                                            Text { id: tl; x: 4; anchors.verticalCenter: parent.verticalCenter
                                                   text: tipo === 4 ? "<font color=\"" + c.mut2 + "\">$</font>&nbsp;" + modelData.slice(2).replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/ /g, "&nbsp;")
                                                                    : (modelData === "" ? " " : modelData)
                                                   textFormat: tipo === 4 ? Text.StyledText : Text.PlainText; font.family: win.mono; font.pixelSize: 12
                                                   font.weight: tipo === 4 ? Font.DemiBold : Font.Normal
                                                   color: tipo === 1 ? c.ok : tipo === 2 ? "#E5484D" : tipo === 3 ? c.mut : tipo === 4 ? c.fg : (tarjeta.esTerm ? c.mut : c.fg2) }
                                        }
                                    }
                                }
                            }
                        }
                        Row {
                            id: estadoCmd
                            visible: tarjeta.esTerm && tarjeta.st === "haciendo"
                            x: 28; y: extra.y + extra.height - 28; height: 22; spacing: 8
                            Rectangle { width: 7; height: 7; radius: 4; color: c.fg; anchors.verticalCenter: parent.verticalCenter
                                SequentialAnimation on opacity { loops: Animation.Infinite; running: estadoCmd.visible
                                    NumberAnimation { to: .2; duration: 550 } NumberAnimation { to: 1; duration: 550 } } }
                            Text { anchors.verticalCenter: parent.verticalCenter; text: "corriendo" + (m && m.segsCmd > 0 ? "  ·  " + m.segsCmd + " s" : "…")
                                   font.family: win.mono; font.pixelSize: 11; color: c.mut2 }
                        }
                        Rectangle {
                            y: cabeza.height - 2; height: 2; color: c.fg; opacity: .5
                            width: tarjeta.st === "haciendo" ? parent.width : 0
                            visible: tarjeta.st === "haciendo"
                            Behavior on width { NumberAnimation { duration: 900; easing.type: Easing.InOutQuad } }
                        }
                    }
                }
            }
            Component {
                id: cPregunta
                Item {
                    property var m: parent ? parent.model : null
                    readonly property var ops: m ? JSON.parse(m.opciones || "[]") : []
                    readonly property string elegida: m ? m.elegida : ""
                    height: cajaP.height + 4
                    Rectangle {
                        id: cajaP
                        x: (lista.width - lista.col) / 2; width: lista.col; height: colP.implicitHeight + 32
                        radius: 18; color: c.raised; border.width: 1; border.color: elegida ? c.line : c.line2
                        scale: .97; Component.onCompleted: scale = 1
                        Behavior on scale { NumberAnimation { duration: 550; easing.type: Easing.OutBack; easing.overshoot: 2 } }
                        Column {
                            id: colP; x: 18; y: 16; width: parent.width - 36; spacing: 12
                            Row { spacing: 8
                                Icono { text: elegida ? "check_circle" : "help"; tam: 18; color: elegida ? c.ok : c.fg2; anchors.verticalCenter: parent.verticalCenter }
                                Text { text: elegida ? "Respondiste" : "Orion te pregunta"; font.family: win.fuente; font.pixelSize: 12; font.weight: Font.DemiBold; color: c.mut
                                       anchors.verticalCenter: parent.verticalCenter } }
                            Text { width: parent.width; wrapMode: Text.Wrap; text: m ? m.texto : ""; font.family: win.fuente; font.pixelSize: 15; font.weight: Font.DemiBold; color: c.fg }
                            Flow {
                                width: parent.width; spacing: 8
                                Repeater {
                                    model: ops
                                    delegate: Boton {
                                        required property string modelData
                                        texto: modelData; primario: elegida === modelData
                                        opacity: elegida !== "" && elegida !== modelData ? .4 : 1
                                        Behavior on opacity { NumberAnimation { duration: 250 } }
                                        onClic: if (elegida === "" && esperaRespuesta) responder(modelData)
                                    }
                                }
                            }
                            Text { visible: elegida === ""; text: "O escribe tu propia respuesta abajo."; font.family: win.fuente; font.pixelSize: 12; color: c.mut }
                            Text { visible: elegida !== "" && ops.indexOf(elegida) < 0; width: parent.width; wrapMode: Text.Wrap
                                   text: "«" + elegida + "»"; font.family: win.fuente; font.pixelSize: 14; color: c.fg2 }
                        }
                    }
                }
            }
            Component {
                id: cChip
                Item {
                    property var m: parent ? parent.model : null
                    height: 22
                    Row { x: (lista.width - lista.col) / 2; spacing: 8
                        Icono { text: m ? m.icono : ""; tam: 17; anchors.verticalCenter: parent.verticalCenter }
                        Text { text: m ? m.texto : ""; font.family: win.fuente; font.pixelSize: 14; color: c.mut; anchors.verticalCenter: parent.verticalCenter } }
                }
            }
            Component {
                id: cError
                Item {
                    property var m: parent ? parent.model : null
                    height: te.height + 24
                    Rectangle { x: (lista.width - lista.col) / 2; width: lista.col; height: parent.height; radius: 14; color: Qt.rgba(.9, .28, .3, .12); border.width: 1; border.color: Qt.rgba(.9, .28, .3, .35)
                        Text { id: te; x: 16; y: 12; width: parent.width - 32; wrapMode: Text.Wrap; text: m ? m.texto : ""; font.family: win.fuente; font.pixelSize: 14; color: c.fg } }
                }
            }

            // ------------------------------------------------------------ caja de texto (baja de la mitad al fondo al empezar)
            Item {
                id: pie
                width: parent.width
                height: caja.height + (activa ? nota.height + 22 : 0)
                y: activa ? zona.height - height - 4 : zona.height / 2 + 6 - 40
                Behavior on y { NumberAnimation { duration: 650; easing.type: Easing.OutQuint } }

                // la primera vez: descargar el modelo elegido
                Rectangle {
                    id: bajar
                    visible: win.falta !== "" && !!modelos[win.falta]
                    anchors.horizontalCenter: parent.horizontalCenter
                    y: win.activa ? -height - 12 : caja.height + 108
                    width: lista.col; height: colBajar.height + 32
                    radius: 22; color: c.input
                    border.width: 1; border.color: c.line
                    Column {
                        id: colBajar
                        x: 22; anchors.verticalCenter: parent.verticalCenter
                        width: parent.width - botonBajar.width - 66
                        spacing: 8
                        Text { width: parent.width; wrapMode: Text.Wrap; font.family: win.fuente; font.pixelSize: 15; font.weight: Font.DemiBold; color: c.fg
                               text: !bajar.visible ? "" : win.bajando ? "Descargando " + modelos[win.falta].nombre + "… " + Math.round(win.progreso * 100) + " %"
                                                                       : "Para usar " + modelos[win.falta].nombre + " hay que descargarlo una vez" }
                        Text { width: parent.width; wrapMode: Text.Wrap; font.family: win.fuente; font.pixelSize: 13; color: win.faltaError ? "#E5484D" : c.mut
                               text: win.faltaError || (win.bajando ? "Puedes seguir usando el PC mientras tanto." : "Pesa " + win.faltaTam + ". Después funciona sin internet y todo queda en tu PC.") }
                        Rectangle { visible: win.bajando; width: parent.width; height: 6; radius: 3; color: c.line
                            Rectangle { width: parent.width * win.progreso; height: 6; radius: 3; color: c.fg
                                Behavior on width { NumberAnimation { duration: 300; easing.type: Easing.OutCubic } } } }
                    }
                    Rectangle {
                        id: botonBajar
                        visible: !win.bajando
                        anchors { right: parent.right; rightMargin: 16; verticalCenter: parent.verticalCenter }
                        width: tBajar.width + 36; height: 44; radius: 22; color: c.fg
                        Text { id: tBajar; anchors.centerIn: parent; text: win.faltaError ? "Reintentar" : "Descargar"; font.family: win.fuente; font.pixelSize: 14; font.weight: Font.DemiBold; color: c.bg }
                        MouseArea { anchors.fill: parent; cursorShape: Qt.PointingHandCursor; onClicked: { win.faltaError = ""; shade.descargarModelo(win.falta) } }
                    }
                }

                Rectangle {
                    id: caja
                    anchors.horizontalCenter: parent.horizontalCenter
                    width: lista.col; height: Math.min(entradaFlick.contentHeight, 200) + 64 + 12
                    radius: 28; color: c.input
                    border.width: 1; border.color: entrada.activeFocus ? c.line2 : c.line
                    Behavior on border.color { ColorAnimation { duration: 250 } }
                    Flickable {
                        id: entradaFlick
                        x: 20; y: 14; width: parent.width - 36; height: Math.min(contentHeight, 200)
                        clip: true
                        TextArea.flickable: TextArea {
                            id: entrada
                            placeholderText: esperaRespuesta ? "Elige una opción o escribe tu respuesta" : modelo === "neuron" ? "Escríbele a Neuron" : modelo === "orion" ? "¿Qué programamos hoy?" : "Pregunta lo que quieras"
                            placeholderTextColor: c.mut2
                            wrapMode: TextEdit.Wrap
                            font.family: win.fuente; font.pixelSize: 16
                            color: c.fg; selectionColor: c.line2
                            padding: 0; topPadding: 4; background: null
                            Keys.onPressed: (e) => {
                                if ((e.key === Qt.Key_Return || e.key === Qt.Key_Enter) && !(e.modifiers & Qt.ShiftModifier)) { enviar(); e.accepted = true }
                            }
                        }
                    }
                    RowLayout {
                        anchors { left: parent.left; right: parent.right; bottom: parent.bottom; leftMargin: 12; rightMargin: 12; bottomMargin: 10 }
                        spacing: 4
                        BotonIcono { icono: "add"; ayuda: "Adjuntar (pronto)"; onClic: aviso("Adjuntar archivos llega en la próxima versión") }
                        Chip { id: pensar; icono: "lightbulb"; texto: "Pensar"; alternable: true; visible: modelo !== "oxygen" && modelo !== "neuron" }
                        Chip { visible: modelo === "orion"; icono: "folder"; texto: carpeta; onClic: dialogoCarpeta.open()
                               ToolTip.visible: hov.hovered; ToolTip.text: "Carpeta donde trabaja Orion"; ToolTip.delay: 600
                               HoverHandler { id: hov } }
                        Item { Layout.fillWidth: true }
                        Rectangle {
                            id: btnEnviar
                            width: 36; height: 36; radius: 18; color: c.pri
                            opacity: generando || entrada.text.trim() !== "" ? 1 : .3
                            readonly property bool comoEnviar: !generando || esperaRespuesta
                            Behavior on opacity { NumberAnimation { duration: 200 } }
                            scale: me.containsMouse ? 1.06 : 1
                            Behavior on scale { NumberAnimation { duration: 250; easing.type: Easing.OutBack } }
                            Icono { anchors.centerIn: parent; visible: btnEnviar.comoEnviar; text: "arrow_upward"; color: c.priFg; font.weight: Font.DemiBold }
                            Rectangle { anchors.centerIn: parent; visible: !btnEnviar.comoEnviar; width: 12; height: 12; radius: 3; color: c.priFg }
                            MouseArea { id: me; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor
                                onClicked: btnEnviar.comoEnviar ? enviar() : shade.detener() }
                        }
                    }
                }
                Text {
                    id: nota
                    anchors { top: caja.bottom; topMargin: 10; horizontalCenter: parent.horizontalCenter }
                    text: modelo === "neuron" ? "Neuron piensa a su ritmo: puede tardar en contestar, no contestar o escribirte sola." : modelo === "orion" ? "Orion puede equivocarse. Revisa cada cambio antes de tocar «Hacerlo»." : "Shade puede equivocarse. Antes de cambiar algo en tu PC, siempre te pregunta."
                    font.family: win.fuente; font.pixelSize: 12; color: c.mut
                    opacity: activa ? 1 : 0; Behavior on opacity { NumberAnimation { duration: 300 } }
                }
                // sugerencias de la bienvenida
                Column {
                    anchors { top: caja.bottom; topMargin: 16; horizontalCenter: parent.horizontalCenter }
                    spacing: 8
                    opacity: activa ? 0 : 1; visible: opacity > 0
                    Behavior on opacity { NumberAnimation { duration: 250 } }
                  Repeater {
                    model: [[0, 3], [3, 5]]
                    delegate: Row {
                      id: filaSug
                      required property var modelData
                      anchors.horizontalCenter: parent.horizontalCenter
                      spacing: 8
                    Repeater {
                        model: sugerencias.slice(filaSug.modelData[0], filaSug.modelData[1])
                        delegate: Chip {
                            id: sug
                            required property var modelData
                            required property int index
                            icono: modelData.i; texto: modelData.t
                            onClic: enviar(modelData.p)
                            opacity: 0; property real dy: 12
                            transform: Translate { y: dy }
                            Component.onCompleted: sube.start()
                            ParallelAnimation { id: sube
                                SequentialAnimation { PauseAnimation { duration: 450 + index * 50 } NumberAnimation { target: sug; property: "opacity"; to: 1; duration: 500 } }
                                SequentialAnimation { PauseAnimation { duration: 450 + index * 50 } NumberAnimation { target: sug; property: "dy"; to: 0; duration: 600; easing.type: Easing.OutQuint } } }
                        }
                    }
                    }
                  }
                }
            }

            FolderDialog {
                id: dialogoCarpeta
                title: "Carpeta donde trabaja Orion"
                currentFolder: shade.carpetaUrl()
                onAccepted: {
                    const r = shade.elegirCarpeta(selectedFolder.toString())
                    if (r === "fuera") aviso("Orion solo puede trabajar dentro de tu carpeta personal")
                    else { carpeta = r; aviso("Orion trabajará en " + r) }
                }
            }

            // aviso
            Rectangle {
                id: avisoBox
                property bool ver: false
                anchors.horizontalCenter: parent.horizontalCenter
                y: pie.y - 56 + (ver ? 0 : 20)
                opacity: ver ? 1 : 0
                Behavior on opacity { NumberAnimation { duration: 200 } }
                Behavior on y { NumberAnimation { duration: 400; easing.type: Easing.OutBack } }
                height: 36; radius: 18; width: fa.implicitWidth + 32; color: c.pri
                Row { id: fa; anchors.centerIn: parent; spacing: 8
                    Icono { text: "check"; tam: 18; color: c.priFg; anchors.verticalCenter: parent.verticalCenter }
                    Text { id: avisoTxt; font.family: win.fuente; font.pixelSize: 14; font.weight: Font.DemiBold; color: c.priFg; anchors.verticalCenter: parent.verticalCenter } }
                Timer { id: avisoTimer; interval: 1700; onTriggered: avisoBox.ver = false }
            }

            // ------------------------------------------------------------ página «Memoria»
            Rectangle {
                id: paginaMemoria
                objectName: "paginaMemoria"
                anchors.fill: parent
                z: 20
                color: c.bg
                visible: opacity > 0
                opacity: pagina === "memoria" ? 1 : 0
                scale: pagina === "memoria" ? 1 : .985
                Behavior on opacity { NumberAnimation { duration: 320; easing.type: Easing.OutCubic } }
                Behavior on scale { NumberAnimation { duration: 520; easing.type: Easing.OutQuint } }
                // se crea la primera vez que se abre (así Shade arranca liviano y el lienzo nace visible)
                Loader {
                    id: cargaMemoria
                    anchors.fill: parent
                    active: false
                    sourceComponent: Memoria {
                        objectName: "vistaMemoria"
                        c: win.paleta; claro: win.claro; fuente: win.fuente; mono: win.mono; iconos: win.iconos
                        abierta: pagina === "memoria"
                        focus: pagina === "memoria"
                        onVolver: { pagina = "chat"; entrada.forceActiveFocus() }
                        onAbrirChat: cid => win.abrirChat(cid)
                    }
                    onLoaded: { item.recargar(); item.forceActiveFocus() }
                }
            }
            Connections { target: win; function onPaginaChanged() {
                if (pagina !== "memoria") return
                if (!cargaMemoria.active) cargaMemoria.active = true
                else { cargaMemoria.item.recargar(); cargaMemoria.item.forceActiveFocus() } } }

            // aviso de memoria: «Recordó: …» con Deshacer y Ver
            Rectangle {
                id: recuerdoBox
                z: 30
                property bool ver: false
                property string accion: ""
                property string texto: ""
                property string rid: ""
                property string dato: ""
                function mostrar(e) { accion = e.accion; texto = e.texto; rid = e.id; dato = e.dato; ver = true; recTimer.restart() }
                anchors.horizontalCenter: parent.horizontalCenter
                y: pagina === "memoria" ? parent.height - 120 + (ver ? 0 : 22) : activa ? pie.y - 56 + (ver ? 0 : 22) : 60 + (ver ? 0 : -22)
                opacity: ver ? 1 : 0
                visible: opacity > 0
                Behavior on opacity { NumberAnimation { duration: 260 } }
                Behavior on y { NumberAnimation { duration: 480; easing.type: Easing.OutQuint } }
                width: filaRec.implicitWidth + 30; height: 44; radius: 22
                color: c.raised; border.width: 1; border.color: c.line2
                HoverHandler { id: hRec; onHoveredChanged: hovered ? recTimer.stop() : recTimer.restart() }
                Row {
                    id: filaRec; anchors.centerIn: parent; spacing: 10
                    Icono { text: "neurology"; tam: 18; color: c.fg2; anchors.verticalCenter: parent.verticalCenter }
                    Text { anchors.verticalCenter: parent.verticalCenter; font.family: win.fuente; font.pixelSize: 14; font.weight: Font.DemiBold; color: c.fg
                           text: recuerdoBox.accion === "olvidado" ? "Olvidó" : recuerdoBox.accion === "actualizado" ? "Actualizó" : "Recordó" }
                    Text { anchors.verticalCenter: parent.verticalCenter; width: Math.min(implicitWidth, 320); elide: Text.ElideRight
                           text: recuerdoBox.texto; font.family: win.fuente; font.pixelSize: 14; color: c.fg2 }
                    Rectangle { width: 1; height: 18; color: c.line2; anchors.verticalCenter: parent.verticalCenter }
                    Text { anchors.verticalCenter: parent.verticalCenter; visible: recuerdoBox.accion !== "actualizado"; text: "Deshacer"
                           font.family: win.fuente; font.pixelSize: 13; font.weight: Font.DemiBold; color: mdes.containsMouse ? c.fg : c.mut
                           MouseArea { id: mdes; anchors.fill: parent; anchors.margins: -6; hoverEnabled: true; cursorShape: Qt.PointingHandCursor
                               onClicked: { recuerdoBox.accion === "olvidado" ? shade.restaurarRecuerdo(recuerdoBox.dato) : shade.deshacerRecuerdo(recuerdoBox.rid); recuerdoBox.ver = false } } }
                    Text { anchors.verticalCenter: parent.verticalCenter; visible: pagina !== "memoria"; text: "Ver"
                           font.family: win.fuente; font.pixelSize: 13; font.weight: Font.DemiBold; color: mver.containsMouse ? c.fg : c.mut
                           MouseArea { id: mver; anchors.fill: parent; anchors.margins: -6; hoverEnabled: true; cursorShape: Qt.PointingHandCursor
                               onClicked: { pagina = "memoria"; recuerdoBox.ver = false } } }
                }
                Timer { id: recTimer; interval: 5500; onTriggered: recuerdoBox.ver = false }
            }
        }

        // ------------------------------------------------------------ buscador de chats (Ctrl K)
        Rectangle {
            id: buscador
            anchors.fill: parent
            color: Qt.rgba(0, 0, 0, .45)
            opacity: 0; visible: opacity > 0
            Behavior on opacity { NumberAnimation { duration: 200 } }
            function abrir() { q.text = ""; filtrar(); opacity = 1; q.forceActiveFocus() }
            function cerrar() { opacity = 0; entrada.forceActiveFocus() }
            function filtrar() {
                res.clear()
                const t = q.text.toLowerCase().normalize("NFD").replace(/[\u0300-\u036f]/g, "")
                for (let i = 0; i < chats.count; i++) {
                    const ch = chats.get(i), n = ch.titulo.toLowerCase().normalize("NFD").replace(/[\u0300-\u036f]/g, "")
                    if (!t || n.indexOf(t) >= 0) res.append({ cid: ch.cid, titulo: ch.titulo })
                    if (res.count >= 8) break
                }
            }
            ListModel { id: res }
            MouseArea { anchors.fill: parent; onClicked: buscador.cerrar() }
            Rectangle {
                id: paleta
                anchors.horizontalCenter: parent.horizontalCenter; y: 150
                width: 600; height: cq.height; radius: 18; color: c.raised; border.width: 1; border.color: c.line; clip: true
                scale: buscador.opacity > .5 ? 1 : .96
                Behavior on scale { NumberAnimation { duration: 400; easing.type: Easing.OutBack } }
                MouseArea { anchors.fill: parent }
                Column {
                    id: cq; width: parent.width
                    Item { width: parent.width; height: 56
                        Icono { x: 18; anchors.verticalCenter: parent.verticalCenter; text: "search" }
                        TextField { id: q; x: 50; width: parent.width - 110; anchors.verticalCenter: parent.verticalCenter; background: null
                                    placeholderText: "Buscar chats"; placeholderTextColor: c.mut2; color: c.fg; font.family: win.fuente; font.pixelSize: 16
                                    onTextChanged: buscador.filtrar()
                                    Keys.onReturnPressed: if (res.count) { abrirChat(res.get(0).cid); buscador.cerrar() }
                                    Keys.onEscapePressed: buscador.cerrar() }
                        Rectangle { anchors { right: parent.right; rightMargin: 18; verticalCenter: parent.verticalCenter } width: 32; height: 20; radius: 6; color: "transparent"; border.width: 1; border.color: c.line2
                            Text { anchors.centerIn: parent; text: "Esc"; font.family: win.fuente; font.pixelSize: 11; color: c.mut } }
                        Rectangle { anchors.bottom: parent.bottom; width: parent.width; height: 1; color: c.line } }
                    Text { text: res.count ? "Chats" : (chats.count ? "Sin resultados" : "Todavía no tienes chats"); font.family: win.fuente; font.pixelSize: 12; color: c.mut2; leftPadding: 18; topPadding: 12; bottomPadding: 4 }
                    Repeater {
                        model: res
                        delegate: Rectangle {
                            required property string cid
                            required property string titulo
                            required property int index
                            width: paleta.width; height: 42; color: mr.containsMouse || (index === 0 && q.text) ? c.hover : "transparent"
                            Row { x: 18; spacing: 12; anchors.verticalCenter: parent.verticalCenter
                                Icono { text: "chat_bubble"; tam: 19; anchors.verticalCenter: parent.verticalCenter }
                                Text { text: titulo; font.family: win.fuente; font.pixelSize: 14; color: c.fg2; anchors.verticalCenter: parent.verticalCenter } }
                            MouseArea { id: mr; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: { abrirChat(cid); buscador.cerrar() } }
                        }
                    }
                    Item { width: 1; height: 8 }
                }
            }
        }
    }

    // ---------------------------------------------------------------- formato
    // separa el texto en trozos normales y bloques ```código```
    function partes(t) {
        const out = []
        const re = /```([\w+-]*)\n?([\s\S]*?)(```|$)/g
        let i = 0, mm
        while ((mm = re.exec(t)) !== null) {
            if (mm.index > i) out.push({ codigo: false, texto: t.slice(i, mm.index).trim() })
            out.push({ codigo: true, lang: mm[1], texto: mm[2].replace(/\n$/, "") })
            i = re.lastIndex
            if (mm[0].length === 0) break
        }
        if (i < t.length) out.push({ codigo: false, texto: t.slice(i).trim() })
        return out.filter(p => p.codigo || p.texto !== "")
    }
    function md(t) { return t }
}
