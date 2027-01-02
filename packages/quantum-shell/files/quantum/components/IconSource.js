.pragma library
.import Quickshell as QS

function resolve(name, fallback) {
    const source = String(name ?? "").trim();
    const themed = source.startsWith("image://icon/");
    const icon = themed ? source.slice(13).trim() : source;
    if (icon.startsWith("/"))
        return "file://" + encodeURI(icon).replace(/#/g, "%23").replace(/\?/g, "%3F");
    if (!themed && /^(?:file:\/\/\/|qrc:\/|https?:\/\/|image:\/\/[^/]+\/)[^\s?#]/.test(icon)) return icon;
    const key = themed ? icon.split("?")[0].trim() : icon;
    if (key && !/[/\\:\x00-\x1f]/.test(key)) {
        // Las URLs de la bandeja pueden incluir la ruta de un tema privado.
        if (themed) return source;
        const path = QS.Quickshell.iconPath(icon, true);
        if (path) return path;
    }
    const other = String(fallback ?? "").trim();
    return other && other !== icon ? resolve(other, "") : "";
}
