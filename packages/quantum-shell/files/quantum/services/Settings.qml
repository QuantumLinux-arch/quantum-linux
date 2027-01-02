pragma Singleton

import QtQuick
import Quickshell
import Quickshell.Io

// Ajustes del usuario (~/.config/quantum/settings.json), compartidos con el
// Centro Quantum, Personalizar y quantum-theme.
Singleton {
    id: root

    readonly property string path: (Quickshell.env("XDG_CONFIG_HOME") || Quickshell.env("HOME") + "/.config") + "/quantum/settings.json"

    property alias appearance: adapter.appearance
    property alias windows: adapter.windows
    property alias keyboard: adapter.keyboard
    property alias notifications: adapter.notifications
    property alias dock: adapter.dock
    property alias layout: adapter.layout
    property alias clock: adapter.clock
    property alias ui: adapter.ui
    property alias lock: adapter.lock
    property alias ai: adapter.ai
    property alias sounds: adapter.sounds
    property alias display: adapter.display
    property alias mouse: adapter.mouse
    property alias touchpad: adapter.touchpad

    // el fondo de fábrica (1.8): «Onda» animado, una línea de luz celeste a azul
    readonly property string defaultWallpaper: (Quickshell.env("QUANTUM_WALLPAPERS") || "/usr/share/backgrounds/quantum") + "/quasar.jpg"

    // ---------------------------------------------------- fondos animados (video o GIF)
    // Para lo que no reproduce video (bloqueo, bienvenida, vistas previas, colores del
    // fondo) se usa un cuadro fijo del video, guardado en ~/.local/state/quantum/stills.
    readonly property string stillsDir: (Quickshell.env("XDG_STATE_HOME") || Quickshell.env("HOME") + "/.local/state") + "/quantum/stills"
    function isAnimated(p: string): bool { return /\.(mp4|webm|mkv|mov|m4v|gif)$/i.test(p || ""); }
    function isVideo(p: string): bool { return /\.(mp4|webm|mkv|mov|m4v)$/i.test(p || ""); }
    function stillFor(p: string): string { return isAnimated(p) ? stillsDir + "/" + Qt.md5(p) + ".jpg" : p; }
    readonly property bool wallAnimated: isAnimated(appearance.wallpaper)
    property int stillRev: 0
    // ruta (o URL lista para Image) del fondo como imagen fija
    readonly property string wallStill: stillFor(appearance.wallpaper)
    function stillUrl(p: string): string {
        if (!p || p === "quantum:live") return "";
        return "file://" + stillFor(p) + (isAnimated(p) ? "?r=" + stillRev : "");
    }
    function makeStill(p: string): void {
        if (!isAnimated(p)) return;
        stillProc.command = ["sh", "-c", "mkdir -p \"$(dirname \"$2\")\" && { [ -s \"$2\" ] || ffmpeg -v error -y -ss 0.3 -i \"$1\" -frames:v 1 -vf scale=1920:-2 \"$2\"; }",
                             "sh", p, stillFor(p)];
        stillProc.running = true;
    }
    Process { id: stillProc; onExited: root.stillRev++ }

    // Script que lista los fondos (imágenes, videos y GIF) de las carpetas dadas y, de paso,
    // prepara el cuadro fijo de cada fondo animado (para las miniaturas). Uso:
    //   ["bash", "-c", Settings.wallListScript, "bash", carpeta1, carpeta2, …]
    readonly property string wallListScript:
        "stills=\"" + stillsDir + "\"; mkdir -p \"$stills\"; " +
        "for d in \"$@\"; do if [ -d \"$d\" ]; then find \"$d\" -maxdepth 1 -type f \\( -iname '*.png' -o -iname '*.jpg' -o -iname '*.jpeg' -o -iname '*.webp' " +
        "-o -iname '*.gif' -o -iname '*.mp4' -o -iname '*.webm' -o -iname '*.mkv' -o -iname '*.mov' -o -iname '*.m4v' \\) | sort; " +
        "elif [ -f \"$d\" ]; then printf '%s\\n' \"$d\"; fi; done | awk '!seen[$0]++' | " +
        "while IFS= read -r f; do case \"${f,,}\" in *.gif|*.mp4|*.webm|*.mkv|*.mov|*.m4v) " +
        "h=$(printf %s \"$f\" | md5sum | cut -c1-32); [ -s \"$stills/$h.jpg\" ] || ffmpeg -v error -y -ss 0.3 -i \"$f\" -frames:v 1 -vf scale=480:-2 \"$stills/$h.jpg\" </dev/null;; esac; " +
        "printf '%s\\n' \"$f\"; done"
    // miniatura: thumbs/<nombre>.jpg si la hay; si no, el cuadro fijo (animados) o la imagen
    function wallThumbFallback(p: string): string { return "file://" + stillFor(p); }
    // Fondos propios (elegidos desde cualquier carpeta): quedan en el selector hasta que los quites
    function isSystemWall(p: string): bool {
        return !p.startsWith("/") || p.startsWith("/usr/share/backgrounds/") || p.startsWith(Quickshell.env("QUANTUM_WALLPAPERS") || "/usr/share/backgrounds/quantum");
    }
    // true cuando el archivo ya se leyó entero: antes de eso NO se escribe nada (mientras carga, las demás
    // opciones aún tienen los valores de fábrica y se guardarían encima de las tuyas)
    property bool loaded: false
    function rememberWallpaper(p: string): void {
        if (!loaded || !p || isSystemWall(p)) return;
        const old = appearance.customWallpapers ?? [];
        if (old[0] === p) return;
        set("appearance", "customWallpapers", [p].concat(old.filter(x => x !== p)).slice(0, 40));
    }
    function forgetWallpaper(p: string): void {
        set("appearance", "customWallpapers", (appearance.customWallpapers ?? []).filter(x => x !== p));
    }
    Connections {
        target: root.appearance
        function onWallpaperChanged() { root.makeStill(root.appearance.wallpaper); }
    }
    Component.onCompleted: makeStill(appearance.wallpaper)

    // Valores de fábrica de todo lo visual (= estilo «Quantum»). Los estilos se
    // aplican encima de esto, así un estilo siempre se ve igual.
    readonly property var defaults: ({
        appearance: { mode: "dark", dynamicColors: false, accent: "#6A5CFF", panelOpacity: 0.86, blur: true, textScale: 1.0, glassTint: "",
                      glass: { bar: true, dock: true, panels: true, windows: false }, windowOpacity: 0.9, cursorTrail: false, snow: "season" },
        layout: { style: "split", launcher: "quantum", topBar: { floating: true, showApp: true, island: true, autohide: false, opacity: -1, nimbusHide: false, nimbusKeep: [], islandHide: true } },
        dock: { floating: true, align: "center", size: "medium", autohide: false, smartHide: true, showSearch: true, showStart: true, showTray: true, showUpdates: true, showQuarki: true,
                position: "bottom", shape: "auto", opacity: -1, showClock: true, showDesktop: false, showSysmon: false, showWeather: false,
                order: ["start", "search", "quarki", "apps", "weather", "sysmon", "perf", "tray", "clock", "desktop"] },
        clock: { format24h: true, showDate: true, showSeconds: false },
        lock: { left: ["weather", "fetch", "media"], right: ["stats", "notifs"], showNotifContent: false, city: "", idleMinutes: 10, screenOffMinutes: 15 },
        windows: { tiling: false, corners: "soft", animations: "normal", openAnimation: "zoom", minimizeAnimation: "squeezimize", buttonsLeft: false,
                   wobbly: false, titleHeight: 34, borderSize: 1 }
    })
    readonly property var visualSections: ["appearance", "layout", "dock", "clock", "windows", "lock"]

    // ---------------------------------------------------- deshacer (Personalizar)
    property var _snapshot: null
    property bool changed: false

    // Guarda cómo estaba todo al abrir Personalizar.
    function snapshot(): void {
        _snapshot = visualState();
        changed = false;
    }

    function undo(): void {
        if (!_snapshot)
            return;
        setMany(_snapshot);
        changed = false;
    }

    // Copia de las secciones visuales (sin las apps fijadas).
    function visualState(): var {
        const out = {};
        for (const sec of visualSections)
            out[sec] = _read(adapter[sec], defaults[sec]);
        out.appearance.wallpaper = adapter.appearance.wallpaper;
        out.ui = { style: adapter.ui.style };
        return out;
    }

    // Lee de un JsonObject las mismas claves que tiene `template`.
    function _read(node: var, template: var): var {
        const out = {};
        for (const k of Object.keys(template))
            out[k] = Array.isArray(template[k]) ? Array.from(node[k] ?? [])
                   : template[k] !== null && typeof template[k] === "object" ? _read(node[k], template[k]) : node[k];
        return out;
    }

    // ------------------------------------------------------------- escritura
    function _merge(target: var, src: var): void {
        for (const k of Object.keys(src)) {
            const v = src[k];
            if (v !== null && typeof v === "object" && !Array.isArray(v) && target[k] !== undefined && typeof target[k] === "object")
                _merge(target[k], v);
            else if (target[k] !== undefined)
                target[k] = v;
        }
    }

    function _deepMerge(a: var, b: var): var {
        const out = JSON.parse(JSON.stringify(a));
        for (const k of Object.keys(b || {})) {
            const v = b[k];
            out[k] = v !== null && typeof v === "object" && !Array.isArray(v) && typeof out[k] === "object"
                ? _deepMerge(out[k], v) : v;
        }
        return out;
    }

    // Pide a quantum-theme que regenere colores y configuraciones.
    function applyTheme(): void {
        applyTimer.restart();
    }

    function set(section: string, key: string, value: var): void {
        if (adapter[section] === undefined)
            return;
        adapter[section][key] = value;
        if (key !== "wallpaper" && key !== "iconTheme" && key !== "customWallpapers" && key !== "desktopIcons" && key !== "desktopWidgets" && key !== "desktopIconSize" && !["display", "mouse", "touchpad", "sounds", "lock", "ai"].includes(section))   // no son parte de los estilos
            adapter.ui.style = "custom";
        changed = true;
        file.writeAdapter();
        if (section !== "ai" && key !== "customWallpapers" && key !== "desktopIcons" && key !== "desktopWidgets" && key !== "desktopIconSize") applyTheme();     // la lista de fondos propios no cambia el tema
    }

    // Cambia una clave anidada: setPath("layout.topBar.floating", false)
    function setPath(dotted: string, value: var): void {
        const parts = dotted.split(".");
        let node = adapter;
        for (let i = 0; i < parts.length - 1; i++)
            node = node[parts[i]];
        node[parts[parts.length - 1]] = value;
        adapter.ui.style = "custom";
        changed = true;
        file.writeAdapter();
        applyTheme();
    }

    // Para Shade (la IA de Quantum): lee y cambia ajustes por su ruta, con el valor en JSON.
    //   qs -c quantum ipc call settings set display.nightLight true
    IpcHandler {
        target: "settings"
        function set(path: string, value: string): void {
            let v;
            try { v = JSON.parse(value); } catch (e) { v = value; }
            root.setPath(path, v);
        }
        function get(path: string): string {
            let node = adapter;
            for (const p of path.split(".")) { if (node === undefined || node === null) return "null"; node = node[p]; }
            return JSON.stringify(node === undefined ? null : node);
        }
    }

    // Mezcla varios ajustes de una vez (una sola escritura y un solo quantum-theme).
    function setMany(obj: var): void {
        if (!obj || typeof obj !== "object")
            return;
        for (const sec of Object.keys(obj))
            if (adapter[sec] !== undefined && typeof obj[sec] === "object")
                _merge(adapter[sec], obj[sec]);
        if (!obj.ui && Object.keys(obj).some(k => !["display", "mouse", "touchpad", "sounds"].includes(k)))
            adapter.ui.style = "custom";
        changed = true;
        file.writeAdapter();
        applyTheme();
    }

    // Aplica un estilo (valores parciales) sobre los de fábrica; el fondo se conserva
    // salvo que el estilo traiga uno.
    function applyStyle(id: string, values: var, shell: string): void {
        const merged = _deepMerge(defaults, values || {});
        // Un estilo —incluso uno importado o descargado de otra persona— es solo
        // aspecto visual: se descartan las secciones ajenas (ai, keyboard, mouse,
        // display, sounds…) y las claves que no vienen de fábrica, para que un
        // estilo no pueda redirigir el proveedor de IA ni inyectar en wayfire.ini.
        const v = {};
        for (const sec of visualSections) {
            v[sec] = {};
            const src = merged[sec] || {}, tpl = defaults[sec] || {};
            for (const k of Object.keys(src)) {
                if (k in tpl || (sec === "appearance" && k === "wallpaper")) v[sec][k] = src[k];
            }
        }
        v.ui = { style: id };
        // con forma del shell (estilos de la galería): todo en una sola escritura, y el color del estilo gana
        if (shell && ["caelestial", "serpantium", "nimbus", "aurora"].includes(shell)) v.ui.shell = shell;
        // lo tuyo no es parte del aspecto: la ciudad del clima y los minutos de bloqueo/apagado se conservan
        for (const k of personalLockKeys) v.lock[k] = adapter.lock[k];
        setMany(v);
    }
    readonly property var personalLockKeys: ["city", "idleMinutes", "screenOffMinutes"]
    // El aspecto para compartir (exportar o subir a la galería): sin el fondo, sin tu ciudad ni tus tiempos de
    // bloqueo, y con la forma del shell (Nimbus, Caelestial…)
    function shareableState(): var {
        const v = visualState();
        delete v.appearance.wallpaper;
        delete v.ui;
        for (const k of personalLockKeys) delete v.lock[k];
        return v;
    }

    // Vuelve todo lo visual a como viene Quantum (incluido el fondo).
    function resetAll(): void {
        const v = _deepMerge(defaults, { appearance: { wallpaper: root.defaultWallpaper } });
        v.ui = { style: "quantum" };
        setMany(v);
    }

    // Estado de la ventana Personalizar (no cambia el aspecto del escritorio).
    function setUi(key: string, value: var): void {
        adapter.ui[key] = value;
        file.writeAdapter();
    }

    function setPinned(list: var): void {
        adapter.dock.pinned = list;
        file.writeAdapter();
    }

    // Una sola aplicación a la vez: si llega otro cambio mientras corre, se vuelve a aplicar al terminar
    // (antes ese cambio se perdía, y muchos toques seguidos reconfiguraban Wayfire una y otra vez).
    property bool _applyAgain: false
    Timer {
        id: applyTimer
        interval: 350
        onTriggered: {
            if (themeProc.running) { root._applyAgain = true; return; }
            themeProc.running = true;
        }
    }

    Process {
        id: themeProc
        command: ["quantum-theme", "apply"]
        onExited: if (root._applyAgain) { root._applyAgain = false; applyTimer.restart(); }
    }

    // Quien prefiere editar archivos: ~/.config/quantum/wayfire-user.ini se aplica al guardarlo
    FileView {
        path: (Quickshell.env("XDG_CONFIG_HOME") || Quickshell.env("HOME") + "/.config") + "/quantum/wayfire-user.ini"
        watchChanges: true
        printErrors: false
        onFileChanged: root.applyTheme()
    }

    // Releer el archivo cuando lo cambia otro programa, una vez que las escrituras se calmaron
    Timer { id: reloadTimer; interval: 150; onTriggered: file.reload() }

    FileView {
        id: file
        path: root.path
        watchChanges: true
        printErrors: false
        // Cada escritura termina antes de seguir. En segundo plano, con varias seguidas (al cerrar la bienvenida),
        // el aviso de cambio de la primera hacía releer una versión vieja del archivo a medio camino y se perdía
        // lo último: «welcomed» volvía a false y la bienvenida salía otra vez al reiniciar (29-dic-2026, VM).
        blockWrites: true
        onFileChanged: reloadTimer.restart()
        // En un sistema nuevo el archivo aún no existe y no se puede vigilar: se crea
        // con los valores de fábrica para que los cambios de otros programas
        // (quantum-theme, Centro Quantum) lleguen al shell.
        onLoadFailed: error => { if (error === FileViewError.FileNotFound) writeAdapter(); root.loaded = true; }
        // Barra de tareas de fábrica de la 1.0 (con Fotón y la Store): si nadie la
        // cambió, pasa a la nueva, más limpia. Si la personalizaste, no se toca.
        onLoaded: {
            let pins = adapter.dock.pinned ?? [];
            if (pins.join(",") === "org.gnome.Nautilus,firefox,foton,quantum-store,kitty,quantum-center")
                pins = ["org.gnome.Nautilus", "firefox", "kitty", "quantum-center"];
            // Archivos (quantum-files) reemplaza a Nautilus en la barra, una sola vez
            if (!adapter.ui.filesPinned && pins.includes("org.gnome.Nautilus") && !pins.includes("quantum-files"))
                pins = pins.map(p => p === "org.gnome.Nautilus" ? "quantum-files" : p);
            if (pins.join(",") !== (adapter.dock.pinned ?? []).join(","))
                root.setPinned(pins);
            if (!adapter.ui.filesPinned) root.setUi("filesPinned", true);
            // el shell Atomic ya no existe (1.8): quien lo tenía pasa a Caelestial
            if (adapter.ui.shell === "atomic") root.setUi("shell", "caelestial");
            root.loaded = true;
            root.rememberWallpaper(adapter.appearance.wallpaper);
        }

        JsonAdapter {
            id: adapter

            property JsonObject appearance: JsonObject {
                property string mode: "dark"
                property bool dynamicColors: false
                property string accent: "#6A5CFF"
                property string wallpaper: root.defaultWallpaper
                property var customWallpapers: []        // fondos propios guardados en el selector
                property bool desktopIcons: true         // íconos en el escritorio (carpeta Escritorio + Papelera)
                property string desktopIconSize: "medium"  // tamaño de los íconos del escritorio: small | medium | large
                property var desktopWidgets: []          // widgets del escritorio: [{id, type: clock|weather|notes|sysmon, x, y, text}]
                property string glassTint: ""            // color del vidrio de barras y paneles ("" = neutro, "accent" o #RRGGBB)
                property string iconTheme: "papirus"     // papirus | tela | fluent | whitesur | colloid | candy
                property real panelOpacity: 0.86
                property bool blur: true
                property bool cursorTrail: false         // estela de luz detrás del mouse (modules/CursorTrail)
                property string snow: "season"          // nieve sobre el fondo: season (24-dic a 6-ene) | always | off
                property real textScale: 1.0
                // Efecto vidrio (Personalizar): qué partes son translúcidas con desenfoque
                property JsonObject glass: JsonObject {
                    property bool bar: true
                    property bool dock: true
                    property bool panels: true
                    property bool windows: false
                }
                property real windowOpacity: 0.9
                property real terminalOpacity: 0.92        // transparencia de la terminal (kitty); 1 = sólida
            }
            property JsonObject windows: JsonObject {
                property bool tiling: false
                property string corners: "soft"          // sharp | soft | round
                property string animations: "normal"     // none | fast | normal | smooth
                property string openAnimation: "zoom"    // zoom | fade | fire | spin
                property string minimizeAnimation: "squeezimize" // zoom | squeezimize | none
                property bool buttonsLeft: false
                property bool wobbly: false
                property int titleHeight: 34
                property int borderSize: 1
            }
            property JsonObject keyboard: JsonObject {
                property string layout: ""
                property string variant: ""
                property string options: "grp:alt_shift_toggle"
            }
            // Pantalla: luz nocturna y ajustes de imagen (los aplica quantum-display)
            property JsonObject display: JsonObject {
                property bool nightLight: false
                property string nightMode: "manual"      // manual | sunset | schedule
                property string nightFrom: "21:00"
                property string nightTo: "07:00"
                property int temperature: 4000           // kelvin (6500 = neutro)
                property real brightness: 1.0            // brillo por software (0.3..1)
                property real contrast: 1.0              // 0.5..1.5
                property real gamma: 1.0                 // 0.5..2
                property real saturation: 1.0            // 0..2 (filtro de Wayfire si no es 1)
            }
            // Mouse y touchpad (van a la sección [input] de wayfire.ini)
            property JsonObject mouse: JsonObject {
                property real speed: 0                   // -1..1
                property bool accel: true                // false = perfil plano (sin aceleración)
                property bool natural: false
                property real scrollSpeed: 1.0
                property bool leftHanded: false
                property int cursorSize: 24
                property string cursorTheme: "Adwaita"     // Personalizar → Cursores (quantum-theme lo aplica en Wayfire, GTK y XWayland)
            }
            property JsonObject touchpad: JsonObject {
                property real speed: 0
                property bool tapToClick: true
                property bool natural: true
                property bool disableWhileTyping: true
                property real scrollSpeed: 1.0
                property string clickMethod: "clickfinger"   // clickfinger (dos dedos) | button-areas (esquina)
            }
            property JsonObject notifications: JsonObject {
                property bool dnd: false
            }
            property JsonObject dock: JsonObject {
                // apps fijadas en la barra de tareas (ids de .desktop)
                property var pinned: ["quantum-files", "firefox", "kitty", "quantum-center"]
                property bool floating: true
                property string align: "center"          // center | left
                property string size: "medium"           // small | medium | large
                property bool autohide: false
                property bool smartHide: true          // Nimbus: el dock se esconde mientras usas una ventana
                property bool showSearch: true
                property bool showStart: true
                property bool showTray: true
                property bool showUpdates: true
                property bool showQuarki: true           // Shade (la IA de Quantum) en la barra de tareas (antes Quarki)
                property string position: "bottom"       // bottom | top (arriba: siempre en modo «una sola barra»)
                property string shape: "auto"            // auto (según el estilo) | floating | attached | dock
                property real opacity: -1                // fondo de la barra 0..1 (0 = totalmente transparente); -1 = según «vidrio»
                property bool showClock: true            // reloj en la barra (modo «una sola barra»)
                property bool showDesktop: false         // botón «Mostrar escritorio»
                property bool showSysmon: false          // uso del procesador y la memoria
                property bool showPerf: false            // Rendimiento: Ahorro · Equilibrado · Máximo (perfil Gaming)
                property bool showWeather: false         // clima
                // orden de los elementos; los que van después de «apps» se alinean a la derecha
                property var order: ["start", "search", "quarki", "apps", "weather", "sysmon", "perf", "tray", "clock", "desktop"]
            }
            property JsonObject layout: JsonObject {
                property string style: "split"           // split (barra arriba + dock) | single (una barra abajo)
                // cómo sale el menú de apps: quantum | windows (Windows 10) | full (pantalla completa) |
                // spotlight (barra de búsqueda) | side (panel lateral) | top (desde arriba)
                property string launcher: "quantum"
                property JsonObject topBar: JsonObject {
                    property bool floating: true
                    property bool showApp: true
                    property bool island: true             // isla dinámica arriba al centro (modules/island)
                    property bool autohide: false          // se esconde y aparece al llevar el mouse arriba
                    property real opacity: -1              // transparencia elegida; -1 = la del efecto vidrio
                    property var nimbusKeep: []            // Nimbus: píldoras visibles con la barra escondida
                    property bool nimbusHide: false        // Nimbus: las píldoras se esconden mientras usas una ventana
                    property bool islandHide: true         // la isla se esconde con la ventana activa maximizada
                }
            }
            property JsonObject clock: JsonObject {
                property bool format24h: true
                property bool showDate: true
                property bool showSeconds: false
            }
            // Pantalla de bloqueo: tarjetas de cada lado (en orden) y privacidad
            property JsonObject lock: JsonObject {
                property var left: ["weather", "fetch", "media"]
                property var right: ["stats", "notifs"]
                property bool showNotifContent: false
                property string city: ""
                property int idleMinutes: 10           // bloquear tras N minutos sin usar el PC (0 = nunca)
                property int screenOffMinutes: 15      // apagar la pantalla tras N minutos (0 = nunca)
            }
            // Asistente de Quarki: IA local (Ollama) o BYOK (clave propia en la nube)
            property JsonObject ai: JsonObject {
                property string model: ""             // modelo local de Ollama ("" = el primero instalado)
                property string provider: "local"     // local | openai | anthropic | gemini | groq | openrouter | custom
                property string byokModel: ""         // modelo del proveedor en la nube
                property string baseUrl: ""           // URL base para "custom" (compatible OpenAI)
                property string systemPrompt: ""      // System Prompt propio ("" = el de fábrica)
            }
            // Sonidos del sistema
            property JsonObject sounds: JsonObject {
                property string pack: "quantum"          // quantum | cristal | zen | espacial | minimo | burbujas | piano | synthwave
                property bool enabled: true
                property bool startup: true
                property real volume: 0.6
            }
            property JsonObject ui: JsonObject {
                property bool welcomed: false            // ya pasó por la bienvenida del primer inicio
                property string profile: ""            // perfil: work | gaming | full ("" = full)
                property string language: ""             // "" = el del sistema | es | en | …  (lo usan el shell y las apps)
                property string shell: "caelestial"      // caelestial | serpantium | nimbus
                property bool filesPinned: false         // ya se cambió Nautilus por Archivos en la barra
                property string serpApps: "bar"          // Serpantium: apps en la barra de arriba (bar) o en un dock abajo (dock)
                // Mezclar partes de estilos (Personalizar → Estilos): vacío = según el estilo. Ver services/Parts.qml
                property string mixTop: ""               // caelestial | serpantium | nimbus | aurora | none
                property string mixDock: ""              // quantum | aurora | none
                property string mixDesk: ""              // quantum | aurora | none
                property string mixCc: ""                // centro de control: quantum | aurora (estilo macOS)
                property string mixLauncher: ""          // menú Inicio: quantum (con su forma en layout.launcher) | aurora (Spotlight)
                property var before: ({})                // fondo y colores de antes de Serpantium (para volver)
                property string activeMode: ""           // modo activo (Relajación, Concentración, Noche o uno propio)
                property string lastVersion: ""          // última versión cuyas Novedades se vieron («fresh» = recién instalado)
                property string lastMode: "relax"        // el último que se usó (el botón del panel rápido lo enciende)
                property var modeBefore: ({})            // cómo estaba todo antes de activarlo (para volver)
                property var customModes: []             // los modos que creó la persona
                property var hiddenApps: []              // apps quitadas del menú Inicio (ids de .desktop)
                property var recentEmojis: []
                property bool advanced: false
                property string style: "quantum"
                property string page: "styles"
            }
        }
    }
}
