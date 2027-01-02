import QtQuick

// Bloque de esqueleto para estados de carga: una tarjeta con un brillo que recorre
// su superficie. Se usa mientras llegan los datos de la tienda.
Rectangle {
    id: sk
    property real sheen: 0
    radius: theme.radius
    color: theme.high
    clip: true
    opacity: 0.85

    Rectangle {
        width: parent.width * 0.45
        height: parent.height * 1.8
        y: -parent.height * 0.4
        x: -width + (parent.width + width) * sk.sheen
        rotation: 18
        gradient: Gradient {
            orientation: Gradient.Horizontal
            GradientStop { position: 0.0; color: theme.alpha(theme.fg, 0.0) }
            GradientStop { position: 0.5; color: theme.alpha(theme.fg, 0.07) }
            GradientStop { position: 1.0; color: theme.alpha(theme.fg, 0.0) }
        }
    }

    NumberAnimation on sheen {
        from: 0
        to: 1
        duration: 1400
        loops: Animation.Infinite
        running: sk.visible
    }
}
