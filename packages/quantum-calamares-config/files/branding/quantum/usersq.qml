// SPDX-License-Identifier: GPL-3.0-or-later
import QtQuick
import QtQuick.Controls
import "components"
import "components/Theme.js" as Theme

Pagina {
    id: page
    step: 5
    title: "Creemos tu cuenta"
    subtitle: "Así te saluda Quantum cada vez que enciendes."
    readonly property string initial: config.fullName.trim().slice(0, 1).toLocaleUpperCase()
    readonly property string password: config.userPassword
    readonly property int strength: !password.length ? 0
        : password.length < 8 || config.userPasswordValidity === 1 ? 1
        : password.length >= 12 &&
          (/[a-z]/i.test(password) && /[^a-z]/i.test(password) || password.length >= 16) ? 3 : 2
    readonly property bool compact: header.parent.width < 700

    component AccountField: Column {
        id: field
        property string label
        property string error
        property bool valid: false
        property alias input: inputControl
        spacing: 4
        Texto {
            text: field.label
            font.pixelSize: 17
            color: Theme.muted
        }
        Item {
            width: parent.width
            height: Math.round(60 * page.typeScale)
            Campo {
                id: inputControl
                anchors.fill: parent
                Accessible.name: field.label
                rightPadding: 48
                font.pixelSize: Math.round(22 * page.typeScale)
            }
            Icono {
                anchors.right: parent.right
                anchors.rightMargin: 14
                anchors.verticalCenter: parent.verticalCenter
                text: "check"
                color: Theme.accent
                scale: field.valid ? 1 : 0
                Behavior on scale { NumberAnimation { duration: 330; easing.type: Easing.OutBack } }
            }
        }
        Texto {
            width: parent.width
            visible: text.length > 0
            text: field.error
            color: Theme.error
            font.pixelSize: 14
            wrapMode: Text.WordWrap
        }
    }

    component AccountSwitch: Switch {
        id: toggle
        font.family: "Inter"
        font.pixelSize: 17
        spacing: 10
        indicator: Rectangle {
            x: toggle.leftPadding
            anchors.verticalCenter: parent.verticalCenter
            width: 44
            height: 25
            radius: 13
            color: toggle.checked ? Theme.accent : Theme.az3
            border.width: toggle.visualFocus ? 2 : 0
            border.color: Theme.ink
            Rectangle {
                x: toggle.checked ? 22 : 3
                anchors.verticalCenter: parent.verticalCenter
                width: 19
                height: 19
                radius: 10
                color: "white"
                Behavior on x { NumberAnimation { duration: 170; easing.type: Easing.OutCubic } }
            }
        }
        contentItem: Texto {
            text: toggle.text
            leftPadding: 54
            verticalAlignment: Text.AlignVCenter
            font: toggle.font
            wrapMode: Text.WordWrap
        }
    }

    Item {
        id: account
        width: page.header.parent.width
        height: Math.max(avatar.height, form.y + form.height)

        Entrada {
            id: avatar
            x: page.compact ? (parent.width - width) / 2 : Math.min(52, parent.width * 0.035)
            width: page.compact ? 105 : Math.min(240, parent.width * 0.28)
            height: width
            clock: page.clock
            order: 1

            Sombra {
                anchors.fill: parent
                corner: width / 2
                spread: 24
                offset: 8
                tint: Theme.az2
                strength: 0.33
            }

            Rectangle {
                anchors.fill: parent
                radius: width / 2
                color: Theme.az


                Rectangle {
                    anchors.fill: parent
                    anchors.margins: parent.width * 0.055
                    radius: width / 2
                    color: Theme.az3
                    border.color: "white"
                    border.width: Math.max(3, width * 0.035)

                    Icono {
                        anchors.centerIn: parent
                        visible: !page.initial
                        text: "person"
                        color: Theme.accent
                        font.pixelSize: Math.round(avatar.width * 0.40)
                    }
                    Texto {
                        id: monogram
                        anchors.centerIn: parent
                        text: page.initial
                        color: Theme.accent
                        font.pixelSize: Math.round(avatar.width * 0.40)
                        font.weight: Font.ExtraBold
                        scale: text ? 1 : 0
                        Behavior on scale { NumberAnimation { duration: 420; easing.type: Easing.OutBack } }
                    }
                }
            }
        }

        Column {
            id: form
            x: page.compact ? 0 : Math.min(400, account.width * 0.31)
            y: page.compact ? avatar.height + 18 : 0
            width: Math.min(880, account.width - x)
            spacing: 10

            Entrada {
                width: form.width
                clock: page.clock
                order: 2
                AccountField {
                    width: parent.width
                    label: "Tu nombre"
                    input.enabled: config.isEditable("fullName")
                    input.text: config.fullName
                    input.onTextEdited: config.fullName = input.text
                }
            }
            Entrada {
                width: form.width
                clock: page.clock
                order: 3
                AccountField {
                    width: parent.width
                    label: "Nombre de usuario"
                    input.enabled: config.isEditable("loginName")
                    error: input.text ? config.loginNameStatus : ""
                    valid: input.text.length > 0 && !error
                    input.text: config.loginName
                    input.onTextEdited: config.loginName = input.text
                }
            }
            Entrada {
                width: form.width
                clock: page.clock
                order: 4
                AccountField {
                    width: parent.width
                    label: "Nombre del PC"
                    error: input.text ? config.hostnameStatus : ""
                    valid: input.text.length > 0 && !error
                    input.text: config.hostname
                    input.onTextEdited: config.hostname = input.text
                }
            }
            Entrada {
                width: form.width
                clock: page.clock
                order: 5
                AccountField {
                    width: parent.width
                    label: "Contraseña"
                    input.echoMode: TextInput.Password
                    input.text: config.userPassword
                    input.onTextEdited: config.userPassword = input.text
                }
            }
            Entrada {
                width: form.width
                clock: page.clock
                order: 6
                AccountField {
                    width: parent.width
                    label: "Repite la contraseña"
                    error: input.text && config.userPasswordValidity !== 0 ? config.userPasswordMessage : ""   // con 0 (válida) Calamares manda «OK!» = «Entendido»: no es un error
                    valid: input.text.length > 0 && config.userPasswordValidity === 0
                    input.echoMode: TextInput.Password
                    input.text: config.userPasswordSecondary
                    input.onTextEdited: config.userPasswordSecondary = input.text
                }
            }

            Entrada {
                width: form.width
                clock: page.clock
                order: 7
                Row {
                    width: parent.width
                    spacing: 12
                    readonly property color strengthColor: ["#5D6B85", "#E79A9A", Theme.az2, Theme.accent][page.strength]
                    Texto {
                        text: "Seguridad"
                        font.pixelSize: 17
                        color: Theme.muted
                    }
                    Rectangle {
                        anchors.verticalCenter: parent.verticalCenter
                        width: Math.max(45, parent.width - 190)
                        height: 10
                        radius: 5
                        color: Theme.card
                        Rectangle {
                            width: parent.width * page.strength / 3
                            height: parent.height
                            radius: parent.radius
                            color: parent.parent.strengthColor
                            Behavior on width { NumberAnimation { duration: 300; easing.type: Easing.OutCubic } }
                            Behavior on color { ColorAnimation { duration: 240 } }
                        }
                    }
                    Texto {
                        text: ["", "Débil", "Buena", "Segura"][page.strength]
                        font.pixelSize: 17
                        color: page.strength === 1 ? Theme.error : Theme.accent
                    }
                }
            }

            Entrada {
                width: form.width
                clock: page.clock
                order: 8
                Column {
                    width: parent.width
                    spacing: 8

                    AccountSwitch {
                        width: parent.width
                        text: "Iniciar sesión automáticamente"
                        checked: config.doAutoLogin
                        onToggled: config.doAutoLogin = checked
                    }
                    AccountSwitch {
                        width: parent.width
                        visible: config.permitWeakPasswords
                        text: "Exigir contraseñas seguras"
                        checked: config.requireStrongPasswords
                        onToggled: config.requireStrongPasswords = checked
                    }
                    AccountSwitch {
                        width: parent.width
                        visible: config.writeRootPassword
                        text: "Usar la misma contraseña para administrar el sistema"
                        checked: config.reuseUserPasswordForRoot
                        onToggled: config.reuseUserPasswordForRoot = checked
                    }
                    AccountField {
                        width: parent.width
                        visible: config.writeRootPassword && !config.reuseUserPasswordForRoot
                        label: "Contraseña de administración"
                        input.echoMode: TextInput.Password
                        input.text: config.rootPassword
                        input.onTextEdited: config.rootPassword = input.text
                    }
                    AccountField {
                        width: parent.width
                        visible: config.writeRootPassword && !config.reuseUserPasswordForRoot
                        label: "Repite la contraseña de administración"
                        error: input.text && config.rootPasswordValidity !== 0 ? config.rootPasswordMessage : ""
                        valid: input.text.length > 0 && config.rootPasswordValidity === 0
                        input.echoMode: TextInput.Password
                        input.text: config.rootPasswordSecondary
                        input.onTextEdited: config.rootPasswordSecondary = input.text
                    }
                }
            }
        }
    }
}
