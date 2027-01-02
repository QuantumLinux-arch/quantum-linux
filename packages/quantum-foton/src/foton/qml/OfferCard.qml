import QtQuick
import QtQuick.Layouts

// Tarjeta de oferta: descuento de Steam o juego gratis de Epic.
Item {
    id: card
    property var o: null
    property int order: 0
    width: 300
    height: 356

    readonly property bool isSteam: !!o && o.source === "steam"
    readonly property bool isUpcoming: !!o && o.kind === "upcoming"
    readonly property string badgeText: !o ? "" : isSteam ? ("-" + o.discount + "%")
        : isUpcoming ? "Pronto" : "Gratis"
    readonly property color badgeColor: isSteam ? "#E5484D" : isUpcoming ? "#6A5CFF" : "#22B573"
    readonly property string priceText: !o ? "" : isSteam ? (o.price || "Oferta") : "Gratis"
    readonly property string dateText: !o ? "" : isSteam ? "Oferta por tiempo limitado"
        : isUpcoming ? ("Gratis desde el " + o.start)
        : (o.end ? ("Gratis hasta el " + o.end) : "Gratis por tiempo limitado")

    opacity: 0
    transform: Translate { id: slide; y: 18 }
    Component.onCompleted: appear.start()
    SequentialAnimation {
        id: appear
        PauseAnimation { duration: Math.min(card.order, 14) * 35 }
        ParallelAnimation {
            NumberAnimation { target: card; property: "opacity"; to: 1; duration: 300; easing.type: Easing.OutCubic }
            NumberAnimation { target: slide; property: "y"; to: 0; duration: 380; easing.type: Easing.OutCubic }
        }
    }

    Rectangle {
        anchors.fill: cover
        anchors.margins: -4
        radius: 24
        opacity: area.containsMouse ? 1 : 0
        Behavior on opacity { NumberAnimation { duration: 200 } }
        gradient: Gradient {
            GradientStop { position: 0; color: theme.cyan }
            GradientStop { position: 0.5; color: theme.indigo }
            GradientStop { position: 1; color: theme.violet }
        }
        scale: cover.scale
    }

    Rectangle {
        id: cover
        width: parent.width
        height: 168
        radius: 20
        clip: true
        color: theme.card
        scale: area.pressed ? 0.97 : area.containsMouse ? 1.04 : 1
        Behavior on scale { NumberAnimation { duration: 220; easing.type: Easing.OutCubic } }

        // fondo por si la imagen no carga
        Rectangle {
            anchors.fill: parent
            gradient: Gradient {
                GradientStop { position: 0; color: card.isSteam ? "#1b2838" : "#25233a" }
                GradientStop { position: 1; color: card.isSteam ? "#2a475e" : theme.alpha(theme.indigo, 0.65) }
            }
            Sym {
                anchors.centerIn: parent
                text: card.isSteam ? "sports_esports" : "redeem"
                size: 54
                fill: 1
                color: Qt.rgba(1, 1, 1, 0.35)
            }
        }
        Image {
            anchors.fill: parent
            source: card.o ? window.img(card.o.image) : ""
            fillMode: Image.PreserveAspectCrop
            asynchronous: true
            sourceSize: Qt.size(640, 360)
            opacity: status === Image.Ready ? 1 : 0
            Behavior on opacity { NumberAnimation { duration: 300 } }
        }
        // origen
        Rectangle {
            anchors.left: parent.left
            anchors.top: parent.top
            anchors.margins: 10
            implicitWidth: srcTxt.implicitWidth + 18
            implicitHeight: 24
            radius: 12
            color: Qt.rgba(0, 0, 0, 0.62)
            T {
                id: srcTxt
                anchors.centerIn: parent
                text: card.isSteam ? "Steam" : "Epic"
                color: "white"
                font.pixelSize: 11
                font.weight: Font.Bold
            }
        }
        // descuento / gratis
        Rectangle {
            anchors.right: parent.right
            anchors.top: parent.top
            anchors.margins: 10
            implicitWidth: badgeTxt.implicitWidth + 20
            implicitHeight: 26
            radius: 13
            color: card.badgeColor
            T {
                id: badgeTxt
                anchors.centerIn: parent
                text: card.badgeText
                color: "white"
                font.pixelSize: 12
                font.weight: Font.Bold
            }
        }
        MouseArea {
            id: area
            anchors.fill: parent
            hoverEnabled: true
            cursorShape: Qt.PointingHandCursor
            onClicked: if (card.o) foton.openOffer(card.o.url)
        }
    }

    ColumnLayout {
        anchors.top: cover.bottom
        anchors.topMargin: 10
        width: parent.width
        spacing: 4

        T {
            Layout.fillWidth: true
            Layout.preferredHeight: 40
            text: card.o ? card.o.name : ""
            font.pixelSize: 15
            font.weight: Font.DemiBold
            wrapMode: Text.WordWrap
            maximumLineCount: 2
            elide: Text.ElideRight
            verticalAlignment: Text.AlignTop
        }

        RowLayout {
            Layout.fillWidth: true
            spacing: 8
            T {
                text: card.priceText
                color: card.isSteam ? theme.primary : "#4ADE80"
                font.pixelSize: 16
                font.weight: Font.Bold
            }
            T {
                visible: card.isSteam && !!card.o && !!card.o.original && card.o.original !== card.o.price
                text: (card.o && card.o.original) || ""
                color: theme.muted
                font.pixelSize: 12
                font.strikeout: true
            }
            Item { Layout.fillWidth: true }
        }

        T {
            Layout.fillWidth: true
            text: card.dateText
            color: theme.muted
            font.pixelSize: 12
            elide: Text.ElideRight
        }

        Btn {
            Layout.fillWidth: true
            Layout.topMargin: 4
            text: card.isSteam ? "Ver en Steam" : "Ver en Epic"
            icon: "open_in_new"
            style: "tonal"
            small: true
            onClicked: if (card.o) foton.openOffer(card.o.url)
        }
    }
}
