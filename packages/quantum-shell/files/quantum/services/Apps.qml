pragma Singleton

import QtQuick
import Quickshell

// Lista de apps y búsqueda tolerante (sin tildes, por nombre, descripción y palabras clave).
Singleton {
    id: root

    property var lastLaunch: ({})
    property int launchCooldown: 500

    // Ventanas abiertas de una app (mismo criterio que la barra de tareas)
    function windowsOf(id: string): var {
        if (!id) return [];
        return Wm.windows.filter(w => (DesktopEntries.heuristicLookup(w.appId)?.id ?? w.appId) === id);
    }
    // Lanzamientos de apps que ya tenían ventana: si no aparece una nueva, se activa la que había
    property var pending: []
    Timer {
        id: focusCheck
        interval: 2000
        onTriggered: {
            const list = root.pending;
            root.pending = [];
            for (const p of list) {
                const now = root.windowsOf(p.id);
                if (now.some(w => p.before.indexOf(w) < 0)) continue;     // abrió una ventana nueva: nada que hacer
                const old = now.filter(w => p.before.indexOf(w) >= 0);
                if (old.length) old[old.length - 1].activate();
            }
        }
    }

    readonly property var all: DesktopEntries.applications.values
        .filter(a => !a.noDisplay && !hiddenAndroid(a.id) && !(Settings.ui.hiddenApps ?? []).includes(a.id))
        .slice()
        .sort((a, b) => a.name.localeCompare(b.name, "es"))

    // Waydroid agrega «Waydroid» y las apps de sistema de Android (Ajustes, Galería…): se ven en Andrómeda
    function hiddenAndroid(id: string): bool {
        const i = (id ?? "").toLowerCase();
        return i === "waydroid" || i === "waydroid.desktop" || /^waydroid\.(com\.android\.|org\.lineageos\.|com\.google\.android\.|org\.chromium\.)/.test(i);
    }

    // «Quitar del menú» (clic derecho en el menú Inicio): la app sigue instalada, solo no aparece
    function hide(id: string): void {
        const l = (Settings.ui.hiddenApps ?? []).slice();
        if (!l.includes(id)) { l.push(id); Settings.setUi("hiddenApps", l); }
    }
    function unhideAll(): void { Settings.setUi("hiddenApps", []); }

    function normalize(s: string): string {
        return (s ?? "").normalize("NFD").replace(/[\u0300-\u036f]/g, "").toLowerCase();
    }

    // textos ya normalizados (antes se normalizaba todo en cada tecla: lento con muchas apps)
    readonly property var index: all.map(a => ({
        app: a, name: normalize(a.name), words: normalize(a.name).split(/\s+/),
        extra: normalize(a.genericName) + " " + normalize(a.keywords), more: normalize(a.comment) + " " + normalize(a.categories)
    }))

    function search(query: string): var {
        const q = normalize(query.trim());
        if (!q)
            return all;
        const scored = [];
        for (let i = 0; i < index.length; i++) {
            const e = index[i];
            let score = -1;
            if (e.name.startsWith(q))
                score = 0;
            else if (e.words.length > 1 && e.words.some(w => w.startsWith(q)))
                score = 1;
            else if (e.name.includes(q))
                score = 2;
            else if (e.extra.includes(q))
                score = 3;
            else if (e.more.includes(q))
                score = 4;
            if (score >= 0)
                scored.push({ app: e.app, score: score, name: e.name });
        }
        scored.sort((a, b) => a.score !== b.score ? a.score - b.score : a.name < b.name ? -1 : a.name > b.name ? 1 : 0);
        return scored.map(x => x.app);
    }

    // Apps que al cerrarse pueden dejar un proceso escondido, sin ventana: después ya no abren (se le entrega el
    // pedido a ese proceso fantasma). Reporte #15 (OnlyOffice). Si no hay ninguna ventana suya, se cierra y se abre.
    readonly property var ghostProne: ({ "org.onlyoffice.desktopeditors": ["onlyoffice", "desktopeditors"] })
    function ghostRelaunch(id: string): bool {
        const k = (id ?? "").replace(/\.desktop$/, "");
        const marks = root.ghostProne[k];
        if (!marks) return false;
        const open = Wm.windows.some(w => { const a = (w.appId ?? "").toLowerCase(); return marks.some(m => a.indexOf(m) >= 0); });
        if (open) return false;
        Quickshell.execDetached(["sh", "-c", "flatpak kill \"$1\" 2>/dev/null; sleep 0.8; exec flatpak run \"$1\"", "sh", k]);
        return true;
    }

    function launch(app: DesktopEntry): void {
        if (!app)
            return;
        const key = app.id || app.name || "";
        const now = Date.now();
        if (key && root.lastLaunch[key] && (now - root.lastLaunch[key]) < root.launchCooldown)
            return;
        root.lastLaunch[key] = now;
        if (ghostRelaunch(app.id)) return;
        // Apps de una sola instancia (GTK, Electron, Archivos…): si ya estaban abiertas, el pedido le llega a la
        // ventana existente, pero Wayfire no la trae al frente (no hay token de activación) y si estaba en otro
        // escritorio de Nimbus o minimizada «no abre» (#76, #63, #96). Si en 2 s no aparece una ventana nueva,
        // la traemos nosotros: activate() cambia de escritorio y la restaura.
        const before = root.windowsOf(app.id);
        if (before.length) {
            root.pending = root.pending.concat([{ id: app.id, before: before }]);
            focusCheck.restart();
        }
        if (app.runInTerminal) {
            if (app.command && app.command.length > 0)
                Quickshell.execDetached(["kitty", "-e", ...app.command]);
            else
                Quickshell.execDetached(["kitty", "-e", app.exec || ""]);
        } else {
            try {
                app.execute();
            } catch (e) {
                if (app.command && app.command.length > 0)
                    Quickshell.execDetached(app.command);
                else if (app.exec)
                    Quickshell.execDetached(app.exec.split(/\s+/));
            }
        }
    }
}
