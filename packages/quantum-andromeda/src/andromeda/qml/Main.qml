import QtQuick
import QtQuick.Controls
import QtQuick.Dialogs
import QtQuick.Layouts

// Andrómeda: apps de Android en Quantum, sin complicaciones.
ApplicationWindow {
    id: window
    width: 1240
    height: 820
    minimumWidth: 900
    minimumHeight: 620
    visible: true
    title: tr.t("Andrómeda")
    color: theme.bg

    Theme { id: theme }

    readonly property string st: andromeda.status
    readonly property bool ready: st === "running" || st === "stopped" || st === "starting"
    property string tab: startTab || ((andromeda.apps || []).some(a => !a.system) ? "mine" : "explore")
    readonly property var mine: (andromeda.apps || []).filter(a => !a.system && (!search.text || a.name.toLowerCase().indexOf(search.text.toLowerCase()) >= 0))
    readonly property var system: (andromeda.apps || []).filter(a => a.system)
    readonly property var fileJobs: Object.keys(andromeda.jobs || {}).filter(k => k.indexOf("file:") === 0).map(k => andromeda.jobs[k])
    property bool showSystem: false

    Connections {
        target: andromeda
        function onToast(msg) { toast.show(msg); }
    }

    FileDialog {
        id: picker
        title: tr.t("Elige una app de Android (.apk)")
        nameFilters: [tr.t("Apps de Android (*.apk)")]
        onAccepted: andromeda.installFile(selectedFile.toString())
    }

    // arrastrar un .apk a la ventana
    DropArea {
        id: drop
        anchors.fill: parent
        keys: ["text/uri-list"]
        onDropped: d => { for (const u of d.urls) andromeda.installFile(u.toString()); }
        z: 50
        Rectangle {
            anchors.fill: parent; anchors.margins: 14
            visible: drop.containsDrag
            radius: 28; color: theme.alpha(theme.mint, 0.12)
            border.width: 3; border.color: theme.mint
            ColumnLayout {
                anchors.centerIn: parent; spacing: 10
                Sym { Layout.alignment: Qt.AlignHCenter; text: "install_mobile"; size: 64; color: theme.mint; fill: 1 }
                T { Layout.alignment: Qt.AlignHCenter; text: tr.t("Suelta aquí la app para instalarla"); font.pixelSize: 22; font.weight: Font.Bold }
            }
        }
    }

    Flickable {
        id: page
        anchors.fill: parent
        contentHeight: col.implicitHeight + 40
        clip: true
        boundsBehavior: Flickable.StopAtBounds
        ScrollBar.vertical: ScrollBar {}

        ColumnLayout {
            id: col
            x: 28; y: 22
            width: page.width - 56
            spacing: 24

            // ------------------------------------------------ cabecera
            RowLayout {
                Layout.fillWidth: true
                spacing: 14
                Image { source: "logo.svg"; sourceSize: Qt.size(92, 92); Layout.preferredWidth: 46; Layout.preferredHeight: 46 }
                T { text: tr.t("Andrómeda"); font.pixelSize: 28; font.weight: Font.Black }
                Item { Layout.preferredWidth: 12 }
                Rectangle {
                    visible: window.ready
                    implicitWidth: tabsRow.implicitWidth + 8; implicitHeight: 48; radius: 24
                    color: theme.card
                    Row {
                        id: tabsRow
                        anchors.centerIn: parent
                        spacing: 4
                        Repeater {
                            model: [{ id: "mine", t: tr.t("Mis apps"), i: "apps" }, { id: "explore", t: tr.t("Explorar"), i: "explore" }]
                            Rectangle {
                                id: tabBtn
                                required property var modelData
                                readonly property bool on: window.tab === modelData.id
                                width: tabTxt.implicitWidth + 64; height: 40; radius: 20
                                color: on ? theme.mint : tabArea.containsMouse ? theme.high : "transparent"
                                Behavior on color { ColorAnimation { duration: 160 } }
                                Row {
                                    anchors.centerIn: parent; spacing: 8
                                    Sym { text: tabBtn.modelData.i; size: 20; fill: tabBtn.on ? 1 : 0; color: tabBtn.on ? theme.ink : theme.fg; anchors.verticalCenter: parent.verticalCenter }
                                    T { id: tabTxt; text: tabBtn.modelData.t; font.weight: Font.Bold; color: tabBtn.on ? theme.ink : theme.fg; anchors.verticalCenter: parent.verticalCenter }
                                }
                                MouseArea { id: tabArea; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: { window.tab = tabBtn.modelData.id; page.contentY = 0; } }
                            }
                        }
                    }
                }
                Rectangle {
                    visible: window.ready
                    Layout.fillWidth: true
                    Layout.minimumWidth: 180
                    Layout.maximumWidth: 420
                    implicitHeight: 48; radius: 24
                    color: theme.card
                    border.width: search.activeFocus ? 2 : 1
                    border.color: search.activeFocus ? theme.mint : theme.alpha(theme.fg, 0.06)
                    RowLayout {
                        anchors.fill: parent; anchors.leftMargin: 18; anchors.rightMargin: 16; spacing: 10
                        Sym { text: "search"; color: theme.muted }
                        TextInput {
                            id: search
                            Layout.fillWidth: true
                            font.family: theme.font; font.pixelSize: 15; color: theme.fg; clip: true
                            selectionColor: theme.mint
                            onTextChanged: if (window.tab === "explore") searchTimer.restart()
                            Keys.onReturnPressed: { window.tab = "explore"; andromeda.search(text); }
                            T { anchors.verticalCenter: parent.verticalCenter; visible: !search.text; color: theme.muted; font.pixelSize: 15
                                text: window.tab === "explore" ? tr.t("Busca apps y juegos…") : tr.t("Busca en tus apps…") }
                        }
                    }
                    Timer { id: searchTimer; interval: 450; onTriggered: andromeda.search(search.text) }
                }
                Item { Layout.fillWidth: true }
                Btn { visible: window.ready; icon: "upload_file"; text: tr.t("Instalar un APK"); style: "tonal"; onClicked: picker.open() }
                // encender / apagar Android
                Rectangle {
                    visible: window.ready
                    implicitWidth: pwrRow.implicitWidth + 32; implicitHeight: 46; radius: 23
                    color: window.st === "running" ? theme.alpha(theme.mint, pwrArea.containsMouse ? 0.3 : 0.2) : pwrArea.containsMouse ? theme.highest : theme.high
                    RowLayout {
                        id: pwrRow
                        anchors.centerIn: parent; spacing: 8
                        Rectangle { implicitWidth: 10; implicitHeight: 10; radius: 5
                                    color: window.st === "running" ? theme.mint : window.st === "starting" ? theme.tertiary : theme.muted
                                    SequentialAnimation on opacity { running: window.st === "starting"; loops: Animation.Infinite
                                        NumberAnimation { to: 0.3; duration: 500 } NumberAnimation { to: 1; duration: 500 } } }
                        T { font.weight: Font.DemiBold
                            text: window.st === "running" ? tr.t("Android encendido") : window.st === "starting" ? tr.t("Encendiendo…") : tr.t("Android apagado") }
                    }
                    MouseArea { id: pwrArea; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: andromeda.toggleAndroid() }
                    ToolTip.visible: pwrArea.containsMouse
                    ToolTip.text: window.st === "running" ? tr.t("Apágalo para liberar memoria. Se enciende solo al abrir una app.") : tr.t("Se enciende solo al abrir una app.")
                }
            }

            // ------------------------------------------------ primera vez
            Rectangle {
                visible: !window.ready
                Layout.fillWidth: true
                Layout.topMargin: 10
                implicitHeight: setupCol.implicitHeight + 80
                radius: 32
                color: theme.card
                ColumnLayout {
                    id: setupCol
                    anchors.centerIn: parent
                    width: Math.min(parent.width - 80, 720)
                    spacing: 18
                    Image { Layout.alignment: Qt.AlignHCenter; source: "logo.svg"; sourceSize: Qt.size(240, 240); Layout.preferredWidth: 120; Layout.preferredHeight: 120 }
                    T { Layout.alignment: Qt.AlignHCenter; text: tr.t("Tus apps de Android, en tu PC"); font.pixelSize: 30; font.weight: Font.Black }
                    T { Layout.fillWidth: true; horizontalAlignment: Text.AlignHCenter; wrapMode: Text.Wrap; color: theme.muted; font.pixelSize: 15
                        text: tr.t("Andrómeda trae un Android completo que corre junto a tus programas. Cada app se abre en su propia ventana y aparece en el menú Inicio.") }
                    // lo que hace (antes de empezar)
                    GridLayout {
                        visible: !andromeda.setup.busy && !andromeda.setup.error
                        Layout.alignment: Qt.AlignHCenter
                        columns: 2; columnSpacing: 28; rowSpacing: 12
                        Repeater {
                            model: [{ i: "download", t: tr.t("Descarga Android una sola vez (unos 900 MB)") },
                                    { i: "android", t: tr.t("Sin cuenta de Google: tus datos quedan en tu PC") },
                                    { i: "sports_esports", t: tr.t("Abre juegos y apps hechos para celular") },
                                    { i: "storefront", t: tr.t("Instala apps desde aquí o con un .apk") }]
                            RowLayout {
                                required property var modelData
                                spacing: 10
                                Sym { text: modelData.i; color: theme.mint; fill: 1 }
                                T { text: modelData.t; font.pixelSize: 14 }
                            }
                        }
                    }
                    // avance
                    ColumnLayout {
                        visible: andromeda.setup.busy
                        Layout.fillWidth: true
                        spacing: 10
                        RowLayout {
                            Layout.fillWidth: true
                            T { Layout.fillWidth: true; font.weight: Font.DemiBold
                                text: ({ auth: tr.t("Escribe tu contraseña para empezar…"), descargar: tr.t("Descargando Android…"),
                                         grafica: tr.t("Ajustando la gráfica…"), arm: tr.t("Preparando las apps de celular…"),
                                         servicio: tr.t("Dejándolo listo…"), listo: tr.t("Listo") })[andromeda.setup.step] || tr.t("Preparando…") }
                            T { text: andromeda.setup.progress + " %"; color: theme.muted }
                        }
                        Rectangle {
                            Layout.fillWidth: true; implicitHeight: 10; radius: 5; color: theme.highest
                            Rectangle { width: parent.width * Math.max(0.02, andromeda.setup.progress / 100); height: parent.height; radius: 5; color: theme.mint
                                        Behavior on width { NumberAnimation { duration: 400 } } }
                        }
                        T { Layout.fillWidth: true; color: theme.muted; font.pixelSize: 13; wrapMode: Text.Wrap
                            text: tr.t("Puede tardar unos minutos según tu internet. Puedes seguir usando el PC.") }
                    }
                    // error
                    RowLayout {
                        visible: !andromeda.setup.busy && !!andromeda.setup.error
                        Layout.fillWidth: true
                        spacing: 10
                        Sym { text: "error"; color: theme.error; fill: 1 }
                        T { Layout.fillWidth: true; wrapMode: Text.Wrap
                            text: ({ cancelado: tr.t("No escribiste la contraseña, así que no se cambió nada."),
                                     descarga: tr.t("No se pudo descargar Android. Revisa tu internet e inténtalo de nuevo."),
                                     servicio: tr.t("Android se descargó, pero no pudo arrancar. Reinicia el PC e inténtalo de nuevo."),
                                     "sin-waydroid": tr.t("Falta Waydroid. Actualiza Quantum e inténtalo de nuevo.") })[andromeda.setup.error]
                                  || tr.t("Algo salió mal. Los detalles quedaron en /var/log/quantum-andromeda.log.") }
                    }
                    Btn {
                        visible: !andromeda.setup.busy
                        Layout.alignment: Qt.AlignHCenter
                        icon: andromeda.setup.error ? "refresh" : "rocket_launch"
                        text: andromeda.setup.error ? tr.t("Intentar de nuevo") : tr.t("Preparar Android")
                        onClicked: andromeda.prepare()
                    }
                }
            }

            // ------------------------------------------------ instalando un .apk
            Repeater {
                model: window.fileJobs
                Rectangle {
                    required property var modelData
                    Layout.fillWidth: true
                    implicitHeight: 60; radius: 20; color: theme.alpha(theme.mint, 0.12)
                    RowLayout {
                        anchors.fill: parent; anchors.margins: 16; spacing: 12
                        Sym { text: "install_mobile"; color: theme.mint; fill: 1 }
                        T { Layout.fillWidth: true; text: tr.t("Instalando ") + modelData.name + "…"; font.weight: Font.DemiBold }
                    }
                }
            }

            // ------------------------------------------------ Mis apps
            ColumnLayout {
                visible: window.ready && window.tab === "mine"
                Layout.fillWidth: true
                spacing: 16
                T { text: tr.t("Mis apps"); font.pixelSize: 20; font.weight: Font.Bold; visible: window.mine.length > 0 }
                Flow {
                    Layout.fillWidth: true
                    spacing: 14
                    Repeater { model: window.mine; AppTile { required property var modelData; app: modelData } }
                }
                // vacío
                Rectangle {
                    visible: window.mine.length === 0
                    Layout.fillWidth: true
                    implicitHeight: 260; radius: 28; color: theme.card
                    ColumnLayout {
                        anchors.centerIn: parent; spacing: 12
                        Sym { Layout.alignment: Qt.AlignHCenter; text: window.st === "stopped" ? "power_settings_new" : "install_mobile"; size: 56; color: theme.mint }
                        T { Layout.alignment: Qt.AlignHCenter; font.pixelSize: 20; font.weight: Font.Bold
                            text: window.st === "stopped" && !(andromeda.apps || []).length ? tr.t("Enciende Android para ver tus apps") : tr.t("Todavía no tienes apps de Android") }
                        T { Layout.alignment: Qt.AlignHCenter; color: theme.muted
                            text: tr.t("Búscalas en Explorar o arrastra un archivo .apk a esta ventana.") }
                        RowLayout {
                            Layout.alignment: Qt.AlignHCenter; Layout.topMargin: 6; spacing: 10
                            Btn { icon: "explore"; text: tr.t("Explorar"); onClicked: window.tab = "explore" }
                            Btn { visible: window.st === "stopped"; style: "tonal"; icon: "power_settings_new"; text: tr.t("Encender Android"); onClicked: andromeda.toggleAndroid() }
                        }
                    }
                }
                // del sistema
                RowLayout {
                    visible: window.system.length > 0
                    Layout.topMargin: 8
                    spacing: 8
                    T { text: tr.t("Del sistema"); font.pixelSize: 16; font.weight: Font.Bold; color: theme.muted }
                    Sym { text: window.showSystem ? "expand_less" : "expand_more"; color: theme.muted }
                    TapHandler { onTapped: window.showSystem = !window.showSystem }
                    HoverHandler { cursorShape: Qt.PointingHandCursor }
                }
                Flow {
                    visible: window.showSystem
                    Layout.fillWidth: true
                    spacing: 14
                    Repeater { model: window.showSystem ? window.system : []; AppTile { required property var modelData; app: modelData } }
                }
                // quitar Android
                RowLayout {
                    Layout.topMargin: 20
                    spacing: 12
                    Sym { text: "info"; color: theme.muted }
                    T { color: theme.muted; font.pixelSize: 13; text: tr.t("¿No lo usas? Puedes quitar Android y sus apps para liberar espacio.") }
                    Btn { small: true; style: "outline"; text: tr.t("Quitar Android"); onClicked: confirmRemove.visible = true }
                    Btn { id: confirmRemove; visible: false; small: true; style: "danger"; icon: "delete"; text: tr.t("Sí, quitarlo todo")
                          onClicked: { visible = false; andromeda.uninstallAndroid(); } }
                }
            }

            // ------------------------------------------------ Explorar
            ColumnLayout {
                visible: window.ready && window.tab === "explore"
                Layout.fillWidth: true
                spacing: 18

                // resultados de búsqueda
                ColumnLayout {
                    visible: (andromeda.results.query || "").length >= 2
                    Layout.fillWidth: true
                    spacing: 12
                    T { font.pixelSize: 20; font.weight: Font.Bold
                        text: andromeda.results.busy ? tr.t("Buscando…") : (andromeda.results.items || []).length ? tr.t("Resultados") : tr.t("No encontré nada. Prueba con otra palabra o búscala en Aurora Store.") }
                    GridLayout {
                        Layout.fillWidth: true
                        columns: Math.max(1, Math.floor(col.width / 420)); columnSpacing: 14; rowSpacing: 14
                        Repeater { model: andromeda.results.items || []; StoreCard { required property var modelData; item: modelData; Layout.fillWidth: true } }
                    }
                }

                // Aurora Store: el catálogo de Google Play, sin cuenta
                Rectangle {
                    id: aurora
                    visible: (andromeda.results.query || "").length < 2
                    Layout.fillWidth: true
                    implicitHeight: 190; radius: 30
                    color: theme.mint
                    readonly property var a: andromeda.featured.aurora
                    readonly property var job: (andromeda.jobs || {})[a.id]
                    readonly property bool has: (andromeda.apps || []).some(x => x.id === a.id)
                    RowLayout {
                        anchors.fill: parent; anchors.margins: 32; spacing: 26
                        AppIcon { source: aurora.a.icon; name: "Aurora"; size: 104 }
                        ColumnLayout {
                            Layout.fillWidth: true; spacing: 6
                            T { text: tr.t("¿Buscas una app de Google Play?"); color: theme.ink; font.pixelSize: 26; font.weight: Font.Black }
                            T { Layout.fillWidth: true; wrapMode: Text.Wrap; color: theme.alpha(theme.ink, 0.8); font.pixelSize: 15
                                text: tr.t("Con Aurora Store buscas e instalas apps y juegos de Google Play sin iniciar sesión. Algunas apps que exigen Google (bancos, ciertos juegos) pueden no abrir.") }
                        }
                        Rectangle {
                            implicitWidth: auroraTxt.implicitWidth + 48; implicitHeight: 52; radius: 26
                            color: auroraArea.containsMouse ? "#08110E" : theme.ink
                            T { id: auroraTxt; anchors.centerIn: parent; color: theme.mint; font.pixelSize: 15; font.weight: Font.Bold
                                text: aurora.job ? (aurora.job.phase === "install" ? tr.t("Instalando…") : Math.round(aurora.job.progress * 100) + " %")
                                    : aurora.has ? tr.t("Abrir Aurora Store") : tr.t("Instalar Aurora Store") }
                            MouseArea {
                                id: auroraArea; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor
                                onClicked: { if (aurora.job) return; aurora.has ? andromeda.launch(aurora.a.id) : andromeda.install(aurora.a.id, aurora.a.name); }
                            }
                        }
                    }
                }

                Repeater {
                    model: (andromeda.results.query || "").length < 2 ? [{ t: tr.t("Juegos"), k: "games" }, { t: tr.t("Apps"), k: "apps" }] : []
                    ColumnLayout {
                        required property var modelData
                        Layout.fillWidth: true
                        Layout.topMargin: 6
                        spacing: 12
                        T { text: modelData.t; font.pixelSize: 20; font.weight: Font.Bold }
                        GridLayout {
                            Layout.fillWidth: true
                            columns: Math.max(1, Math.floor(col.width / 420)); columnSpacing: 14; rowSpacing: 14
                            Repeater { model: andromeda.featured[modelData.k]; StoreCard { required property var modelData; item: modelData; Layout.fillWidth: true } }
                        }
                    }
                }
                T { Layout.topMargin: 4; color: theme.muted; font.pixelSize: 12
                    text: tr.t("Las apps de Explorar vienen de F-Droid: libres, gratis y sin publicidad.") }
            }
        }
    }

    // ------------------------------------------------ avisos
    Rectangle {
        id: toast
        property string msg: ""
        function show(m) { msg = m; opacity = 1; hideTimer.restart(); }
        anchors.horizontalCenter: parent.horizontalCenter
        anchors.bottom: parent.bottom
        anchors.bottomMargin: 28
        implicitWidth: Math.min(window.width - 80, toastTxt.implicitWidth + 48)
        implicitHeight: 52; radius: 26
        color: theme.highest
        opacity: 0
        visible: opacity > 0
        Behavior on opacity { NumberAnimation { duration: 220 } }
        T { id: toastTxt; anchors.centerIn: parent; width: Math.min(implicitWidth, window.width - 128); text: toast.msg; font.weight: Font.DemiBold }
        Timer { id: hideTimer; interval: 4200; onTriggered: toast.opacity = 0 }
    }
}
