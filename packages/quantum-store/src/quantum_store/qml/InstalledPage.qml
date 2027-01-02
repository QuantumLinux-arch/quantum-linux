import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

Flickable {
    id: pg
    contentHeight: col.implicitHeight + 40
    clip: true
    boundsBehavior: Flickable.StopAtBounds
    readonly property var installedApps: store?.installed ?? []
    ScrollBar.vertical: ScrollBar {}
    ColumnLayout {
        id: col
        x: 20; y: 10
        width: pg.width - 40
        spacing: 18
        T { text: tr.t("Tus apps"); font.pixelSize: 32; font.weight: Font.ExtraBold }
        T { text: tr.t("Lo que instalaste desde Flathub y la comunidad (AUR)."); color: theme.muted; font.pixelSize: 15 }
        AppGrid { apps: pg.installedApps }
        T {
            visible: pg.installedApps.length === 0
            text: tr.t("Todavía no instalaste nada. Explora el Inicio.")
            color: theme.muted; font.pixelSize: 16
        }
    }
}
