pragma Singleton

import QtQuick
import Quickshell
import Quickshell.Io
import qs.services

// Modos, como en el celular: cada uno cambia varias cosas a la vez (no molestar, luz nocturna, modo oscuro,
// sonidos, animaciones, barra que se esconde). Al desactivarlo, todo vuelve a como estaba.
// Un campo en null = «no lo cambia». Los modos propios se guardan en Settings.ui.customModes.
Singleton {
    id: root

    readonly property var builtins: [
        { id: "relax", name: I18n.t("Relajación"), icon: "spa", builtin: true,
          dnd: true, nightLight: true, dark: null, sounds: false, animations: "smooth", autohide: null },
        { id: "focus", name: I18n.t("Concentración"), icon: "center_focus_strong", builtin: true,
          dnd: true, nightLight: null, dark: null, sounds: null, animations: "fast", autohide: true },
        { id: "night", name: I18n.t("Noche"), icon: "bedtime", builtin: true,
          dnd: null, nightLight: true, dark: true, sounds: null, animations: null, autohide: null }
    ]
    readonly property var custom: Array.isArray(Settings.ui.customModes) ? Settings.ui.customModes.filter(m => m && m.id) : []
    readonly property var all: builtins.concat(custom)
    readonly property string activeId: Settings.ui.activeMode ?? ""
    readonly property var active: all.find(m => m.id === activeId) ?? null

    // dónde vive cada cosa en los ajustes
    function snapshot(): var {
        return { dnd: Settings.notifications.dnd, nightLight: Settings.display.nightLight, dark: Settings.appearance.mode === "dark",
                 sounds: Settings.sounds.enabled, animations: Settings.windows.animations, autohide: Settings.dock.autohide };
    }
    function patch(m: var): var {
        const p = { ui: { activeMode: m.id } };
        const put = (sec, k, v) => { p[sec] = p[sec] ?? {}; p[sec][k] = v; };
        if (m.dnd !== null && m.dnd !== undefined) put("notifications", "dnd", m.dnd);
        if (m.nightLight !== null && m.nightLight !== undefined) put("display", "nightLight", m.nightLight);
        if (m.dark !== null && m.dark !== undefined) put("appearance", "mode", m.dark ? "dark" : "light");
        if (m.sounds !== null && m.sounds !== undefined) put("sounds", "enabled", m.sounds);
        if (m.animations) put("windows", "animations", m.animations);
        if (m.autohide !== null && m.autohide !== undefined) put("dock", "autohide", m.autohide);
        return p;
    }
    function restorePatch(): var {
        const b = Settings.ui.modeBefore ?? {};
        return patch({ id: "", dnd: b.dnd ?? null, nightLight: b.nightLight ?? null, dark: b.dark ?? null,
                       sounds: b.sounds ?? null, animations: b.animations ?? null, autohide: b.autohide ?? null });
    }
    function activate(id: string): void {
        const m = all.find(x => x.id === id);
        if (!m) return;
        // si ya había otro activo: primero se deshace (lo de antes es lo de antes del primero)
        const before = activeId ? (Settings.ui.modeBefore ?? {}) : snapshot();
        const p = activeId ? restorePatch() : {};
        const n = patch(m);
        for (const sec of Object.keys(n)) p[sec] = Object.assign(p[sec] ?? {}, n[sec]);
        p.ui.lastMode = id;
        Settings.setUi("modeBefore", before);       // aparte: setMany mezcla objetos en vez de reemplazarlos
        Settings.setMany(p);
        Sounds.play("toggle-on");
    }
    function deactivate(): void {
        if (!activeId) return;
        Settings.setMany(restorePatch());
        Settings.setUi("modeBefore", ({}));
        Sounds.play("toggle-off");
    }
    function toggle(id: string): void { if (activeId === id) deactivate(); else activate(id); }
    // el botón del panel rápido: apaga el activo o enciende el último que se usó
    function quickToggle(): void { if (activeId) deactivate(); else activate(all.some(m => m.id === Settings.ui.lastMode) ? Settings.ui.lastMode : "relax"); }
    // qué cambia (para mostrarlo)
    function summary(m: var): string {
        const p = [];
        if (m.dnd === true) p.push(I18n.t("no molestar"));
        if (m.nightLight === true) p.push(I18n.t("luz nocturna"));
        if (m.dark === true) p.push(I18n.t("modo oscuro")); else if (m.dark === false) p.push(I18n.t("modo claro"));
        if (m.sounds === false) p.push(I18n.t("sin sonidos")); else if (m.sounds === true) p.push(I18n.t("con sonidos"));
        if (m.animations === "smooth") p.push(I18n.t("animaciones suaves")); else if (m.animations === "fast") p.push(I18n.t("animaciones rápidas"));
        else if (m.animations === "none") p.push(I18n.t("sin animaciones"));
        if (m.autohide === true) p.push(I18n.t("barra que se esconde"));
        const t = p.join(" · ");
        return t ? t.charAt(0).toUpperCase() + t.slice(1) : I18n.t("No cambia nada todavía");
    }

    // modos propios
    function save(m: var): void {
        const list = custom.filter(x => x.id !== m.id);
        list.push(m);
        Settings.setUi("customModes", list);
    }
    function remove(id: string): void {
        if (activeId === id) deactivate();
        Settings.setUi("customModes", custom.filter(x => x.id !== id));
    }
    function newMode(): var {
        return { id: "m" + Date.now(), name: I18n.t("Mi modo"), icon: "tune", builtin: false,
                 dnd: true, nightLight: null, dark: null, sounds: null, animations: null, autohide: null };
    }

    IpcHandler {
        target: "modes"
        function toggle(id: string): void { root.toggle(id); }
        function off(): void { root.deactivate(); }
        function quick(): void { root.quickToggle(); }
    }
}
