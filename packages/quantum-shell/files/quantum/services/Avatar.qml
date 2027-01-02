pragma Singleton

import QtQuick
import Quickshell
import Quickshell.Io
import qs.services

Singleton {
    id: root

    readonly property string user: Quickshell.env("USER") ?? ""
    readonly property string home: Quickshell.env("HOME") ?? ""
    property int revision: 0
    readonly property url url: home ? "file://" + home.split("/").map(encodeURIComponent).join("/") + "/.face?v=" + revision : ""
    readonly property url systemUrl: user ? "file:///var/lib/AccountsService/icons/" + encodeURIComponent(user) + "?v=" + revision : ""
    readonly property url defaultUrl: "file:///usr/share/quantum/avatars/default.png"
    readonly property var sources: [url, systemUrl, defaultUrl]
    readonly property bool busy: writer.running
    property int result: 0
    readonly property string error: {
        switch (result) {
        case 0: return "";
        case 3: return I18n.t("No se pudo leer esa imagen");
        case 5: return I18n.t("Tu foto cambió, pero no se pudo poner en la pantalla de inicio de sesión");
        default: return I18n.t("No se pudo actualizar la foto de perfil");
        }
    }

    function change(args: list<string>): void {
        if (busy)
            return;
        result = 0;
        writer.command = ["quantum-avatar", ...args];
        writer.running = true;
    }

    Process {
        id: writer
        onExited: code => {
            root.result = code;
            root.revision++;
        }
    }
}
