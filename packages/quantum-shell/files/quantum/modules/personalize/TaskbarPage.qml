import QtQuick
import QtQuick.Layouts
import qs.services
import qs.components

// Barra de tareas: forma, ubicación y tamaño, qué aparece (en orden) y reloj. El menú de apps está en Menú Inicio.
// Con Serpantium la barra es otra: se muestran sus opciones (BarPage).
ColumnLayout {
    id: page
    spacing: 24

    // cada shell tiene su barra: aquí solo se muestra lo que de verdad la cambia
    readonly property bool caeles: !Serp.on && !Nimbus.on
    readonly property bool dockOn: Parts.dock === "quantum"     // hay dock de Quantum (según el estilo o al mezclar)
    readonly property bool single: caeles && (Settings.layout.style === "single" || Settings.dock.position === "top")
    // la forma que se ve ahora (con «auto» depende del estilo)
    readonly property string shapeNow: Settings.dock.shape && Settings.dock.shape !== "auto" ? Settings.dock.shape
        : Nimbus.on ? "dock" : !Settings.dock.floating ? "attached" : page.single ? "floating" : "dock"
    function setShape(v: string): void {
        Settings.set("dock", "shape", v);
        Settings.set("dock", "floating", v !== "attached");
    }
    readonly property real autoOpacity: Math.min(0.97, Theme.glassOpacity("dock") + 0.04)
    readonly property real transparency: Math.round((1 - ((Settings.dock.opacity ?? -1) >= 0 ? Settings.dock.opacity : autoOpacity)) * 100)

    // Serpantium: dónde van tus apps (las píldoras de arriba o un dock abajo)
    Group {
        visible: Serp.on
        title: I18n.t("Tus apps")
        OptionRow {
            title: I18n.t("Dónde aparecen"); icon: "apps"
            help: I18n.t("Las apps fijadas y las que tienes abiertas.")
            Segmented {
                options: [{ v: "bar", t: I18n.t("En la barra de arriba") }, { v: "dock", t: I18n.t("Dock abajo") }]
                value: Settings.ui.serpApps === "dock" ? "dock" : "bar"
                onPicked: v => Settings.setUi("serpApps", v)
            }
        }
    }

    // ------------------------------------------------------------ forma
    Group {
        visible: page.dockOn
        title: I18n.t("Forma")
        RowLayout {
            Layout.fillWidth: true
            Layout.topMargin: 4; Layout.bottomMargin: 4
            spacing: 14
            Repeater {
                model: [
                    { v: "floating", t: I18n.t("Flotante"), h: I18n.t("Separada del borde, con esquinas redondas.") },
                    { v: "attached", t: I18n.t("Pegada"), h: I18n.t("De borde a borde, como Windows 10.") },
                    { v: "dock", t: I18n.t("Dock"), h: I18n.t("Solo lo justo, al centro, como macOS.") }
                ]
                ChoiceCard {
                    id: sc
                    required property var modelData
                    title: modelData.t; help: modelData.h
                    previewHeight: 78
                    selected: page.shapeNow === modelData.v
                    onClicked: page.setShape(modelData.v)
                    Rectangle {
                        anchors.fill: parent
                        radius: Theme.radius
                        gradient: Gradient {
                            GradientStop { position: 0; color: Theme.alpha(Theme.primary, 0.10) }
                            GradientStop { position: 1; color: Theme.alpha(Theme.primary, 0.24) }
                        }
                        Rectangle {
                            readonly property bool atTop: Settings.dock.position === "top"
                            readonly property real m: sc.modelData.v === "attached" ? 0 : 8
                            x: sc.modelData.v === "dock" ? parent.width * 0.28 : m
                            width: sc.modelData.v === "dock" ? parent.width * 0.44 : parent.width - 2 * m
                            height: 14
                            y: atTop ? m : parent.height - height - m
                            radius: sc.modelData.v === "attached" ? 0 : 7
                            color: sc.selected ? Theme.primary : Theme.alpha(Theme.primary, 0.55)
                            Row {
                                anchors.centerIn: parent; spacing: 4
                                Repeater { model: 5; Rectangle { width: 6; height: 6; radius: 2; color: Theme.primaryFg; opacity: 0.8 } }
                            }
                        }
                    }
                }
            }
        }
    }

    // ------------------------------------------------------------ lo principal
    Group {
        visible: page.dockOn
        title: Nimbus.on || Serp.on ? I18n.t("Dock") : I18n.t("Ubicación y tamaño")
        OptionRow {
            visible: page.caeles
            title: I18n.t("Posición"); icon: "swap_vert"
            Segmented {
                options: [{ v: "bottom", t: I18n.t("Abajo") }, { v: "top", t: I18n.t("Arriba") }]
                value: Settings.dock.position ?? "bottom"
                onPicked: v => Settings.set("dock", "position", v)
            }
        }
        OptionRow {
            title: I18n.t("Transparencia"); icon: "opacity"
            help: page.transparency >= 100 ? I18n.t("Solo se ven los íconos.") : ""
            Slider {
                Layout.preferredWidth: 200
                from: 0; to: 100; step: 5
                value: page.transparency
                text: Math.round(value) + " %"
                onMoved: v => Settings.set("dock", "opacity", Math.max(0, Math.min(1, 1 - v / 100)))
            }
        }
        OptionRow {
            title: I18n.t("Tamaño"); icon: "height"
            Segmented {
                options: [{ v: "small", t: I18n.t("Chica") }, { v: "medium", t: I18n.t("Mediana") }, { v: "large", t: I18n.t("Grande") }]
                value: Settings.dock.size
                onPicked: v => Settings.set("dock", "size", v)
            }
        }
        OptionRow {
            title: I18n.t("Ocultar automáticamente"); icon: "visibility_off"
            help: Settings.dock.position === "top" ? I18n.t("Aparece al llevar el mouse arriba.") : I18n.t("Aparece al llevar el mouse abajo.")
            Toggle { checked: Settings.dock.autohide; onToggled: c => Settings.set("dock", "autohide", c) }
        }
        OptionRow {
            title: I18n.t("Apps"); icon: "format_align_center"
            visible: page.shapeNow !== "dock"
            Segmented {
                options: [{ v: "center", t: I18n.t("Al centro") }, { v: "left", t: I18n.t("A la izquierda") }]
                value: Settings.dock.align
                onPicked: v => Settings.set("dock", "align", v)
            }
        }
        OptionRow {
            visible: Nimbus.on
            title: I18n.t("Esconder mientras usas una ventana"); icon: "web_asset_off"
            help: I18n.t("Vuelve en el escritorio vacío o al llevar el mouse abajo.")
            Toggle { checked: Settings.dock.smartHide ?? true; onToggled: c => Settings.set("dock", "smartHide", c) }
        }
        OptionRow {
            visible: Nimbus.on
            title: I18n.t("Esconder la barra de arriba mientras usas una ventana"); icon: "top_panel_close"
            help: I18n.t("Las ventanas usan toda la altura. Vuelve en el escritorio vacío o al llevar el mouse arriba.")
            Toggle { checked: Settings.layout.topBar.nimbusHide ?? false; onToggled: c => Settings.setPath("layout.topBar.nimbusHide", c) }
        }
        OptionRow {
            visible: Nimbus.on && Settings.layout.topBar.nimbusHide
            title: I18n.t("Siempre visibles"); icon: "visibility"
            Row {
                spacing: 10
                Repeater {
                    model: Nimbus.pills
                    Column {
                        id: pill
                        required property var modelData
                        spacing: 4
                        Txt { anchors.horizontalCenter: parent.horizontalCenter; text: pill.modelData.label }
                        Toggle {
                            anchors.horizontalCenter: parent.horizontalCenter
                            checked: (Settings.layout.topBar.nimbusKeep ?? []).includes(pill.modelData.id)
                            onToggled: enabled => {
                                const keep = Array.from(Settings.layout.topBar.nimbusKeep ?? []);
                                const id = pill.modelData.id;
                                Settings.setPath("layout.topBar.nimbusKeep", enabled ? [...keep, id] : keep.filter(p => p !== id));
                            }
                        }
                    }
                }
            }
        }
        OptionRow {
            visible: page.caeles
            title: I18n.t("Barra de arriba"); icon: "top_panel_open"
            help: Settings.dock.position === "top" ? I18n.t("No se usa con la barra de tareas arriba.")
                                                   : I18n.t("La hora, el estado y la app activa arriba de la pantalla.")
            Toggle {
                enabled: Settings.dock.position !== "top"
                opacity: enabled ? 1 : 0.4
                checked: Settings.layout.style !== "single" && Settings.dock.position !== "top"
                onToggled: c => Settings.setPath("layout.style", c ? "split" : "single")
            }
        }
    }

    // ------------------------------------------------------------ barra de arriba
    Group {
        visible: page.caeles && !page.single
        title: I18n.t("Barra de arriba")
        OptionRow {
            title: I18n.t("Ocultar automáticamente"); icon: "visibility_off"
            help: I18n.t("Aparece al llevar el mouse al borde de arriba. Las ventanas usan toda la altura.")
            Toggle { checked: Settings.layout.topBar.autohide ?? false; onToggled: c => Settings.setPath("layout.topBar.autohide", c) }
        }
        OptionRow {
            visible: Settings.layout.topBar.island
            title: I18n.t("Esconder la isla con ventanas maximizadas"); icon: "picture_in_picture_off"
            help: I18n.t("Así no tapa las pestañas del navegador. Se asoma al llevar el mouse arriba al centro.")
            Toggle { checked: Settings.layout.topBar.islandHide ?? true; onToggled: c => Settings.setPath("layout.topBar.islandHide", c) }
        }
        OptionRow {
            id: topOp
            title: I18n.t("Transparencia"); icon: "opacity"
            readonly property real cur: Math.round((1 - ((Settings.layout.topBar.opacity ?? -1) >= 0 ? Settings.layout.topBar.opacity : Theme.glassOpacity("bar"))) * 100)
            help: cur >= 100 ? I18n.t("Solo se ven los íconos y la hora.") : ""
            Slider {
                Layout.preferredWidth: 200
                from: 0; to: 100; step: 5
                value: topOp.cur
                text: Math.round(value) + " %"
                onMoved: v => Settings.setPath("layout.topBar.opacity", Math.max(0, Math.min(1, 1 - v / 100)))
            }
        }
    }

    // ------------------------------------------------------------ elementos
    Group {
        visible: page.dockOn
        title: Nimbus.on || Serp.on ? I18n.t("Qué aparece en el dock") : I18n.t("Qué aparece en la barra")
        help: I18n.t("Toca para mostrar u ocultar. Arrastra para cambiar el orden: lo que quede después de «Tus apps» va a la derecha.")
        icon: "widgets"
        OrderChips {}
    }

    // ------------------------------------------------------------ reloj
    Group {
        title: I18n.t("Reloj")
        icon: "schedule"
        OptionRow {
            title: I18n.t("Formato")
            Segmented {
                options: [{ v: true, t: I18n.t("24 horas") }, { v: false, t: I18n.t("12 horas") }]
                value: Settings.clock.format24h
                onPicked: v => Settings.set("clock", "format24h", v)
            }
        }
        OptionRow { visible: !Nimbus.on; title: I18n.t("Mostrar la fecha"); Toggle { checked: Settings.clock.showDate; onToggled: c => Settings.set("clock", "showDate", c) } }
        OptionRow { title: I18n.t("Mostrar los segundos"); advanced: page.caeles
                    Toggle { checked: Settings.clock.showSeconds; onToggled: c => Settings.set("clock", "showSeconds", c) } }
    }

    // ------------------------------------------------------------ más opciones
    Group {
        visible: page.caeles && Settings.ui.advanced
        advanced: true
        title: I18n.t("Más ajustes de las barras")
        icon: "tune"
        OptionRow {
            title: I18n.t("Isla dinámica")
            help: I18n.t("La píldora de arriba al centro: música, volumen y avisos.")
            Toggle { checked: Settings.layout.topBar.island; onToggled: c => Settings.setPath("layout.topBar.island", c) }
        }
        OptionRow {
            visible: !page.single
            title: I18n.t("Barra de arriba flotante")
            Toggle { checked: Settings.layout.topBar.floating; onToggled: c => Settings.setPath("layout.topBar.floating", c) }
        }
        OptionRow {
            visible: !page.single
            title: I18n.t("Mostrar la app activa en la barra de arriba")
            Toggle { checked: Settings.layout.topBar.showApp; onToggled: c => Settings.setPath("layout.topBar.showApp", c) }
        }
        OptionRow {
            title: I18n.t("Aviso de actualizaciones")
            help: I18n.t("Un botón con la cantidad de actualizaciones pendientes.")
            Toggle { checked: Settings.dock.showUpdates; onToggled: c => Settings.set("dock", "showUpdates", c) }
        }
        OptionRow {
            title: I18n.t("Transparencia automática")
            help: I18n.t("Vuelve a usar la del efecto vidrio (Fondo y colores).")
            PillButton { text: I18n.t("Restablecer"); icon: "restart_alt"; enabled_: (Settings.dock.opacity ?? -1) >= 0
                         onClicked: Settings.set("dock", "opacity", -1) }
        }
    }
    MoreOptions { visible: page.caeles; hint: I18n.t("isla dinámica, segundos, barra de arriba") }
}
