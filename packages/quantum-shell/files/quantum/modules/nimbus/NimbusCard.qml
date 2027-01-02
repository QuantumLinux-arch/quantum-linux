import QtQuick
import QtQuick.Layouts
import qs.services

// Tarjeta redondeada de Nimbus (el contenido va en `content`, con márgenes).
Rectangle {
    id: root
    default property alias content: body.data
    property int pad: 20
    Layout.fillWidth: true
    implicitHeight: body.implicitHeight + 2 * pad
    radius: 26
    color: Nimbus.card
    ColumnLayout { id: body; x: root.pad; y: root.pad; width: root.width - 2 * root.pad; spacing: 10 }
}
