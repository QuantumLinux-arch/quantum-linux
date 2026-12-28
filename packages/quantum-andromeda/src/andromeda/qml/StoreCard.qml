import QtQuick
import QtQuick.Layouts

// Una app para instalar (F-Droid): ícono, nombre, resumen y su botón (Instalar / avance / Abrir).
Rectangle {
    id: card
    required property var item
    readonly property var job: (andromeda.jobs || {})[item.id]
    readonly property bool installed: (andromeda.apps || []).some(a => a.id === card.item.id)
    implicitHeight: 104
    radius: theme.radiusLarge
    activeFocusOnTab: true
    border.width: activeFocus ? 2 : 1
    border.color: activeFocus ? theme.primary : theme.alpha(theme.fg, 0.05)
    Accessible.role: Accessible.Button
    Accessible.name: card.item.name + ". " + (card.item.summary || "")
    Accessible.onPressAction: andromeda.openDetails(card.item.id, card.item.name, card.item.summary || "")
    Keys.onReturnPressed: andromeda.openDetails(card.item.id, card.item.name, card.item.summary || "")
    Keys.onSpacePressed: andromeda.openDetails(card.item.id, card.item.name, card.item.summary || "")
    color: area.containsMouse ? theme.high : theme.card
    Behavior on color { ColorAnimation { duration: 150 } }
    MouseArea { id: area; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor
        onClicked: andromeda.openDetails(card.item.id, card.item.name, card.item.summary || "") }

    RowLayout {
        anchors.fill: parent
        anchors.margins: 18
        spacing: 16
        AppIcon { source: card.item.icon; name: card.item.name; size: 64 }
        ColumnLayout {
            Layout.fillWidth: true
            spacing: 4
            T { Layout.fillWidth: true; text: card.item.name; font.pixelSize: 16; font.weight: Font.Bold }
            T { Layout.fillWidth: true; text: card.item.summary || ""; color: theme.muted; font.pixelSize: 13; maximumLineCount: 2; wrapMode: Text.Wrap }
        }
        // avance
        ColumnLayout {
            visible: !!card.job
            Layout.preferredWidth: 120
            spacing: 6
            T { Layout.alignment: Qt.AlignRight; color: theme.muted; font.pixelSize: 13
                text: !card.job ? "" : card.job.phase === "install" ? tr.t("Instalando…") : Math.round(card.job.progress * 100) + " %" }
            Rectangle {
                Layout.fillWidth: true; implicitHeight: 6; radius: 3; color: theme.highest
                Rectangle { width: parent.width * (card.job ? Math.max(0.04, card.job.progress) : 0); height: parent.height; radius: 3; color: theme.mint
                            Behavior on width { NumberAnimation { duration: 200 } } }
            }
        }
        Btn {
            visible: !card.job
            small: true
            style: card.installed ? "tonal" : "filled"
            icon: card.installed ? "open_in_new" : "download"
            text: card.installed ? tr.t("Abrir") : tr.t("Instalar")
            onClicked: card.installed ? andromeda.launch(card.item.id) : andromeda.install(card.item.id, card.item.name)
        }
    }
}
