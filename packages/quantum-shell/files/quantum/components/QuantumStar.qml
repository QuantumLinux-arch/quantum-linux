import QtQuick
import QtQuick.Shapes

Shape {
    id: star
    required property real radius
    property real fullness: 0.12
    property color fill: "white"
    property color stroke: "transparent"
    property real strokeWidth: -1

    width: 2 * radius
    height: width

    ShapePath {
        startX: star.radius
        startY: 0
        fillColor: star.fill
        strokeColor: star.stroke
        strokeWidth: star.strokeWidth
        PathQuad {
            controlX: star.radius * (1 + star.fullness)
            controlY: star.radius * (1 - star.fullness)
            x: star.width
            y: star.radius
        }
        PathQuad {
            controlX: star.radius * (1 + star.fullness)
            controlY: star.radius * (1 + star.fullness)
            x: star.radius
            y: star.height
        }
        PathQuad {
            controlX: star.radius * (1 - star.fullness)
            controlY: star.radius * (1 + star.fullness)
            x: 0
            y: star.radius
        }
        PathQuad {
            controlX: star.radius * (1 - star.fullness)
            controlY: star.radius * (1 - star.fullness)
            x: star.radius
            y: 0
        }
    }
}
