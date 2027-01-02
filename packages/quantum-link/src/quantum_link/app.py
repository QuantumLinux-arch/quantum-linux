"""Quantum Link: tu celular conectado al PC (PyQt6 + QML, con KDE Connect por debajo).

Vincula el celular (Android con KDE Connect; iPhone con funciones básicas) y desde aquí: ver su batería y sus
notificaciones, enviarle archivos, texto o el portapapeles, hacerlo sonar, ver sus archivos y controlar su
música. Las notificaciones del celular y los archivos que manda llegan solos (los entrega kdeconnectd).

  quantum-link                    abre la app
  quantum-link --send A [B …]     envía archivos al celular vinculado (lo usa «Enviar al celular» de Archivos)

Para desarrollo: QUANTUM_LINK_DEMO=1 (celular vinculado), =pair (buscando y con una solicitud), =off (sin activar).
"""
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

from PyQt6.QtCore import QObject, QTimer, QUrl, pyqtProperty, pyqtSignal, pyqtSlot
from PyQt6.QtDBus import QDBusConnection, QDBusInterface, QDBusMessage, QDBusVariant
from PyQt6.QtGui import QGuiApplication, QIcon
from PyQt6.QtQml import QQmlApplicationEngine
try:
    from quantum_i18n import _
except ImportError:          # sin el módulo de idiomas: en español
    def _(s):
        return s

HERE = Path(__file__).resolve().parent
CONFIG = Path(os.environ.get("XDG_CONFIG_HOME", Path.home() / ".config"))
STATE = Path(os.environ.get("XDG_STATE_HOME", Path.home() / ".local" / "state")) / "quantum"
CACHE = Path(os.environ.get("XDG_CACHE_HOME", Path.home() / ".cache")) / "quantum" / "link"
FLAG = CONFIG / "quantum" / "link-on"          # el escritorio inicia kdeconnectd al entrar si existe
SVC = "org.kde.kdeconnect"
ROOT = "/modules/kdeconnect"
DEMO = os.environ.get("QUANTUM_LINK_DEMO", "")
# dónde instalar KDE Connect en el celular (se muestran como código QR)
STORES = [
    {"id": "play", "name": "Google Play", "sub": _("Android"), "url": "https://play.google.com/store/apps/details?id=org.kde.kdeconnect_tp"},
    {"id": "fdroid", "name": "F-Droid", "sub": _("Android, sin Google"), "url": "https://f-droid.org/packages/org.kde.kdeconnect_tp/"},
    {"id": "apple", "name": "App Store", "sub": _("iPhone (funciones básicas)"), "url": "https://apps.apple.com/app/kde-connect/id1580245991"},
]


def unwrap(v):
    return v.variant() if isinstance(v, QDBusVariant) else v


class Bus:
    """Llamadas a kdeconnectd por D-Bus (si no está corriendo, D-Bus lo inicia solo)."""
    def __init__(self):
        self.bus = QDBusConnection.sessionBus()

    def call(self, path, iface, method, *args, timeout=4000):
        i = QDBusInterface(SVC, path, iface, self.bus)
        i.setTimeout(timeout)
        r = i.call(method, *args)
        if r.type() != QDBusMessage.MessageType.ReplyMessage:
            return None
        a = r.arguments()
        return unwrap(a[0]) if a else True

    def prop(self, path, iface, name, default=None):
        v = self.call(path, "org.freedesktop.DBus.Properties", "Get", iface, name)
        return default if v is None else v


class Link(QObject):
    changed = pyqtSignal()
    colorsChanged = pyqtSignal()
    toast = pyqtSignal(str)

    def __init__(self):
        super().__init__()
        self.b = Bus()
        self._colors, self._serp = {}, False
        self._devices, self._notifs, self._media = [], [], {}
        self._current, self._myName, self._ready = "", "", False
        self._adding = False                       # «Otro celular»: se muestra la pantalla de vincular
        self._enabled = FLAG.exists() if DEMO != "off" else False
        if DEMO in ("1", "pair"):
            self._enabled = True
        self._installed = bool(shutil.which("kdeconnectd") or Path("/usr/bin/kdeconnectd").exists() or DEMO)
        self._qr = {}
        self._load_colors()
        self._make_qr()
        QTimer(self, interval=3000, timeout=self._load_colors).start()
        self._timer = QTimer(self, interval=2500, timeout=self.refresh)
        self._timer.start()
        QTimer.singleShot(50, self.refresh)

    # ------------------------------------------------------------ tema (igual que las demás apps de Quantum)
    def _load_colors(self):
        try:
            c = json.loads((STATE / "colors.json").read_text())
        except (OSError, ValueError):
            c = {}
        try:
            serp = json.loads((CONFIG / "quantum" / "settings.json").read_text()).get("ui", {}).get("shell") == "serpantium"
        except (OSError, ValueError):
            serp = False
        if c != self._colors or serp != self._serp:
            self._colors, self._serp = c, serp
            self.colorsChanged.emit()

    @pyqtProperty("QVariant", notify=colorsChanged)
    def colors(self): return self._colors

    @pyqtProperty(bool, notify=colorsChanged)
    def serp(self): return self._serp

    # ------------------------------------------------------------ códigos QR para instalar KDE Connect
    def _make_qr(self):
        CACHE.mkdir(parents=True, exist_ok=True)
        for s in STORES:
            f = CACHE / f"qr-{s['id']}.png"
            if not f.exists() and shutil.which("qrencode"):
                subprocess.run(["qrencode", "-t", "PNG", "-s", "8", "-m", "1", "-o", str(f), s["url"]], capture_output=True)
            self._qr[s["id"]] = QUrl.fromLocalFile(str(f)).toString() if f.exists() else ""

    @pyqtProperty("QVariant", constant=True)
    def stores(self):
        return [dict(s, qr=self._qr.get(s["id"], "")) for s in STORES]

    # ------------------------------------------------------------ estado
    @pyqtProperty(bool, notify=changed)
    def installed(self): return self._installed

    @pyqtProperty(bool, notify=changed)
    def enabled(self): return self._enabled

    @pyqtProperty(bool, notify=changed)
    def ready(self): return self._ready

    @pyqtProperty("QVariant", notify=changed)
    def devices(self): return self._devices

    @pyqtProperty("QVariant", notify=changed)
    def device(self):
        if self._adding:
            return None
        return next((d for d in self._devices if d["id"] == self._current), None)

    @pyqtProperty(bool, notify=changed)
    def hasPaired(self): return any(d["paired"] for d in self._devices)

    @pyqtSlot(bool)
    def adding(self, on):
        self._adding = on
        self.changed.emit()

    @pyqtProperty("QVariant", notify=changed)
    def requests(self): return [d for d in self._devices if d["pairState"] == 2]

    @pyqtProperty("QVariant", notify=changed)
    def nearby(self): return [d for d in self._devices if d["reachable"] and d["pairState"] in (0, 1)]

    @pyqtProperty("QVariant", notify=changed)
    def notifs(self): return self._notifs

    @pyqtProperty("QVariant", notify=changed)
    def media(self): return self._media

    @pyqtProperty(str, notify=changed)
    def myName(self): return self._myName

    @pyqtProperty(str, constant=True)
    def downloads(self):
        try:
            d = subprocess.run(["xdg-user-dir", "DOWNLOAD"], capture_output=True, text=True).stdout.strip()
        except OSError:
            d = ""
        return d or str(Path.home() / "Descargas")

    def _dev_path(self, did, sub=""):
        return f"{ROOT}/devices/{did}" + (f"/{sub}" if sub else "")

    @pyqtSlot()
    def refresh(self):
        if not self._enabled:
            return
        if DEMO:
            return self._demo()
        ids = self.b.call(ROOT, "org.kde.kdeconnect.daemon", "devices", False, False)
        self._ready = ids is not None
        if self._ready and not self._myName:
            self._myName = self.b.call(ROOT, "org.kde.kdeconnect.daemon", "announcedName") or ""
        out = []
        for did in ids or []:
            p, I = self._dev_path(did), "org.kde.kdeconnect.device"
            paired = bool(self.b.prop(p, I, "isPaired", False))
            state = self.b.prop(p, I, "pairState", None)
            if state is None:
                state = 3 if paired else 2 if self.b.prop(p, I, "isPairRequestedByPeer", False) else 1 if self.b.prop(p, I, "isPairRequested", False) else 0
            d = {"id": did, "name": self.b.prop(p, I, "name", _("Celular")), "type": self.b.prop(p, I, "type", "smartphone"),
                 "reachable": bool(self.b.prop(p, I, "isReachable", False)), "paired": int(state) == 3, "pairState": int(state),
                 "battery": -1, "charging": False}
            if d["paired"] and d["reachable"]:
                bp, BI = self._dev_path(did, "battery"), "org.kde.kdeconnect.device.battery"
                d["battery"] = int(self.b.prop(bp, BI, "charge", -1) or -1)
                d["charging"] = bool(self.b.prop(bp, BI, "isCharging", False))
            out.append(d)
        # el celular elegido: el que estaba, o el primero vinculado (los que están cerca primero)
        paired = sorted([d for d in out if d["paired"]], key=lambda d: not d["reachable"])
        before = {d["id"] for d in self._devices if d["paired"]}
        new = [d for d in paired if d["id"] not in before and self._devices]
        if new and self._adding:
            self._adding, self._current = False, new[0]["id"]
        if not any(d["id"] == self._current and d["paired"] for d in out):
            self._current = paired[0]["id"] if paired else ""
        self._devices = out
        self._notifs, self._media = [], {}
        dev = self.device
        if dev and dev["reachable"]:
            self._read_notifs(dev["id"])
            self._read_media(dev["id"])
        self.changed.emit()

    def _read_notifs(self, did):
        np, NI = self._dev_path(did, "notifications"), "org.kde.kdeconnect.device.notifications"
        ids = self.b.call(np, NI, "activeNotifications") or []
        out = []
        for nid in list(ids)[-20:]:
            p, I = f"{np}/{nid}", "org.kde.kdeconnect.device.notifications.notification"
            title = self.b.prop(p, I, "title", "") or ""
            text = self.b.prop(p, I, "text", "") or self.b.prop(p, I, "ticker", "") or ""
            if not (title or text):
                continue
            out.append({"id": str(nid), "app": self.b.prop(p, I, "appName", "") or "", "title": title, "text": text,
                        "icon": self.b.prop(p, I, "iconPath", "") or "", "dismissable": bool(self.b.prop(p, I, "dismissable", True))})
        self._notifs = list(reversed(out))

    def _read_media(self, did):
        mp, MI = self._dev_path(did, "mprisremote"), "org.kde.kdeconnect.device.mprisremote"
        players = self.b.prop(mp, MI, "playerList", []) or []
        title = self.b.prop(mp, MI, "title", "") or ""
        if players and title:
            self._media = {"title": title, "artist": self.b.prop(mp, MI, "artist", "") or "",
                           "playing": bool(self.b.prop(mp, MI, "isPlaying", False)), "player": self.b.prop(mp, MI, "player", "") or ""}

    # ------------------------------------------------------------ activar y vincular
    @pyqtSlot()
    def enable(self):
        FLAG.parent.mkdir(parents=True, exist_ok=True)
        FLAG.touch()
        self._enabled = True
        if not DEMO:
            # D-Bus lo inicia al primer llamado; además pide que se anuncie en la red de inmediato
            self.b.call(ROOT, "org.kde.kdeconnect.daemon", "forceOnNetworkChange")
        self.changed.emit()
        QTimer.singleShot(400, self.refresh)

    @pyqtSlot(str)
    def pair(self, did):
        self._dev_call(did, "requestPairing")
        self.toast.emit(_("Revisa tu celular y acepta la solicitud"))

    @pyqtSlot(str)
    def accept(self, did):
        self._adding = False
        self._current = did
        self._dev_call(did, "acceptPairing")
        self.toast.emit(_("¡Listo! Tu celular quedó vinculado"))

    @pyqtSlot(str)
    def reject(self, did):
        self._dev_call(did, "cancelPairing")

    @pyqtSlot(str)
    def unpair(self, did):
        self._dev_call(did, "unpair")
        self.toast.emit(_("Celular desvinculado"))

    @pyqtSlot(str)
    def select(self, did):
        self._current = did
        self.refresh()

    def _dev_call(self, did, method):
        if DEMO:
            return self._demo_action(did, method)
        self.b.call(self._dev_path(did), "org.kde.kdeconnect.device", method)
        QTimer.singleShot(600, self.refresh)

    # ------------------------------------------------------------ acciones con el celular elegido
    def _cur(self, plugin, iface, method, *args, ok=None):
        if not self._current:
            return False
        if DEMO:
            if ok:
                self.toast.emit(ok)
            return True
        r = self.b.call(self._dev_path(self._current, plugin), "org.kde.kdeconnect.device." + iface, method, *args, timeout=8000)
        if r is None:
            self.toast.emit(_("Tu celular no respondió. ¿Está conectado al mismo Wi-Fi?"))
            return False
        if ok:
            self.toast.emit(ok)
        return True

    @pyqtSlot()
    def ring(self):
        self._cur("findmyphone", "findmyphone", "ring", ok=_("Tu celular está sonando"))

    @pyqtSlot()
    def ping(self):
        self._cur("ping", "ping", "sendPing", ok=_("Aviso enviado al celular"))

    @pyqtSlot()
    def sendClipboard(self):
        self._cur("clipboard", "clipboard", "sendClipboard", ok=_("Lo que copiaste ya está en el celular"))

    @pyqtSlot(str)
    def sendText(self, text):
        text = text.strip()
        if text:
            self._cur("share", "share", "shareText", text, ok=_("Texto enviado al celular"))

    @pyqtSlot("QVariant")
    def sendFiles(self, urls):
        urls = urls.toVariant() if hasattr(urls, "toVariant") else urls
        lst = [u.toString() if hasattr(u, "toString") else str(u) for u in (urls or [])]
        lst = [u if "://" in u else QUrl.fromLocalFile(u).toString() for u in lst if u]
        if not lst:
            return
        n = len(lst)
        msg = _("Enviando 1 archivo al celular") if n == 1 else _("Enviando {0} archivos al celular").replace("{0}", str(n))
        # de a uno (una lista de Python viajaría por D-Bus como lista de variantes, no de textos)
        for i, u in enumerate(lst):
            if not self._cur("share", "share", "shareUrl", u, ok=msg if i == n - 1 else None):
                return

    @pyqtSlot()
    def browse(self):
        """Los archivos del celular en Archivos (se montan con sshfs)."""
        if DEMO:
            return self.toast.emit(_("Abriendo los archivos del celular…"))
        self.toast.emit(_("Abriendo los archivos del celular…"))
        p, I = self._dev_path(self._current, "sftp"), "org.kde.kdeconnect.device.sftp"
        ok = self.b.call(p, I, "mountAndWait", timeout=20000)
        dirs = self.b.call(p, I, "getDirectories") or {}
        where = next(iter(dirs.keys()), None) if isinstance(dirs, dict) and dirs else self.b.call(p, I, "mountPoint")
        if ok and where:
            subprocess.Popen(["quantum-files", str(where)], start_new_session=True)
        else:
            self.toast.emit(_("No se pudo abrir: en el celular, dale permiso de archivos a KDE Connect"))

    @pyqtSlot(str)
    def media_(self, action):
        self._cur("mprisremote", "mprisremote", "sendAction", action)
        QTimer.singleShot(500, self.refresh)

    @pyqtSlot(str)
    def dismiss(self, nid):
        if not DEMO:
            self.b.call(f"{self._dev_path(self._current, 'notifications')}/{nid}", "org.kde.kdeconnect.device.notifications.notification", "dismiss")
        self._notifs = [n for n in self._notifs if n["id"] != nid]
        self.changed.emit()

    @pyqtSlot(str)
    def setName(self, name):
        name = name.strip()[:40]
        if name and not DEMO:
            self.b.call(ROOT, "org.kde.kdeconnect.daemon", "setAnnouncedName", name)
        if name:
            self._myName = name
            self.toast.emit(_("Ahora tu PC se llama «{0}» en el celular").replace("{0}", name))
            self.changed.emit()

    @pyqtSlot()
    def openDownloads(self):
        subprocess.Popen(["quantum-files", self.downloads], start_new_session=True)

    # ------------------------------------------------------------ modo demostración (capturas y pruebas)
    def _demo(self):
        if not hasattr(self, "_dstate"):
            self._dstate = "paired" if DEMO == "1" else "pair"
            self._myName = "PC de Sofía"
        self._ready = True
        phone = {"id": "demo1", "name": "Galaxy A54 de Sofía", "type": "smartphone", "reachable": True,
                 "paired": self._dstate == "paired", "pairState": 3 if self._dstate == "paired" else 0, "battery": 78, "charging": False}
        tab = {"id": "demo2", "name": "Tablet de la casa", "type": "tablet", "reachable": True, "paired": False,
               "pairState": 2 if self._dstate == "pair" else 0, "battery": -1, "charging": False}
        self._devices = [phone, tab]
        self._current = "demo1" if phone["paired"] else ""
        if phone["paired"]:
            self._notifs = [
                {"id": "1", "app": "WhatsApp", "title": "Mamá", "text": "¿Llegas a almorzar? Hice porotos con riendas", "icon": "", "dismissable": True},
                {"id": "2", "app": "Discord", "title": "Quantum Linux · #general", "text": "Lauty: ¡ya salió la galería de estilos!", "icon": "", "dismissable": True},
                {"id": "3", "app": "Classroom", "title": "Tarea de Historia", "text": "Entrega el viernes a las 23:59", "icon": "", "dismissable": True},
            ]
            self._media = {"title": "Noche en órbita", "artist": "Quantum Radio", "playing": True, "player": "Spotify"}
        else:
            self._notifs, self._media = [], {}
        self.changed.emit()

    def _demo_action(self, did, method):
        if method in ("requestPairing", "acceptPairing"):
            self._dstate = "paired"
        elif method == "unpair":
            self._dstate = "pair"
        QTimer.singleShot(300, self._demo)


def send_cli(paths):
    """quantum-link --send: al primer celular vinculado y conectado, sin abrir la ventana."""
    app = QGuiApplication(sys.argv)
    b = Bus()
    ids = b.call(ROOT, "org.kde.kdeconnect.daemon", "devices", True, True) or []
    urls = [QUrl.fromLocalFile(os.path.abspath(p)).toString() for p in paths if os.path.exists(p)]
    def notify(t, body):
        subprocess.run(["notify-send", "-a", "Quantum Link", "-i", "quantum-link", t, body])
    if not ids:
        notify(_("No hay un celular conectado"), _("Abre Quantum Link para vincular tu celular (tienen que estar en el mismo Wi-Fi)."))
        subprocess.Popen([sys.executable, "-m", "quantum_link"], start_new_session=True)
        return 1
    if not urls:
        return 1
    name = b.prop(f"{ROOT}/devices/{ids[0]}", "org.kde.kdeconnect.device", "name", _("tu celular"))
    ok = True
    for u in urls:
        if b.call(f"{ROOT}/devices/{ids[0]}/share", "org.kde.kdeconnect.device.share", "shareUrl", u, timeout=8000) is None:
            ok = None
            break
    n = len(urls)
    if ok is None:
        notify(_("No se pudo enviar"), _("Tu celular no respondió. ¿Está conectado al mismo Wi-Fi?"))
        return 1
    notify(_("Enviando a ") + str(name), _("1 archivo") if n == 1 else _("{0} archivos").replace("{0}", str(n)))
    del app
    return 0


def main():
    if len(sys.argv) > 2 and sys.argv[1] == "--send":
        sys.exit(send_cli(sys.argv[2:]))
    os.environ.setdefault("QT_QUICK_CONTROLS_STYLE", "Basic")
    app = QGuiApplication(sys.argv)
    app.setApplicationName("Quantum Link")
    app.setDesktopFileName("quantum-link")
    app.setWindowIcon(QIcon.fromTheme("quantum-link", QIcon(str(HERE / "assets" / "quantum-link.svg"))))
    link = Link()
    engine = QQmlApplicationEngine()
    try:
        import quantum_i18n
        quantum_i18n.qml(engine)
    except ImportError:
        class _Tr(QObject):
            @pyqtSlot(str, result=str)
            def t(self, x):
                return x
        engine._tr = _Tr(engine)
        engine.rootContext().setContextProperty("tr", engine._tr)
    ctx = engine.rootContext()
    ctx.setContextProperty("link", link)
    ctx.setContextProperty("assetsDir", QUrl.fromLocalFile(str(HERE / "assets")).toString())
    engine.warnings.connect(lambda ws: [print("QML:", w.toString(), file=sys.stderr) for w in ws])
    engine.load(QUrl.fromLocalFile(str(HERE / "qml" / "Main.qml")))
    if not engine.rootObjects():
        sys.exit(1)
    sys.exit(app.exec())
