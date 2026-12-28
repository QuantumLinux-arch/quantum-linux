import QtQuick
import QtQuick.Layouts

// Biblioteca: el juego destacado (el último que jugaste), filtros y portadas.
ColumnLayout {
    id: libroot
    spacing: 24
    // Rejilla responsiva: el número de columnas y el ancho de portada se adaptan
    // al ancho disponible (2–7 columnas) sin dejar huecos raros.
    readonly property real gridGap: window.prefs.size === "s" ? 14 : 18
    readonly property real minCard: window.prefs.size === "s" ? 126 : window.prefs.size === "l" ? 210 : 160
    readonly property int gridCols: Math.max(2, Math.min(7, Math.floor((Math.max(1, width) + gridGap) / (minCard + gridGap))))
    readonly property real cardW: Math.max(108, (Math.max(1, width) - (gridCols - 1) * gridGap) / gridCols)
    // ------------------------------------------------- juego destacado
    Rectangle {
        id: hero
        visible: !!window.featured && !window.prefs.minimal
        Layout.fillWidth: true
        Layout.preferredHeight: 330
        radius: 30
        clip: true
        color: "#0D0B14"
        Image {
            anchors.fill: parent
            source: window.featured ? window.img(window.featured.hero || window.featured.cover) : ""
            fillMode: Image.PreserveAspectCrop
            asynchronous: true
            opacity: status === Image.Ready ? 1 : 0
            Behavior on opacity { NumberAnimation { duration: 400 } }
            scale: heroArea.containsMouse ? 1.03 : 1
            Behavior on scale { NumberAnimation { duration: 900; easing.type: Easing.OutCubic } }
        }
        Rectangle {
            anchors.fill: parent
            gradient: Gradient {
                orientation: Gradient.Horizontal
                GradientStop { position: 0; color: Qt.rgba(0.05, 0.04, 0.1, 0.92) }
                GradientStop { position: 0.55; color: Qt.rgba(0.05, 0.04, 0.1, 0.35) }
                GradientStop { position: 1; color: "transparent" }
            }
        }
        MouseArea { id: heroArea; anchors.fill: parent; hoverEnabled: true; acceptedButtons: Qt.NoButton }
        ColumnLayout {
            anchors.left: parent.left; anchors.leftMargin: 44
            anchors.verticalCenter: parent.verticalCenter
            width: parent.width * 0.5
            spacing: 12
            Rectangle {
                implicitWidth: lastTxt.implicitWidth + 24; implicitHeight: 30; radius: 15
                color: Qt.rgba(1, 1, 1, 0.14)
                T { id: lastTxt; anchors.centerIn: parent; text: window.featured && window.featured.lastPlayed ? window.ago(window.featured.lastPlayed) : tr.t("Destacado"); color: "white"; font.pixelSize: 13; font.weight: Font.DemiBold }
            }
            T { Layout.fillWidth: true; text: window.featured ? window.featured.name : ""; color: "white"; font.pixelSize: 46; font.weight: Font.Black; wrapMode: Text.WordWrap; maximumLineCount: 2; elide: Text.ElideRight }
            T { text: window.featured ? window.srcName(window.featured.source) : ""; color: Qt.rgba(1, 1, 1, 0.75); font.pixelSize: 16 }
            PlayButton { Layout.topMargin: 8; big: true; onClicked: foton.play(window.featured.key) }
        }
    }

    // ------------------------------------------------- título y opciones de la biblioteca
    RowLayout {
        visible: window.all.length > 0
        Layout.fillWidth: true
        spacing: 10
        T { text: tr.t("Tus juegos"); font.pixelSize: 24; font.weight: Font.ExtraBold }
        T { text: window.shown.length + (window.shown.length === 1 ? tr.t(" juego") : tr.t(" juegos")); color: theme.muted; Layout.leftMargin: 6 }
        Item { Layout.fillWidth: true }
        // orden
        Seg {
            model: [{ v: "recent", t: tr.t("Recientes"), i: "schedule" }, { v: "name", t: tr.t("A-Z"), i: "sort_by_alpha" },
                    { v: "fav", t: tr.t("Favoritos"), i: "star" }]
            value: window.prefs.sort; pref: "sort"
        }
        // vista
        Seg {
            model: [{ v: "grid", t: "", i: "grid_view" }, { v: "list", t: "", i: "view_list" }]
            value: window.prefs.view; pref: "view"
        }
        // tamaño de las portadas
        Seg {
            visible: window.prefs.view === "grid"
            model: [{ v: "s", t: "S", i: "" }, { v: "m", t: "M", i: "" }, { v: "l", t: "L", i: "" }]
            value: window.prefs.size; pref: "size"
        }
        ToolPill {
            icon: "crop_free"; text: tr.t("Minimalista")
            on: window.prefs.minimal
            onClicked: foton.setPref("minimal", !on)
        }
        ToolPill {
            visible: window.hiddenCount > 0
            icon: window.prefs.showHidden ? "visibility" : "visibility_off"
            text: tr.t("Mostrar ocultos (") + window.hiddenCount + ")"
            on: window.prefs.showHidden
            onClicked: foton.setPref("showHidden", !on)
        }
    }

    // ------------------------------------------------- filtros por origen
    Flow {
        visible: window.all.length > 0
        Layout.fillWidth: true
        Layout.topMargin: -8
        spacing: 10
        Repeater {
            model: window.sources.filter(s => s.id === "all" || (s.id === "fav" ? window.all.some(g => g.fav) : window.all.some(g => g.source === s.id)))
            Rectangle {
                id: chip
                required property var modelData
                readonly property bool on: window.filter === modelData.id
                implicitWidth: chipRow.implicitWidth + 32; implicitHeight: 38; radius: 19
                color: on ? theme.primaryContainer : chipArea.containsMouse ? theme.high : theme.card
                Behavior on color { ColorAnimation { duration: 150 } }
                Row {
                    id: chipRow
                    anchors.centerIn: parent; spacing: 6
                    Sym { visible: chip.modelData.id === "fav"; text: "star"; size: 17; fill: 1; color: chip.on ? theme.onPrimaryContainer : "#F5C542"; anchors.verticalCenter: parent.verticalCenter }
                    T { text: chip.modelData.text; font.weight: Font.DemiBold; color: chip.on ? theme.onPrimaryContainer : theme.fg; anchors.verticalCenter: parent.verticalCenter }
                }
                MouseArea { id: chipArea; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: window.filter = chip.modelData.id
                    Accessible.role: Accessible.Button
                    Accessible.name: chip.modelData.text + (chip.on ? tr.t(", filtro activo") : tr.t(", filtro"))
                    Accessible.onPressAction: window.filter = chip.modelData.id }
            }
        }
    }

    // ---------------------------------------------- portadas (cuadrícula responsiva)
    Flow {
        visible: window.prefs.view !== "list"
        Layout.fillWidth: true
        spacing: libroot.gridGap
        Repeater {
            model: window.prefs.view !== "list" ? window.shown : []
            GameCard { required property var modelData; required property int index; g: modelData; order: index; size: window.prefs.size; cardWidth: libroot.cardW }
        }
    }
    // ---------------------------------------------- lista
    ColumnLayout {
        visible: window.prefs.view === "list"
        Layout.fillWidth: true
        spacing: 8
        Repeater {
            model: window.prefs.view === "list" ? window.shown : []
            GameRow { required property var modelData; required property int index; Layout.fillWidth: true; g: modelData; order: index }
        }
    }
    T {
        visible: window.all.length > 0 && window.shown.length === 0
        Layout.topMargin: 30; Layout.alignment: Qt.AlignHCenter
        text: window.filter === "fav" ? tr.t("Marca juegos con la estrella para verlos aquí.") : tr.t("No hay juegos que coincidan.")
        color: theme.muted; font.pixelSize: 15
    }

    // ------------------------------------------------- vacío
    ColumnLayout {
        visible: window.all.length === 0
        Layout.fillWidth: true
        Layout.topMargin: 60
        spacing: 16
        Mark { Layout.alignment: Qt.AlignHCenter; implicitWidth: 110; implicitHeight: 110; color: theme.primary }
        T { Layout.alignment: Qt.AlignHCenter; text: tr.t("Todavía no tienes juegos instalados"); font.pixelSize: 26; font.weight: Font.ExtraBold }
        T { Layout.alignment: Qt.AlignHCenter; text: tr.t("Fotón junta aquí tus juegos de Steam, Epic, GOG, Amazon, Windows y los de la Tienda."); color: theme.muted; font.pixelSize: 15 }
        RowLayout {
            Layout.alignment: Qt.AlignHCenter
            Layout.topMargin: 10
            spacing: 12
            Btn { text: tr.t("Explorar la Tienda"); icon: "storefront"; onClicked: window.tab = "store" }
            Btn { text: tr.t("Agregar juego de Windows"); icon: "add"; style: "tonal"; onClicked: addGame.open() }
            Btn { text: tr.t("Epic y GOG (Heroic)"); icon: "sports_esports"; style: "outline"; onClicked: foton.open("heroic") }
        }
    }

    component Seg: Rectangle {
        id: seg
        property var model: []
        property string value: ""
        property string pref: ""
        implicitWidth: segRow.implicitWidth + 8; implicitHeight: 44; radius: 22
        color: theme.card
        border.width: 1; border.color: theme.alpha(theme.fg, 0.06)
        Row {
            id: segRow
            anchors.centerIn: parent; spacing: 2
            Repeater {
                model: seg.model
                Rectangle {
                    id: sb
                    required property var modelData
                    readonly property bool on: seg.value === modelData.v
                    width: sbRow.implicitWidth + (modelData.t ? 26 : 22); height: 36; radius: 18
                    activeFocusOnTab: true
                    readonly property string accName: modelData.t !== ""
                        ? modelData.t
                        : seg.pref === "view" ? (modelData.v === "grid" ? tr.t("Cuadrícula") : tr.t("Lista"))
                        : tr.t("Tamaño de portada ") + modelData.v.toUpperCase()
                    Accessible.role: Accessible.Button
                    Accessible.name: accName + (sb.on ? tr.t(", activo") : "")
                    Accessible.onPressAction: foton.setPref(seg.pref, sb.modelData.v)
                    Keys.onReturnPressed: foton.setPref(seg.pref, sb.modelData.v)
                    Keys.onSpacePressed: foton.setPref(seg.pref, sb.modelData.v)
                    color: on ? theme.primaryContainer : sbArea.containsMouse ? theme.high : "transparent"
                    Behavior on color { ColorAnimation { duration: 140 } }
                    Rectangle { anchors.fill: parent; radius: parent.radius; color: "transparent"; border.width: sb.activeFocus ? 2 : 0; border.color: theme.primary; z: 5; visible: sb.activeFocus }
                    Row {
                        id: sbRow
                        anchors.centerIn: parent; spacing: 6
                        Sym { visible: sb.modelData.i !== ""; text: sb.modelData.i; size: 19; fill: sb.on ? 1 : 0; color: sb.on ? theme.onPrimaryContainer : theme.fg; anchors.verticalCenter: parent.verticalCenter }
                        T { visible: sb.modelData.t !== "" && (!window.compact || sb.modelData.i === ""); text: sb.modelData.t; font.pixelSize: 13; font.weight: Font.DemiBold; color: sb.on ? theme.onPrimaryContainer : theme.fg; anchors.verticalCenter: parent.verticalCenter }
                    }
                    MouseArea { id: sbArea; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: foton.setPref(seg.pref, sb.modelData.v) }
                }
            }
        }
    }
}
