import QtQuick
import Quickshell
import Quickshell.Widgets
import qs.services

// Ícono de app con respaldo: si el tema no tiene el ícono, usa el genérico,
// y si tampoco existe, un ícono de Material Symbols (nunca el cuadro magenta).
Item {
    id: root

    property string name: ""
    property int size: 24

    // Un ícono que ya es un archivo (apps Android de Andrómeda, AppImages…) se carga directo: pasarlo por el
    // proveedor de íconos del tema hacía caer el shell al crear listas largas (QIcon::pixmap, reporte #37).
    readonly property string path: Icons.src(root.name, "application-x-executable")
    readonly property bool isFile: path.startsWith("file:")

    implicitWidth: size
    implicitHeight: size

    IconImage {
        id: img
        anchors.fill: parent
        implicitSize: root.size
        source: root.isFile ? "" : root.path
        visible: status === Image.Ready
        asynchronous: false
        backer.cache: true
    }
    Image {
        id: fileImg
        anchors.fill: parent
        visible: root.isFile && status === Image.Ready
        source: root.isFile ? root.path : ""
        sourceSize: Qt.size(root.size * 2, root.size * 2)
        fillMode: Image.PreserveAspectFit
        asynchronous: true
        cache: true
        smooth: true
    }
    Icon {
        anchors.centerIn: parent
        visible: !img.visible && !fileImg.visible
        text: "apps"
        size: root.size
        color: Theme.fgMuted
    }
}
