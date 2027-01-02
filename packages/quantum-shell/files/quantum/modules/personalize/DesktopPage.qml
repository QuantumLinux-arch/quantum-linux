import QtQuick
import QtQuick.Layouts
import Quickshell
import qs.services
import qs.components

// Escritorio: íconos (carpeta Escritorio + Papelera) como en Windows.
ColumnLayout {
    id: page
    spacing: 16

    Group {
        title: I18n.t("Íconos en el escritorio")
        help: I18n.t("Lo que hay en tu carpeta Escritorio y la Papelera. Doble clic para abrir, arrastra para moverlos y clic derecho para más opciones.")
        icon: "desktop_windows"
        OptionRow {
            title: I18n.t("Mostrar los íconos")
            Toggle { checked: Settings.appearance.desktopIcons ?? true; onToggled: c => Settings.set("appearance", "desktopIcons", c) }
        }
        OptionRow {
            title: I18n.t("Anclar una app")
            help: I18n.t("En el menú Inicio, clic derecho sobre la app → «Anclar al escritorio».")
            PillButton { text: I18n.t("Abrir el menú Inicio"); icon: "grid_view"; onClicked: Shell.toggleLauncher(false) }
        }
        RowLayout {
            spacing: 10
            PillButton { text: I18n.t("Abrir la carpeta Escritorio"); icon: "folder_open"; onClicked: Desktop.open(Desktop.dir, false) }
            PillButton { text: I18n.t("Ordenar los íconos"); icon: "grid_on"; onClicked: Desktop.resetPositions() }
        }
    }

    Group {
        title: I18n.t("Nieve")
        help: I18n.t("Cae suave sobre tu fondo, detrás de las ventanas y los íconos. Nunca encima de tus juegos, y se detiene con batería o con una ventana maximizada.")
        icon: "ac_unit"
        Segmented {
            options: [{ v: "season", t: I18n.t("En Navidad"), i: "park" }, { v: "always", t: I18n.t("Siempre"), i: "ac_unit" }, { v: "off", t: I18n.t("Nunca"), i: "block" }]
            value: Settings.appearance.snow ?? "season"
            onPicked: v => Settings.set("appearance", "snow", v)
        }
        Txt {
            Layout.fillWidth: true
            visible: (Settings.appearance.snow ?? "season") === "season"
            text: I18n.t("Del 24 de diciembre al 6 de enero.")
            color: Theme.fgMuted; font.pixelSize: Theme.textSmall
        }
        Txt {
            Layout.fillWidth: true
            visible: !!Quickshell.env("QUANTUM_SOFTWARE_GL")
            text: I18n.t("Tu PC no tiene aceleración gráfica (o le falta el driver de video): la nieve queda apagada para no gastar el procesador.")
            color: Theme.tertiary; font.pixelSize: Theme.textSmall; wrapMode: Text.Wrap
        }
    }

    // widgets sobre el fondo de pantalla
    Group {
        title: I18n.t("Widgets")
        help: I18n.t("Arrástralos para moverlos. También los agregas o quitas con clic derecho en el escritorio.")
        Repeater {
            model: [{ type: "clock", i: "schedule", t: I18n.t("Reloj"), d: I18n.t("La hora grande sobre tu fondo.") },
                    { type: "weather", i: "partly_cloudy_day", t: I18n.t("Clima"), d: I18n.t("La temperatura de hoy.") },
                    { type: "notes", i: "sticky_note_2", t: I18n.t("Notas"), d: I18n.t("Una nota para no olvidar nada.") },
                    { type: "sysmon", i: "monitoring", t: I18n.t("Uso del PC"), d: I18n.t("Procesador, memoria y disco.") }]
            OptionRow {
                id: wr
                required property var modelData
                readonly property bool has: (Settings.appearance.desktopWidgets ?? []).some(o => o.type === wr.modelData.type)
                title: modelData.t; icon: modelData.i; help: modelData.d
                Toggle {
                    checked: wr.has
                    onToggled: c => {
                        const list = (Settings.appearance.desktopWidgets ?? []).filter(o => o.type !== wr.modelData.type);
                        // posición inicial: cada uno en su rincón
                        const at = { clock: [0.5, 0.06], weather: [0.97, 0.06], notes: [0.97, 0.45], sysmon: [0.97, 0.85] }[wr.modelData.type];
                        if (c) list.push({ id: wr.modelData.type + Date.now(), type: wr.modelData.type, x: at[0], y: at[1], text: "" });
                        Settings.set("appearance", "desktopWidgets", list);
                    }
                }
            }
        }
    }
}
