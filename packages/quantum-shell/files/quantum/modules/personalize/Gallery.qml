import QtQuick
import QtQuick.Layouts
import Quickshell
import Quickshell.Io
import qs.services
import qs.components

// Galería de la comunidad: estilos que suben los usuarios al repo QuantumLinux-arch/quantum-estilos (GitHub).
// Se aplican con un clic; «Me gusta» = 👍 en el issue del estilo; «Subir a la galería» saca una captura del
// escritorio y abre el formulario de GitHub con el estilo ya pegado (lo aprueba el equipo con la etiqueta «aprobado»).
Group {
    id: g
    required property var page

    title: I18n.t("Galería de la comunidad")
    help: I18n.t("Estilos creados por la comunidad de Quantum. Aplícalos con un clic, dales «me gusta» o sube el tuyo.")
    icon: "public"

    readonly property string repo: "https://github.com/QuantumLinux-arch/quantum-estilos"
    readonly property string raw: "https://raw.githubusercontent.com/QuantumLinux-arch/quantum-estilos/main/"
    readonly property string cache: (Quickshell.env("XDG_CACHE_HOME") || Quickshell.env("HOME") + "/.cache") + "/quantum/galeria"
    property var list: []
    property string status: "loading"             // loading | ok | error
    property string sort: "top"                    // top | new
    property string busy: ""                       // estilo que se está aplicando
    property bool uploading: false
    readonly property var shown: sort === "top" ? list : list.slice().sort((a, b) => (b.added || "").localeCompare(a.added || ""))

    Component.onCompleted: load()
    function load(): void { status = "loading"; fetch.running = true; }

    // el índice y las capturas se bajan a la caché (así también se ven sin internet la próxima vez)
    Process {
        id: fetch
        command: ["sh", "-c", "mkdir -p \"$1\" && cd \"$1\" && " +
            "if curl -fsSL --max-time 15 --max-filesize 1048576 \"$2index.json\" -o index.new; then mv -f index.new index.json; fi; " +
            "[ -f index.json ] || exit 1; " +
            "for c in $(grep -o '\"captura\": *\"[^\"]*\"' index.json | sed 's/.*\"\\(estilos\\/[^\"]*\\)\"/\\1/' | grep -E '^estilos\\/[A-Za-z0-9._-]+(\\/[A-Za-z0-9._-]+)*$' | grep -v '\\.\\.' | head -n 40); do " +
            "  f=\"$(echo \"$c\" | tr / _)\"; [ -s \"$f\" ] || curl -fsSL --max-time 20 --max-filesize 5242880 \"$2$c\" -o \"$f\" || rm -f \"$f\"; done; cat index.json",
            "sh", g.cache, g.raw]
        stdout: StdioCollector {
            onStreamFinished: {
                try { g.list = JSON.parse(text).estilos ?? []; g.status = "ok"; }
                catch (e) { g.status = "error"; }
            }
        }
        onExited: code => { if (code !== 0) g.status = "error"; }
    }

    // aplicar: se baja el estilo y se aplica (también la forma del shell si la trae)
    Process {
        id: getter
        property var item: null
        stdout: StdioCollector {
            onStreamFinished: {
                const it = getter.item; g.busy = "";
                try {
                    const st = JSON.parse(text);
                    if (!st.settings) throw "sin ajustes";
                    g.page.applyFull("galeria:" + it.id, st);
                    g.page.say(I18n.t("Estilo «") + it.name + I18n.t("» aplicado"));
                } catch (e) { g.page.say(I18n.t("No se pudo descargar el estilo")); }
            }
        }
    }
    function validStyle(p: var): bool {
        if (typeof p !== "string" || p.indexOf("..") >= 0) return false;
        return /^estilos\/[A-Za-z0-9._-]+(\/[A-Za-z0-9._-]+)*\.json$/.test(p);
    }
    function apply(it: var): void {
        if (!it || !validStyle(it.estilo)) { g.page.say(I18n.t("No se pudo descargar el estilo")); return; }
        busy = it.id; getter.item = it;
        getter.command = ["curl", "-fsSL", "--max-time", "15", "--max-filesize", "1048576", raw + it.estilo];
        getter.running = true;
    }

    // ---------------------------------------------------------------- orden
    RowLayout {
        Layout.fillWidth: true
        spacing: 10
        Segmented {
            options: [{ v: "top", t: I18n.t("Populares"), i: "favorite" }, { v: "new", t: I18n.t("Nuevos"), i: "schedule" }]
            value: g.sort
            onPicked: v => g.sort = v
        }
        Item { Layout.fillWidth: true }
        IconButton { icon: "refresh"; iconSize: 20; onClicked: g.load() }
    }

    Txt {
        visible: g.status !== "ok" || g.list.length === 0
        Layout.fillWidth: true
        wrapMode: Text.WordWrap
        color: Theme.fgMuted
        text: g.status === "loading" ? I18n.t("Cargando la galería…")
            : g.status === "error" ? I18n.t("No se pudo cargar la galería. Revisa tu conexión a internet y toca actualizar.")
            : I18n.t("Todavía no hay estilos. ¡Sube el primero!")
    }

    // ---------------------------------------------------------------- estilos
    GridLayout {
        visible: g.list.length > 0
        Layout.fillWidth: true
        columns: g.page.width > 760 ? 3 : 2
        columnSpacing: 14
        rowSpacing: 14
        Repeater {
            model: g.shown
            Rectangle {
                id: card
                required property var modelData
                readonly property bool current: Settings.ui.style === "galeria:" + modelData.id
                Layout.fillWidth: true
                implicitHeight: cc.implicitHeight + 20
                radius: Theme.radius
                color: hov.hovered ? Theme.surfaceHighest : Theme.surfaceHigh
                border.width: current ? 2 : 0
                border.color: Theme.primary
                HoverHandler { id: hov }
                ColumnLayout {
                    id: cc
                    x: 10; y: 10; width: parent.width - 20
                    spacing: 8
                    Rectangle {
                        Layout.fillWidth: true
                        Layout.preferredHeight: width * 9 / 16
                        radius: Theme.radiusSmall
                        color: Theme.surface
                        clip: true
                        Image {
                            anchors.fill: parent
                            source: "file://" + g.cache + "/" + card.modelData.captura.replace(/\//g, "_")
                            sourceSize: Qt.size(480, 270)
                            fillMode: Image.PreserveAspectCrop
                            asynchronous: true
                        }
                        // la forma del shell y el color, como etiqueta
                        Rectangle {
                            visible: !!card.modelData.shell
                            x: 8; y: 8; height: 26; radius: 13
                            width: shT.implicitWidth + 30
                            color: Qt.rgba(0, 0, 0, 0.6)
                            Rectangle { x: 9; anchors.verticalCenter: parent.verticalCenter; width: 10; height: 10; radius: 5; color: card.modelData.accent || Theme.primary }
                            Txt { id: shT; x: 24; anchors.verticalCenter: parent.verticalCenter; color: "white"; font.pixelSize: Theme.textSmall
                                  text: ({ caelestial: "Caelestial", serpantium: "Serpantium", nimbus: "Nimbus", aurora: "Aurora" })[card.modelData.shell] ?? "" }
                        }
                    }
                    Txt { Layout.fillWidth: true; text: card.modelData.name; font.weight: Font.Bold; elide: Text.ElideRight }
                    Txt { Layout.fillWidth: true; text: I18n.t("por ") + (card.modelData.author || "?"); color: Theme.fgMuted; font.pixelSize: Theme.textSmall; elide: Text.ElideRight }
                    Txt { Layout.fillWidth: true; text: card.modelData.description; color: Theme.fgMuted; font.pixelSize: Theme.textSmall; wrapMode: Text.Wrap; maximumLineCount: 2; elide: Text.ElideRight }
                    RowLayout {
                        Layout.fillWidth: true
                        spacing: 8
                        PillButton {
                            primary: !card.current
                            icon: card.current ? "check" : g.busy === card.modelData.id ? "downloading" : "brush"
                            text: card.current ? I18n.t("Aplicado") : I18n.t("Aplicar")
                            onClicked: g.apply(card.modelData)
                        }
                        Item { Layout.fillWidth: true }
                        // me gusta: abre el issue del estilo para darle 👍
                        Rectangle {
                            visible: !!card.modelData.issue
                            implicitWidth: lk.implicitWidth + 24; implicitHeight: 36; radius: 18
                            color: lkA.containsMouse ? Theme.surfaceHighest : Theme.alpha(Theme.fg, 0.06)
                            RowLayout {
                                id: lk
                                anchors.centerIn: parent
                                spacing: 6
                                Icon { text: "favorite"; size: 18; fill: 1; color: "#ff6b8b" }
                                Txt { text: card.modelData.likes ?? 0; font.weight: Font.DemiBold }
                            }
                            MouseArea { id: lkA; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor
                                        onClicked: Qt.openUrlExternally(g.repo + "/issues/" + card.modelData.issue) }
                        }
                    }
                }
            }
        }
    }

    // ---------------------------------------------------------------- subir el tuyo
    component Field: Rectangle {
        property alias text: inp.text
        property string hint: ""
        property int max: 40
        Layout.fillWidth: true
        implicitHeight: 42
        radius: 21
        color: Theme.surfaceHigh
        border.width: 2
        border.color: inp.activeFocus ? Theme.primary : "transparent"
        TextInput {
            id: inp
            anchors.fill: parent; anchors.leftMargin: 18; anchors.rightMargin: 18
            verticalAlignment: TextInput.AlignVCenter
            font.family: Theme.font; font.pixelSize: Theme.textNormal
            color: Theme.fg; selectionColor: Theme.primary
            clip: true
            maximumLength: parent.max
            Txt { anchors.verticalCenter: parent.verticalCenter; visible: !inp.text; text: parent.parent.hint; color: Theme.fgMuted }
        }
    }
    ColumnLayout {
        visible: g.uploading
        Layout.fillWidth: true
        spacing: 10
        Txt { Layout.fillWidth: true; wrapMode: Text.WordWrap; color: Theme.fgMuted
              text: I18n.t("Se guardará una captura de tu escritorio en Imágenes y se abrirá el formulario de la galería en tu navegador, con tu estilo ya pegado. Solo arrastra la captura al formulario y envíalo. Tu fondo, tu ciudad y tus notas no se comparten.") }
        Field { id: upName; hint: I18n.t("Nombre del estilo, por ejemplo «Noche de neón»") }
        Field { id: upNick; hint: I18n.t("Tu nombre o apodo (como en el Discord)") }
        Field { id: upDesc; hint: I18n.t("Una frase sobre tu estilo"); max: 160 }
        Flow {
            Layout.fillWidth: true
            spacing: 10
            PillButton {
                primary: true; icon: "upload"; text: I18n.t("Subir")
                onClicked: {
                    const name = upName.text.trim() || I18n.t("Mi estilo");
                    const desc = upDesc.text.trim() || I18n.t("Creado por ") + (upNick.text.trim() || I18n.t("la comunidad"));
                    const style = JSON.stringify(JSON.parse(g.page.currentStyle(name, desc)));
                    const e = encodeURIComponent;
                    const url = g.repo + "/issues/new?template=nuevo-estilo.yml&title=" + e(I18n.t("Estilo: ") + name) + "&nombre=" + e(name)
                              + "&autor=" + e(upNick.text.trim()) + "&descripcion=" + e(desc) + "&estilo=" + e(style);
                    g.uploading = false;
                    Shell.personalizeOpen = false;         // la captura es del escritorio, sin esta ventana encima
                    Quickshell.execDetached(["sh", "-c",
                        "sleep 1.6; d=\"$(xdg-user-dir PICTURES 2>/dev/null)\"; [ -d \"$d\" ] || d=\"$HOME\"; f=\"$d/estilo-$1.png\"; " +
                        "grim \"$f\" && notify-send -a Quantum -i image-x-generic \"$3\" \"$4\"; xdg-open \"$2\"; quantum-files \"$d\" >/dev/null 2>&1 &",
                        "sh", g.page.slug(name), url, I18n.t("Captura de tu estilo guardada"),
                        I18n.t("Está en Imágenes: arrástrala al campo «Captura» del formulario y envíalo.")]);
                }
            }
            PillButton { text: I18n.t("Cancelar"); onClicked: g.uploading = false }
        }
    }
    Flow {
        visible: !g.uploading
        Layout.fillWidth: true
        spacing: 10
        PillButton { primary: true; icon: "upload"; text: I18n.t("Subir a la galería"); onClicked: { g.uploading = true; upName.forceActiveFocus(); } }
        PillButton { icon: "open_in_new"; text: I18n.t("Ver en GitHub"); onClicked: Qt.openUrlExternally(g.repo) }
    }
}
