// SPDX-License-Identifier: GPL-3.0-or-later
import QtQuick
import QtQuick.Controls
import QtQml.Models
import "components"
import "components/Theme.js" as Theme

Pagina {
    id: page
    step: 1
    title: "¿En qué idioma hablamos?"
    subtitle: "Puedes cambiarlo cuando quieras."

    property var languages: []
    readonly property string query: search.text.trim().toLowerCase()
    onActivatedInCalamaresChanged: {
        if (activatedInCalamares)
            Qt.callLater(page.revealSelection);
    }

    function rank(language, latinAmerican) {
        const english = language.englishLabel;
        if (language.index === latinAmerican) return 0;
        if (english === "Spanish (Mexico)") return 1;
        if (english === "Spanish" || english === "Spanish (Spain)") return 2;
        if (english === "English" || english === "English (United States)") return 3;
        if (english === "Portuguese (Brazil)") return 4;
        return 5;
    }

    function rebuildLanguages() {
        const entries = [];
        for (let i = 0; i < languageSource.count; ++i) {
            const language = languageSource.objectAt(i);
            if (language)
                entries.push({ index: language.index, label: language.label, englishLabel: language.englishLabel });
        }
        const latinAmerican = entries.find(language => language.englishLabel === "Spanish (Chile)")
            || entries.find(language => /^Spanish \((?!Mexico\)|Spain\))/.test(language.englishLabel));
        const preferred = latinAmerican ? latinAmerican.index : -1;
        entries.sort((a, b) => page.rank(a, preferred) - page.rank(b, preferred)
                               || a.label.localeCompare(b.label));
        languages = entries;
        Qt.callLater(page.revealSelection);
    }

    function matches(language) {
        return (language.label + " " + language.englishLabel).toLowerCase().includes(query);
    }

    function revealSelection() {
        if (!visible)
            return;
        const selected = languages.findIndex(language => language.index === config.localeIndex);
        const row = rows.itemAt(selected);
        if (!row)
            return;
        if (!matches(languages[selected])) {
            search.clear();
            Qt.callLater(revealSelection);
            return;
        }

        list.forceLayout();
        const flick = viewport.contentItem;
        const top = row.mapToItem(flick.contentItem, 0, 0).y;
        const bottom = top + row.height;
        if (top < flick.contentY || bottom > flick.contentY + flick.height) {
            const limit = Math.max(0, flick.contentHeight - flick.height);
            flick.contentY = Math.min(limit, Math.max(0, top - list.spacing));
        }
    }

    Instantiator {
        id: languageSource
        model: config.languagesModel
        delegate: QtObject {
            required property int index
            required property string label
            required property string englishLabel
        }
        onObjectAdded: Qt.callLater(page.rebuildLanguages)
        onObjectRemoved: Qt.callLater(page.rebuildLanguages)
    }

    Connections {
        target: config
        function onLocaleIndexChanged() { Qt.callLater(page.revealSelection); }
    }

    Connections {
        target: page
        function onVisibleChanged() {
            if (page.visible)
                Qt.callLater(page.revealSelection);
        }
    }

    function greeting(label, english) {
        const name = (label + " " + english).toLowerCase();
        if (/español|spanish/.test(name)) return "Hola";
        if (/english/.test(name)) return "Hello";
        if (/portugu/.test(name)) return "Olá";
        if (/français|french/.test(name)) return "Bonjour";
        if (/deutsch|german/.test(name)) return "Hallo";
        if (/italiano|italian/.test(name)) return "Ciao";
        return "";
    }

    Entrada {
        width: page.header.parent.width
        visible: !config.requirementsModel.satisfiedRequirements
        clock: page.clock
        order: 1

        Rectangle {
            width: parent.width
            height: warning.height + 36
            radius: 24
            color: "#FFF6E5"

            Icono {
                x: 20
                y: 17
                text: "warning"
            }

            Column {
                id: warning
                x: 66
                y: 18
                width: parent.width - x - 20
                spacing: 8
                Texto {
                    width: parent.width
                    text: config.requirementsModel.satisfiedMandatory
                          ? "Puedes continuar, aunque algunas funciones podrían quedar desactivadas."
                          : "Este equipo no cumple los requisitos mínimos para instalar Quantum."
                    font.weight: Font.Bold
                    wrapMode: Text.WordWrap
                }
                Repeater {
                    model: config.unsatisfiedRequirements
                    Texto {
                        required property string negatedText
                        width: warning.width
                        text: negatedText
                        textFormat: Text.AutoText
                        font.pixelSize: 17
                        wrapMode: Text.WordWrap
                    }
                }
            }
        }
    }

    Entrada {
        width: page.header.parent.width
        visible: !!config.supportUrl || !!config.knownIssuesUrl
        clock: page.clock
        order: 2

        Flow {
            width: parent.width
            spacing: 10
            Pildora {
                visible: !!config.supportUrl
                text: "Obtener ayuda"
                onClicked: Qt.openUrlExternally(config.supportUrl)
            }
            Pildora {
                visible: !!config.knownIssuesUrl
                text: "Ver problemas conocidos"
                onClicked: Qt.openUrlExternally(config.knownIssuesUrl)
            }
        }
    }

    Entrada {
        width: page.header.parent.width
        clock: page.clock
        order: 2
        Campo {
            id: search
            width: parent.width
            height: 50
            font.pixelSize: 18
            placeholderText: "Buscar idioma…"
        }
    }

    Column {
        id: list
        width: page.header.parent.width
        spacing: 13
        LayoutMirroring.enabled: false
        LayoutMirroring.childrenInherit: true

        Repeater {
            id: rows
            model: page.languages
            Item {
                id: row
                required property int index
                required property var modelData
                width: list.width
                height: page.typeScale < 0.8 ? 82 : 104
                visible: page.matches(modelData)

                Entrada {
                    anchors.fill: parent
                    clock: page.clock
                    order: 3 + Math.min(8, row.index)

                    Tarjeta {
                        id: card
                        anchors.fill: parent
                        selected: config.localeIndex === row.modelData.index
                        Accessible.name: row.modelData.label
                        onClicked: config.localeIndex = row.modelData.index

                        Burbuja {
                            id: badge
                            x: 18
                            anchors.verticalCenter: parent.verticalCenter
                            width: 62 * page.typeScale
                            symbol: "translate"
                            selected: card.selected
                        }
                        Texto {
                            x: badge.x + badge.width + 20
                            width: Math.max(0, parent.width - x - salute.width - 68)
                            anchors.verticalCenter: parent.verticalCenter
                            horizontalAlignment: Text.AlignLeft
                            text: row.modelData.label
                            font.pixelSize: Math.round(28 * page.typeScale)
                            font.weight: Font.ExtraBold
                            elide: Text.ElideRight
                        }
                        Texto {
                            id: salute
                            anchors.right: parent.right
                            anchors.rightMargin: 58
                            anchors.verticalCenter: parent.verticalCenter
                            width: Math.min(implicitWidth, parent.width * 0.29)
                            elide: Text.ElideRight
                            color: Theme.muted
                            font.pixelSize: Math.round(24 * page.typeScale)
                            text: page.greeting(row.modelData.label, row.modelData.englishLabel)
                        }
                    }
                }
            }
        }
    }
}
