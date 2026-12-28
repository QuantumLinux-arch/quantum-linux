import QtQuick
import QtQuick.Layouts
import QtQuick.Dialogs

// Editar un juego de la biblioteca: nombre, portada, imagen de fondo (buscándolas en internet o desde el PC),
// favorito y ocultar. «Restaurar» vuelve a lo que traía Steam/Heroic/el sistema.
Overlay {
    id: e
    cardWidth: 980
    cardHeight: 680
    property var g: null
    property string pName: ""
    property string pCover: ""
    property string pHero: ""
    property bool pFav: false
    property bool pHidden: false

    function show(game) {
        if (!game) return;
        g = game;
        pName = game.name; pCover = game.cover || ""; pHero = game.hero || "";
        pFav = !!game.fav; pHidden = !!game.hidden;
        nameField.text = game.name; query.text = game.origName || game.name;
        open(); nameField.forceActiveFocus();
    }
    function save() {
        const ch = {};
        const n = nameField.text.trim();
        if (n !== g.name) ch.name = (n === g.origName ? "" : n);
        if (pCover !== (g.cover || "")) ch.cover = (pCover === g.origCover ? "" : pCover);
        if (pHero !== (g.hero || "")) ch.hero = (pHero === g.origHero ? "" : pHero);
        if (pFav !== !!g.fav) ch.fav = pFav;
        if (pHidden !== !!g.hidden) ch.hidden = pHidden;
        if (Object.keys(ch).length) foton.editGame(g.key, ch);
        close();
    }

    FileDialog {
        id: coverDlg
        title: tr.t("Elige la portada (vertical)")
        nameFilters: [tr.t("Imágenes (*.png *.jpg *.jpeg *.webp)")]
        onAccepted: e.pCover = selectedFile.toString()
    }
    FileDialog {
        id: heroDlg
        title: tr.t("Elige la imagen de fondo (horizontal)")
        nameFilters: [tr.t("Imágenes (*.png *.jpg *.jpeg *.webp)")]
        onAccepted: e.pHero = selectedFile.toString()
    }

    ColumnLayout {
        anchors.fill: parent
        anchors.margins: 32
        spacing: 18

        // ---------------------------------------------------- título
        RowLayout {
            spacing: 14
            Rectangle {
                implicitWidth: 48; implicitHeight: 48; radius: 24; color: theme.primaryContainer
                Sym { anchors.centerIn: parent; text: "edit"; size: 26; color: theme.onPrimaryContainer }
            }
            ColumnLayout {
                spacing: 0
                T { text: tr.t("Editar juego"); font.pixelSize: 24; font.weight: Font.ExtraBold }
                T { text: e.g ? window.srcName(e.g.source) + (e.g.origName && e.g.origName !== e.g.name ? "  ·  " + tr.t("original: ") + e.g.origName : "") : ""; color: theme.muted }
            }
            Item { Layout.fillWidth: true }
            Rectangle {
                width: 40; height: 40; radius: 20
                color: xArea.containsMouse ? theme.high : "transparent"
                Sym { anchors.centerIn: parent; text: "close" }
                MouseArea { id: xArea; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: e.close() }
            }
        }

        RowLayout {
            Layout.fillWidth: true
            Layout.fillHeight: true
            spacing: 28

            // ------------------------------------------------ portada
            ColumnLayout {
                Layout.alignment: Qt.AlignTop
                spacing: 10
                T { text: tr.t("Portada"); font.weight: Font.Bold }
                Rectangle {
                    Layout.preferredWidth: 196; Layout.preferredHeight: 294
                    radius: 18; clip: true; color: theme.card
                    Image {
                        id: cov
                        anchors.fill: parent
                        source: window.img(e.pCover)
                        fillMode: Image.PreserveAspectCrop
                        asynchronous: true
                        sourceSize: Qt.size(400, 600)
                        visible: status === Image.Ready
                    }
                    ColumnLayout {
                        visible: !cov.visible
                        anchors.centerIn: parent; width: parent.width - 30; spacing: 10
                        Image { Layout.alignment: Qt.AlignHCenter; source: e.g ? "image://icon/" + (e.g.icon || "applications-games") : ""; sourceSize: Qt.size(128, 128); Layout.preferredWidth: 72; Layout.preferredHeight: 72 }
                        T { Layout.fillWidth: true; horizontalAlignment: Text.AlignHCenter; text: tr.t("Sin portada"); color: theme.muted }
                    }
                }
                Btn { small: true; style: "tonal"; icon: "folder_open"; text: tr.t("Desde el PC"); onClicked: coverDlg.open() }
            }

            // ------------------------------------------------ nombre, fondo y búsqueda
            ColumnLayout {
                Layout.fillWidth: true
                Layout.fillHeight: true
                spacing: 10
                T { text: tr.t("Nombre"); font.weight: Font.Bold }
                Rectangle {
                    Layout.fillWidth: true
                    implicitHeight: 46; radius: 14
                    color: theme.card
                    border.width: nameField.activeFocus ? 2 : 1
                    border.color: nameField.activeFocus ? theme.primary : theme.alpha(theme.fg, 0.08)
                    TextInput {
                        id: nameField
                        anchors.fill: parent; anchors.leftMargin: 16; anchors.rightMargin: 16
                        verticalAlignment: TextInput.AlignVCenter
                        font.family: theme.font; font.pixelSize: 15; color: theme.fg; clip: true
                        selectionColor: theme.primary
                        onAccepted: e.save()
                    }
                }
                RowLayout {
                    Layout.topMargin: 6
                    T { text: tr.t("Imagen de fondo"); font.weight: Font.Bold }
                    T { text: tr.t("(la que se ve grande arriba)"); color: theme.muted; font.pixelSize: 13 }
                    Item { Layout.fillWidth: true }
                    Btn { small: true; style: "tonal"; icon: "folder_open"; text: tr.t("Desde el PC"); onClicked: heroDlg.open() }
                }
                Rectangle {
                    Layout.fillWidth: true; Layout.preferredHeight: 120
                    radius: 16; clip: true; color: theme.card
                    Image {
                        id: heroPrev
                        anchors.fill: parent
                        source: window.img(e.pHero)
                        fillMode: Image.PreserveAspectCrop
                        asynchronous: true
                        visible: status === Image.Ready
                    }
                    T { visible: !heroPrev.visible; anchors.centerIn: parent; text: tr.t("Sin imagen de fondo"); color: theme.muted }
                }

                // búsqueda de portadas
                RowLayout {
                    Layout.topMargin: 6
                    spacing: 10
                    Rectangle {
                        Layout.fillWidth: true
                        implicitHeight: 42; radius: 21
                        color: theme.card
                        border.width: query.activeFocus ? 2 : 1
                        border.color: query.activeFocus ? theme.primary : theme.alpha(theme.fg, 0.08)
                        RowLayout {
                            anchors.fill: parent; anchors.leftMargin: 14; anchors.rightMargin: 14; spacing: 8
                            Sym { text: "image_search"; color: theme.muted; size: 20 }
                            TextInput {
                                id: query
                                Layout.fillWidth: true
                                font.family: theme.font; font.pixelSize: 14; color: theme.fg; clip: true
                                selectionColor: theme.primary
                                onAccepted: foton.searchArt(text)
                            }
                        }
                    }
                    Btn { small: true; icon: "search"; text: foton.art.busy ? tr.t("Buscando…") : tr.t("Buscar imágenes"); onClicked: foton.searchArt(query.text) }
                }
                T {
                    visible: !foton.art.busy && (foton.art.items || []).length === 0
                    text: foton.art.error || tr.t("Busca el juego por su nombre y elige una portada: se cambian la portada y el fondo.")
                    color: foton.art.error ? theme.error : theme.muted; font.pixelSize: 13
                    Layout.fillWidth: true; wrapMode: Text.WordWrap
                }
                Flickable {
                    Layout.fillWidth: true
                    Layout.fillHeight: true
                    contentWidth: resRow.implicitWidth
                    clip: true
                    boundsBehavior: Flickable.StopAtBounds
                    Row {
                        id: resRow
                        spacing: 10
                        Repeater {
                            model: foton.art.items || []
                            Rectangle {
                                id: res
                                required property var modelData
                                readonly property bool sel: e.pCover === modelData.cover
                                width: 92; height: 138; radius: 12; clip: true
                                color: theme.card
                                border.width: sel ? 3 : 0; border.color: theme.primary
                                Image {
                                    id: rimg
                                    anchors.fill: parent; anchors.margins: res.sel ? 3 : 0
                                    source: window.img(res.modelData.cover)
                                    fillMode: Image.PreserveAspectCrop
                                    asynchronous: true
                                    sourceSize: Qt.size(184, 276)
                                }
                                // algunos juegos no tienen portada vertical en Steam
                                T { visible: rimg.status === Image.Error; anchors.fill: parent; anchors.margins: 8; text: res.modelData.name; wrapMode: Text.WordWrap; font.pixelSize: 12; color: theme.muted; horizontalAlignment: Text.AlignHCenter; verticalAlignment: Text.AlignVCenter }
                                MouseArea {
                                    anchors.fill: parent; cursorShape: Qt.PointingHandCursor
                                    onClicked: { e.pCover = res.modelData.cover; e.pHero = res.modelData.hero; }
                                }
                            }
                        }
                    }
                }
            }
        }

        // ---------------------------------------------------- favorito, ocultar y botones
        RowLayout {
            Layout.fillWidth: true
            spacing: 10
            ToolPill { full: true; icon: "star"; text: tr.t("Favorito"); on: e.pFav; onClicked: e.pFav = !e.pFav }
            ToolPill { full: true; icon: "visibility_off"; text: tr.t("Ocultar de la biblioteca"); on: e.pHidden; onClicked: e.pHidden = !e.pHidden }
            Item { Layout.fillWidth: true }
            Btn {
                visible: !!e.g && e.g.custom
                style: "outline"; icon: "restart_alt"; text: tr.t("Restaurar original")
                onClicked: { foton.resetGame(e.g.key); e.close(); }
            }
            Btn {
                visible: !!e.g && e.g.source === "windows"
                style: "danger"; icon: "delete"; text: tr.t("Quitar")
                onClicked: { foton.removeGame(e.g.key); e.close(); }
            }
            Btn { style: "tonal"; text: tr.t("Cancelar"); onClicked: e.close() }
            Btn { icon: "check"; text: tr.t("Guardar"); onClicked: e.save() }
        }
    }
}
