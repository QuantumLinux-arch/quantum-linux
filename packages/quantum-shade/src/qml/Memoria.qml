// Vista «Memoria»: lo que Shade sabe de la persona, como una constelación. Cada punto es real:
// los brillantes son recuerdos (más grandes = más usados) y el polvo son los mensajes de sus chats.
// Tres formas (constelación, galaxia, línea de tiempo) que se transforman entre sí, y una lista para editar.
import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

Item {
    id: mem
    property var c
    property bool claro: false
    property string fuente: "Inter"
    property string mono: "JetBrains Mono"
    property string iconos: "Material Symbols Rounded"
    property bool abierta: false
    signal abrirChat(string cid)
    signal volver()

    property var datos: ({ activa: true, temas: [], recuerdos: [], chats: [], nombres: ({}) })
    property string vista: "constelacion"
    property string foco: ""
    property string busqueda: ""
    property var sel: null
    property var hover: null
    property bool aprendiendo: false
    property int progHecho: 0
    property int progTotal: 0
    property int progNuevos: 0

    // cámara
    property real rotY: 0.5
    property real rotX: -0.3
    property real zoom: 1
    property real morph: 1
    property real crece: 1
    property bool arrastrando: false
    property real mx: -1000
    property real my: -1000
    property int nPuntos: 0
    property var esc: ({ pts: [], hubs: [], tMin: 0, tMax: 1, calidad: 1, media: 8 })

    readonly property int nRec: datos.recuerdos ? datos.recuerdos.length : 0
    readonly property int nChats: datos.chats ? datos.chats.length : 0
    readonly property real tiltObjetivo: vista === "galaxia" ? -1.05 : vista === "tiempo" ? 0 : -0.3

    // ---------------------------------------------------------------- datos
    function recargar() {
        const selId = sel ? sel.id : ""
        datos = JSON.parse(shade.memoriaDatos())
        construir()
        sel = selId ? (datos.recuerdos.find(r => r.id === selId) || null) : null
        lista.reconstruir()
    }
    function progreso(e) {
        aprendiendo = !e.fin; progHecho = e.hecho; progTotal = e.total; progNuevos = e.nuevos
    }

    function hash(s) { let h = 2166136261; for (let i = 0; i < s.length; i++) { h ^= s.charCodeAt(i); h = Math.imul(h, 16777619) } return h >>> 0 }
    function azar(sem) {                       // mulberry32: el mismo recuerdo cae siempre en el mismo lugar
        let a = sem
        return function () { a |= 0; a = a + 0x6D2B79F5 | 0; let t = Math.imul(a ^ a >>> 15, 1 | a); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296 }
    }
    function gauss(r) { return Math.sqrt(-2 * Math.log(Math.max(1e-6, r()))) * Math.cos(6.2832 * r()) }
    function norm3(v) { const l = Math.hypot(v[0], v[1], v[2]) || 1; return [v[0] / l, v[1] / l, v[2] / l] }

    readonly property var tonos: ({ persona: [150, 170, 255], proyectos: [120, 220, 200], gustos: [255, 150, 190], estudio: [250, 210, 120],
                                    pc: [140, 200, 255], estilo: [200, 160, 255], gente: [255, 180, 130], otros: [190, 190, 190], conversaciones: [160, 160, 160] })
    function tinte(tema, a) {                 // color del tema muy apagado: casi gris, con un leve matiz
        const t = tonos[tema] || [190, 190, 190], f = claro ? [30, 30, 30] : [236, 236, 236], k = claro ? .45 : .32
        return "rgba(" + Math.round(f[0] + (t[0] - f[0]) * k) + "," + Math.round(f[1] + (t[1] - f[1]) * k) + "," + Math.round(f[2] + (t[2] - f[2]) * k) + "," + a.toFixed(3) + ")"
    }
    function tinteQt(tema) { const t = tonos[tema] || [190, 190, 190], f = claro ? [30, 30, 30] : [236, 236, 236], k = claro ? .45 : .32
        return Qt.rgba((f[0] + (t[0] - f[0]) * k) / 255, (f[1] + (t[1] - f[1]) * k) / 255, (f[2] + (t[2] - f[2]) * k) / 255, 1) }

    function construir() {
        const temas = datos.temas || [], K = Math.max(1, temas.length), idx = {}
        const hubs = temas.map((t, i) => {
            idx[t.id] = i
            const y = K === 1 ? 0 : 1 - 2 * (i + .5) / K, r = Math.sqrt(1 - y * y), phi = i * 2.39996 + .6
            return { id: t.id, nombre: t.nombre, n: t.n, dir: [Math.cos(phi) * r, y * .85, Math.sin(phi) * r], i: i, x: 0, y: 0, z: 0, fx: 0, fy: 0, fz: 0, tx: 0, ty: 0, tz: 0 }
        })
        const pts = []
        let tMin = Infinity, tMax = -Infinity
        for (const r of datos.recuerdos) {
            const h = hubs[idx[r.tema] !== undefined ? idx[r.tema] : 0]
            if (!h) continue
            pts.push({ rec: r, hub: h.i, tema: r.tema, born: r.creado, rnd: azar(hash(r.id)), d: 0 })
            tMin = Math.min(tMin, r.creado); tMax = Math.max(tMax, r.creado)
        }
        // polvo: un punto por mensaje (con tope para PCs modestos)
        let total = 0
        for (const ch of datos.chats) total += Math.min(ch.n, 140)
        const escala = total > 2200 ? 2200 / total : 1
        for (const ch of datos.chats) {
            const h = idx[ch.tema] !== undefined ? idx[ch.tema] : (idx["conversaciones"] !== undefined ? idx["conversaciones"] : 0)
            const n = Math.max(1, Math.round(Math.min(ch.n, 140) * escala)), rr = azar(hash(ch.id))
            for (let k = 0; k < n; k++) pts.push({ rec: null, hub: h, tema: ch.tema, chat: ch.id, born: ch.fecha - (n - k) * 40, rnd: azar(hash(ch.id) + k * 7919), d: 0 })
            tMin = Math.min(tMin, ch.fecha - n * 40); tMax = Math.max(tMax, ch.fecha)
        }
        if (!isFinite(tMin)) { tMin = Date.now() / 1000 - 86400; tMax = Date.now() / 1000 }
        if (tMax - tMin < 3600) tMin = tMax - 3600
        // los puntos que ya existían conservan su posición (así lo nuevo aparece sin que todo salte)
        const antes = {}
        for (const p of esc.pts) antes[(p.rec ? p.rec.id : p.chat + ":" + p.born)] = p
        for (const p of pts) {
            const a = antes[(p.rec ? p.rec.id : p.chat + ":" + p.born)]
            p.d = p.rnd() * .28
            if (a) { p.x = a.x; p.y = a.y; p.z = a.z; p.nace = 1 } else { p.nace = esc.pts.length ? 0 : 1 }
        }
        esc.pts = pts; esc.hubs = hubs; esc.tMin = tMin; esc.tMax = tMax; nPuntos = pts.length
        hubsModel.clear()
        for (const h of hubs) hubsModel.append({ hid: h.id, nombre: h.nombre, n: h.n, sx: 0, sy: 0, lx: 0, ly: 0, a: 0, izq: false })
        disponer(true)
    }

    function posicion(p, cual) {
        const h = esc.hubs[p.hub], r = p.rnd, K = Math.max(1, esc.hubs.length)
        r.semilla = r.semilla || [r(), r(), r(), r(), r(), r()]
        const s = r.semilla
        if (cual === "galaxia") {
            const base = h.i / K * 6.2832
            const rr = p.rec ? .32 + .55 * s[0] : .06 + .98 * Math.pow(s[0], .7)
            const ang = base + rr * 2.7 + (s[1] - .5) * (p.rec ? .35 : .7) * (1.1 - rr * .5)
            return [Math.cos(ang) * rr, (s[2] - .5) * .09 * (1.3 - rr), Math.sin(ang) * rr]
        }
        if (cual === "tiempo") {
            const t = (p.born - esc.tMin) / (esc.tMax - esc.tMin)
            const fila = K === 1 ? 0 : -0.62 + 1.24 * h.i / (K - 1)
            return [-0.62 + 1.86 * t, fila + (s[2] - .5) * (p.rec ? .06 : .13), (s[3] - .5) * .2]
        }
        // constelación: una esfera; cada tema forma una zona alrededor de su nodo
        if (p.rec) {
            const tang = norm3([h.dir[0] + (s[1] - .5) * .55, h.dir[1] + (s[2] - .5) * .55, h.dir[2] + (s[3] - .5) * .55])
            const rad = .8 + .16 * s[0]
            return [tang[0] * rad, tang[1] * rad, tang[2] * rad]
        }
        const al = norm3([Math.cos(s[1] * 6.2832) * Math.sqrt(1 - Math.pow(2 * s[2] - 1, 2)), 2 * s[2] - 1, Math.sin(s[1] * 6.2832) * Math.sqrt(1 - Math.pow(2 * s[2] - 1, 2))])
        const v = norm3([h.dir[0] * .85 + al[0], h.dir[1] * .85 + al[1], h.dir[2] * .85 + al[2]])
        const rad = .5 + .5 * Math.sqrt(s[0])
        return [v[0] * rad, v[1] * rad, v[2] * rad]
    }
    function posHub(h, cual) {
        const K = Math.max(1, esc.hubs.length)
        if (cual === "galaxia") { const a = h.i / K * 6.2832 + .62 * 2.7; return [Math.cos(a) * .62, 0, Math.sin(a) * .62] }
        if (cual === "tiempo") return [-0.85, K === 1 ? 0 : -0.62 + 1.24 * h.i / (K - 1), 0]
        return [h.dir[0] * 1.02, h.dir[1] * 1.02, h.dir[2] * 1.02]
    }
    function disponer(inmediato) {
        for (const p of esc.pts) {
            const t = posicion(p, vista)
            if (inmediato && p.x === undefined) { p.x = t[0]; p.y = t[1]; p.z = t[2] }
            p.fx = p.x; p.fy = p.y; p.fz = p.z; p.tx = t[0]; p.ty = t[1]; p.tz = t[2]
        }
        for (const h of esc.hubs) {
            const t = posHub(h, vista)
            if (inmediato && !h.iniciado) { h.x = t[0]; h.y = t[1]; h.z = t[2]; h.iniciado = true }
            h.fx = h.x; h.fy = h.y; h.fz = h.z; h.tx = t[0]; h.ty = t[1]; h.tz = t[2]
        }
        morph = 0; animMorph.restart()
    }
    onVistaChanged: { disponer(false); if (vista === "tiempo") zoom = 1 }
    NumberAnimation { id: animMorph; target: mem; property: "morph"; from: 0; to: 1; duration: 1300; easing.type: Easing.Linear }
    NumberAnimation { id: animCrece; target: mem; property: "crece"; from: 0; to: 1; duration: 7000; easing.type: Easing.InOutSine }
    function verCrecer() { sel = null; animCrece.restart() }
    function enfocar(t) {
        foco = foco === t ? "" : t
        if (foco && vista === "constelacion") {
            const h = esc.hubs.find(x => x.id === foco)
            if (h) { let a = Math.atan2(h.dir[0], h.dir[2]); objetivoY = rotY + ((-a - rotY) % 6.2832 + 9.4248) % 6.2832 - 3.1416 }
        }
    }
    property real objetivoY: NaN

    function suave(x) { return x < .5 ? 4 * x * x * x : 1 - Math.pow(-2 * x + 2, 3) / 2 }
    function coincide(r) {
        if (!busqueda) return true
        const q = busqueda.toLowerCase().normalize("NFD").replace(/[\u0300-\u036f]/g, "")
        return (r.texto + " " + (datos.nombres[r.tema] || "")).toLowerCase().normalize("NFD").replace(/[\u0300-\u036f]/g, "").indexOf(q) >= 0
    }
    function fecha(ts) {
        const m = ["ene", "feb", "mar", "abr", "may", "jun", "jul", "ago", "sep", "oct", "nov", "dic"], d = new Date(ts * 1000)
        return d.getDate() + " " + m[d.getMonth()] + " " + d.getFullYear()
    }
    function marca(ts, span) {               // el eje se adapta: horas, días o meses según cuánto abarca
        const d = new Date(ts * 1000), m = ["ene", "feb", "mar", "abr", "may", "jun", "jul", "ago", "sep", "oct", "nov", "dic"]
        if (span < 2 * 86400) return ("0" + d.getHours()).slice(-2) + ":" + ("0" + d.getMinutes()).slice(-2)
        if (span < 300 * 86400) return d.getDate() + " " + m[d.getMonth()]
        return m[d.getMonth()] + " " + d.getFullYear()
    }
    function mesLargo(ts) {
        const m = ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto", "septiembre", "octubre", "noviembre", "diciembre"], d = new Date(ts * 1000)
        return d.getDate() + " de " + m[d.getMonth()] + " " + d.getFullYear()
    }

    // ---------------------------------------------------------------- animación
    Timer {
        objectName: "reloj"
        // sin foco (otra ventana encima) sigue, pero a ~15 cuadros por segundo para no gastar CPU
        interval: Qt.application.state === Qt.ApplicationActive ? 16 : 66; repeat: true
        running: mem.visible && mem.abierta && Qt.application.state !== Qt.ApplicationHidden && Qt.application.state !== Qt.ApplicationSuspended && nPuntos > 0
        onTriggered: {
            if (!isNaN(objetivoY)) { rotY += (objetivoY - rotY) * .07; if (Math.abs(objetivoY - rotY) < .002) objetivoY = NaN }
            else if (!arrastrando && vista !== "tiempo" && !sel) rotY += vista === "galaxia" ? .0016 : .0011
            if (vista === "tiempo") rotY += (0 - (((rotY + 3.1416) % 6.2832 + 6.2832) % 6.2832 - 3.1416)) * .08
            if (!arrastrando) rotX += (tiltObjetivo - rotX) * .05
            lienzo.requestPaint()
        }
    }
    ListModel { id: hubsModel }
    ListModel { id: etiquetas }

    // ---------------------------------------------------------------- lienzo
    Canvas {
        id: lienzo
        objectName: "lienzo"
        anchors.fill: parent
        anchors.leftMargin: panel.width
        clip: true
        opacity: vista === "lista" ? .05 : 1
        Behavior on opacity { NumberAnimation { duration: 500; easing.type: Easing.OutCubic } }
        property real cx: width / 2
        property real cy: height / 2 - 10
        onPaint: { try { pintar() } catch (e) { console.warn("Memoria: no se pudo dibujar", e) } }
        function pintar() {
            const t0 = Date.now()
            const ctx = getContext("2d")
            ctx.reset()
            ctx.clearRect(0, 0, width, height)
            if (!esc.pts.length) return
            const W = width, H = height, R = Math.min(W * .33, H * .32) * zoom
            const cyR = Math.cos(rotY), syR = Math.sin(rotY), cxR = Math.cos(rotX), sxR = Math.sin(rotX)
            const fg = claro ? "20,20,20" : "236,236,236"
            const tCorte = esc.tMin + (esc.tMax - esc.tMin) * crece, span = esc.tMax - esc.tMin
            function proy(x, y, z) {
                const x1 = x * cyR + z * syR, z1 = -x * syR + z * cyR
                const y1 = y * cxR - z1 * sxR, z2 = y * sxR + z1 * cxR
                const s = 3.4 / (3.4 + z2)
                return [cx + x1 * s * R, cy + y1 * s * R, z2, s]
            }
            // guías tenues: le dan forma al mapa aunque haya pocos recuerdos (son solo un marco, no datos)
            const gm = suave(Math.min(1, morph)) * (claro ? .08 : .055)
            function trazo(fn, n) {
                ctx.beginPath()
                for (let i = 0; i <= n; i++) { const v = fn(i / n * 6.2832), q = proy(v[0], v[1], v[2]); if (i) ctx.lineTo(q[0], q[1]); else ctx.moveTo(q[0], q[1]) }
                ctx.stroke()
            }
            ctx.lineWidth = 1; ctx.strokeStyle = "rgba(" + fg + "," + gm.toFixed(3) + ")"
            if (vista === "constelacion") {
                for (const lat of [-.55, 0, .55]) { const rr = Math.sqrt(1 - lat * lat) * .99; trazo(u => [Math.cos(u) * rr, lat * .99, Math.sin(u) * rr], 80) }
                for (const lon of [0, 1.0472, 2.0944]) trazo(u => [Math.cos(u) * Math.cos(lon) * .99, Math.sin(u) * .99, Math.cos(u) * Math.sin(lon) * .99], 80)
            } else if (vista === "galaxia") {
                for (const rr of [.34, .67, 1]) trazo(u => [Math.cos(u) * rr, 0, Math.sin(u) * rr], 96)
            } else if (vista === "tiempo") {
                const K = Math.max(1, esc.hubs.length)
                for (let i = 0; i < K; i++) { const fy = K === 1 ? 0 : -0.62 + 1.24 * i / (K - 1), q1 = proy(-0.74, fy, 0), q2 = proy(1.24, fy, 0)
                    ctx.beginPath(); ctx.moveTo(q1[0], q1[1]); ctx.lineTo(q2[0], q2[1]); ctx.stroke() }
            }
            // morph escalonado: cada punto sale con un pequeño retraso
            const m = morph
            const baldes = [[], [], [], [], []]
            const recs = []
            const paso = esc.calidad < 1 ? Math.round(1 / esc.calidad) : 1
            let k = 0
            for (const p of esc.pts) {
                const lm = suave(Math.min(1, Math.max(0, (m - p.d) / .72)))
                p.x = p.fx + (p.tx - p.fx) * lm; p.y = p.fy + (p.ty - p.fy) * lm; p.z = p.fz + (p.tz - p.fz) * lm
                if (p.born > tCorte) continue
                if (p.nace < 1) p.nace = Math.min(1, p.nace + .025)
                const ap = (crece >= 1 ? 1 : Math.min(1, (tCorte - p.born) / (span * .035 + 1))) * p.nace
                if (!p.rec && (k++ % paso)) continue
                const q = proy(p.x, p.y, p.z)
                const prof = .25 + .75 * (1 - (q[2] + 1.1) / 2.2)
                let dim = 1
                if (foco && p.tema !== foco) dim = .18
                if (busqueda && (!p.rec || !coincide(p.rec))) dim = Math.min(dim, .15)
                if (p.rec) { recs.push({ p: p, q: q, a: prof * dim * ap }); continue }
                const a = Math.max(0, Math.min(.999, prof * dim * ap * .55))
                baldes[Math.floor(a * 5)].push(q)
            }
            // polvo, agrupado por brillo (pocas llamadas de dibujo)
            for (let b = 0; b < 5; b++) {
                if (!baldes[b].length) continue
                ctx.fillStyle = "rgba(" + fg + "," + ((b + .5) / 5 * .9).toFixed(3) + ")"
                ctx.beginPath()
                for (const q of baldes[b]) { const z = Math.max(.8, 1.5 * q[3] * Math.sqrt(zoom)); ctx.rect(q[0] - z / 2, q[1] - z / 2, z, z) }
                ctx.fill()
            }
            // nodos de tema: anillo, línea guía y la posición de su etiqueta
            for (let i = 0; i < esc.hubs.length; i++) {
                const h = esc.hubs[i], lm = suave(Math.min(1, morph / .8))
                h.x = h.fx + (h.tx - h.fx) * lm; h.y = h.fy + (h.ty - h.fy) * lm; h.z = h.fz + (h.tz - h.fz) * lm
                const q = proy(h.x, h.y, h.z)
                const prof = .3 + .7 * (1 - (q[2] + 1.1) / 2.2)
                const a = (foco && h.id !== foco ? .25 : 1) * Math.max(.25, prof) * Math.min(1, crece * 3)
                let lx, ly, izq
                if (vista === "tiempo") { lx = q[0] - 14; ly = q[1]; izq = true }
                else {
                    const dx = q[0] - cx, dy = q[1] - cy, l = Math.hypot(dx, dy) || 1
                    izq = dx < 0
                    const ex = q[0] + dx / l * 34, ey = q[1] + dy / l * 26
                    lx = ex + (izq ? -14 : 14); ly = ey
                    ctx.strokeStyle = "rgba(" + fg + "," + (a * .45).toFixed(3) + ")"; ctx.lineWidth = 1
                    ctx.beginPath(); ctx.moveTo(q[0], q[1]); ctx.lineTo(ex, ey); ctx.lineTo(lx, ly); ctx.stroke()
                }
                ctx.strokeStyle = tinte(h.id, a * .95); ctx.lineWidth = 1.5
                ctx.beginPath(); ctx.arc(q[0], q[1], 6.5 * q[3], 0, 6.2832); ctx.stroke()
                ctx.fillStyle = tinte(h.id, a); ctx.beginPath(); ctx.arc(q[0], q[1], 2.2 * q[3], 0, 6.2832); ctx.fill()
                hubsModel.set(i, { lx: lx, ly: ly, a: a, izq: izq })
            }
            // recuerdos: de atrás hacia adelante, con brillo
            recs.sort((u, v) => v.q[2] - u.q[2])
            let cerca = null, dmin = 16
            for (const o of recs) {
                const r = o.p.rec, q = o.q, a = Math.max(0, Math.min(1, o.a))
                const rad = (1.7 + Math.min(4.2, Math.sqrt(r.usos || 1) * 1.15)) * q[3] * Math.sqrt(zoom)
                if (esc.calidad >= .5) {
                    const g = ctx.createRadialGradient(q[0], q[1], 0, q[0], q[1], rad * 6)
                    g.addColorStop(0, tinte(r.tema, .34 * a)); g.addColorStop(1, tinte(r.tema, 0))
                    ctx.fillStyle = g; ctx.beginPath(); ctx.arc(q[0], q[1], rad * 6, 0, 6.2832); ctx.fill()
                }
                ctx.fillStyle = "rgba(" + fg + "," + a.toFixed(3) + ")"
                ctx.beginPath(); ctx.arc(q[0], q[1], rad, 0, 6.2832); ctx.fill()
                const esSel = sel && sel.id === r.id, esHov = hover && hover.id === r.id
                if (esSel || esHov) {
                    ctx.strokeStyle = "rgba(" + fg + "," + (esSel ? .9 : .55) + ")"; ctx.lineWidth = 1.2
                    ctx.beginPath(); ctx.arc(q[0], q[1], rad + 6 + (esSel ? Math.sin(Date.now() / 260) * 1.5 : 0), 0, 6.2832); ctx.stroke()
                }
                o.d = Math.hypot(q[0] - mx, q[1] - my)
                if (o.d < dmin && a > .2) { dmin = o.d; cerca = r }
            }
            if ((cerca ? cerca.id : "") !== (hover ? hover.id : "")) hover = cerca
            // textos de los recuerdos al acercarse (o los del tema enfocado)
            const verTextos = zoom > 1.45 || foco !== "" || busqueda !== ""
            const cand = verTextos ? recs.filter(o => o.a > .35 && o.q[2] < .25).sort((u, v) => Math.hypot(u.q[0] - cx, u.q[1] - cy) - Math.hypot(v.q[0] - cx, v.q[1] - cy)).slice(0, 7) : []
            for (let i = 0; i < 7; i++) {
                if (i < cand.length) {
                    const o = cand[i], txt = o.p.rec.texto.length > 46 ? o.p.rec.texto.slice(0, 44) + "…" : o.p.rec.texto
                    if (i >= etiquetas.count) etiquetas.append({ t: txt, x0: o.q[0], y0: o.q[1], a: Math.min(1, o.a) })
                    else etiquetas.set(i, { t: txt, x0: o.q[0], y0: o.q[1], a: Math.min(1, o.a) })
                } else if (i < etiquetas.count) etiquetas.setProperty(i, "a", 0)
            }
            // eje de meses en la línea de tiempo
            if (vista === "tiempo" && morph > .6) {
                ctx.fillStyle = "rgba(" + fg + "," + ((morph - .6) * 1.2).toFixed(3) + ")"
                ctx.font = "11px '" + mono + "'"
                const marcas = 6
                for (let i = 0; i <= marcas; i++) {
                    const ts = esc.tMin + (esc.tMax - esc.tMin) * i / marcas, q = proy(-0.62 + 1.86 * i / marcas, .82, 0)
                    const t = marca(ts, esc.tMax - esc.tMin)
                    ctx.fillText(t, q[0] - ctx.measureText(t).width / 2, q[1])
                    ctx.fillRect(q[0], q[1] - 22, 1, 6)
                }
            }
            // calidad automática: si el PC no alcanza ~45 cuadros por segundo, se dibuja menos polvo y sin brillos
            const dur = Date.now() - t0
            esc.media = esc.media * .95 + dur * .05
            if (esc.media > 22 && esc.calidad > .25) { esc.calidad /= 2; esc.media = 12 }
            else if (esc.media < 7 && esc.calidad < 1) { esc.calidad *= 2; esc.media = 12 }
        }

        MouseArea {
            id: raton
            anchors.fill: parent
            hoverEnabled: true
            enabled: vista !== "lista"
            acceptedButtons: Qt.LeftButton
            property real px: 0
            property real py: 0
            property real movido: 0
            cursorShape: hover ? Qt.PointingHandCursor : (pressed ? Qt.ClosedHandCursor : Qt.OpenHandCursor)
            onPressed: e => { px = e.x; py = e.y; movido = 0 }
            onPositionChanged: e => {
                mx = e.x; my = e.y
                if (!pressed) return
                const dx = e.x - px, dy = e.y - py
                movido += Math.abs(dx) + Math.abs(dy)
                if (movido > 4 && vista !== "tiempo") { arrastrando = true; objetivoY = NaN; rotY += dx * .006; rotX = Math.max(-1.45, Math.min(1.45, rotX + dy * .004)) }
                px = e.x; py = e.y
            }
            onReleased: { if (movido < 5) sel = hover; arrastrando = false }
            onExited: { mx = -1000; my = -1000 }
            onDoubleClicked: { zoom = 1; foco = ""; sel = null }
            onWheel: w => { zoom = Math.max(.6, Math.min(4, zoom * (1 + w.angleDelta.y * .0011))) }
        }

        // etiquetas de los temas
        Repeater {
            model: hubsModel
            delegate: Rectangle {
                required property string hid
                required property string nombre
                required property int n
                required property real lx
                required property real ly
                required property real a
                required property bool izq
                x: Math.max(4, Math.min(lienzo.width - width - 8, izq ? lx - width : lx)); y: Math.max(8, Math.min(lienzo.height - height - 8, ly - height / 2))
                width: fila.implicitWidth + 16; height: 24; radius: 6
                color: Qt.rgba(c.bg.r, c.bg.g, c.bg.b, .72)
                border.width: 1; border.color: foco === hid ? c.line2 : c.line
                opacity: a
                Row { id: fila; anchors.centerIn: parent; spacing: 7
                    Rectangle { width: 6; height: 6; radius: 2; color: tinteQt(hid); anchors.verticalCenter: parent.verticalCenter }
                    Text { text: nombre; font.family: fuente; font.pixelSize: 12; font.weight: Font.DemiBold; color: c.fg; anchors.verticalCenter: parent.verticalCenter }
                    Text { text: n > 0 ? n : ""; visible: n > 0; font.family: mono; font.pixelSize: 11; color: c.mut; anchors.verticalCenter: parent.verticalCenter } }
                MouseArea { anchors.fill: parent; cursorShape: Qt.PointingHandCursor; onClicked: enfocar(hid) }
            }
        }
        // textos de recuerdos cercanos
        Repeater {
            model: etiquetas
            delegate: Text {
                required property string t
                required property real x0
                required property real y0
                required property real a
                x: x0 + 10 + implicitWidth > lienzo.width - 8 ? x0 - 10 - implicitWidth : x0 + 10; y: y0 - height / 2
                text: t; font.family: fuente; font.pixelSize: 11; color: c.fg2
                opacity: a * .85
                Behavior on opacity { NumberAnimation { duration: 250 } }
            }
        }
        // ficha flotante al pasar el mouse
        Rectangle {
            id: globo
            visible: opacity > 0
            opacity: hover && (!sel || sel.id !== hover.id) && !arrastrando ? 1 : 0
            Behavior on opacity { NumberAnimation { duration: 140 } }
            x: Math.min(parent.width - width - 12, mx + 16); y: Math.max(12, my - height - 12)
            width: Math.min(300, Math.max(tg.implicitWidth, mg.implicitWidth) + 26); height: cg.implicitHeight + 20
            radius: 10; color: c.raised; border.width: 1; border.color: c.line2
            Column { id: cg; x: 13; y: 10; width: parent.width - 26; spacing: 4
                Text { id: tg; width: parent.width; text: hover ? hover.texto : ""; wrapMode: Text.Wrap; font.family: fuente; font.pixelSize: 13; color: c.fg }
                Text { id: mg; text: hover ? (datos.nombres[hover.tema] || "") + " · " + fecha(hover.creado) : ""; font.family: fuente; font.pixelSize: 11; color: c.mut } }
        }
    }

    // fecha grande mientras «crece»
    Text {
        anchors { right: parent.right; rightMargin: 28; bottom: pie.top; bottomMargin: 8 }
        visible: animCrece.running
        text: mesLargo(esc.tMin + (esc.tMax - esc.tMin) * crece)
        font.family: fuente; font.pixelSize: 28; font.weight: Font.Light; color: c.fg2
    }

    // ---------------------------------------------------------------- panel de temas
    Rectangle {
        id: panel
        width: 248
        anchors { top: parent.top; bottom: parent.bottom; left: parent.left }
        color: "transparent"
        ColumnLayout {
            anchors.fill: parent; anchors.margins: 20; anchors.topMargin: 18
            spacing: 2
            RowLayout { spacing: 10
                Text { text: "neurology"; font.family: iconos; font.pixelSize: 22; color: c.fg }
                Text { text: "Memoria"; font.family: fuente; font.pixelSize: 20; font.weight: Font.DemiBold; color: c.fg } }
            Text { text: "Lo que Shade sabe de ti"; font.family: fuente; font.pixelSize: 13; color: c.mut; Layout.bottomMargin: 18 }
            Repeater {
                model: [{ id: "", nombre: "Todo", n: nRec }].concat(datos.temas || [])
                delegate: Rectangle {
                    id: filaTema
                    required property var modelData
                    required property int index
                    Layout.fillWidth: true; height: 34; radius: 8
                    color: foco === modelData.id ? c.sel : (ht.hovered ? c.hover : "transparent")
                    Behavior on color { ColorAnimation { duration: 150 } }
                    HoverHandler { id: ht }
                    opacity: 0; property real dx: -8
                    transform: Translate { x: filaTema.dx }
                    Component.onCompleted: entra.start()
                    ParallelAnimation { id: entra
                        PauseAnimation { duration: index * 45 }
                        NumberAnimation { target: filaTema; property: "opacity"; to: 1; duration: 380; easing.type: Easing.OutCubic }
                        NumberAnimation { target: filaTema; property: "dx"; to: 0; duration: 520; easing.type: Easing.OutQuint } }
                    Rectangle { x: 12; anchors.verticalCenter: parent.verticalCenter; width: 8; height: 8; radius: 2
                                color: modelData.id ? tinteQt(modelData.id) : c.fg2 }
                    Text { x: 30; anchors.verticalCenter: parent.verticalCenter; text: modelData.nombre; font.family: fuente; font.pixelSize: 14; color: c.fg }
                    Text { anchors { right: parent.right; rightMargin: 12; verticalCenter: parent.verticalCenter }
                           text: modelData.n > 0 ? modelData.n : ""; font.family: mono; font.pixelSize: 12; color: c.mut }
                    MouseArea { anchors.fill: parent; cursorShape: Qt.PointingHandCursor; onClicked: modelData.id ? enfocar(modelData.id) : (foco = "") }
                }
            }
            Rectangle { Layout.fillWidth: true; Layout.topMargin: 14; Layout.bottomMargin: 12; height: 1; color: c.line }
            Text { Layout.fillWidth: true; wrapMode: Text.Wrap; font.family: fuente; font.pixelSize: 12; color: c.mut; lineHeight: 1.25
                   text: nRec + (nRec === 1 ? " recuerdo" : " recuerdos") + " · " + nChats + (nChats === 1 ? " conversación" : " conversaciones")
                         + "\nCada punto es real: los que brillan son recuerdos y el polvo, tus mensajes. Más grande es más usado." }
            Item { Layout.fillHeight: true }
            // interruptor
            RowLayout {
                Layout.fillWidth: true; spacing: 10
                Column { Layout.fillWidth: true; spacing: 2
                    Text { text: "Recordar automáticamente"; font.family: fuente; font.pixelSize: 13; color: c.fg }
                    Text { text: "Todo queda en este PC"; font.family: fuente; font.pixelSize: 11; color: c.mut } }
                Rectangle {
                    width: 38; height: 22; radius: 11
                    color: datos.activa ? c.pri : c.sel
                    Behavior on color { ColorAnimation { duration: 200 } }
                    Rectangle { width: 16; height: 16; radius: 8; y: 3; x: datos.activa ? 19 : 3; color: datos.activa ? c.priFg : c.mut
                                Behavior on x { NumberAnimation { duration: 260; easing.type: Easing.OutBack } } }
                    MouseArea { anchors.fill: parent; cursorShape: Qt.PointingHandCursor; onClicked: shade.activarMemoria(!datos.activa) }
                }
            }
            Text {
                Layout.topMargin: 14
                text: confirmar.visible ? "" : "Borrar toda la memoria"
                visible: nRec > 0
                font.family: fuente; font.pixelSize: 12; color: mb.containsMouse ? c.fg : c.mut
                MouseArea { id: mb; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: confirmar.visible = true }
            }
            Rectangle {
                id: confirmar
                visible: false
                Layout.fillWidth: true; height: cc.implicitHeight + 20; radius: 10; color: c.raised; border.width: 1; border.color: c.line2
                Column { id: cc; x: 12; y: 10; width: parent.width - 24; spacing: 10
                    Text { width: parent.width; wrapMode: Text.Wrap; text: "Shade olvidará los " + nRec + " recuerdos. No se puede deshacer."; font.family: fuente; font.pixelSize: 12; color: c.fg2 }
                    Row { spacing: 8
                        BotonTexto { texto: "Borrar"; primario: true; onClic: { shade.borrarMemoria(); confirmar.visible = false; sel = null } }
                        BotonTexto { texto: "Cancelar"; onClic: confirmar.visible = false } } }
            }
        }
    }

    // ---------------------------------------------------------------- cabecera
    Row {
        anchors { top: parent.top; right: parent.right; topMargin: 12; rightMargin: 12 }
        spacing: 6
        BotonTexto { texto: "Ver cómo creció"; icono: "play_arrow"; visible: nPuntos > 0 && vista !== "lista"; onClic: verCrecer() }
        BotonTexto { texto: "Revisar chats anteriores"; icono: "history"; visible: nChats > 0 && !aprendiendo; onClic: shade.aprenderDeChats() }
        Rectangle { width: 36; height: 36; radius: 10; color: mc.containsMouse ? c.hover : "transparent"
            Text { anchors.centerIn: parent; text: "close"; font.family: iconos; font.pixelSize: 20; color: mc.containsMouse ? c.fg : c.mut }
            MouseArea { id: mc; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: volver() } }
    }
    // progreso al revisar chats anteriores
    Rectangle {
        anchors { top: parent.top; topMargin: 62; horizontalCenter: lienzo.horizontalCenter }
        visible: opacity > 0; opacity: aprendiendo ? 1 : 0
        Behavior on opacity { NumberAnimation { duration: 250 } }
        width: fp.implicitWidth + 28; height: 40; radius: 20; color: c.raised; border.width: 1; border.color: c.line
        Row { id: fp; anchors.centerIn: parent; spacing: 12
            Text { anchors.verticalCenter: parent.verticalCenter; font.family: fuente; font.pixelSize: 13; color: c.fg2
                   text: "Revisando chats anteriores · " + progHecho + " de " + progTotal + (progNuevos ? " · " + progNuevos + " nuevos" : "") }
            Rectangle { anchors.verticalCenter: parent.verticalCenter; width: 90; height: 3; radius: 2; color: c.line
                Rectangle { height: parent.height; radius: 2; color: c.fg2; width: parent.width * (progTotal ? progHecho / progTotal : 0)
                            Behavior on width { NumberAnimation { duration: 400; easing.type: Easing.OutCubic } } } }
            Text { anchors.verticalCenter: parent.verticalCenter; text: "Detener"; font.family: fuente; font.pixelSize: 13; font.weight: Font.DemiBold; color: c.fg
                   MouseArea { anchors.fill: parent; cursorShape: Qt.PointingHandCursor; onClicked: shade.detenerAprender() } } }
    }

    // ---------------------------------------------------------------- estado vacío
    Column {
        anchors.centerIn: lienzo
        visible: nRec === 0 && !aprendiendo
        spacing: 10; width: 400
        Text { anchors.horizontalCenter: parent.horizontalCenter; text: datos.activa ? "Todavía no hay recuerdos" : "La memoria está apagada"
               font.family: fuente; font.pixelSize: 20; font.weight: Font.DemiBold; color: c.fg }
        Text { width: parent.width; horizontalAlignment: Text.AlignHCenter; wrapMode: Text.Wrap; font.family: fuente; font.pixelSize: 14; color: c.mut; lineHeight: 1.3
               text: datos.activa ? "Shade irá anotando lo importante mientras conversan: tus proyectos, tus gustos y cómo prefieres que te responda. También puedes decirle «recuerda que…»."
                                  : "Actívala para que Shade recuerde lo importante entre conversaciones. Nada sale de este PC." }
        Item { width: 1; height: 6 }
        BotonTexto { anchors.horizontalCenter: parent.horizontalCenter; primario: true
                     texto: datos.activa ? "Revisar mis chats anteriores" : "Activar la memoria"; visible: !datos.activa || nChats > 0
                     onClic: datos.activa ? shade.aprenderDeChats() : shade.activarMemoria(true) }
    }

    // ---------------------------------------------------------------- lista
    ListView {
        id: lista
        anchors { left: lienzo.left; right: lienzo.right; top: parent.top; bottom: pie.top; topMargin: 64; leftMargin: 24; rightMargin: 24 }
        visible: opacity > 0; opacity: vista === "lista" ? 1 : 0
        Behavior on opacity { NumberAnimation { duration: 350 } }
        clip: true; spacing: 2
        model: ListModel { id: filas }
        function reconstruir() {
            filas.clear()
            const rs = (datos.recuerdos || []).filter(r => (!foco || r.tema === foco) && coincide(r))
            rs.sort((a, b) => a.tema === b.tema ? b.creado - a.creado : (a.tema < b.tema ? -1 : 1))
            for (const r of rs) filas.append({ rid: r.id, texto: r.texto, tema: r.tema, temaNombre: datos.nombres[r.tema] || r.tema, meta: fecha(r.creado) + (r.chatTitulo ? " · " + r.chatTitulo : ""), chat: r.chat || "" })
        }
        section.property: "temaNombre"
        section.delegate: Text { required property string section; text: section; font.family: fuente; font.pixelSize: 12; font.weight: Font.DemiBold; color: c.mut; topPadding: 16; bottomPadding: 6; leftPadding: 4 }
        delegate: Rectangle {
            required property string rid
            required property string texto
            required property string tema
            required property string meta
            required property string chat
            width: lista.width; height: Math.max(52, colF.implicitHeight + 18); radius: 10
            color: hf.hovered ? c.hover : "transparent"
            HoverHandler { id: hf }
            Rectangle { x: 12; y: 20; width: 6; height: 6; radius: 2; color: tinteQt(tema) }
            Column { id: colF; x: 30; anchors.verticalCenter: parent.verticalCenter; width: parent.width - 30 - 110; spacing: 3
                Text { width: parent.width; text: texto; wrapMode: Text.Wrap; font.family: fuente; font.pixelSize: 14; color: c.fg }
                Text { text: meta; font.family: fuente; font.pixelSize: 11; color: c.mut } }
            Row { anchors { right: parent.right; rightMargin: 8; verticalCenter: parent.verticalCenter } spacing: 2; opacity: hf.hovered ? 1 : 0
                Behavior on opacity { NumberAnimation { duration: 150 } }
                BotonIcono2 { icono: "chat_bubble"; visible: chat !== ""; onClic: abrirChat(chat) }
                BotonIcono2 { icono: "edit"; onClic: { sel = datos.recuerdos.find(r => r.id === rid) || null; ficha.editar() } }
                BotonIcono2 { icono: "delete"; onClic: shade.olvidarRecuerdo(rid) } }
        }
    }
    onBusquedaChanged: lista.reconstruir()
    onFocoChanged: lista.reconstruir()

    // ---------------------------------------------------------------- ficha del recuerdo elegido
    Rectangle {
        id: ficha
        width: 320
        anchors { top: parent.top; topMargin: 60 }
        x: sel ? parent.width - width - 20 : parent.width + 20
        Behavior on x { NumberAnimation { duration: 480; easing.type: Easing.OutQuint } }
        opacity: sel ? 1 : 0
        Behavior on opacity { NumberAnimation { duration: 250 } }
        height: cf.implicitHeight + 36
        radius: 14; color: c.raised; border.width: 1; border.color: c.line2
        property bool editando: false
        property var ultimo: null
        function editar() { editando = true; campo.text = sel ? sel.texto : ""; campo.forceActiveFocus() }
        Connections { target: mem; function onSelChanged() { if (sel) ficha.ultimo = sel; ficha.editando = false } }
        readonly property var r: sel || ultimo
        Column {
            id: cf; x: 18; y: 18; width: parent.width - 36; spacing: 12
            Row { spacing: 8
                Rectangle { width: 8; height: 8; radius: 2; color: ficha.r ? tinteQt(ficha.r.tema) : c.mut; anchors.verticalCenter: parent.verticalCenter }
                Text { text: ficha.r ? (datos.nombres[ficha.r.tema] || "") : ""; font.family: fuente; font.pixelSize: 12; font.weight: Font.DemiBold; color: c.fg2 } }
            Text { visible: !ficha.editando; width: parent.width; text: ficha.r ? ficha.r.texto : ""; wrapMode: Text.Wrap; font.family: fuente; font.pixelSize: 17; color: c.fg; lineHeight: 1.2 }
            Rectangle {
                visible: ficha.editando; width: parent.width; height: Math.max(60, campo.implicitHeight + 16); radius: 8; color: c.input; border.width: 1; border.color: c.line2
                TextArea { id: campo; anchors.fill: parent; anchors.margins: 4; wrapMode: TextArea.Wrap; font.family: fuente; font.pixelSize: 15; color: c.fg
                           background: null; selectByMouse: true
                           Keys.onReturnPressed: e => { if (!(e.modifiers & Qt.ShiftModifier)) { guardarEdicion(); e.accepted = true } else e.accepted = false } }
            }
            Column { spacing: 4
                Text { text: ficha.r ? (ficha.r.origen === "pedido" ? "Se lo pediste el " : "Lo anotó el ") + fecha(ficha.r.creado) : ""; font.family: fuente; font.pixelSize: 12; color: c.mut }
                Text { text: ficha.r ? "Lo ha usado " + (ficha.r.usos || 1) + ((ficha.r.usos || 1) === 1 ? " vez" : " veces") : ""; font.family: fuente; font.pixelSize: 12; color: c.mut } }
            Rectangle {
                visible: ficha.r && ficha.r.chatTitulo
                width: parent.width; height: 40; radius: 10; color: hc.hovered ? c.hover : c.sel
                HoverHandler { id: hc }
                Row { x: 12; anchors.verticalCenter: parent.verticalCenter; spacing: 10; width: parent.width - 24
                    Text { text: "chat_bubble"; font.family: iconos; font.pixelSize: 17; color: c.fg2; anchors.verticalCenter: parent.verticalCenter }
                    Text { width: parent.width - 60; text: ficha.r ? ficha.r.chatTitulo : ""; elide: Text.ElideRight; font.family: fuente; font.pixelSize: 13; color: c.fg; anchors.verticalCenter: parent.verticalCenter } }
                Text { anchors { right: parent.right; rightMargin: 12; verticalCenter: parent.verticalCenter } text: "arrow_forward"; font.family: iconos; font.pixelSize: 16; color: c.mut }
                MouseArea { anchors.fill: parent; cursorShape: Qt.PointingHandCursor; onClicked: if (ficha.r) abrirChat(ficha.r.chat) }
            }
            Row { spacing: 8
                BotonTexto { texto: ficha.editando ? "Guardar" : "Editar"; primario: ficha.editando; onClic: ficha.editando ? guardarEdicion() : ficha.editar() }
                BotonTexto { texto: ficha.editando ? "Cancelar" : "Olvidar"; onClic: { if (ficha.editando) ficha.editando = false; else { shade.olvidarRecuerdo(sel.id); sel = null } } } }
        }
        Rectangle { anchors { right: parent.right; top: parent.top; margins: 8 } width: 28; height: 28; radius: 8; color: mx2.containsMouse ? c.hover : "transparent"
            Text { anchors.centerIn: parent; text: "close"; font.family: iconos; font.pixelSize: 16; color: c.mut }
            MouseArea { id: mx2; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: sel = null } }
    }
    function guardarEdicion() { if (sel && campo.text.trim()) shade.editarRecuerdo(sel.id, campo.text.trim()); ficha.editando = false }

    // ---------------------------------------------------------------- pie: vistas y buscador
    Item {
        id: pie
        anchors { left: lienzo.left; right: parent.right; bottom: parent.bottom; leftMargin: 24; rightMargin: 20 }
        height: 56
        Row {
            id: pestanas
            anchors.verticalCenter: parent.verticalCenter
            spacing: 22
            Repeater {
                model: [{ v: "constelacion", t: "Constelación" }, { v: "galaxia", t: "Galaxia" }, { v: "tiempo", t: "Línea de tiempo" }, { v: "lista", t: "Lista" }]
                delegate: Text {
                    required property var modelData
                    text: modelData.t; font.family: fuente; font.pixelSize: 13; font.weight: vista === modelData.v ? Font.DemiBold : Font.Normal
                    color: vista === modelData.v ? c.fg : (mt.containsMouse ? c.fg2 : c.mut)
                    Behavior on color { ColorAnimation { duration: 150 } }
                    MouseArea { id: mt; anchors.fill: parent; anchors.margins: -6; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: vista = modelData.v }
                    onXChanged: if (vista === modelData.v) { raya.x = x; raya.width = width }
                    Component.onCompleted: if (vista === modelData.v) { raya.x = x; raya.width = width }
                    Connections { target: mem; function onVistaChanged() { if (vista === modelData.v) { raya.x = x; raya.width = width } } }
                }
            }
        }
        Rectangle { id: raya; y: pestanas.y + pestanas.height + 5; height: 2; radius: 1; color: c.fg
                    Behavior on x { NumberAnimation { duration: 380; easing.type: Easing.OutQuint } }
                    Behavior on width { NumberAnimation { duration: 380; easing.type: Easing.OutQuint } } }
        Rectangle {
            anchors { right: parent.right; verticalCenter: parent.verticalCenter }
            width: 260; height: 36; radius: 10; color: c.input; border.width: 1; border.color: q.activeFocus ? c.line2 : c.line
            Behavior on border.color { ColorAnimation { duration: 150 } }
            Text { x: 10; anchors.verticalCenter: parent.verticalCenter; text: "search"; font.family: iconos; font.pixelSize: 18; color: c.mut }
            TextField { id: q; anchors { left: parent.left; right: parent.right; verticalCenter: parent.verticalCenter; leftMargin: 32; rightMargin: 8 }
                        placeholderText: "Busca en tu memoria"; placeholderTextColor: c.mut2; color: c.fg; font.family: fuente; font.pixelSize: 13
                        background: null; onTextChanged: busqueda = text.trim()
                        Keys.onEscapePressed: { text = ""; focus = false } }
        }
    }

    // ---------------------------------------------------------------- piezas
    component BotonTexto: Rectangle {
        id: bt
        property string texto: ""
        property string icono: ""
        property bool primario: false
        signal clic()
        height: 34; radius: 10; width: fb.implicitWidth + 26
        color: primario ? (mbt.containsMouse ? Qt.darker(c.pri, 1.08) : c.pri) : (mbt.containsMouse ? c.hover : "transparent")
        border.width: primario ? 0 : 1; border.color: c.line2
        Behavior on color { ColorAnimation { duration: 150 } }
        scale: mbt.pressed ? .96 : 1
        Behavior on scale { NumberAnimation { duration: 220; easing.type: Easing.OutBack } }
        Row { id: fb; anchors.centerIn: parent; spacing: 6
            Text { visible: bt.icono !== ""; text: bt.icono; font.family: iconos; font.pixelSize: 17; color: bt.primario ? c.priFg : c.fg2; anchors.verticalCenter: parent.verticalCenter }
            Text { text: bt.texto; font.family: fuente; font.pixelSize: 13; font.weight: Font.DemiBold; color: bt.primario ? c.priFg : c.fg; anchors.verticalCenter: parent.verticalCenter } }
        MouseArea { id: mbt; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: bt.clic() }
    }
    component BotonIcono2: Rectangle {
        id: bi
        property string icono: ""
        signal clic()
        width: 32; height: 32; radius: 8; color: mbi.containsMouse ? c.sel : "transparent"
        Text { anchors.centerIn: parent; text: bi.icono; font.family: iconos; font.pixelSize: 17; color: mbi.containsMouse ? c.fg : c.mut }
        MouseArea { id: mbi; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: bi.clic() }
    }

    Keys.onEscapePressed: sel ? (sel = null) : volver()
}
