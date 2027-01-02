import QtQuick
import QtQuick.Effects

// Animación al lanzar un juego: la portada al centro, un fotón (cometa de luz) la recorre
// y una barra de carga; se cierra sola (o con un clic) mientras el juego abre.
Item {
    id: la
    property var g: null
    property real t: 0                 // avance del fotón alrededor de la portada (0..1)
    anchors.fill: parent
    z: 60
    visible: opacity > 0
    opacity: 0

    function go(game) {
        if (!game) return;
        g = game;
        foton.play(game.key);
        tapa.scale = 0.6; tapa.opacity = 0; barra.width = 0;
        corre.restart();
    }

    SequentialAnimation {
        id: corre
        NumberAnimation { target: la; property: "opacity"; to: 1; duration: 320; easing.type: Easing.OutCubic }
        ParallelAnimation {
            NumberAnimation { target: tapa; property: "scale"; to: 1; duration: 900; easing.type: Easing.OutBack }
            NumberAnimation { target: tapa; property: "opacity"; to: 1; duration: 500 }
            NumberAnimation { target: barra; property: "width"; to: 260; duration: 2600; easing.type: Easing.OutQuint }
        }
        PauseAnimation { duration: 500 }
        NumberAnimation { target: la; property: "opacity"; to: 0; duration: 420; easing.type: Easing.InCubic }
    }
    NumberAnimation on t { running: la.visible; from: 0; to: 1; duration: 1700; loops: Animation.Infinite }

    // fondo: la portada muy desenfocada sobre negro
    Rectangle { anchors.fill: parent; color: "#050408" }
    Image {
        anchors.fill: parent
        source: la.g ? window.img(la.g.hero || la.g.cover) : ""
        fillMode: Image.PreserveAspectCrop
        sourceSize: Qt.size(640, 360)
        opacity: 0.4
        layer.enabled: true
        layer.effect: MultiEffect { blurEnabled: true; blur: 1; blurMax: 64; saturation: 0.3 }
    }
    Rectangle {
        anchors.fill: parent
        gradient: Gradient {
            GradientStop { position: 0; color: Qt.rgba(0.02, 0.016, 0.03, 0.4) }
            GradientStop { position: 1; color: Qt.rgba(0.02, 0.016, 0.03, 0.9) }
        }
    }
    MouseArea { anchors.fill: parent; hoverEnabled: true; onClicked: { corre.stop(); la.opacity = 0; } onWheel: w => w.accepted = true }

    Column {
        anchors.centerIn: parent
        anchors.verticalCenterOffset: -20
        spacing: 22
        Item {
            id: marco
            width: 250; height: 350
            anchors.horizontalCenter: parent.horizontalCenter
            // rastro: pista tenue alrededor
            Rectangle { anchors.fill: parent; radius: 30; color: "transparent"; border.width: 1.5; border.color: Qt.rgba(1, 1, 1, 0.07) }
            Item {
                id: tapa
                anchors.centerIn: parent
                width: 180; height: 270
                Rectangle {
                    anchors.fill: parent; radius: 18; color: theme.card
                    layer.enabled: true
                    layer.effect: MultiEffect { shadowEnabled: true; shadowColor: theme.indigo; shadowBlur: 1; shadowOpacity: 0.55; shadowVerticalOffset: 10 }
                }
                RoundImage { anchors.fill: parent; radius: 18; source: la.g ? window.img(la.g.cover) : ""; sourceSize: Qt.size(360, 540) }
            }
            // el fotón: una cabeza brillante y su estela recorriendo el borde redondeado
            Repeater {
                model: 14
                Rectangle {
                    id: luz
                    required property int index
                    readonly property real p: ((la.t - index * 0.011) % 1 + 1) % 1
                    readonly property point q: la.puntoEn(p, marco.width, marco.height, 30)
                    readonly property real k: 1 - index / 14
                    width: 3 + 9 * k * k; height: width; radius: width / 2
                    x: q.x - width / 2; y: q.y - height / 2
                    color: index === 0 ? "white" : Qt.hsla(0.55 + 0.25 * (index / 14), 1, 0.7, 1)
                    opacity: index === 0 ? 1 : 0.85 * k
                    layer.enabled: index === 0
                    layer.effect: MultiEffect { shadowEnabled: true; shadowColor: "white"; shadowBlur: 1; shadowOpacity: 1; shadowHorizontalOffset: 0; shadowVerticalOffset: 0 }
                }
            }
        }
        T {
            anchors.horizontalCenter: parent.horizontalCenter
            text: la.g ? tr.t("Iniciando ") + la.g.name : ""
            font.pixelSize: 26; font.weight: Font.ExtraBold; color: "white"
        }
        Row {
            anchors.horizontalCenter: parent.horizontalCenter
            spacing: 8
            Sym { text: foton.tools.gamemode ? "bolt" : "rocket_launch"; size: 17; color: Qt.rgba(1, 1, 1, 0.55); anchors.verticalCenter: parent.verticalCenter }
            T {
                text: la.g && la.g.source === "windows" ? tr.t("Preparando Proton para el juego")
                    : foton.tools.gamemode ? tr.t("Modo juego activado: sin avisos ni efectos") : tr.t("Preparando todo para jugar")
                font.pixelSize: 14; color: Qt.rgba(1, 1, 1, 0.55)
            }
        }
        Rectangle {
            anchors.horizontalCenter: parent.horizontalCenter
            width: 260; height: 4; radius: 2
            color: Qt.rgba(1, 1, 1, 0.1)
            Rectangle {
                id: barra
                height: parent.height; radius: 2; width: 0
                gradient: Gradient {
                    orientation: Gradient.Horizontal
                    GradientStop { position: 0; color: theme.cyan }
                    GradientStop { position: 0.5; color: theme.indigo }
                    GradientStop { position: 1; color: theme.violet }
                }
            }
        }
    }

    // punto en el borde de un rectángulo redondeado (w×h, radio r) según el avance p (0..1), en sentido horario
    function puntoEn(p, w, h, r) {
        const lh = w - 2 * r, lv = h - 2 * r, arc = Math.PI * r / 2;
        const tot = 2 * lh + 2 * lv + 4 * arc;
        let d = p * tot;
        const tramos = [
            [lh, s => Qt.point(r + s, 0)],
            [arc, s => { const a = -Math.PI / 2 + s / r; return Qt.point(w - r + r * Math.cos(a), r + r * Math.sin(a)); }],
            [lv, s => Qt.point(w, r + s)],
            [arc, s => { const a = s / r; return Qt.point(w - r + r * Math.cos(a), h - r + r * Math.sin(a)); }],
            [lh, s => Qt.point(w - r - s, h)],
            [arc, s => { const a = Math.PI / 2 + s / r; return Qt.point(r + r * Math.cos(a), h - r + r * Math.sin(a)); }],
            [lv, s => Qt.point(0, h - r - s)],
            [arc, s => { const a = Math.PI + s / r; return Qt.point(r + r * Math.cos(a), r + r * Math.sin(a)); }],
        ];
        for (const [len, f] of tramos) { if (d <= len) return f(d); d -= len; }
        return Qt.point(r, 0);
    }
}
