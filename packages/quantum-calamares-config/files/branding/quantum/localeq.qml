// SPDX-License-Identifier: GPL-3.0-or-later
import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import "components"
import "components/Theme.js" as Theme
import "components/Zonas.js" as Zones

Pagina {
    id: page
    step: 2
    title: "¿Dónde estás?"
    subtitle: "Así tu hora y tu idioma quedan bien."

    readonly property var location: config.currentLocation
    readonly property string zoneCode: config.currentTimezoneCode
    readonly property var coordinates: Zones.zones[zoneCode]
    readonly property var regionalZones: config.regionalZonesModel
    readonly property string cityName: location ? location.name : ""
    readonly property bool compact: header.parent.width < 755
    property date now: new Date()
    property real rotationAngle: 0
    readonly property real tilt: coordinates && coordinates[0] < -70 ? -Math.PI / 10 : Math.PI / 10
    property real drop: 0

    readonly property var selectedFormat: localeInfo(config.currentLCCode)
    readonly property var formatLocales: {
        const entries = [];
        const seen = new Set();
        for (const code of config.supportedLocales) {
            if (!/\.UTF-8$/i.test(code) || seen.has(code.toLowerCase()))
                continue;
            seen.add(code.toLowerCase());
            entries.push(localeInfo(code));
        }
        return entries;
    }

    function localeInfo(code) {
        const base = code.split(".")[0];
        const locale = Qt.locale(base);
        const language = locale.nativeLanguageName || "Formato local";
        const territory = locale.nativeTerritoryName;
        const name = language.charAt(0).toUpperCase() + language.slice(1);
        return {
            code: code,
            locale: locale,
            language: base.split("_")[0],
            country: base.split("_")[1] || "",
            name: territory ? name + " (" + territory + ")" : name
        };
    }

    function example(locale) {
        return now.toLocaleDateString(locale, Locale.ShortFormat) + " · " +
               Number(1234.56).toLocaleString(locale, "f", 2);
    }

    function searchKey(text) {
        return text.toLowerCase().normalize("NFD").replace(/[\u0300-\u036f]/g, "");
    }

    function turn(fromEntry) {
        if (!page.visible || !coordinates)
            return;
        const target = -coordinates[1] * Math.PI / 180;
        turnAnimation.stop();
        markerAnimation.stop();
        drop = 0;
        if (fromEntry)
            rotationAngle = target - 1.4;
        const difference = target - rotationAngle;
        turnAnimation.to = rotationAngle + Math.atan2(Math.sin(difference), Math.cos(difference));
        turnAnimation.restart();
    }

    function project(lat, lon) {
        const z = Math.cos(lat) * Math.cos(lon + rotationAngle);
        const y = Math.sin(lat);
        return {
            x: Math.cos(lat) * Math.sin(lon + rotationAngle),
            y: y * Math.cos(tilt) - z * Math.sin(tilt),
            z: y * Math.sin(tilt) + z * Math.cos(tilt)
        };
    }

    onZoneCodeChanged: {
        if (location && regionalZones.region !== location.region)
            regionalZones.region = location.region;
        turn(false);
    }
    onVisibleChanged: {
        if (visible) turn(true);
        else {
            turnAnimation.stop();
            markerAnimation.stop();
        }
    }
    onRotationAngleChanged: globe.requestPaint()
    onTiltChanged: globe.requestPaint()
    Component.onCompleted: {
        if (location) regionalZones.region = location.region;
        turn(true);
    }

    Timer {
        running: page.visible
        interval: 15000
        repeat: true
        triggeredOnStart: true
        onTriggered: page.now = new Date()
    }
    NumberAnimation {
        id: turnAnimation
        target: page
        property: "rotationAngle"
        duration: 2200
        easing.type: Easing.OutCubic
        onFinished: markerAnimation.restart()
    }
    NumberAnimation {
        id: markerAnimation
        target: page
        property: "drop"
        from: 0
        to: 1
        duration: 1250
    }

    component Setting: Tarjeta {
        id: setting
        property string symbol
        property string title
        property real valueHeight: 44
        default property alias valueContent: value.data
        interactive: false
        showCheck: false
        implicitHeight: Math.max(Math.round(104 * page.typeScale), valueHeight + 32)

        Burbuja {
            id: badge
            x: 18
            anchors.verticalCenter: parent.verticalCenter
            width: 62 * page.typeScale
            symbol: setting.symbol
        }
        Column {
            x: badge.x + badge.width + 16
            width: parent.width - x - 18
            anchors.verticalCenter: parent.verticalCenter
            spacing: 1
            Texto {
                text: setting.title
                color: Theme.muted
                font.pixelSize: 16
            }
            Item {
                id: value
                width: parent.width
                height: setting.valueHeight
            }
        }
    }

    GridLayout {
        id: split
        width: page.header.parent.width
        columns: page.compact ? 1 : 2
        columnSpacing: 34
        rowSpacing: 22

        Column {
            id: options
            Layout.fillWidth: true
            Layout.preferredWidth: 600
            Layout.maximumWidth: page.compact ? split.width : 600
            spacing: 16

            Entrada {
                width: options.width
                clock: page.clock
                order: 1
                Setting {
                    width: parent.width
                    symbol: "public"
                    title: "Región"
                    Selector {
                        id: region
                        anchors.fill: parent
                        font.pixelSize: Math.round(24 * page.typeScale)
                        font.weight: Font.Bold
                        model: config.regionModel
                        textRole: "name"
                        valueRole: "key"
                        currentIndex: count > 0 && page.location ? indexOfValue(page.regionalZones.region) : -1
                        Accessible.name: "Región"
                        onActivated: page.regionalZones.region = currentValue
                    }
                }
            }

            Entrada {
                width: options.width
                clock: page.clock
                order: 2
                Setting {
                    width: parent.width
                    symbol: "schedule"
                    title: "Zona horaria"
                    Selector {
                        id: zone
                        anchors.fill: parent
                        font.pixelSize: Math.round(24 * page.typeScale)
                        font.weight: Font.Bold
                        model: page.regionalZones
                        textRole: "name"
                        valueRole: "key"
                        searchable: true
                        currentIndex: count > 0 && page.location && page.location.region === page.regionalZones.region
                                      ? indexOfValue(page.location.zone) : -1
                        Accessible.name: "Zona horaria"
                        onActivated: config.setCurrentLocation(page.regionalZones.region, currentValue)
                    }
                }
            }

            Entrada {
                width: options.width
                clock: page.clock
                order: 3
                Setting {
                    id: formatCard
                    width: parent.width
                    valueHeight: formatValue.implicitHeight
                    interactive: true
                    symbol: "calendar_month"
                    title: "Formato"
                    Accessible.name: "Cambiar el formato de fechas y números"
                    onClicked: formats.open()

                    Column {
                        id: formatValue
                        width: parent.width - 32
                        Texto {
                            width: parent.width
                            elide: Text.ElideRight
                            font.pixelSize: Math.round(24 * page.typeScale)
                            font.weight: Font.Bold
                            text: page.selectedFormat.name
                        }
                        Texto {
                            width: parent.width
                            elide: Text.ElideRight
                            font.pixelSize: Math.round(17 * page.typeScale)
                            color: Theme.muted
                            text: page.example(page.selectedFormat.locale)
                        }
                    }
                    Icono {
                        anchors.right: parent.right
                        anchors.verticalCenter: parent.verticalCenter
                        text: "expand_more"
                        color: Theme.accent
                    }
                }
            }
        }

        Popup {
            id: formats
            parent: formatCard
            width: options.width
            padding: 12
            margins: 12
            modal: true
            dim: false
            focus: true
            closePolicy: Popup.CloseOnEscape | Popup.CloseOnPressOutside
            readonly property var matches: {
                if (!visible)
                    return [];
                const query = page.searchKey(search.text.trim());
                const language = config.currentLanguageCode.split(/[_.@-]/)[0];
                const country = page.location ? page.location.countryCode : "";
                const preferred = entry => entry.language === language && entry.country === country;
                return page.formatLocales
                           .filter(entry => page.searchKey(entry.name + " " + entry.code).includes(query))
                           .sort((a, b) => Number(preferred(b)) - Number(preferred(a))
                                           || a.name.localeCompare(b.name) || a.code.localeCompare(b.code));
            }

            function select(entry) {
                config.currentLCCode = entry.code;
                close();
            }

            onAboutToShow: {
                const top = formatCard.mapToItem(page, 0, 0).y;
                const available = page.height - top - margins;
                const scroll = page.viewport.contentItem;
                const remaining = Math.max(0, scroll.contentHeight - scroll.height - scroll.contentY);
                const shift = Math.min(Math.max(0, 184 - available), remaining);
                if (shift > 0)
                    scroll.contentY += shift;
                height = Math.min(420, Math.max(184, available + shift));
            }
            onOpened: search.forceActiveFocus()
            onClosed: search.clear()

            background: Item {
                Sombra { anchors.fill: parent; corner: 18 }
                Rectangle {
                    anchors.fill: parent
                    radius: 18
                    color: "white"
                    border.color: Theme.az3
                }
            }

            contentItem: ColumnLayout {
                spacing: 8

                Campo {
                    id: search
                    Layout.fillWidth: true
                    implicitHeight: 44
                    font.pixelSize: 16
                    placeholderText: "Buscar por nombre o código…"
                    Accessible.name: "Buscar formato"
                    onTextChanged: {
                        formatList.currentIndex = -1;
                        formatList.positionViewAtBeginning();
                    }
                    Keys.onDownPressed: formatList.incrementCurrentIndex()
                    Keys.onUpPressed: formatList.decrementCurrentIndex()
                    onAccepted: {
                        if (formatList.currentIndex >= 0)
                            formats.select(formats.matches[formatList.currentIndex]);
                        else if (formats.matches.length === 1)
                            formats.select(formats.matches[0]);
                    }
                }

                ListView {
                    id: formatList
                    Layout.fillWidth: true
                    Layout.fillHeight: true
                    clip: true
                    model: formats.matches
                    currentIndex: -1
                    keyNavigationWraps: true
                    ScrollBar.vertical: ScrollBar {}

                    delegate: ItemDelegate {
                        id: formatRow
                        required property var modelData
                        readonly property bool selected: modelData.code === config.currentLCCode
                        width: formatList.width - 10
                        implicitHeight: 57
                        highlighted: ListView.isCurrentItem
                        Accessible.name: modelData.name + ", " + page.example(modelData.locale)
                        onClicked: formats.select(modelData)

                        contentItem: RowLayout {
                            spacing: 12

                            ColumnLayout {
                                Layout.fillWidth: true
                                spacing: 1

                                Texto {
                                    Layout.fillWidth: true
                                    text: formatRow.modelData.name
                                    elide: Text.ElideRight
                                    font.pixelSize: 17
                                    font.weight: Font.DemiBold
                                }
                                Texto {
                                    Layout.fillWidth: true
                                    text: page.example(formatRow.modelData.locale)
                                    elide: Text.ElideRight
                                    font.pixelSize: 14
                                    color: Theme.muted
                                }
                            }
                            Texto {
                                text: formatRow.modelData.code
                                font.pixelSize: 12
                                color: Theme.muted
                            }
                            Icono {
                                visible: formatRow.selected
                                text: "check"
                                color: Theme.accent
                                font.pixelSize: 18
                            }
                        }
                        background: Rectangle {
                            radius: 10
                            color: formatRow.highlighted || formatRow.hovered ? Theme.selected
                                   : formatRow.selected ? Theme.card : "transparent"
                        }
                    }

                    Texto {
                        anchors.centerIn: parent
                        visible: formats.matches.length === 0
                        text: "No se encontraron formatos."
                        color: Theme.muted
                        font.pixelSize: 16
                    }
                }
            }
        }

        Entrada {
            id: world
            Layout.fillWidth: true
            Layout.preferredWidth: 630
            Layout.preferredHeight: globe.height + 44
            clock: page.clock
            order: 2

            Canvas {
                id: globe
                anchors.horizontalCenter: parent.horizontalCenter
                width: Math.min(580, parent.width, page.height * (page.compact ? 0.50 : 0.72))
                height: width
                readonly property real radius: width * 0.463
                readonly property real radians: Math.PI / 180
                readonly property var dots: {
                    let seed = 917;
                    const random = () => {
                        seed = (Math.imul(seed, 1664525) + 1013904223) >>> 0;
                        return seed / 4294967296;
                    };
                    return Array.from({ length: 220 }, () => [Math.asin(random() * 2 - 1), 2 * Math.PI * random()]);
                }

                function gridLine(ctx, points) {
                    for (let i = 1; i < points.length; ++i) {
                        const p = points[i - 1], q = points[i];
                        const depth = (p.z + q.z) / 2;
                        ctx.strokeStyle = Qt.rgba(0.227, 0.427, 0.710, depth <= 0 ? 0.035 : 0.12 + depth * 0.22);
                        ctx.beginPath();
                        ctx.moveTo(p.x * radius, -p.y * radius);
                        ctx.lineTo(q.x * radius, -q.y * radius);
                        ctx.stroke();
                    }
                }

                onPaint: {
                    const ctx = getContext("2d");
                    const r = radius;
                    ctx.reset();
                    ctx.translate(width / 2, height / 2);
                    const fill = ctx.createRadialGradient(-r * 0.39, -r * 0.48, 0, 0, 0, r);
                    fill.addColorStop(0, "#FFFFFF");
                    fill.addColorStop(0.63, Theme.az3);
                    fill.addColorStop(1, Theme.az);
                    ctx.shadowColor = "#7AA9CCF7";
                    ctx.shadowBlur = 19;
                    ctx.shadowOffsetY = 8;
                    ctx.fillStyle = fill;
                    ctx.beginPath();
                    ctx.arc(0, 0, r, 0, 2 * Math.PI);
                    ctx.fill();
                    ctx.shadowColor = "transparent";
                    ctx.lineWidth = 1.1;
                    for (let lon = 0; lon < 360; lon += 30) {
                        const line = [];
                        for (let lat = -90; lat <= 90; lat += 3)
                            line.push(page.project(lat * radians, lon * radians));
                        gridLine(ctx, line);
                    }
                    for (let lat = -60; lat <= 60; lat += 30) {
                        const line = [];
                        for (let lon = 0; lon <= 360; lon += 3)
                            line.push(page.project(lat * radians, lon * radians));
                        gridLine(ctx, line);
                    }
                    for (const dot of dots) {
                        const p = page.project(dot[0], dot[1]);
                        if (p.z <= 0) continue;
                        ctx.fillStyle = Qt.rgba(0.227, 0.427, 0.710, 0.15 + p.z * 0.34);
                        ctx.beginPath();
                        ctx.arc(p.x * r, -p.y * r, 1 + p.z * 0.5, 0, 2 * Math.PI);
                        ctx.fill();
                    }
                }

                TapHandler {
                    onTapped: eventPoint => {
                        const x = (eventPoint.position.x - globe.width / 2) / globe.radius;
                        const y = -(eventPoint.position.y - globe.height / 2) / globe.radius;
                        if (x * x + y * y >= 1) return;
                        const depth = Math.sqrt(1 - x * x - y * y);
                        const lat = Math.asin(y * Math.cos(page.tilt) + depth * Math.sin(page.tilt));
                        const z = -y * Math.sin(page.tilt) + depth * Math.cos(page.tilt);
                        const lon = Math.atan2(x, z) - page.rotationAngle;
                        const degrees = Math.atan2(Math.sin(lon), Math.cos(lon)) / globe.radians;
                        const match = config.zonesModel.lookup(lat / globe.radians, degrees);
                        if (match) config.setCurrentLocation(match.region, match.zone);
                    }
                }
            }

            Item {
                id: marker
                readonly property var point: page.coordinates ? page.project(page.coordinates[0] * globe.radians,
                                                                              page.coordinates[1] * globe.radians) : null
                readonly property real settle: Math.min(1, page.drop * 4)
                visible: point !== null && point.z > 0 && page.drop > 0
                x: globe.x + globe.width / 2 + (point ? point.x * globe.radius : 0)
                y: globe.height / 2 - (point ? point.y * globe.radius : 0)
                opacity: Math.min(1, page.drop * 7)

                Repeater {
                    model: 2
                    Rectangle {
                        required property int index
                        readonly property real wave: Math.max(0, Math.min(1, page.drop * 1.45 - 0.29 - index * 0.26))
                        anchors.centerIn: parent
                        width: 24 + wave * 100
                        height: width
                        radius: width / 2
                        color: "transparent"
                        border.color: Theme.accent
                        border.width: 2
                        opacity: wave > 0 ? (1 - wave) * 0.55 : 0
                    }
                }
                Canvas {
                    width: 34
                    height: width
                    x: -width / 2
                    y: -height / 2 - (1 - marker.settle) * (1 - marker.settle) * 72
                    onPaint: {
                        const ctx = getContext("2d");
                        ctx.reset();
                        ctx.translate(width / 2, height / 2);
                        Theme.star(ctx, width / 2);
                        ctx.fillStyle = Theme.accent;
                        ctx.fill();
                    }
                }
                Sombra {
                    anchors.fill: callout
                    corner: callout.radius
                    opacity: callout.opacity
                }

                Rectangle {
                    id: callout
                    x: Math.max(4 - marker.x, Math.min(26, world.width - width - marker.x - 4))
                    y: marker.y > globe.height * 0.72 ? -height - 15 : 17
                    width: Math.min(world.width - 8, Math.max(city.implicitWidth, time.implicitWidth) + 34)
                    height: label.height + 22
                    radius: 17
                    color: "white"
                    border.color: Theme.az3
                    opacity: Math.min(1, Math.max(0, page.drop - 0.15) * 3)

                    Column {
                        id: label
                        x: 17
                        y: 11
                        width: parent.width - 34
                        Texto {
                            id: city
                            width: parent.width
                            elide: Text.ElideRight
                            text: page.cityName
                            font.pixelSize: 21
                            font.weight: Font.Bold
                        }
                        Texto {
                            id: time
                            text: Zones.timeAt(page.zoneCode, page.now)
                            color: Theme.muted
                            font.pixelSize: 17
                        }
                    }
                }
            }
        }
    }
}
