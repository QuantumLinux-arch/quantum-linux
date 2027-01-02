/* Instalador de Quantum Linux: paso «Tus apps».
   Tarjetas para elegir navegador, oficina, emuladores y juegos/chat (todo de Flathub)
   y si se instalan ahora (durante la instalación) o al primer inicio.
   Lo elegido se guarda en Global Storage: quantumApps (ids separados por espacio),
   quantumAppNames (nombres separados por «;») y quantumAppsWhen (now | later).
   Juegos gratis (sección aparte): siempre se instalan después, al primer inicio:
   quantumGames (Flathub: ids;nombres) y quantumSteamGames (id del catálogo de Fotón;nombre).
   Lo lee el job quantumapps.
   SPDX-License-Identifier: GPL-3.0-or-later
*/
import io.calamares.core 1.0

import QtQuick
import "components"
import "components/Theme.js" as Theme
import "i18n.js" as T

Pagina {
    id: page
    step: 6
    title: "¿Qué apps quieres?"
    subtitle: "Se instalan junto con Quantum. Las cambias cuando quieras."
    property int category: 0
    readonly property bool showingGames: category === sections.length
    readonly property int selectedCount: picked.length + pickedGames.length
    readonly property int columns: header.parent.width >= 760 ? 3 : header.parent.width >= 460 ? 2 : 1

    // ----------------------------------------------------------- catálogo
    // single: solo se puede elegir una (o ninguna) en la sección
    readonly property var sections: [
        { t: T.t("Navegador"), h: T.t("Firefox ya viene incluido. Agrega otro si lo prefieres."), single: false, apps: [
            { id: "org.mozilla.firefox", n: T.t("Firefox"), d: T.t("Ya incluido"), fixed: true },
            { id: "com.google.Chrome", n: T.t("Google Chrome"), d: T.t("El de Google") },
            { id: "com.brave.Browser", n: T.t("Brave"), d: T.t("Bloquea anuncios") },
            { id: "com.opera.Opera", n: T.t("Opera"), d: T.t("Con VPN gratis") },
            { id: "com.vivaldi.Vivaldi", n: T.t("Vivaldi"), d: T.t("Muy personalizable") },
            { id: "app.zen_browser.zen", n: T.t("Zen"), d: T.t("Moderno y minimal") },
            { id: "org.chromium.Chromium", n: T.t("Chromium"), d: T.t("Chrome sin Google") },
            { id: "io.gitlab.librewolf-community", n: T.t("LibreWolf"), d: T.t("Máxima privacidad") } ] },
        { t: T.t("Oficina"), h: T.t("Para documentos, hojas de cálculo y presentaciones (abren archivos de Office)."), single: true, apps: [
            { id: "org.libreoffice.LibreOffice", n: T.t("LibreOffice"), d: T.t("La suite libre más completa") },
            { id: "org.onlyoffice.desktopeditors", n: T.t("OnlyOffice"), d: T.t("Se ve como Microsoft Office") } ] },
        { t: T.t("Shade, la IA de Quantum"), h: T.t("Se descarga al primer inicio. Después funciona sin internet con Super + H. Puedes elegir los dos: Oxygen para lo rápido y Titanium para lo que necesita más detalle."), single: false, apps: [
            { id: "ai:shade-oxygen", ic: "quantum-assistant", n: T.t("Oxygen · rápido"), d: T.t("1,3 GB · 4 GB de RAM"), ai: "shade-oxygen" },
            { id: "ai:shade-titanium", ic: "quantum-assistant", n: T.t("Titanium · conoce tu PC"), d: T.t("2,7 GB · 8 GB de RAM"), ai: "shade-titanium" } ] },
        { t: T.t("Emuladores"), h: T.t("Juega tus juegos de consola. Los juegos (ROMs) y BIOS no vienen incluidos."), single: false, apps: [
            { id: "org.DolphinEmu.dolphin-emu", n: T.t("Dolphin"), d: T.t("Wii y GameCube") },
            { id: "io.github.ryubing.Ryujinx", n: T.t("Ryujinx"), d: T.t("Nintendo Switch") },
            { id: "info.cemu.Cemu", n: T.t("Cemu"), d: T.t("Wii U") },
            { id: "org.azahar_emu.Azahar", n: T.t("Azahar"), d: T.t("Nintendo 3DS") },
            { id: "net.kuribo64.melonDS", n: "melonDS", d: T.t("Nintendo DS") },
            { id: "io.mgba.mGBA", n: "mGBA", d: T.t("Game Boy Advance") },
            { id: "net.pcsx2.PCSX2", n: "PCSX2", d: T.t("PlayStation 2") },
            { id: "net.rpcs3.RPCS3", n: "RPCS3", d: T.t("PlayStation 3") },
            { id: "org.duckstation.DuckStation", n: T.t("DuckStation"), d: T.t("PlayStation 1") },
            { id: "org.ppsspp.PPSSPP", n: "PPSSPP", d: "PSP" },
            { id: "app.xemu.xemu", n: "xemu", d: T.t("Xbox clásica") },
            { id: "org.libretro.RetroArch", n: T.t("RetroArch"), d: T.t("Todas las retro") } ] },
        { t: T.t("Juegos y chat"), h: T.t("Steam ya viene incluido. Suma tiendas, chat y más."), single: false, apps: [
            { id: "com.heroicgameslauncher.hgl", n: T.t("Heroic"), d: T.t("Epic, GOG y Amazon") },
            { id: "net.lutris.Lutris", n: T.t("Lutris"), d: T.t("Battle.net, EA y más") },
            { id: "net.davidotek.pupgui2", n: T.t("ProtonUp-Qt"), d: T.t("Más versiones de Proton") },
            { id: "com.discordapp.Discord", n: T.t("Discord"), d: T.t("Chat con tus amigos") },
            { id: "org.telegram.desktop", n: T.t("Telegram"), d: T.t("Mensajería") },
            { id: "com.spotify.Client", n: T.t("Spotify"), d: T.t("Música") },
            { id: "com.obsproject.Studio", n: T.t("OBS Studio"), d: T.t("Graba y transmite") },
            { id: "org.videolan.VLC", n: "VLC", d: T.t("Reproduce cualquier video") } ] }
    ]

    // Juegos gratis y legales del catálogo de Fotón (mismos ids). Se instalan al primer
    // inicio para no alargar la instalación: los de Flathub solos, los de Steam desde Fotón.
    readonly property var games: [
        { id: "roblox", ref: "org.vinegarhq.Sober", n: T.t("Roblox"), k: "flathub" },
        { id: "minecraft", ref: "org.prismlauncher.PrismLauncher", n: T.t("Minecraft (Java)"), k: "flathub" },
        { id: "cs2", ref: "730", n: T.t("Counter-Strike 2"), k: "steam" },
        { id: "marvel-rivals", ref: "2767030", n: T.t("Marvel Rivals"), k: "steam" },
        { id: "efootball", ref: "1665460", n: "eFootball", k: "steam" },
        { id: "warframe", ref: "230410", n: T.t("Warframe"), k: "steam" },
        { id: "dota2", ref: "570", n: T.t("Dota 2"), k: "steam" },
        { id: "overwatch", ref: "2357570", n: T.t("Overwatch 2"), k: "steam" },
        { id: "supertuxkart", ref: "net.supertuxkart.SuperTuxKart", n: T.t("SuperTuxKart"), k: "flathub", low: true },
        { id: "brawlhalla", ref: "291550", n: T.t("Brawlhalla"), k: "steam", low: true },
        { id: "stumble-guys", ref: "1677740", n: T.t("Stumble Guys"), k: "steam", low: true },
        { id: "osu", ref: "sh.ppy.osu", n: "osu!", k: "flathub", low: true },
        { id: "tf2", ref: "440", n: T.t("Team Fortress 2"), k: "steam", low: true },
        { id: "srb2kart", ref: "org.srb2.SRB2Kart", n: T.t("Sonic Robo Blast 2 Kart"), k: "flathub", low: true },
        { id: "master-duel", ref: "1449850", n: T.t("Yu-Gi-Oh! Master Duel"), k: "steam", low: true },
        { id: "luanti", ref: "org.luanti.luanti", n: T.t("Luanti"), k: "flathub", low: true },
        { id: "zeroad", ref: "com.play0ad.zeroad", n: T.t("0 A.D."), k: "flathub" },
        { id: "mindustry", ref: "com.github.Anuken.Mindustry", n: T.t("Mindustry"), k: "flathub", low: true }
    ]
    property var chosenGames: ({})     // id -> true
    readonly property var pickedGames: games.filter(g => chosenGames[g.id])
    function toggleGame(g) {
        const c = Object.assign({}, chosenGames);
        if (c[g.id]) delete c[g.id]; else c[g.id] = true;
        chosenGames = c;
    }

    property var chosen: ({})          // id -> true
    // internet: se vuelve a comprobar cada pocos segundos por si se conectan ahora.
    // La prueba es asíncrona y con tiempo máximo: Network.checkHasInternet() bloqueaba
    // la ventana entera mientras esperaba la red (con internet lento parecía colgado).
    property bool online: Network.hasInternet
    property string when: online ? "now" : "later"
    onOnlineChanged: if (!online && when === "now") when = "later"
    property var probeXhr: null
    function probe() {
        if (probeXhr) return;                       // ya hay una prueba en curso
        const x = new XMLHttpRequest();
        probeXhr = x;
        x.onreadystatechange = function () {
            if (x.readyState !== XMLHttpRequest.DONE || page.probeXhr !== x) return;
            page.probeXhr = null;
            probeLimit.stop();
            page.online = x.status > 0 && x.status < 500;
        };
        x.open("HEAD", "https://archlinux.org/");
        x.send();
        probeLimit.restart();
    }
    Timer {
        id: probeLimit
        interval: 5000
        onTriggered: {
            const x = page.probeXhr;
            page.probeXhr = null;
            page.online = false;
            if (x) x.abort();
        }
    }
    Timer {
        interval: 6000; repeat: true; triggeredOnStart: true; running: page.visible
        onTriggered: page.probe()
    }
    readonly property var picked: {
        const out = [];
        for (const s of sections) for (const a of s.apps) if (!a.fixed && chosen[a.id]) out.push(a);
        return out;
    }
    property bool readyToSave: false

    function toggle(sec, app) {
        if (app.fixed) return;
        const c = Object.assign({}, chosen);
        if (sec.single && !c[app.id]) for (const a of sec.apps) delete c[a.id];
        if (c[app.id]) delete c[app.id]; else c[app.id] = true;
        chosen = c;
    }
    function save() {
        if (!readyToSave) return;
        const flatpaks = picked.filter(app => !app.ai);
        Global.insert("quantumApps", flatpaks.map(app => app.id).join(" "));
        Global.insert("quantumAppNames", flatpaks.map(app => app.n).join(";"));
        Global.insert("quantumAI", picked.filter(app => app.ai).map(app => app.ai).join(" "));
        Global.insert("quantumAppsWhen", picked.length ? when : "none");
        const fh = pickedGames.filter(g => g.k === "flathub"), st = pickedGames.filter(g => g.k === "steam");
        Global.insert("quantumGames", fh.map(g => g.ref + "\t" + g.n).join(";"));
        Global.insert("quantumSteamGames", st.map(g => g.id + "\t" + g.n).join(";"));
    }
    onPickedChanged: save()
    onPickedGamesChanged: save()
    onWhenChanged: save()
    Component.onCompleted: {
        readyToSave = true;
        save();
    }

    Entrada {
        width: page.header.parent.width
        clock: page.clock
        order: 1
        Flow {
            id: timing
            width: parent.width
            spacing: 10

            Pildora {
                text: "Durante la instalación"
                symbol: "download"
                selected: page.when === "now"
                enabled: page.online
                onClicked: page.when = "now"
            }
            Pildora {
                text: "Al primer inicio"
                symbol: "schedule"
                selected: page.when === "later"
                onClicked: page.when = "later"
            }
            Texto {
                y: 12
                width: Math.max(155, timing.width > 880 ? timing.width - 500 : timing.width)
                topPadding: 10
                font.pixelSize: 16
                color: Theme.muted
                text: !page.online ? "Conéctate a internet para instalar las apps ahora."
                      : page.when === "now" ? "La descarga puede tardar varios minutos."
                      : "Las apps se descargan cuando entres a Quantum."
                wrapMode: Text.WordWrap
            }
        }
    }

    Entrada {
        width: page.header.parent.width
        clock: page.clock
        order: 2
        Flow {
            id: tabs
            width: parent.width
            spacing: 10
            Repeater {
                model: page.sections.map(section => section.t).concat(["Juegos gratis"])
                Pildora {
                    required property int index
                    required property string modelData
                    text: modelData
                    selected: page.category === index
                    onClicked: page.category = index
                }
            }
        }
    }

    Entrada {
        width: page.header.parent.width
        clock: page.clock
        order: 3
        Texto {
            width: parent.width
            text: page.showingGames
                  ? "Se instalan al primer inicio y aparecen en Fotón. Los de Steam requieren una cuenta. La hoja marca los que corren en PCs modestas."
                  : page.sections[page.category].h + (page.sections[page.category].single ? " Elige una opción." : "")
            color: Theme.muted
            font.pixelSize: 18
            wrapMode: Text.WordWrap
        }
    }

    Entrada {
        width: page.header.parent.width
        clock: page.clock
        order: 4
        Grid {
            id: grid
            width: parent.width
            columns: page.columns
            spacing: 15

            Repeater {
                model: page.showingGames ? page.games : page.sections[page.category].apps
                Tarjeta {
                    id: tile
                    required property var modelData
                    width: (grid.width - grid.spacing * (grid.columns - 1)) / grid.columns
                    height: 170 * page.typeScale
                    selected: page.showingGames ? !!page.chosenGames[modelData.id]
                                                : modelData.fixed || !!page.chosen[modelData.id]
                    interactive: !modelData.fixed
                    Accessible.name: modelData.n
                    onClicked: {
                        if (page.showingGames)
                            page.toggleGame(modelData);
                        else
                            page.toggle(page.sections[page.category], modelData);
                    }

                    Rectangle {
                        id: logo
                        x: 18
                        anchors.verticalCenter: parent.verticalCenter
                        width: (page.showingGames ? 110 : 78) * page.typeScale
                        height: page.showingGames ? width * 0.70 : width
                        radius: page.showingGames ? 14 : width / 2
                        color: tile.selected ? Theme.accent : Theme.az

                        Image {
                            anchors.fill: parent
                            anchors.margins: page.showingGames ? 5 : 11
                            source: page.showingGames ? "games/" + tile.modelData.id + ".jpg"
                                    : "apps/" + (tile.modelData.ic || tile.modelData.id) + ".png"
                            fillMode: Image.PreserveAspectFit
                            mipmap: true
                        }
                    }

                    Column {
                        x: logo.x + logo.width + 14
                        anchors.verticalCenter: parent.verticalCenter
                        width: Math.max(0, parent.width - x - 26)
                        spacing: 5
                        Texto {
                            width: parent.width
                            text: tile.modelData.n
                            font.pixelSize: Math.round(28 * page.typeScale)
                            font.weight: Font.ExtraBold
                            wrapMode: Text.Wrap
                            maximumLineCount: 2
                            elide: Text.ElideRight
                        }
                        Row {
                            spacing: 5
                            Icono {
                                visible: page.showingGames && !!tile.modelData.low
                                color: "#287657"
                                text: "eco"
                                font.pixelSize: 20
                            }
                            Texto {
                                width: Math.max(0, parent.parent.width - (tile.modelData.low ? 25 : 0))
                                text: page.showingGames ? (tile.modelData.k === "steam" ? "Steam" : "Linux")
                                                        : (tile.modelData.d || "")
                                color: Theme.muted
                                font.pixelSize: Math.round(18 * page.typeScale)
                                wrapMode: Text.Wrap
                            }
                        }
                    }
                }
            }
        }
    }

    footer: Rectangle {
        implicitHeight: 64
        color: "white"

        Rectangle {
            x: page.inset
            anchors.verticalCenter: parent.verticalCenter
            opacity: Theme.enter(page.clock, 5)
            width: counter.width + 30
            height: 46
            radius: 23
            color: Theme.card
            Row {
                id: counter
                anchors.centerIn: parent
                spacing: 9
                Icono {
                    text: "apps"
                    color: Theme.accent
                    font.pixelSize: 24
                }
                Texto {
                    anchors.verticalCenter: parent.verticalCenter
                    text: page.selectedCount === 1 ? "1 app elegida" : page.selectedCount + " apps elegidas"
                    font.pixelSize: 17
                    font.weight: Font.Bold
                }
            }
        }
    }
}
