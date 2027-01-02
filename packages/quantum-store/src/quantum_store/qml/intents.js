// Intenciones del buscador: si escribes lo que quieres HACER («algo como Photoshop», «trabajos del colegio»),
// la tienda lo entiende, busca con las palabras correctas y te recomienda apps conocidas.
// k: expresión que reconoce la frase · t: lo que entendimos · q: búsqueda real en las fuentes
// apps: recomendadas (key, nombre, ícono del tema, resumen, etiquetas). Las etiquetas «Se parece a…» van en violeta.
.pragma library

var LISTA = [
    { id: "crear", k: /^para crear$|creativ|crear contenido/i,
      t: "Buscas <b>crear</b>: dibujo, fotos, 3D y video", q: "graphics",
      apps: [
        ["flathub:org.kde.krita", "Krita", "org.kde.krita", "Dibujo digital con pinceles realistas y animación.", ["Para dibujar", "Gratis"]],
        ["flathub:org.gimp.GIMP", "GIMP", "org.gimp.GIMP", "Retoque de fotos con capas y filtros.", ["Se parece a Photoshop"]],
        ["flathub:org.blender.Blender", "Blender", "org.blender.Blender", "Modelado 3D, animación y efectos.", ["3D"]],
        ["flathub:org.kde.kdenlive", "Kdenlive", "org.kde.kdenlive", "Edición de video con línea de tiempo.", ["Se parece a Premiere"]],
        ["flathub:org.inkscape.Inkscape", "Inkscape", "org.inkscape.Inkscape", "Logos y dibujo vectorial.", ["Se parece a Illustrator"]]] },
    { id: "fotos", k: /photoshop|lightroom|foto|retoc|imagen|paint\.?net/i,
      t: "Buscas un <b>editor de fotos</b>, como Photoshop en Windows", q: "photo editor",
      apps: [
        ["flathub:org.gimp.GIMP", "GIMP", "org.gimp.GIMP", "Retoque de fotos con capas, máscaras y filtros. El más parecido a Photoshop.", ["Se parece a Photoshop", "Gratis"]],
        ["flathub:org.kde.krita", "Krita", "org.kde.krita", "Ideal si dibujas con tableta: pinceles realistas y animación.", ["Para dibujar", "Gratis"]],
        ["flathub:org.darktable.Darktable", "darktable", "org.darktable.Darktable", "Revela las fotos RAW de tu cámara.", ["Se parece a Lightroom"]],
        ["flathub:com.github.PintaProject.Pinta", "Pinta", "pinta", "Simple y liviano para recortes rápidos.", ["Se parece a Paint.NET", "Fácil"]]] },
    { id: "video", k: /premiere|vegas|capcut|video|tiktok|youtube|edit/i,
      t: "Buscas <b>editar videos</b>", q: "video editor",
      apps: [
        ["flathub:org.kde.kdenlive", "Kdenlive", "org.kde.kdenlive", "Línea de tiempo, efectos y títulos. Exporta para TikTok o YouTube.", ["Se parece a Premiere", "Gratis"]],
        ["flathub:org.shotcut.Shotcut", "Shotcut", "org.shotcut.Shotcut", "Más simple, ideal para empezar a editar.", ["Fácil", "Gratis"]],
        ["flathub:com.obsproject.Studio", "OBS Studio", "com.obsproject.Studio", "Graba tu pantalla o tu juego para después editarlo.", ["Para grabar"]]] },
    { id: "oficina", k: /word|excel|power ?point|office|coleg|estudi|tarea|trabajo|document|presentaci|planilla/i,
      t: "Buscas <b>hacer trabajos</b>: documentos, planillas y presentaciones", q: "office",
      apps: [
        ["flathub:org.libreoffice.LibreOffice", "LibreOffice", "libreoffice-main", "Abre y guarda archivos de Word, Excel y PowerPoint.", ["Se parece a Office", "Gratis"]],
        ["flathub:org.onlyoffice.desktopeditors", "ONLYOFFICE", "onlyoffice-desktopeditors", "Se ve casi igual que Office.", ["Se parece a Office"]],
        ["flathub:md.obsidian.Obsidian", "Obsidian", "obsidian", "Apuntes ordenados, con enlaces entre ellos.", ["Apuntes"]]] },
    { id: "chat", k: /amig|chat|habla|llamad|discord|whats|mensaj|telegram/i,
      t: "Buscas <b>hablar con tus amigos</b>", q: "chat",
      apps: [
        ["flathub:com.discordapp.Discord", "Discord", "com.discordapp.Discord", "Chat, voz y servidores. Comparte pantalla mientras juegas.", ["El más usado"]],
        ["flathub:org.telegram.desktop", "Telegram", "org.telegram.desktop", "Mensajes y grupos, en el PC y el celular.", ["Gratis"]],
        ["flathub:org.signal.Signal", "Signal", "signal-desktop", "Mensajes privados, cifrados de punta a punta.", ["Privado"]]] },
    { id: "dibujo", k: /dibuj|ilustr|illustrator|vector|logo|diseñ/i,
      t: "Buscas <b>dibujar o diseñar</b>", q: "drawing",
      apps: [
        ["flathub:org.kde.krita", "Krita", "org.kde.krita", "Pinceles realistas, capas y animación cuadro a cuadro.", ["Para dibujar", "Gratis"]],
        ["flathub:org.inkscape.Inkscape", "Inkscape", "org.inkscape.Inkscape", "Logos, afiches y dibujo vectorial.", ["Se parece a Illustrator", "Gratis"]]] },
    { id: "stream", k: /grabar|stream|transmit|obs|pantalla/i,
      t: "Buscas <b>grabar o transmitir</b>", q: "obs",
      apps: [
        ["flathub:com.obsproject.Studio", "OBS Studio", "com.obsproject.Studio", "Graba y transmite a Twitch o YouTube.", ["El más usado", "Gratis"]],
        ["flathub:org.audacityteam.Audacity", "Audacity", "audacity", "Limpia y edita el audio de tu micrófono.", ["Audio"]]] },
    { id: "musica", k: /m[uú]sica|spotify|canci|escuch|pel[ií]cula|serie|ver video/i,
      t: "Buscas <b>escuchar música o ver videos</b>", q: "music player",
      apps: [
        ["flathub:com.spotify.Client", "Spotify", "spotify-client", "Tu música y tus listas de siempre.", ["Música"]],
        ["flathub:org.videolan.VLC", "VLC", "org.videolan.VLC", "Reproduce cualquier video o película.", ["Abre todo", "Gratis"]],
        ["flathub:io.bassi.Amberol", "Amberol", "io.bassi.Amberol", "Reproductor de música simple y bonito.", ["Fácil", "Gratis"]]] },
    { id: "tresd", k: /\b3d\b|blender|modelar|anima/i,
      t: "Buscas <b>3D y animación</b>", q: "blender",
      apps: [
        ["flathub:org.blender.Blender", "Blender", "org.blender.Blender", "Modelado, animación y efectos. Lo usan estudios profesionales.", ["Se parece a Maya", "Gratis"]]] },
    { id: "programar", k: /program|c[oó]digo|code|python|javascript/i,
      t: "Buscas <b>programar</b>", q: "code editor",
      apps: [
        ["flathub:com.visualstudio.code", "Visual Studio Code", "com.visualstudio.code", "El editor de código más usado.", ["El más usado"]]] },
    { id: "windows", k: /\.exe|windows|wine/i,
      t: "Buscas <b>usar programas de Windows</b>. En Quantum basta con hacer doble clic en el .exe", q: "bottles",
      apps: [
        ["flathub:com.usebottles.bottles", "Bottles", "com.usebottles.bottles", "Para programas de Windows más difíciles, cada uno en su propia caja.", ["Avanzado"]]] },
];

function buscar(texto) {
    for (var i = 0; i < LISTA.length; i++)
        if (LISTA[i].k.test(texto)) return LISTA[i];
    return null;
}
function porId(id) {
    for (var i = 0; i < LISTA.length; i++) if (LISTA[i].id === id) return LISTA[i];
    return null;
}
