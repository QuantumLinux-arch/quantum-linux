import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

// Resultados agrupados por origen.
Flickable {
    id: pg
    objectName: "flick-buscar"
    contentHeight: col.implicitHeight + 40
    clip: true
    boundsBehavior: Flickable.StopAtBounds
    ScrollBar.vertical: ScrollBar {}
    readonly property var r: store?.results ?? ({})
    readonly property bool anyResults: ["flathub", "arch", "aur"].some(s => (pg.r[s] || []).length > 0)
    readonly property bool searching: (store?.busy ?? []).some(b => b.startsWith("search"))
    readonly property var groups: [
        { src: "flathub", title: tr.t("Apps (Flathub)"), note: "" },
        { src: "arch", title: tr.t("Paquetes de Arch"), note: "" },
        { src: "aur", title: tr.t("Comunidad (AUR)"), note: tr.t("Hechos por la comunidad, no revisados por Arch") },
    ]
    ColumnLayout {
        id: col
        x: 20; y: 10
        width: pg.width - 40
        spacing: 16
        T { text: tr.t("Resultados para «") + (pg.r.query || "") + "»"; font.pixelSize: 26; font.weight: Font.ExtraBold }
        Repeater {
            model: pg.groups
            ColumnLayout {
                id: grp
                required property var modelData
                readonly property var apps: pg.r[modelData.src] || []
                readonly property bool loading: (store?.busy ?? []).some(b => b.startsWith("search") && b.endsWith(":" + grp.modelData.src))
                Layout.fillWidth: true
                spacing: 10
                visible: apps.length > 0 || loading
                RowLayout {
                    spacing: 10
                    SourceChip { source: grp.modelData.src }
                    T { text: grp.modelData.title; font.pixelSize: 18; font.weight: Font.Bold }
                    T { text: grp.loading ? tr.t("buscando…") : grp.apps.length + " resultados"; color: theme.muted; font.pixelSize: 13 }
                }
                T { visible: grp.modelData.note !== ""; text: grp.modelData.note; color: theme.muted; font.pixelSize: 13 }
                AppGrid { visible: grp.apps.length > 0; apps: grp.apps.slice(0, 12) }
                RowLayout {
                    visible: grp.loading && grp.apps.length === 0
                    Layout.fillWidth: true
                    spacing: 14
                    Repeater {
                        model: 3
                        Skeleton { Layout.fillWidth: true; Layout.preferredHeight: 128; radius: theme.radiusLarge }
                    }
                }
            }
        }
        // vacío / sin conexión
        Rectangle {
            visible: !pg.searching && !pg.anyResults
            Layout.fillWidth: true
            Layout.preferredHeight: 250
            radius: theme.radiusLarge
            color: theme.card
            border.width: 1
            border.color: theme.alpha(theme.fg, 0.08)
            ColumnLayout {
                anchors.centerIn: parent
                width: Math.min(parent.width - 60, 500)
                spacing: 10
                Sym {
                    Layout.alignment: Qt.AlignHCenter
                    text: pg.r.error ? "wifi_off" : "search_off"
                    size: 48; fill: 1; color: theme.primary
                }
                T {
                    Layout.fillWidth: true; horizontalAlignment: Text.AlignHCenter
                    text: pg.r.error ? tr.t("No pudimos completar la búsqueda") : tr.t("No encontramos nada")
                    font.pixelSize: 20; font.weight: Font.ExtraBold
                }
                T {
                    Layout.fillWidth: true; horizontalAlignment: Text.AlignHCenter; wrapMode: Text.WordWrap
                    color: theme.muted; font.pixelSize: 14
                    text: pg.r.error ? tr.t("Revisa tu conexión a internet y vuelve a intentarlo.")
                                     : tr.t("Prueba con otra palabra o con menos filtros.")
                }
                Btn {
                    visible: !!pg.r.error
                    Layout.alignment: Qt.AlignHCenter
                    Layout.topMargin: 6
                    icon: "refresh"; text: tr.t("Reintentar")
                    onClicked: store.search(pg.r.query || "")
                }
            }
        }
    }
}
