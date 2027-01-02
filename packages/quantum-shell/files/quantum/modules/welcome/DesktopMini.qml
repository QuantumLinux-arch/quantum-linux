import QtQuick

Item {
    id: mini
    required property string kind
    required property string wallDir
    readonly property var backgrounds: ({windows:"orbita", quantum:"pulsar", macos:"aurora", minimal:"nucleo", serpantium:"serpantium", caelestial:"orbita", nimbus:"pulsar", aurora:"aurora"})
    property url wallpaper: "file://"+wallDir+"/thumbs/"+backgrounds[kind]+".jpg"
    readonly property bool windows: kind==="windows"
    readonly property bool minimal: kind==="minimal"
    readonly property bool pills: kind==="serpantium" || kind==="nimbus"
    clip: true
    Image { anchors.fill: parent; asynchronous: true; sourceSize: Qt.size(640,400); source: mini.wallpaper; fillMode: Image.PreserveAspectCrop }
    Rectangle { anchors.fill: parent; color: "#260a0e1e" }
    Rectangle {
        visible: !mini.windows && mini.kind!=="quantum"
        x: mini.minimal ? (parent.width-width)/2 : mini.pills ? 8 : 0
        width: mini.minimal ? 60 : mini.pills ? parent.width*.42 : parent.width
        y: mini.pills || mini.minimal ? 8 : 0; height: mini.minimal ? 6 : 14
        radius: mini.pills || mini.minimal ? 7 : 0; color: mini.pills ? "#d5121420" : "#85ffffff"
    }
    Rectangle {
        visible: mini.pills; anchors.right: parent.right; anchors.rightMargin: 8; y: 8
        width: parent.width*.29; height: 14; radius: 7; color: mini.kind==="serpantium" ? "#F4A7C9" : "#d5121420"
    }
    Rectangle {
        visible: !mini.minimal && !mini.pills
        anchors.bottom: parent.bottom; anchors.bottomMargin: mini.windows ? 0 : 8
        anchors.horizontalCenter: parent.horizontalCenter
        width: mini.windows ? parent.width : parent.width*.56; height: 22; radius: mini.windows ? 0 : 11
        color: mini.kind==="macos" || mini.kind==="aurora" ? "#85ffffff" : "#d5121420"
        Row {
            x: mini.windows ? 10 : (parent.width-width)/2; anchors.verticalCenter: parent.verticalCenter; spacing: 8
            Repeater { model: 5; Rectangle { required property int index; width: 12; height: 12; radius: 3; color: mini.windows && index===0 ? "#7fb6ff" : "#adffffff" } }
        }
    }
}
