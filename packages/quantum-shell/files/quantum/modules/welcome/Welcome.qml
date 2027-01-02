import QtQuick
import QtQuick.Shapes
import Quickshell
import Quickshell.Io
import Quickshell.Wayland
import qs.services
import qs.components

// Bienvenida del primer inicio (después de instalar): primero para qué vas a usar el PC (perfil), que deja
// preseleccionados los pasos siguientes; después cómo se ve el escritorio, los colores y el fondo, el shell,
// los sonidos y los íconos. Todo se aplica al instante y se puede
// cambiar después en Personalizar. No aparece en el sistema en vivo.
// Para probar: qs ipc call welcome open
PanelWindow {
    id: win

    property bool open: false
    property real progress: 0
    property int step: 0
    property string chosen: "quantum"
    property string profile: "full"
    property bool live: true                         // hasta saber si es el sistema en vivo

    readonly property string wallDir: Quickshell.env("QUANTUM_WALLPAPERS") || "/usr/share/backgrounds/quantum"
    readonly property string pulsar: wallDir + "/quasar.jpg"   // fondo de fábrica (3.0: Quásar)

    visible: open || progress > 0.001
    screen: Wm.screen
    WlrLayershell.layer: WlrLayer.Overlay
    WlrLayershell.namespace: "quantum-welcome"
    WlrLayershell.keyboardFocus: open ? WlrKeyboardFocus.Exclusive : WlrKeyboardFocus.None
    exclusionMode: ExclusionMode.Ignore
    anchors { top: true; bottom: true; left: true; right: true }
    color: "transparent"


    readonly property string headingFont: Qt.fontFamilies().includes("Manrope") ? "Manrope" : "Inter"
    readonly property string login: Quickshell.env("USER") || ""
    property string firstName: login.charAt(0).toUpperCase() + login.slice(1)
    property bool panel: false
    property int reached: 0
    property bool finishing: false

    Process {
        running: true
        command: ["getent", "passwd", win.login]
        stdout: StdioCollector {
            onStreamFinished: {
                const gecos = (text.split(":")[4] || "").split(",")[0].trim();
                if (gecos) win.firstName = gecos.split(/\s+/)[0];
            }
        }
    }
    onOpenChanged: {
        if (open) {
            closeAnim.stop();
            progress = 1;
        } else closeAnim.start();
    }
    NumberAnimation {
        id: closeAnim
        target: win; property: "progress"; to: 0; duration: 900; easing.type: Easing.InOutCubic
        onFinished: {
            if (win.finishing) {
                // ya se guardó al tocar «Empezar», pero si una relectura del archivo la pisó, que no vuelva a salir
                if (!Settings.ui.welcomed) Settings.setUi("welcomed", true);
                Quickshell.execDetached(["quantum-drivers", "--now"]);
                win.applyIcons();
                win.finishing = false;
            }
            Shell.welcomeRequested = false;
        }
    }
    // Se abre sola la primera vez (si no es el sistema en vivo)
    Process {
        running: true
        command: ["sh", "-c", "test -d /run/archiso && echo live || echo installed"]
        stdout: StdioCollector {
            onStreamFinished: {
                win.live = text.trim() === "live";
                if (Shell.welcomeRequested) win.show();
                else if (!win.live && !Settings.ui.welcomed) win.show();
            }
        }
    }
    // si en el paso 2 eligió fondo o colores, Serpantium los respeta (no pone su fondo rosado)
    property bool lookTouched: false
    function show(): void {
        if (finishing) return;
        intro.reset();
        panel = false;
        reached = 0;
        lookTouched = false;
        step = 0;
        profile = Settings.ui.profile || "full";
        if (Settings.ui.style === "custom") chosen = "quantum";
        open = true;
    }
    function finish(): void {
        if (!open || finishing) return;
        finishing = true;
        Shell.welcomeRequested = true; // mantiene la ventana cargada durante el fundido
        Sounds.stopPreview();
        // el perfil: control de Rendimiento, Fotón anclado, widgets y las apps que falten (después del estilo)
        Profiles.applyExtras(win.profile, true, true);   // sin pisar el fondo ni el estilo que eligió
        // primero «fresh» y después «welcomed»: al ponerse welcomed se crea Novedades y ya tiene que verlo
        if (!Settings.ui.lastVersion) Settings.setUi("lastVersion", "fresh");   // recién instalado: sin Novedades
        Settings.setUi("welcomed", true);
        open = false;
    }

    Component.onCompleted: Shell.welcome = win
    Component.onDestruction: if (Shell.welcome === win) Shell.welcome = null
    // ---------------------------------------------------------------- estilos (paso 1)
    // Usan los mismos valores que los estilos de un clic de Personalizar (styles/*.json).
    readonly property var options: [
        { id: "windows", name: I18n.t("Windows"), tag: I18n.t("Lo de siempre"),
          desc: I18n.t("Barra pegada abajo con los íconos a la izquierda. Como siempre."),
          style: "clasico", values: { appearance: { accent: "#2F7BFF", panelOpacity: 0.95 }, layout: { style: "single", launcher: "windows" },
                                      dock: { floating: false, align: "left" }, windows: { corners: "sharp", animations: "fast" } } },
        { id: "quantum", name: I18n.t("Quantum"), tag: I18n.t("Recomendado"),
          desc: I18n.t("Barra flotante, animaciones y los colores de tu fondo."),
          style: "quantum", values: { appearance: { dynamicColors: true, wallpaper: win.pulsar } } },
        { id: "macos", name: "macOS", tag: "",
          desc: I18n.t("Barra arriba y un dock centrado, limpio y elegante."),
          style: "muelle", values: { appearance: { accent: "#FF6B8B" }, layout: { style: "split", topBar: { floating: false, showApp: true } },
                                     dock: { floating: true, align: "center", size: "large", showSearch: false },
                                     windows: { corners: "round", buttonsLeft: true, animations: "smooth" } } },
        { id: "minimal", name: I18n.t("Minimal"), tag: "",
          desc: I18n.t("Claro y limpio: la barra se esconde sola."),
          style: "minimal", values: { appearance: { mode: "light", accent: "#5B5BD6", panelOpacity: 0.92 },
                                      layout: { topBar: { floating: false, showApp: false } },
                                      dock: { autohide: true, showSearch: false },
                                      windows: { corners: "round", animations: "smooth", openAnimation: "fade" } } },
    ]
    // perfil (paso 1): deja preseleccionados el estilo y el shell de los pasos siguientes
    function pickProfile(id: string): void {
        const p = Profiles.get(id);
        if (!p) return;
        profile = id;
        pick(p.look);
        // el fondo y las animaciones del perfil van ahora (no al terminar): los pasos siguientes pueden cambiarlos
        const extra = {};
        if (p.wallpaper) extra.appearance = { wallpaper: p.wallpaper };
        if (p.animations) extra.windows = { animations: p.animations };
        if (Object.keys(extra).length) Settings.setMany(extra);
        if (Settings.ui.shell !== p.shell) Serp.choose(p.shell, true, true);
    }
    function pick(id: string): void {
        const o = options.find(x => x.id === id);
        if (!o) return;
        chosen = id;
        Settings.applyStyle(o.style, o.values);     // se ve al instante detrás
    }

    readonly property var walls: [wallDir + "/quasar.jpg", wallDir + "/pulsar.jpg", wallDir + "/animados/onda.mp4", "quantum:live", wallDir + "/animados/montanas.mp4", wallDir + "/biblioteca.jpg",
                                  wallDir + "/orbita.png", wallDir + "/animados/aurora.mp4"]
    readonly property var accents: ["#6A5CFF", "#2F7BFF", "#14B8A6", "#22C55E", "#F59E0B", "#FF6B8B", "#E5484D"]
    function stepShell(d: int): void {
        const ids = shells.map(x => x.id);
        const i = Math.max(0, ids.indexOf(Settings.ui.shell));
        Serp.choose(ids[Math.max(0, Math.min(ids.length - 1, i + d))], win.lookTouched, true);
    }
    readonly property var shells: [
        { id: "caelestial", name: I18n.t("Caelestial"), tag: I18n.t("El de siempre"),
          desc: I18n.t("Inspirado en Caelestia Shell, pero más liviano: barra arriba, dock flotante y paneles de vidrio con tus colores.") },
        { id: "serpantium", ownBar: true, name: I18n.t("Serpantium"), tag: I18n.t("Píldoras"),
          desc: I18n.t("Inspirado en Serpantinum de ilyamiro: barra de píldoras, paneles oscuros que bajan, letra monoespaciada y tonos rosados.") },
        { id: "nimbus", ownBar: true, name: I18n.t("Nimbus"), tag: I18n.t("Píldoras"),
          desc: I18n.t("Píldoras flotantes y un panel que se estira como una gota: tu día, tu PC y tu música, con engranajes vivos.") },
        { id: "aurora", ownBar: true, name: I18n.t("Aurora"), tag: I18n.t("Nuevo"),
          desc: I18n.t("Barra de menú arriba y dock de cristal abajo, con Launchpad, Spotlight y widgets. Basado en MacShell de 0-ss.") },
    ]
    // los estilos «Windows» y «macOS» arman la barra y el dock de Caelestial; Serpantium, Nimbus y Aurora traen
    // su propia barra y no los usan (reporte del dueño: eligió Windows y luego Nimbus, y la barra no cambió)
    readonly property bool lookNeedsCaelestial: chosen === "windows" || chosen === "macos"
    readonly property string chosenName: (options.find(o => o.id === chosen) ?? {}).name ?? ""
    property string pickedIcons: Icons.current
    function applyIcons(): void { Icons.choose(pickedIcons); }
    readonly property var steps: [
        [I18n.t("Uso"), "person", I18n.t("¿Para qué vas a usar tu PC?"), I18n.t("Dejamos todo listo para ti. Lo cambias cuando quieras.")],
        [I18n.t("Escritorio"), "desktop_windows", I18n.t("Elige cómo se ve tu escritorio"), I18n.t("Puedes cambiarlo cuando quieras desde Personalizar.")],
        [I18n.t("Colores y fondo"), "palette", I18n.t("Elige tus colores y tu fondo"), I18n.t("Los colores se adaptan solos a tu fondo.")],
        [I18n.t("Quantum Shell"), "dashboard", I18n.t("Elige tu Quantum Shell"), I18n.t("La forma de tu barra, tus paneles y tus animaciones.")],
        [I18n.t("Sonidos"), "music_note", I18n.t("Elige cómo suena Quantum"), I18n.t("Toca para escuchar cada uno.")],
        [I18n.t("Íconos"), "apps", I18n.t("Elige tus íconos"), I18n.t("Las carpetas toman el color de tu escritorio.")]
    ]
    function advance() {
        if (!panel) intro.start();
        else if (step < 5) step++;
        else finish();
    }
    function moveChoice(delta) {
        if (!panel) return;
        if (step === 3) { stepShell(delta); return; }
        if (step !== 0 && step !== 1) return;
        const choices = step === 0 ? Profiles.list : options;
        const i = choices.findIndex(p => p.id === (step === 0 ? profile : chosen));
        const id = choices[Math.max(0, Math.min(choices.length-1, i+delta))].id;
        if (step === 0) pickProfile(id);
        else pick(id);
    }
    onStepChanged: {
        reached = Math.max(reached, step);
        if (step !== 4) Sounds.stopPreview();
        if (step === 5) { Icons.refresh(); pickedIcons = Icons.current; }
        tongue.move(step);
    }

    Item {
        id: scene
        readonly property real u: win.height / 1080
        width: win.width / Math.max(.001,u); height: 1080
        scale: u; transformOrigin: Item.TopLeft
        opacity: win.progress
        enabled: win.open
        focus: win.open
        Keys.onLeftPressed: win.moveChoice(-1)
        Keys.onRightPressed: win.moveChoice(1)
        Keys.onReturnPressed: win.advance()
        Keys.onEnterPressed: win.advance()
        Keys.onSpacePressed: if (!win.panel) intro.start()
        Keys.onEscapePressed: win.finish()

        Rectangle { anchors.fill: parent; color: "#A9CCF7" }
        Loader {
            id: entryLight
            anchors.centerIn: parent
            active: win.panel && panelEntry < 1.2
            property real panelEntry: win.panel ? 1.2 : 0
            Behavior on panelEntry { enabled: win.panel; NumberAnimation { duration: 1200 } }
            sourceComponent: Shape {
                id: ripple
                width: 2000; height: 2000
                readonly property real t: entryLight.panelEntry
                readonly property real k: Math.min(1,(t+.1)/.9)
                ShapePath {
                    strokeWidth: -1
                    fillGradient: RadialGradient {
                        centerX: 1000; centerY: 1000; focalX: 1000; focalY: 1000; centerRadius: 1000
                        GradientStop { position: 0; color: Qt.rgba(1,1,1,.4*(1-Math.max(0,(ripple.t-.4)/.8))) }
                        GradientStop { position: 1; color: "transparent" }
                    }
                    PathAngleArc { centerX: 1000; centerY: 1000; radiusX: 1000; radiusY: 1000; sweepAngle: 360 }
                }
                ShapePath {
                    fillColor: "transparent"; strokeColor: Qt.rgba(1,1,1,.7*(1-ripple.k)); strokeWidth: 14-13*ripple.k
                    PathAngleArc { centerX: 1000; centerY: 1000; radiusX: 1200-1120*Math.pow(1-ripple.k,3); radiusY: radiusX; sweepAngle: 360 }
                }
            }
        }
        Rectangle {
            id: sheet
            x: win.panel ? 330 : scene.width+40
            width: Math.max(0,scene.width-330); height: parent.height
            topLeftRadius: 34; bottomLeftRadius: 34; color: "white"
            Rectangle { z: -1; x: -5; y: 3; width: parent.width; height: parent.height; radius: 34; color: "#1016213a" }
            Behavior on x { enabled: win.panel; SequentialAnimation { PauseAnimation { duration: 150 } NumberAnimation { duration: 700; easing.type: Easing.OutCubic } } }
        }
        Item {
            width: 330; height: parent.height
            opacity: win.panel ? 1 : 0
            Behavior on opacity { enabled: win.panel; SequentialAnimation { PauseAnimation { duration: 300 } NumberAnimation { duration: 500; easing.type: Easing.OutCubic } } }
            Image { x: 28; y: 70; width: 52; height: 52; source: Quickshell.shellDir + "/assets/quantum-mark.svg" }
            Text { x: 96; y: 86-height/2; text: I18n.t("Personaliza"); color: "#16213A"; font.family: win.headingFont; font.weight: Font.ExtraBold; font.pixelSize: 26 }
            Text { x: 96; y: 112-height/2; text: I18n.t("tu Quantum"); color: "#a616213a"; font.family: "Inter"; font.pixelSize: 17 }
            Rectangle { x: 28; y: 160; width: 274; height: 1.5; color: "#1f16213a" }
            Text { x: 40; y: 206-height/2; text: I18n.t("PASOS"); color: "#8c16213a"; font.family: "Inter"; font.bold: true; font.pixelSize: 13; font.letterSpacing: 1.4 }

            Shape {
                id: tongue
                property real fromTop: 254
                property real fromBottom: 304
                property int destination: 0
                property real time: 1
                function spring(t) { return t<=0 ? 0 : 1-Math.exp(-6.5*t)*Math.cos(10*t); }
                function move(i) {
                    const top = y0, bottom = y1;
                    motion.stop(); fromTop = top; fromBottom = bottom; destination = i; motion.restart();
                }
                readonly property real targetTop: 254+58*destination
                readonly property real lead: spring(Math.min(1,time/.5))
                readonly property real lag: spring(Math.min(1,Math.max(0,(time-.1)/.65)))
                readonly property bool down: targetTop>=fromTop
                readonly property real y0: fromTop+(targetTop-fromTop)*(down ? lag : lead)
                readonly property real y1: Math.max(y0+20,fromBottom+(targetTop+50-fromBottom)*(down ? lead : lag))
                readonly property real leftEdge: 14+Math.min(40,Math.max(0,y1-y0-50)*.14)
                NumberAnimation { id: motion; target: tongue; property: "time"; from: 0; to: 1; duration: 1000 }
                ShapePath {
                    fillColor: "white"; strokeWidth: -1
                    startX: 331; startY: tongue.y0-20
                    PathArc { x: 310; y: tongue.y0; radiusX: 20; radiusY: 20 }
                    PathLine { x: tongue.leftEdge+18; y: tongue.y0 }
                    PathQuad { controlX: tongue.leftEdge; controlY: tongue.y0; x: tongue.leftEdge; y: tongue.y0+18 }
                    PathLine { x: tongue.leftEdge; y: tongue.y1-18 }
                    PathQuad { controlX: tongue.leftEdge; controlY: tongue.y1; x: tongue.leftEdge+18; y: tongue.y1 }
                    PathLine { x: 310; y: tongue.y1 }
                    PathArc { x: 331; y: tongue.y1+20; radiusX: 20; radiusY: 20 }
                    PathLine { x: 331; y: tongue.y0-20 }
                }
            }
            Repeater {
                model: win.steps
                Item {
                    id: row
                    required property int index
                    required property var modelData
                    readonly property bool current: index === win.step
                    readonly property bool done: index < win.reached && !current
                    x: 0; y: 250+58*index; width: 330; height: 58
                    property real reveal: win.panel ? 1 : 0
                    Behavior on reveal {
                        enabled: win.panel
                        SequentialAnimation {
                            PauseAnimation { duration: 350+row.index*60 }
                            NumberAnimation { duration: 400; easing.type: Easing.OutCubic }
                        }
                    }
                    opacity: reveal
                    transform: Translate { x: -30*(1-row.reveal) }
                    Rectangle {
                        x: 37; y: 14; width: 30; height: 30; radius: 15
                        color: row.done || row.current ? "#3A6DB5" : "#2e16213a"
                        Icon { visible: row.done; anchors.centerIn: parent; text: "check"; size: 20; color: "white" }
                        Text { visible: !row.done; anchors.centerIn: parent; text: row.index+1; color: row.current ? "white" : "#16213A"; font.family: "Inter"; font.bold: true; font.pixelSize: 15 }
                    }
                    Icon { x: 80; anchors.verticalCenter: parent.verticalCenter; text: row.modelData[1]; size: 24; color: row.current ? "#3A6DB5" : "#b316213a" }
                    Text { x: 118; anchors.verticalCenter: parent.verticalCenter; text: row.modelData[0]; color: "#16213A"; font.family: "Inter"; font.weight: row.current ? Font.Bold : Font.DemiBold; font.pixelSize: 18 }
                    MouseArea { anchors.fill: parent; enabled: row.index<=win.reached; cursorShape: Qt.PointingHandCursor; onClicked: win.step = row.index }
                }
            }
            Text { x: 40; y: 984-height/2; text: I18n.t("Paso %1 de 6").arg(win.step+1); font.family: "Inter"; font.pixelSize: 15; font.weight: Font.DemiBold; color: "#b316213a" }
            Rectangle {
                x: 40; y: 1006; width: 250; height: 8; radius: 4; color: "#8cffffff"
                Rectangle { width: parent.width*(win.finishing ? 6 : win.step)/6; height: 8; radius: 4; color: "#3A6DB5"; Behavior on width { NumberAnimation { duration: 300 } } }
            }
        }

        Item {
            x: 330; width: scene.width-x; height: scene.height; clip: true
            visible: win.panel
            opacity: win.panel ? 1 : 0
            Behavior on opacity { enabled: win.panel; SequentialAnimation { PauseAnimation { duration: 600 } NumberAnimation { duration: 450; easing.type: Easing.OutCubic } } }
            Repeater {
                model: 6
                Loader {
                    id: pageLoader
                    required property int index
                    readonly property bool current: win.step===index && win.panel
                    property real offset: 40
                    anchors.fill: parent
                    transform: Translate { y: pageLoader.offset }
                    active: current || opacity>0
                    enabled: current && win.open
                    opacity: current ? 1 : 0
                    Behavior on opacity { NumberAnimation { duration: pageLoader.current ? 450 : 200; easing.type: Easing.OutCubic } }
                    onCurrentChanged: {
                        slide.stop(); slide.from = current ? 40 : offset; slide.to = current ? 0 : -30;
                        slide.duration = current ? 450 : 200; slide.start();
                    }
                    NumberAnimation { id: slide; target: pageLoader; property: "offset"; easing.type: Easing.OutCubic }
                    sourceComponent: WelcomePage { controller: win; section: pageLoader.index }
                }
            }
            Row {
                anchors.right: parent.right; anchors.rightMargin: 90; y: 958; spacing: 20
                WelcomeButton { label: win.step===0 ? I18n.t("Saltar") : I18n.t("Atrás"); onClicked: win.step===0 ? win.finish() : win.step-- }
                WelcomeButton { primary: true; arrow: true; label: win.step===5 ? I18n.t("Empezar a usar Quantum") : I18n.t("Continuar"); onClicked: win.advance() }
            }
        }
        WelcomeIntro {
            id: intro
            anchors.fill: parent; visible: !win.panel && win.progress>0
            headingFont: win.headingFont
            greeting: win.live || !win.firstName ? I18n.t("Hola.") : I18n.t("Hola, %1.").arg(win.firstName)
            onFilled: if (win.open) win.panel = true
        }
    }
}
