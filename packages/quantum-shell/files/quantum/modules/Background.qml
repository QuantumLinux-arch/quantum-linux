import QtQuick
import QtQuick.Effects
import Quickshell
import Quickshell.Services.UPower
import Quickshell.Wayland
import qs.services
import qs.components
import "desktop"

// Fondo de pantalla en cada monitor. Al cambiarlo, el nuevo se revela con un
// círculo que crece desde el centro, con un anillo de luz en el borde.
Variants {
    model: Wm.screens

    PanelWindow {
        id: win

        required property ShellScreen modelData
        // Con un juego o un video a pantalla completa en esta pantalla, la sesión no se bloquea ni se apaga
        // por inactividad (jugando con control no hay teclado ni mouse: hypridle bloqueaba a los 10 minutos).
        IdleInhibitor {
            window: win
            enabled: (Wm.active?.fullscreen ?? false) && Wm.fullscreenOn(win.screen)
        }
        // «quantum:live» = fondo vivo (el átomo de Quantum animado); si no, una imagen
        readonly property bool live: Settings.appearance.wallpaper === "quantum:live"
        // la imagen que revela el círculo (en los fondos animados, un cuadro fijo del video)
        readonly property string source: !live && Settings.appearance.wallpaper ? Settings.stillUrl(Settings.appearance.wallpaper) : ""
        // Fondos animados (video o GIF): se pausan con juegos o videos a pantalla completa,
        // el Modo juego, con batería, sin gráfica real o con la pantalla bloqueada
        readonly property string wall: Settings.appearance.wallpaper
        readonly property bool anim: Settings.isAnimated(wall)
        readonly property var battery: UPower.displayDevice
        // con batería (portátil desenchufado) el video queda quieto: es el mismo cuadro, sin gastar
        readonly property bool onBattery: (battery?.isLaptopBattery ?? false) && UPower.onBattery
        // sin gráfica real (VM, PC sin driver) cada cuadro lo dibuja el procesador: casi 2 núcleos ocupados
        readonly property bool softwareGl: !!Quickshell.env("QUANTUM_SOFTWARE_GL")
        // también se pausa detrás de una ventana maximizada (no se ve y ahorra CPU: el video cuesta ~9 % de un núcleo)
        readonly property bool covered: !!Wm.active && !Wm.active.minimized && ((Wm.active.fullscreen ?? false) || (Wm.active.maximized ?? false))
        readonly property bool paused: Shell.gameMode || covered || onBattery || softwareGl || Shell.locked
        // radio del círculo que revela el fondo nuevo
        property real radius: 0
        readonly property real maxRadius: Math.hypot(width, height) / 2 + 40
        property bool revealing: false

        // Variants difiere la destrucción hasta el final del evento.
        readonly property bool hasOutput: Wm.screens.includes(modelData)
        screen: hasOutput ? modelData : null
        visible: hasOutput
        readonly property bool isPrimary: modelData === Wm.firstScreen
        readonly property bool deskActive: hasOutput && isPrimary && Parts.desk !== "aurora"
        readonly property bool deskNeedsKbd: deskActive && !Wm.fullscreenOn(modelData)
                                             && (Settings.appearance.desktopWidgets ?? []).some(x => x.type === "notes")
        // Reserva de barra superior y dock para que los íconos del escritorio respeten exactamente el área útil.
        readonly property bool topBarOn: Parts.top === "caelestial" && Settings.layout.style !== "single"
                                         && Settings.dock.position !== "top" && !(Settings.layout.topBar.autohide ?? false)
        readonly property int topBarH: topBarOn ? (Settings.layout.topBar.floating ? 54 : 46)
                                     : (Parts.top === "nimbus" || Parts.top === "serpantium") ? 48 : 0
        readonly property bool dockShown: Parts.dock === "quantum" && !Settings.dock.autohide
        readonly property int dockBarH: Math.round(56 * Theme.dockScale)
        readonly property bool dockFloat: Settings.dock.shape === "attached" ? false
                                        : (Settings.dock.shape === "floating" || Settings.dock.shape === "dock" || Settings.dock.floating)
        readonly property int dockReserve: dockShown ? (dockBarH + (dockFloat ? 14 : 0)) : 0
        readonly property int topReserve: topBarH + (Settings.dock.position === "top" ? dockReserve : 0)
        readonly property int bottomReserve: Settings.dock.position === "top" ? 0 : dockReserve

        WlrLayershell.layer: WlrLayer.Background
        WlrLayershell.namespace: "quantum-background"
        WlrLayershell.keyboardFocus: deskNeedsKbd ? WlrKeyboardFocus.OnDemand : WlrKeyboardFocus.None
        exclusionMode: ExclusionMode.Ignore
        anchors { top: true; bottom: true; left: true; right: true }
        color: Theme.surface

        Component.onCompleted: under.source = source
        onSourceChanged: {
            if (!under.source.toString() || Theme.animMult === 0)
                under.source = source;
            else
                over.source = source;
        }

        component Wall: Image {
            anchors.fill: parent
            fillMode: Image.PreserveAspectCrop
            asynchronous: true
            cache: false
            sourceSize: Qt.size(win.width, win.height)
        }

        // el fondo actual
        Wall { id: under; visible: !win.live }

        // el fondo animado, encima del cuadro fijo (aparece con un fundido cuando ya corre).
        // Se crea un reproductor NUEVO por cada fondo (Repeater con la ruta como modelo): antes se reutilizaba
        // el mismo y, si el anterior estaba en pausa (ventana maximizada, Modo juego…) o el cambio de archivo
        // lo detenía, el nuevo nunca arrancaba y solo se veía la imagen fija.
        // El video se carga desde BackgroundVideo.qml para no importar QtMultimedia con fondos fijos.
        Repeater {
            id: animRep
            model: win.anim && !win.live ? [win.wall] : []
            Loader {
                id: animLayer
                required property string modelData
                readonly property bool isVid: Settings.isVideo(modelData)
                anchors.fill: parent
                source: isVid ? Qt.resolvedUrl("BackgroundVideo.qml") : ""
                sourceComponent: isVid ? null : gifC
                property bool ready: false
                property int tries: 0
                opacity: ready && !win.revealing ? 1 : 0
                Behavior on opacity { NumberAnimation { duration: 450 } }
                // si el reproductor falla (archivo aún copiándose, decodificador ocupado…), se reintenta hasta 2 veces
                function retry(): void {
                    if (tries >= 2) return;
                    tries++; ready = false; active = false; retryT.restart();
                }
                Timer { id: retryT; interval: 1200; onTriggered: animLayer.active = true }
                Binding {
                    target: animLayer.item
                    property: "sourceUrl"
                    value: win.fileUrl(animLayer.modelData)
                    when: animLayer.isVid && animLayer.status === Loader.Ready
                }
                Binding {
                    target: animLayer.item
                    property: "hold"
                    value: win.paused
                    when: animLayer.isVid && animLayer.status === Loader.Ready
                }
                Connections {
                    target: animLayer.isVid ? animLayer.item : null
                    function onReadyChanged(): void {
                        if (animLayer.item && animLayer.item.ready) animLayer.ready = true;
                    }
                    function onFailed(): void { animLayer.retry(); }
                }
            }
        }
        // ruta → URL de archivo (los nombres con #, % o ? rompían «file://» + ruta)
        function fileUrl(p: string): string {
            return "file://" + p.replace(/%/g, "%25").replace(/#/g, "%23").replace(/\?/g, "%3F");
        }
        Component {
            id: gifC
            AnimatedImage {
                readonly property var host: parent
                source: win.fileUrl(host.modelData)
                fillMode: Image.PreserveAspectCrop
                cache: false
                playing: !win.paused
                onStatusChanged: {
                    if (status === Image.Ready) host.ready = true;
                    else if (status === Image.Error && host && typeof host.retry === "function") host.retry();
                }
            }
        }

        // el fondo nuevo: se carga escondido y se muestra a través del círculo
        Wall {
            id: over
            visible: false
            onStatusChanged: {
                if (status === Image.Ready && source.toString() === win.source) {
                    win.radius = 0;
                    win.revealing = true;
                    reveal.restart();
                }
            }
        }
        NumberAnimation {
            id: reveal
            target: win
            property: "radius"
            to: win.maxRadius
            duration: Math.round(1100 * Math.max(0.5, Theme.animMult))
            easing.type: Easing.InOutCubic
            // al terminar, el nuevo pasa a ser el de abajo
            onFinished: under.source = over.source
        }
        Connections {
            target: under
            function onStatusChanged() {
                if (under.status === Image.Ready && under.source === over.source) {
                    win.revealing = false;
                    over.source = "";
                }
            }
        }

        // la máscara y el efecto solo existen mientras se revela un fondo nuevo: antes la capa (una imagen del
        // tamaño de la pantalla, ~8 MB por monitor) quedaba en memoria todo el tiempo
        Item {
            id: mask
            anchors.fill: parent
            visible: false
            layer.enabled: win.revealing
            Rectangle {
                x: parent.width / 2 - win.radius
                y: parent.height / 2 - win.radius
                width: win.radius * 2
                height: width
                radius: win.radius
                color: "white"
            }
        }
        Loader {
            anchors.fill: parent
            active: win.revealing && !win.live
            sourceComponent: MultiEffect {
                source: over
                maskEnabled: true
                maskSource: mask
                maskThresholdMin: 0.5
                maskSpreadAtMin: 0.2
            }
        }
        // anillo de luz con los colores de Quantum en el borde del círculo
        Rectangle {
            visible: win.revealing && !win.live && win.radius < win.maxRadius - 1
            x: win.width / 2 - win.radius
            y: win.height / 2 - win.radius
            width: win.radius * 2
            height: width
            radius: win.radius
            color: "transparent"
            border.width: 3
            border.color: Theme.alpha(Theme.brandCyan, 0.7 * (1 - win.radius / win.maxRadius))
        }

        // Un secreto: cada tanto (8 a 20 minutos) una mariposa rosada cruza el fondo volando.
        // No sale con juegos, pantalla completa ni bloqueo. QUANTUM_BUTTERFLY=<segundos> para probarla.
        Item {
            id: butterfly
            property real t: -1                       // 0..1 mientras vuela
            property real flap: 0
            property real startY: win.height * 0.4
            property bool rtl: false
            visible: t >= 0
            width: 46; height: 46
            x: (rtl ? 1 - t : t) * (win.width + 120) - 60
            y: startY - Math.sin(t * Math.PI) * win.height * 0.12 + Math.sin(t * 18) * 18
            rotation: (rtl ? -1 : 1) * (8 * Math.cos(t * 18))
            Image {
                anchors.fill: parent
                source: Quickshell.shellDir + "/assets/mariposa-izq.svg"
                sourceSize: Qt.size(92, 92)
                transform: Scale { origin.x: 23; xScale: 0.25 + 0.75 * Math.abs(Math.cos(butterfly.flap)) }
            }
            Image {
                anchors.fill: parent
                source: Quickshell.shellDir + "/assets/mariposa-der.svg"
                sourceSize: Qt.size(92, 92)
                transform: Scale { origin.x: 23; xScale: 0.25 + 0.75 * Math.abs(Math.cos(butterfly.flap)) }
            }
            Image {
                anchors.fill: parent
                source: Quickshell.shellDir + "/assets/mariposa-cuerpo.svg"
                sourceSize: Qt.size(92, 92)
            }
            FrameAnimation {
                running: butterfly.t >= 0
                onTriggered: {
                    butterfly.flap += frameTime * 11;
                    butterfly.t += frameTime / 11;            // cruza en 11 s
                    if (butterfly.t > 1) butterfly.t = -1;
                }
            }
            Timer {
                readonly property int test: parseInt(Quickshell.env("QUANTUM_BUTTERFLY") || "0")
                running: true
                interval: test > 0 ? test * 1000 : (8 + Math.random() * 12) * 60000
                repeat: true
                onTriggered: {
                    if (!win.paused && butterfly.t < 0) {
                        butterfly.startY = win.height * (0.25 + 0.35 * Math.random());
                        butterfly.rtl = Math.random() < 0.5;
                        butterfly.t = 0;
                    }
                    if (test <= 0) interval = (8 + Math.random() * 12) * 60000;
                }
            }
        }

        // Nieve de Navidad: sobre el fondo y detrás de todo; se pausa igual que los fondos animados
        LazyLoader {
            active: (Settings.appearance.snow ?? "season") !== "off" && !win.softwareGl
            Snow {
                parent: win.contentItem
                anchors.fill: parent
                z: 5
                // cuesta ~25 % de un núcleo entre el shell y Wayfire: solo cae con el escritorio a la vista
                paused: win.paused || (!!Wm.active && !Wm.active.minimized)
            }
        }

        // Fondo vivo: se pausa con juegos, ventanas a pantalla completa o maximizadas,
        // el modo juego o la pantalla bloqueada, para no gastar batería ni gráfica.
        LazyLoader {
            active: win.live
            LiveWallpaper {
                parent: win.contentItem
                anchors.fill: parent
                running: !Shell.gameMode && !(Wm.active?.fullscreen ?? false) && !(Wm.active?.maximized ?? false)
                         && Settings.windows.animations !== "none" && !win.onBattery && !Shell.locked
            }
        }

        // Íconos y widgets del escritorio dentro del mismo PanelWindow de fondo
        // (evita duplicar una segunda superficie/FBO fullscreen de ~60 MiB).
        Loader {
            id: deskLoader
            active: win.deskActive
            z: 10
            anchors.left: parent.left
            anchors.right: parent.right
            anchors.top: parent.top
            anchors.bottom: parent.bottom
            anchors.topMargin: win.topReserve
            anchors.bottomMargin: win.bottomReserve
            sourceComponent: Component {
                DesktopIcons {
                    anchors.fill: parent
                    screen: win.modelData
                }
            }
        }
    }
}
