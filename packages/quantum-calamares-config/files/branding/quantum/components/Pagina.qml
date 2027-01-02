// SPDX-License-Identifier: GPL-3.0-or-later
import QtQuick
import QtQuick.Controls
import "Theme.js" as Theme

Rectangle {
    id: page
    anchors.fill: parent
    color: "white"

    default property alias body: column.data
    property alias header: heading
    property alias viewport: scroll
    property int step
    property string title
    property string subtitle
    property int headerReserve: 0
    property Component footer
    property bool activatedInCalamares: false
    readonly property real inset: Theme.inset(width)
    readonly property real topInset: Math.min(76, Math.max(24, height * 0.072))
    readonly property real typeScale: Math.min(1, Math.max(0.62, Math.min(width / 1140, height / 760)))
    property real clock: 0

    function onActivate() { entry.restart(); }
    function onLeave() { entry.stop(); }

    Component.onCompleted: if (visible) entry.start()
    onVisibleChanged: {
        if (visible) entry.restart();
        else entry.stop();
    }

    NumberAnimation {
        id: entry
        target: page
        property: "clock"
        from: 0
        to: 2300
        duration: 2300
    }

    ScrollView {
        id: scroll
        anchors.top: parent.top
        anchors.left: parent.left
        anchors.right: parent.right
        anchors.bottom: foot.top
        clip: true
        contentWidth: availableWidth
        ScrollBar.horizontal.policy: ScrollBar.AlwaysOff

        Column {
            id: column
            x: page.inset
            y: page.topInset
            width: scroll.availableWidth - 2 * page.inset
            spacing: 24
            bottomPadding: 32

            Entrada {
                width: column.width
                clock: page.clock
                Cabecera {
                    id: heading
                    width: Math.max(100, parent.width - page.headerReserve)
                    step: "PASO " + page.step + " DE 8"
                    title: page.title
                    subtitle: page.subtitle
                    scaleFactor: page.typeScale
                }
            }
        }
        contentHeight: column.y + column.height
    }

    Loader {
        id: foot
        anchors.left: parent.left
        anchors.right: parent.right
        anchors.bottom: parent.bottom
        height: item ? item.implicitHeight : 0
        sourceComponent: page.footer
    }

}
