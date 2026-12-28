import QtQuick
import Quickshell.Widgets
import qs.services

// Foto de la persona en un círculo: ~/.face → la del sistema (AccountsService) → la de Quantum (Beako).
// Si ninguna carga, la inicial. Se actualiza al instante cuando se cambia en Personalizar → Perfil.
ClippingRectangle {
    id: root

    property int size: 42
    property color initialColor: Theme.fg
    property int sourceIndex: 0
    // true si la foto que se ve la eligió la persona (no es la predeterminada de Quantum)
    readonly property bool customPhoto: photo.status === Image.Ready && sourceIndex < Avatar.sources.length - 1

    implicitWidth: size
    implicitHeight: size
    radius: width / 2
    color: Theme.surfaceHigh

    function loadPhoto(): void {
        while (sourceIndex < Avatar.sources.length && !Avatar.sources[sourceIndex].toString())
            sourceIndex++;
        photo.source = Avatar.sources[sourceIndex] ?? "";
    }

    Connections {
        target: Avatar
        function onSourcesChanged(): void {
            root.sourceIndex = 0;
            root.loadPhoto();
        }
    }
    Component.onCompleted: loadPhoto()

    Image {
        id: photo
        anchors.fill: parent
        asynchronous: true
        cache: false
        fillMode: Image.PreserveAspectCrop
        sourceSize: Qt.size(Math.ceil(root.size * Screen.devicePixelRatio), Math.ceil(root.size * Screen.devicePixelRatio))
        onStatusChanged: if (status === Image.Error) Qt.callLater(next)

        function next(): void {
            if (status !== Image.Error) return;
            root.sourceIndex++;
            root.loadPhoto();
        }
    }
    Txt {
        anchors.centerIn: parent
        visible: root.sourceIndex >= Avatar.sources.length
        text: Avatar.user.charAt(0).toUpperCase()
        color: root.initialColor
        font.weight: Font.Bold
        font.pixelSize: Math.round(root.size * 0.5)
    }
}
