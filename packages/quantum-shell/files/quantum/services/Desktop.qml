pragma Singleton

import QtQuick
import Qt.labs.folderlistmodel
import Quickshell
import Quickshell.Io

// Íconos del escritorio, como en Windows: lo que hay en la carpeta Escritorio (archivos, carpetas y accesos
// directos .desktop) más la Papelera. Cada ícono recuerda su casilla (se pueden arrastrar).
Singleton {
    id: root

    readonly property string home: Quickshell.env("HOME")
    property string dir: ""
    readonly property alias files: folder
    readonly property bool enabled: Settings.appearance.desktopIcons ?? true

    // carpeta Escritorio según el idioma (xdg-user-dir); si no está configurada, ~/Escritorio
    Process {
        running: true
        command: ["sh", "-c", "xdg-user-dir DESKTOP 2>/dev/null"]
        stdout: StdioCollector {
            onStreamFinished: {
                let d = text.trim();
                if (!d || d === root.home) d = root.home + "/Escritorio";
                root.dir = d;
                Quickshell.execDetached(["mkdir", "-p", d]);
            }
        }
    }

    FolderListModel {
        id: folder
        folder: root.dir ? "file://" + root.dir : ""
        showDirsFirst: true
        showHidden: false
        showDotAndDotDot: false
        sortField: FolderListModel.Name
    }

    // ¿Hay algo en la papelera? (para el ícono lleno o vacío)
    FolderListModel {
        id: trash
        folder: "file://" + root.home + "/.local/share/Trash/files"
        showHidden: true
        showDotAndDotDot: false
    }
    readonly property bool trashFull: trash.count > 0

    // ------------------------------------------------------------ casillas guardadas
    FileView {
        id: posFile
        path: root.home + "/.config/quantum/desktop-icons.json"
        printErrors: false
        onAdapterUpdated: writeAdapter()
        JsonAdapter {
            id: pos
            property var slots: ({})        // nombre → [columna, fila]
        }
    }

    // Casilla de cada ícono: la guardada si está libre; si no, la siguiente libre (de arriba abajo, columna por
    // columna, como en Windows). La Papelera va primero.
    function layout(rows: int): var {
        rows = Math.max(1, rows);
        const names = ["\u0001papelera"];
        for (let i = 0; i < folder.count; i++) names.push(folder.get(i, "fileName"));
        const saved = pos.slots ?? {};
        const used = {}, out = {};
        for (const n of names) {
            const s = saved[n];
            if (s && s[1] < rows && !used[s[0] + "," + s[1]]) { out[n] = s; used[s[0] + "," + s[1]] = true; }
        }
        let k = 0;
        for (const n of names) {
            if (out[n]) continue;
            while (used[Math.floor(k / rows) + "," + (k % rows)]) k++;
            out[n] = [Math.floor(k / rows), k % rows];
            used[out[n][0] + "," + out[n][1]] = true;
        }
        return out;
    }

    // Mover un ícono a otra casilla (si está ocupada, intercambian lugar)
    function move(name: string, col: int, row: int, current: var): void {
        const s = Object.assign({}, current);
        const other = Object.keys(s).find(n => n !== name && s[n][0] === col && s[n][1] === row);
        if (other === "\u0001papelera") return;            // la Papelera no se corre (soltar encima la usa)
        if (other) s[other] = s[name];
        s[name] = [col, row];
        pos.slots = s;
    }

    // ícono según la extensión (los temas de íconos usan nombres de tipo MIME)
    function iconForSuffix(ext: string): string {
        const m = {
            pdf: "application-pdf", txt: "text-x-generic", md: "text-x-generic", log: "text-x-generic",
            doc: "x-office-document", docx: "x-office-document", odt: "x-office-document", rtf: "x-office-document",
            xls: "x-office-spreadsheet", xlsx: "x-office-spreadsheet", ods: "x-office-spreadsheet", csv: "x-office-spreadsheet",
            ppt: "x-office-presentation", pptx: "x-office-presentation", odp: "x-office-presentation",
            mp3: "audio-x-generic", wav: "audio-x-generic", flac: "audio-x-generic", ogg: "audio-x-generic", m4a: "audio-x-generic",
            mp4: "video-x-generic", mkv: "video-x-generic", webm: "video-x-generic", avi: "video-x-generic", mov: "video-x-generic",
            zip: "package-x-generic", rar: "package-x-generic", "7z": "package-x-generic", gz: "package-x-generic",
            xz: "package-x-generic", zst: "package-x-generic", tar: "package-x-generic",
            exe: "application-x-ms-dos-executable", msi: "application-x-msi", iso: "application-x-cd-image",
            sh: "application-x-shellscript", py: "text-x-python", html: "text-html", svg: "image-svg+xml",
            appimage: "application-x-executable", deb: "application-x-deb", apk: "application-vnd.android.package-archive"
        };
        return m[ext] ?? "text-x-generic";
    }

    // Ordenar: todos vuelven a su lugar automático (columna por columna)
    function resetPositions(): void { pos.slots = ({}); }

    // Mover varios a la vez (la selección): todos se corren lo mismo. Los íconos que estaban en esas casillas
    // pierden su lugar guardado y se acomodan solos en la siguiente libre.
    function moveMany(names: var, dc: int, dr: int, current: var, cols: int, rows: int): void {
        const s = Object.assign({}, current);
        const moving = {};
        for (const n of names) moving[n] = true;
        const targets = {};
        const tr = s["\u0001papelera"];
        for (const n of names) {
            const c = Math.max(0, Math.min(cols - 1, s[n][0] + dc)), r = Math.max(0, Math.min(rows - 1, s[n][1] + dr));
            if (n !== "\u0001papelera" && tr && tr[0] === c && tr[1] === r) { targets[s[n][0] + "," + s[n][1]] = true; continue; }   // no pisa la Papelera
            targets[c + "," + r] = true;
            s[n] = [c, r];
        }
        for (const n of Object.keys(s)) if (!moving[n] && targets[s[n][0] + "," + s[n][1]]) delete s[n];
        pos.slots = s;
    }

    // Ordenar por nombre, tamaño, tipo o fecha (como «Ordenar por» de Windows): la Papelera primero
    function sortBy(field: string): void {
        const items = [];
        for (let i = 0; i < folder.count; i++)
            items.push({ n: folder.get(i, "fileName"), dir: folder.get(i, "fileIsDir"), size: folder.get(i, "fileSize") ?? 0,
                         mod: folder.get(i, "fileModified") ?? 0, ext: (folder.get(i, "fileName").split(".").pop() || "").toLowerCase() });
        const cmp = {
            name: (a, b) => a.n.localeCompare(b.n, I18n.lang),
            size: (a, b) => (b.size - a.size) || a.n.localeCompare(b.n),
            type: (a, b) => (b.dir - a.dir) || a.ext.localeCompare(b.ext) || a.n.localeCompare(b.n),
            date: (a, b) => (new Date(b.mod) - new Date(a.mod)) || a.n.localeCompare(b.n)
        }[field] ?? ((a, b) => a.n.localeCompare(b.n));
        items.sort((a, b) => (field === "name" ? (b.dir - a.dir) : 0) || cmp(a, b));
        sortRows = Math.max(1, sortRows);
        const s = { "\u0001papelera": [0, 0] };
        items.forEach((it, k) => { const j = k + 1; s[it.n] = [Math.floor(j / sortRows), j % sortRows]; });
        pos.slots = s;
    }
    property int sortRows: 8                 // filas que caben (lo actualiza la ventana del escritorio)

    // ------------------------------------------------------------ recibir archivos (arrastrar y soltar)
    // Copia o mueve `paths` a `dest` (el Escritorio o una carpeta). Si ya hay uno con ese nombre, se llama
    // «nombre (2).ext», como en Windows. Si `dest` es el Escritorio, quedan en la casilla donde se soltaron.
    function receive(paths: var, dest: string, copy: bool, col: int, row: int, current: var, cols: int, rows: int): void {
        const taken = {};
        for (let i = 0; i < folder.count; i++) taken[folder.get(i, "fileName")] = true;
        const pairs = [], names = [];
        for (const src of paths) {
            const base = src.substring(src.lastIndexOf("/") + 1);
            if (!base || src === dest || dest.startsWith(src + "/")) continue;      // ni una carpeta dentro de sí misma
            const from = src.substring(0, src.lastIndexOf("/"));
            if (from === dest && !copy) continue;                                    // ya está aquí
            let name = base;
            if (dest === root.dir) {
                const dot = base.lastIndexOf(".") > 0 ? base.lastIndexOf(".") : base.length;
                for (let n = 2; taken[name]; n++) name = base.substring(0, dot) + " (" + n + ")" + base.substring(dot);
                taken[name] = true; names.push(name);
            }
            pairs.push(src, dest + "/" + name);
        }
        if (!pairs.length) return;
        // en otra carpeta no se sobrescribe nada: si existe, se agrega « (2)» igual que aquí (lo resuelve el script)
        Quickshell.execDetached(["sh", "-c",
            "op=\"$1\"; shift; while [ $# -ge 2 ]; do s=\"$1\"; d=\"$2\"; shift 2; " +
            "if [ -e \"$d\" ]; then p=\"${d%/*}\"; f=\"${d##*/}\"; b=\"${f%.*}\"; e=\"\"; " +
            "if [ -n \"$b\" ] && [ \"$b\" != \"$f\" ]; then e=\".${f##*.}\"; else b=\"$f\"; fi; n=2; " +
            "while [ -e \"$p/$b ($n)$e\" ]; do n=$((n+1)); done; d=\"$p/$b ($n)$e\"; fi; " +
            "if [ \"$op\" = cp ]; then cp -a -- \"$s\" \"$d\"; else mv -- \"$s\" \"$d\"; fi; done",
            "sh", copy ? "cp" : "mv"].concat(pairs));
        if (dest === root.dir && col >= 0) placeAt(names, col, row, current, cols, rows);
    }
    // Deja `names` desde la casilla (col, fila) hacia abajo y luego a la derecha, saltando las ocupadas
    function placeAt(names: var, col: int, row: int, current: var, cols: int, rows: int): void {
        const s = Object.assign({}, current), used = {};
        for (const n of Object.keys(s)) if (!names.includes(n)) used[s[n][0] + "," + s[n][1]] = true;
        let k = Math.max(0, col) * rows + Math.max(0, Math.min(rows - 1, row));
        for (const n of names) {
            while (used[Math.floor(k / rows) + "," + (k % rows)] && k < cols * rows * 4) k++;
            s[n] = [Math.floor(k / rows), k % rows]; used[s[n][0] + "," + s[n][1]] = true; k++;
        }
        pos.slots = s;
    }

    // ------------------------------------------------------------ acciones
    function open(path: string, isDesktopFile: bool): void {
        if (path === "trash") Quickshell.execDetached(["quantum-files", "quantum:trash"]);
        else if (isDesktopFile && Apps.ghostRelaunch(path.split("/").pop())) return;
        else if (isDesktopFile) Quickshell.execDetached(["gio", "launch", path]);
        else Quickshell.execDetached(["xdg-open", path]);
    }
    function showInFiles(path: string): void { Quickshell.execDetached(["quantum-files", path.substring(0, path.lastIndexOf("/"))]); }
    function toTrash(path: string): void { Quickshell.execDetached(["gio", "trash", path]); }
    function emptyTrash(): void { Quickshell.execDetached(["gio", "trash", "--empty"]); }
    function newTextFile(): void {
        Quickshell.execDetached(["sh", "-c", "b=\"$2\"; d=\"$1/$b.txt\"; n=2; while [ -e \"$d\" ]; do d=\"$1/$b ($n).txt\"; n=$((n+1)); done; : > \"$d\"", "sh", root.dir, I18n.t("Nuevo documento de texto")]);
    }
    function openTerminal(): void { Quickshell.execDetached(["kitty", "--directory", root.dir]); }
    function newFolder(): void {
        Quickshell.execDetached(["sh", "-c", "d=\"$1/Nueva carpeta\"; n=2; while [ -e \"$d\" ]; do d=\"$1/Nueva carpeta ($n)\"; n=$((n+1)); done; mkdir \"$d\"", "sh", root.dir]);
    }
    // Anclar una app al escritorio: copia su .desktop (desde donde esté instalada)
    function pinApp(id: string): void {
        Quickshell.execDetached(["sh", "-c",
            "id=\"$1\"; dest=\"$2\"; mkdir -p \"$dest\"; " +
            "for d in \"$HOME/.local/share/applications\" \"$HOME/.local/share/flatpak/exports/share/applications\" " +
            "/var/lib/flatpak/exports/share/applications /usr/local/share/applications /usr/share/applications; do " +
            "f=\"$d/${id%.desktop}.desktop\"; if [ -f \"$f\" ]; then b=\"$(basename \"$f\")\"; " +
            // se copia a un archivo oculto y se renombra: así aparece completo de una vez
            "cp -L \"$f\" \"$dest/.$b.tmp\" && chmod +x \"$dest/.$b.tmp\" && mv -f \"$dest/.$b.tmp\" \"$dest/$b\"; " +
            "gio set \"$dest/$b\" metadata::trusted true 2>/dev/null; exit 0; fi; done; exit 1",
            "sh", id, root.dir]);
    }
}
