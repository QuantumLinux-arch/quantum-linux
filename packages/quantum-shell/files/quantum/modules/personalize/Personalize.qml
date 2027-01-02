import QtQuick
import QtQuick.Layouts
import Quickshell
import Quickshell.Io
import qs.services
import qs.components

// Personalizar (Super + P): cambia cómo se ve y se comporta el escritorio.
// Menú lateral fijo con las secciones (como la Configuración de Windows 11), el contenido al centro y una
// vista previa chica fija a la derecha. Cada sección: grupos con filas claras; lo menos usado en «Más opciones». Los cambios se aplican al instante; «Deshacer» vuelve a como
// estaba al abrirla. Es una ventana normal y solo existe mientras está abierta.
Scope {
    LazyLoader {
        active: Shell.personalizeOpen

        FloatingWindow {
            id: win

            title: I18n.t("Personalizar")
            implicitWidth: 1440
            implicitHeight: 880
            minimumSize: Qt.size(980, 620)
            color: Theme.surface
            visible: true
            onVisibleChanged: if (!visible) Shell.personalizeOpen = false
            // abrir directo en una página (Shell.personalizePage: novedades, luz nocturna, Aurora…)
            function openStart(): void { if (Shell.personalizeStart) { go(Shell.personalizeStart); Shell.personalizeStart = ""; } }
            Connections { target: Shell; function onPersonalizeStartChanged() { win.openStart(); } }

            readonly property var pages: [
                { id: "profile", i: "person_check", t: I18n.t("Perfil"), h: I18n.t("Para qué usas tu PC: trabajo y estudio, gaming o completo. Deja todo listo de una vez."), c: profilePage },
                { id: "styles", i: "auto_awesome", t: I18n.t("Estilos"), h: I18n.t("Cambia todo el escritorio de una vez. Después ajustas los detalles en las otras secciones."), c: stylesPage },
                { id: "colors", i: "wallpaper", t: I18n.t("Fondo y colores"), h: I18n.t("Tu fondo de pantalla, los colores de Quantum y el efecto vidrio."), c: colorsPage },
                { id: "bar", i: "dock_to_bottom", t: I18n.t("Barra de tareas"), h: I18n.t("Dónde va la barra, cómo se ve y qué botones muestra."), c: taskbarPage },
                { id: "launcher", i: "apps", t: I18n.t("Menú Inicio"), h: I18n.t("Cómo y por dónde sale el buscador de apps al tocar Inicio o la tecla Super."), c: launcherPage },
                { id: "desktop", i: "desktop_windows", t: I18n.t("Escritorio"), h: I18n.t("Íconos de archivos y apps sobre el fondo, como en Windows."), c: desktopPage },
                { id: "windows", i: "web_asset", t: I18n.t("Ventanas"), h: I18n.t("Esquinas, botones y animaciones de las ventanas."), c: windowsPage },
                { id: "modes", i: "self_improvement", t: I18n.t("Modos"), h: I18n.t("Cambia varias cosas a la vez, como en el celular: relajación, concentración, noche o los tuyos."), c: modesPage },
                { id: "lock", i: "lock", t: I18n.t("Pantalla de bloqueo"), h: I18n.t("Qué tarjetas se ven y en qué orden."), c: lockPage },
                { id: "sounds", i: "music_note", t: I18n.t("Sonidos"), h: I18n.t("Los sonidos del sistema y su volumen."), c: soundsPage },
                { id: "display", i: "brightness_6", t: I18n.t("Pantalla"), h: I18n.t("Luz nocturna, brillo, contraste, gamma y saturación."), c: displayPage },
                { id: "printers", i: "print", t: I18n.t("Impresoras"), h: I18n.t("Agrega impresoras, elige la principal e imprime una prueba."), c: printersPage },
                { id: "input", i: "mouse", t: I18n.t("Mouse y touchpad"), h: I18n.t("Velocidad, aceleración, desplazamiento y clics."), c: inputPage },
                { id: "cursors", i: "arrow_selector_tool", t: I18n.t("Cursores"), h: I18n.t("El tema y el tamaño del puntero. Agrega los tuyos desde un archivo."), c: cursorsPage },
            ]
            // nombres viejos de páginas (IPC y ajustes guardados)
            readonly property var aliases: ({ "bar-old": "bar", "menu": "launcher" })
            property string current: "home"
            readonly property var page: pages.find(p => p.id === current) ?? null
            function go(id: string): void {
                id = aliases[id] ?? id;
                current = pages.some(p => p.id === id) ? id : "home";
                Settings.setUi("advanced", false);
                search.text = "";
            }

            // buscador: qué opción está en qué sección
            readonly property var index: [
                [I18n.t("transparente transparencia barra"), "bar", I18n.t("Transparencia de la barra")], [I18n.t("arriba abajo posición barra"), "bar", I18n.t("Barra arriba o abajo")],
                [I18n.t("flotante pegada dock forma barra"), "bar", I18n.t("Forma de la barra")], [I18n.t("reloj hora fecha segundos 24"), "bar", I18n.t("Reloj")],
                [I18n.t("clima tiempo temperatura"), "bar", I18n.t("Clima en la barra")], [I18n.t("uso pc cpu ram memoria procesador"), "bar", I18n.t("Uso del PC en la barra")],
                [I18n.t("mostrar escritorio minimizar todo"), "bar", I18n.t("Botón «Mostrar escritorio»")], [I18n.t("ocultar automáticamente esconder"), "bar", I18n.t("Ocultar la barra")],
                [I18n.t("inicio buscar shade ia asistente botones elementos orden"), "bar", I18n.t("Qué aparece en la barra")], [I18n.t("menú inicio apps buscador windows spotlight pantalla completa lateral"), "launcher", I18n.t("Menú Inicio")], [I18n.t("isla dinámica"), "bar", I18n.t("Isla dinámica")],
                [I18n.t("fondo pantalla wallpaper imagen video"), "colors", I18n.t("Fondo de pantalla")], [I18n.t("oscuro claro modo"), "colors", I18n.t("Modo claro u oscuro")],
                [I18n.t("acento color"), "colors", I18n.t("Color de acento")], [I18n.t("íconos iconos tema carpetas"), "colors", I18n.t("Tema de íconos")],
                [I18n.t("vidrio desenfoque blur opacidad cristal tinte"), "colors", I18n.t("Efecto vidrio")], [I18n.t("texto tamaño letra fuente"), "colors", I18n.t("Tamaño del texto")],
                [I18n.t("escritorio íconos iconos papelera anclar"), "desktop", I18n.t("Íconos en el escritorio")], [I18n.t("nieve navidad invierno copos"), "desktop", I18n.t("Nieve")],
                [I18n.t("esquinas redondas ventanas"), "windows", I18n.t("Esquinas de las ventanas")], [I18n.t("botones cerrar minimizar izquierda"), "windows", I18n.t("Botones de las ventanas")],
                [I18n.t("animaciones abrir minimizar gelatina estela"), "windows", I18n.t("Animaciones")], [I18n.t("mosaico tiling organizar"), "windows", I18n.t("Mosaico automático")],
                [I18n.t("bloqueo tarjetas privacidad clima ciudad"), "lock", I18n.t("Pantalla de bloqueo")], [I18n.t("sonidos volumen inicio"), "sounds", I18n.t("Sonidos")],
                [I18n.t("luz nocturna brillo contraste gamma saturación"), "display", I18n.t("Pantalla y luz nocturna")],
                [I18n.t("impresora imprimir escaner papel cups"), "printers", I18n.t("Impresoras")],
                [I18n.t("mouse ratón touchpad velocidad rueda zurdo"), "input", I18n.t("Mouse y touchpad")],
                [I18n.t("cursor cursores puntero flecha tema tamaño personalizado"), "cursors", I18n.t("Cursores")],
                [I18n.t("estilo estilos shell serpantium nimbus caelestial aurora compartir exportar"), "styles", I18n.t("Estilos y forma del shell")],
                [I18n.t("perfil trabajo estudio gaming juegos completo rendimiento oficina"), "profile", I18n.t("Perfil")],
                [I18n.t("foto avatar imagen perfil cuenta"), "profile", I18n.t("Tu foto")],
                [I18n.t("rendimiento ahorro máximo energía barra"), "bar", I18n.t("Rendimiento en la barra")]
            ]
            readonly property var results: {
                const q = search.text.trim().toLowerCase();
                if (q.length < 2) return [];
                const words = q.split(/\s+/);
                return index.filter(e => words.every(w => (e[0] + " " + e[2].toLowerCase()).includes(w))).slice(0, 6);
            }

            Component.onCompleted: { Settings.snapshot(); Settings.setUi("advanced", false); win.openStart(); }

            Component { id: homePage; Home { onGo: id => win.go(id) } }
            Component { id: profilePage; ProfilePage {} }
            Component { id: stylesPage; StylesPage {} }
            Component { id: colorsPage; ColorsPage {} }
            Component { id: taskbarPage; TaskbarPage {} }
            Component { id: launcherPage; LauncherPage {} }
            Component { id: desktopPage; DesktopPage {} }
            Component { id: windowsPage; WindowsPage {} }
            Component { id: lockPage; LockPage {} }
            Component { id: modesPage; ModesPage {} }
            Component { id: soundsPage; SoundsPage {} }
            Component { id: displayPage; DisplayPage {} }
            Component { id: printersPage; PrintersPage {} }
            Component { id: inputPage; InputPage {} }
            Component { id: cursorsPage; CursorsPage {} }

            Shortcut { sequence: "Escape"; onActivated: { if (win.current === "home") Shell.personalizeOpen = false; else win.go("home"); } }
            Shortcut { sequence: "Alt+Left"; onActivated: win.go("home") }

            // Para probar sin mouse: qs ipc call personalize page bar
            IpcHandler {
                target: "personalize"
                function page(id: string): void { win.go(id); }
                function advanced(on: bool): void { Settings.setUi("advanced", on); }
                function scroll(y: real): void { flick.contentY = y; }
                function find(text: string): void { search.text = text; }
            }

            // ======================================================== menú lateral
            Rectangle {
                id: sidebar
                width: 290
                height: parent.height
                color: Theme.dark ? Qt.darker(Theme.surface, 1.18) : Qt.darker(Theme.surface, 1.04)

                ColumnLayout {
                    anchors.fill: parent
                    anchors.margins: 18
                    spacing: 3

                    RowLayout {
                        Layout.leftMargin: 6; Layout.topMargin: 6; Layout.bottomMargin: 14
                        spacing: 12
                        Image {
                            Layout.preferredWidth: 40; Layout.preferredHeight: 40
                            source: Quickshell.shellDir + "/assets/quantum-personalize.svg"
                            sourceSize: Qt.size(80, 80)
                        }
                        Txt { text: I18n.t("Personalizar"); font.pixelSize: Theme.textTitle; font.weight: Font.Bold }
                    }

                    // buscador
                    Rectangle {
                        id: searchBox
                        Layout.fillWidth: true
                        Layout.bottomMargin: 12
                        implicitHeight: 42; radius: 21
                        color: Theme.surfaceContainer
                        border.width: search.activeFocus ? 2 : 1
                        border.color: search.activeFocus ? Theme.alpha(Theme.primary, 0.7) : Theme.alpha(Theme.fg, 0.08)
                        RowLayout {
                            anchors.fill: parent; anchors.leftMargin: 14; anchors.rightMargin: 14
                            spacing: 10
                            Icon { text: "search"; size: 20; color: Theme.fgMuted }
                            TextInput {
                                id: search
                                Layout.fillWidth: true
                                color: Theme.fg; font.family: Theme.font; font.pixelSize: Theme.textNormal
                                selectionColor: Theme.alpha(Theme.primary, 0.4)
                                clip: true
                                onAccepted: if (win.results.length) win.go(win.results[0][1])
                                Txt { visible: !search.text; anchors.verticalCenter: parent.verticalCenter
                                      text: I18n.t("Buscar un ajuste"); color: Theme.fgMuted }
                            }
                        }
                    }

                    // Mantiene todas las secciones accesibles en ventanas bajas.
                    Flickable {
                        Layout.fillWidth: true
                        Layout.fillHeight: true
                        contentHeight: sections.implicitHeight
                        clip: true
                        boundsBehavior: Flickable.StopAtBounds

                        ColumnLayout {
                            id: sections
                            width: parent.width
                            spacing: 3
                            Repeater {
                                model: [{ id: "home", t: I18n.t("Inicio"), i: "home" }].concat(win.pages)
                                Rectangle {
                                    id: nav
                                    required property var modelData
                                    readonly property bool on: win.current === modelData.id
                                    Layout.fillWidth: true
                                    implicitHeight: 44; radius: 12
                                    color: on ? Theme.alpha(Theme.primary, 0.18) : navArea.containsMouse ? Theme.alpha(Theme.fg, 0.05) : "transparent"
                                    Behavior on color { ColorAnimation { duration: Theme.animFast } }
                                    Rectangle {
                                        visible: nav.on
                                        anchors.verticalCenter: parent.verticalCenter
                                        width: 4; height: 20; radius: 2; color: Theme.primary
                                    }
                                    Icon { x: 16; anchors.verticalCenter: parent.verticalCenter; text: nav.modelData.i; size: 21
                                           fill: nav.on ? 1 : 0; color: nav.on ? Theme.primary : Theme.fgMuted }
                                    Txt { x: 52; anchors.verticalCenter: parent.verticalCenter; width: parent.width - 60; elide: Text.ElideRight
                                          text: nav.modelData.t; font.weight: nav.on ? Font.DemiBold : Font.Normal
                                          color: nav.on ? Theme.fg : Theme.fgMuted }
                                    MouseArea { id: navArea; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor
                                                onClicked: win.go(nav.modelData.id) }
                                }
                            }
                        }
                    }

                    Rectangle { Layout.fillWidth: true; implicitHeight: 1; color: Theme.alpha(Theme.fg, 0.08); Layout.bottomMargin: 6 }
                    // restablecer (pide confirmar)
                    Rectangle {
                        id: resetBtn
                        property bool sure: false
                        Layout.fillWidth: true
                        implicitHeight: 40; radius: 12
                        color: resetArea.containsMouse ? Theme.alpha(Theme.error, 0.1) : "transparent"
                        Icon { x: 14; anchors.verticalCenter: parent.verticalCenter; text: "restart_alt"; size: 19
                               color: resetBtn.sure ? Theme.error : Theme.fgMuted }
                        Txt { x: 46; anchors.verticalCenter: parent.verticalCenter; width: parent.width - 54; elide: Text.ElideRight
                              text: resetBtn.sure ? I18n.t("¿Seguro? Toca otra vez") : I18n.t("Restablecer todo")
                              color: resetBtn.sure ? Theme.error : Theme.fgMuted; font.pixelSize: Theme.textSmall + 1 }
                        MouseArea {
                            id: resetArea; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor
                            onClicked: { if (!resetBtn.sure) { resetBtn.sure = true; sureTimer.restart(); return; }
                                         resetBtn.sure = false; Settings.resetAll(); }
                        }
                        Timer { id: sureTimer; interval: 3000; onTriggered: resetBtn.sure = false }
                    }
                }
            }

            // ======================================================== vista previa (fija a la derecha)
            Item {
                id: previewCol
                readonly property bool shown: win.width >= 1250
                visible: shown
                anchors.right: parent.right
                width: shown ? 360 : 0
                height: parent.height
                Rectangle { width: 1; height: parent.height; color: Theme.alpha(Theme.fg, 0.07) }
                ColumnLayout {
                    x: 26; y: 30; width: parent.width - 52
                    spacing: 14
                    Txt { text: I18n.t("VISTA PREVIA"); font.pixelSize: Theme.textSmall; font.weight: Font.Bold; font.letterSpacing: 1.3; color: Theme.primary }
                    MiniDesktop {
                        Layout.fillWidth: true
                        Layout.preferredHeight: (previewCol.width - 52) * 9 / 16
                        v: Settings.visualState()
                    }
                    Txt {
                        Layout.fillWidth: true
                        text: I18n.t("Los cambios se ven aquí y en tu escritorio al instante. Si algo no te gusta, usa Deshacer.")
                        color: Theme.fgMuted; font.pixelSize: Theme.textSmall + 1; wrapMode: Text.WordWrap; lineHeight: 1.2
                    }
                    PillButton {
                        text: I18n.t("Deshacer"); icon: "undo"
                        enabled_: Settings.changed
                        onClicked: Settings.undo()
                    }
                }
            }

            // ======================================================== contenido
            Flickable {
                id: flick
                anchors.left: sidebar.right
                anchors.right: previewCol.left
                height: parent.height
                contentHeight: body.implicitHeight + 70
                clip: true
                boundsBehavior: Flickable.StopAtBounds

                ColumnLayout {
                    id: body
                    x: 40; y: 34
                    width: flick.width - 80
                    spacing: 24

                    // encabezado de la sección
                    ColumnLayout {
                        Layout.fillWidth: true
                        spacing: 6
                        Txt { text: win.page ? win.page.t : I18n.t("Personalizar"); font.pixelSize: Theme.textTitle + 10; font.weight: Font.Black }
                        Txt { Layout.fillWidth: true; text: win.page ? win.page.h : I18n.t("Elige qué quieres cambiar")
                              color: Theme.fgMuted; font.pixelSize: Theme.textNormal + 1; wrapMode: Text.WordWrap }
                        // sin vista previa a la derecha (ventana angosta): Deshacer va aquí
                        PillButton {
                            visible: !previewCol.shown
                            Layout.topMargin: 6
                            text: I18n.t("Deshacer"); icon: "undo"
                            enabled_: Settings.changed
                            onClicked: Settings.undo()
                        }
                    }

                    Loader {
                        id: loader
                        Layout.fillWidth: true
                        sourceComponent: win.page ? win.page.c : homePage
                        // entrada suave al cambiar de sección
                        opacity: 0
                        onLoaded: { flick.contentY = 0; fade.restart(); }
                        NumberAnimation on opacity { id: fade; from: 0; to: 1; duration: Theme.anim; easing.type: Easing.OutCubic }
                        transform: Translate { y: (1 - loader.opacity) * 14 }
                    }
                }

                // barra de desplazamiento fina
                Rectangle {
                    visible: flick.contentHeight > flick.height
                    x: flick.width - 8
                    y: flick.contentY + flick.visibleArea.yPosition * flick.height
                    width: 4
                    height: flick.visibleArea.heightRatio * flick.height
                    radius: 2
                    color: Theme.alpha(Theme.fg, 0.25)
                }
            }


            // resultados del buscador (debajo de la caja)
            Rectangle {
                visible: win.results.length > 0
                // se recalcula al cambiar los resultados o el tamaño (mapToItem no avisa solo)
                x: { win.results; win.width; return searchBox.mapToItem(win.contentItem, 0, 0).x; }
                y: { win.results; win.width; return searchBox.mapToItem(win.contentItem, 0, 0).y + searchBox.height + 6; }
                width: 340
                height: resCol.implicitHeight + 12
                radius: 14
                color: Theme.surfaceHigh
                border.width: 1; border.color: Theme.alpha(Theme.fg, 0.1)
                z: 50
                Column {
                    id: resCol
                    x: 6; y: 6; width: parent.width - 12
                    Repeater {
                        model: win.results
                        Rectangle {
                            id: res
                            required property var modelData
                            width: resCol.width; height: 48; radius: 10
                            color: resArea.containsMouse ? Theme.surfaceHighest : "transparent"
                            Column {
                                anchors.verticalCenter: parent.verticalCenter; x: 12
                                Txt { text: res.modelData[2]; font.weight: Font.DemiBold }
                                Txt { text: (win.pages.find(p => p.id === res.modelData[1])?.t ?? ""); color: Theme.fgMuted; font.pixelSize: Theme.textSmall }
                            }
                            MouseArea { id: resArea; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor
                                        onClicked: win.go(res.modelData[1]) }
                        }
                    }
                }
            }
        }
    }
}
