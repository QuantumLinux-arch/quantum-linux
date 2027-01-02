import QtQuick
import QtQuick.Effects
import QtQuick.Shapes

Item {
    id: face
    width: 160
    height: 160
    property string initials: ""
    property string photo: ""
    property color ink: "#16213A"
    property bool busy: false
    property real completion: 0
    readonly property bool needsDefault: photo === "" || selectedPhoto.status === Image.Error
    readonly property Item loadedPhoto: selectedPhoto.status === Image.Ready ? selectedPhoto
                                      : defaultPhoto.status === Image.Ready ? defaultPhoto : null
    readonly property size photoSize: Qt.size(Math.ceil(width * Screen.devicePixelRatio),
                                               Math.ceil(height * Screen.devicePixelRatio))

    Rectangle {
        anchors.fill: parent
        radius: width / 2
        visible: face.needsDefault && defaultPhoto.status === Image.Error
        antialiasing: true
        gradient: Gradient {
            GradientStop { position: 0; color: "#D7E7FB" }
            GradientStop { position: 1; color: "#8DB9F2" }
        }
        Text {
            anchors.centerIn: parent
            text: face.initials
            textFormat: Text.PlainText
            font.family: "Inter"
            font.weight: Font.ExtraBold
            font.pixelSize: 72
            color: face.ink
        }
    }

    Image {
        id: selectedPhoto
        anchors.fill: parent
        visible: false
        source: face.photo
        sourceSize: face.photoSize
        fillMode: Image.PreserveAspectCrop
        asynchronous: true
    }
    Image {
        id: defaultPhoto
        anchors.fill: parent
        visible: false
        source: face.needsDefault ? "file:///usr/share/quantum/avatars/default.png" : ""
        sourceSize: face.photoSize
        fillMode: Image.PreserveAspectCrop
        asynchronous: true
    }
    // recorte circular de la foto (MultiEffect con máscara; Canvas no dibujaba bien las imágenes cargadas)
    Rectangle {
        id: cropMask
        anchors.fill: parent
        radius: width / 2
        visible: false
        layer.enabled: true
        layer.smooth: true
    }
    MultiEffect {
        anchors.fill: parent
        visible: face.loadedPhoto !== null
        source: face.loadedPhoto
        maskEnabled: true
        maskSource: cropMask
        maskThresholdMin: 0.5
        maskSpreadAtMin: 1
    }
    Rectangle {
        anchors.centerIn: parent
        width: 186
        height: width
        radius: width / 2
        antialiasing: true
        color: "transparent"
        border.width: 2
        border.color: "#30FFFFFF"
    }
    Image {
        id: spinner
        anchors.centerIn: parent
        source: "aro-verificando.svg"
        visible: face.busy
        RotationAnimation on rotation {
            running: face.busy
            from: 0
            to: 360
            duration: 875
            loops: Animation.Infinite
        }
    }
    Shape {
        anchors.centerIn: parent
        width: 190
        height: 190
        visible: face.completion > 0
        ShapePath {
            fillColor: "transparent"
            strokeColor: "white"
            strokeWidth: 4
            capStyle: ShapePath.RoundCap
            PathAngleArc {
                centerX: 95
                centerY: 95
                radiusX: 92
                radiusY: 92
                startAngle: -90
                sweepAngle: 360 * face.completion
            }
        }
    }
}
