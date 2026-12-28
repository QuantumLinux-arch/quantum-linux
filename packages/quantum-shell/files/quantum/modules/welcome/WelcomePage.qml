import QtQuick
import QtQuick.Controls as Controls
import Quickshell
import qs.components
import qs.services

Item {
    id: page
    required property var controller
    required property int section
    readonly property var info: controller.steps[section]
    readonly property real pad: Math.min(90,width*.065)
    readonly property string headingFont: controller.headingFont
    component Label: Text {
        font.family: "Inter"; font.pixelSize: 19; color: "#5D6B85"
        wrapMode: Text.WordWrap
    }
    component Heading: Label {
        font.family: page.headingFont; font.pixelSize: 32; font.weight: Font.ExtraBold; color: "#16213A"
    }
    Label { x: page.pad; y: 140-height/2; text: I18n.t("PASO %1 DE 6").arg(page.section+1); color: "#3A6DB5"; font.bold: true; font.pixelSize: 15; font.letterSpacing: 2 }
    Heading { x: page.pad; y: 200-height/2; width: parent.width-2*x; font.pixelSize: 56; minimumPixelSize: 30; fontSizeMode: Text.HorizontalFit; maximumLineCount: 1; font.letterSpacing: -.5; text: page.info[2] }
    Label { x: page.pad; y: 256-height/2; width: parent.width-2*x; font.pixelSize: 22; text: page.info[3] }

    Flickable {
        id: viewport
        x: page.pad-8; y: 288; width: page.width-2*x; height: 640
        contentWidth: width; contentHeight: body.height+28
        boundsBehavior: Flickable.StopAtBounds; clip: true
        Controls.ScrollBar.vertical: Controls.ScrollBar { policy: Controls.ScrollBar.AsNeeded }
        Loader {
            id: body
            x: 8; y: 12; width: viewport.width-16
            sourceComponent: page.section===2 ? colors : page.section===4 ? sounds : cards
        }
    }

    Component {
        id: cards
        Grid {
            id: grid
            readonly property var choices: page.section===0 ? Profiles.list : page.section===1 ? page.controller.options : page.section===3 ? page.controller.shells : Icons.packs
            columns: Math.max(1,Math.min(choices.length,page.section===5 ? 3 : choices.length,Math.floor((width+24)/300)))
            spacing: 24
            Repeater {
                model: grid.choices
                WelcomeCard {
                    id: card
                    required property var modelData
                    readonly property var dataItem: modelData
                    readonly property bool profile: page.section===0
                    readonly property bool icons: page.section===5
                    width: (grid.width-(grid.columns-1)*24)/grid.columns
                    height: profile ? 420 : icons ? 245 : page.section===3 ? 500 : 440
                    selected: dataItem.id===(profile ? page.controller.profile : icons ? page.controller.pickedIcons : page.section===1 ? page.controller.chosen : Settings.ui.shell)
                    onClicked: {
                        if (profile) page.controller.pickProfile(dataItem.id);
                        else if (icons) page.controller.pickedIcons = dataItem.id;
                        else if (page.section===1) page.controller.pick(dataItem.id);
                        else Serp.choose(dataItem.id,page.controller.lookTouched,true);
                    }
                    Rectangle {
                        visible: card.profile; x: 26; y: 46; width: 88; height: 88; radius: 44; color: "#A9CCF7"
                        Icon { anchors.centerIn: parent; text: card.dataItem.icon || ""; size: 46; color: "#16213A" }
                    }
                    Rectangle {
                        visible: card.profile; x: 40; y: 160; width: badge.width+28; height: 30; radius: 15
                        color: card.dataItem.id==="full" ? "#3A6DB5" : "#243a6db5"
                        Label { id: badge; anchors.centerIn: parent; text: (card.dataItem.tag || "").toUpperCase(); color: card.dataItem.id==="full" ? "white" : "#3A6DB5"; font.bold: true; font.pixelSize: 13; font.letterSpacing: 1 }
                    }
                    Loader {
                        id: preview
                        active: !card.profile && !card.icons
                        x: 20; y: 20; width: parent.width-40; height: Math.min(220,width*.62)
                        sourceComponent: DesktopMini {
                            kind: card.dataItem.id; wallDir: page.controller.wallDir
                        }
                    }
                    Image {
                        visible: card.icons; x: 22; y: 18; width: parent.width-44; height: 106
                        source: visible ? Icons.preview(card.dataItem.id) : ""; fillMode: Image.PreserveAspectFit; asynchronous: true
                    }
                    Column {
                        x: card.profile ? 40 : 28; y: card.profile ? 208 : card.icons ? 126 : preview.y+preview.height+24
                        width: parent.width-2*x; spacing: 8
                        Heading { width: parent.width; text: card.dataItem.name; font.pixelSize: card.profile ? 34 : card.icons ? 28 : 32 }
                        Label {
                            visible: !card.profile && text!==""; width: parent.width
                            text: card.icons ? (Icons.installed[card.dataItem.id] ? I18n.t("Instalado") : I18n.t("Se descarga · %1").arg(card.dataItem.size)) : card.dataItem.tag || ""
                            color: "#3A6DB5"; font.weight: Font.DemiBold; font.pixelSize: 17
                        }
                        Label { width: parent.width; text: card.dataItem.desc; font.pixelSize: card.profile ? 19 : 17 }
                        // Serpantium, Nimbus y Aurora: su barra es propia; si en el paso 2 se eligió Windows o macOS, se avisa
                        Rectangle {
                            visible: page.section===3 && card.dataItem.ownBar===true
                            readonly property bool clash: page.controller.lookNeedsCaelestial
                            width: parent.width; height: ownBarText.implicitHeight+16; radius: 12
                            color: clash ? "#FFF3DC" : "#EAF2FD"
                            Label {
                                id: ownBarText
                                x: 12; y: 8; width: parent.width-24; font.pixelSize: 15
                                color: parent.clash ? "#8A5A00" : "#3A6DB5"
                                text: parent.clash ? I18n.t("Trae su propia barra: aquí no se usa el estilo «%1».").arg(page.controller.chosenName)
                                                   : I18n.t("Con su propia barra y su propio dock.")
                            }
                        }
                        Label { visible: card.profile; width: parent.width; text: (card.dataItem.items || []).join(" · "); font.pixelSize: 16 }
                    }
                }
            }
        }
    }
    function wallpaperUrl(path) {
        if (path==="quantum:live") return Quickshell.shellDir+"/assets/quantum-mark.svg";
        return "file://"+path.replace(/\/([^/]+)\.[^.]+$/, "/thumbs/$1.jpg");
    }
    Component {
        id: colors
        Item {
            id: colorPage
            implicitHeight: Math.max(walls.y+walls.height,look.y+look.height)+12
            Row {
                y: 20; spacing: 20
                Repeater {
                    model: [[I18n.t("Oscuro"),"dark","dark_mode"],[I18n.t("Claro"),"light","light_mode"]]
                    WelcomeButton {
                        required property var modelData
                        width: 210; height: 80; label: modelData[0]; symbol: modelData[2]; primary: Settings.appearance.mode===modelData[1]
                        onClicked: { page.controller.lookTouched = true; Settings.set("appearance","mode",modelData[1]); }
                    }
                }
            }
            Grid {
                id: walls
                y: 150; width: colorPage.width*.64; columns: 4; spacing: 18     // 7 fondos en 2 filas: con 3 columnas la 3.ª fila quedaba cortada
                Repeater {
                    model: page.controller.walls
                    WelcomeCard {
                        id: wall
                        required property string modelData
                        width: (walls.width-(walls.columns-1)*walls.spacing)/walls.columns; height: width*.607; rounding: 16
                        selected: Settings.appearance.wallpaper===modelData
                        onClicked: { page.controller.lookTouched = true; Settings.set("appearance","wallpaper",modelData); }
                        Image {
                            anchors.fill: parent; anchors.margins: 4; sourceSize: Qt.size(540,320); fillMode: wall.modelData==="quantum:live" ? Image.PreserveAspectFit : Image.PreserveAspectCrop
                            source: page.wallpaperUrl(wall.modelData); asynchronous: true
                        }
                        Rectangle {
                            visible: Settings.isAnimated(wall.modelData) || wall.modelData==="quantum:live"
                            x: 10; anchors.bottom: parent.bottom; anchors.bottomMargin: 10; width: caption.width+16; height: 26; radius: 13; color: "#9916213a"
                            Label { id: caption; anchors.centerIn: parent; text: wall.modelData==="quantum:live" ? I18n.t("Fondo vivo") : I18n.t("Animado"); color: "white"; font.pixelSize: 14 }
                        }
                    }
                }
            }
            Column {
                id: look
                x: walls.width+36; y: 150; width: colorPage.width-x; spacing: 16
                DesktopMini { width: parent.width; height: width*.62; kind: page.controller.chosen; wallDir: page.controller.wallDir; wallpaper: page.wallpaperUrl(Settings.appearance.wallpaper) }
                Label { text: I18n.t("Vista previa"); font.weight: Font.DemiBold }
                Rectangle {
                    width: parent.width; height: 74; radius: 20; color: "#EEF5FE"
                    Label { x: 18; anchors.verticalCenter: parent.verticalCenter; width: parent.width-104; text: I18n.t("Colores de tu fondo"); font.bold: true; color: "#16213A" }
                    Rectangle {
                        anchors.right: parent.right; anchors.rightMargin: 18; anchors.verticalCenter: parent.verticalCenter
                        width: 62; height: 32; radius: 16; color: Settings.appearance.dynamicColors ? "#3A6DB5" : "#8994a6"
                        Rectangle { x: Settings.appearance.dynamicColors ? 34 : 4; y: 4; width: 24; height: 24; radius: 12; color: "white" }
                    }
                    MouseArea { anchors.fill: parent; cursorShape: Qt.PointingHandCursor; onClicked: { page.controller.lookTouched = true; Settings.set("appearance","dynamicColors",!Settings.appearance.dynamicColors); } }
                }
                Flow {
                    width: parent.width; spacing: 10
                    Repeater {
                        model: page.controller.accents
                        Rectangle {
                            id: swatch
                            required property string modelData
                            width: 36; height: 36; radius: 18; color: modelData
                            Icon { visible: !Settings.appearance.dynamicColors && Settings.appearance.accent.toLowerCase()===swatch.modelData.toLowerCase(); anchors.centerIn: parent; text: "check"; color: "white" }
                            MouseArea { anchors.fill: parent; cursorShape: Qt.PointingHandCursor; onClicked: { page.controller.lookTouched = true; Settings.setMany({ appearance: { dynamicColors: false, accent: swatch.modelData } }); } }
                        }
                    }
                }
            }
        }
    }
    Component {
        id: sounds
        Column {
            id: soundList
            spacing: 20
            Repeater {
                model: Sounds.packs
                WelcomeCard {
                    id: sound
                    required property var modelData
                    readonly property bool playing: Sounds.previewing===modelData.id
                    width: soundList.width; height: 108
                    selected: Settings.sounds.enabled && Settings.sounds.pack===modelData.id
                    onClicked: { Settings.setMany({sounds: {enabled: true, pack: modelData.id}}); if (!playing) Sounds.preview(modelData.id); }
                    Rectangle {
                        x: 38; y: 22; width: 64; height: 64; radius: 32; color: sound.playing ? "#3A6DB5" : "#A9CCF7"
                        Icon { anchors.centerIn: parent; text: sound.playing ? "pause" : "play_arrow"; size: 36; color: sound.playing ? "white" : "#16213A" }
                        MouseArea { anchors.fill: parent; cursorShape: Qt.PointingHandCursor; onClicked: Sounds.preview(sound.modelData.id) }
                    }
                    Heading { x: 130; y: 42-height/2; text: sound.modelData.name; font.pixelSize: 28 }
                    Label { x: 130; y: 76-height/2; width: parent.width*.56-130; text: sound.modelData.desc; font.pixelSize: 18 }
                    Item {
                        id: wave
                        x: parent.width*.61; width: parent.width*.33; height: parent.height
                        property real time: 0
                        Timer { interval: 70; running: sound.playing && wave.visible; repeat: true; onTriggered: wave.time += .07 }
                        Repeater {
                            model: 46
                            Rectangle {
                                required property int index
                                x: index*wave.width/46; anchors.verticalCenter: parent.verticalCenter
                                width: wave.width/46*.55; height: sound.playing ? 8+34*Math.abs(Math.sin(wave.time*9+index*.7)*Math.sin(index*.45)) : 6+10*Math.abs(Math.sin(index*.9))
                                radius: width/2; color: sound.playing ? "#3A6DB5" : "#403a6db5"
                            }
                        }
                    }
                }
            }
            WelcomeButton {
                label: Settings.sounds.enabled ? I18n.t("Prefiero sin sonidos") : I18n.t("Sin sonidos (puedes activarlos en Personalizar)")
                primary: !Settings.sounds.enabled; symbol: "volume_off"
                onClicked: { Sounds.stopPreview(); Settings.set("sounds","enabled",!Settings.sounds.enabled); }
            }
        }
    }
}
