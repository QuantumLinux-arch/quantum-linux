import QtQuick
import QtQuick.Dialogs
import QtQuick.Layouts
import qs.services
import qs.components

// Foto de la cuenta y perfil de uso del PC.
ColumnLayout {
    id: page
    spacing: 24
    property string confirm: ""              // perfil que se está por aplicar (pide confirmación)

    Group {
        title: I18n.t("Tu foto")

        RowLayout {
            Layout.fillWidth: true
            spacing: 16

            UserAvatar {
                id: preview
                size: 96
            }
            ColumnLayout {
                Layout.fillWidth: true
                spacing: 8
                Txt {
                    Layout.fillWidth: true
                    text: I18n.t("Se ve en el menú Inicio, al bloquear y al iniciar sesión.")
                    color: Theme.fgMuted
                    wrapMode: Text.WordWrap
                }
                Flow {
                    Layout.fillWidth: true
                    spacing: 8
                    PillButton {
                        text: I18n.t("Cambiar foto")
                        primary: true
                        enabled_: !Avatar.busy
                        onClicked: picker.open()
                    }
                    PillButton {
                        text: I18n.t("Usar la de Quantum")
                        visible: preview.customPhoto
                        enabled_: !Avatar.busy
                        onClicked: Avatar.change(["clear"])
                    }
                }
                Txt {
                    Layout.fillWidth: true
                    visible: text !== ""
                    text: Avatar.error
                    color: Theme.error
                    wrapMode: Text.WordWrap
                }
            }
        }
    }
    FileDialog {
        id: picker
        title: I18n.t("Cambiar foto")
        nameFilters: [I18n.t("Imágenes (*.png *.jpg *.jpeg *.webp)")]
        onAccepted: Avatar.change(["set", decodeURIComponent(selectedFile.toString().replace(/^file:\/\//, ""))])
    }

    Group {
        title: I18n.t("¿Para qué usas tu PC?")
        help: I18n.t("Un perfil deja todo listo de una vez: el escritorio, el rendimiento y las apps. Después puedes ajustar cada detalle en las otras secciones.")
        Repeater {
            model: Profiles.list
            Rectangle {
                id: card
                required property var modelData
                readonly property bool on: Profiles.current === modelData.id
                Layout.fillWidth: true
                implicitHeight: cl.implicitHeight + 32
                radius: Theme.radiusLarge
                color: on ? Theme.alpha(Theme.primary, 0.1) : Theme.surfaceHigh
                border.width: on ? 2 : 1
                border.color: on ? Theme.primary : Theme.alpha(Theme.fg, 0.06)
                RowLayout {
                    id: cl
                    anchors.left: parent.left; anchors.right: parent.right; anchors.top: parent.top
                    anchors.margins: 16
                    spacing: 16
                    Rectangle {
                        Layout.alignment: Qt.AlignTop
                        implicitWidth: 52; implicitHeight: 52; radius: 16
                        color: card.on ? Theme.primary : Theme.alpha(Theme.primary, 0.12)
                        Icon { anchors.centerIn: parent; text: card.modelData.icon; size: 28; fill: card.on ? 1 : 0; color: card.on ? Theme.primaryFg : Theme.primary }
                    }
                    ColumnLayout {
                        Layout.fillWidth: true
                        spacing: 4
                        RowLayout {
                            spacing: 10
                            Txt { text: card.modelData.name; font.weight: Font.Bold; font.pixelSize: Theme.textNormal + 3 }
                            Rectangle {
                                implicitWidth: tg.implicitWidth + 18; implicitHeight: 24; radius: 12
                                color: card.on ? Theme.primary : Theme.alpha(Theme.fg, 0.08)
                                Txt { id: tg; anchors.centerIn: parent; text: card.on ? I18n.t("Tu perfil") : card.modelData.tag; font.pixelSize: Theme.textSmall; font.weight: Font.DemiBold; color: card.on ? Theme.primaryFg : Theme.fgMuted }
                            }
                        }
                        Txt { Layout.fillWidth: true; text: card.modelData.desc; color: Theme.fgMuted; wrapMode: Text.WordWrap }
                        Flow {
                            Layout.fillWidth: true; Layout.topMargin: 4
                            spacing: 6
                            Repeater {
                                model: card.modelData.items
                                Row {
                                    required property var modelData
                                    spacing: 6
                                    rightPadding: 12
                                    Icon { text: "check_circle"; size: 17; color: Theme.primary; anchors.verticalCenter: parent.verticalCenter }
                                    Txt { text: modelData; font.pixelSize: Theme.textSmall + 1; anchors.verticalCenter: parent.verticalCenter }
                                }
                            }
                        }
                        // confirmación: cambia el estilo del escritorio
                        RowLayout {
                            visible: page.confirm === card.modelData.id
                            Layout.topMargin: 8
                            spacing: 10
                            Icon { text: "info"; size: 18; color: Theme.primary }
                            Txt { Layout.fillWidth: true; text: I18n.t("Se cambiará el estilo del escritorio y se instalarán las apps que falten."); color: Theme.fgMuted; wrapMode: Text.WordWrap }
                            PillButton { text: I18n.t("Cancelar"); onClicked: page.confirm = "" }
                            PillButton { text: I18n.t("Aplicar"); icon: "check"; primary: true; onClicked: { Profiles.apply(card.modelData.id); page.confirm = ""; } }
                        }
                    }
                    PillButton {
                        Layout.alignment: Qt.AlignTop
                        visible: page.confirm !== card.modelData.id
                        text: card.on ? I18n.t("Volver a aplicar") : I18n.t("Usar este perfil")
                        icon: card.on ? "refresh" : "arrow_forward"
                        primary: !card.on
                        onClicked: page.confirm = card.modelData.id
                    }
                }
            }
        }
    }

    Txt {
        Layout.fillWidth: true
        text: I18n.t("Perfil = qué tipo de PC es. Modo = lo que haces ahora (relajación, concentración, noche). Estilo = cómo se ve.")
        color: Theme.fgMuted; font.pixelSize: Theme.textSmall; wrapMode: Text.WordWrap
    }
}
