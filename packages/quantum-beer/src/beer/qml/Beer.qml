import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import QtQuick.Dialogs

// Beer: una sola ventana con varias caras (beer.modo):
//   progreso · listo · error · bloqueo · nativo · gestor (la lista de tus programas de Windows)
ApplicationWindow {
    id: win
    readonly property bool gestor: beer.modo === "gestor"
    width: gestor ? 820 : 600
    height: gestor ? 600 : (beer.modo === "progreso" ? 250 : beer.modo === "listo" ? 400 : 340)
    minimumWidth: gestor ? 640 : 520
    minimumHeight: gestor ? 440 : 230
    visible: false
    title: "Beer"
    color: theme.bg
    onClosing: (ev) => { beer.cerrar() }

    Theme { id: theme }
    readonly property color ambar: "#FFB23F"

    // ---------------- caras pequeñas: progreso, listo, error, bloqueo, nativo ----------------
    ColumnLayout {
        visible: !win.gestor
        anchors.fill: parent
        anchors.margins: 30
        spacing: 16

        RowLayout {
            spacing: 18
            // un solo cuadro de 72: el logo de Beer (trabajando / listo) o un ícono (error, bloqueo, nativo)
            Rectangle {
                id: insignia
                readonly property bool logo: beer.modo === "progreso" || beer.modo === "listo"
                Layout.preferredWidth: 72; Layout.preferredHeight: 72
                Layout.alignment: Qt.AlignTop
                radius: 22
                color: logo ? "transparent" : beer.modo === "nativo" ? theme.alpha(theme.primary, 0.18) : beer.modo === "bloqueo" ? theme.alpha(win.ambar, 0.18) : theme.alpha(theme.error, 0.18)
                Image {
                    anchors.fill: parent
                    visible: insignia.logo
                    source: "beer.svg"; sourceSize: Qt.size(144, 144)
                    // late suave solo mientras trabaja
                    SequentialAnimation on scale {
                        running: beer.modo === "progreso" && win.visible
                        loops: Animation.Infinite
                        NumberAnimation { to: 1.06; duration: 700; easing.type: Easing.InOutSine }
                        NumberAnimation { to: 1.0; duration: 700; easing.type: Easing.InOutSine }
                    }
                }
                Sym {
                    anchors.centerIn: parent
                    visible: !insignia.logo
                    size: 40; fill: 0
                    text: beer.modo === "nativo" ? "storefront" : beer.modo === "bloqueo" ? "block" : "error"
                    color: beer.modo === "nativo" ? theme.primary : beer.modo === "bloqueo" ? win.ambar : theme.error
                }
                Rectangle {
                    visible: beer.modo === "listo"
                    anchors.right: parent.right; anchors.bottom: parent.bottom
                    anchors.rightMargin: -4; anchors.bottomMargin: -4
                    width: 30; height: 30; radius: 15; color: "#22B573"
                    border.width: 3; border.color: theme.bg
                    Sym { anchors.centerIn: parent; text: "check"; size: 18; color: "white" }
                }
            }
            ColumnLayout {
                Layout.fillWidth: true
                spacing: 4
                T { Layout.fillWidth: true; text: beer.titulo; font.pixelSize: 22; font.weight: Font.ExtraBold; wrapMode: Text.WordWrap; elide: Text.ElideNone; maximumLineCount: 2 }
                T {
                    visible: beer.modo === "nativo" || beer.modo === "bloqueo"
                    text: beer.nombre; color: theme.muted; font.pixelSize: 13
                }
            }
        }

        T {
            Layout.fillWidth: true
            text: beer.texto
            color: beer.modo === "progreso" ? theme.muted : theme.fg
            font.pixelSize: 15
            wrapMode: Text.WordWrap
            elide: Text.ElideNone
            lineHeight: 1.15
        }

        // barra de progreso sin porcentaje (no sabemos cuánto tarda un instalador ajeno)
        Rectangle {
            visible: beer.modo === "progreso"
            Layout.fillWidth: true
            implicitHeight: 6; radius: 3
            color: theme.high
            clip: true
            Rectangle {
                id: barra
                width: parent.width * 0.32; height: parent.height; radius: 3
                gradient: Gradient {
                    orientation: Gradient.Horizontal
                    GradientStop { position: 0; color: "#FFC94A" }
                    GradientStop { position: 1; color: "#FF8A1F" }
                }
                NumberAnimation on x {
                    running: beer.modo === "progreso" && win.visible
                    loops: Animation.Infinite
                    from: -barra.width; to: barra.parent.width
                    duration: 1400; easing.type: Easing.InOutQuad
                }
            }
        }

        // programas que dejó el instalador
        Flow {
            visible: beer.modo === "listo"
            Layout.fillWidth: true
            spacing: 10
            Repeater {
                model: beer.modo === "listo" ? beer.atajos : []
                Rectangle {
                    required property var modelData
                    width: fila.implicitWidth + 24; height: 52; radius: 16
                    color: theme.card
                    RowLayout {
                        id: fila
                        anchors.centerIn: parent
                        spacing: 10
                        Image {
                            Layout.preferredWidth: 32; Layout.preferredHeight: 32
                            source: modelData.icono ? "file://" + modelData.icono : "beer.svg"
                            sourceSize: Qt.size(64, 64); fillMode: Image.PreserveAspectFit
                        }
                        T { text: modelData.nombre; font.pixelSize: 14; font.weight: Font.DemiBold }
                    }
                }
            }
        }

        Item { Layout.fillHeight: true }

        RowLayout {
            visible: beer.modo !== "progreso"
            Layout.fillWidth: true
            spacing: 10
            T {
                visible: beer.modo === "error" && beer.botellaLog !== ""
                text: "<u>" + tr.t("Ver detalles") + "</u>"
                color: theme.muted; font.pixelSize: 13
                MouseArea { anchors.fill: parent; cursorShape: Qt.PointingHandCursor; onClicked: beer.verRegistro() }
            }
            Item { Layout.fillWidth: true }
            Btn { text: beer.modo === "listo" ? tr.t("Listo") : tr.t("Cerrar"); style: "tonal"; onClicked: beer.cerrar() }
            Repeater {
                model: beer.modo !== "progreso" ? beer.acciones : []
                Btn {
                    required property var modelData
                    required property int index
                    text: modelData.texto
                    style: modelData.suave ? "outline" : "filled"
                    icon: modelData.id === "abrir" ? "play_arrow" : modelData.id === "store" || modelData.id.indexOf("store:") === 0 ? "storefront"
                        : modelData.id.indexOf("deps:") === 0 ? "download" : modelData.id === "drivers" ? "memory" : ""
                    onClicked: beer.elegir(modelData.id)
                }
            }
        }
    }

    // ---------------- gestor: tus programas de Windows ----------------
    FileDialog {
        id: elegirArchivo
        title: tr.t("Elige un programa de Windows")
        nameFilters: [tr.t("Programas de Windows (*.exe *.msi *.bat *.lnk)"), tr.t("Todos los archivos (*)")]
        onAccepted: beer.abrirArchivo(selectedFile.toString())
    }

    ColumnLayout {
        visible: win.gestor
        anchors.fill: parent
        anchors.margins: 28
        spacing: 18

        RowLayout {
            spacing: 16
            Image { source: "beer.svg"; sourceSize: Qt.size(112, 112); Layout.preferredWidth: 56; Layout.preferredHeight: 56 }
            ColumnLayout {
                spacing: 0
                T { text: "Beer"; font.pixelSize: 26; font.weight: Font.ExtraBold }
                T { text: tr.t("Tus programas y juegos de Windows"); color: theme.muted; font.pixelSize: 14 }
            }
            Item { Layout.fillWidth: true }
            Btn { text: tr.t("Abrir un programa…"); icon: "add"; onClicked: elegirArchivo.open() }
        }

        // lista vacía
        ColumnLayout {
            visible: (beer.programas || []).length === 0
            Layout.fillWidth: true; Layout.fillHeight: true
            spacing: 10
            Item { Layout.fillHeight: true }
            Sym { Layout.alignment: Qt.AlignHCenter; text: "sports_bar"; size: 64; color: win.ambar; fill: 1 }
            T { Layout.alignment: Qt.AlignHCenter; text: tr.t("Todavía no tienes programas de Windows"); font.pixelSize: 18; font.weight: Font.Bold }
            T {
                Layout.alignment: Qt.AlignHCenter; Layout.maximumWidth: 460
                horizontalAlignment: Text.AlignHCenter; wrapMode: Text.WordWrap; elide: Text.ElideNone
                text: tr.t("Haz doble clic en cualquier .exe o .msi y Beer se encarga: lo prepara, instala lo que falta y lo deja en tu menú Inicio.")
                color: theme.muted; font.pixelSize: 14
            }
            Item { Layout.fillHeight: true }
        }

        GridView {
            id: grilla
            visible: (beer.programas || []).length > 0
            Layout.fillWidth: true; Layout.fillHeight: true
            clip: true
            cellWidth: Math.floor(width / Math.max(1, Math.floor(width / 250)))
            cellHeight: 92
            model: beer.programas || []
            ScrollBar.vertical: ScrollBar {}
            delegate: Item {
                id: celda
                required property var modelData
                width: grilla.cellWidth; height: grilla.cellHeight
                property bool confirmar: false
                Rectangle {
                    anchors.fill: parent; anchors.margins: 5
                    radius: 18
                    color: area.containsMouse ? theme.high : theme.card
                    Behavior on color { ColorAnimation { duration: 140 } }
                    MouseArea {
                        id: area
                        anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor
                        onClicked: beer.abrirPrograma(modelData.botella, modelData.exe, modelData.args)
                        onExited: celda.confirmar = false
                    }
                    RowLayout {
                        anchors.fill: parent; anchors.margins: 14
                        spacing: 12
                        Image {
                            Layout.preferredWidth: 44; Layout.preferredHeight: 44
                            source: modelData.icono ? "file://" + modelData.icono : "beer.svg"
                            sourceSize: Qt.size(88, 88); fillMode: Image.PreserveAspectFit
                        }
                        ColumnLayout {
                            Layout.fillWidth: true; spacing: 2
                            T { Layout.fillWidth: true; text: modelData.nombre; font.pixelSize: 15; font.weight: Font.DemiBold }
                            T { Layout.fillWidth: true; text: modelData.motor; color: theme.muted; font.pixelSize: 12 }
                        }
                        Row {
                            visible: area.containsMouse || celda.confirmar
                            spacing: 2
                            Repeater {
                                model: celda.confirmar ? [{ i: "delete", c: theme.error, a: "si" }, { i: "close", c: theme.muted, a: "no" }]
                                                 : [{ i: "folder_open", c: theme.muted, a: "carpeta" }, { i: "delete", c: theme.muted, a: "borrar" }]
                                Rectangle {
                                    required property var modelData
                                    width: 34; height: 34; radius: 17
                                    color: m.containsMouse ? theme.highest : "transparent"
                                    Sym { anchors.centerIn: parent; text: parent.modelData.i; size: 20; color: parent.modelData.c; fill: parent.modelData.a === "si" ? 1 : 0 }
                                    MouseArea {
                                        id: m
                                        anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor
                                        onClicked: {
                                            const a = parent.modelData.a
                                            const p = celda.modelData
                                            if (a === "carpeta") beer.carpeta(p.botella)
                                            else if (a === "borrar") celda.confirmar = true
                                            else if (a === "si") beer.quitar(p.botella, p.exe)
                                            else celda.confirmar = false
                                        }
                                    }
                                }
                            }
                        }
                    }
                }
                ToolTip.visible: confirmar
                ToolTip.text: modelData.suelto ? tr.t("¿Quitarlo de la lista?") : tr.t("¿Desinstalarlo? Se borra el programa y sus archivos de Windows.")
            }
        }

        T {
            text: tr.t("Beer usa Wine y Proton por dentro. Algunos juegos con antitrampas no funcionan en Linux.")
            color: theme.muted; font.pixelSize: 12
        }
    }
}
