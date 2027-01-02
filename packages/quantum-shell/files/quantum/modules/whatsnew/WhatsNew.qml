import QtQuick
import QtQuick.Layouts
import QtQuick.Shapes
import Quickshell
import Quickshell.Io
import Quickshell.Wayland
import qs.services
import qs.components

// Novedades: después de cada actualización de Quantum que trae algo nuevo, al volver a iniciar sesión aparece
// una vez con lo nuevo. En una instalación nueva no sale (ya está la bienvenida).
// Para agregar novedades: una entrada nueva ARRIBA de `releases` con un id nuevo (y subir el pkgrel del shell).
// Se presenta como un regalo 3D (shaders/gift.frag): la caja cae, espera, y al abrirla (clic o Enter) la tapa sale
// volando, escapa luz dorada, llueve confeti y la tarjeta sube desde adentro. Sin aceleración gráfica: solo la tarjeta.
// Para probar: qs -c quantum ipc call whatsnew open   (y whatsnew unwrap para abrir el regalo)
PanelWindow {
    id: win

    property bool open: false
    property real progress: 0
    readonly property string version: "3.0"
    readonly property string codename: "Quásar"

    // las novedades de cada actualización, la más nueva primero (en cada una, la primera es la más importante).
    // `a`: qué abre el botón «Probar» (opcional)
    readonly property var releases: [
        { id: "3.0", title: I18n.t("Shade, Beer, Actualizaciones y un fondo que absorbe la luz"), items: [
            { i: "auto_awesome", t: I18n.t("Shade, la IA de Quantum"), d: I18n.t("Reemplaza a Quarki. Corre en tu PC, sin internet. Ábrela con Super + H."), a: "shade" },
            { i: "sports_bar", t: I18n.t("Beer, nuestro Wine"), d: I18n.t("Abre programas de Windows (.exe) con doble clic, sin configurar nada.") },
            { i: "system_update_alt", t: I18n.t("Actualizaciones"), d: I18n.t("Una ventana nueva para actualizar: ves qué llega y en qué etapa va."), a: "actualizaciones" },
            { i: "sports_esports", t: I18n.t("Fotón renovado"), d: I18n.t("Tu biblioteca de juegos, con un diseño nuevo y más rápida."), a: "foton" },
            { i: "storefront", t: I18n.t("Quantum Store renovada"), d: I18n.t("Encuentra apps por lo que quieres hacer, no solo por su nombre."), a: "store" },
            { i: "wallpaper", t: I18n.t("Fondo Quásar"), d: I18n.t("Un agujero negro rojo que curva la luz a su alrededor."), a: "wallpaper" }
        ] },
        { id: "2.8", title: I18n.t("Un regalo de Navidad: nieve, Wi-Fi sin enredos y un escritorio más estable"), items: [
            { i: "ac_unit", t: I18n.t("Modo Navidad"), d: I18n.t("Nieve suave sobre tu fondo hasta el 6 de enero, detrás de tus ventanas y nunca encima de tus juegos."), a: "snow" },
            { i: "wifi_password", t: I18n.t("Wi-Fi sin enredos"), d: I18n.t("Si cambiaste la contraseña de tu red, Quantum te la vuelve a pedir. Con clic derecho en una red guardada la cambias.") },
            { i: "fullscreen", t: I18n.t("Pantalla completa que se queda"), d: I18n.t("Los videos y F11 ya no se salen solos, y el aviso de reinicio espera a que termines de jugar.") },
            { i: "notifications", t: I18n.t("Campana de notificaciones"), d: I18n.t("Ahora abre tus notificaciones en todas las barras.") },
            { i: "redeem", t: I18n.t("Novedades de regalo"), d: I18n.t("Cada actualización llega envuelta. Esta también.") },
            { i: "verified", t: I18n.t("Más estable"), d: I18n.t("El escritorio ya no parpadea al cambiar ajustes seguidos. Cryogenic se retiró y se quita solo al actualizar.") }
        ] },
        { id: "2.7", title: I18n.t("Más estable, más liviano y tres ayudas nuevas"), items: [
            { i: "monitor", t: I18n.t("Pantallas más confiables"), d: I18n.t("Tus monitores recuerdan su resolución y frecuencia, y el segundo monitor se extiende a la derecha.") },
            { i: "print", t: I18n.t("Impresoras"), d: I18n.t("Agrega tu impresora, elige la principal e imprime una prueba."), a: "printers" },
            { i: "mood", t: I18n.t("Panel de emojis"), d: I18n.t("Presiona Super + . en cualquier app para buscar y escribir emojis."), a: "emoji" },
            { i: "dark_mode", t: I18n.t("Centro Quantum oscuro"), d: I18n.t("El Centro sigue el modo claro u oscuro de tu escritorio.") },
            { i: "sports_esports", t: I18n.t("Juegos a pantalla completa"), d: I18n.t("La barra y el dock se esconden en los juegos y videos a pantalla completa, también sin bordes.") },
            { i: "battery_saver", t: I18n.t("Gasta menos"), d: I18n.t("Fondo fijo de fábrica, fondos animados que se pausan con batería y Quarki que usa menos procesador.") }
        ] },
        { id: "2.0.3", title: I18n.t("Tu celular, tu PC y los estilos de la comunidad"), items: [
            { i: "smartphone", t: I18n.t("Quantum Link"), d: I18n.t("Conecta tu celular: sus notificaciones en el PC, archivos de ida y vuelta, copiar y pegar entre los dos y hacerlo sonar."), a: "link" },
            { i: "palette", t: I18n.t("Galería de estilos"), d: I18n.t("Estilos creados por la comunidad: aplícalos con un clic o comparte el tuyo. En Personalizar → Estilos."), a: "gallery" },
            { i: "health_and_safety", t: I18n.t("Quantum Salud"), d: I18n.t("Revisa tu PC y arregla los problemas más comunes sin comandos. También te dice qué ocupa espacio."), a: "salud" },
            { i: "drag_pan", t: I18n.t("Arrastrar y soltar"), d: I18n.t("Lleva archivos de Archivos al escritorio y del escritorio a cualquier app, a una carpeta o a la Papelera.") },
            { i: "speed", t: I18n.t("Escritorio más liviano"), d: I18n.t("Nimbus, Caelestial y Serpantium gastan hasta 8 veces menos procesador cuando no haces nada.") },
            { i: "terminal", t: I18n.t("Íconos de los .exe"), d: I18n.t("Los programas de Windows muestran su propio ícono en Archivos y en el escritorio.") }
        ] },
        { id: "2.0", title: I18n.t("Esto es lo nuevo. Ya está todo listo para usar."), items: [
            { i: "android", t: I18n.t("Andrómeda"), d: I18n.t("Tus apps y juegos de Android en el PC: desde Explorar, con Aurora Store o con doble clic en un .apk.") },
            { i: "widgets", t: I18n.t("Widgets en el escritorio"), d: I18n.t("Reloj, clima, notas y uso del PC sobre tu fondo. Agrégalos con clic derecho en el escritorio.") },
            { i: "sports_esports", t: I18n.t("Controles en Fotón"), d: I18n.t("Prueba los botones y la vibración de tu control y mira cuánta batería le queda.") },
            { i: "self_improvement", t: I18n.t("Modos"), d: I18n.t("Relajación, Concentración, Noche o los tuyos: cambian varias cosas a la vez, como en el celular.") },
            { i: "security", t: I18n.t("Antivirus"), d: I18n.t("Analiza tus descargas y documentos desde Centro Quantum → Sistema.") },
            { i: "translate", t: I18n.t("Português (Brasil)"), d: I18n.t("Quantum ahora también habla portugués.") },
            { i: "lock_clock", t: I18n.t("Bloqueo automático"), d: I18n.t("Elige a los cuántos minutos se bloquea el PC y se apaga la pantalla.") },
            { i: "keyboard", t: I18n.t("Luz del teclado"), d: I18n.t("Enciéndela o cambia su brillo desde el panel rápido.") }
        ] }
    ]
    property int shown: 0                         // cuál se muestra (0 = la más nueva)
    readonly property var release: releases[shown] ?? releases[0]
    readonly property var items: release.items
    function act(a: string): void {
        done();
        if (a === "link") Quickshell.execDetached(["quantum-link"]);
        else if (a === "gallery") Shell.personalizePage("styles");
        else if (a === "salud") Quickshell.execDetached(["quantum-salud"]);
        else if (a === "printers") Shell.personalizePage("printers");
        else if (a === "emoji") Shell.toggleEmojis();
        else if (a === "snow") Shell.personalizePage("desktop");
        else if (a === "shade") Quickshell.execDetached(["quantum-shade"]);
        else if (a === "foton") Quickshell.execDetached(["foton"]);
        else if (a === "store") Quickshell.execDetached(["quantum-store"]);
        else if (a === "actualizaciones") Quickshell.execDetached(["quantum-actualizaciones"]);
        else if (a === "wallpaper") Shell.personalizePage("colors");
    }

    visible: open || progress > 0.001
    screen: Wm.screen
    WlrLayershell.layer: WlrLayer.Overlay
    WlrLayershell.namespace: "quantum-whatsnew"
    WlrLayershell.keyboardFocus: open ? WlrKeyboardFocus.Exclusive : WlrKeyboardFocus.None
    exclusionMode: ExclusionMode.Ignore
    anchors { top: true; bottom: true; left: true; right: true }
    color: "transparent"

    onOpenChanged: {
        anim.to = open ? 1 : 0;
        anim.duration = open ? 650 : 240;
        anim.easing.type = open ? Easing.OutCubic : Easing.InCubic;
        anim.restart();
    }
    NumberAnimation { id: anim; target: win; property: "progress" }

    // ------------------------------------------------------------ utilidades de animación
    function sub(x: real, a: real, b: real): real { return Math.max(0, Math.min(1, (x - a) / (b - a))); }
    function outCubic(t: real): real { return 1 - Math.pow(1 - t, 3); }
    function inOutCubic(t: real): real { return t < 0.5 ? 4 * t * t * t : 1 - Math.pow(-2 * t + 2, 3) / 2; }
    function outBack(t: real): real { const c = 1.5; return 1 + (c + 1) * Math.pow(t - 1, 3) + c * Math.pow(t - 1, 2); }

    // ------------------------------------------------------------ el regalo
    // giftIn: la caja cae (lineal, la física se calcula abajo) · openP: la apertura · clock: segundos (cámara, saltitos)
    // sin gráfica real (VM, PC sin driver: quantum-session pone QUANTUM_SOFTWARE_GL) el 3D lo dibujaría el procesador
    readonly property bool gpu: giftView.GraphicsInfo.api !== GraphicsInfo.Software && !Quickshell.env("QUANTUM_SOFTWARE_GL")
    property bool gift: false
    property real giftIn: 0
    property real openP: 0
    property real clock: 0
    property real hover: 0
    readonly property real reveal: gift ? sub(openP, 0.6, 1) : progress
    NumberAnimation { id: dropAnim; target: win; property: "giftIn"; from: 0; to: 1; duration: 1500 }
    NumberAnimation { id: openAnim; target: win; property: "openP"; from: 0; to: 1; duration: 3400 }
    NumberAnimation on clock { from: 0; to: 100000; duration: 100000000; loops: Animation.Infinite; running: win.gift && win.visible }
    Behavior on hover { NumberAnimation { duration: 380; easing.type: Easing.OutCubic } }
    onGiftInChanged: if (giftIn >= 0.45 && !landed) { landed = true; Sounds.play("nimbus-drop"); }
    property bool landed: false
    function unwrap(): void {
        if (!gift || openP > 0 || giftIn < 0.8) return;
        Sounds.play("nimbus-pop"); Sounds.play("whoosh");
        openAnim.restart();
    }

    // estado de la caja en cada instante
    readonly property var box: {
        const u = giftIn, o = openP, t = clock;
        let posY = 0, sqX = 1, sqY = 1, tilt = 0, lidY = 0, lidX = 0, lidRX = 0, lidRZ = 0, glow = 0, rays = 0, boxA = 1;
        // cae con gravedad, se aplasta al tocar el suelo, da un saltito y se asienta
        if (u < 0.45) { const f = u / 0.45; posY = 3.4 * (1 - f * f); sqY = 1 + 0.12 * f; sqX = 1 - 0.05 * f; }
        else if (u < 0.62) { const s = Math.sin(Math.PI * sub(u, 0.45, 0.62)); sqY = 1 - 0.17 * s; sqX = 1 + 0.09 * s; }
        else if (u < 0.85) { const k = sub(u, 0.62, 0.85); posY = 0.62 * k * (1 - k); sqY = 1 + 0.04 * Math.sin(Math.PI * k); sqX = 1 - 0.02 * Math.sin(Math.PI * k); }
        else { const s = Math.sin(Math.PI * sub(u, 0.85, 1)); sqY = 1 - 0.05 * s; sqX = 1 + 0.025 * s; }
        lidY = 0.07 * Math.sin(Math.PI * sub(u, 0.46, 0.7));          // la tapa salta con el golpe
        if (u >= 1 && o === 0) {
            // cada 3,4 s se sacude y la tapa traquetea, como si algo adentro quisiera salir
            const ph = ((t + 1.2) % 3.4) / 3.4, k = sub(ph, 0, 0.2);
            if (k > 0 && k < 1) {
                tilt = 0.085 * Math.sin(k * Math.PI * 4) * (1 - k);
                lidY += 0.04 * Math.abs(Math.sin(k * Math.PI * 5)) * (1 - k);
            }
            lidY += 0.075 * hover; glow = 0.4 * hover;                   // con el mouse encima se asoma la luz
        }
        if (o > 0) {
            // se agacha, se estira y suelta la tapa
            const a = sub(o, 0, 0.07), r = sub(o, 0.07, 0.12), b = sub(o, 0.12, 0.24);
            sqY = 1 - 0.1 * a + 0.17 * Math.sin(Math.PI / 2 * r) - 0.07 * outCubic(b);
            sqX = 1 + 0.06 * a - 0.09 * Math.sin(Math.PI / 2 * r) + 0.03 * outCubic(b);
            const kl = sub(o, 0.07, 0.55);
            lidY = 6.2 * (1 - Math.pow(1 - kl, 2.2));
            lidRX = -3.4 * kl; lidRZ = 1.2 * kl; lidX = 0.9 * kl;
            glow = sub(o, 0.07, 0.18) * (1 - sub(o, 0.55, 0.8));
            rays = outCubic(sub(o, 0.08, 0.22)) * (1 - sub(o, 0.5, 0.85));
            const ks = sub(o, 0.4, 0.72);
            posY = -2.6 * ks * ks;
            boxA = 1 - sub(o, 0.56, 0.72);
        }
        return { posY, sqX, sqY, tilt, lidY, lidX, lidRX, lidRZ, glow, rays, boxA };
    }
    readonly property real yaw: 0.62 + 0.16 * Math.sin(clock * 0.45)

    // dónde cae en pantalla un punto 3D (la misma cámara del shader)
    function project(x: real, y: real, z: real): point {
        const ta = [0, 0.55, 0], R = 6.2, el = 0.33;
        const ro = [ta[0] + Math.sin(yaw) * R * Math.cos(el), ta[1] + R * Math.sin(el), ta[2] + Math.cos(yaw) * R * Math.cos(el)];
        let ww = [ta[0] - ro[0], ta[1] - ro[1], ta[2] - ro[2]]; const lw = Math.hypot(ww[0], ww[1], ww[2]); ww = ww.map(v => v / lw);
        let uu = [-ww[2], 0, ww[0]]; const lu = Math.hypot(uu[0], uu[2]); uu = uu.map(v => v / lu);
        const vv = [uu[1] * ww[2] - uu[2] * ww[1], uu[2] * ww[0] - uu[0] * ww[2], uu[0] * ww[1] - uu[1] * ww[0]];
        const d = [x - ro[0], y - ro[1], z - ro[2]];
        const zc = d[0] * ww[0] + d[1] * ww[1] + d[2] * ww[2];
        const px = (d[0] * uu[0] + d[1] * uu[1] + d[2] * uu[2]) / zc * 2.9, py = (d[0] * vv[0] + d[1] * vv[1] + d[2] * vv[2]) / zc * 2.9;
        return Qt.point(giftView.x + giftView.width / 2 + px / 2 * giftView.height, giftView.y + giftView.height / 2 - py / 2 * giftView.height);
    }
    readonly property point mouth: project(0, 0.78 * box.sqY + Math.min(box.posY, 0), 0)

    function stage(i: int): real { return Math.max(0, Math.min(1, (reveal - 0.05 - i * 0.06) / 0.45)); }

    function show(): void {
        shown = 0; openAnim.stop(); openP = 0; giftIn = 0; hover = 0; landed = false;
        gift = gpu; open = true;
        if (gift) dropAnim.restart();
    }
    function done(): void { Settings.setUi("lastVersion", releases[0].id); open = false; }
    onVisibleChanged: if (!visible && !open && Shell.whatsNewRequested) Shell.whatsNewRequested = false

    // ¿hay novedades sin ver? (lastVersion = la última que se vio; «fresh» = recién instalado, sin novedades)
    Component.onCompleted: {
        Shell.whatsNew = win;
        if (Shell.whatsNewRequested) { show(); return; }
        const last = Settings.ui.lastVersion ?? "";
        if (last === releases[0].id) return;
        if (last === "fresh") { Settings.setUi("lastVersion", releases[0].id); return; }
        openTimer.start();
    }
    Timer { id: openTimer; interval: 2500; onTriggered: win.show() }

    Component.onDestruction: if (Shell.whatsNew === win) Shell.whatsNew = null

    // ---------------------------------------------------------------- fondo
    Rectangle {
        anchors.fill: parent
        color: Qt.rgba(0.015, 0.012, 0.02, win.gift ? 0.84 - 0.2 * win.sub(win.openP, 0.6, 1) : 0.62)
        opacity: win.progress
    }
    // viñeta: las orillas más oscuras, como un escenario
    Shape {
        anchors.fill: parent
        visible: win.gift
        opacity: win.progress * (1 - win.sub(win.openP, 0.6, 1))
        ShapePath {
            strokeColor: "transparent"
            fillGradient: RadialGradient {
                centerX: win.width / 2; centerY: win.height / 2; centerRadius: win.width * 0.62
                focalX: centerX; focalY: centerY
                GradientStop { position: 0.35; color: "transparent" }
                GradientStop { position: 1; color: Qt.rgba(0, 0, 0, 0.6) }
            }
            PathRectangle { x: 0; y: 0; width: win.width; height: win.height }
        }
    }
    MouseArea { anchors.fill: parent; enabled: win.open }

    Item {
        anchors.fill: parent
        focus: win.open
        Keys.onEscapePressed: win.done()
        Keys.onReturnPressed: win.gift && win.openP === 0 ? win.unwrap() : win.done()
        Keys.onSpacePressed: if (win.gift && win.openP === 0) win.unwrap()
    }

    // ---------------------------------------------------------------- textos del regalo
    Column {
        z: 3
        visible: win.gift
        anchors.horizontalCenter: parent.horizontalCenter
        y: win.height / 2 - 360
        spacing: 10
        opacity: win.progress * win.sub(win.giftIn, 0.55, 0.9) * (1 - win.sub(win.openP, 0, 0.1))
        transform: Translate { y: 14 * (1 - win.outCubic(win.sub(win.giftIn, 0.55, 0.95))) }
        Txt {
            anchors.horizontalCenter: parent.horizontalCenter
            text: I18n.t("TIENES UN REGALO")
            color: Qt.rgba(1, 1, 1, 0.62); font.pixelSize: 14; font.weight: Font.DemiBold; font.letterSpacing: 5
        }
        Txt {
            anchors.horizontalCenter: parent.horizontalCenter
            text: "Quantum " + win.version
            color: "white"; font.pixelSize: 64; font.weight: Font.Black; font.letterSpacing: -1.5
        }
    }
    Rectangle {
        z: 3
        visible: win.gift
        anchors.horizontalCenter: parent.horizontalCenter
        y: win.height / 2 + 235
        width: hintRow.implicitWidth + 36; height: 40; radius: 20
        color: Qt.rgba(1, 1, 1, 0.07)
        border.width: 1; border.color: Qt.rgba(1, 1, 1, 0.12)
        opacity: win.progress * win.sub(win.giftIn, 0.85, 1) * (1 - win.sub(win.openP, 0, 0.08))
        Row {
            id: hintRow
            anchors.centerIn: parent
            spacing: 10
            Icon { anchors.verticalCenter: parent.verticalCenter; text: "touch_app"; size: 20; color: Qt.rgba(1, 1, 1, 0.8) }
            Txt { anchors.verticalCenter: parent.verticalCenter; text: I18n.t("Haz clic en el regalo para abrirlo"); color: Qt.rgba(1, 1, 1, 0.8); font.weight: Font.DemiBold }
        }
    }

    // ---------------------------------------------------------------- tarjeta
    // con el regalo, sube desde adentro de la caja (la caja se dibuja encima, así la tapa mientras está adentro)
    Rectangle {
        id: card
        z: 1
        readonly property real k1: win.outCubic(win.sub(win.openP, 0.16, 0.5))     // sube
        readonly property real k2: win.sub(win.openP, 0.45, 0.85)                  // crece hasta su lugar
        readonly property real gs: win.gift ? (0.13 + 0.25 * k1) + (1 - 0.13 - 0.25 * k1) * win.outBack(k2) : 1
        readonly property point from: Qt.point(win.mouth.x, win.mouth.y + 40 - 260 * k1)
        x: (win.gift ? from.x + (win.width / 2 - from.x) * win.inOutCubic(k2) : win.width / 2) - width / 2
        y: (win.gift ? from.y + (win.height / 2 - from.y) * win.inOutCubic(k2) : win.height / 2) - height / 2
        width: Math.min(parent.width - 80, 1040)
        height: Math.min(parent.height - 80, body.implicitHeight + 88)
        radius: 34
        color: win.gift ? Qt.rgba(Theme.panelBase.r, Theme.panelBase.g, Theme.panelBase.b, 0.97) : Theme.panelBase
        border.width: 1
        border.color: Theme.alpha(Theme.fg, 0.08)
        visible: !win.gift || win.openP > 0.16
        opacity: win.gift ? win.progress : win.stage(0)
        scale: win.gift ? gs : 0.94 + 0.06 * win.stage(0)
        transform: Translate { y: win.gift ? 0 : (1 - win.stage(0)) * 30 }

        ColumnLayout {
            id: body
            anchors.fill: parent
            anchors.margins: 44
            spacing: 26

            // cabecera
            RowLayout {
                Layout.fillWidth: true
                spacing: 22
                opacity: win.gift ? 1 : win.stage(1)
                Image {
                    source: Qt.resolvedUrl("../../assets/pulsar.svg")
                    sourceSize: Qt.size(160, 160)
                    Layout.preferredWidth: 80; Layout.preferredHeight: 80
                    visible: status === Image.Ready
                }
                ColumnLayout {
                    Layout.fillWidth: true
                    spacing: 2
                    Txt { text: I18n.t("Novedades"); color: Theme.fgMuted; font.pixelSize: Theme.textNormal; font.weight: Font.DemiBold; font.letterSpacing: 2 }
                    Txt { text: "Quantum " + win.version + "  «" + win.codename + "»"; font.pixelSize: 40; font.weight: Font.Black }
                    Txt { Layout.fillWidth: true; text: win.release.title; color: Theme.fgMuted; font.pixelSize: Theme.textNormal + 1; wrapMode: Text.Wrap }
                }
            }

            // lo nuevo
            GridLayout {
                Layout.fillWidth: true
                columns: card.width > 860 ? 2 : 1
                columnSpacing: 16; rowSpacing: 16
                Repeater {
                    model: win.items
                    Rectangle {
                        id: it
                        required property var modelData
                        required property int index
                        Layout.fillWidth: true
                        implicitHeight: 86
                        radius: 22
                        color: Theme.surfaceHigh
                        opacity: win.stage(1 + index * 0.6)
                        transform: Translate { y: (1 - win.outCubic(win.stage(1 + it.index * 0.6))) * 18 }
                        RowLayout {
                            anchors.fill: parent; anchors.margins: 16
                            spacing: 16
                            Rectangle {
                                implicitWidth: 52; implicitHeight: 52; radius: 16
                                color: it.index === 0 ? Theme.primary : Theme.alpha(Theme.primary, 0.14)
                                Icon { anchors.centerIn: parent; text: it.modelData.i; size: 26; fill: 1; color: it.index === 0 ? Theme.primaryFg : Theme.primary }
                            }
                            ColumnLayout {
                                Layout.fillWidth: true
                                spacing: 3
                                Txt { Layout.fillWidth: true; text: it.modelData.t; font.weight: Font.Bold; font.pixelSize: Theme.textNormal + 2 }
                                Txt { Layout.fillWidth: true; text: it.modelData.d; color: Theme.fgMuted; font.pixelSize: Theme.textSmall + 1; wrapMode: Text.Wrap; maximumLineCount: 2; elide: Text.ElideRight }
                            }
                            PillButton { visible: !!it.modelData.a; text: I18n.t("Probar"); onClicked: win.act(it.modelData.a) }
                        }
                    }
                }
            }

            RowLayout {
                Layout.fillWidth: true
                opacity: win.stage(4)
                Txt { Layout.fillWidth: true; text: I18n.t("Lo encuentras todo en el menú Inicio y en Personalizar."); color: Theme.fgMuted }
                // las novedades anteriores
                PillButton { visible: win.shown + 1 < win.releases.length; icon: "history"; text: I18n.t("Anteriores"); onClicked: win.shown++ }
                PillButton { visible: win.shown > 0; icon: "arrow_back"; text: I18n.t("Más nuevas"); onClicked: win.shown-- }
                PillButton { primary: true; icon: "arrow_forward"; text: I18n.t("Empezar"); onClicked: win.done() }
            }
        }
    }

    // ---------------------------------------------------------------- la caja 3D
    Item {
        id: giftView
        z: 2
        anchors.fill: parent
        visible: win.gift && win.openP < 0.73
        opacity: win.progress
        // se dibuja al doble y se achica: bordes suaves
        layer.enabled: visible
        layer.textureSize: Qt.size(width * 1.4, height * 1.4)
        layer.smooth: true
        ShaderEffect {
            anchors.fill: parent
            fragmentShader: Qt.resolvedUrl("../../shaders/gift.frag.qsb")
            property real aspect: width / Math.max(1, height)
            property real yaw: win.yaw
            property real posY: win.box.posY
            property real sqX: win.box.sqX
            property real sqY: win.box.sqY
            property real tilt: win.box.tilt
            property real lidY: win.box.lidY
            property real lidX: win.box.lidX
            property real lidRX: win.box.lidRX
            property real lidRZ: win.box.lidRZ
            property real glow: win.box.glow
            property real rays: win.box.rays
            property real boxA: win.box.boxA
        }
    }
    // zona del clic y del mouse encima (la caja en pantalla)
    MouseArea {
        z: 4
        visible: win.gift && win.openP === 0 && win.giftIn > 0.8
        width: 300; height: 300
        x: win.width / 2 - width / 2; y: win.height / 2 - 170
        hoverEnabled: true
        cursorShape: Qt.PointingHandCursor
        onContainsMouseChanged: win.hover = containsMouse ? 1 : 0
        onClicked: win.unwrap()
    }

    // ---------------------------------------------------------------- confeti y destellos
    Item {
        id: fx
        z: 5
        anchors.fill: parent
        visible: win.gift && win.openP > 0.09 && win.openP < 1
        opacity: win.progress
        // el confeti sale de la boca de la caja en el momento en que se abre
        readonly property point origin: Qt.point(win.width / 2, win.mouth.y + 10)

        Repeater {
            model: 110
            Item {
                id: cf
                required property int index
                function rnd(k: real): real { const v = Math.sin((index + 1) * 12.9898 + k * 78.233) * 43758.5453; return v - Math.floor(v); }
                readonly property real tau: (win.openP - 0.1 - rnd(1) * 0.05) * 3.4      // segundos desde que salió
                readonly property real ang: (-90 + (rnd(2) - 0.5) * 84) * Math.PI / 180
                readonly property real v0: 900 + rnd(3) * 1100
                readonly property real kd: 2.4 + rnd(4) * 1.2                           // roce del aire
                readonly property real vt: 120 + rnd(5) * 140                            // cae despacio, como papel
                readonly property real ex: 1 - Math.exp(-kd * Math.max(tau, 0))
                visible: tau > 0
                x: fx.origin.x + Math.cos(ang) * v0 / kd * ex + Math.sin(tau * (3 + rnd(6) * 4) + rnd(7) * 6) * (14 + rnd(8) * 26) * Math.min(1, tau)
                y: fx.origin.y + Math.sin(ang) * v0 / kd * ex + vt * (Math.max(tau, 0) - ex / kd)
                opacity: 1 - win.sub(tau, 2.2, 2.9)
                Rectangle {
                    readonly property bool square: cf.rnd(9) < 0.25
                    anchors.centerIn: parent
                    width: square ? 8 : 6 + cf.rnd(10) * 4; height: square ? 8 : 12 + cf.rnd(11) * 6
                    radius: 1.5
                    antialiasing: true
                    color: ["#D7263D", "#1FA463", "#F4C542", "#FFFFFF", "#D7263D", "#1FA463", "#E9B949"][Math.floor(cf.rnd(12) * 7)]
                    // da vueltas en 3D: al girar muestra el canto y se oscurece un poco
                    transform: Rotation {
                        origin.x: 4; origin.y: 6
                        axis { x: cf.rnd(13) - 0.5; y: cf.rnd(14) - 0.5; z: cf.rnd(15) * 0.6 }
                        angle: (300 + cf.rnd(16) * 700) * Math.max(cf.tau, 0) + cf.rnd(17) * 360
                    }
                }
            }
        }
        // destellos dorados que suben con la luz
        Repeater {
            model: 26
            QuantumStar {
                id: sp
                required property int index
                function rnd(k: real): real { const v = Math.sin((index + 7) * 91.345 + k * 47.853) * 24634.6345; return v - Math.floor(v); }
                readonly property real t: win.sub(win.openP, 0.1 + rnd(1) * 0.25, 0.45 + rnd(2) * 0.35)
                radius: 3 + rnd(3) * 7
                fullness: 0.06
                fill: rnd(4) < 0.6 ? "#FFE7A8" : "white"
                visible: t > 0 && t < 1
                x: fx.origin.x - radius + (rnd(5) - 0.5) * 300 * (0.3 + t)
                y: fx.origin.y - radius - 40 - t * (220 + rnd(6) * 380)
                scale: Math.sin(Math.PI * t) * (0.6 + 0.6 * Math.abs(Math.sin(t * 18 + rnd(7) * 6)))
                rotation: 45 * t
            }
        }
    }
}
