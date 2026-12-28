import QtQuick
import QtQuick.Layouts

// Ofertas: descuentos de Steam y juegos gratis de Epic (servicio del módulo offers.py).
ColumnLayout {
    id: root
    spacing: 24

    readonly property var info: foton.offers || ({})
    readonly property var steamAll: info.steam || []
    readonly property var epicAll: info.epic || []
    readonly property var upcomingAll: info.upcoming || []
    readonly property bool loading: !!info.loading
    readonly property string q: (window.query || "").toLowerCase()
    function match(o) {
        if (!q) return true
        return (o.name || "").toLowerCase().indexOf(q) >= 0
            || (o.description || "").toLowerCase().indexOf(q) >= 0
    }
    readonly property var steam: steamAll.filter(match)
    readonly property var epic: epicAll.filter(match)
    readonly property var upcoming: upcomingAll.filter(match)
    readonly property bool hasAny: steamAll.length + epicAll.length + upcomingAll.length > 0
    readonly property bool hasShown: steam.length + epic.length + upcoming.length > 0
    readonly property var errors: info.errors || []

    function ago(ts) {
        if (!ts) return ""
        const m = Math.floor((Date.now() / 1000 - ts) / 60)
        if (m < 1) return "recién"
        if (m < 60) return "hace " + m + " min"
        if (m < 1440) return "hace " + Math.floor(m / 60) + " h"
        return "hace " + Math.floor(m / 1440) + " días"
    }

    // ------------------------------------------------ cabecera
    ColumnLayout {
        Layout.fillWidth: true
        spacing: 6
        RowLayout {
            Layout.fillWidth: true
            spacing: 14
            T { text: "Ofertas y juegos gratis"; font.pixelSize: 24; font.weight: Font.ExtraBold }
            Item { Layout.fillWidth: true }
            T {
                visible: !!info.fetched
                text: info.fetched ? "Actualizado " + root.ago(info.fetched) : ""
                color: theme.muted
                font.pixelSize: 12
            }
            Btn {
                text: root.loading ? "Actualizando…" : "Actualizar"
                icon: "refresh"
                style: "tonal"
                small: true
                onClicked: foton.reloadOffers()
            }
        }
        T {
            Layout.fillWidth: true
            text: "Descuentos de Steam y juegos gratis de Epic, directo de sus tiendas oficiales."
            color: theme.muted
            font.pixelSize: 13
            wrapMode: Text.WordWrap
            elide: Text.ElideNone
        }
    }

    // aviso de error parcial
    Rectangle {
        visible: root.errors.length > 0 && root.hasAny
        Layout.fillWidth: true
        implicitHeight: errRow.implicitHeight + 24
        radius: 16
        color: theme.alpha(theme.error, 0.12)
        RowLayout {
            id: errRow
            anchors.left: parent.left
            anchors.right: parent.right
            anchors.verticalCenter: parent.verticalCenter
            anchors.margins: 14
            spacing: 10
            Sym { text: "warning"; color: theme.error; size: 22 }
            T {
                Layout.fillWidth: true
                text: "No se pudieron actualizar: " + root.errors.join(", ") + ". Se muestran las últimas ofertas guardadas."
                color: theme.fg
                font.pixelSize: 13
                wrapMode: Text.WordWrap
                elide: Text.ElideNone
            }
        }
    }

    // cargando por primera vez
    RowLayout {
        visible: root.loading && !root.hasAny
        Layout.fillWidth: true
        Layout.topMargin: 40
        Layout.alignment: Qt.AlignHCenter
        spacing: 12
        Sym { text: "local_offer"; size: 28; color: theme.primary }
        T { text: "Buscando ofertas en Steam y Epic…"; color: theme.muted; font.pixelSize: 15 }
    }

    // --------------------------------------------------- secciones
    OfferSection {
        visible: root.steam.length > 0
        title: "Ofertas en Steam"
        hint: "Descuentos destacados ahora mismo. Se abren en Steam o en tu navegador."
        items: root.steam
    }
    OfferSection {
        visible: root.epic.length > 0
        title: "Gratis ahora en Epic"
        hint: "Juegos gratis de la semana. Reclámalos en Epic Games Store o desde Heroic."
        items: root.epic
    }
    OfferSection {
        visible: root.upcoming.length > 0
        title: "Próximamente gratis en Epic"
        hint: "Lo que Epic regalará en los próximos días."
        items: root.upcoming
    }

    // vacío / sin resultados / error
    ColumnLayout {
        visible: !root.loading && !root.hasShown
        Layout.fillWidth: true
        Layout.topMargin: 46
        Layout.alignment: Qt.AlignHCenter
        spacing: 12
        Sym {
            Layout.alignment: Qt.AlignHCenter
            text: root.hasAny ? "search_off" : "cloud_off"
            size: 52
            color: theme.muted
        }
        T {
            Layout.alignment: Qt.AlignHCenter
            text: root.hasAny ? "No hay ofertas que coincidan con «" + window.query + "»"
                : "No pude cargar las ofertas. Revisa tu conexión e inténtalo otra vez."
            font.pixelSize: 18
            font.weight: Font.Bold
        }
        T {
            Layout.alignment: Qt.AlignHCenter
            visible: root.errors.length > 0
            text: "Falló la conexión con: " + root.errors.join(", ") + "."
            color: theme.muted
            font.pixelSize: 13
        }
        Btn {
            Layout.alignment: Qt.AlignHCenter
            visible: !root.loading
            text: "Reintentar"
            icon: "refresh"
            onClicked: foton.reloadOffers()
        }
    }

    T {
        Layout.fillWidth: true
        Layout.topMargin: 6
        visible: root.hasAny
        text: "Las ofertas cambian a diario. Steam y Epic son marcas de sus respectivos dueños; Quantum solo muestra su catálogo público."
        color: theme.muted
        font.pixelSize: 12
        horizontalAlignment: Text.AlignHCenter
        wrapMode: Text.WordWrap
        elide: Text.ElideNone
    }

    component OfferSection: ColumnLayout {
        property string title
        property string hint
        property var items: []
        Layout.fillWidth: true
        spacing: 14
        ColumnLayout {
            spacing: 2
            T { text: title; font.pixelSize: 20; font.weight: Font.Bold }
            T {
                text: hint
                color: theme.muted
                font.pixelSize: 13
                wrapMode: Text.WordWrap
                elide: Text.ElideNone
                Layout.fillWidth: true
            }
        }
        Item {
            Layout.fillWidth: true
            implicitHeight: flow.implicitHeight
            Flow {
                id: flow
                width: parent.width
                spacing: 20
                Repeater {
                    model: items
                    OfferCard {
                        required property var modelData
                        required property int index
                        o: modelData
                        order: index
                    }
                }
            }
        }
    }
}
