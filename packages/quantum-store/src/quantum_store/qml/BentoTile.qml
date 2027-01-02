import QtQuick
import QtQuick.Layouts
import QtQuick.Shapes

// Mosaico de categoría: degradado, íconos que se abren al pasar el mouse,
// se inclina siguiendo el mouse y una luz lo sigue.
Item {
    id: tile
    property string title
    property string sub
    property string label: ""
    property color a: "#6A5CFF"
    property color b: "#B14DFF"
    property var icons: []
    property bool big: false
    property int order: 0
    signal clicked
    Layout.fillWidth: true
    Layout.fillHeight: true
    Layout.preferredWidth: 10
    Layout.preferredHeight: 10
    Layout.horizontalStretchFactor: big ? 3 : 2

    opacity: 0
    Component.onCompleted: entra.start()
    SequentialAnimation {
        id: entra
        PauseAnimation { duration: 120 + tile.order * 60 }
        ParallelAnimation {
            NumberAnimation { target: tile; property: "opacity"; to: 1; duration: 420; easing.type: Easing.OutCubic }
            NumberAnimation { target: sube; property: "y"; from: 30; to: 0; duration: 620; easing.type: Easing.OutQuint }
        }
    }

    Rectangle {
        id: cara
        anchors.fill: parent
        radius: 22
        transform: [
            Translate { id: sube },
            Rotation { origin.x: cara.width / 2; origin.y: cara.height / 2; axis { x: 0; y: 1; z: 0 }
                       angle: area.containsMouse ? (area.mouseX / cara.width - 0.5) * (tile.big ? 6 : 10) : 0
                       Behavior on angle { NumberAnimation { duration: 240; easing.type: Easing.OutCubic } } },
            Rotation { origin.x: cara.width / 2; origin.y: cara.height / 2; axis { x: 1; y: 0; z: 0 }
                       angle: area.containsMouse ? (0.5 - area.mouseY / cara.height) * (tile.big ? 6 : 10) : 0
                       Behavior on angle { NumberAnimation { duration: 240; easing.type: Easing.OutCubic } } }
        ]
        scale: area.pressed ? 0.97 : area.containsMouse ? 1.02 : 1
        Behavior on scale { NumberAnimation { duration: 300; easing.type: Easing.OutBack } }
        gradient: Gradient {
            orientation: Gradient.Horizontal
            GradientStop { position: 0; color: tile.a }
            GradientStop { position: 1; color: tile.b }
        }
        // luz que sigue al mouse
        Shape {
            anchors.fill: parent
            opacity: area.containsMouse ? 1 : 0
            Behavior on opacity { NumberAnimation { duration: 250 } }
            ShapePath {
                strokeColor: "transparent"
                fillGradient: RadialGradient {
                    centerX: area.mouseX; centerY: area.mouseY; focalX: centerX; focalY: centerY
                    centerRadius: Math.max(cara.width, cara.height) * 0.6
                    GradientStop { position: 0; color: Qt.rgba(1, 1, 1, 0.2) }
                    GradientStop { position: 1; color: "transparent" }
                }
                PathRectangle { x: 0; y: 0; width: cara.width; height: cara.height; radius: 22 }
            }
        }
        Rectangle { anchors.fill: parent; radius: 22; color: "transparent"; border.width: 1; border.color: Qt.rgba(1, 1, 1, 0.1) }

        T {
            visible: tile.label !== ""
            x: 20; y: 18
            text: tile.label
            color: Qt.rgba(1, 1, 1, 0.65); font.pixelSize: 11; font.weight: Font.Bold; font.letterSpacing: 2.2
        }
        // íconos: en abanico; al pasar el mouse se separan
        Item {
            id: abanico
            readonly property int tam: tile.big ? 84 : 40
            x: tile.big ? 26 : parent.width - width - 16
            y: tile.big ? 54 : 16
            width: tam + (tile.icons.length - 1) * tam * 0.72
            height: tam
            Repeater {
                model: tile.icons
                Image {
                    required property string modelData
                    required property int index
                    readonly property real centro: index - (tile.icons.length - 1) / 2
                    x: index * abanico.tam * 0.72 + (area.containsMouse ? centro * abanico.tam * 0.18 : 0)
                    y: area.containsMouse ? Math.abs(centro) * abanico.tam * 0.08 : (tile.big && index === 1 ? -abanico.tam * 0.12 : 0)
                    rotation: area.containsMouse ? centro * 9 : 0
                    width: abanico.tam; height: abanico.tam
                    source: "image://icon/" + modelData
                    sourceSize: Qt.size(abanico.tam * 2, abanico.tam * 2)
                    Behavior on x { NumberAnimation { duration: 420; easing.type: Easing.OutBack } }
                    Behavior on y { NumberAnimation { duration: 420; easing.type: Easing.OutBack } }
                    Behavior on rotation { NumberAnimation { duration: 420; easing.type: Easing.OutBack } }
                }
            }
        }
        ColumnLayout {
            anchors.left: parent.left; anchors.right: parent.right; anchors.bottom: parent.bottom
            anchors.margins: tile.big ? 24 : 18
            spacing: 3
            T { text: tile.title; color: "white"; font.pixelSize: tile.big ? 28 : 18; font.weight: Font.ExtraBold }
            T { Layout.fillWidth: true; text: tile.sub; color: Qt.rgba(1, 1, 1, 0.75); font.pixelSize: tile.big ? 14 : 12; wrapMode: Text.WordWrap; maximumLineCount: 2 }
            Rectangle {
                visible: tile.big
                Layout.topMargin: 14
                implicitWidth: verRow.implicitWidth + 36; implicitHeight: 42; radius: 21
                color: "white"
                Row { id: verRow; anchors.centerIn: parent; spacing: 6
                    T { text: tr.t("Ver colección"); color: "#111"; font.weight: Font.Bold; anchors.verticalCenter: parent.verticalCenter }
                    Sym { text: "arrow_forward"; size: 18; color: "#111"; anchors.verticalCenter: parent.verticalCenter
                          x: area.containsMouse ? 4 : 0 } }
            }
        }
    }
    MouseArea { id: area; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: tile.clicked() }
}
