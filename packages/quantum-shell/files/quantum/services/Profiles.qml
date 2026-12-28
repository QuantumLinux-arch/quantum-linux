pragma Singleton

import QtQuick
import Quickshell
import qs.services

// Perfiles: «¿para qué vas a usar tu PC?». Un perfil es qué tipo de PC es (se elige una vez, en la bienvenida
// o en Personalizar → Perfil); no confundir con los Modos (lo que haces ahora) ni con los estilos (cómo se ve).
// El perfil deja preseleccionados el estilo y el shell (la bienvenida los muestra en los pasos siguientes) y, al
// aplicarse, ajusta lo que el estilo no cubre: el control de Rendimiento en la barra, Fotón anclado, los widgets,
// el fondo y las apps que faltan (con quantum-profile, en una terminal para ver el avance).
Singleton {
    id: root

    readonly property string wallDir: Quickshell.env("QUANTUM_WALLPAPERS") || "/usr/share/backgrounds/quantum"
    readonly property string current: Settings.ui.profile || "full"

    readonly property var list: [
        { id: "work", name: I18n.t("Trabajo y estudio"), tag: I18n.t("Liviano"), icon: "work",
          desc: I18n.t("Sin distracciones, para clases, tareas y oficina."),
          items: [I18n.t("Escritorio liviano, fondo fijo"), I18n.t("Modo Concentración a un clic"), I18n.t("LibreOffice y apps de oficina")],
          look: "windows", shell: "caelestial", wallpaper: wallDir + "/orbita.png", perf: false, pin: "", widgets: false,
          animations: "fast" },
        { id: "gaming", name: I18n.t("Gaming"), tag: I18n.t("Máximo rendimiento"), icon: "sports_esports",
          desc: I18n.t("Todo listo para jugar, con tus juegos a mano."),
          items: [I18n.t("Fotón, gamemode y MangoHud"), I18n.t("Núcleo para juegos (CachyOS)"), I18n.t("Rendimiento desde la barra")],
          look: "quantum", shell: "caelestial", wallpaper: "", perf: true, pin: "foton", widgets: false, animations: "" },
        { id: "full", name: I18n.t("Completo"), tag: I18n.t("Recomendado"), icon: "auto_awesome",
          desc: I18n.t("Efectos, widgets y todas las opciones."),
          items: [I18n.t("Efectos y widgets"), I18n.t("Juegos y oficina listos"), I18n.t("Todo para personalizar")],
          look: "quantum", shell: "caelestial", wallpaper: wallDir + "/pulsar.jpg", perf: false, pin: "", widgets: true,
          animations: "" },
    ]
    function get(id: string): var { return list.find(p => p.id === id) ?? null; }

    // Lo que el estilo no cubre. withApps: instalar las apps que faltan (la bienvenida y Personalizar lo piden).
    // keepLook: desde la bienvenida la persona ya eligió su fondo y su estilo; el perfil no los pisa al terminar
    function applyExtras(id: string, withApps: bool, keepLook: bool): void {
        const p = get(id);
        if (!p) return;
        const ch = { ui: { profile: id }, dock: { showPerf: p.perf } };
        if (p.wallpaper && !keepLook) ch.appearance = { wallpaper: p.wallpaper };
        if (p.widgets && (Settings.appearance.desktopWidgets ?? []).length === 0)
            ch.appearance = Object.assign(ch.appearance ?? {}, { desktopWidgets: [
                { id: "clock1", type: "clock", x: 0.5, y: 0.06, text: "" },
                { id: "weather1", type: "weather", x: 0.97, y: 0.06, text: "" }] });
        if (p.animations && !keepLook) ch.windows = { animations: p.animations };
        Settings.setMany(ch);
        const pins = Settings.dock.pinned ?? [];
        if (p.pin && !pins.includes(p.pin)) Settings.setPinned(pins.concat([p.pin]));
        if (withApps) Quickshell.execDetached(["quantum-profile", "apps", id]);
    }

    // Personalizar → Perfil: el estilo, el shell y los extras de una vez
    function apply(id: string): void {
        const p = get(id);
        if (!p) return;
        if (Settings.ui.shell !== p.shell) Serp.choose(p.shell, false, false);
        // los mismos valores que los estilos «Windows» y «Quantum» de la bienvenida
        if (p.look === "windows")
            Settings.applyStyle("clasico", { appearance: { accent: "#2F7BFF", panelOpacity: 0.95 }, layout: { style: "single", launcher: "windows" },
                                             dock: { floating: false, align: "left" }, windows: { corners: "sharp", animations: "fast" } });
        else
            Settings.applyStyle("quantum", { appearance: { dynamicColors: true } });
        applyExtras(id, true);
    }
}
