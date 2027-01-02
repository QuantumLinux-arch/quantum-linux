import QtQuick

// Ícono de una app de Android (archivo local o de internet). Si no hay, una inicial sobre menta.
Item {
    id: ic
    property string source: ""
    property string name: ""
    property int size: 64
    implicitWidth: size
    implicitHeight: size

    Rectangle {
        anchors.fill: parent
        radius: ic.size * 0.26
        visible: img.status !== Image.Ready
        color: theme.mint
        T { anchors.centerIn: parent; text: (ic.name || "?").charAt(0).toUpperCase(); color: theme.ink; font.pixelSize: ic.size * 0.44; font.weight: Font.Black }
    }
    Image {
        id: img
        anchors.fill: parent
        source: !ic.source ? "" : ic.source.indexOf("http") === 0 ? theme.web(ic.source) : "file://" + ic.source
        sourceSize: Qt.size(ic.size * 2, ic.size * 2)
        fillMode: Image.PreserveAspectFit
        smooth: true; mipmap: true
        asynchronous: true
    }
}
