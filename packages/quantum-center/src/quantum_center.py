#!/usr/bin/env python3
"""Centro Quantum: bienvenida y ajustes de Quantum Linux.

Guía la instalación (en el modo en vivo), instala paquetes de apps con un
clic, reúne los ajustes del escritorio (apariencia, fondos, ventanas,
teclado) y explica las equivalencias para quien viene de Windows.

Los ajustes se guardan con quantum-theme, que es quien los aplica.
"""
import argparse
import fcntl
import json
import math
import os
import platform
import re
import shlex
import shutil
import subprocess
import sys
from pathlib import Path
from typing import NamedTuple

from PyQt6.QtCore import (
    Qt, QDate, QDateTime, QEasingCurve, QElapsedTimer, QFileSystemWatcher, QIODevice,
    QLocale, QPointF, QProcess, QProcessEnvironment, QRectF, QSaveFile, QSize, QTimer, QUrl, QVariantAnimation, pyqtSignal,
)
from PyQt6.QtGui import (
    QColor, QDesktopServices, QFont, QFontDatabase, QIcon, QPainter, QPainterPath, QPalette,
    QPen, QPixmap,
)
from PyQt6.QtWidgets import (
    QApplication, QButtonGroup, QCheckBox, QComboBox, QCompleter, QDateTimeEdit, QDialog, QFileDialog, QFrame, QGraphicsOpacityEffect,
    QGridLayout, QHBoxLayout, QLabel, QMainWindow, QMessageBox, QProgressBar, QPushButton,
    QScrollArea, QStackedWidget, QVBoxLayout, QWidget,
)
try:
    from quantum_i18n import _
except ImportError:          # sin el módulo de idiomas: en español
    def _(s):
        return s


VERSION = "3.0"
CODENAME = _("Quásar")
LIVE = Path("/run/archiso").exists()
SHARE = Path(os.environ.get("QUANTUM_SHARE", "/usr/share/quantum"))
LOGOS = Path(os.environ.get("QUANTUM_LOGOS", SHARE / "logos"))
WALLPAPERS = Path(os.environ.get("QUANTUM_WALLPAPERS", "/usr/share/backgrounds/quantum"))
HOME = Path.home()
CONFIG = Path(os.environ.get("XDG_CONFIG_HOME") or HOME / ".config")
STATE = Path(os.environ.get("XDG_STATE_HOME") or HOME / ".local" / "state") / "quantum"
CENTER_CONF = CONFIG / "quantum" / "center.json"
SETTINGS_CONF = CONFIG / "quantum" / "settings.json"
COLORS_CONF = STATE / "colors.json"

# Paquetes de apps que se instalan con un clic.
# pacman: repositorios de Arch; flatpak: IDs de Flathub.
PACKS = [
    {
        "icon": "applications-games",
        "title": _("Más juegos"),
        "desc": _("Epic, GOG y Battle.net con Heroic y Lutris, versiones de Proton "
                "personalizadas y Discord para jugar con amigos."),
        "apps": _("Heroic · Lutris · ProtonUp-Qt · Discord · Bottles"),
        "pacman": ["lutris"],
        "flatpak": ["com.heroicgameslauncher.hgl", "net.davidotek.pupgui2",
                    "com.discordapp.Discord", "com.usebottles.bottles"],
    },
    {
        "icon": "applications-multimedia",
        "title": _("Creadores de contenido"),
        "desc": _("Graba, transmite y edita: todo lo que necesitas para YouTube, "
                "Twitch o TikTok."),
        "apps": _("OBS Studio · Kdenlive · GIMP · Krita · Audacity · Inkscape"),
        "pacman": ["obs-studio", "kdenlive", "gimp", "krita", "audacity", "inkscape"],
        "flatpak": [],
    },
    {
        "icon": "applications-development",
        "title": _("Programación"),
        "desc": _("Editor de código, compiladores y los lenguajes más usados, "
                "listos para tu primer proyecto."),
        "apps": _("VS Code (Code - OSS) · Git · Python · Node.js · base-devel"),
        "pacman": ["code", "git", "base-devel", "python", "python-pip", "nodejs", "npm"],
        "flatpak": [],
    },
    {
        "icon": "applications-office",
        "title": _("Oficina y estudio"),
        "desc": _("Documentos compatibles con Microsoft Office, correo y notas "
                "para el colegio, la universidad o el trabajo."),
        "apps": _("LibreOffice · Thunderbird · Obsidian"),
        "pacman": ["libreoffice-fresh", "libreoffice-fresh-es", "thunderbird", "thunderbird-i18n-es-es"],
        "flatpak": ["md.obsidian.Obsidian"],
    },
    {
        "icon": "multimedia-player",
        "title": _("Música y video"),
        "desc": _("Reproduce cualquier formato y escucha tu música favorita."),
        "apps": _("VLC · Spotify"),
        "pacman": ["vlc", "vlc-plugins-all"],
        "flatpak": ["com.spotify.Client"],
    },
    {
        "icon": "internet-web-browser",
        "title": _("Más navegadores"),
        "desc": _("Firefox ya viene instalado; agrega otros si los necesitas."),
        "apps": _("Chromium · Brave"),
        "pacman": ["chromium"],
        "flatpak": ["com.brave.Browser"],
    },
]

WINDOWS_EQUIV = [
    ("system-file-manager", _("Explorador de archivos"), _("Archivos"), _("Win + E")),
    ("preferences-system", _("Configuración"), _("Centro Quantum → Ajustes"), _("Win + I")),
    ("quantum-store", _("Microsoft Store"), _("Quantum Store"), ""),
    ("utilities-system-monitor", _("Administrador de tareas"), _("Mission Center"), _("Ctrl + Shift + Esc")),
    ("accessories-text-editor", _("Bloc de notas"), _("Editor de texto"), ""),
    ("applets-screenshooter", _("Recortes"), _("Captura de región"), _("Win + Shift + S")),
    ("edit-paste", _("Historial del portapapeles"), _("Portapapeles de Quantum"), _("Win + V")),
    ("utilities-terminal", _("Símbolo del sistema / PowerShell"), _("Terminal (kitty)"), _("Ctrl + Alt + T")),
    ("view-grid", _("Vista de tareas"), _("Vista de tareas (todos los escritorios)"), _("Win + Tab")),
    ("view-split-left-right", _("Acoplar ventanas"), _("Acoplar a la mitad o maximizar"), _("Win + ← → ↑")),
    ("user-desktop", _("Mostrar escritorio"), _("Mostrar escritorio"), _("Win + D")),
    ("steam", _("Juegos de Steam"), _("Steam con Proton (ya instalado)"), ""),
    ("system-reboot", _("Restaurar sistema"), _("Puntos de restauración en el menú de arranque"), ""),
]

KEYBOARDS = [
    ("", _("Automático (el elegido al instalar)")),
    ("latam", _("Español (Latinoamérica)")),
    ("es", _("Español (España)")),
    ("us", _("Inglés (EE. UU.)")),
    ("us,latam", _("Inglés + Español (Latinoamérica)")),
    ("br", _("Portugués (Brasil)")),
    ("pt", _("Portugués (Portugal)")),
    ("fr", _("Francés")),
    ("de", _("Alemán")),
    ("it", _("Italiano")),
    ("gb", _("Inglés (Reino Unido)")),
]

SYMBOLS = "Material Symbols Rounded"


class Palette(NamedTuple):
    AZ: str
    AZ2: str
    AZ3: str
    CARD: str
    INK: str
    MUT: str
    ACC: str
    BG: str


LIGHT = Palette(AZ="#A9CCF7", AZ2="#8DB9F2", AZ3="#D7E7FB", CARD="#EEF5FE",
                INK="#16213A", MUT="#5D6B85", ACC="#3A6DB5", BG="#FFFFFF")
DARK = Palette(AZ="#1E3356", AZ2="#2A4775", AZ3="#263552", CARD="#172238",
               INK="#E6EDF8", MUT="#9AA8C0", ACC="#8DB9F2", BG="#0F1626")
PAL = LIGHT


# ---------------------------------------------------------------- utilidades

def read_json(path):
    try:
        data = json.loads(Path(path).read_text())
        return data if isinstance(data, dict) else {}
    except (OSError, ValueError):
        return {}


def system_appearance():
    mode = read_json(COLORS_CONF).get("mode")
    if mode is None:
        appearance = read_json(SETTINGS_CONF).get("appearance")
        if isinstance(appearance, dict):
            mode = appearance.get("mode")
    return LIGHT if mode == "light" else DARK


def autostart_enabled(conf):
    return bool(conf.get("autostart", True))


def theme_get(key, default=None):
    try:
        out = subprocess.run(["quantum-theme", "get", key], capture_output=True, text=True, timeout=5)
        return json.loads(out.stdout) if out.returncode == 0 else default
    except (OSError, ValueError, subprocess.SubprocessError):
        return default


def theme_set(key, value):
    if isinstance(value, bool):
        value = "true" if value else "false"
    subprocess.Popen(["quantum-theme", "set", key, str(value)], start_new_session=True)


def run_in_terminal(title, command):
    """Ejecuta un comando en kitty para que se vea el progreso."""
    heading = shlex.quote(title)
    done = shlex.quote(_("Listo."))
    start, _separator, end = _("Algo falló (código {0}).").partition("{0}")
    prompt = shlex.quote(_("Presiona Enter para cerrar..."))
    script = (
        f"printf '\\e[1;38;2;58;109;181m%s\\e[0m\\n\\n' {heading}; "
        f"{command}; status=$?; echo; "
        f"if [ $status -eq 0 ]; then printf '\\e[1;32m%s\\e[0m\\n' {done}; "
        f"else printf '\\e[1;31m%s%s%s\\e[0m\\n' {shlex.quote(start)} \"$status\" {shlex.quote(end)}; fi; "
        f"read -rp {prompt}"
    )
    subprocess.Popen(["kitty", "--title", title, "bash", "-c", script], start_new_session=True)


def launch(*cmd):
    try:
        subprocess.Popen(list(cmd), start_new_session=True)
    except FileNotFoundError:
        QMessageBox.warning(None, _("Quantum"), _("No se encontró «{0}».").format(cmd[0]))


def open_url(url):
    QDesktopServices.openUrl(QUrl(url))


def pack_command(pack):
    parts = []
    if pack["pacman"]:
        parts.append("sudo pacman -S --needed " + " ".join(map(shlex.quote, pack["pacman"])))
    if pack["flatpak"]:
        parts.append("flatpak install -y flathub " + " ".join(map(shlex.quote, pack["flatpak"])))
    return " && ".join(parts)


def stylesheet():
    AZ, AZ2, AZ3, CARD, INK, MUT, ACC, BG = PAL
    return f"""
* {{ font-family: "Inter"; color: {INK}; }}
QMainWindow, QDialog, #content, #pageStack {{ background: {BG}; }}
#h1 {{ font-size: 30px; font-weight: 800; color: {INK}; }}
#h2 {{ font-size: 19px; font-weight: 700; }}
#lead {{ color: {MUT}; font-size: 15px; }}
#muted {{ color: {MUT}; font-size: 13px; }}
#apps {{ color: {ACC}; font-size: 12px; }}
#card, #creditCard, #linkCard {{ background: {CARD}; border: 1px solid {AZ3}; border-radius: 18px; }}
#creditCard {{ border-radius: 22px; }}
#heroCard {{ background: {AZ}; border-radius: 22px; }}
#heroCard QLabel {{ color: {INK}; }}
#heroCard QLabel#motto {{ color: {ACC}; font-size: 15px; font-weight: 700; }}
#featureTitle {{ font-size: 16px; font-weight: 700; }}
#tag {{ color: {MUT}; font-size: 11px; font-weight: 600; }}
#factValue {{ font-size: 17px; font-weight: 600; }}
#accent {{ color: {ACC}; font-size: 16px; font-weight: 600; }}
#creditName {{ font-size: 17px; font-weight: 700; }}
#creditRole {{ color: {ACC}; font-size: 13px; font-weight: 600; }}
#creditBio {{ color: {MUT}; font-size: 12px; }}
#featureGlyph {{ font-family: "{SYMBOLS}"; font-size: 28px; color: {ACC}; }}
#linkCard:hover, #linkCard:focus {{ background: {AZ3}; }}
QPushButton {{
    background: {BG}; border: 1px solid {AZ3}; color: {INK};
    border-radius: 12px; padding: 8px 16px; font-size: 13px; font-weight: 600;
}}
QPushButton:hover {{ background: {CARD}; }}
#primary {{
    background: {AZ}; border: none; border-radius: 14px;
    color: {INK}; padding: 10px 22px; font-size: 14px;
}}
#primary:hover, #primary:pressed {{ background: {AZ2}; }}
#heroCard QPushButton#primary {{ background: {INK}; color: {BG}; padding: 12px 26px; font-size: 15px; font-weight: 700; }}
#heroCard QPushButton#primary:hover, #heroCard QPushButton#primary:pressed {{ background: {ACC}; }}
QPushButton:disabled, #primary:disabled {{ color: {MUT}; }}
#choice {{ border-radius: 14px; padding: 12px 18px; }}
#choice:checked {{ background: {AZ}; border-color: {ACC}; }}
#wall {{ border: 2px solid transparent; border-radius: 14px; padding: 3px; background: transparent; }}
#wall:checked {{ border-color: {ACC}; background: {AZ}; }}
#shortcut {{
    background: {BG}; border: 1px solid {AZ3};
    border-radius: 8px; padding: 2px 8px; font-size: 12px; color: {ACC};
}}
QComboBox, QDateTimeEdit {{
    background: {BG}; border: 1px solid {AZ3}; border-radius: 12px; padding: 8px 14px;
}}
QComboBox {{ min-width: 260px; }}
QComboBox QAbstractItemView {{
    background: {BG}; selection-background-color: {AZ}; selection-color: {INK};
}}
QCheckBox {{ color: {MUT}; font-size: 13px; spacing: 8px; }}
QCheckBox::indicator {{
    width: 18px; height: 18px; border-radius: 6px;
    border: 1px solid {AZ3}; background: {BG};
}}
QCheckBox::indicator:checked {{ background: {AZ}; border-color: {ACC}; }}
QProgressBar {{ background: {AZ3}; border: none; border-radius: 4px; }}
QProgressBar::chunk {{ background: {ACC}; border-radius: 4px; }}
QScrollArea {{ border: none; background: {BG}; }}
QScrollBar:vertical, QScrollBar:horizontal {{ background: transparent; margin: 2px; }}
QScrollBar:vertical {{ width: 9px; }}
QScrollBar:horizontal {{ height: 9px; }}
QScrollBar::handle {{ background: {AZ3}; border-radius: 3px; }}
QScrollBar::handle:vertical {{ min-height: 30px; }}
QScrollBar::handle:horizontal {{ min-width: 30px; }}
QScrollBar::add-page, QScrollBar::sub-page {{ background: transparent; }}
QScrollBar::add-line, QScrollBar::sub-line {{ width: 0; height: 0; }}
"""


def dark_qt_palette(base):
    # Fusion usa esta paleta para los controles y ventanas emergentes sin QSS.
    palette = QPalette(base)
    role = QPalette.ColorRole
    for key, color in {
        role.Window: PAL.BG, role.WindowText: PAL.INK, role.Base: PAL.BG,
        role.AlternateBase: PAL.CARD, role.Text: PAL.INK, role.Button: PAL.CARD,
        role.ButtonText: PAL.INK, role.PlaceholderText: PAL.MUT,
        role.ToolTipBase: PAL.CARD, role.ToolTipText: PAL.INK,
        role.Highlight: PAL.AZ2, role.HighlightedText: PAL.INK,
        role.Link: PAL.ACC, role.LinkVisited: PAL.ACC,
        role.Light: PAL.AZ2, role.Midlight: PAL.AZ, role.Mid: PAL.AZ3, role.Dark: PAL.BG,
    }.items():
        palette.setColor(key, QColor(color))
    for key in (role.WindowText, role.Text, role.ButtonText):
        palette.setColor(QPalette.ColorGroup.Disabled, key, QColor(PAL.MUT))
    return palette


def icon(name, size=40):
    if name.startswith("/"):
        lbl = QLabel()
        pixmap = QPixmap(name)
        if not pixmap.isNull():
            lbl.setPixmap(pixmap.scaled(size, size, Qt.AspectRatioMode.KeepAspectRatio,
                                        Qt.TransformationMode.SmoothTransformation))
        lbl.setFixedSize(size, size)
        return lbl
    ic = QIcon.fromTheme(name)
    if ic.isNull():
        ic = QIcon.fromTheme("application-x-executable")
    lbl = QLabel()
    lbl.setPixmap(ic.pixmap(QSize(size, size)))
    lbl.setFixedSize(size, size)
    return lbl


def label(text, obj=None, wrap=True):
    lbl = QLabel(text)
    if obj:
        lbl.setObjectName(obj)
    lbl.setWordWrap(wrap)
    return lbl


def button(text, slot, primary=False):
    b = QPushButton(text)
    b.setCursor(Qt.CursorShape.PointingHandCursor)
    if primary:
        b.setObjectName("primary")
    b.clicked.connect(slot)
    return b


def card(obj="card"):
    f = QFrame()
    f.setObjectName(obj)
    lay = QVBoxLayout(f)
    lay.setContentsMargins(20, 18, 20, 18)
    lay.setSpacing(8)
    return f, lay


def page(title, lead):
    inner = QWidget()
    inner.setObjectName("content")
    lay = QVBoxLayout(inner)
    lay.setContentsMargins(40, 36, 40, 36)
    lay.setSpacing(16)
    if title:
        lay.addWidget(label(title, "h1"))
    if lead:
        lay.addWidget(label(lead, "lead"))
    scroll = QScrollArea()
    scroll.setWidgetResizable(True)
    scroll.setWidget(inner)
    return scroll, lay


def tile_grid(lay, items, live_disabled=False):
    """Cuadrícula de tarjetas (ícono, título, descripción, botón)."""
    grid = QGridLayout()
    grid.setSpacing(14)
    for i, (ic, title, desc, action, slot) in enumerate(items):
        c, cl = card()
        top = QHBoxLayout()
        top.addWidget(icon(ic, 38))
        top.addSpacing(6)
        top.addWidget(label(title, "h2"), 1)
        cl.addLayout(top)
        cl.addWidget(label(desc, "muted"))
        cl.addStretch()
        b = button(action, slot)
        if LIVE and live_disabled:
            b.setEnabled(False)
            b.setToolTip(_("Disponible después de instalar Quantum Linux"))
        cl.addWidget(b, alignment=Qt.AlignmentFlag.AlignLeft)
        grid.addWidget(c, i // 2, i % 2)
    lay.addLayout(grid)


# ------------------------------------------------------------------- páginas

def home_page():
    w, lay = page(None, None)

    hero, hl = card("heroCard")
    hl.setContentsMargins(32, 30, 32, 30)
    row = QHBoxLayout()
    logo = QLabel()
    pm = QPixmap(str(LOGOS / "quantum-mark.png"))
    if not pm.isNull():
        logo.setPixmap(pm.scaledToHeight(104, Qt.TransformationMode.SmoothTransformation))
    row.addWidget(logo)
    row.addSpacing(20)
    text = QVBoxLayout()
    text.addWidget(label(_("Bienvenido a Quantum"), "h1"))
    text.addWidget(label(_("Como Windows, pero mejor. Hecho con la comunidad."), "motto"))
    if LIVE:
        sub = (_("Estás probando Quantum Linux sin instalar nada. Cuando quieras, "
               "instálalo en tu PC: toma unos 10 minutos."))
    else:
        sub = (_("Tu PC está lista para jugar, crear y trabajar. "
               "Aquí tienes todo para dejarla a tu gusto."))
    text.addWidget(label(sub, "lead"))
    if LIVE:
        # el botón va en la columna del texto, alineado con él
        actions = QHBoxLayout()
        actions.addWidget(button(_("Instalar Quantum Linux"), lambda: launch("quantum-install"), primary=True))
        actions.addStretch()
        text.addSpacing(10)
        text.addLayout(actions)
    row.addLayout(text, 1)
    hl.addLayout(row)
    lay.addWidget(hero)

    lay.addSpacing(4)
    lay.addWidget(label(_("Empieza por aquí"), "h2"))
    tile_grid(lay, [
        ("foton", _("Juega"), _("Fotón junta tus juegos de Steam, Epic y GOG. Steam con Proton ya viene listo."),
         _("Abrir Fotón"), lambda: launch("foton")),
        ("quantum-store", _("Instala apps"), _("Miles de apps y juegos, con un clic."),
         _("Abrir Quantum Store"), lambda: launch("quantum-store")),
        ("quantum-personalize", _("Personaliza"), _("Cambia el aspecto, la barra, el dock y las ventanas al instante."),
         _("Abrir Personalizar"), open_personalize),
        ("system-software-update", _("Actualiza"), _("Mantén tu sistema al día y seguro."),
         _("Actualizar ahora"), update_system),
    ])
    lay.addStretch()
    return w


# Perfiles (los define el shell: services/Profiles.qml). Aquí solo se muestra el actual y se cambia en
# Personalizar → Perfil, para que haya un solo lugar donde se aplican.
PROFILES = {
    "work": ("libreoffice-writer", _("Trabajo y estudio"), _("Escritorio liviano, fondo fijo y apps de oficina.")),
    "gaming": ("foton", _("Gaming"), _("Fotón, gamemode y MangoHud, y el rendimiento en la barra.")),
    "full": ("quantum-linux", _("Completo"), _("Fondo animado, widgets y todas las opciones.")),
}


def current_profile():
    ui = read_json(SETTINGS_CONF).get("ui") or {}
    return ui.get("profile") or "full"


def open_profile():
    subprocess.Popen(["sh", "-c", "qs -c quantum ipc call shell personalize; sleep 0.8; "
                                  "qs -c quantum ipc call personalize page profile"])


def packs_page():
    w, lay = page(_("Tu perfil"),
                  _("Para qué usas tu PC. El perfil deja listo el escritorio, el rendimiento y las apps."))
    ic, name, desc = PROFILES.get(current_profile(), PROFILES["full"])
    c, cl = card()
    top = QHBoxLayout()
    top.addWidget(icon(ic, 48))
    top.addSpacing(8)
    col = QVBoxLayout()
    col.setSpacing(2)
    col.addWidget(label(_("Tu perfil: {0}").format(name), "h2"))
    col.addWidget(label(desc, "muted"))
    top.addLayout(col, 1)
    b = button(_("Cambiar perfil"), open_profile, primary=True)
    if LIVE:
        b.setEnabled(False)
        b.setToolTip(_("Disponible después de instalar Quantum Linux"))
    top.addWidget(b, alignment=Qt.AlignmentFlag.AlignVCenter)
    cl.addLayout(top)
    lay.addWidget(c)
    lay.addSpacing(10)
    lay.addWidget(label(_("Más apps"), "h2"))
    lay.addWidget(label(_("Elige qué más quieres hacer y Quantum instala todo lo necesario. "
                          "Se abrirá una terminal para que veas el progreso."), "muted"))
    grid = QGridLayout()
    grid.setSpacing(14)
    for i, pack in enumerate(PACKS):
        c, cl = card()
        top = QHBoxLayout()
        top.addWidget(icon(pack["icon"], 40))
        top.addSpacing(6)
        top.addWidget(label(pack["title"], "h2"), 1)
        cl.addLayout(top)
        cl.addWidget(label(pack["desc"], "muted"))
        cl.addWidget(label(pack["apps"], "apps"))
        cl.addStretch()
        b = button(_("Instalar"), lambda _=False, p=pack: install_pack(p))
        if LIVE:
            b.setEnabled(False)
            b.setToolTip(_("Disponible después de instalar Quantum Linux"))
        cl.addWidget(b, alignment=Qt.AlignmentFlag.AlignLeft)
        grid.addWidget(c, i // 2, i % 2)
    lay.addLayout(grid)
    lay.addStretch()
    return w


def choice_row(options, current, on_pick):
    """Fila de botones excluyentes (como un selector segmentado)."""
    row = QHBoxLayout()
    group = QButtonGroup(row)
    for value, text in options:
        b = QPushButton(text)
        b.setObjectName("choice")
        b.setCheckable(True)
        b.setChecked(value == current)
        b.setCursor(Qt.CursorShape.PointingHandCursor)
        b.clicked.connect(lambda _=False, v=value: on_pick(v))
        group.addButton(b)
        row.addWidget(b)
    row.addStretch()
    row._group = group  # mantener la referencia viva
    return row


def timedate(*props):
    """Valores de timedatectl show (NTP, Timezone, LocalRTC…)."""
    try:
        out = subprocess.run(["timedatectl", "show", *[f"-p{p}" for p in props]],
                             capture_output=True, text=True, timeout=5).stdout
    except (OSError, subprocess.SubprocessError):
        return {}
    return dict(l.split("=", 1) for l in out.splitlines() if "=" in l)


def date_time_card(lay):
    """Fecha y hora: automática (internet) o a mano, zona horaria y el arreglo para PCs con Windows."""
    c, cl = card()
    cl.addWidget(label(_("Fecha y hora"), "h2"))
    cl.addWidget(label(_("Con internet la hora se pone sola. Si está mal, revisa la zona horaria o ajústala a mano."), "muted"))
    info = timedate("NTP", "Timezone", "LocalRTC")
    now = label("", "h2")
    status = label("", "muted")

    def tick():
        now.setText(QLocale.system().toString(QDateTime.currentDateTime(), _("dddd d 'de' MMMM 'de' yyyy  ·  HH:mm:ss")).capitalize())
    tick()
    timer = QTimer(now)
    timer.timeout.connect(tick)
    timer.start(1000)
    cl.addWidget(now)

    procs = []

    def run(cmd, ok_text, after=None):
        """Ejecuta timedatectl sin congelar la ventana (puede pedir la contraseña)."""
        p = QProcess(c)
        procs.append(p)
        status.setText(_("Aplicando…"))

        def done(code, _st):
            err = bytes(p.readAllStandardError()).decode(errors="ignore").strip()
            if code == 0:
                status.setText(ok_text)
            elif "authoriz" in err.lower() or "dismiss" in err.lower() or "not authorized" in err.lower():
                status.setText(_("Se canceló (hace falta tu contraseña)."))
            else:
                status.setText(_("No se pudo: ") + (err.splitlines()[-1] if err else _("error desconocido")))
            if after:
                after(code == 0)
            procs.remove(p)
        p.finished.connect(done)
        p.start(cmd[0], cmd[1:])

    # automática o manual
    manual_box = QWidget()
    ml = QHBoxLayout(manual_box)
    ml.setContentsMargins(0, 0, 0, 0)
    edit = QDateTimeEdit(QDateTime.currentDateTime())
    edit.setCalendarPopup(True)
    edit.setDisplayFormat("dd/MM/yyyy  HH:mm")
    ml.addWidget(edit)

    def apply_manual():
        t = edit.dateTime().toString("yyyy-MM-dd HH:mm:00")
        run(["timedatectl", "set-time", t], _("Listo: hora cambiada."))
    ml.addWidget(button(_("Aplicar"), apply_manual, primary=True))
    ml.addStretch()

    def pick_mode(v):
        manual_box.setVisible(v == "manual")
        if v == "manual":
            edit.setDateTime(QDateTime.currentDateTime())
        run(["timedatectl", "set-ntp", "false" if v == "manual" else "true"],
            _("Ahora la cambias tú.") if v == "manual" else _("Listo: la hora se pone sola con internet."))
    cl.addLayout(choice_row([("auto", _("Automática")), ("manual", _("Manual"))],
                            "auto" if info.get("NTP", "yes") == "yes" else "manual", pick_mode))
    manual_box.setVisible(info.get("NTP", "yes") != "yes")
    cl.addWidget(manual_box)

    # zona horaria (con buscador)
    cl.addWidget(label(_("Zona horaria"), "muted"))
    zone = QComboBox()
    zone.setEditable(True)
    zone.setInsertPolicy(QComboBox.InsertPolicy.NoInsert)
    try:
        zones = subprocess.run(["timedatectl", "list-timezones"], capture_output=True, text=True, timeout=5).stdout.split()
    except (OSError, subprocess.SubprocessError):
        zones = []
    cur = info.get("Timezone", "")
    for z in zones:
        zone.addItem(z.replace("_", " "), z)
    if cur in zones:
        zone.setCurrentIndex(zones.index(cur))
    comp = QCompleter([z.replace("_", " ") for z in zones], zone)
    comp.setCaseSensitivity(Qt.CaseSensitivity.CaseInsensitive)
    comp.setFilterMode(Qt.MatchFlag.MatchContains)
    zone.setCompleter(comp)
    zone.setMinimumWidth(320)

    def pick_zone(_idx):
        z = zone.currentData()
        if z and z != timedate("Timezone").get("Timezone"):
            run(["timedatectl", "set-timezone", z], _("Listo: zona horaria {0}.").format(z.replace("_", " ")))
    zone.activated.connect(pick_zone)
    cl.addWidget(zone, alignment=Qt.AlignmentFlag.AlignLeft)

    # PCs con Windows y Linux: Windows guarda la hora local en el reloj del PC y Linux la universal
    win = QCheckBox(_("Uso Windows en este mismo PC (evita que la hora quede corrida al cambiar de sistema)"))
    win.setChecked(info.get("LocalRTC", "no") == "yes")

    def pick_rtc(on):
        run(["timedatectl", "set-local-rtc", "1" if on else "0", "--adjust-system-clock"],
            _("Listo: el reloj del PC usa la hora local, como Windows.") if on else
            _("Listo: el reloj del PC usa la hora universal."),
            lambda ok: win.blockSignals(True) or win.setChecked(on if ok else not on) or win.blockSignals(False))
    win.toggled.connect(pick_rtc)
    cl.addWidget(win)
    cl.addWidget(status)
    if LIVE:
        c.setEnabled(False)
        c.setToolTip(_("Disponible después de instalar Quantum Linux"))
    lay.addWidget(c)


def settings_page():
    w, lay = page(_("Ajustes"), _("Teclado, pantallas, red, sonido y más. Para cambiar cómo se ve tu escritorio, usa Personalizar."))

    # Lo visual vive en Personalizar (Quantum Shell)
    c, cl = card("heroCard")
    top = QHBoxLayout()
    top.addWidget(icon("quantum-personalize", 48))
    top.addSpacing(8)
    col = QVBoxLayout()
    col.addWidget(label(_("Personalizar"), "h2"))
    col.addWidget(label(_("Estilos de un clic, modo claro u oscuro, color de acento, fondo de pantalla, "
                        "barra de tareas, ventanas y animaciones. También con Super + P."), "muted"))
    top.addLayout(col, 1)
    top.addWidget(button(_("Abrir Personalizar"), open_personalize, primary=True))
    cl.addLayout(top)
    lay.addWidget(c)

    # Idioma de Quantum (el shell cambia al instante; las apps, al volver a abrirlas)
    c, cl = card()
    cl.addWidget(label(_("Idioma"), "h2"))
    cl.addWidget(label(_("El idioma de Quantum: la barra, los menús y las apps. Las apps abiertas cambian al volver a abrirlas, y las demás apps del sistema, al volver a iniciar sesión."), "muted"))
    lcombo = QComboBox()
    names = {"es": "Español", "en": "English", "pt": "Português (Brasil)", "fr": "Français", "de": "Deutsch", "it": "Italiano"}
    langs = ["es"] + sorted(f.stem for f in Path(os.environ.get("QUANTUM_I18N", "/usr/share/quantum/i18n")).glob("*.json"))
    lcur = theme_get("ui.language", "") or ""
    lcombo.addItem(_("Automático (el del sistema)"), "")
    for code in langs:
        lcombo.addItem(names.get(code, code), code)
        if code == lcur:
            lcombo.setCurrentIndex(lcombo.count() - 1)
    lcombo.currentIndexChanged.connect(lambda _i: theme_set("ui.language", lcombo.currentData()))
    cl.addWidget(lcombo, alignment=Qt.AlignmentFlag.AlignLeft)
    lay.addWidget(c)

    # Teclado
    c, cl = card()
    cl.addWidget(label(_("Teclado"), "h2"))
    cl.addWidget(label(_("Con varias distribuciones, cambia entre ellas con Alt + Shift."), "muted"))
    combo = QComboBox()
    cur = theme_get("keyboard.layout", "")
    for value, text in KEYBOARDS:
        combo.addItem(text, value)
        if value == cur:
            combo.setCurrentIndex(combo.count() - 1)
    combo.currentIndexChanged.connect(lambda _: theme_set("keyboard.layout", combo.currentData()))
    cl.addWidget(combo, alignment=Qt.AlignmentFlag.AlignLeft)
    lay.addWidget(c)

    # Fecha y hora
    date_time_card(lay)

    # Más ajustes (apps dedicadas)
    lay.addWidget(label(_("Más ajustes"), "h2"))
    tile_grid(lay, [
        ("video-display", _("Pantallas"), _("Enciende y organiza tus pantallas. Elige una frecuencia o una resolución a medida."),
         _("Abrir"), lambda: ResolutionDialog(w).exec()),
        ("network-wireless", _("Red"), _("Wi-Fi, cable, VPN y contraseñas guardadas."),
         _("Abrir"), lambda: launch("nm-connection-editor")),
        ("bluetooth", _("Bluetooth"), _("Vincula audífonos, controles y teclados."),
         _("Abrir"), lambda: launch("blueman-manager")),
        ("audio-volume-high", _("Sonido"), _("Parlantes, micrófono y volumen por app."),
         _("Abrir"), lambda: launch("pavucontrol")),
        ("preferences-desktop-font", _("Apariencia de apps"), _("Fuentes, íconos y cursor de las apps GTK."),
         _("Abrir"), lambda: launch("nwg-look")),
    ])
    lay.addStretch()
    return w


def open_personalize():
    subprocess.Popen(["qs", "-c", "quantum", "ipc", "call", "shell", "personalize"])


def pick_wallpaper(parent):
    path, _sel = QFileDialog.getOpenFileName(parent, _("Elige un fondo de pantalla"), str(HOME / "Imágenes"),
                                          _("Imágenes (*.png *.jpg *.jpeg *.webp)"))
    if path:
        subprocess.Popen(["quantum-theme", "wallpaper", path])


def migrate_card():
    """Pasar desde Windows: abre el asistente que trae lo copiado con «Pasar a Quantum»."""
    c, cl = card()
    row = QHBoxLayout()
    row.addWidget(icon("quantum-migrate", 56))
    row.addSpacing(12)
    col = QVBoxLayout()
    col.addWidget(label(_("Trae tus cosas de Windows"), "h2"))
    col.addWidget(label(_("Tus archivos, tu foto, tu fondo, tus redes Wi-Fi, tus favoritos y hasta tus juegos de Steam. "
                        "Primero copias todo a un pendrive con «Pasar a Quantum» en Windows; después lo conectas aquí."), "muted"))
    row.addLayout(col, 1)
    btns = QVBoxLayout()
    btns.addWidget(button(_("Pasar mis cosas"), lambda: subprocess.Popen(["quantum-migrate"]), primary=True))
    btns.addWidget(button(_("Preparar un pendrive"), lambda: subprocess.Popen(["quantum-migrate", "--preparar"])))
    row.addLayout(btns)
    cl.addLayout(row)
    return c


def windows_page():
    w, lay = page(_("¿Vienes de Windows?"),
                  _("Casi todo tiene un equivalente. Esta es tu guía rápida."))
    if shutil.which("quantum-migrate"):
        lay.addWidget(migrate_card())
    c, cl = card()
    cl.setSpacing(2)
    for ic, win, quantum, keys in WINDOWS_EQUIV:
        row = QHBoxLayout()
        row.setContentsMargins(0, 8, 0, 8)
        row.addWidget(icon(ic, 30))
        row.addSpacing(10)
        left = label(win, "muted")
        left.setMinimumWidth(230)
        row.addWidget(left)
        row.addWidget(label(_("→"), "muted", wrap=False))
        row.addSpacing(6)
        row.addWidget(label(f"<b>{quantum}</b>"), 1)
        if keys:
            row.addWidget(label(keys, "shortcut", wrap=False))
        cl.addLayout(row)
    lay.addWidget(c)

    tips, tl = card()
    tl.addWidget(label(_("Atajos que vas a usar todo el día"), "h2"))
    for keys, text in [
        (_("Windows"), _("Abre el menú de apps. Escribe para buscar y presiona Enter.")),
        (_("Win + A"), _("Centro de control: Wi-Fi, volumen, modo juego y notificaciones.")),
        (_("Win + X"), _("Apagar, reiniciar o cerrar sesión.")),
        (_("Win + L"), _("Bloquear la pantalla.")),
        (_("Win + G"), _("Modo juego: apaga los efectos para tener más FPS.")),
        (_("Super + ."), _("Emojis")),
        (_("Alt + Tab"), _("Cambiar de ventana. Arrastra una ventana a un borde para acoplarla.")),
    ]:
        row = QHBoxLayout()
        row.setContentsMargins(0, 4, 0, 4)
        key = label(keys, "shortcut", wrap=False)
        key.setMinimumWidth(90)
        key.setAlignment(Qt.AlignmentFlag.AlignCenter)
        row.addWidget(key)
        row.addSpacing(12)
        row.addWidget(label(text, "muted"), 1)
        tl.addLayout(row)
    tl.addSpacing(6)
    tl.addWidget(label(_("<b>Puntos de restauración:</b> antes de cada actualización Quantum guarda una copia "
                         "del sistema. Si algo sale mal, elígela en el menú de arranque."), "muted"))
    lay.addWidget(tips)
    lay.addStretch()
    return w


PERF = "/usr/lib/quantum/performance"


def performance_card():
    """Interruptor del modo rendimiento (repos de CachyOS + planificador para juegos)."""
    c, cl = card()
    row = QHBoxLayout()
    row.addWidget(icon("speedometer", 48))
    row.addSpacing(12)
    col = QVBoxLayout()
    col.addWidget(label(_("Modo rendimiento"), "h2"))
    col.addWidget(label(_("Paquetes optimizados para tu procesador (repos de CachyOS) y un planificador "
                        "pensado para juegos. Se puede desactivar cuando quieras."), "muted"))
    state = label("", "apps")
    col.addWidget(state)
    row.addLayout(col, 1)
    btn = button(_("Activar"), lambda: None, primary=True)
    row.addWidget(btn)
    cl.addLayout(row)

    def refresh():
        try:
            out = subprocess.run([PERF, "status"], capture_output=True, text=True, timeout=5).stdout
            st = dict(kv.split("=", 1) for kv in out.split())
        except (OSError, subprocess.SubprocessError, ValueError):
            st = {}
        on = st.get("repo") == "on" or st.get("sched") == "on"
        cpu = {"v4": _("Procesador compatible (x86-64-v4)"), "v3": _("Procesador compatible (x86-64-v3)"),
               "old": _("Tu procesador solo admite el planificador para juegos")}.get(st.get("cpu"), "")
        state.setText((_("Activado · ") if on else _("Desactivado · ")) + cpu)
        btn.setText(_("Desactivar") if on else _("Activar"))
        btn.setProperty("on", on)

    def toggle():
        on = btn.property("on")
        run_in_terminal(_("Modo rendimiento"), f"sudo {PERF} {'disable' if on else 'enable'}")

    btn.clicked.connect(toggle)
    timer = QTimer(c, interval=4000, timeout=refresh)
    timer.start()
    refresh()
    return c


def battery_limit_card():
    thresholds = sorted(Path("/sys/class/power_supply").glob("BAT*/charge_control_end_threshold"))
    if not thresholds:
        return None

    c, cl = card()
    row = QHBoxLayout()
    row.addWidget(icon("battery", 48))
    row.addSpacing(12)
    col = QVBoxLayout()
    col.addWidget(label(_("Cuidar la batería"), "h2"))
    col.addWidget(label(_("Cargar hasta un límite alarga la vida de la batería si pasas mucho tiempo enchufado."), "muted"))
    status = label("", "apps")
    col.addWidget(status)
    row.addLayout(col, 1)

    options = QComboBox(c)
    options.setAccessibleName(_("Límite de carga"))
    for title, limit in [(_("Sin límite (100 %)"), 100), (_("80 %"), 80), (_("60 %"), 60)]:
        options.addItem(title, limit)
    row.addWidget(options)
    cl.addLayout(row)

    def refresh():
        try:
            values = {int(path.read_text().strip()) for path in thresholds}
        except (OSError, ValueError):
            values = set()
        current = next(iter(values)) if len(values) == 1 else None
        if current is not None:
            options.setPlaceholderText(_("Actual: {0} %").format(current))
        elif values:
            options.setPlaceholderText(_("Límites distintos"))
        else:
            options.setPlaceholderText(_("Umbral no disponible"))
        options.setCurrentIndex(options.findData(current) if current is not None else -1)

    process = QProcess(c)

    def finished(code):
        refresh()
        options.setEnabled(True)
        if code == 0:
            status.setText(_("Límite de carga actualizado."))
        elif code in (126, 127):
            status.setText(_("No se autorizó el cambio."))
        else:
            status.setText(_("No se pudo cambiar el límite de carga."))

    def apply(index):
        options.setEnabled(False)
        status.setText(_("Aplicando…"))
        process.start("pkexec", ["/usr/lib/quantum/battery-limit", str(options.itemData(index))])

    process.finished.connect(lambda code, _exit_status: finished(code))
    process.errorOccurred.connect(
        lambda error: finished(-1) if error == QProcess.ProcessError.FailedToStart else None
    )
    options.activated.connect(apply)
    refresh()
    return c


def system_page():
    w, lay = page(_("Sistema"), _("Mantenimiento en un clic."))
    lay.addWidget(performance_card())
    battery = battery_limit_card()
    if battery is not None:
        lay.addWidget(battery)
    tile_grid(lay, [
        ("quantum-salud", _("Quantum Salud"), _("Revisa tu PC y arregla los problemas más comunes sin comandos."),
         _("Abrir"), lambda: launch("quantum-salud")),
        ("system-software-update", _("Actualizar todo"), _("Sistema, drivers y apps de Flathub."),
         _("Actualizar"), update_system),
        ("document-revert", _("Puntos de restauración"), _("Mira las copias guardadas del sistema."),
         _("Ver"), lambda: run_in_terminal(_("Puntos de restauración"), "sudo snapper -c root list")),
        ("network-server", _("Servidores más rápidos"), _("Busca los espejos de descarga más rápidos para ti."),
         _("Buscar"), lambda: run_in_terminal(
             _("Espejos más rápidos"),
             "sudo reflector --latest 20 --protocol https --sort rate "
             "--save /etc/pacman.d/mirrorlist && echo " + shlex.quote(_("Espejos actualizados")))),
        ("edit-clear-all", _("Liberar espacio"), _("Borra paquetes viejos de la caché."),
         _("Limpiar"), lambda: run_in_terminal(
             _("Liberar espacio"), "sudo paccache -rk1 && sudo paccache -ruk0 && flatpak uninstall --unused -y")),
        ("security-high", _("Antivirus"), _("Analiza tus descargas, escritorio y documentos en busca de virus (ClamAV)."),
         _("Analizar"), lambda: run_in_terminal(_("Antivirus"), "/usr/lib/quantum/antivirus")),
        ("quantum-drivers", _("Drivers"), _("Revisa tu tarjeta gráfica e instala el driver de NVIDIA con un clic."),
         _("Abrir"), lambda: launch("quantum-drivers")),
        ("utilities-system-monitor", _("Mi PC"), _("Procesador, gráfica, memoria y uso en tiempo real."),
         _("Abrir"), lambda: launch("missioncenter")),
        ("utilities-terminal", _("Información del sistema"), _("Un resumen bonito para compartir tu escritorio."),
         _("Mostrar"), lambda: run_in_terminal(_("Quantum Linux"), "fastfetch")),
    ], live_disabled=True)
    lay.addStretch()
    return w



def novedades_page():
    w, lay = page(_("Novedades"), _("Lo nuevo de Quantum Linux 3.0 «Quásar»."))
    releases = [
        (_("3.0 · Shade, Beer, Actualizaciones y un fondo que absorbe la luz"), [
            # el kernel CachyOS llega con el ISO de la 3.0; quien actualiza desde la 2.x sigue con el de siempre
            *([("speed", "preferences-system", _("Kernel CachyOS"),
             _("Quantum arranca con el kernel de CachyOS, afinado para juegos y para que el escritorio responda rápido. El de siempre queda de respaldo en el menú de arranque."), None)]
              if Path("/boot/vmlinuz-linux-cachyos").exists() else []),
            ("auto_awesome", "quantum-shade", _("Shade, la IA de Quantum"),
             _("Reemplaza a Quarki. Oxygen para el día a día y Titanium para ayudarte con el PC. Corre en tu equipo, sin internet."),
             ("quantum-shade",)),
            ("sports_bar", "beer", _("Beer, nuestro Wine"),
             _("Abre programas de Windows (.exe) con doble clic, sin configurar nada."), None),
            ("system_update_alt", "quantum-actualizaciones", _("Actualizaciones"),
             _("Una ventana nueva para actualizar: ves qué llega, las novedades de Quantum y en qué etapa va."), ("quantum-actualizaciones",)),
            ("sports_esports", "foton", _("Fotón renovado"),
             _("Tu biblioteca de juegos con un diseño nuevo, más grande y más rápido de recorrer."), ("foton",)),
            ("storefront", "quantum-store", _("Quantum Store renovada"),
             _("Encuentra apps por lo que quieres hacer, no solo por su nombre."), ("quantum-store",)),
            ("wallpaper", "preferences-desktop-wallpaper", _("Fondo Quásar"),
             _("Un agujero negro rojo que curva la luz a su alrededor."),
             ("qs", "-c", "quantum", "ipc", "call", "shell", "personalizePage", "colors")),
        ]),
        (_("2.8 · Un regalo de Navidad: nieve, Wi-Fi sin enredos y un escritorio más estable"), [
            ("ac_unit", "weather-snow", _("Modo Navidad"),
             _("Nieve suave sobre tu fondo hasta el 6 de enero, detrás de tus ventanas y nunca encima de tus juegos."),
             ("qs", "-c", "quantum", "ipc", "call", "shell", "personalizePage", "desktop")),
            ("wifi_password", "network-wireless", _("Wi-Fi sin enredos"),
             _("Si cambiaste la contraseña de tu red, Quantum te la vuelve a pedir. Con clic derecho en una red guardada la cambias."), None),
            ("fullscreen", "view-fullscreen", _("Pantalla completa que se queda"),
             _("Los videos y F11 ya no se salen solos, y el aviso de reinicio espera a que termines de jugar."), None),
            ("notifications", "preferences-desktop-notification", _("Campana de notificaciones"),
             _("Ahora abre tus notificaciones en todas las barras."), None),
            ("redeem", "package-x-generic", _("Novedades de regalo"),
             _("Cada actualización llega envuelta. Esta también."), None),
            ("verified", "security-high", _("Más estable"),
             _("El escritorio ya no parpadea al cambiar ajustes seguidos. Cryogenic se retiró y se quita solo al actualizar."), None),
        ]),
        (_("2.7 · Más estable, más liviano y tres ayudas nuevas"), [
            ("monitor", "video-display", _("Pantallas más confiables"),
             _("Tus monitores recuerdan su resolución y frecuencia, y el segundo monitor se extiende a la derecha."), None),
            ("print", "printer", _("Impresoras"),
             _("Agrega tu impresora, elige la principal e imprime una prueba."),
             ("qs", "-c", "quantum", "ipc", "call", "shell", "personalizePage", "printers")),
            ("mood", "face-smile", _("Panel de emojis"),
             _("Presiona Super + . en cualquier app para buscar y escribir emojis."), None),
            ("dark_mode", "weather-clear-night", _("Centro Quantum oscuro"),
             _("El Centro sigue el modo claro u oscuro de tu escritorio."), None),
            ("sports_esports", "applications-games", _("Juegos a pantalla completa"),
             _("La barra y el dock se esconden en los juegos y videos a pantalla completa, también sin bordes."), None),
            ("battery_saver", "battery", _("Gasta menos"),
             _("Fondo fijo de fábrica, fondos animados que se pausan con batería y Quarki que usa menos procesador."), None),
        ]),
        (_("2.0.3 · Tu celular, tu PC y los estilos de la comunidad"), [
            ("smartphone", "smartphone", _("Quantum Link"),
             _("Conecta tu celular: sus notificaciones en el PC, archivos de ida y vuelta, copiar y pegar entre los dos y hacerlo sonar."),
             "quantum-link"),
            ("palette", "applications-graphics", _("Galería de estilos"),
             _("Estilos creados por la comunidad: aplícalos con un clic o comparte el tuyo. En Personalizar → Estilos."), None),
            ("health_and_safety", "security-high", _("Quantum Salud"),
             _("Revisa tu PC y arregla los problemas más comunes sin comandos. También te dice qué ocupa espacio."),
             "quantum-salud"),
            ("drag_pan", "transform-move", _("Arrastrar y soltar"),
             _("Lleva archivos de Archivos al escritorio y del escritorio a cualquier app, a una carpeta o a la Papelera."), None),
            ("speed", "speedometer", _("Escritorio más liviano"),
             _("Nimbus, Caelestial y Serpantium gastan hasta 8 veces menos procesador cuando no haces nada."), None),
            ("terminal", "utilities-terminal", _("Íconos de los .exe"),
             _("Los programas de Windows muestran su propio ícono en Archivos y en el escritorio."), None),
        ]),
        (_("2.0 · Esto es lo nuevo"), [
            ("android", "android", _("Andrómeda"),
             _("Tus apps y juegos de Android en el PC: desde Explorar, con Aurora Store o con doble clic en un .apk."), None),
            ("widgets", "preferences-desktop", _("Widgets en el escritorio"),
             _("Reloj, clima, notas y uso del PC sobre tu fondo. Agrégalos con clic derecho en el escritorio."), None),
            ("sports_esports", "applications-games", _("Controles en Fotón"),
             _("Prueba los botones y la vibración de tu control y mira cuánta batería le queda."), None),
            ("self_improvement", "preferences-system", _("Modos"),
             _("Relajación, Concentración, Noche o los tuyos: cambian varias cosas a la vez, como en el celular."), None),
            ("security", "security-high", _("Antivirus"),
             _("Analiza tus descargas y documentos desde Centro Quantum → Sistema."), None),
            ("lock_clock", "system-lock-screen", _("Bloqueo automático"),
             _("Elige a los cuántos minutos se bloquea el PC y se apaga la pantalla."), None),
        ]),
    ]
    has_symbols = SYMBOLS in QFontDatabase.families()
    for heading, features in releases:
        lay.addWidget(label(heading, "h2"))
        grid = QGridLayout()
        grid.setSpacing(14)
        for col in range(2):
            grid.setColumnStretch(col, 1)
        for i, (symbol, fallback, title, desc, command) in enumerate(features):
            tile, content = card()
            if has_symbols:
                glyph = label(symbol, "featureGlyph", wrap=False)
                glyph.setFixedSize(28, 32)
            else:
                glyph = icon(fallback, 28)
            content.addWidget(glyph)
            content.addWidget(label(title, "featureTitle"))
            content.addWidget(label(desc, "muted"))
            content.addStretch()
            if command:
                content.addWidget(button(_("Abrir"), lambda checked=False, cmd=command: launch(*cmd) if isinstance(cmd, tuple) else launch(cmd)),
                                  alignment=Qt.AlignmentFlag.AlignLeft)
            grid.addWidget(tile, i // 2, i % 2)
        lay.addLayout(grid)
    lay.addStretch()
    return w


def identity_row(image, title, subtitle):
    row = QHBoxLayout()
    row.setSpacing(22)
    row.addWidget(image)
    titles = QVBoxLayout()
    titles.setAlignment(Qt.AlignmentFlag.AlignVCenter)
    titles.setSpacing(4)
    titles.addWidget(label(title, "h1"))
    titles.addWidget(label(subtitle, "accent"))
    row.addLayout(titles, 1)
    return row


def system_facts():
    missing = _("—")
    kernel = cpu = memory = installed = missing
    try:
        kernel = platform.release() or missing
    except OSError:
        pass
    try:
        with Path("/proc/cpuinfo").open() as source:
            for line in source:
                key, _separator, value = line.partition(":")
                if key.strip() == "model name" and value.strip():
                    cpu = value.strip()[:40]
                    break
    except (OSError, ValueError):
        pass
    try:
        with Path("/proc/meminfo").open() as source:
            for line in source:
                if line.startswith("MemTotal:"):
                    memory = _("{0:.1f} GB").format(int(line.split()[1]) / 1024 ** 2)
                    break
    except (OSError, ValueError, IndexError):
        pass
    try:
        with Path("/var/log/pacman.log").open() as source:
            match = re.match(r"^\[(\d{4}-\d{2}-\d{2})", source.readline())
        if match:
            date = QDate.fromString(match[1], Qt.DateFormat.ISODate)
            if date.isValid():
                installed = date.toString("dd-MM-yyyy")
    except (OSError, ValueError):
        pass
    return [
        (_("Base"), _("Arch Linux")), (_("Escritorio"), _("Wayfire + Quantum Shell")),
        (_("Núcleo"), kernel), (_("Procesador"), cpu), (_("Memoria"), memory),
        (_("Instalado"), installed),
    ]


def quantum_page():
    w, lay = page(None, None)
    lay.addLayout(identity_row(icon(str(LOGOS / "quantum-mark.png"), 96), _("Quantum Linux"),
                               _("Versión 3.0 «Quásar»")))
    lay.addWidget(label(_("Una distro basada en Arch Linux para quienes vienen de Windows y para jugar. "
                          "Todo en español, con escritorio propio. Como Windows, pero mejor. Hecho con la comunidad."), "lead"))
    grid = QGridLayout()
    grid.setSpacing(14)
    for col in range(2):
        grid.setColumnStretch(col, 1)
    for i, (title, value) in enumerate(system_facts()):
        tile, content = card()
        content.addWidget(label(title.upper(), "tag"))
        content.addWidget(label(value, "factValue"))
        grid.addWidget(tile, i // 2, i % 2)
    lay.addLayout(grid)
    lay.addWidget(label(_("Construido sobre software libre"), "h2"))
    lay.addWidget(label(" · ".join(OPEN_SOURCE), "muted"))
    lay.addStretch()
    return w


class Avatar(QWidget):
    def __init__(self, source, name, size, ring=0):
        super().__init__()
        self.setFixedSize(size, size)
        self.initial = name[:1].upper()
        self.ring = ring
        self.picture = QPixmap(source) if source.startswith("/") else QPixmap()
        if not self.picture.isNull():
            diameter = size - ring * 2
            self.picture = self.picture.scaled(diameter, diameter, Qt.AspectRatioMode.KeepAspectRatioByExpanding,
                                               Qt.TransformationMode.SmoothTransformation)

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QColor(PAL.AZ))
        painter.drawEllipse(QRectF(self.rect()))
        if self.picture.isNull():
            painter.setFont(pixel_font("Inter", 34, QFont.Weight.ExtraBold))
            painter.setPen(QColor(PAL.INK))
            painter.drawText(self.rect(), Qt.AlignmentFlag.AlignCenter, self.initial)
        else:
            clip = QPainterPath()
            clip.addEllipse(QRectF(self.rect()).adjusted(self.ring, self.ring, -self.ring, -self.ring))
            painter.setClipPath(clip)
            painter.drawPixmap((self.width() - self.picture.width()) // 2,
                               (self.height() - self.picture.height()) // 2, self.picture)


def pixel_font(family, size, weight=QFont.Weight.Normal):
    font = QFont(family)
    font.setPixelSize(size)
    font.setWeight(weight)
    return font


def about_me_page():
    w, lay = page(None, None)
    lay.addLayout(identity_row(Avatar(str(SHARE / "credits" / "telmo.png"), _("Telmo"), 140, ring=6),
                               _("Hola, soy Telmo"), _("Creador de Quantum Linux")))
    lay.addWidget(label(_("Hago Quantum para que pasarse de Windows sea fácil y para jugar sin complicarse. "
                          "Lo construyo en mi tiempo libre, junto a la comunidad que lo prueba y lo mejora cada semana. "
                          "Si te gusta, compártelo: eso ayuda muchísimo."), "lead"))
    row = QHBoxLayout()
    row.setSpacing(14)
    for title, value, url in [
        (_("TikTok"), _("@quantum.os"), "https://www.tiktok.com/@quantum.os"),
        (_("Discord"), _("discord.gg/cKzypYQsM"), "https://discord.gg/cKzypYQsM"),
        (_("Web"), _("quantumlinux-arch.github.io"), "https://quantumlinux-arch.github.io"),
    ]:
        tile = button("", lambda checked=False, link=url: open_url(link))
        tile.setObjectName("linkCard")
        tile.setAccessibleName(f"{title} · {value}")
        tile.setMinimumHeight(78)
        content = QVBoxLayout(tile)
        content.setContentsMargins(14, 12, 14, 12)
        content.setSpacing(4)
        for field in (label(title.upper(), "tag"), label(value, "apps")):
            field.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
            content.addWidget(field)
        row.addWidget(tile, 1)
    lay.addLayout(row)
    aside = label(_("Y Beatrice vigila esta página desde la foto… supongo."), "muted")
    aside.setStyleSheet("font-style: italic;")
    lay.addWidget(aside)
    lay.addStretch()
    return w


class SupportImage(QWidget):
    def __init__(self, picture):
        super().__init__()
        self.picture = picture
        self.setMaximumWidth(760)
        policy = self.sizePolicy()
        policy.setHeightForWidth(True)
        self.setSizePolicy(policy)

    def heightForWidth(self, width):
        return round(width * self.picture.height() / self.picture.width())

    def sizeHint(self):
        return QSize(760, self.heightForWidth(760))

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHints(QPainter.RenderHint.Antialiasing | QPainter.RenderHint.SmoothPixmapTransform)
        rect = QRectF(0, 0, self.width(), self.heightForWidth(self.width()))
        clip = QPainterPath()
        clip.addRoundedRect(rect, 22, 22)
        painter.setClipPath(clip)
        painter.drawPixmap(rect, self.picture, QRectF(self.picture.rect()))


def support_page():
    w, lay = page(_("Apóyanos"), _("Quantum es gratis y siempre lo será. Si quieres ayudar a que siga creciendo, "
                                  "puedes invitarme un café en Ko-fi."))
    picture = QPixmap(str(SHARE / "credits" / "kofi.png"))
    if not picture.isNull():
        lay.addWidget(SupportImage(picture))
    row = QHBoxLayout()
    row.setSpacing(16)
    row.addWidget(button(_("Invítame un café en Ko-fi"), lambda: open_url("https://ko-fi.com/quantumlinux"), primary=True))
    row.addWidget(label(_("ko-fi.com/quantumlinux"), "accent"))
    row.addStretch()
    lay.addLayout(row)
    lay.addWidget(label(_("Otras formas de ayudar: compartir Quantum, reportar errores desde Ayuda y sugerencias "
                          "o crear estilos para la Galería."), "muted"))
    lay.addStretch()
    return w


# Quienes hacen Quantum. Los nombres se completan cuando cada colaborador lo autorice.
CREDITS = [
    # la foto es Beatrice (Re:Zero), su personaje favorito; de ahí el «supongo»
    (str(SHARE / "credits" / "telmo.png"), _("Telmo"), _("Creador del proyecto"),
     _("Idea, diseño y desarrollo de Quantum Linux… supongo.")),
    (str(SHARE / "credits" / "lauty.png"), _("Lauty"), _("Multiusos"),
     _("Primer colaborador oficial. Creó el Discord de Quantum (discord.gg/cKzypYQsM) y ayuda en todo lo que haga falta.")),
    (str(SHARE / "credits" / "naoko.png"), _("Naoko"), _("Soporte y comunidad"),
     _("Ayuda en el servidor de Discord: responde dudas, atiende los tickets y acompaña a quienes llegan a Quantum.")),
    ("network-server", _("Yzz"), _("Dev del servidor"),
     _("Mejoró el servidor de Discord de Quantum con su experiencia y lo dejó mucho más ordenado y profesional.")),
    (str(SHARE / "credits" / "interactive-proyects.png"), _("Interactive proyects"), _("Diseño web y Aurora"),
     _("Mejoró la página web de Quantum y adaptó MacShell a Quantum: así nació Aurora, el quinto estilo del escritorio.")),
    ("preferences-desktop", _("0-ss"), _("Creó MacShell"),
     _("Creador de MacShell, la base de Aurora. Gracias por compartirlo con licencia libre (github.com/0-ss/MacShell).")),
    (str(SHARE / "credits" / "ilyamiro.png"), _("ilyamiro"), _("Inspiró Serpantium"),
     _("Creador de Serpantinum, el escritorio que inspiró a Serpantium. Gracias por compartir tu trabajo (@ilyamiro.dev).")),
]
OPEN_SOURCE = [_("Arch Linux"), _("Wayfire"), _("Quickshell"), _("Calamares"), "matugen", _("Papirus"),
               _("Material Symbols"), _("Inter"), _("CachyOS")]


def credits_page():
    w, lay = page(_("Créditos"), _("Quantum Linux existe gracias a estas personas. Hecho con la comunidad."))
    grid = QGridLayout()
    grid.setSpacing(14)
    for col in range(3):
        grid.setColumnStretch(col, 1)
    for i, (ic, name, role, desc) in enumerate(CREDITS):
        tile, content = card("creditCard")
        centered = Qt.AlignmentFlag.AlignHCenter
        content.addWidget(Avatar(ic, name, 88), alignment=centered)
        for text, style in ((name, "creditName"), (role, "creditRole"), (desc, "creditBio")):
            field = label(text, style)
            field.setAlignment(centered)
            content.addWidget(field)
        content.addStretch()
        grid.addWidget(tile, i // 3, i % 3)
    lay.addLayout(grid)
    lay.addWidget(label(_("Y a todos los que comentan, prueban y comparten: cada idea ayuda a decidir "
                        "qué llega en la próxima versión."), "lead"))
    # un guiño: el personaje favorito de quien creó Quantum
    lay.addWidget(label(_("Y a Beatrice, que vigila estos créditos desde la foto de Telmo… supongo."), "muted"))
    lay.addSpacing(8)
    lay.addWidget(label(_("Construido sobre software libre"), "h2"))
    lay.addWidget(label(" · ".join(OPEN_SOURCE), "muted"))
    lay.addStretch()
    return w


def community_page():
    w, lay = page(_("Comunidad"),
                  _("Quantum Linux es libre y lo hacemos entre todos. Pregunta, reporta errores o comparte tu escritorio."))
    links = [
        ("discord", _("Discord"), _("Pregunta, ayuda a otros, comparte tus estilos y colabora con el proyecto."),
         "https://discord.gg/cKzypYQsM"),
        ("web-browser", _("Página web"), _("Novedades, capturas y descargas."), "https://quantumlinux-arch.github.io"),
        ("github", _("GitHub"), _("Código, errores y sugerencias."), "https://github.com/QuantumLinux-arch"),
        ("tiktok", _("TikTok"), _("El diario de cómo se crea Quantum: @quantum.os"), "https://www.tiktok.com/@quantum.os"),
        ("help-browser", _("Wiki de Arch"), _("La documentación más completa de Linux (Quantum se basa en Arch)."),
         "https://wiki.archlinux.org/title/Main_page_(Espa%C3%B1ol)"),
        ("applications-games", _("ProtonDB"), _("Revisa qué tan bien corre un juego antes de comprarlo."),
         "https://www.protondb.com"),
    ]
    # Ayuda y sugerencias: lo lee directamente quien hace Quantum
    c, cl = card("heroCard")
    row = QHBoxLayout()
    row.addWidget(icon("quantum-ayuda", 48))
    row.addSpacing(10)
    col = QVBoxLayout()
    col.addWidget(label(_("Ayuda y sugerencias"), "h2"))
    col.addWidget(label(_("¿Algo no funciona o tienes una idea? Cuéntanos: lo lee directamente quien hace Quantum."), "muted"))
    row.addLayout(col, 1)
    row.addWidget(button(_("Reportar un problema"), lambda _=False: launch("quantum-ayuda", "--problema")))
    row.addWidget(button(_("Enviar una idea"), lambda _=False: launch("quantum-ayuda", "--sugerencia")))
    cl.addLayout(row)
    lay.addWidget(c)
    for ic, title, desc, url in links:
        c, cl = card()
        row = QHBoxLayout()
        row.addWidget(icon(ic, 40))
        row.addSpacing(10)
        col = QVBoxLayout()
        col.addWidget(label(title, "h2"))
        col.addWidget(label(desc, "muted"))
        row.addLayout(col, 1)
        row.addWidget(button(_("Abrir"), lambda _=False, u=url: open_url(u)))
        cl.addLayout(row)
        lay.addWidget(c)
    lay.addStretch()
    return w


# ------------------------------------------------------------------ acciones

def update_system():
    # quantum-update muestra qué cambia (primero las mejoras de Quantum) y avisa a la barra
    launch("quantum-update")


def install_pack(pack):
    run_in_terminal(_("Instalando: {0}").format(pack['title']), pack_command(pack))


# ------------------------------------------------- apps elegidas al instalar
# El instalador deja en PENDING_APPS las apps de «Tus apps» que no se instalaron
# durante la instalación (porque eligieron «Al primer inicio» o no había internet).
PENDING_APPS = Path(os.environ.get("QUANTUM_PENDING_APPS", "/var/lib/quantum/pending-apps"))
APPS_DONE = STATE / "apps-done"
APP_ICONS = SHARE / "app-icons"   # íconos de Flathub de las apps del instalador


AI_PENDING = Path(os.environ.get("QUANTUM_AI_PENDING", "/var/lib/quantum/ai-model"))
QUARKI_COMMAND = ("python3", "-m", "quantum_store.quarki")
AI_STATUS_TIMEOUT = 5
AI_NAMES = {"shade-oxygen": "Shade Oxygen", "shade-titanium": "Shade Titanium"}


def quarki_pythonpath():
    return os.environ.get("QUANTUM_STORE_SRC") or "/usr/lib/quantum-store"


def ai_model_present(model):
    try:
        result = subprocess.run([*QUARKI_COMMAND, "ai-status", model],
                                env={**os.environ, "PYTHONPATH": quarki_pythonpath()},
                                capture_output=True, timeout=AI_STATUS_TIMEOUT)
    except (OSError, subprocess.TimeoutExpired):
        return False
    return result.returncode == 0


def pending_apps():
    try:
        rows = [l.split("\t", 1) for l in PENDING_APPS.read_text().splitlines() if l.strip()]
    except OSError:
        rows = []
    # Shade: un modelo por línea (en el instalador se pueden elegir los dos)
    try:
        models = [m for m in AI_PENDING.read_text().split() if re.fullmatch(r"[a-z0-9._:-]+", m)]
    except OSError:
        models = []
    for model in dict.fromkeys(models):
        rows.append(["ai:" + model, AI_NAMES.get(model, _("Shade, la IA de Quantum"))])
    done = set(APPS_DONE.read_text().split()) if APPS_DONE.exists() else set()
    # los modelos se revisan a la vez (cada revisión puede tardar hasta AI_STATUS_TIMEOUT)
    ai_ids = [r[0][3:] for r in rows if r[0].startswith("ai:")]
    present = {}
    if ai_ids:
        from concurrent.futures import ThreadPoolExecutor
        with ThreadPoolExecutor(len(ai_ids)) as pool:
            present = dict(zip(ai_ids, pool.map(ai_model_present, ai_ids)))
    pending = []
    for row in rows:
        app_id = row[0]
        installed = present.get(app_id[3:], False) if app_id.startswith("ai:") else app_id in done
        if not installed:
            pending.append((app_id, row[1] if len(row) > 1 else app_id))
    return pending


class ResolutionDialog(QDialog):
    """Ajustes de salidas Wayland con confirmación antes de guardar un cambio de modo."""

    COMMON = [(1920, 1080), (1680, 1050), (1600, 900), (1440, 1080), (1440, 900), (1366, 768),
              (1280, 1024), (1280, 720), (1024, 768), (1024, 576), (960, 540), (856, 480)]
    WAIT = 20

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle(_("Pantallas"))
        self.setMinimumWidth(560)
        self.outputs = []
        self.preview_lock = None
        self.prev = None                 # (salida, args de wlr-randr para volver)
        self.left = 0
        lay = QVBoxLayout(self)
        lay.setContentsMargins(28, 26, 28, 24)
        lay.setSpacing(12)
        lay.addWidget(label(_("Pantallas"), "h1"))
        self.lead = label(_("Elige un modo de tu pantalla o escribe una resolución y frecuencia a medida. "
                            "Tienes 20 segundos para confirmar cada cambio de modo."), "lead")
        lay.addWidget(self.lead)
        c, cl = card()
        self.form = c
        cl.setSpacing(10)
        self.out = QComboBox()
        cl.addWidget(label(_("Pantalla"), "h2"))
        cl.addWidget(self.out)
        tools = QHBoxLayout()
        self.btn_extend = button(_("Extender a la derecha"), self.extend)
        tools.addWidget(self.btn_extend)
        tools.addWidget(button(_("Actualizar lista"), self.refresh_outputs))
        tools.addWidget(button(_("Organizar pantallas"), lambda: launch("quantum-displays")))
        cl.addLayout(tools)
        cl.addWidget(label(_("Resolución"), "h2"))
        self.res = QComboBox()
        self.res.setEditable(True)
        cl.addWidget(self.res)
        cl.addWidget(label(_("Frecuencia (Hz)"), "h2"))
        self.hz = QComboBox()
        self.hz.setEditable(True)
        cl.addWidget(self.hz)
        lay.addWidget(c)
        self.info = label("", "muted")
        lay.addWidget(self.info)
        row = QHBoxLayout()
        row.addStretch()
        self.btn_close = button(_("Cerrar"), self.reject)
        self.btn_apply = button(_("Aplicar"), self.apply, primary=True)
        self.btn_revert = button(_("Volver a la anterior"), self.revert)
        self.btn_keep = button(_("Mantener"), self.keep, primary=True)
        for b in (self.btn_close, self.btn_revert, self.btn_apply, self.btn_keep):
            row.addWidget(b)
        lay.addLayout(row)
        self.timer = QTimer(self)
        self.timer.setInterval(1000)
        self.timer.timeout.connect(self.tick)
        self.confirming(False)
        self.out.currentIndexChanged.connect(self.load_modes)
        self.res.currentTextChanged.connect(self.load_rates)
        self.refresh_outputs()

    @staticmethod
    def command(*args):
        return subprocess.run(args, capture_output=True, text=True, timeout=6, check=True).stdout

    @classmethod
    def read_outputs(cls):
        try:
            data = json.loads(cls.command("wlr-randr", "--json"))
            return [o for o in data if o.get("name") and o["name"] != "NOOP-1"] if isinstance(data, list) else []
        except (OSError, subprocess.SubprocessError, ValueError):
            return []

    @staticmethod
    def modes(output):
        return [(m["width"], m["height"], round(float(m.get("refresh") or 0) * 1000), m.get("current", False))
                for m in output.get("modes", [])]

    @staticmethod
    def mode_arg(width, height, mhz):
        return f"{width}x{height}" + (f"@{mhz / 1000:.3f}Hz" if mhz else "")

    def selected_output(self):
        name = self.out.currentData()
        return next((o for o in self.outputs if o["name"] == name), None)

    def refresh_outputs(self):
        name = self.out.currentData()
        self.outputs = self.read_outputs()
        self.out.blockSignals(True)
        self.out.clear()
        for o in self.outputs:
            desc = (o.get("description") or o["name"]).strip()
            suffix = "" if o.get("enabled", True) else _(" (apagada)")
            self.out.addItem(f"{o['name']} · {desc[:40]}{suffix}", o["name"])
        index = self.out.findData(name)
        self.out.setCurrentIndex(index if index >= 0 else 0)
        self.out.blockSignals(False)
        self.load_modes()
        if not self.outputs:
            self.info.setText(_("No se encontraron pantallas conectadas."))

    def load_modes(self):
        output = self.selected_output()
        enabled = bool(output and output.get("enabled", True))
        self.btn_extend.setEnabled(bool(output))
        self.btn_extend.setText(_("Extender a la derecha") if enabled else _("Encender y extender"))
        self.btn_apply.setEnabled(enabled)
        self.res.setEnabled(enabled)
        self.hz.setEnabled(enabled)
        modes = self.modes(output or {})
        sizes = list(dict.fromkeys([(w, h) for w, h, _, _ in modes] + self.COMMON))
        self.res.blockSignals(True)
        self.res.clear()
        self.res.addItems([f"{w}x{h}" for w, h in sizes])
        current = next((f"{w}x{h}" for w, h, _, active in modes if active), None)
        if current:
            self.res.setCurrentText(current)
        self.res.blockSignals(False)
        self.load_rates()

    def load_rates(self):
        modes = self.modes(self.selected_output() or {})
        rates = {rate for w, h, rate, _ in modes if rate and f"{w}x{h}" == self.res.currentText()}
        current = next((rate for w, h, rate, active in modes
                        if rate and active and f"{w}x{h}" == self.res.currentText()), None)
        self.hz.clear()
        self.hz.addItems([f"{r / 1000:.3f}".rstrip("0").rstrip(".") for r in sorted(rates or {60000}, reverse=True)])
        if current:
            self.hz.setCurrentText(f"{current / 1000:.3f}".rstrip("0").rstrip("."))

    def extend(self):
        name = self.out.currentData()
        if not name:
            return
        try:
            self.command("quantum-theme", "extend-output", name)
        except (OSError, subprocess.SubprocessError):
            self.info.setText(_("No se pudo extender esa pantalla. Actualiza la lista y vuelve a intentarlo."))
        else:
            self.refresh_outputs()
            self.info.setText(_("Se guardó la posición de la pantalla."))

    def confirming(self, on):
        # al confirmar, la ventana se achica a un aviso chico, centrado y al frente: con una resolución baja
        # (p. ej. 1000x555) la ventana entera no cabía y el botón «Mantener» quedaba fuera de la pantalla,
        # así que no se podía confirmar y a los 15 s volvía sola a la anterior (reportes #38 y #45)
        self.lead.setVisible(not on)
        self.form.setVisible(not on)
        self.btn_keep.setDefault(on)
        self.btn_apply.setDefault(not on)
        if on:
            self.setMinimumWidth(0)
            QTimer.singleShot(150, self.compact)
        else:
            self.setMinimumWidth(560)
            QTimer.singleShot(0, self.adjustSize)
        self.btn_apply.setVisible(not on)
        self.btn_close.setVisible(not on)
        self.btn_keep.setVisible(on)
        self.btn_revert.setVisible(on)
        self.out.setEnabled(not on)
        self.res.setEnabled(not on)
        self.hz.setEnabled(not on)

    def apply(self):
        size = re.fullmatch(r"\s*(\d{3,5})\s*[xX×]\s*(\d{3,5})\s*", self.res.currentText())
        rate = self.hz.currentText().strip().replace(",", ".")
        if not size or not re.fullmatch(r"\d{1,3}(?:\.\d{1,3})?", rate):
            self.info.setText(_("Escribe una resolución como 1440x1080 y una frecuencia en Hz."))
            return
        w, h = map(int, size.groups())
        mhz = round(float(rate) * 1000)
        name = self.out.currentData()
        output = next((o for o in self.read_outputs() if o["name"] == name and o.get("enabled", True)), None)
        if output is None:
            self.refresh_outputs()
            self.info.setText(_("La pantalla ya no está activa."))
            return
        modes = self.modes(output)
        old = next((self.mode_arg(a, b, r) for a, b, r, active in modes if active), None)
        if old is None:
            self.info.setText(_("No se pudo leer el modo actual para restaurarlo si falla la prueba."))
            return
        announced = any((w, h, mhz) == m[:3] for m in modes)
        if not announced and w % 8:
            self.info.setText(_("Para un modo a medida, el ancho debe ser múltiplo de 8."))
            return
        try:
            STATE.mkdir(parents=True, exist_ok=True)
            self.preview_lock = (STATE / "outputs-preview.lock").open("a")
            fcntl.flock(self.preview_lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
            mode = self.mode_arg(w, h, mhz)
            option = "--mode"
            if not announced:
                mode = self.command("quantum-theme", "register-mode", name, str(w), str(h), rate).strip()
                # Wayfire ya tiene la modeline aunque el cliente todavía no la vea en su lista.
                option = "--custom-mode"
            self.prev = (name, old)
            self.command("wlr-randr", "--output", name, option, mode)
            if self.active_mode(name) != mode:
                raise ValueError("el modo solicitado no quedó activo")
        except (OSError, subprocess.SubprocessError, ValueError):
            restored = self.restore()
            self.info.setText(_("La pantalla no aceptó ese modo.") if restored
                              else _("La pantalla no aceptó ese modo y no se pudo restaurar el anterior."))
            return
        self.chosen = (name, mode)
        self.left = self.WAIT
        self.confirming(True)
        self.tick()
        self.timer.start()

    def active_mode(self, name):
        output = next((o for o in self.read_outputs() if o["name"] == name and o.get("enabled", True)), {})
        return next((self.mode_arg(w, h, r) for w, h, r, active in self.modes(output) if active), None)

    def release_preview(self):
        if self.preview_lock is not None:
            self.preview_lock.close()
            self.preview_lock = None

    def restore(self):
        try:
            if self.prev:
                name, mode = self.prev
                self.command("wlr-randr", "--output", name, "--mode", mode)
                return self.active_mode(name) == mode
            return True
        except (OSError, subprocess.SubprocessError):
            return False
        finally:
            self.prev = None
            self.release_preview()

    def compact(self):
        self.adjustSize()
        scr = (self.screen() or QApplication.primaryScreen()).availableGeometry()
        self.resize(min(self.width(), scr.width() - 20), self.sizeHint().height())
        self.move(scr.center().x() - self.width() // 2, scr.center().y() - self.height() // 2)
        self.raise_(); self.activateWindow(); self.btn_keep.setFocus()

    def tick(self):
        self.info.setText(_("¿Se ve bien? Si no confirmas, vuelve a la anterior en {0} s.").format(self.left))
        self.left -= 1
        if self.left < 0:
            self.revert()

    def revert(self):
        self.timer.stop()
        restored = self.restore()
        self.confirming(False)
        self.refresh_outputs()
        self.info.setText(_("Volvió a la resolución anterior.") if restored
                          else _("No se pudo restaurar la resolución anterior."))

    def reject(self):
        if self.prev:
            self.revert()
        super().reject()

    def keep(self):
        self.timer.stop()
        name, mode = self.chosen
        if self.active_mode(name) != mode:
            self.revert()
            return
        self.prev = None
        self.release_preview()
        try:
            self.command("quantum-theme", "save-outputs", f"{name}={mode}")
        except (OSError, subprocess.SubprocessError):
            self.info.setText(_("Se aplicó el modo, pero no se pudo guardar para el próximo inicio."))
        else:
            self.info.setText(_("Se guardaron la resolución y la frecuencia para el próximo inicio."))
        self.confirming(False)
        self.refresh_outputs()


class PendingAppsDialog(QDialog):
    """Instala (de Flathub, para este usuario) las apps elegidas en el instalador."""

    def __init__(self, apps, parent=None):
        super().__init__(parent)
        self.setWindowTitle(_("Terminando de instalar tus apps"))
        self.setMinimumWidth(540)
        self.setSizeGripEnabled(False)
        self.apps = apps
        self.i = -1
        self.failed = []
        lay = QVBoxLayout(self)
        lay.setContentsMargins(28, 26, 28, 24)
        lay.setSpacing(12)
        lay.addWidget(label(_("Terminando de instalar tus apps"), "h1"))
        lay.addWidget(label(_("Son las que elegiste al instalar Quantum. Puedes seguir usando tu PC mientras tanto."), "lead"))
        self.rows = []
        c, cl = card()
        cl.setSpacing(12)
        for app_id, name in apps:
            row = QHBoxLayout()
            if app_id.startswith("ai:"):
                row.addWidget(icon("quantum-shade", 36))
            else:
                png = APP_ICONS / f"{app_id}.png"
                row.addWidget(icon(str(png) if png.exists() else "package-x-generic", 36))
            row.addSpacing(6)
            row.addWidget(label(name, "h2"), 1)
            st = label(_("En espera"), "muted", wrap=False)
            # ancho fijo: que «Descargando…» → «Lista» no reacomode la ventana
            st.setFixedWidth(130)
            st.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
            row.addWidget(st)
            cl.addLayout(row)
            self.rows.append(st)
        lay.addWidget(c)
        self.bar = QProgressBar()
        self.bar.setRange(0, len(apps))
        self.bar.setTextVisible(False)
        self.bar.setFixedHeight(8)
        lay.addWidget(self.bar)
        self.info = label("", "muted")
        self.info.setTextFormat(Qt.TextFormat.PlainText)
        # alto fijo mientras descarga: el texto cambia muy seguido y no debe reacomodar la ventana
        self.info.setFixedHeight(self.info.fontMetrics().lineSpacing() * 2 + 4)
        lay.addWidget(self.info)
        # el progreso de la descarga llega muchas veces por segundo: se muestra como mucho 4 veces por segundo
        self.info_next = None
        self.info_timer = QTimer(self)
        self.info_timer.setInterval(250)
        self.info_timer.timeout.connect(self.flush_info)
        btns = QHBoxLayout()
        btns.addStretch()
        self.retry = button(_("Reintentar"), self.start)
        self.retry.hide()
        self.close_btn = button(_("Ocultar"), self.hide)
        btns.addWidget(self.retry)
        btns.addWidget(self.close_btn)
        lay.addLayout(btns)
        self.proc = QProcess(self)
        self.proc.readyReadStandardOutput.connect(self.read_ai_progress)
        self.proc.finished.connect(self.one_done)
        self.proc.errorOccurred.connect(self.process_error)
        self.ai_check_timer = QTimer(self)
        self.ai_check_timer.setSingleShot(True)
        self.ai_check_timer.timeout.connect(self.proc.kill)
        self.checking_ai = False
        QTimer.singleShot(300, self.start)

    def start(self):
        self.retry.hide()
        self.failed = []
        self.ai_errors = []
        self.i = -1
        if any(not app_id.startswith("ai:") for app_id, _name in self.apps):
            subprocess.run(["flatpak", "remote-add", "--user", "--if-not-exists", "flathub",
                            "https://dl.flathub.org/repo/flathub.flatpakrepo"], capture_output=True)
        self.next()

    def next(self):
        self.i += 1
        if self.i >= len(self.apps):
            return self.finish()
        if self.rows[self.i].text() == _("Lista"):
            return self.next()
        self.rows[self.i].setText(_("Descargando…"))
        self.set_info(_("Instalando {0} ({1} de {2})").format(self.apps[self.i][1], self.i + 1, len(self.apps)))
        app_id = self.apps[self.i][0]
        env = QProcessEnvironment.systemEnvironment()
        if app_id.startswith("ai:"):
            self.ai_error = ""
            env.insert("PYTHONPATH", quarki_pythonpath())
            self.proc.setProcessEnvironment(env)
            self.proc.start(QUARKI_COMMAND[0], [*QUARKI_COMMAND[1:], "ai-install", app_id[3:]])
        else:
            self.proc.setProcessEnvironment(env)
            self.proc.start("flatpak", ["install", "--user", "-y", "--noninteractive", "flathub", app_id])

    def read_ai_progress(self, final=False):
        if self.checking_ai or not self.apps[self.i][0].startswith("ai:"):
            return
        while self.proc.canReadLine() or (final and self.proc.bytesAvailable()):
            try:
                event = json.loads(bytes(self.proc.readLine()))
            except ValueError:
                continue
            if not isinstance(event, dict):
                continue
            if isinstance(event.get("message"), str) and event["message"]:
                self.set_info(f"{self.apps[self.i][1]}: {event['message']}")
            if isinstance(event.get("error"), str):
                self.ai_error = " ".join(event["error"].split())
                if len(self.ai_error) > 200:
                    self.ai_error = self.ai_error[:199] + "…"

    def set_info(self, text):
        self.info_next = text
        if not self.info_timer.isActive():
            self.flush_info()
            self.info_timer.start()

    def flush_info(self):
        if self.info_next is None:
            self.info_timer.stop()
            return
        if self.info_next != self.info.text():
            self.info.setText(self.info_next)
        self.info_next = None

    def process_error(self, error):
        if error == QProcess.ProcessError.FailedToStart:
            QTimer.singleShot(0, lambda: self.one_done(-1, QProcess.ExitStatus.CrashExit))

    def one_done(self, code, status):
        app_id = self.apps[self.i][0]
        is_ai = app_id.startswith("ai:")
        success = code == 0 and status == QProcess.ExitStatus.NormalExit
        if self.checking_ai:
            self.ai_check_timer.stop()
            self.checking_ai = False
        elif is_ai:
            self.read_ai_progress(final=True)
            if not success:
                # El modelo puede estar disponible aunque la descarga haya devuelto un error.
                self.checking_ai = True
                self.rows[self.i].setText(_("Comprobando…"))
                self.ai_check_timer.start(AI_STATUS_TIMEOUT * 1000)
                self.proc.start(QUARKI_COMMAND[0], [*QUARKI_COMMAND[1:], "ai-status", app_id[3:]])
                return
        if success:
            self.rows[self.i].setText(_("Lista"))
            if not is_ai:
                APPS_DONE.parent.mkdir(parents=True, exist_ok=True)
                with APPS_DONE.open("a") as f:
                    f.write(app_id + "\n")
        else:
            self.rows[self.i].setText(_("No se pudo"))
            self.failed.append(app_id)
            if is_ai:
                msg = _("No se pudo terminar la descarga de {0}.").format(self.apps[self.i][1])
                self.ai_errors.append(f"{msg} {self.ai_error}".strip())
        self.bar.setValue(self.i + 1)
        self.next()

    def finish(self):
        self.info_timer.stop()
        self.info_next = None
        self.info.setMinimumHeight(0)
        self.info.setMaximumHeight(16777215)
        app = QApplication.instance()
        app.setQuitOnLastWindowClosed(True)
        if not any(w.isVisible() for w in app.topLevelWidgets() if w is not self):
            # el Centro ya se cerró: avisar con una notificación y salir
            msg = _("Algunas apps no se pudieron instalar") if self.failed else _("Tus apps ya están listas")
            subprocess.Popen(["notify-send", "-i", "quantum-linux", "Quantum", msg])
            return app.quit()
        if self.failed:
            summary = _("Algunas apps no se pudieron instalar. Revisa tu conexión a internet y prueba otra vez. "
                        "Si cierras, lo intentaremos de nuevo la próxima vez que entres.")
            self.info.setText("\n".join([*self.ai_errors, summary]))
            self.retry.show()
            self.close_btn.setText(_("Cerrar"))
        else:
            self.info.setText(_("¡Listo! Tus apps ya están en el menú de inicio."))
            self.close_btn.setText(_("Listo"))
        self.show()

    def closeEvent(self, e):
        # si se cierra mientras descarga, sigue en segundo plano
        if self.proc.state() != QProcess.ProcessState.NotRunning:
            e.ignore()
            self.hide()
        else:
            super().closeEvent(e)


# ------------------------------------------------------------------- ventana

SIDEBAR_WIDTH = 270
LOGO_X, LOGO_Y, LOGO_SIZE = 24, 26, 40


def spring(progress):
    return 0 if progress <= 0 else 1 - math.exp(-6.5 * progress) * math.cos(10 * progress)


def lerp(start, end, progress):
    return start + (end - start) * progress


def tint(color, opacity):
    value = QColor(color)
    value.setAlphaF(opacity)
    return value


class LiquidSidebar(QWidget):
    selected = pyqtSignal(int)
    autostart_toggled = pyqtSignal(bool)
    ROW = 42

    def __init__(self, pages, logo, autostart):
        super().__init__()
        self.setFixedWidth(SIDEBAR_WIDTH)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.setAccessibleName(_("Navegación del Centro Quantum"))
        self.setMouseTracking(True)
        self.logo = logo
        self.autostart = autostart
        self.switch_pos = float(autostart)
        self.current = 0
        self.hovered = -1
        self.sections = []
        self.rows = []
        self.has_symbols = SYMBOLS in QFontDatabase.families()
        y = 100
        for _key, section, symbol, fallback, title, _factory in pages:
            if not self.sections or section != self.sections[-1][0]:
                self.sections.append((section, y))
                y += 24
            self.rows.append((y, symbol, QIcon.fromTheme(fallback), title))
            y += self.ROW
        self.origin = self.target = self.center(0)
        self.y0, self.y1 = self.target - 21, self.target + 21
        self.x_left = self.width()

        self.motion = QVariantAnimation(self)
        self.motion.setStartValue(0.0)
        self.motion.setEndValue(1.0)
        self.motion.setEasingCurve(QEasingCurve.Type.Linear)
        self.motion.valueChanged.connect(self.move_tongue)
        self.motion.finished.connect(self.settle_tongue)
        self.appearing = False

        self.switch_motion = QVariantAnimation(self)
        self.switch_motion.setDuration(180)
        self.switch_motion.setEasingCurve(QEasingCurve.Type.OutCubic)
        self.switch_motion.valueChanged.connect(self.move_switch)

    def center(self, index):
        return self.rows[index][0] + self.ROW / 2

    def set_current(self, index, animate=True):
        if index == self.current:
            return
        self.motion.stop()
        self.origin = (self.y0 + self.y1) / 2
        self.current = index
        self.target = self.center(index)
        if animate:
            self.animate_tongue(750, appearing=False)
        else:
            self.settle_tongue()

    def reveal(self):
        self.animate_tongue(600, appearing=True)

    def animate_tongue(self, duration, appearing):
        self.motion.stop()
        self.appearing = appearing
        self.motion.setDuration(duration)
        self.motion.setCurrentTime(0)
        self.move_tongue(0.0)
        self.motion.start()

    def move_tongue(self, progress):
        if self.appearing:
            self.y0, self.y1 = self.target - 21, self.target + 21
            self.x_left = max(6, lerp(self.width(), 12, spring(progress)))
        else:
            seconds = progress * 0.75
            lead = spring(min(1, seconds / 0.5))
            lag = spring(max(0, min(1, (seconds - 0.10) / 0.65)))
            top, bottom = (lag, lead) if self.target >= self.origin else (lead, lag)
            self.y0 = lerp(self.origin - 21, self.target - 21, top)
            self.y1 = max(self.y0 + 20, lerp(self.origin + 21, self.target + 21, bottom))
            self.x_left = 12 + min(40, max(0, self.y1 - self.y0 - 42) * 0.14)
        self.update()

    def settle_tongue(self):
        self.y0, self.y1 = self.target - 21, self.target + 21
        self.x_left = 12
        self.update()

    def tongue_path(self):
        y0, y1 = self.y0, self.y1
        left, right = self.x_left, self.width() + 1
        # En el primer cuadro todavía no hay espacio para el radio completo.
        radius = min(16, (y1 - y0) / 2, max(0, (right - left) / 2))
        f = min(16, (y1 - y0) / 2 + 6, max(0, right - left - radius))
        path = QPainterPath(QPointF(right, y0 - f))
        path.quadTo(right, y0, right - f, y0)
        path.lineTo(left + radius, y0)
        path.quadTo(left, y0, left, y0 + radius)
        path.lineTo(left, y1 - radius)
        path.quadTo(left, y1, left + radius, y1)
        path.lineTo(right - f, y1)
        path.quadTo(right, y1, right, y1 + f)
        path.closeSubpath()
        return path

    def switch_rect(self):
        return QRectF(0, self.height() - 64, self.width(), 31)

    def move_switch(self, position):
        self.switch_pos = position
        self.update()

    def toggle_autostart(self):
        self.autostart_toggled.emit(not self.autostart)

    def set_autostart(self, on):
        if on == self.autostart:
            return
        self.autostart = on
        self.switch_motion.stop()
        self.switch_motion.setStartValue(self.switch_pos)
        self.switch_motion.setEndValue(float(on))
        self.switch_motion.start()

    def index_at(self, point):
        for index, (y, *_) in enumerate(self.rows):
            if y <= point.y() < y + self.ROW:
                return index
        return -1

    def set_hover(self, index, over_switch=False):
        self.setCursor(Qt.CursorShape.PointingHandCursor if index >= 0 or over_switch else Qt.CursorShape.ArrowCursor)
        if self.hovered != index:
            self.hovered = index
            self.update()

    def mouseMoveEvent(self, event):
        point = event.position()
        self.set_hover(self.index_at(point), not LIVE and self.switch_rect().contains(point))

    def leaveEvent(self, event):
        self.set_hover(-1)
        super().leaveEvent(event)

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            if not LIVE and self.switch_rect().contains(event.position()):
                self.toggle_autostart()
                event.accept()
                return
            index = self.index_at(event.position())
            if index >= 0:
                self.selected.emit(index)
                event.accept()
                return
        super().mousePressEvent(event)

    def keyPressEvent(self, event):
        key = event.key()
        if key in (Qt.Key.Key_Up, Qt.Key.Key_Down):
            direction = -1 if key == Qt.Key.Key_Up else 1
            self.selected.emit((self.current + direction) % len(self.rows))
        elif key == Qt.Key.Key_Space and not LIVE:
            self.toggle_autostart()
        else:
            super().keyPressEvent(event)

    def paintEvent(self, event):
        az, az3, ink, mut, acc, bg = PAL.AZ, PAL.AZ3, PAL.INK, PAL.MUT, PAL.ACC, PAL.BG
        painter = QPainter(self)
        painter.setRenderHints(QPainter.RenderHint.Antialiasing | QPainter.RenderHint.SmoothPixmapTransform)
        painter.fillRect(self.rect(), QColor(az))
        if self.x_left < self.width():
            painter.fillPath(self.tongue_path(), QColor(bg))

        painter.drawPixmap(LOGO_X, LOGO_Y, self.logo)
        painter.setPen(QColor(ink))
        painter.setFont(pixel_font("Inter", 17, QFont.Weight.Bold))
        painter.drawText(QPointF(76, 43), _("Centro Quantum"))
        painter.setPen(QColor(mut) if PAL is DARK else tint(ink, 0.60))
        painter.setFont(pixel_font("Inter", 12))
        version = _("Quantum Linux {0} «{1}»").format(VERSION, CODENAME)
        if LIVE:
            suffix = _(" · en vivo")
            if painter.fontMetrics().horizontalAdvance(version + suffix) <= self.width() - 84:
                version += suffix
            else:
                painter.drawText(QPointF(76, 77), suffix.strip())
        painter.drawText(QPointF(76, 62), version)
        painter.setPen(QPen(tint(ink, 0.12), 1.5))
        painter.drawLine(QPointF(20, 92), QPointF(self.width() - 20, 92))

        font = pixel_font("Inter", 11, QFont.Weight.Bold)
        font.setLetterSpacing(QFont.SpacingType.AbsoluteSpacing, 1)
        painter.setFont(font)
        painter.setPen(QColor(mut) if PAL is DARK else tint(ink, 0.55))
        for section, y in self.sections:
            painter.drawText(QPointF(24, y + 16), section.upper())

        align_left = Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter
        for i, (y, symbol, fallback, title) in enumerate(self.rows):
            active = i == self.current
            if i == self.hovered and not active:
                painter.setPen(Qt.PenStyle.NoPen)
                painter.setBrush(tint(az3, 0.55))
                painter.drawRoundedRect(QRectF(14, y, self.width() - 28, self.ROW), 12, 12)
            glyph_color = QColor(acc) if active else tint(ink, 0.78)
            painter.setPen(glyph_color)
            if self.has_symbols:
                painter.setFont(pixel_font(SYMBOLS, 22))
                painter.drawText(QRectF(40, y, 23, self.ROW), align_left, symbol)
            elif not fallback.isNull():
                glyph = fallback.pixmap(QSize(22, 22))
                if not glyph.isNull():
                    colorizer = QPainter(glyph)
                    colorizer.setCompositionMode(QPainter.CompositionMode.CompositionMode_SourceIn)
                    colorizer.fillRect(glyph.rect(), glyph_color)
                    colorizer.end()
                    painter.drawPixmap(40, y + 10, glyph)
            painter.setPen(QColor(ink) if active else tint(ink, 0.78))
            painter.setFont(pixel_font("Inter", 14, QFont.Weight.Bold if active else QFont.Weight.DemiBold))
            painter.drawText(QRectF(72, y, self.width() - 80, self.ROW), align_left, title)

        if not LIVE:
            self.paint_switch(painter, align_left)

    def paint_switch(self, painter, alignment):
        rect = self.switch_rect()
        y = rect.center().y() - 11
        painter.setPen(Qt.PenStyle.NoPen)
        off_opacity = 0.35 if PAL is DARK else 0.25
        painter.setBrush(tint(PAL.INK, lerp(off_opacity, 1, self.switch_pos)))
        painter.drawRoundedRect(QRectF(24, y, 40, 22), 11, 11)
        painter.setBrush(QColor(PAL.BG))
        painter.drawEllipse(QRectF(26 + 18 * self.switch_pos, y + 2, 18, 18))
        painter.setPen(QColor(PAL.INK))
        painter.setFont(pixel_font("Inter", 13, QFont.Weight.DemiBold))
        painter.drawText(QRectF(74, rect.top(), self.width() - 85, rect.height()), alignment, _("Abrir al encender"))
        painter.setPen(QColor(PAL.MUT) if PAL is DARK else tint(PAL.INK, 0.55))
        painter.setFont(pixel_font("Inter", 11))
        hint = (_("Se abre una vez cada vez que enciendes el PC") if self.autostart
                else _("Puedes abrirlo desde el menú de aplicaciones"))
        painter.drawText(QRectF(20, rect.bottom() + 4, self.width() - 25, 28),
                         Qt.TextFlag.TextWordWrap, hint)


class IntroOverlay(QWidget):
    finished = pyqtSignal()

    def __init__(self, parent, logo):
        super().__init__(parent)
        self.logo = logo
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.setGeometry(parent.rect())
        self.clock = QElapsedTimer()
        self.timer = QTimer(self, interval=16, timeout=self.frame)
        self.timer.setTimerType(Qt.TimerType.PreciseTimer)
        self.in_out = QEasingCurve(QEasingCurve.Type.InOutCubic)
        self.out_back = QEasingCurve(QEasingCurve.Type.OutBack)

    def start(self):
        self.clock.start()
        self.show()
        self.raise_()
        self.setFocus()
        self.timer.start()

    def frame(self):
        if self.clock.elapsed() >= 2100:
            self.finish()
        else:
            self.update()

    def finish(self):
        self.timer.stop()
        self.hide()
        self.finished.emit()
        self.deleteLater()

    def mousePressEvent(self, event):
        self.finish()

    def keyPressEvent(self, event):
        if event.key() == Qt.Key.Key_Escape:
            self.finish()
        else:
            event.accept()

    def paintEvent(self, event):
        t = self.clock.elapsed() / 1000
        painter = QPainter(self)
        painter.setRenderHints(QPainter.RenderHint.Antialiasing | QPainter.RenderHint.SmoothPixmapTransform)
        opacity = max(0, min(1, (2.1 - t) / 0.2))
        area = QPainterPath()
        if t >= 1.9:
            area.addRect(QRectF(0, 0, SIDEBAR_WIDTH, self.height()))
        else:
            area.addRect(QRectF(self.rect()))
        if t >= 1.5:
            # Deja visible el logo real en el lugar donde aterrizó.
            logo_area = QPainterPath()
            logo_area.addRect(QRectF(LOGO_X, LOGO_Y, LOGO_SIZE, LOGO_SIZE))
            area = area.subtracted(logo_area)
        painter.setOpacity(opacity)
        painter.fillPath(area, QColor(PAL.AZ))

        if t >= 1.9:
            painter.fillRect(QRectF(SIDEBAR_WIDTH, 0, self.width() - SIDEBAR_WIDTH, self.height()), QColor(PAL.BG))
        elif t >= 1.1:
            self.paint_liquid(painter, t)

        cx, cy = self.width() / 2, self.height() / 2
        if 0.15 <= t < 0.95:
            painter.save()
            k = spring(t / 0.8)
            painter.setOpacity(min(1, (t - 0.15) / 0.08, (0.95 - t) / 0.35))
            painter.translate(cx, cy)
            painter.rotate(math.degrees(lerp(-0.6, 0, min(1, k))))
            r = 90 * k
            tip = r * 0.12
            star = QPainterPath(QPointF(0, -r))
            star.quadTo(tip, -tip, r, 0)
            star.quadTo(tip, tip, 0, r)
            star.quadTo(-tip, tip, -r, 0)
            star.quadTo(-tip, -tip, 0, -r)
            painter.fillPath(star, QColor(PAL.INK if PAL is DARK else PAL.BG))
            painter.restore()

        if 0.6 <= t < 1.5 and not self.logo.isNull():
            if t < 0.95:
                progress = (t - 0.6) / 0.35
                size = 150 * self.out_back.valueForProgress(progress)
            else:
                progress = self.in_out.valueForProgress((t - 0.95) / 0.55)
                cx = lerp(cx, LOGO_X + LOGO_SIZE / 2, progress)
                cy = lerp(cy, LOGO_Y + LOGO_SIZE / 2, progress)
                size = lerp(150, LOGO_SIZE, progress)
            painter.drawPixmap(QRectF(cx - size / 2, cy - size / 2, size, size),
                               self.logo, QRectF(self.logo.rect()))

    def paint_liquid(self, painter, t):
        progress = min(1, (t - 1.1) / 0.8)
        level = lerp(self.height() + 30, -40, self.in_out.valueForProgress(progress))
        amplitude = 26 * (1 - progress) + 2
        wave = QPainterPath(QPointF(SIDEBAR_WIDTH, self.height()))
        for x in range(SIDEBAR_WIDTH, self.width() + 4, 4):
            y = level + math.sin(x * 0.012 + t * 9) * amplitude
            y += math.sin(x * 0.031 - t * 6) * amplitude * 0.4
            wave.lineTo(x, y)
        wave.lineTo(self.width() + 4, self.height())
        wave.closeSubpath()
        painter.fillPath(wave, QColor(PAL.BG))


START = _("Empieza")
PC = _("Tu PC")
DISCOVER = _("Conoce Quantum")


class CenterWindow(QMainWindow):
    instance = None
    PAGES = [
        ("inicio", START, "home", "go-home", _("Inicio"), home_page),
        ("novedades", START, "auto_awesome", "system-software-update", _("Novedades"), novedades_page),
        ("apps", START, "person", "user-identity", _("Tu perfil"), packs_page),
        ("windows", START, "swap_horiz", "preferences-desktop-display", _("Vengo de Windows"), windows_page),
        ("ajustes", PC, "settings", "preferences-system", _("Ajustes"), settings_page),
        ("sistema", PC, "memory", "computer", _("Sistema"), system_page),
        ("quantum", DISCOVER, "info", "help-about", _("Quantum Linux"), quantum_page),
        ("creditos", DISCOVER, "groups", "applications-development", _("Créditos"), credits_page),
        ("sobremi", DISCOVER, "face", "avatar-default", _("Sobre mí"), about_me_page),
        ("comunidad", DISCOVER, "forum", "system-users", _("Comunidad"), community_page),
        ("apoyanos", DISCOVER, "coffee", "emblem-favorite", _("Apóyanos"), support_page),
    ]

    def __init__(self, conf):
        super().__init__()
        CenterWindow.instance = self
        self.intro = None
        self.page_animation = None
        self.setWindowTitle(_("Centro Quantum"))
        self.setWindowIcon(QIcon.fromTheme("quantum-center", QIcon.fromTheme("quantum-linux")))
        self.resize(1180, 800)
        self.setMinimumSize(980, 700)

        root = QWidget()
        layout = QHBoxLayout(root)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)
        self.logo = QPixmap(str(LOGOS / "quantum-mark.png"))
        sidebar_logo = QPixmap()
        if not self.logo.isNull():
            sidebar_logo = self.logo.scaled(LOGO_SIZE, LOGO_SIZE, Qt.AspectRatioMode.KeepAspectRatio,
                                            Qt.TransformationMode.SmoothTransformation)
        self.sidebar = LiquidSidebar(self.PAGES, sidebar_logo, autostart_enabled(conf))
        self.sidebar.selected.connect(self.select_page)
        self.sidebar.autostart_toggled.connect(self.set_autostart)
        layout.addWidget(self.sidebar)

        self.stack = QStackedWidget()
        self.stack.setObjectName("pageStack")
        self.page_indices = {}
        for i, (key, *_metadata, factory) in enumerate(self.PAGES):
            self.page_indices[key] = i
            self.stack.addWidget(factory())
        self.stack.currentChanged.connect(self.first_show)
        layout.addWidget(self.stack, 1)
        self.setCentralWidget(root)

        self.light_qt_palette = QApplication.instance().palette()
        self.appearance = None
        self.preferences = QFileSystemWatcher(self)
        self.preferences.fileChanged.connect(self.refresh_preferences)
        self.preferences.directoryChanged.connect(self.refresh_preferences)
        self.refresh_preferences()

    def refresh_preferences(self):
        global PAL
        # Al reemplazar un archivo, Qt deja de vigilarlo. La carpeta avisa
        # también cuando aparece un archivo o directorio que todavía no existía.
        paths = set()
        for path in (SETTINGS_CONF, COLORS_CONF, CENTER_CONF):
            if path.is_file():
                paths.add(str(path))
            for parent in path.parents:
                if parent.is_dir():
                    paths.add(str(parent))
                    break
        watched = set(self.preferences.files() + self.preferences.directories())
        if watched - paths:
            self.preferences.removePaths(sorted(watched - paths))
        if paths - watched:
            self.preferences.addPaths(sorted(paths - watched))

        self.sidebar.set_autostart(autostart_enabled(read_json(CENTER_CONF)))
        appearance = system_appearance()
        if appearance is self.appearance:
            return
        self.appearance = PAL = appearance
        app = QApplication.instance()
        app.setPalette(dark_qt_palette(self.light_qt_palette) if PAL is DARK else self.light_qt_palette)
        app.setStyleSheet(stylesheet())
        self.sidebar.update()
        if self.intro is not None:
            self.intro.update()

    def resizeEvent(self, event):
        super().resizeEvent(event)
        if self.intro is not None:
            self.intro.setGeometry(self.rect())

    def open_animated(self, intro):
        if intro:
            self.intro = IntroOverlay(self, self.logo)
            self.intro.finished.connect(self.reveal)
            self.intro.start()
        else:
            self.reveal()

    def reveal(self):
        self.intro = None
        self.sidebar.reveal()
        self.animate_page()

    def animate_page(self):
        self.clear_page_animation()
        page_w = self.stack.currentWidget()
        effect = QGraphicsOpacityEffect(page_w)
        effect.setOpacity(0)
        page_w.setGraphicsEffect(effect)
        animation = QVariantAnimation(self)
        animation.setDuration(320)
        animation.setStartValue(0.0)
        animation.setEndValue(1.0)
        animation.setEasingCurve(QEasingCurve.Type.OutCubic)
        animation.valueChanged.connect(effect.setOpacity)
        animation.finished.connect(self.clear_page_animation)
        self.page_animation = (page_w, animation)
        animation.start()

    def clear_page_animation(self):
        if self.page_animation is not None:
            page_w, animation = self.page_animation
            self.page_animation = None
            animation.stop()
            page_w.setGraphicsEffect(None)
            animation.deleteLater()

    def first_show(self, idx):
        page_w = self.stack.widget(idx)
        fn = getattr(page_w, "on_first_show", None)
        if fn:
            page_w.on_first_show = None
            QTimer.singleShot(250, fn)

    def select_page(self, index, animate=True):
        changed = index != self.stack.currentIndex()
        if changed:
            self.clear_page_animation()
            self.stack.setCurrentIndex(index)
        self.sidebar.set_current(index, animate)
        if changed and animate and self.intro is None:
            self.animate_page()

    def go(self, key, animate=True):
        self.select_page(self.page_indices.get(key, 0), animate)

    def set_autostart(self, on):
        conf = read_json(CENTER_CONF)
        conf["autostart"] = on
        data = (json.dumps(conf, indent=2) + "\n").encode("utf-8")
        try:
            CENTER_CONF.parent.mkdir(parents=True, exist_ok=True)
            file = QSaveFile(str(CENTER_CONF))
            if not file.open(QIODevice.OpenModeFlag.WriteOnly):
                raise OSError(file.errorString())
            if file.write(data) != len(data) or not file.commit():
                raise OSError(file.errorString())
        except OSError as error:
            self.refresh_preferences()
            QMessageBox.warning(self, _("Centro Quantum"),
                                _("No se pudo guardar «Abrir al encender».\n{0}").format(error))
        else:
            self.refresh_preferences()


def main():
    global PAL
    parser = argparse.ArgumentParser(description=_("Centro Quantum"))
    parser.add_argument("--autostart", action="store_true",
                        help=_("abre una vez por encendido, si lo tienes habilitado"))
    parser.add_argument("--displays", action="store_true", help=_("abre los ajustes de pantallas"))
    parser.add_argument("--page", help=_("página inicial") + " (" + ", ".join(p[0] for p in CenterWindow.PAGES) + ")")
    parser.add_argument("--screenshot", metavar="ARCHIVO",
                        help=_("guarda una captura de cada página (para desarrollo)"))
    args, qt_args = parser.parse_known_args()

    conf = read_json(CENTER_CONF)
    if args.autostart and not LIVE and not args.screenshot:
        # Las descargas pendientes se pueden retomar al abrir el Centro manualmente.
        if not autostart_enabled(conf):
            return 0
        runtime = Path(os.environ.get("XDG_RUNTIME_DIR", f"/run/user/{os.getuid()}"))
        try:
            (runtime / "quantum-center-mostrado").touch(exist_ok=False)
        except FileExistsError:
            return 0
        except OSError:
            pass
    apps = pending_apps() if not LIVE and not args.screenshot else []

    app = QApplication([sys.argv[0]] + qt_args)
    app.setApplicationName("quantum-center")
    app.setDesktopFileName("quantum-center")
    app.setStyle("Fusion")
    if "Inter" in QFontDatabase.families():
        app.setFont(QFont("Inter", 10))

    if args.displays:
        PAL = system_appearance()
        if PAL is DARK:
            app.setPalette(dark_qt_palette(app.palette()))
        app.setStyleSheet(stylesheet())
        ResolutionDialog().exec()
        return 0

    win = CenterWindow(conf)
    if args.screenshot:
        win.sidebar.settle_tongue()
        win.show()
        base = Path(args.screenshot)
        for key, *_rest in CenterWindow.PAGES:
            win.go(key, animate=False)
            app.processEvents()
            dest = base.with_name(f"{base.stem}-{key}{base.suffix}")
            if not win.grab().save(str(dest)):
                print(_("No se pudo guardar la captura en {0}.").format(dest), file=sys.stderr)
                return 1
        return 0
    win.go(args.page or "inicio", animate=False)
    win.show()
    win.open_animated(args.page is None and os.environ.get("QUANTUM_CENTER_NO_INTRO") != "1")
    if apps:
        dlg = PendingAppsDialog(apps, win)
        dlg.show()
        # Cerrar el Centro no corta las descargas: se sale al terminar.
        app.setQuitOnLastWindowClosed(False)
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
