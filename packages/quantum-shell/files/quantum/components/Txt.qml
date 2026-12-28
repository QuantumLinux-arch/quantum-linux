import QtQuick
import qs.services

Text {
    // Texto plano: los nombres remotos (SSID, Bluetooth, MPRIS, notificaciones)
    // no deben interpretarse como HTML enriquecido (evita <img> y suplantacion).
    textFormat: Text.PlainText
    font.family: Theme.font
    font.pixelSize: Theme.textNormal
    color: Theme.fg
    elide: Text.ElideRight
    verticalAlignment: Text.AlignVCenter
}
