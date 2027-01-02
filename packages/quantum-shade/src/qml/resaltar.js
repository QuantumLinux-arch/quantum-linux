.pragma library
// Resaltado de sintaxis liviano, línea por línea, para la tarjeta en vivo de Orion.
// Devuelve StyledText (<font color>) con los espacios protegidos para que no se junten.

const PALABRAS = {
    py: "False None True and as assert async await break class continue def del elif else except finally for from global if import in is lambda nonlocal not or pass raise return try while with yield self print len range",
    js: "async await break case catch class const continue default delete do else export extends false finally for function if import in instanceof let new null of return static super switch this throw true try typeof undefined var void while yield document window console",
    c: "auto break case char const continue default do double else enum extern float for if int long return short signed sizeof static struct switch typedef union unsigned void volatile while include define bool true false nullptr class public private namespace using std",
    rs: "as break const continue crate else enum extern false fn for if impl in let loop match mod move mut pub ref return self Self static struct super trait true type unsafe use where while",
    go: "break case chan const continue default defer else fallthrough for func go goto if import interface map package range return select struct switch type var true false nil",
    java: "abstract boolean break case catch class continue default do else extends final finally for if implements import int new null package private protected public return static super switch this throw try void while true false String",
    sh: "if then else elif fi for while do done case esac function return in echo export local sudo cd exit set read",
    qml: "import property alias signal function readonly required var string int real bool if else return true false parent id"
}
PALABRAS.ts = PALABRAS.js + " interface type enum implements private public readonly number string boolean any"
PALABRAS.html = PALABRAS.js
PALABRAS.cpp = PALABRAS.c

// Paleta sobria, al estilo de Shade: escala de grises con jerarquía (palabras clave más brillantes, comentarios apagados)
const OSCURO = { kw: "#FFFFFF", str: "#B9B9B9", com: "#5E5E5E", num: "#D9D9D9", tag: "#F0F0F0", attr: "#CFCFCF", prop: "#E2E2E2", fn: "#EDEDED" }
const CLARO  = { kw: "#000000", str: "#5A5A5A", com: "#A3A3A3", num: "#2A2A2A", tag: "#111111", attr: "#3A3A3A", prop: "#262626", fn: "#161616" }

function esc(t) {
    return t.replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;").replace(/\t/g, "    ").replace(/ /g, "&nbsp;")
}

const cache = {}
function reglas(lang) {
    if (cache[lang]) return cache[lang]
    const r = []   // [fuente, tipo]
    const hash = lang === "py" || lang === "sh"
    const html = lang === "html"
    if (html) r.push(["<!--.*?(?:-->|$)", "com"])
    if (hash) r.push(["#.*$", "com"])
    else if (lang !== "json" && lang !== "md" && lang !== "txt") r.push(["//.*$|/\\*.*?(?:\\*/|$)", "com"])
    r.push(["\"(?:\\\\.|[^\"\\\\])*\"?|'(?:\\\\.|[^'\\\\])*'?|`(?:\\\\.|[^`\\\\])*`?", "str"])
    if (html) { r.push(["</?[A-Za-z][\\w-]*|/?>", "tag"]); r.push(["\\b[\\w-]+(?==)", "attr"]) }
    if (html || lang === "css") r.push(["--?[\\w-]+(?=\\s*:)|\\b[a-z-]+(?=\\s*:[^:])", "prop"])
    if (lang === "json") r.push(["\\b(?:true|false|null)\\b", "kw"])
    r.push(["#[0-9a-fA-F]{3,8}\\b|\\b\\d+(?:\\.\\d+)?(?:px|rem|em|%|s|ms|vh|vw|deg)?\\b", "num"])
    const kw = PALABRAS[lang]
    if (kw) r.push(["\\b(?:" + kw.split(" ").join("|") + ")\\b", "kw"])
    if (lang !== "json" && lang !== "md" && lang !== "txt" && lang !== "css") r.push(["\\b[A-Za-z_]\\w*(?=\\()", "fn"])
    if (lang === "md") r.push(["^#{1,6}.*$|\\*\\*[^*]+\\*\\*", "kw"])
    const todo = new RegExp(r.map(x => "(" + x[0] + ")").join("|"), "g")
    cache[lang] = { re: todo, tipos: r.map(x => x[1]) }
    return cache[lang]
}

function resaltar(linea, lang, oscuro) {
    if (!linea) return ""
    const pal = oscuro ? OSCURO : CLARO
    const { re, tipos } = reglas(lang || "txt")
    re.lastIndex = 0
    let out = "", i = 0, m
    while ((m = re.exec(linea)) !== null) {
        if (m[0] === "") { re.lastIndex++; continue }
        let k = 1; while (k < m.length && m[k] === undefined) k++
        out += esc(linea.slice(i, m.index))
        const col = pal[tipos[k - 1]]
        const t = esc(m[0])
        out += tipos[k - 1] === "com" ? "<i><font color=\"" + col + "\">" + t + "</font></i>" : "<font color=\"" + col + "\">" + t + "</font>"
        i = m.index + m[0].length
    }
    return out + esc(linea.slice(i))
}
