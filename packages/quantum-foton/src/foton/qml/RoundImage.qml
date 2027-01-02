import QtQuick
import QtQuick.Effects

// Imagen con esquinas redondeadas de verdad (clip no redondea las esquinas).
Item {
    id: ri
    property alias source: img.source
    property alias status: img.status
    property alias sourceSize: img.sourceSize
    property real radius: 16
    Image {
        id: img
        anchors.fill: parent
        fillMode: Image.PreserveAspectCrop
        asynchronous: true
        visible: false
    }
    Rectangle {
        id: mask
        anchors.fill: parent
        radius: ri.radius
        visible: false
        layer.enabled: true
    }
    MultiEffect {
        anchors.fill: parent
        source: img
        maskEnabled: true
        maskSource: mask
        maskThresholdMin: 0.5
        maskSpreadAtMin: 1
        visible: img.status === Image.Ready
    }
}
