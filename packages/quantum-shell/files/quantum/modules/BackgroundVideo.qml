import QtQuick
import QtMultimedia

// Cargado bajo demanda desde Background.qml solo cuando el fondo es un video,
// para no mapear QtMultimedia/FFmpeg en sesiones con fondo estático.
Video {
    id: vid

    property string sourceUrl: ""
    property bool hold: false
    readonly property bool ready: playbackState === MediaPlayer.PlayingState
    signal failed()

    anchors.fill: parent
    source: sourceUrl
    fillMode: VideoOutput.PreserveAspectCrop
    loops: MediaPlayer.Infinite
    muted: true
    autoPlay: false
    onHoldChanged: hold ? pause() : play()
    // arranca explícitamente al crearse (y se pausa enseguida si no se ve: así queda el primer cuadro listo)
    Component.onCompleted: { play(); if (hold) Qt.callLater(pause); }
    onErrorOccurred: failed()
}
