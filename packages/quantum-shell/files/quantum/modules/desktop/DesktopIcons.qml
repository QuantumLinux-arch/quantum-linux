import QtQuick
import Quickshell
import Quickshell.Io
import Quickshell.Wayland
import Quickshell.Widgets
import QtQuick.Effects
import qs.services
import qs.components

// Escritorio como en Windows: íconos (clic selecciona, Ctrl+clic suma, doble clic abre), cuadro de selección celeste
// al arrastrar sobre el escritorio vacío, mover varios íconos a la vez y el menú del clic derecho (Ver, Ordenar por,
// Actualizar, Nuevo…). También los widgets. Va encima del fondo y debajo de las ventanas.
PanelWindow {
    id: win

    screen: Wm.firstScreen
    readonly property bool fsHidden: Wm.fullscreenOn(screen)
    contentItem.opacity: fsHidden ? 0 : 1
    mask: Region { item: win.fsHidden ? null : win.contentItem }
    readonly property var widgets: Settings.appearance.desktopWidgets ?? []
    readonly property var widgetsById: {
        const byId = Object.create(null);
        for (const widget of widgets)
            byId[widget.id] = widget;
        return byId;
    }
    // aunque los íconos estén ocultos, el escritorio sigue recibiendo el clic derecho (para volver a mostrarlos)
    visible: Desktop.dir !== "" || widgets.length > 0
    WlrLayershell.namespace: "quantum-desktop-icons"
    WlrLayershell.layer: WlrLayer.Bottom
    // las notas necesitan teclado: se le da al escritorio solo al hacer clic en él
    WlrLayershell.keyboardFocus: !fsHidden && widgets.some(x => x.type === "notes") ? WlrKeyboardFocus.OnDemand : WlrKeyboardFocus.None
    exclusionMode: ExclusionMode.Normal          // respeta la barra y el dock
    anchors { top: true; bottom: true; left: true; right: true }
    color: "transparent"

    // tamaño de los íconos (Ver › grandes / medianos / pequeños)
    readonly property string iconSize: Settings.appearance.desktopIconSize ?? "medium"
    readonly property var sizes: ({ small: [78, 92, 32], medium: [96, 108, 48], large: [124, 142, 72] })
    readonly property int cellW: (sizes[iconSize] ?? sizes.medium)[0]
    readonly property int cellH: (sizes[iconSize] ?? sizes.medium)[1]
    readonly property int iconPx: (sizes[iconSize] ?? sizes.medium)[2]
    readonly property int pad: 14
    readonly property int rows: Math.max(1, Math.floor((height - 2 * pad) / cellH))
    readonly property int cols: Math.max(1, Math.floor((width - 2 * pad) / cellW))
    // se recalcula cuando cambian los archivos o las casillas guardadas
    property var slots: ({})
    function relayout(): void { Desktop.sortRows = rows; slots = Desktop.layout(rows); }
    onRowsChanged: relayout()
    Connections { target: Desktop.files; function onCountChanged() { win.relayout(); } }
    Connections { target: Desktop; function onDirChanged() { win.relayout(); } }
    Timer { interval: 400; running: true; onTriggered: win.relayout() }   // la carpeta termina de leerse

    // ------------------------------------------------------------ selección (varios íconos)
    property var sel: ({})                       // nombre → true
    readonly property var selKeys: Object.keys(sel)
    function isSel(k: string): bool { return sel[k] === true; }
    function selectOnly(k: string): void { const o = {}; o[k] = true; sel = o; }
    function toggleSel(k: string): void { const o = Object.assign({}, sel); if (o[k]) delete o[k]; else o[k] = true; sel = o; }
    function clearSel(): void { sel = ({}); }

    // cuadro de selección (celeste, como en Windows)
    property bool banding: false
    property point bandA: Qt.point(0, 0)
    property point bandB: Qt.point(0, 0)
    property var bandBase: ({})                  // con Ctrl: lo que ya estaba seleccionado
    function bandUpdate(): void {
        const x0 = Math.min(bandA.x, bandB.x), x1 = Math.max(bandA.x, bandB.x);
        const y0 = Math.min(bandA.y, bandB.y), y1 = Math.max(bandA.y, bandB.y);
        const o = Object.assign({}, bandBase);
        for (const k of Object.keys(slots)) {
            if (!Desktop.enabled) continue;
            const ix = pad + slots[k][0] * cellW, iy = pad + slots[k][1] * cellH;
            if (ix + cellW - 8 > x0 && ix + 8 < x1 && iy + cellH - 8 > y0 && iy + 8 < y1) o[k] = true;
        }
        sel = o;
    }

    // arrastre: el ícono que se arrastra y cuánto se movió el mouse desde donde se tomó. Los archivos se arrastran
    // con el arrastre real del sistema (así se pueden soltar en Archivos, el navegador, Discord…); al soltarlos en
    // el mismo escritorio se acomodan en la casilla. La Papelera se mueve solo dentro del escritorio.
    property string dragKey: ""
    property real dragDx: 0
    property real dragDy: 0
    property point dndFrom: Qt.point(0, 0)        // dónde se tomó (coordenadas de la ventana)
    property bool dndOut: false                   // el mouse está sobre otra ventana
    // lo que viene de otra app y pasa por encima: la casilla de destino se marca
    property bool dropHover: false
    property point dropAt: Qt.point(0, 0)
    function endDrag(): void { dragKey = ""; dragDx = 0; dragDy = 0; dndOut = false; }
    function cellAt(x: real, y: real): var {
        return [Math.max(0, Math.min(cols - 1, Math.floor((x - pad) / cellW))), Math.max(0, Math.min(rows - 1, Math.floor((y - pad) / cellH)))];
    }
    // qué ícono hay en una casilla (o "")
    function keyAt(c: int, r: int): string { return Object.keys(slots).find(k => slots[k][0] === c && slots[k][1] === r) ?? ""; }
    function isDirKey(k: string): bool {
        for (let i = 0; i < Desktop.files.count; i++) if (Desktop.files.get(i, "fileName") === k) return Desktop.files.get(i, "fileIsDir");
        return false;
    }
    function pathOf(k: string): string { return Desktop.dir + "/" + k; }
    // rutas de lo que se soltó. Las apps de Qt (Archivos, Dolphin…) mandan los archivos también por el portal de
    // archivos y Qt entrega aquí la clave del portal en vez de las rutas: entonces se le piden al portal (abajo).
    function dropPaths(d: var): var {
        if (d.formats.includes("application/x-quantum-paths"))           // desde Archivos
            return d.getDataAsString("application/x-quantum-paths").split("\n").filter(p => p.startsWith("/"));
        const raw = d.formats.includes("text/uri-list") ? d.getDataAsString("text/uri-list") : d.urls.map(u => u.toString()).join("\n");
        const out = [];
        for (let t of raw.split(/\r?\n/)) { t = t.trim(); if (t.startsWith("file://")) out.push(decodeURIComponent(t.substring(7).replace(/^[^/]+/, ""))); }
        if (!out.length && d.formats.includes("application/vnd.portal.filetransfer")) {
            const key = (d.getDataAsString("application/vnd.portal.filetransfer") || raw).trim();
            if (/^[A-Za-z0-9_-]+$/.test(key)) return key;
        }
        return out;
    }
    property var portalJob: null                  // lo que se hará con los archivos cuando el portal responda
    Process {
        id: portal
        // pruebas: la sesión de pruebas tiene su propio D-Bus sin portal; QUANTUM_PORTAL_BUS apunta al de verdad
        environment: Quickshell.env("QUANTUM_PORTAL_BUS") ? ({ DBUS_SESSION_BUS_ADDRESS: Quickshell.env("QUANTUM_PORTAL_BUS") }) : ({})
        stdout: StdioCollector {
            onStreamFinished: {
                const ps = [], re = /'((?:[^'\\]|\\.)*)'/g;
                let m;
                while ((m = re.exec(text)) !== null) ps.push(m[1].replace(/\\(.)/g, "$1"));
                const j = win.portalJob; win.portalJob = null;
                if (j && ps.length) win.dropFiles(ps, j.under, j.cell, j.ctrl);
            }
        }
    }
    function dropFiles(ps: var, under: string, cell: var, ctrl: bool): void {
        // como en Windows: desde el mismo disco (tu carpeta personal) se mueve; desde otro disco o USB se copia;
        // con Ctrl siempre se copia
        const copy = ctrl || ps.some(p => !p.startsWith(Desktop.home + "/"));
        if (under === trashKey) { for (const p of ps) Desktop.toTrash(p); Sounds.play("whoosh"); }
        else if (under !== "" && isDirKey(under)) Desktop.receive(ps, pathOf(under), copy, -1, -1, slots, cols, rows);
        else Desktop.receive(ps, Desktop.dir, copy, cell[0], cell[1], slots, cols, rows);
    }

    // el objeto que lleva el arrastre real (los archivos como lista de direcciones, igual que el Explorador)
    Item {
        id: dnd
        Drag.dragType: Drag.Automatic
        Drag.supportedActions: Qt.CopyAction | Qt.MoveAction
        Drag.proposedAction: Qt.MoveAction
        Drag.onDragFinished: action => win.endDrag()
    }
    function startDrag(ic: var, px: real, py: real): void {
        const ps = selKeys.length > 1 && isSel(ic.key) ? paths() : [ic.path];
        dndFrom = Qt.point(px, py); dragKey = ic.key; dndOut = false;
        // las rutas también en un formato propio (Archivos lo lee primero y no depende del portal de archivos)
        dnd.Drag.mimeData = { "text/uri-list": ps.map(p => "file://" + encodeURI(p).replace(/#/g, "%23").replace(/\?/g, "%3F")).join("\r\n"),
                              "application/x-quantum-paths": ps.join("\n") };
        dnd.Drag.imageSource = ic.thumb !== "" ? ic.thumb : Icons.src(ic.iconName, "text-x-generic");
        dnd.Drag.imageSourceSize = Qt.size(iconPx, iconPx);
        dnd.Drag.hotSpot = Qt.point(iconPx / 2, iconPx / 2);
        dnd.Drag.active = true;
    }

    // lo que se suelta en el escritorio: del mismo escritorio (acomodar), de otras apps (copiar o mover aquí),
    // sobre una carpeta (adentro) o sobre la Papelera (eliminar)
    DropArea {
        anchors.fill: parent
        z: 40
        enabled: Desktop.enabled && Desktop.dir !== ""
        onEntered: d => { if (!d.hasUrls) { d.accepted = false; return; } win.dndOut = false; win.dropAt = Qt.point(d.x, d.y); win.dropHover = d.source !== dnd; }
        onPositionChanged: d => {
            win.dropAt = Qt.point(d.x, d.y);
            if (d.source === dnd) { win.dragDx = d.x - win.dndFrom.x; win.dragDy = d.y - win.dndFrom.y; }
        }
        onExited: { win.dropHover = false; if (win.dragKey !== "") win.dndOut = true; }
        onDropped: d => {
            win.dropHover = false;
            const cell = win.cellAt(d.x, d.y), under = win.keyAt(cell[0], cell[1]);
            if (d.source === dnd) {                     // desde el mismo escritorio
                win.dragDx = d.x - win.dndFrom.x; win.dragDy = d.y - win.dndFrom.y;
                d.accept(Qt.MoveAction);
                win.dropOwn(under);
                return;
            }
            const ps = win.dropPaths(d), ctrl = (d.modifiers & Qt.ControlModifier) !== 0;
            if (typeof ps === "string") {               // clave del portal: se piden las rutas
                win.portalJob = { under: under, cell: cell, ctrl: ctrl };
                portal.command = ["gdbus", "call", "--session", "--dest", "org.freedesktop.portal.Documents", "--object-path",
                                  "/org/freedesktop/portal/documents", "--method", "org.freedesktop.portal.FileTransfer.RetrieveFiles", ps, "{}"];
                portal.running = true;
            } else if (ps.length) win.dropFiles(ps, under, cell, ctrl);
            else return;
            d.accept(Qt.CopyAction);
        }
    }
    // ------------------------------------------------------------ malla de cristal al arrastrar (3.0)
    // Mientras arrastras algo sobre el escritorio aparece una malla de casillas de cristal alrededor del mouse, que
    // se apaga con la distancia; la casilla donde caerá se ilumina con el degradado de Quantum y lo sigue con un resorte.
    readonly property bool gridOn: Desktop.enabled && ((dragKey !== "" && !dndOut) || dropHover)
    readonly property point gridAt: {
        if (dragKey === trashKey) {
            const t = slots[trashKey] ?? [0, 0];
            return Qt.point(pad + t[0] * cellW + cellW / 2 + dragDx, pad + t[1] * cellH + cellH / 2 + dragDy);
        }
        return dropAt;
    }
    readonly property var gridTarget: {
        const s = dragKey !== "" ? slots[dragKey] : null;
        if (s) return [Math.max(0, Math.min(cols - 1, s[0] + Math.round(dragDx / cellW))), Math.max(0, Math.min(rows - 1, s[1] + Math.round(dragDy / cellH)))];
        return cellAt(dropAt.x, dropAt.y);
    }
    property real gridK: gridOn ? 1 : 0
    Behavior on gridK { NumberAnimation { duration: win.gridOn ? 260 : 380; easing.type: win.gridOn ? Easing.OutCubic : Easing.InOutQuad } }
    Item {
        id: grid
        anchors.fill: parent
        z: -1
        visible: win.gridK > 0.01
        opacity: win.gridK
        readonly property int span: 5                       // casillas a cada lado del mouse
        readonly property int cc: Math.floor((win.gridAt.x - win.pad) / win.cellW)
        readonly property int cr: Math.floor((win.gridAt.y - win.pad) / win.cellH)
        readonly property real reach: win.cellW * 3.1
        Repeater {
            model: grid.visible ? (grid.span * 2 + 1) * (grid.span * 2 + 1) : 0
            Rectangle {
                id: gridCell
                required property int index
                readonly property int c: grid.cc - grid.span + index % (grid.span * 2 + 1)
                readonly property int r: grid.cr - grid.span + Math.floor(index / (grid.span * 2 + 1))
                readonly property real cx: win.pad + (c + 0.5) * win.cellW
                readonly property real cy: win.pad + (r + 0.5) * win.cellH
                readonly property real d: Math.hypot(cx - win.gridAt.x, cy - win.gridAt.y)
                readonly property real lin: Math.max(0, Math.min(1, 1 - d / grid.reach))
                readonly property real a: lin * lin * (3 - 2 * lin)
                visible: c >= 0 && r >= 0 && c < win.cols && r < win.rows && a > 0.01
                width: win.cellW - 10; height: win.cellH - 10
                x: cx - width / 2; y: cy - height / 2
                radius: 14
                scale: 0.9 + 0.1 * a
                color: Qt.rgba(1, 1, 1, 0.035 + 0.06 * a)
                border.width: 1; border.color: Qt.rgba(1, 1, 1, 0.07 + 0.16 * a)
                opacity: a
                // reflejo arriba de cada casilla
                Rectangle {
                    x: 1; y: 1; width: parent.width - 2; height: parent.height * 0.5; radius: parent.radius - 1
                    gradient: Gradient {
                        GradientStop { position: 0; color: Qt.rgba(1, 1, 1, 0.07) }
                        GradientStop { position: 1; color: "transparent" }
                    }
                }
            }
        }
        // la casilla de destino
        Item {
            id: dropCell
            visible: !win.trashHot
            width: win.cellW - 6; height: win.cellH - 6
            x: win.pad + win.gridTarget[0] * win.cellW + 3
            y: win.pad + win.gridTarget[1] * win.cellH + 3
            Behavior on x { enabled: grid.visible; SpringAnimation { spring: 6; damping: 0.42; epsilon: 0.2 } }
            Behavior on y { enabled: grid.visible; SpringAnimation { spring: 6; damping: 0.42; epsilon: 0.2 } }
            RectangularShadow {
                anchors.fill: parent; radius: 16
                blur: 28; spread: 0
                color: Qt.rgba(0.45, 0.42, 1.0, 0.35)
            }
            Rectangle {
                anchors.fill: parent; radius: 16
                gradient: Gradient {
                    orientation: Gradient.Horizontal
                    GradientStop { position: 0; color: Qt.rgba(0.31, 0.85, 1.0, 0.22) }
                    GradientStop { position: 0.5; color: Qt.rgba(0.42, 0.36, 1.0, 0.24) }
                    GradientStop { position: 1; color: Qt.rgba(0.69, 0.30, 1.0, 0.24) }
                }
                border.width: 1.5; border.color: Qt.rgba(0.62, 0.72, 1.0, 0.85)
            }
        }
    }
    // la baldosa de cristal debajo del ícono que llevas (el ícono lo dibuja el arrastre del sistema encima)
    Item {
        z: 46
        visible: win.dragKey !== "" && win.dragKey !== win.trashKey && !win.dndOut && win.gridK > 0.01
        width: win.iconPx + 30; height: win.iconPx + 30
        // Wayfire pone la imagen del arrastre con su esquina en el mouse (no respeta hotSpot): se centra en ella
        x: win.dropAt.x + win.iconPx / 2 - width / 2; y: win.dropAt.y + win.iconPx / 2 - height / 2
        scale: 0.85 + 0.15 * win.gridK
        opacity: win.gridK
        RectangularShadow { anchors.fill: parent; radius: 18; blur: 30; spread: -4; offset.y: 12; color: Qt.rgba(0, 0, 0, 0.45) }
        Rectangle {
            anchors.fill: parent; radius: 18
            gradient: Gradient {
                GradientStop { position: 0; color: Qt.rgba(0.30, 0.33, 0.52, 0.62) }
                GradientStop { position: 1; color: Qt.rgba(0.14, 0.15, 0.26, 0.70) }
            }
            border.width: 1; border.color: Qt.rgba(1, 1, 1, 0.22)
        }
        Rectangle { x: 18; y: 1; width: parent.width - 36; height: 1; color: Qt.rgba(1, 1, 1, 0.35) }
    }
    // soltar los íconos arrastrados dentro del mismo escritorio
    function dropOwn(under: string): void {
        const moving = selKeys.length > 1 && isSel(dragKey) ? selKeys : [dragKey];
        if (trashHot) {
            for (const k of moving) if (k !== trashKey) Desktop.toTrash(pathOf(k));
            Sounds.play("whoosh"); clearSel();
        } else if (under !== "" && !moving.includes(under) && isDirKey(under)) {
            Desktop.receive(moving.filter(k => k !== trashKey).map(k => pathOf(k)), pathOf(under), false, -1, -1, slots, cols, rows);
            clearSel();
        } else {
            const dc = Math.round(dragDx / cellW), dr = Math.round(dragDy / cellH);
            if (moving.length > 1) Desktop.moveMany(moving, dc, dr, slots, cols, rows);
            else { const s = slots[dragKey]; if (s) Desktop.move(dragKey, Math.max(0, Math.min(cols - 1, s[0] + dc)), Math.max(0, Math.min(rows - 1, s[1] + dr)), slots); }
        }
        endDrag();
        relayout();
    }

    // la Papelera: se abre cuando le acercas un archivo arrastrándolo, y al soltarlo encima se elimina
    readonly property string trashKey: "\u0001papelera"
    readonly property bool trashHot: {
        if (dragKey === "" || dragKey === trashKey || dndOut || !Desktop.enabled) return false;
        const s = slots[dragKey], t = slots[trashKey];
        if (!s || !t) return false;
        const dx = (s[0] - t[0]) * cellW + dragDx, dy = (s[1] - t[1]) * cellH + dragDy;
        return Math.abs(dx) < cellW * 0.62 && Math.abs(dy) < cellH * 0.62;
    }

    // menú: "" = cerrado; si no, a qué pertenece (escritorio vacío "\u0002", varios "\u0005", widget "\u0004")
    property string menuFor: ""
    property var menuItem: null
    property point menuAt: Qt.point(0, 0)
    property int subOpen: -1                     // fila con submenú abierto
    // al cerrar, el menú se desvanece antes de vaciarse (menuClosing), así no desaparece de golpe
    property bool menuClosing: false
    function openMenu(key: string, item: var, x: real, y: real): void {
        closeTimer.stop(); menuClosing = false;
        menuItem = item; subOpen = -1;
        menuAt = Qt.point(x, y);
        menuFor = "";            // si ya estaba abierto, se vuelve a abrir con su animación
        menuFor = key;
    }
    function closeMenu(): void {
        if (menuFor === "" || menuClosing) return;
        menuClosing = true; subOpen = -1;
        closeTimer.restart();
    }
    Timer { id: closeTimer; interval: 150; onTriggered: { win.menuFor = ""; win.menuItem = null; win.subOpen = -1; win.menuClosing = false; } }
    function runMenuAction(action: var): void {
        closeMenu();
        action();
    }

    // escritorio vacío: clic quita la selección, arrastrar dibuja el cuadro, clic derecho abre el menú
    MouseArea {
        anchors.fill: parent
        acceptedButtons: Qt.LeftButton | Qt.RightButton
        onPressed: e => {
            if (e.button === Qt.RightButton) { win.clearSel(); win.openMenu("\u0002", null, e.x, e.y); return; }
            win.closeMenu();
            const ctrl = (e.modifiers & Qt.ControlModifier) !== 0;
            win.bandBase = ctrl ? Object.assign({}, win.sel) : ({});
            if (!ctrl) win.clearSel();
            win.bandA = Qt.point(e.x, e.y); win.bandB = win.bandA;
            win.banding = true;
        }
        onPositionChanged: e => { if (win.banding) { win.bandB = Qt.point(e.x, e.y); win.bandUpdate(); } }
        onReleased: win.banding = false
    }
    Rectangle {
        visible: win.banding && (Math.abs(win.bandB.x - win.bandA.x) > 2 || Math.abs(win.bandB.y - win.bandA.y) > 2)
        x: Math.min(win.bandA.x, win.bandB.x); y: Math.min(win.bandA.y, win.bandB.y)
        width: Math.abs(win.bandB.x - win.bandA.x); height: Math.abs(win.bandB.y - win.bandA.y)
        color: Qt.rgba(0.27, 0.6, 1.0, 0.22)
        border.width: 1; border.color: Qt.rgba(0.45, 0.74, 1.0, 0.95)
        z: 50
    }

    // ------------------------------------------------------------ un ícono
    component DeskIcon: Item {
        id: ic
        property string key: ""           // nombre del archivo (o la Papelera)
        property string path: ""
        property string title: ""
        property string iconName: ""
        property string thumb: ""
        property bool thumbIsIcon: false          // la miniatura es un ícono (p. ej. el de un .exe), no una foto
        property bool isDesktopFile: false
        readonly property var slot: win.slots[key] ?? [0, 0]
        readonly property real homeX: win.pad + slot[0] * win.cellW
        readonly property real homeY: win.pad + slot[1] * win.cellH
        readonly property bool on: win.isSel(key)
        readonly property bool isTrash: key === win.trashKey
        readonly property bool hot: isTrash && win.trashHot          // la Papelera, con un archivo encima
        // la Papelera se arrastra dentro del escritorio; los archivos, con el arrastre del sistema (el original queda
        // tenue en su lugar y la imagen va con el mouse)
        readonly property bool follows: win.dragKey === win.trashKey && win.dragKey !== key && on
        readonly property bool ghost: win.dragKey !== "" && win.dragKey !== win.trashKey && (key === win.dragKey || (on && win.isSel(win.dragKey)))
        // con un archivo de otra app encima, la carpeta se marca
        readonly property bool dropInto: win.dropHover && !isTrash && win.isDirKey(key) && win.cellAt(win.dropAt.x, win.dropAt.y)[0] === slot[0] && win.cellAt(win.dropAt.x, win.dropAt.y)[1] === slot[1]
        width: win.cellW; height: win.cellH
        x: homeX + (follows ? win.dragDx : 0)
        y: homeY + (follows ? win.dragDy : 0)
        z: area.drag.active || follows ? 10 : 0
        Behavior on x { enabled: !area.drag.active && win.dragKey === ""; NumberAnimation { duration: 180; easing.type: Easing.OutCubic } }
        Behavior on y { enabled: !area.drag.active && win.dragKey === ""; NumberAnimation { duration: 180; easing.type: Easing.OutCubic } }
        opacity: ghost ? 0.45 : area.drag.active || follows ? 0.8 : 1
        // lo que se arrastra se achica al pasar sobre la Papelera
        scale: (area.drag.active || follows || ghost) && win.trashHot ? 0.72 : dropInto ? 1.1 : 1
        Behavior on scale { NumberAnimation { duration: 160; easing.type: Easing.OutCubic } }

        Rectangle {
            anchors.fill: parent; anchors.margins: 3
            radius: 4
            color: ic.on || ic.dropInto ? Qt.rgba(0.47, 0.73, 1.0, area.containsMouse || ic.dropInto ? 0.38 : 0.30) : area.containsMouse ? Qt.rgba(1, 1, 1, 0.12) : "transparent"
            border.width: ic.on || ic.dropInto ? 1 : 0
            border.color: Qt.rgba(0.6, 0.82, 1.0, 0.75)
        }
        Item {
            id: pic
            anchors.horizontalCenter: parent.horizontalCenter
            y: 8; width: win.iconPx + 4; height: win.iconPx + 4
            scale: ic.hot ? 1.22 : 1
            Behavior on scale { SpringAnimation { spring: 4; damping: 0.22; epsilon: 0.002 } }
            // brillo detrás de la Papelera abierta
            Rectangle {
                anchors.centerIn: parent
                width: parent.width * 1.5; height: width; radius: width / 2
                color: Theme.alpha(Theme.primary, 0.28)
                opacity: ic.hot ? 1 : 0
                Behavior on opacity { NumberAnimation { duration: 160 } }
            }
            Image { anchors.centerIn: parent; width: win.iconPx; height: win.iconPx; visible: ic.thumbIsIcon && ic.thumb !== ""
                    source: ic.thumbIsIcon ? ic.thumb : ""; sourceSize: Qt.size(win.iconPx * 2, win.iconPx * 2); fillMode: Image.PreserveAspectFit; asynchronous: true; cache: false }
            AppIcon { anchors.centerIn: parent; size: win.iconPx; name: ic.iconName; visible: ic.thumb === ""
                      opacity: ic.hot ? 0 : 1; Behavior on opacity { NumberAnimation { duration: 140 } } }
            // la Papelera abierta: el tacho con la tapa levantada (dibujado, para poder abrirla)
            Item {
                visible: ic.isTrash
                anchors.centerIn: parent
                width: win.iconPx; height: win.iconPx
                opacity: ic.hot ? 1 : 0
                Behavior on opacity { NumberAnimation { duration: 140 } }
                readonly property real u: width / 48
                Rectangle {        // el cuerpo
                    x: 10 * parent.u; y: 16 * parent.u; width: 28 * parent.u; height: 28 * parent.u
                    radius: 4 * parent.u
                    gradient: Gradient { GradientStop { position: 0; color: "#F2F4F8" } GradientStop { position: 1; color: "#C9D0DB" } }
                    border.width: Math.max(1, 1.5 * parent.u); border.color: "#7D8796"
                    Row {
                        anchors.centerIn: parent; spacing: 5 * parent.parent.u
                        Repeater { model: 3; Rectangle { width: Math.max(1, 2 * parent.parent.parent.u); height: 18 * parent.parent.parent.u; radius: 1; color: "#8E98A8" } }
                    }
                }
                Item {             // la tapa, que se levanta y gira
                    x: 7 * parent.u; y: 10 * parent.u; width: 34 * parent.u; height: 6 * parent.u
                    transformOrigin: Item.BottomLeft
                    rotation: ic.hot ? -32 : 0
                    Behavior on rotation { SpringAnimation { spring: 3.5; damping: 0.2; epsilon: 0.2 } }
                    Rectangle { anchors.fill: parent; radius: 3 * parent.parent.u; color: "#E7EBF1"; border.width: Math.max(1, 1.5 * parent.parent.u); border.color: "#7D8796" }
                    Rectangle { x: parent.width / 2 - 5 * parent.parent.u; y: -4 * parent.parent.u; width: 10 * parent.parent.u; height: 5 * parent.parent.u
                                radius: 2 * parent.parent.u; color: "transparent"; border.width: Math.max(1, 1.5 * parent.parent.u); border.color: "#7D8796" }
                }
            }
            ClippingRectangle {
                visible: ic.thumb !== "" && !ic.thumbIsIcon
                anchors.centerIn: parent
                width: win.iconPx + 4; height: Math.round(win.iconPx * 0.82); radius: 6
                color: "transparent"
                border.width: 2; border.color: "white"
                Image { anchors.fill: parent; source: ic.thumb; sourceSize: Qt.size(win.iconPx * 2, win.iconPx * 2); fillMode: Image.PreserveAspectCrop; asynchronous: true }
            }
        }
        // nombre con sombra, legible sobre cualquier fondo
        Txt {
            x: 5; y: pic.y + pic.height + 7; width: parent.width - 8
            horizontalAlignment: Text.AlignHCenter
            text: ic.hot ? I18n.t("Suelta para eliminar") : ic.title; color: Qt.rgba(0, 0, 0, 0.75)
            font.pixelSize: Theme.textSmall; wrapMode: Text.Wrap; maximumLineCount: 2; elide: Text.ElideRight
        }
        Txt {
            x: 4; y: pic.y + pic.height + 6; width: parent.width - 8
            horizontalAlignment: Text.AlignHCenter
            text: ic.hot ? I18n.t("Suelta para eliminar") : ic.title; color: "white"
            font.pixelSize: Theme.textSmall; wrapMode: Text.Wrap; maximumLineCount: 2; elide: Text.ElideRight
        }

        MouseArea {
            id: area
            anchors.fill: parent
            hoverEnabled: true
            acceptedButtons: Qt.LeftButton | Qt.RightButton
            drag.target: ic.isTrash ? ic : null
            drag.threshold: 8
            property bool ctrl: false
            property point p0: Qt.point(0, 0)
            property bool armed: false
            onPressed: e => {
                ctrl = (e.modifiers & Qt.ControlModifier) !== 0;
                p0 = Qt.point(e.x, e.y); armed = e.button === Qt.LeftButton && !ic.isTrash;
                if (e.button === Qt.RightButton) {
                    if (!win.isSel(ic.key)) win.selectOnly(ic.key);
                    const p = ic.mapToItem(win.contentItem, e.x, e.y);
                    win.openMenu(win.selKeys.length > 1 ? "\u0005" : ic.key,
                                 { path: ic.path, isDesktopFile: ic.isDesktopFile }, p.x, p.y);
                    return;
                }
                win.closeMenu();
                if (ctrl) win.toggleSel(ic.key);
                else if (!win.isSel(ic.key)) win.selectOnly(ic.key);
            }
            onPositionChanged: e => {
                if (armed && pressed && Math.abs(e.x - p0.x) + Math.abs(e.y - p0.y) > 8) {
                    armed = false;
                    const p = ic.mapToItem(win.contentItem, p0.x, p0.y);
                    win.startDrag(ic, p.x, p.y);
                    return;
                }
                if (drag.active) {
                    win.dragKey = ic.key;
                    win.dragDx = ic.x - ic.homeX; win.dragDy = ic.y - ic.homeY;
                }
            }
            onDoubleClicked: e => { if (e.button === Qt.LeftButton) Desktop.open(ic.path, ic.isDesktopFile); }
            onReleased: {
                armed = false;
                if (!ic.isTrash) {
                    // clic sin arrastrar sobre uno de varios seleccionados: queda solo ese (como en Windows)
                    if (win.dragKey === "" && !ctrl && win.selKeys.length > 1) win.selectOnly(ic.key);
                    return;
                }
                const moved = win.dragKey === ic.key;
                // soltado sobre la Papelera: a la papelera (todos los seleccionados), sin mover nada
                if (moved && win.trashHot) {
                    for (const p of win.paths()) Desktop.toTrash(p);
                    Sounds.play("whoosh");
                    win.clearSel();
                    win.dragKey = ""; win.dragDx = 0; win.dragDy = 0;
                    ic.x = Qt.binding(() => ic.homeX + (ic.follows ? win.dragDx : 0));
                    ic.y = Qt.binding(() => ic.homeY + (ic.follows ? win.dragDy : 0));
                    return;
                }
                if (!moved) {
                    // clic sin arrastrar sobre uno de varios seleccionados: queda solo ese (como en Windows)
                    if (!ctrl && win.selKeys.length > 1) win.selectOnly(ic.key);
                    return;
                }
                const dc = Math.round(win.dragDx / win.cellW), dr = Math.round(win.dragDy / win.cellH);
                if (win.selKeys.length > 1) {
                    Desktop.moveMany(win.selKeys, dc, dr, win.slots, win.cols, win.rows);
                } else {
                    // a la casilla más cercana
                    const c = Math.max(0, Math.min(win.cols - 1, Math.round((ic.x - win.pad) / win.cellW)));
                    const r = Math.max(0, Math.min(win.rows - 1, Math.round((ic.y - win.pad) / win.cellH)));
                    Desktop.move(ic.key, c, r, win.slots);
                }
                win.dragKey = ""; win.dragDx = 0; win.dragDy = 0;
                win.relayout();
                ic.x = Qt.binding(() => ic.homeX + (ic.follows ? win.dragDx : 0));
                ic.y = Qt.binding(() => ic.homeY + (ic.follows ? win.dragDy : 0));
            }
        }
    }

    // ------------------------------------------------------------ widgets
    readonly property var widgetTypes: [
        { type: "clock", i: "schedule", t: I18n.t("Reloj") }, { type: "weather", i: "partly_cloudy_day", t: I18n.t("Clima") },
        { type: "notes", i: "sticky_note_2", t: I18n.t("Notas") }, { type: "sysmon", i: "monitoring", t: I18n.t("Uso del PC") }]
    function addWidget(type: string, x: real, y: real): void {
        const list = (Settings.appearance.desktopWidgets ?? []).slice();
        list.push({ id: type + Date.now(), type: type, x: Math.max(0, Math.min(1, x)), y: Math.max(0, Math.min(1, y)), text: "" });
        Settings.set("appearance", "desktopWidgets", list);
    }
    function removeWidget(id: string): void {
        Settings.set("appearance", "desktopWidgets", (Settings.appearance.desktopWidgets ?? []).filter(o => o.id !== id));
    }
    // Las filas siguen al ID del widget. Guardar su texto o su posición no reemplaza el editor.
    ListModel { id: widgetRows }
    function syncWidgetRows(): void {
        for (let i = widgetRows.count - 1; i >= 0; i--) {
            if (!widgetsById[widgetRows.get(i).widgetId])
                widgetRows.remove(i);
        }
        for (let i = 0; i < widgets.length; i++) {
            const id = widgets[i].id;
            if (i < widgetRows.count && widgetRows.get(i).widgetId === id)
                continue;
            let from = i + 1;
            while (from < widgetRows.count && widgetRows.get(from).widgetId !== id)
                from++;
            if (from < widgetRows.count)
                widgetRows.move(from, i, 1);
            else
                widgetRows.insert(i, { widgetId: id });
        }
    }
    onWidgetsByIdChanged: syncWidgetRows()
    Component.onCompleted: syncWidgetRows()
    Repeater {
        model: widgetRows
        DesktopWidget {
            required property string widgetId
            data_: win.widgetsById[widgetId] ?? ({ id: widgetId })
            area: win.contentItem
            z: 5
            onMenu: (d, x, y) => win.openMenu("\u0004", d, x, y)
        }
    }

    // ------------------------------------------------------------ los íconos
    DeskIcon {
        visible: Desktop.enabled
        key: "\u0001papelera"
        path: "trash"
        title: I18n.t("Papelera")
        iconName: Desktop.trashFull ? "user-trash-full" : "user-trash"
    }
    Repeater {
        model: Desktop.enabled ? Desktop.files : null
        DeskIcon {
            id: f
            required property string fileName
            required property string filePath
            required property bool fileIsDir
            // la extensión es lo que va tras el ÚLTIMO punto (fileSuffix devuelve «google.Chrome.desktop» en las apps
            // de Flatpak, y por eso no se reconocían como apps)
            readonly property string ext: fileName.indexOf(".") > 0 ? fileName.split(".").pop().toLowerCase() : ""
            key: fileName
            path: filePath
            isDesktopFile: !fileIsDir && ext === "desktop"
            // los .desktop muestran el nombre y el ícono de la app
            readonly property var app: isDesktopFile ? DesktopEntries.byId(fileName.slice(0, -8)) : null
            title: isDesktopFile ? (entry.name || app?.name || fileName.slice(0, -8)) : fileName
            iconName: fileIsDir ? "folder" : isDesktopFile ? entry.icon : Desktop.iconForSuffix(ext)
            thumb: !fileIsDir && ["png", "jpg", "jpeg", "webp", "gif", "bmp"].includes(ext) ? "file://" + filePath : exeThumb
            thumbIsIcon: exeThumb !== ""
            // los programas de Windows muestran su propio ícono (lo saca quantum-exe-thumbnailer, de Archivos)
            property string exeThumb: ""
            Process {
                running: !f.fileIsDir && ["exe", "dll", "scr"].includes(f.ext)
                command: ["quantum-exe-thumbnailer", "--cache", f.filePath]
                stdout: StdioCollector { onStreamFinished: { const t = text.trim(); f.exeThumb = t ? "file://" + t : ""; } }
            }

            QtObject {
                id: entry
                property string name: ""
                property string icon: "application-x-executable"
            }
            FileView {
                path: f.isDesktopFile ? f.filePath : ""
                printErrors: false
                // Un acceso existente también puede editarse desde Archivos.
                watchChanges: true
                onFileChanged: reload()
                onLoaded: {
                    const t = text();
                    const sec = t.split(/^\s*\[/m).find(s => /^Desktop Entry\]\s*(?:\r?\n|$)/.test(s)) ?? "";
                    const loc = I18n.qlocale.name;                 // p. ej. es_CL
                    const get = k => {
                        for (const key of [k + "[" + loc + "]", k + "[" + loc.split("_")[0] + "]", k]) {
                            const m = sec.match(new RegExp("^[ \\t]*" + key.replace(/[\[\]]/g, "\\$&") + "[ \\t]*=(.*)$", "m"));
                            if (m) return m[1].trim();
                        }
                        return "";
                    };
                    entry.name = get("Name");
                    entry.icon = get("Icon") || "application-x-executable";
                }
            }
        }
    }

    // ------------------------------------------------------------ menú de clic derecho (como el de Windows)
    function paths(): var {
        const out = [];
        for (let i = 0; i < Desktop.files.count; i++) {
            const n = Desktop.files.get(i, "fileName");
            if (win.isSel(n)) out.push(Desktop.files.get(i, "filePath"));
        }
        return out;
    }
    readonly property var menuItems: {
        const k = menuFor;
        // el elemento se guarda aquí: al tocar una opción el menú se cierra (menuItem = null) antes de ejecutarla
        const it = win.menuItem;
        if (k === "\u0004") return [{ i: "close", t: I18n.t("Quitar widget"), f: () => win.removeWidget(it.id), danger: true }];
        if (k === "\u0002") {
            const sz = win.iconSize;
            return [
                { i: "visibility", t: I18n.t("Ver"), sub: [
                    { t: I18n.t("Íconos grandes"), check: sz === "large", f: () => Settings.set("appearance", "desktopIconSize", "large") },
                    { t: I18n.t("Íconos medianos"), check: sz === "medium", f: () => Settings.set("appearance", "desktopIconSize", "medium") },
                    { t: I18n.t("Íconos pequeños"), check: sz === "small", f: () => Settings.set("appearance", "desktopIconSize", "small") },
                    { sep: true },
                    { i: "grid_view", t: I18n.t("Mostrar los íconos"), toggle: true, check: Desktop.enabled, f: () => Settings.set("appearance", "desktopIcons", !Desktop.enabled) }] },
                { i: "sort", t: I18n.t("Ordenar por"), sub: [
                    { t: I18n.t("Nombre"), f: () => Desktop.sortBy("name") },
                    { t: I18n.t("Tamaño"), f: () => Desktop.sortBy("size") },
                    { t: I18n.t("Tipo de elemento"), f: () => Desktop.sortBy("type") },
                    { t: I18n.t("Fecha de modificación"), f: () => Desktop.sortBy("date") }] },
                { i: "add_box", t: I18n.t("Nuevo"), sub: [
                    { i: "create_new_folder", t: I18n.t("Carpeta"), f: () => Desktop.newFolder() },
                    { i: "description", t: I18n.t("Documento de texto"), f: () => Desktop.newTextFile() }] },
                { i: "widgets", t: I18n.t("Widgets"), sub: win.widgetTypes.map(o => ({ i: o.i, t: o.t,
                    f: () => win.addWidget(o.type, win.menuAt.x / Math.max(1, win.width - 260), win.menuAt.y / Math.max(1, win.height - 200)) })) },
                { sep: true },
                { i: "wallpaper", t: I18n.t("Cambiar fondo de pantalla"), hint: "Super + W", f: () => Shell.toggleWallpapers() },
                { i: "desktop_windows", t: I18n.t("Configuración de pantalla"), f: () => Shell.personalizePage("display") },
                { i: "dashboard_customize", t: I18n.t("Editar escritorio"), f: () => Shell.editDesktop() },
                { i: "palette", t: I18n.t("Personalizar"), hint: "Super + P", f: () => Shell.personalize() }];
        }
        if (k === "\u0005") return [
            { i: "open_in_new", t: I18n.t("Abrir"), f: () => { for (const p of win.paths()) Desktop.open(p, p.endsWith(".desktop")); } },
            { sep: true },
            { i: "delete", t: I18n.t("Mover a la papelera"), f: () => { for (const p of win.paths()) Desktop.toTrash(p); win.clearSel(); }, danger: true }];
        if (k === "\u0001papelera") return [
            { i: "open_in_new", t: I18n.t("Abrir"), f: () => Desktop.open("trash", false) },
            { i: "delete_forever", t: I18n.t("Vaciar la papelera"), f: () => Desktop.emptyTrash(), danger: true }];
        if (k !== "") return [
            { i: "open_in_new", t: I18n.t("Abrir"), f: () => Desktop.open(it.path, it.isDesktopFile) },
            { i: "folder_open", t: I18n.t("Mostrar en Archivos"), f: () => Desktop.showInFiles(it.path) },
            { sep: true },
            { i: "delete", t: I18n.t("Mover a la papelera"), f: () => Desktop.toTrash(it.path), danger: true }];
        return [];
    }

    // acciones rápidas (fila de botones arriba del menú del escritorio, como en Windows 11)
    readonly property var menuQuick: menuFor !== "\u0002" ? [] : [
        { i: "create_new_folder", t: I18n.t("Nueva carpeta"), f: () => Desktop.newFolder() },
        { i: "refresh", t: I18n.t("Actualizar"), f: () => win.relayout() },
        { i: "terminal", t: I18n.t("Abrir en Terminal"), f: () => Desktop.openTerminal() },
        { i: "folder_open", t: I18n.t("Abrir la carpeta Escritorio"), f: () => Desktop.open(Desktop.dir, false) }]

    // ------------------------------------------------------------ cristal (3.0)
    // El fondo de pantalla desenfocado detrás del menú: el mismo fondo (su imagen fija, también para los animados),
    // corrido para que calce con lo que hay detrás, con desenfoque, tinte oscuro, borde de luz y sombra.
    // La ventana del escritorio empieza debajo de la barra si la barra va arriba: offY corrige eso.
    readonly property real offY: (Settings.bar?.position ?? "bottom") === "top" && screen ? screen.height - height : 0
    component GlassPanel: Item {
        id: gp
        property real radius: 16
        property real gx: 0
        property real gy: 0
        RectangularShadow {
            anchors.fill: parent; radius: gp.radius
            blur: 46; spread: -6; offset.y: 20
            color: Qt.rgba(0, 0, 0, 0.5)
        }
        ClippingRectangle {
            anchors.fill: parent; radius: gp.radius
            color: Qt.rgba(0.07, 0.08, 0.13, 1)
            Image {
                x: -gp.gx; y: -(gp.gy + win.offY)
                width: win.screen ? win.screen.width : win.width
                height: win.screen ? win.screen.height : win.height
                source: gp.visible ? Settings.stillUrl(Settings.appearance.wallpaper) : ""
                fillMode: Image.PreserveAspectCrop
                sourceSize.width: 960
                asynchronous: true
                layer.enabled: true
                layer.effect: MultiEffect { blurEnabled: true; blur: 1.0; blurMax: 48; saturation: 0.3 }
            }
            Rectangle {
                anchors.fill: parent
                gradient: Gradient {
                    GradientStop { position: 0; color: Qt.rgba(0.13, 0.15, 0.24, 0.64) }
                    GradientStop { position: 1; color: Qt.rgba(0.07, 0.08, 0.13, 0.76) }
                }
            }
            Rectangle {        // reflejo de luz arriba
                width: parent.width; height: parent.height * 0.45
                gradient: Gradient {
                    GradientStop { position: 0; color: Qt.rgba(1, 1, 1, 0.075) }
                    GradientStop { position: 1; color: "transparent" }
                }
            }
        }
        Rectangle { anchors.fill: parent; radius: gp.radius; color: "transparent"; border.width: 1; border.color: Qt.rgba(1, 1, 1, 0.14) }
        Rectangle { x: gp.radius; y: 1; width: parent.width - gp.radius * 2; height: 1; color: Qt.rgba(1, 1, 1, 0.2) }
    }

    component MenuList: Item {
        id: ml
        property var items: []
        property var quick: []
        property bool isSub: false
        property bool flipX: false                 // el submenú se abre hacia la izquierda (no cabe a la derecha)
        signal rowHovered(int index, real rowY)
        readonly property color fg: "#EEF0FF"
        readonly property color muted: "#B4BAE2"
        readonly property color faint: "#8A90B8"
        readonly property color accent: "#7FE3FF"
        width: isSub ? 280 : 340
        height: listCol.implicitHeight + 12

        // al abrir: aparece desde el punto del clic (o se desliza, el submenú) y las filas entran en cascada
        property real popK: 0
        property real rowK: 0
        function pop(): void { popK = 0; rowK = 0; popAnim.restart(); rowAnim.restart(); }
        onVisibleChanged: if (visible) pop()
        onItemsChanged: if (visible && isSub) pop()
        NumberAnimation { id: popAnim; target: ml; property: "popK"; from: 0; to: 1; duration: 300; easing.type: Easing.OutBack; easing.overshoot: 1.15 }
        NumberAnimation { id: rowAnim; target: ml; property: "rowK"; from: 0; to: 1; duration: 520; easing.type: Easing.OutCubic }
        transformOrigin: isSub ? (flipX ? Item.TopRight : Item.TopLeft) : Item.TopLeft
        scale: win.menuClosing ? 0.97 : 0.92 + 0.08 * popK
        opacity: win.menuClosing ? 0 : Math.min(1, popK * 1.6)
        Behavior on opacity { enabled: win.menuClosing; NumberAnimation { duration: 140; easing.type: Easing.InCubic } }
        Behavior on scale { enabled: win.menuClosing; NumberAnimation { duration: 140; easing.type: Easing.InCubic } }
        transform: Translate {
            x: ml.isSub ? (ml.flipX ? 12 : -12) * (1 - Math.min(1, ml.popK)) : 0
            y: ml.isSub ? 0 : -8 * (1 - Math.min(1, ml.popK))
        }

        GlassPanel { anchors.fill: parent; gx: ml.x; gy: ml.y }

        // fila resaltada: la que tiene el mouse o, en el menú principal, la del submenú abierto
        property int hoverIdx: -1
        readonly property int showIdx: hoverIdx >= 0 ? hoverIdx : (!isSub && win.subOpen >= 0 ? win.subOpen : -1)
        function rowTop(i: int): real { const it = rows.itemAt(i); return it ? listCol.y + rowsCol.y + it.y : 6; }
        Rectangle {
            id: hl
            x: 6; width: ml.width - 12; height: 36; radius: 9
            y: ml.rowTop(Math.max(0, ml.showIdx))
            opacity: ml.showIdx >= 0 && !win.menuClosing ? 1 : 0
            Behavior on opacity { NumberAnimation { duration: 140 } }
            Behavior on y { enabled: hl.opacity > 0.05; SpringAnimation { spring: 5.5; damping: 0.36; epsilon: 0.2 } }
            gradient: Gradient {
                orientation: Gradient.Horizontal
                GradientStop { position: 0; color: Qt.rgba(0.47, 0.55, 1.0, 0.22) }
                GradientStop { position: 1; color: Qt.rgba(1, 1, 1, 0.07) }
            }
            border.width: 1; border.color: Qt.rgba(1, 1, 1, 0.10)
            Rectangle {
                x: 0; y: 9; width: 3; height: parent.height - 18; radius: 2
                gradient: Gradient { GradientStop { position: 0; color: "#4FD8FF" } GradientStop { position: 1; color: "#B14DFF" } }
            }
        }

        Column {
            id: listCol
            x: 6; y: 6; width: parent.width - 12

            // acciones rápidas
            Item {
                visible: ml.quick.length > 0
                width: parent.width; height: visible ? 50 : 0
                Row {
                    y: 2; spacing: 4
                    Repeater {
                        model: ml.quick
                        Rectangle {
                            id: qb
                            required property var modelData
                            required property int index
                            readonly property real k: Math.max(0, Math.min(1, (ml.rowK - index * 0.04) / 0.55))
                            width: (listCol.width - 4 * (ml.quick.length - 1)) / ml.quick.length; height: 44; radius: 10
                            color: qa.containsMouse ? Qt.rgba(1, 1, 1, qa.pressed ? 0.18 : 0.13) : Qt.rgba(1, 1, 1, 0.045)
                            Behavior on color { ColorAnimation { duration: 120 } }
                            opacity: k
                            transform: Translate { y: 7 * (1 - qb.k) }
                            scale: qa.pressed ? 0.94 : 1
                            Behavior on scale { NumberAnimation { duration: 90 } }
                            Icon { anchors.centerIn: parent; text: qb.modelData.i; size: 21; color: qa.containsMouse ? ml.accent : "#DFE3FF" }
                            MouseArea {
                                id: qa
                                anchors.fill: parent; hoverEnabled: true; enabled: !win.menuClosing
                                cursorShape: Qt.PointingHandCursor
                                onContainsMouseChanged: if (containsMouse) { ml.hoverIdx = -1; if (!ml.isSub) win.subOpen = -1; }
                                onClicked: win.runMenuAction(qb.modelData.f)
                            }
                            // nombre de la acción, arriba del botón
                            Rectangle {
                                visible: qa.containsMouse
                                anchors.horizontalCenter: parent.horizontalCenter; y: -height - 8
                                width: tipT.implicitWidth + 18; height: 26; radius: 8
                                color: Qt.rgba(0.06, 0.07, 0.12, 0.94); border.width: 1; border.color: Qt.rgba(1, 1, 1, 0.14)
                                Txt { id: tipT; anchors.centerIn: parent; text: qb.modelData.t; color: ml.fg; font.pixelSize: 12 }
                            }
                        }
                    }
                }
            }
            Item {
                visible: ml.quick.length > 0
                width: parent.width; height: visible ? 9 : 0
                Rectangle {
                    anchors.centerIn: parent; width: parent.width - 20; height: 1
                    gradient: Gradient { orientation: Gradient.Horizontal
                        GradientStop { position: 0; color: "transparent" } GradientStop { position: 0.5; color: Qt.rgba(1, 1, 1, 0.13) } GradientStop { position: 1; color: "transparent" } }
                }
            }

            Column {
                id: rowsCol
                width: parent.width
                Repeater {
                    id: rows
                    model: ml.items
                    Item {
                        id: row
                        required property var modelData
                        required property int index
                        readonly property bool hot: ml.showIdx === index
                        readonly property real k: Math.max(0, Math.min(1, (ml.rowK - (ml.quick.length + index) * 0.03) / 0.5))
                        width: rowsCol.width
                        height: row.modelData.sep ? 9 : 36
                        opacity: k
                        transform: Translate { y: 7 * (1 - row.k) }
                        Rectangle {
                            visible: !!row.modelData.sep
                            anchors.centerIn: parent; width: parent.width - 20; height: 1
                            gradient: Gradient { orientation: Gradient.Horizontal
                                GradientStop { position: 0; color: "transparent" } GradientStop { position: 0.5; color: Qt.rgba(1, 1, 1, 0.13) } GradientStop { position: 1; color: "transparent" } }
                        }
                        // ícono, o punto de la opción elegida (Ver › tamaño)
                        Icon {
                            visible: !row.modelData.sep && !!row.modelData.i
                            x: 12; anchors.verticalCenter: parent.verticalCenter
                            text: row.modelData.i ?? ""
                            size: 19
                            color: row.modelData.danger ? Theme.error : row.hot ? ml.accent : ml.muted
                            Behavior on color { ColorAnimation { duration: 120 } }
                        }
                        Rectangle {
                            visible: !row.modelData.sep && !row.modelData.i && row.modelData.check === true
                            x: 19; anchors.verticalCenter: parent.verticalCenter
                            width: 8; height: 8; radius: 4
                            gradient: Gradient { orientation: Gradient.Horizontal
                                GradientStop { position: 0; color: "#4FD8FF" } GradientStop { position: 1; color: "#B14DFF" } }
                            scale: visible ? 1 : 0
                            Behavior on scale { NumberAnimation { duration: 220; easing.type: Easing.OutBack; easing.overshoot: 2 } }
                        }
                        Txt {
                            visible: !row.modelData.sep
                            x: 44; anchors.verticalCenter: parent.verticalCenter
                            text: row.modelData.t ?? ""
                            color: row.modelData.danger ? Theme.error : ml.fg
                            font.weight: Font.Medium
                        }
                        // a la derecha: flecha del submenú, atajo de teclado o interruptor
                        Icon {
                            visible: !!row.modelData.sub
                            anchors.right: parent.right; anchors.rightMargin: 8; anchors.verticalCenter: parent.verticalCenter
                            text: "chevron_right"; size: 18; color: row.hot ? ml.fg : ml.faint
                        }
                        Txt {
                            visible: !!row.modelData.hint
                            anchors.right: parent.right; anchors.rightMargin: 12; anchors.verticalCenter: parent.verticalCenter
                            text: row.modelData.hint ?? ""; color: ml.faint; font.pixelSize: 12
                        }
                        Rectangle {
                            visible: !!row.modelData.toggle
                            anchors.right: parent.right; anchors.rightMargin: 10; anchors.verticalCenter: parent.verticalCenter
                            width: 34; height: 20; radius: 10
                            color: row.modelData.check ? "transparent" : Qt.rgba(1, 1, 1, 0.16)
                            gradient: row.modelData.check ? onGrad : null
                            Gradient { id: onGrad; orientation: Gradient.Horizontal
                                GradientStop { position: 0; color: "#4FD8FF" } GradientStop { position: 1; color: "#8A5CFF" } }
                            Rectangle { y: 2; x: row.modelData.check ? parent.width - width - 2 : 2; width: 16; height: 16; radius: 8; color: "white"
                                        Behavior on x { NumberAnimation { duration: 160; easing.type: Easing.OutCubic } } }
                        }
                        MouseArea {
                            id: rowArea
                            enabled: !row.modelData.sep && !win.menuClosing
                            anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor
                            onContainsMouseChanged: {
                                if (containsMouse) { ml.hoverIdx = row.index; ml.rowHovered(row.index, row.y + rowsCol.y + listCol.y - 6); }
                                else if (ml.hoverIdx === row.index) ml.hoverIdx = -1;
                            }
                            onClicked: {
                                if (row.modelData.sub) { ml.rowHovered(row.index, row.y + rowsCol.y + listCol.y - 6); return; }
                                win.runMenuAction(row.modelData.f);
                            }
                        }
                    }
                }
            }
        }
    }
    MenuList {
        id: menu
        visible: win.menuFor !== ""
        items: win.menuItems
        quick: win.menuQuick
        x: Math.min(win.menuAt.x, win.width - width - 8)
        y: Math.min(win.menuAt.y, win.height - height - 8)
        z: 100
        property real subY: 0
        onRowHovered: (i, ry) => { win.subOpen = (items[i] && items[i].sub) ? i : -1; subY = ry; }
    }
    MenuList {
        id: submenu
        isSub: true
        visible: menu.visible && win.subOpen >= 0 && !!(win.menuItems[win.subOpen] && win.menuItems[win.subOpen].sub)
        items: visible ? win.menuItems[win.subOpen].sub : []
        // a la derecha del menú (o a la izquierda si no cabe), a la altura de su fila
        flipX: !(menu.x + menu.width + width + 4 < win.width)
        x: flipX ? menu.x - width - 4 : menu.x + menu.width + 4
        y: Math.min(menu.y + menu.subY, win.height - height - 8)
        z: 101
    }

    IpcHandler {
        target: "desktop"
        function pin(id: string): void { Desktop.pinApp(id); }
        function newFolder(): void { Desktop.newFolder(); }
    }
}
