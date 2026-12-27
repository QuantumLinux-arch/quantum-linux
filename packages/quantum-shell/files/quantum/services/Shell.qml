pragma Singleton

import QtQuick
import Quickshell
import Quickshell.Io

// Estado de la interfaz (qué panel está abierto). Los atajos de teclado los
// define Wayfire (plugin command) y llaman a: qs -c quantum ipc call shell <función>
Singleton {
    id: root

    property bool launcherOpen: false
    property bool clipboardMode: false
    property bool controlCenterOpen: false
    property bool sessionOpen: false
    property bool dashboardOpen: false
    // abierto al pasar el mouse por el borde de arriba: se cierra solo al salir
    property bool dashboardHover: false
    property bool dashboardZoneHovered: false
    property bool wallpapersOpen: false
    property bool personalizeOpen: false
    property bool aiOpen: false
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
    // colores de la carátula de lo que suena (los pone la isla); vacío = los de Quantum
    property var musicColors: []
    function tint(i: int, fallback: color): color { return musicColors.length ? musicColors[i % musicColors.length] : fallback; }
    property bool locked: false             // lo marca Lock.qml (pausa el fondo animado)

    function closeAll(): void {
        launcherOpen = false;
        controlCenterOpen = false;
        sessionOpen = false;
        dashboardOpen = false;
        wallpapersOpen = false;
        aiOpen = false;
        wifiPage = false;
        Serp.panel = "";
    }

    function toggleLauncher(clipboard: bool): void {
        const opening = !launcherOpen || clipboardMode !== clipboard;
        closeAll();
        clipboardMode = clipboard;
        launcherOpen = opening;
    }

    function toggleControlCenter(): void {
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
        if (dashboardOpen || launcherOpen || controlCenterOpen || sessionOpen || wallpapersOpen || aiOpen)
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

    function toggleAi(): void {
        const opening = !aiOpen;
        closeAll();
        aiOpen = opening;
    }

    // Personalizar es una ventana normal: abrirla no cierra ni la cierran los paneles.
    function personalize(): void {
        closeAll();
        personalizeOpen = !personalizeOpen;
    }

    // Abre Personalizar directo en una página (ej. «display» desde la luz nocturna)
    function personalizePage(page: string): void {
        closeAll();
        Settings.setUi("page", page);
        personalizeOpen = true;
    }

    function toggleNightLight(): void {
        Settings.set("display", "nightLight", !Settings.display.nightLight);
    }

    // Modo juego: quita animaciones y desenfoque de Wayfire para ganar FPS.
    function setGameMode(on: bool): void {
        gameMode = on;
        Quickshell.execDetached(["quantum-theme", "gamemode", on ? "on" : "off"]);
    }

    Timer { id: launcherOff; interval: 300; onTriggered: if (!root.launcherOpen) root.launcherLoaded = false }
    Timer { id: ccOff; interval: 300; onTriggered: if (!root.controlCenterOpen) root.controlCenterLoaded = false }
    Timer { id: dashboardOff; interval: 320; onTriggered: if (!root.dashboardOpen) root.dashboardLoaded = false }
    Timer { id: wallpapersOff; interval: 300; onTriggered: if (!root.wallpapersOpen) root.wallpapersLoaded = false }
    Timer { id: sessionOff; interval: 300; onTriggered: if (!root.sessionOpen) root.sessionLoaded = false }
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
    }

    IpcHandler {
        target: "shell"

        function launcher(): void { root.toggleLauncher(false); }
        function clipboard(): void { root.toggleLauncher(true); }
        function controlCenter(): void { root.toggleControlCenter(); }
        function wifi(): void { root.openWifi(); }
        function session(): void { root.toggleSession(); }
        function dashboard(): void { root.toggleDashboard(); }
        function wallpapers(): void { root.toggleWallpapers(); }
        function personalize(): void { root.personalize(); }
        function nightLight(): void { root.toggleNightLight(); }
        function ai(): void { root.toggleAi(); }
        function snapLayouts(): void { root.snapRequested(); }
        function sound(name: string): void { Sounds.play(name); }
        function lock(): void { root.lock(); }
        function gameMode(): void { root.setGameMode(!root.gameMode); }
        function appSlot(n: int): void { Wm.activateSlot(n); }
        function brightnessUp(): void { Brightness.step(0.05); }
        function brightnessDown(): void { Brightness.step(-0.05); }
    }
}
