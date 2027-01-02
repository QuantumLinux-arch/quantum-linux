import QtQuick
import QtQuick.Layouts
import QtQuick.Effects

// Botón «Jugar» con el degradado de Quantum.
Rectangle {
    id: pb
    property bool big: false
    property string hint: ""          // tecla, p. ej. «Enter»
    signal clicked
    implicitWidth: pbRow.implicitWidth + (big ? 56 : 30); implicitHeight: big ? 56 : 40; radius: height / 2
    gradient: Gradient {
        orientation: Gradient.Horizontal
        GradientStop { position: 0; color: theme.cyan }
        GradientStop { position: 0.5; color: theme.indigo }
        GradientStop { position: 1; color: theme.violet }
    }
    scale: pbArea.pressed ? 0.95 : pbArea.containsMouse ? 1.04 : 1
    Behavior on scale { NumberAnimation { duration: 140; easing.type: Easing.OutBack } }
    // resplandor de color que crece al pasar el mouse
    layer.enabled: big
    layer.effect: MultiEffect {
        shadowEnabled: true; shadowColor: theme.indigo; shadowBlur: 1
        shadowOpacity: pbArea.containsMouse ? 0.95 : 0.55; shadowVerticalOffset: 8
        Behavior on shadowOpacity { NumberAnimation { duration: 250 } }
    }
    RowLayout {
        id: pbRow
        anchors.centerIn: parent; spacing: 8
        Sym { text: "play_arrow"; size: pb.big ? 30 : 22; fill: 1; color: "white" }
        T { text: tr.t("Jugar"); color: "white"; font.pixelSize: pb.big ? 19 : 14; font.weight: Font.Bold }
        Rectangle {
            visible: pb.hint !== ""
            Layout.leftMargin: 4
            implicitWidth: hintTxt.implicitWidth + 12; implicitHeight: 20; radius: 6
            color: Qt.rgba(1, 1, 1, 0.22)
            T { id: hintTxt; anchors.centerIn: parent; text: pb.hint; color: "white"; font.pixelSize: 11; font.weight: Font.DemiBold }
        }
    }
    MouseArea { id: pbArea; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: pb.clicked() }
}
