import QtQuick
import QtQuick.Shapes
import qs.components
import qs.services

// Coordenadas de diseño en unidades de 1/1080 de la altura.
Item {
    id: intro
    required property string greeting
    required property string headingFont
    signal filled()
    property real time: 0
    property real clickTime: -1
    readonly property real elapsed: clickTime < 0 ? -1 : time - clickTime
    function start() { if (clickTime < 0) clickTime = time; }
    function reset() { clickTime = -1; time = 0; }
    function progress(t, start, duration) { return Math.max(0, Math.min(1, (t-start)/duration)); }
    function out(p) { return 1 - Math.pow(1-p, 3); }
    function travel(t) {
        const p = progress(t, 0.18, 0.62);
        return p < 0.5 ? 4*p*p*p : 1-Math.pow(2-2*p, 3)/2;
    }
    function mix(a,b,k) { return a + (b-a)*k; }
    function pathX(v) { return mix(width-280,width/2,v)-120*Math.sin(v*Math.PI); }
    function pathY(v) { return mix(250,height/2,v)-140*Math.sin(v*Math.PI); }
    readonly property real v: travel(elapsed)
    readonly property real cx: pathX(v)
    readonly property real cy: pathY(v)
    readonly property real impulse: Math.sin(Math.PI * progress(elapsed,0,.22))
    readonly property real needles: 1-Math.pow(1-progress(elapsed,.8,.4),5)
    readonly property real body: Math.pow(progress(elapsed,1.18,.32),3)
    readonly property real stretch: progress(elapsed,.8,.7)
    readonly property real arrival: Math.max(0,elapsed-.8)
    property real hoverScale: hit.containsMouse && clickTime < 0 ? .12 : 0
    Behavior on hoverScale { NumberAnimation { duration: 180; easing.type: Easing.OutCubic } }
    readonly property real base: mix(76,96,v)*(1+hoverScale)*(1-.28*impulse)*(1+.1*Math.exp(-8*arrival)*Math.sin(24*arrival))
    readonly property real ap: progress(time,.15,.9)-1
    readonly property real r: mix(base*(1+.25*needles),Math.max(2600,width*1.2),body)*(1+2.7*ap*ap*ap+1.7*ap*ap)
    readonly property real angle: (time*.35-impulse*.9+out(progress(elapsed,.18,.8))*Math.PI*2.5+stretch*Math.PI/4)*180/Math.PI
    readonly property real blend: out(progress(stretch,0,.45))
    readonly property color tint: Qt.rgba(mix(1,169/255,blend),mix(1,204/255,blend),mix(1,247/255,blend),1)

    FrameAnimation {
        running: intro.visible
        onTriggered: {
            intro.time += frameTime;
            if (intro.elapsed >= 1.5) intro.filled();
        }
    }
    Rectangle { anchors.fill: parent; color: "black" }
    Item {
        anchors.fill: parent
        opacity: 1-Math.pow(intro.progress(intro.elapsed,0,.3),3)
        Item {
            x: 150; y: 331; width: parent.width-150; height: 198; clip: true
            Row {
                x: 20; spacing: -2
                Repeater {
                    model: Array.from(intro.greeting)
                    Item {
                        id: letter
                        required property int index
                        required property string modelData
                        readonly property real k: intro.out(intro.progress(intro.time,index*.035,.55))
                        width: glyph.advance.width; height: 198
                        Text {
                            id: glyph
                            anchors.verticalCenter: parent.verticalCenter
                            anchors.verticalCenterOffset: (1-letter.k)*118.8
                            text: letter.modelData
                            opacity: Math.min(1,letter.k*1.5)
                            color: "white"; font.family: intro.headingFont; font.pixelSize: 132; font.weight: Font.ExtraBold
                        }
                    }
                }
            }
        }
        Item {
            x: 176; y: 512; width: parent.width-176; height: 80; clip: true
            Text {
                readonly property real k: intro.out(intro.progress(intro.time,.8,.7))
                anchors.verticalCenter: parent.verticalCenter; anchors.verticalCenterOffset: 50*(1-k)
                opacity: k; text: I18n.t("Personalicemos tu Quantum.")
                color: "#9AA3B5"; font.family: "Inter"; font.weight: Font.Medium; font.pixelSize: 50
            }
        }
        Item {
            x: 178; y: 633
            opacity: intro.out(intro.progress(intro.time,1.8,.6))
            Rectangle { anchors.verticalCenter: parent.verticalCenter; width: 48*parent.opacity; height: 2; color: "#59ffffff" }
            Text {
                x: 68; anchors.verticalCenter: parent.verticalCenter
                text: I18n.t("TOCA LA ESTRELLA PARA EMPEZAR"); color: "#8cffffff"
                font.family: "Inter"; font.pixelSize: 17; font.letterSpacing: 4; font.weight: Font.DemiBold
            }
        }
    }
    QuantumStar {
        readonly property real k: Math.max(0,intro.time-1.8)%1.4/1.4
        x: intro.width-280-radius; y: 250-radius
        radius: intro.base*intro.mix(1.1,2.2,intro.out(k)); rotation: intro.angle
        visible: intro.time>1.8 && intro.clickTime<0
        fill: "transparent"; stroke: "white"; strokeWidth: 1.5
        opacity: .5*(1-k)*intro.progress(intro.time,1.8,1/3)
    }
    Repeater {
        model: 5
        Shape {
            id: trail
            required property int index
            readonly property real lag: intro.travel(intro.elapsed-(.04+index*.035)*1.6)
            readonly property real offset: (index-2)*7
            visible: intro.v>0 && intro.v<1 && lag>0
            ShapePath {
                strokeColor: Qt.rgba(1,1,1,.5-trail.index*.09); strokeWidth: 2.2-trail.index*.3
                capStyle: ShapePath.RoundCap; fillColor: "transparent"
                startX: intro.pathX(trail.lag)+trail.offset; startY: intro.pathY(trail.lag)+trail.offset
                PathLine { x: intro.cx+trail.offset*.3; y: intro.cy+trail.offset*.3 }
            }
        }
    }
    Repeater {
        model: [.8,.75,.88]
        QuantumStar {
            required property real modelData
            required property int index
            readonly property real k: intro.progress(intro.elapsed, modelData, index===0 ? .7 : .6)
            x: intro.width/2-radius; y: intro.height/2-radius
            visible: k>0 && k<1; radius: intro.mix(100,900,intro.out(k))
            rotation: intro.angle; opacity: .8*(1-k)
            fill: "transparent"; stroke: index===0 ? "white" : "#A9CCF7"; strokeWidth: intro.mix(3,.8,k)
        }
    }
    Item {
        x: intro.cx; y: intro.cy; rotation: intro.angle
        Repeater {
            model: 4
            Shape {
                id: needle
                required property int index
                readonly property real hw: intro.mix(9,3,intro.needles)
                readonly property real length: intro.needles*Math.max(1400,intro.width*.73)
                transformOrigin: Item.TopLeft
                rotation: index*90; visible: length>1 && intro.body<1
                ShapePath {
                    fillColor: intro.tint; strokeWidth: -1
                    startX: -needle.hw; startY: -intro.r*.55
                    PathQuad { controlX: -needle.hw*.4; controlY: -intro.r-needle.length*.5; x: 0; y: -intro.r-needle.length }
                    PathQuad { controlX: needle.hw*.4; controlY: -intro.r-needle.length*.5; x: needle.hw; y: -intro.r*.55 }
                    PathLine { x: -needle.hw; y: -intro.r*.55 }
                }
            }
        }
        QuantumStar { x: -radius; y: -radius; radius: Math.max(0,intro.r); fullness: intro.mix(.12,1,intro.body*intro.body); fill: intro.tint }
    }
    MouseArea {
        id: hit
        x: parent.width-366; y: 164; width: 172; height: 172
        enabled: intro.clickTime<0; hoverEnabled: true; cursorShape: Qt.PointingHandCursor
        onClicked: intro.start()
    }
}
