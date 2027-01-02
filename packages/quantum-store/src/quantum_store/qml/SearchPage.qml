import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

// Resultados: si entendimos lo que quieres hacer, primero las apps recomendadas (con «Se parece a…»);
// después todo lo encontrado, agrupado por origen.
Flickable {
    id: pg
    objectName: "flick-buscar"
    contentHeight: col.implicitHeight + 90
    clip: true
    boundsBehavior: Flickable.StopAtBounds
    ScrollBar.vertical: ScrollBar {}
    readonly property var r: store?.results ?? ({})
    readonly property var it: window.intent
    readonly property bool anyResults: ["flathub", "arch", "aur"].some(s => (pg.r[s] || []).length > 0)
    readonly property bool searching: (store?.busy ?? []).some(b => b.startsWith("search"))
    readonly property var groups: [
        { src: "flathub", title: tr.t("Apps (Flathub)"), note: "" },
        { src: "arch", title: tr.t("Paquetes de Arch"), note: "" },
        { src: "aur", title: tr.t("Comunidad (AUR)"), note: tr.t("Hechos por la comunidad, no revisados por Arch") },
    ]
    onItChanged: contentY = 0
    ColumnLayout {
        id: col
        x: Math.max(40, (pg.width - 900) / 2); y: 6
        width: Math.min(900, pg.width - 80)
        spacing: 12

        // ----------------------------------------------------------- lo que entendimos
        Rectangle {
            visible: !!pg.it
            Layout.fillWidth: true
            implicitHeight: 50; radius: 16
            gradient: Gradient {
                orientation: Gradient.Horizontal
                GradientStop { position: 0; color: theme.alpha(theme.indigo, 0.2) }
                GradientStop { position: 1; color: theme.alpha(theme.violet, 0.06) }
            }
            border.width: 1; border.color: theme.alpha(theme.indigo, 0.35)
            RowLayout {
                anchors.fill: parent; anchors.leftMargin: 16; anchors.rightMargin: 16
                spacing: 10
                Sym { text: "auto_awesome"; size: 20; fill: 1; color: theme.primary }
                T { Layout.fillWidth: true; textFormat: Text.StyledText; text: pg.it ? pg.it.t + tr.t(". Esto te recomendamos:") : ""; color: theme.muted; font.pixelSize: 14 }
            }
        }
        Repeater {
            model: pg.it ? pg.it.apps : []
            RecRow { required property var modelData; required property int index; Layout.fillWidth: true; d: modelData; order: index }
        }

        // ----------------------------------------------------------- todo lo encontrado
        T {
            Layout.topMargin: pg.it ? 26 : 4
            text: pg.it ? tr.t("Más resultados") : tr.t("Resultados para «") + window.query + "»"
            font.pixelSize: pg.it ? 20 : 26; font.weight: Font.ExtraBold
        }
        Repeater {
            model: pg.groups
            ColumnLayout {
                id: grp
                required property var modelData
                readonly property var apps: (pg.r[modelData.src] || []).filter(a => !pg.it || !pg.it.apps.some(x => x[0] === a.key))
                readonly property bool loading: (store?.busy ?? []).some(b => b.startsWith("search") && b.endsWith(":" + grp.modelData.src))
                Layout.fillWidth: true
                spacing: 10
                visible: apps.length > 0 || loading
                RowLayout {
                    spacing: 10
                    SourceChip { source: grp.modelData.src }
                    T { text: grp.modelData.title; font.pixelSize: 17; font.weight: Font.Bold }
                    T { text: grp.loading ? tr.t("buscando…") : grp.apps.length + tr.t(" resultados"); color: theme.muted; font.pixelSize: 13 }
                }
                T { visible: grp.modelData.note !== ""; text: grp.modelData.note; color: theme.muted; font.pixelSize: 13 }
                AppGrid { visible: grp.apps.length > 0; apps: grp.apps.slice(0, pg.it ? 6 : 12) }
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
            visible: !pg.it && !pg.searching && !pg.anyResults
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

    // fila de una app recomendada, con su botón Obtener que muestra el avance
    component RecRow: Rectangle {
        id: row
        property var d: []
        property int order: 0
        readonly property string key: d[0]
        readonly property bool installed: (store?.installed ?? []).some(a => a.key === key)
        readonly property var job: (store?.jobs ?? []).find(j => j.key === key) || null
        readonly property bool running: !!job && job.state === "running"
        implicitHeight: 86
        radius: 20
        color: area.containsMouse ? theme.high : theme.card
        border.width: 1; border.color: area.containsMouse ? theme.alpha(theme.indigo, 0.45) : theme.alpha(theme.fg, 0.06)
        Behavior on color { ColorAnimation { duration: 150 } }
        opacity: 0
        transform: Translate { id: mueve; x: area.containsMouse ? 6 : 0; Behavior on x { NumberAnimation { duration: 350; easing.type: Easing.OutBack } } }
        Component.onCompleted: entra.start()
        SequentialAnimation {
            id: entra
            PauseAnimation { duration: 80 + row.order * 70 }
            ParallelAnimation {
                NumberAnimation { target: row; property: "opacity"; to: 1; duration: 380 }
                NumberAnimation { target: mueve; property: "y"; from: 18; to: 0; duration: 520; easing.type: Easing.OutQuint }
            }
        }
        MouseArea { id: area; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: window.openApp(row.key) }
        RowLayout {
            anchors.fill: parent; anchors.leftMargin: 16; anchors.rightMargin: 16
            spacing: 16
            Image { source: "image://icon/" + row.d[2]; sourceSize: Qt.size(112, 112); Layout.preferredWidth: 54; Layout.preferredHeight: 54 }
            ColumnLayout {
                Layout.fillWidth: true
                spacing: 3
                T { text: row.d[1]; font.pixelSize: 16; font.weight: Font.Bold }
                T { Layout.fillWidth: true; text: row.d[3]; color: theme.muted; font.pixelSize: 13 }
                Row {
                    Layout.topMargin: 4
                    spacing: 6
                    Repeater {
                        model: row.d[4]
                        Rectangle {
                            required property string modelData
                            readonly property bool parece: modelData.indexOf("Se parece") === 0
                            implicitWidth: tagTxt.implicitWidth + 14; implicitHeight: 20; radius: 7
                            color: parece ? theme.alpha(theme.indigo, 0.22) : theme.alpha(theme.fg, 0.07)
                            T { id: tagTxt; anchors.centerIn: parent; text: parent.modelData; font.pixelSize: 11; font.weight: Font.DemiBold
                                color: parent.parece ? theme.primary : theme.muted }
                        }
                    }
                }
            }
            // Obtener → avance dentro del botón → Abrir
            Rectangle {
                id: btn
                implicitWidth: 112; implicitHeight: 40; radius: 20
                clip: true
                color: row.installed ? theme.alpha("#5ce1b9", 0.15) : row.running ? theme.high : "white"
                Behavior on color { ColorAnimation { duration: 250 } }
                scale: btnArea.pressed ? 0.93 : btnArea.containsMouse ? 1.05 : 1
                Behavior on scale { NumberAnimation { duration: 280; easing.type: Easing.OutBack } }
                Rectangle {
                    visible: row.running
                    height: parent.height; radius: parent.radius
                    width: row.running && row.job.progress > 0 ? parent.width * row.job.progress : parent.width * 0.15
                    Behavior on width { NumberAnimation { duration: 250 } }
                    gradient: Gradient {
                        orientation: Gradient.Horizontal
                        GradientStop { position: 0; color: theme.cyan }
                        GradientStop { position: 1; color: theme.violet }
                    }
                }
                T {
                    anchors.centerIn: parent
                    text: row.installed ? tr.t("Abrir") : row.running ? (row.job.progress > 0 ? Math.round(row.job.progress * 100) + " %" : tr.t("Preparando"))
                        : tr.t("Obtener")
                    font.weight: Font.Bold; font.pixelSize: 14
                    color: row.installed ? "#5ce1b9" : row.running ? "white" : "#111"
                }
                MouseArea {
                    id: btnArea
                    anchors.fill: parent
                    hoverEnabled: true
                    cursorShape: Qt.PointingHandCursor
                    onClicked: row.installed ? store.launch(row.key) : row.running ? null : store.install(row.key, row.d[1])
                }
            }
        }
    }
}
