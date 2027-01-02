pragma Singleton

import QtQuick
import Quickshell
import Quickshell.Io

// Estado de la interfaz (qué panel está abierto). Los atajos de teclado los
// define Wayfire (plugin command) y llaman a: qs -c quantum ipc call shell <función>
Singleton {
    id: root

    // el inicio de sesión terminó (se fue la cortina): antes no se muestran avisos como el de volumen

    property bool sessionReady: false

    property bool launcherOpen: false
    property bool clipboardMode: false
    property bool emojiOpen: false
    property bool controlCenterOpen: false
    property bool sessionOpen: false
    property bool dashboardOpen: false
    // abierto al pasar el mouse por el borde de arriba: se cierra solo al salir
    property bool dashboardHover: false
    property bool dashboardZoneHovered: false
    property bool wallpapersOpen: false
    property bool personalizeOpen: false
    property bool aiOpen: false
    // «Editar escritorio» (clic derecho): tocar cada parte para cambiarla por la de otro estilo y mover las cosas
    property bool editMode: false
    function editDesktop(): void { closeAll(); editMode = true; }
    property bool gameMode: false
    // Paneles grandes cargados bajo demanda (ver shell.qml): true mientras están
    // abiertos y unos ms después para terminar su animación de cierre.
    property bool launcherLoaded: false
    property bool controlCenterLoaded: false
    property bool dashboardLoaded: false
    property bool wallpapersLoaded: false
    property bool sessionLoaded: false
    // El centro de control mostrando la lista de redes Wi-Fi
    property bool wifiPage: false
    signal lockRequested
    signal snapRequested                    // diseños de ventanas (modules/snap)
    // La bienvenida solo se carga si falta completarla o si alguien la pide (ahorra memoria)
    property bool welcomeRequested: false
    property var welcome: null              // la bienvenida cargada (para el IPC de shell.qml)
    property bool whatsNewRequested: false
    property var whatsNew: null             // la ventana de Novedades (después de actualizar y reiniciar)
    // colores de la carátula de lo que suena (los pone la isla); vacío = los de Quantum
    property var musicColors: []
    function tint(i: int, fallback: color): color { return musicColors.length ? musicColors[i % musicColors.length] : fallback; }
    property bool locked: false             // lo marca Lock.qml (pausa el fondo animado)
    // modo en vivo (ISO sin instalar): «liveuser» no tiene contraseña, la pantalla de bloqueo se abre con Enter
    property bool live: false
    Process { running: true; command: ["test", "-d", "/run/archiso"]; onExited: code => root.live = code === 0 }

    function closeAll(): void {
        launcherOpen = false;
        emojiOpen = false;
        controlCenterOpen = false;
        sessionOpen = false;
        dashboardOpen = false;
        wallpapersOpen = false;
        aiOpen = false;
        wifiPage = false;
        Serp.panel = "";
    }

    function toggleLauncher(clipboard: bool): void {
        // Aurora: Inicio es Spotlight (y el portapapeles, el suyo)
        if (Parts.launcher === "aurora" && Aurora.on) { closeAll(); Aurora.call("spotlight", clipboard ? "clipboard" : "toggle"); return; }
        const opening = !launcherOpen || clipboardMode !== clipboard;
        closeAll();
        clipboardMode = clipboard;
        launcherOpen = opening;
    }

    function toggleEmojis(): void {
        const opening = !emojiOpen && !locked && Settings.loaded && Wm.screen !== null;
        closeAll();
        emojiOpen = opening;
    }

    function sendEmoji(emoji: string, previousWindow: var): void {
        emojiDelivery.emoji = emoji;
        emojiDelivery.previousWindow = previousWindow;
        emojiDelivery.restart();
    }

    // Deja que Wayfire devuelva el foco al retirar la superficie de la capa overlay.
    Timer {
        id: emojiDelivery
        interval: 120
        property string emoji: ""
        property var previousWindow: null
        onTriggered: {
            const canType = !root.locked && !root.emojiOpen
                && previousWindow && previousWindow === Wm.active;
            Quickshell.execDetached(["sh", "-c",
                'wl-copy -- "$1" || exit; '
                + 'if [ "$2" = type ] && command -v wtype >/dev/null && wtype -- "$1"; then exit; fi; '
                + 'exec notify-send -a "Quantum Shell" -t 2500 "Emoji copiado, pégalo con Ctrl + V"',
                "quantum-emojis", emoji, canType ? "type" : "copy"]);
            emoji = "";
            previousWindow = null;
        }
    }

    function toggleControlCenter(): void {
        if (Parts.cc === "aurora" && Aurora.on) { closeAll(); Aurora.call("controlcenter", "toggle"); return; }
        if (Serp.on) { const p = Serp.panel; closeAll(); Serp.panel = p; Serp.toggle("control"); return; }
        const opening = !controlCenterOpen;
        closeAll();
        controlCenterOpen = opening;
    }

    // Campana de notificaciones: abre donde están las notificaciones. Con el centro de control de Aurora
    // mezclado con otra barra, las notificaciones las recibe Quantum: abrir el de Aurora las mostraba vacías.
    function toggleNotifications(): void {
        if (!Notifs.active && Aurora.on) { closeAll(); Aurora.call("notifications", "open"); return; }
        if (Serp.on) { const p = Serp.panel; closeAll(); Serp.panel = p; Serp.toggle("control"); return; }
        const opening = !controlCenterOpen;
        closeAll();
        controlCenterOpen = opening;
    }

    // Abre el centro de control en la página de redes Wi-Fi.
    function openWifi(): void {
        closeAll();
        wifiPage = true;
        controlCenterOpen = true;
    }

    function toggleDashboard(): void {
        if (Serp.on) { const p = Serp.panel; closeAll(); Serp.panel = p; Serp.toggle("clock"); return; }
        const opening = !dashboardOpen;
        closeAll();
        dashboardHover = false;
        dashboardOpen = opening;
    }

    function hoverDashboard(): void {
        if (dashboardOpen || launcherOpen || emojiOpen || controlCenterOpen || sessionOpen || wallpapersOpen || aiOpen)
            return;
        dashboardHover = true;
        dashboardOpen = true;
    }

    function toggleWallpapers(): void {
        const opening = !wallpapersOpen;
        closeAll();
        wallpapersOpen = opening;
    }

    function toggleSession(): void {
        const opening = !sessionOpen;
        closeAll();
        sessionOpen = opening;
    }

    function lock(): void {
        closeAll();
        lockRequested();
    }

    // Shade, la IA de Quantum: es una app (quantum-shade). Si ya está abierta, se trae al frente.
    function toggleAi(): void {
        closeAll();
        Quickshell.execDetached(["quantum-shade"]);
    }

    // Personalizar es una ventana normal: abrirla no cierra ni la cierran los paneles.
    function personalize(): void {
        closeAll();
        personalizeOpen = !personalizeOpen;
    }

    // Abre Personalizar directo en una página (ej. «display» desde la luz nocturna)
    function personalizePage(page: string): void {
        closeAll();
        personalizeStart = page;                 // la ventana la abre en esa página (al abrirse o al instante si ya está)
        personalizeOpen = true;
    }
    property string personalizeStart: ""

    function toggleNightLight(): void {
        Settings.set("display", "nightLight", !Settings.display.nightLight);
    }

    // Modo juego: quita animaciones y desenfoque de Wayfire para ganar FPS.
    // El cambio se ve al instante, pero Wayfire se reconfigura una sola vez y medio segundo después del último
    // toque: activarlo y desactivarlo muy seguido recargaba plugins sin parar (pantalla que parpadea o en negro).
    function setGameMode(on: bool): void {
        gameMode = on;
        gameModeTimer.restart();
    }
    property string _gameModeApplied: ""
    Timer {
        id: gameModeTimer
        interval: 500
        onTriggered: {
            const want = root.gameMode ? "on" : "off";
            if (want === root._gameModeApplied)
                return;
            if (gameModeProc.running) { restart(); return; }
            root._gameModeApplied = want;
            gameModeProc.command = ["quantum-theme", "gamemode", want];
            gameModeProc.running = true;
        }
    }
    Process { id: gameModeProc }

    Timer { id: gcTimer; interval: 800; onTriggered: gc() }
    Timer { id: launcherOff; interval: 300; onTriggered: if (!root.launcherOpen) { root.launcherLoaded = false; gcTimer.restart(); } }
    Timer { id: ccOff; interval: 300; onTriggered: if (!root.controlCenterOpen) { root.controlCenterLoaded = false; gcTimer.restart(); } }
    Timer { id: dashboardOff; interval: 320; onTriggered: if (!root.dashboardOpen) { root.dashboardLoaded = false; gcTimer.restart(); } }
    Timer { id: wallpapersOff; interval: 300; onTriggered: if (!root.wallpapersOpen) { root.wallpapersLoaded = false; gcTimer.restart(); } }
    Timer { id: sessionOff; interval: 300; onTriggered: if (!root.sessionOpen) { root.sessionLoaded = false; gcTimer.restart(); } }
    Connections {
        target: root
        function onLauncherOpenChanged() {
            if (root.launcherOpen) { root.launcherLoaded = true; launcherOff.stop(); }
            else if (root.launcherLoaded) launcherOff.restart();
        }
        function onControlCenterOpenChanged() {
            if (root.controlCenterOpen) { root.controlCenterLoaded = true; ccOff.stop(); }
            else if (root.controlCenterLoaded) ccOff.restart();
        }
        function onDashboardOpenChanged() {
            if (root.dashboardOpen) { root.dashboardLoaded = true; dashboardOff.stop(); }
            else if (root.dashboardLoaded) dashboardOff.restart();
        }
        function onWallpapersOpenChanged() {
            if (root.wallpapersOpen) { root.wallpapersLoaded = true; wallpapersOff.stop(); }
            else if (root.wallpapersLoaded) wallpapersOff.restart();
        }
        function onSessionOpenChanged() {
            if (root.sessionOpen) { root.sessionLoaded = true; sessionOff.stop(); }
            else if (root.sessionLoaded) sessionOff.restart();
        }
        function onAiOpenChanged() { if (!root.aiOpen) gcTimer.restart(); }
        function onPersonalizeOpenChanged() { if (!root.personalizeOpen) gcTimer.restart(); }
        function onEmojiOpenChanged() { if (!root.emojiOpen) gcTimer.restart(); }
    }

    IpcHandler {
        target: "shell"

        function launcher(): void { root.toggleLauncher(false); }
        function clipboard(): void { root.toggleLauncher(true); }
        function emojis(): void { root.toggleEmojis(); }
        function controlCenter(): void { root.toggleControlCenter(); }
        function notifications(): void { root.toggleNotifications(); }
        function wifi(): void { root.openWifi(); }
        function session(): void { root.toggleSession(); }
        function dashboard(): void { root.toggleDashboard(); }
        function wallpapers(): void { root.toggleWallpapers(); }
        function personalize(): void { root.personalize(); }
        function editDesktop(): void { root.editDesktop(); }
        function personalizePage(page: string): void { root.personalizePage(page); }   // la usa Aurora («Estilos de Quantum…»)
        function nightLight(): void { root.toggleNightLight(); }
        function ai(): void { root.toggleAi(); }
        function snapLayouts(): void { root.snapRequested(); }
        function sound(name: string): void { Sounds.play(name); }
        function lock(): void { root.lock(); }
        function gameMode(): void { root.setGameMode(!root.gameMode); }
        function getGameMode(): string { return root.gameMode ? "true" : "false"; }
        function logout(): void { Wm.logout(); }
        function appSlot(n: int): void { Wm.activateSlot(n); }
        function brightnessUp(): void { Brightness.step(0.05); }
        function brightnessDown(): void { Brightness.step(-0.05); }
    }
}
