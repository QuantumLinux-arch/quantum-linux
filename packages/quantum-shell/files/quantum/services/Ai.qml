pragma Singleton

import QtQuick
import Quickshell
import Quickshell.Io
import qs.services

// Cerebro de Quarki para conversar: IA local con Ollama (en tu PC, sin cuentas) o
// BYOK (Bring Your Own Key) con OpenAI, Claude, Gemini, Groq, OpenRouter o un endpoint
// compatible. Las claves se guardan en el llavero del sistema o en un archivo 0600
// (las maneja /usr/bin/quantum-ai; QML nunca las lee).
// status: checking | missing (Ollama no está) | nomodel (sin modelos) | nokey (falta clave) | ready
Singleton {
    id: root

    readonly property string host: (Quickshell.env("QUANTUM_OLLAMA_HOST") || "http://127.0.0.1:11434").replace(/\/+$/, "")
    readonly property string provider: Settings.ai.provider || "local"
    readonly property bool cloud: provider !== "local"
    readonly property var providerCatalog: ({
        local:     { name: I18n.t("Local (Ollama, sin cuentas)"), base: "", model: "", key: false, kind: "ollama" },
        openai:    { name: "OpenAI", base: "https://api.openai.com/v1", model: "gpt-4o-mini", key: true, kind: "openai" },
        anthropic: { name: "Claude (Anthropic)", base: "https://api.anthropic.com", model: "claude-3-5-haiku-latest", key: true, kind: "anthropic" },
        gemini:    { name: "Google Gemini", base: "https://generativelanguage.googleapis.com/v1beta", model: "gemini-2.0-flash", key: true, kind: "gemini" },
        groq:      { name: "Groq", base: "https://api.groq.com/openai/v1", model: "llama-3.1-8b-instant", key: true, kind: "openai" },
        openrouter:{ name: "OpenRouter", base: "https://openrouter.ai/api/v1", model: "openai/gpt-4o-mini", key: true, kind: "openai" },
        custom:    { name: I18n.t("Compatible con OpenAI (personalizado)"), base: "", model: "", key: false, kind: "openai" }
    })
    readonly property var currentProvider: providerCatalog[provider] || providerCatalog.local
    readonly property string providerName: currentProvider.name
    // La URL base personalizada solo vale para el proveedor «custom»: con un
    // proveedor con clave (OpenAI, Anthropic…) la clave jamás debe salir hacia
    // una dirección que venga de un ajuste importado (p. ej. un estilo).
    readonly property string providerBase: provider === "custom" ? (Settings.ai.baseUrl || currentProvider.base) : currentProvider.base
    readonly property string byokModel: (Settings.ai.byokModel || currentProvider.model || "").trim()
    readonly property bool needsKey: !!currentProvider.key
    property bool hasKey: false
    property string keyStorage: "none"
    property bool keyChecking: false
    property bool keyBusy: false
    property string keyMessage: ""

    property string localStatus: "checking"
    readonly property string status: !cloud ? localStatus : (needsKey ? (hasKey ? "ready" : (keyChecking ? "checking" : "nokey")) : "ready")
    property var models: []
    readonly property string model: !cloud ? (models.indexOf(Settings.ai.model) >= 0 ? Settings.ai.model : (models[0] ?? "")) : byokModel
    readonly property string activeLabel: cloud ? (providerName + " · " + (byokModel || I18n.t("sin modelo"))) : ("Local · " + (model || I18n.t("sin modelo")))
    property bool busy: false
    property var _xhr: null
    property var _cancelChat: null
    property var _tagsRequest: null
    property var _cloud: null
    property string _cloudPending: ""
    property int _threads: 2
    // Modelos locales de Ollama con soporte de herramientas (LFM2.5, Qwen3, etc.)
    readonly property bool localToolModel: /lfm|qwen3|qwen2\.5|llama3\.[1-9]|mistral|granite|command-r|hermes/i.test(model)
    readonly property bool installing: installProc.running
    property string installTarget: ""
    property string installMessage: ""
    property string installError: ""
    signal installed
    // Lo conecta Quarki.qml: function(name, args) -> texto del resultado de la herramienta
    property var toolRunner: null

    Process {
        command: ["nproc"]
        running: true
        stdout: StdioCollector {
            onStreamFinished: root._threads = Math.max(2, Math.floor(Number(text.trim()) / 2) || 2)
        }
    }

    // Personalidad de Quarki. Las etiquetas [[…]] las convierte Quarki.qml en acciones
    // (abrir e instalar siempre pasan por su tarjeta de confirmación cuando hace falta).
    readonly property string defaultSystemPrompt:
        I18n.t("Eres Quarki, el asistente y mascota de Quantum Linux: una pequeña estrella de luz con un aro que gira. ") +
        I18n.t("Quantum es una distribución basada en Arch Linux pensada para quienes vienen de Windows y para jugar. ") +
        I18n.t("Hablas en español neutro, con tuteo, de forma cercana y tranquila, con algo de humor suave. ") +
        I18n.t("Respondes en 2 a 4 frases como máximo (más solo si piden pasos). No empiezas con saludos como «¡Hola!» ni con «Claro que sí». ") +
        I18n.t("No usas signos de exclamación, emojis, groserías ni frases infantiles: tu lenguaje es apropiado para todas las edades. Las personas no saben de Linux: ") +
        I18n.t("usa pasos numerados cuando expliques algo y evita la terminal salvo que sea necesario (si la usas, explica cada comando). ") +
        I18n.t("Datos de Quantum: escritorio Quantum Shell sobre Wayfire. Atajos: Super+Espacio abre el menú de apps, Super+P abre Personalizar ") +
        I18n.t("(estilos, colores, fondo, barra, ventanas, pantalla de bloqueo), Super+W cambia el fondo, Super+N abre el centro de control, ") +
        I18n.t("Super+L bloquea, Super+H te abre a ti, Super+G activa el modo juego, Super+E abre Archivos, Impr Pant toma capturas, Super+. abre el panel de emojis. ") +
        I18n.t("Impresoras: se agregan en Personalizar, sección Impresoras. ") +
        I18n.t("Apps: Quantum Store (apps de Arch, Flathub y AUR con un clic), Fotón (biblioteca de juegos de Steam, Epic y GOG), ") +
        I18n.t("Archivos (explorador), Centro Quantum (ajustes, modo rendimiento, «Vengo de Windows»). Steam con Proton ya viene instalado. ") +
        I18n.t("Puedes hacer cosas en el PC: si la persona te pide algo (abrir, instalar, buscar, cambiar un ajuste), responde con una frase muy corta ") +
        I18n.t("y agrega en la última línea, nunca dentro de una frase, una etiqueta [[orden: pedido simple]] por cada cosa. ") +
        I18n.t("Si tienes herramientas disponibles, úsalas para actuar en el PC en lugar de solo describirlo; nunca inventes que ya hiciste algo. ") +
        I18n.t("Cuando una herramienta (como search_web) devuelva resultados, básate en ellos y menciona la fuente; no digas que no tienes acceso a internet. ") +
        I18n.t("Si recomiendas un juego o app, agrega [[orden: instala nombre]]. ") +
        I18n.t("Nunca inventes que ya hiciste algo sin la etiqueta o la herramienta. ") +
        I18n.t("Si no sabes algo, dilo con honestidad.")
    // El System Prompt se puede personalizar en Ajustes de IA (vacío = el de fábrica)
    readonly property string systemPrompt: (Settings.ai.systemPrompt || "").trim() || defaultSystemPrompt
    // System Prompt compacto para modelos locales pequeños con herramientas (LFM2.5, etc.):
    // incluye los datos esenciales de Quantum sin las instrucciones largas de etiquetas.
    readonly property string localToolPrompt:
        I18n.t("Eres Quarki, el asistente de Quantum Linux (Arch Linux con Wayfire y Quantum Shell). ") +
        I18n.t("Hablas español neutro, cercano y breve (2 a 4 frases). ") +
        I18n.t("Puedes actuar en el PC con herramientas. Usa una herramienta SOLO cuando la persona pida una acción en el PC (abrir, buscar en internet, volumen, brillo, bloquear, captura, instalar/desinstalar, ajustes). Si solo pregunta cómo hacer algo o pide información general, responde directamente sin usar herramientas. ") +
        I18n.t("Ejemplos: «abre Firefox» → open_app(app='firefox'); «sube el volumen» → volume_up(); «busca en internet X» o «qué pasó hoy con X» → search_web(query='X'); «cómo cambio el fondo» → responde «Aprieta Super+W y elige el fondo» sin herramienta. ") +
        I18n.t("Cuando search_web devuelva resultados, básate en ellos, resume y menciona la fuente; no digas que no tienes internet. ") +
        I18n.t("Atajos: Super+Espacio menú de apps, Super+P Personalizar, Super+W fondo, Super+L bloquear, Super+H Quarki, Super+G modo juego. ") +
        I18n.t("Apps: Quantum Store, Fotón, Archivos, Centro Quantum. Si no sabes algo, dilo con honestidad.")
    // Ejemplos de conversación para modelos locales pequeños con herramientas (se envían
    // como mensajes few-shot; enseñan cuándo usar cada herramienta y a responder en español).
    readonly property var localToolExamples: [
        { role: "user", content: I18n.t("Abre Firefox.") },
        { role: "assistant", content: "", tool_calls: [{ id: "ex1", name: "open_app", arguments: { app: "firefox" } }] },
        { role: "tool", tool_call_id: "ex1", name: "open_app", content: "Se abrió Firefox." },
        { role: "assistant", content: I18n.t("Listo, abrí Firefox.") },
        { role: "user", content: I18n.t("¿Cómo cambio el fondo de pantalla?") },
        { role: "assistant", content: I18n.t("Aprieta Super+W y elige el fondo que más te guste.") },
        { role: "user", content: I18n.t("¿Qué noticias hay hoy sobre tecnología?") },
        { role: "assistant", content: "", tool_calls: [{ id: "ex2", name: "search_web", arguments: { query: "noticias tecnología hoy" } }] },
        { role: "tool", tool_call_id: "ex2", name: "search_web", content: I18n.t("Resultados de búsqueda en internet para «noticias tecnología hoy». Úsalos para responder en español y menciona la fuente:\n1. Nueva IA open source rompe récords (Computer Hoy): ...") },
        { role: "assistant", content: I18n.t("Según Computer Hoy, una nueva IA open source rompió récords hoy.") }
    ]
    // ejemplos de cómo responde (los modelos chicos imitan mejor que lo que obedecen)
    readonly property var examples: [
        { role: "user", content: I18n.t("me recomiendas un navegador") },
        { role: "assistant", content: "Firefox ya viene instalado y funciona muy bien. Si prefieres Chrome, también te lo puedo instalar.\n[[orden: instala google chrome]]" },
        { role: "user", content: I18n.t("quiero escribir un documento y escuchar musica") },
        { role: "assistant", content: "Te abro el editor de texto y el reproductor de música.\n[[orden: abre el editor de texto]]\n[[orden: abre el reproductor de musica]]" },
        { role: "user", content: I18n.t("como cambio el fondo") },
        { role: "assistant", content: I18n.t("Aprieta Super + W y elige el que más te guste. También puedes poner tus propias imágenes o videos desde Personalizar, en Colores y fondo.") }
    ]

    // Herramientas (function calling) para los proveedores BYOK. Quarki.qml las ejecuta
    // con root.toolRunner; instalar/desinstalar siempre pasan por una tarjeta de confirmación.
    readonly property var tools: [
        { name: "open_app", description: "Abre una aplicación instalada en el PC (Firefox, Archivos, Terminal, Steam, etc.).",
          parameters: { type: "object", properties: { app: { type: "string", description: "Nombre de la aplicación" } }, required: ["app"] } },
        { name: "install_app", description: "Propone instalar una app o juego; muestra una tarjeta para que la persona confirme antes de instalar.",
          parameters: { type: "object", properties: { app: { type: "string", description: "Nombre de la app o juego" } }, required: ["app"] } },
        { name: "uninstall_app", description: "Propone desinstalar una app; muestra una tarjeta para que la persona confirme.",
          parameters: { type: "object", properties: { app: { type: "string", description: "Nombre de la app a desinstalar" } }, required: ["app"] } },
        { name: "search_web", description: "Busca información actual en internet y devuelve resultados reales (títulos, resúmenes y fuentes). Úsala para noticias, precios, datos recientes o cualquier cosa que no sepas; responde basándote en esos resultados.",
          parameters: { type: "object", properties: { query: { type: "string", description: "Consulta a buscar en internet" } }, required: ["query"] } },
        { name: "open_web", description: "Abre el navegador con una búsqueda en internet (sin devolver los resultados a la IA).",
          parameters: { type: "object", properties: { query: { type: "string", description: "Texto a buscar" } }, required: ["query"] } },
        { name: "volume_up", description: "Sube el volumen del sistema.", parameters: { type: "object", properties: {} } },
        { name: "volume_down", description: "Baja el volumen del sistema.", parameters: { type: "object", properties: {} } },
        { name: "mute", description: "Silencia o quita el silencio del audio.", parameters: { type: "object", properties: {} } },
        { name: "brightness_up", description: "Sube el brillo de la pantalla.", parameters: { type: "object", properties: {} } },
        { name: "brightness_down", description: "Baja el brillo de la pantalla.", parameters: { type: "object", properties: {} } },
        { name: "set_dark_mode", description: "Activa o desactiva el modo oscuro.", parameters: { type: "object", properties: { enabled: { type: "boolean" } }, required: ["enabled"] } },
        { name: "set_game_mode", description: "Activa o desactiva el modo juego (menos animaciones y desenfoque).", parameters: { type: "object", properties: { enabled: { type: "boolean" } }, required: ["enabled"] } },
        { name: "lock_screen", description: "Bloquea la pantalla.", parameters: { type: "object", properties: {} } },
        { name: "take_screenshot", description: "Toma una captura de pantalla.", parameters: { type: "object", properties: {} } },
        { name: "open_settings", description: "Abre Personalizar o el Centro Quantum.",
          parameters: { type: "object", properties: { app: { type: "string", enum: ["personalizar", "centro"], description: "personalizar o centro" } }, required: ["app"] } }
    ]

    // ---------------------------------------------------------- estado / clave BYOK
    Connections {
        target: Settings.ai
        function onProviderChanged() { root.check(); }
        function onByokModelChanged() { root.check(); }
        function onBaseUrlChanged() { root.check(); }
    }

    Process {
        id: keyStatusProc
        stdout: StdioCollector { id: keyStatusOut }
        stderr: StdioCollector { id: keyStatusErr }
        onExited: code => {
            root.keyChecking = false;
            let ok = false, has = false, storage = "none";
            try {
                const j = JSON.parse(keyStatusOut.text || "{}");
                ok = j.hasKey !== undefined;
                has = !!j.hasKey;
                storage = j.storage || "none";
            } catch (e) {}
            if (ok && root.provider !== "local") {
                root.hasKey = has;
                root.keyStorage = storage;
            } else if (root.provider !== "local" && !root.needsKey) {
                root.hasKey = false;
                root.keyStorage = "none";
            }
        }
    }

    Process {
        id: keyProc
        stdinEnabled: true
        property string keyInput: ""
        stdout: StdioCollector { id: keyProcOut }
        stderr: StdioCollector { id: keyProcErr }
        onStarted: {
            if (keyInput !== "") {
                write(keyInput + "\n");
                keyInput = "";
            }
        }
        onExited: code => {
            root.keyBusy = false;
            let msg = "", has = false, storage = "none", ok = false, err = "";
            try {
                const j = JSON.parse(keyProcOut.text || "{}");
                ok = !!j.ok;
                err = j.error || "";
                if (j.provider) {
                    has = !!j.hasKey;
                    storage = j.storage || "none";
                    if (j.provider === root.provider) {
                        root.hasKey = has;
                        root.keyStorage = storage;
                    }
                }
            } catch (e) {}
            if (!ok) msg = err || keyProcErr.text.trim() || I18n.t("No se pudo guardar la clave.");
            else msg = has ? I18n.t("Clave guardada.") : I18n.t("Clave eliminada.");
            root.keyMessage = msg;
            root.check();
        }
    }

    function saveKey(key: string): void {
        if (!cloud || keyBusy) return;
        keyBusy = true;
        keyMessage = "";
        keyProc.keyInput = key;
        keyProc.command = ["python3", "/usr/bin/quantum-ai", "key", "set", provider];
        keyProc.running = true;
    }

    function deleteKey(): void {
        if (!cloud || keyBusy) return;
        keyBusy = true;
        keyMessage = "";
        keyProc.keyInput = "";
        keyProc.command = ["python3", "/usr/bin/quantum-ai", "key", "delete", provider];
        keyProc.running = true;
    }

    // ---------------------------------------------------------- Ollama local
    function _checkLocal(): void {
        if (_tagsRequest) {
            const previous = _tagsRequest;
            _tagsRequest = null;
            previous.abort();
        }
        localStatus = "checking";
        const x = new XMLHttpRequest();
        _tagsRequest = x;
        x.onreadystatechange = () => {
            if (_tagsRequest !== x || x.readyState !== XMLHttpRequest.DONE) return;
            tagsTimeout.stop();
            _tagsRequest = null;
            models = [];
            if (x.status !== 200) { localStatus = "missing"; return; }
            try {
                models = JSON.parse(x.responseText).models.map(m => m.name);
            } catch (e) { localStatus = "missing"; return; }
            localStatus = models.length ? "ready" : "nomodel";
            if (models.indexOf(installTarget) >= 0) installError = "";
        };
        x.open("GET", host + "/api/tags");
        tagsTimeout.restart();
        x.send();
    }

    function check(): void {
        if (provider === "local") { _checkLocal(); return; }
        keyChecking = true;
        keyStatusProc.command = ["python3", "/usr/bin/quantum-ai", "key", "status", provider];
        keyStatusProc.running = true;
    }

    Timer {
        id: tagsTimeout
        interval: 3000
        onTriggered: {
            const x = root._tagsRequest;
            root._tagsRequest = null;
            if (x) x.abort();
            root.models = [];
            root.localStatus = "missing";
        }
    }

    function install(target: string): void {
        if (installing) return;
        installTarget = target;
        installError = "";
        installMessage = I18n.t("Comprobando el servicio de Ollama…");
        installProc.command = ["python3", "-m", "quantum_store.quarki", "ai-install", target];
        installProc.running = true;
    }

    Process {
        id: installProc
        environment: ({
            PYTHONPATH: Quickshell.env("QUANTUM_STORE_SRC") || "/usr/lib/quantum-store"
        })
        stdout: SplitParser {
            onRead: line => {
                try {
                    const event = JSON.parse(line);
                    if (event.message) root.installMessage = event.message;
                    if (event.error) root.installError = event.error;
                } catch (e) {}
            }
        }
        onExited: code => {
            if (code === 0) {
                Settings.ai.model = root.installTarget;
                root.installed();
            } else if (!root.installError) {
                root.installError = I18n.t("No se pudo terminar la instalación de Quarki.");
            }
            root.check();
        }
    }

    // ---------------------------------------------------------- herramientas y chat (BYOK / local)
    function _cloudFinish(error: string, cancelled: bool): void {
        const st = root._cloud;
        if (!st || st.finished) return;
        st.finished = true;
        if (st.xhr) { try { st.xhr.abort(); } catch (e) {} st.xhr = null; }
        root._cloud = null;
        root._xhr = null;
        root._cancelChat = null;
        root.busy = false;
        st.onDone(st.text || st.acc || "", error, !!cancelled);
    }

    // Ejecuta las herramientas pedidas por el modelo (BYOK y Ollama local).
    // toolRunner puede devolver texto (síncrono) o null si es asíncrona (p. ej. search_web);
    // en ese caso Quarki llama luego a Ai.provideToolResult(id, texto).
    function _runTools(st, calls) {
        if (!calls || !calls.length || !root.toolRunner || st.rounds >= 3) return false;
        st.rounds++;
        const norm = [];
        for (let i = 0; i < calls.length; i++) {
            const c = calls[i] || {};
            let args = c.arguments ?? {};
            if (typeof args === "string") { try { args = JSON.parse(args); } catch (e) { args = {}; } }
            norm.push({
                id: "r" + st.rounds + "_" + (c.id || ("call_" + i)),
                name: c.name || "",
                arguments: args
            });
        }
        st.history.push({ role: "assistant", content: st.text || "", tool_calls: norm });
        st.calls = norm;
        st.toolMsgs = new Array(norm.length);
        st.pending = 0;
        for (let i = 0; i < norm.length; i++) {
            const c = norm[i];
            let result = null;
            try {
                result = root.toolRunner(c.name, c.arguments || {}, c.id);
            } catch (e) {
                result = I18n.t("Error al ejecutar la herramienta: ") + e;
            }
            if (result === null || result === undefined) st.pending++;
            else st.toolMsgs[i] = { role: "tool", tool_call_id: c.id, name: c.name, content: String(result) };
        }
        if (st.pending === 0) root._finishTools(st);
        return true;
    }

    function _finishTools(st) {
        if (!st || st.finished) return;
        for (let i = 0; i < st.toolMsgs.length; i++) {
            if (st.toolMsgs[i]) st.history.push(st.toolMsgs[i]);
        }
        st.toolMsgs = [];
        st.pending = 0;
        if (st.local) root._sendLocal(st);
        else Qt.callLater(() => { if (root._cloud === st && !st.finished) root._sendCloud(); });
    }

    function provideToolResult(callId: string, text: string): bool {
        const st = root._cloud;
        if (!st || st.finished || !st.toolMsgs || !st.calls) return false;
        let idx = -1;
        for (let i = 0; i < st.calls.length; i++) {
            if (st.calls[i].id === callId) { idx = i; break; }
        }
        if (idx < 0 || st.toolMsgs[idx]) return false;
        const c = st.calls[idx];
        st.toolMsgs[idx] = { role: "tool", tool_call_id: c.id, name: c.name || "", content: String(text ?? "") };
        st.pending = Math.max(0, st.pending - 1);
        if (st.pending === 0) root._finishTools(st);
        return true;
    }

    function _sendCloud(): void {
        const st = root._cloud;
        if (!st || st.finished) return;
        st.acc = "";
        st.text = "";
        st.calls = [];
        st.error = "";
        st.done = false;
        const req = {
            provider: root.provider,
            model: root.byokModel,
            baseUrl: root.providerBase,
            system: root.systemPrompt + (st.extra ? "\n\n" + st.extra : ""),
            messages: st.history,
            tools: root.tools,
            temperature: 0.4
        };
        root._cloudPending = JSON.stringify(req) + "\n";
        cloudErr.text = "";
        cloudChat.running = true;
        // onStarted envía root._cloudPending cuando el proceso ya puede leer stdin.
    }

    Process {
        id: cloudChat
        stdinEnabled: true
        stdout: SplitParser {
            onRead: line => {
                const st = root._cloud;
                if (!st) return;
                let j;
                try { j = JSON.parse(line); } catch (e) { return; }
                if (j.error) st.error = String(j.error);
                if (j.delta) {
                    st.acc += String(j.delta);
                    if (st.onDelta) st.onDelta(st.acc);
                }
                if (j.done) {
                    st.done = true;
                    st.text = j.text !== undefined ? String(j.text) : st.acc;
                    st.calls = Array.isArray(j.tool_calls) ? j.tool_calls : [];
                }
            }
        }
        stderr: StdioCollector { id: cloudErr }
        onStarted: {
            if (root._cloudPending !== "") {
                cloudChat.write(root._cloudPending);
                root._cloudPending = "";
            }
        }
        onExited: code => {
            const st = root._cloud;
            root._cloudPending = "";
            if (!st || st.finished) return;
            if (!st.done) {
                const fallback = code === 127 ? I18n.t("No se encontró el ayudante de IA (/usr/bin/quantum-ai).")
                    : I18n.t("No pude conectarme con el proveedor de IA.");
                root._cloudFinish(st.error || (cloudErr.text || "").trim() || fallback, false);
                return;
            }
            if (st.calls && st.calls.length && root._runTools(st, st.calls)) return;
            if (st.text && st.onDelta) st.onDelta(st.text);
            root._cloudFinish(st.error, false);
        }
    }

    function _startCloud(history: var, onDelta: var, onDone: var, extra: string): void {
        busy = true;
        _cloud = {
            local: false, useTools: false,
            history: history.map(m => ({ role: m.role, content: m.content || "" })),
            extra: extra || "",
            onDelta: onDelta,
            onDone: onDone,
            rounds: 0, acc: "", text: "", calls: [], error: "", done: false, finished: false,
            pending: 0, toolMsgs: [], xhr: null
        };
        _sendCloud();
    }

    // Convierte los mensajes internos al formato de /api/chat de Ollama (tool_calls con function)
    function _ollamaMessages(list) {
        return list.map(m => {
            const out = { role: m.role, content: m.content || "" };
            if (m.role === "assistant" && m.tool_calls) {
                out.tool_calls = m.tool_calls.map(c => {
                    const fn = c.function || c;
                    let args = fn.arguments ?? {};
                    if (typeof args === "string") { try { args = JSON.parse(args); } catch (e) { args = {}; } }
                    return { id: c.id || ("call_" + (fn.name || "tool")), type: "function",
                             function: { name: fn.name || "", arguments: args } };
                });
            }
            if (m.role === "tool") {
                out.tool_call_id = m.tool_call_id || "";
                out.name = m.name || "";
            }
            return out;
        });
    }

    // ---------------------------------------------------------- Ollama local (con herramientas si el modelo las soporta)
    function _sendLocal(st): void {
        if (!st || st.finished) return;
        st.acc = "";
        st.text = "";
        st.calls = [];
        st.error = "";
        st.done = false;
        const x = new XMLHttpRequest();
        st.xhr = x;
        root._xhr = x;
        let seen = 0;
        const consume = (final) => {
            const t = x.responseText || "";
            const end = final ? t.length : t.lastIndexOf("\n");
            if (end <= seen) return;
            const chunk = t.substring(seen, end);
            seen = end + (final ? 0 : 1);
            for (const line of chunk.split("\n")) {
                if (!line.trim()) continue;
                try {
                    const j = JSON.parse(line);
                    if (j.message?.content) {
                        st.acc += j.message.content;
                        if (st.onDelta) st.onDelta(st.acc);
                    }
                    if (Array.isArray(j.message?.tool_calls)) {
                        for (const tc of j.message.tool_calls) {
                            const fn = tc.function || tc;
                            let args = fn.arguments ?? {};
                            if (typeof args === "string") { try { args = JSON.parse(args); } catch (e) { args = {}; } }
                            const name = String(fn.name || "").trim();
                            if (name) st.calls.push({ id: "call_" + st.rounds + "_" + st.calls.length, name: name, arguments: args });
                        }
                    }
                    if (j.error) st.error = String(j.error);
                } catch (e) {}
            }
        };
        x.onreadystatechange = () => {
            if (root._cloud !== st || st.finished || st.xhr !== x) return;
            if (x.readyState === XMLHttpRequest.LOADING) consume(false);
            if (x.readyState === XMLHttpRequest.DONE) {
                consume(true);
                st.xhr = null;
                root._xhr = null;
                if (x.status !== 200) {
                    if (!st.acc && !st.error) st.error = I18n.t("No pude conectarme con la IA. ¿Está encendido el servicio de Ollama?");
                    if (st.useTools && !st.acc && !st.calls.length && /tool|herramienta/i.test(st.error)) {
                        st.useTools = false;
                        Qt.callLater(() => { if (root._cloud === st && !st.finished) root._sendLocal(st); });
                        return;
                    }
                    root.check();
                }
                st.text = st.acc;
                if (st.calls.length && root._runTools(st, st.calls)) return;
                root._cloudFinish(st.error, false);
            }
        };
        const msgs = [{ role: "system", content: (st.useTools ? root.localToolPrompt : root.systemPrompt) + (st.extra ? "\n\n" + st.extra : "") }];
        if (st.useTools) {
            for (const ex of root.localToolExamples) msgs.push(ex);
        } else {
            msgs.push.apply(msgs, root.examples);
        }
        msgs.push.apply(msgs, st.history);
        const payloadMsgs = st.useTools ? root._ollamaMessages(msgs) : msgs;
        const body = {
            model: root.model,
            stream: true,
            think: false,
            keep_alive: "2m",
            options: { temperature: st.useTools ? 0.15 : 0.5, num_thread: root._threads },
            messages: payloadMsgs
        };
        if (st.useTools) {
            body.tools = root.tools.map(t => ({
                type: "function",
                function: { name: t.name, description: t.description, parameters: t.parameters }
            }));
        }
        x.open("POST", host + "/api/chat");
        x.setRequestHeader("Content-Type", "application/json");
        x.send(JSON.stringify(body));
    }

    // ---------------------------------------------------------- API común
    function stop(): void {
        const st = root._cloud;
        if (st) {
            st.finished = true;
            root._cloud = null;
            root._cloudPending = "";
            if (st.xhr) { try { st.xhr.abort(); } catch (e) {} st.xhr = null; }
            if (cloudChat.running) cloudChat.running = false;
            root._xhr = null;
            root._cancelChat = null;
            root.busy = false;
            if (st.onDone) st.onDone("", I18n.t("Respuesta cancelada."), true);
            return;
        }
        if (root._xhr) { try { root._xhr.abort(); } catch (e) {} root._xhr = null; }
        if (root._cancelChat) {
            const cancel = root._cancelChat;
            root._cancelChat = null;
            cancel();
        }
        root.busy = false;
    }

    // Conversa con el modelo: history = [{ role: user|assistant, content }].
    // onDelta(textoAcumulado) mientras llega la respuesta; onDone(textoFinal, error, cancelado).
    // extra: datos del momento (apps y juegos instalados…) que se suman a las instrucciones
    function chat(history: var, onDelta: var, onDone: var, extra: string): void {
        if (busy) { onDone("", I18n.t("La IA todavía está respondiendo."), false); return; }
        if (cloud) {
            if (status !== "ready") { onDone("", I18n.t("La IA no está lista."), false); return; }
            _startCloud(history, onDelta, onDone, extra);
            return;
        }
        if (status !== "ready") { onDone("", I18n.t("La IA no está lista."), false); return; }
        busy = true;
        _cloud = {
            local: true, useTools: root.localToolModel && !!root.toolRunner,
            history: history.map(m => ({ role: m.role, content: m.content || "" })),
            extra: extra || "",
            onDelta: onDelta,
            onDone: onDone,
            rounds: 0, acc: "", text: "", calls: [], error: "", done: false, finished: false,
            pending: 0, toolMsgs: [], xhr: null
        };
        _sendLocal(_cloud);
    }
}
