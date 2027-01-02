// SPDX-License-Identifier: GPL-3.0-or-later
import io.calamares.ui 1.0
import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import QtQml.Models
import "i18n.js" as T

Rectangle {
    id: nav
    height: 110
    color: "#FFFFFF"

    readonly property color ink: "#16213A"
    readonly property color muted: "#5D6B85"
    readonly property int step: ViewManager.currentStepIndex
    readonly property string stepName: step >= 0 && step < steps.count
                                       ? steps.objectAt(step)?.display ?? "" : ""
    // Al abrir un solo módulo, ViewManager puede marcarlo como terminado al
    // volver a traducir los botones. En ese caso se identifica la página por nombre.
    readonly property bool finished: (steps.count > 1 && ViewManager.quitIcon === "dialog-ok-apply")
                                     || (step >= 0 && step === steps.count - 1
                                         && stepName === qsTranslate("FinishedQmlViewStep", "Finish", "@label"))
    readonly property bool installNext: ViewManager.nextIcon === "run-install"
                                        || stepName === qsTranslate("Config", "Summary", "@label")

    Instantiator {
        id: steps
        model: ViewManager
        delegate: QtObject { required property string display }
    }

    component NavButton: Button {
        id: button
        property string symbol
        property bool primary: false
        property bool quiet: false

        Accessible.name: text
        hoverEnabled: true
        padding: 0
        opacity: enabled ? 1 : 0.45
        scale: down ? 0.95 : 1
        Behavior on scale { NumberAnimation { duration: 120; easing.type: Easing.OutCubic } }

        background: Rectangle {
            radius: 32
            color: button.primary ? nav.ink : button.hovered ? "#EEF5FE"
                 : button.quiet ? "transparent" : "#FFFFFF"
            border.width: button.visualFocus || (!button.primary && !button.quiet) ? 2 : 0
            border.color: button.visualFocus ? "#3A6DB5" : "#D7E7FB"
        }

        contentItem: Item {
            implicitWidth: caption.implicitWidth + (button.quiet ? 20 : 48)
                           + (symbolText.visible ? symbolText.implicitWidth + 12 : 0)
            implicitHeight: 64

            Row {
                anchors.centerIn: parent
                spacing: 12
                Text {
                    id: caption
                    anchors.verticalCenter: parent.verticalCenter
                    text: button.text
                    color: button.primary ? "#FFFFFF" : button.quiet ? nav.muted : nav.ink
                    font.family: "Inter"
                    font.pixelSize: button.quiet ? 18 : 22
                    font.weight: button.quiet ? Font.Medium : Font.Bold
                }
                Text {
                    id: symbolText
                    anchors.verticalCenter: parent.verticalCenter
                    visible: button.symbol !== ""
                    text: button.symbol
                    color: "#FFFFFF"
                    font.family: "Material Symbols Rounded"
                    font.pixelSize: 24
                }
            }
        }
    }

    RowLayout {
        anchors.right: parent.right
        anchors.rightMargin: Math.min(90, Math.max(12, parent.width - implicitWidth - 16))
        anchors.verticalCenter: parent.verticalCenter
        spacing: 12
        visible: nav.step >= 0 && !nav.finished

        NavButton {
            text: T.t("Cancelar")
            quiet: true
            enabled: ViewManager.quitEnabled
            visible: ViewManager.quitVisible
            Layout.preferredHeight: Math.min(64, nav.height)
            onClicked: ViewManager.quit()
        }
        NavButton {
            text: T.t("Atrás")
            enabled: ViewManager.backEnabled
            visible: ViewManager.backAndNextVisible && nav.step > 0
            Layout.preferredWidth: 150
            Layout.preferredHeight: Math.min(64, nav.height)
            onClicked: ViewManager.back()
        }
        NavButton {
            text: nav.installNext ? T.t("Instalar ahora") : T.t("Continuar")
            primary: true
            symbol: nav.installNext ? "download" : "arrow_forward"
            enabled: ViewManager.nextEnabled
            visible: ViewManager.backAndNextVisible
            Layout.preferredHeight: Math.min(64, nav.height)
            onClicked: ViewManager.next()
        }
    }
}
