"""Andrómeda: apps de Android en Quantum Linux, fácil (PyQt6 + QML).

Uso: andromeda [archivo.apk|.xapk|.apkm|.apks]
Para capturas de desarrollo: ANDROMEDA_SCREENSHOT=archivo.png (y ANDROMEDA_DEMO=1 sin Waydroid)
"""
import json
import os
import sys
import threading
from pathlib import Path

from PyQt6.QtCore import QObject, QProcess, QTimer, QUrl, pyqtProperty, pyqtSignal, pyqtSlot
from PyQt6.QtGui import QFont, QFontDatabase, QGuiApplication, QIcon
from PyQt6.QtQml import QQmlApplicationEngine

from quantum_store.app import IconProvider, WebImageProvider

from . import android as A
try:
    from quantum_i18n import _
except ImportError:          # sin el módulo de idiomas: en español
    def _(s):
        return s

HERE = Path(__file__).resolve().parent
STATE = Path(os.environ.get("XDG_STATE_HOME", Path.home() / ".local" / "state")) / "quantum"


class Andromeda(QObject):
    changed = pyqtSignal()          # estado de Android y lista de apps
    setupChanged = pyqtSignal()
    jobsChanged = pyqtSignal()
    resultsChanged = pyqtSignal()
    colorsChanged = pyqtSignal()
    featuredChanged = pyqtSignal()
    detailsChanged = pyqtSignal()
    toast = pyqtSignal(str)
    _bg = pyqtSignal(str, object)
    _tick = pyqtSignal(str, float)

    def __init__(self):
        super().__init__()
        self._status, self._apps, self._colors = "uninitialized", [], {}
        self._setup = {"busy": False, "step": "", "progress": 0, "error": ""}
        self._jobs = {}                 # paquete o archivo -> {"name", "progress", "phase"}
        self._results, self._searching, self._query = [], False, ""
        self._details = {"open": False, "loading": False, "pkg": "", "info": {}}
        self._starting = False
        self._proc = None
        self._icons = {}
        self._bg.connect(self._done)
        self._tick.connect(self._on_tick)
        self._load_colors()
        QTimer(self, interval=1500, timeout=self._load_colors).start()
        # las apps se instalan también desde Aurora Store (dentro de Android)
        QTimer(self, interval=8000, timeout=self.refresh).start()

    # ---------------------------------------------------------------- propiedades
    @pyqtProperty(str, notify=changed)
    def status(self): return "starting" if self._starting else self._status

    @pyqtProperty("QVariant", notify=changed)
    def apps(self): return self._apps

    @pyqtProperty("QVariant", notify=setupChanged)
    def setup(self): return self._setup

    @pyqtProperty("QVariant", notify=jobsChanged)
    def jobs(self): return self._jobs

    @pyqtProperty("QVariant", notify=resultsChanged)
    def results(self): return {"items": self._results, "busy": self._searching, "query": self._query}

    @pyqtProperty("QVariant", notify=colorsChanged)
    def colors(self): return self._colors

    @pyqtProperty("QVariant", notify=detailsChanged)
    def details(self): return self._details

    @pyqtSlot(str, result=str)
    def permissionLabel(self, perm):
        return A.permission_label(perm)

    @pyqtProperty("QVariant", notify=featuredChanged)
    def featured(self):
        ic = lambda i: self._icons.get(i) or A._choose_icon(i) or A.icon_url(i)
        tr = lambda rows: [{"id": i, "name": n, "summary": _(s), "icon": ic(i)} for i, n, s in rows]
        return {"games": tr(A.FEATURED["games"]), "apps": tr(A.FEATURED["apps"]),
                "aurora": {"id": A.AURORA, "name": "Aurora Store", "icon": ic(A.AURORA)}}

    def load_icons(self):
        rows = [(i, n) for k in ("games", "apps") for i, n, _s in A.FEATURED[k]] + [(A.AURORA, "Aurora Store")]
        self._run("icons", A.resolve_icons, rows, self._emit_icon)

    def _emit_icon(self, pkg, url):
        # desde el hilo de fondo: la señal llega por cola a _done y la IU se
        # actualiza icono a icono en vez de esperar a que termine todo el lote
        self._bg.emit("icon-one", (pkg, url))

    # ---------------------------------------------------------------- hilos
    def _run(self, tag, fn, *args):
        def work():
            try:
                res = fn(*args)
            except Exception as e:          # noqa: BLE001 (se muestra como aviso)
                res = e
            self._bg.emit(tag, res)
        threading.Thread(target=work, daemon=True).start()

    def _load_colors(self):
        try:
            c = json.loads((STATE / "colors.json").read_text())
        except (OSError, ValueError):
            c = {}
        if c != self._colors:
            self._colors = c
            self.colorsChanged.emit()

    def _on_tick(self, key, p):
        if key in self._jobs:
            self._jobs[key] = {**self._jobs[key], "progress": p}
            self.jobsChanged.emit()

    def _done(self, tag, res):
        err = isinstance(res, Exception)
        if tag == "refresh" and not err:
            st, apps = res
            if (st, apps) != (self._status, self._apps):
                self._status, self._apps = st, apps
                self.changed.emit()
        elif tag == "start":
            self._starting = False
            if err or not res:
                self.toast.emit(_("Android no pudo encender. Prueba otra vez o reinicia el PC."))
            self.refresh()
            self.changed.emit()
        elif tag == "icon-one" and not err:
            pkg, url = res
            if self._icons.get(pkg) != url:
                self._icons[pkg] = url
                self.featuredChanged.emit()
        elif tag == "icons" and not err:
            self._icons = res
            self.featuredChanged.emit()
        elif tag == "search":
            q, items = res if not err else (self._query, [])
            if q == self._query:
                self._results, self._searching = items, False
                self.resultsChanged.emit()
            if err:
                self.toast.emit(_("No pude buscar. Revisa tu internet."))
        elif tag == "aurora":
            if not err and res:
                self.toast.emit(_("Buscando en Aurora Store…"))
            elif any(a["id"] == A.AURORA for a in self._apps):
                self.toast.emit(_("No pude abrir Aurora Store."))
            else:
                self.toast.emit(_("Instalando Aurora Store… vuelve a pulsar para buscar."))
                self.install(A.AURORA, "Aurora Store")
        elif tag.startswith("details:"):
            pkg = tag[8:]
            if pkg == self._details.get("pkg"):
                if err:
                    self._details = {**self._details, "loading": False}
                else:
                    self._details = {"open": True, "loading": False, "pkg": pkg, "info": res}
                self.detailsChanged.emit()
        elif tag.startswith("install:"):
            key = tag[8:]
            job = self._jobs.pop(key, {})
            self.jobsChanged.emit()
            name = job.get("name", key)
            if err:
                msg = str(res)
                if msg == "android":
                    self.toast.emit(_("Android no pudo encender. Prueba otra vez o reinicia el PC."))
                elif "adb" in msg or ("Android" in msg and "conectar" in msg):
                    self.toast.emit(_("Para lotes .xapk/.apkm/.apks hace falta android-tools (adb) y conexión con Android."))
                elif "urlopen" in msg or "HTTP" in msg:
                    self.toast.emit(_("No pude instalar {0}. Revisa tu internet.").format(name))
                elif msg in ("formato", "apk") or "APK" in msg or "ZIP" in msg or "lote" in msg or "paquete" in msg:
                    self.toast.emit(_("{0} no es un paquete de Android válido.").format(name))
                else:
                    self.toast.emit(_("{0} no se pudo instalar en Android.").format(name))
            else:
                self.toast.emit(_("{0} está lista. La encuentras en Mis apps y en el menú Inicio.").format(name))
            self.refresh()
        elif tag.startswith("remove:"):
            self.toast.emit(_("No pude desinstalar {0}.").format(tag[7:]) if err else _("{0} se desinstaló").format(tag[7:]))
            self.refresh()

    # ---------------------------------------------------------------- acciones
    @pyqtSlot()
    def refresh(self):
        def work():
            st = A.status()
            return st, (A.apps() if st == "running" else self._apps if st == "stopped" else [])
        self._run("refresh", work)

    @pyqtSlot()
    def prepare(self):
        """Primera vez: descarga Android y lo deja listo (pide la contraseña)."""
        if self._setup["busy"]:
            return
        self._setup = {"busy": True, "step": "auth", "progress": 0, "error": ""}
        self.setupChanged.emit()
        if A.DEMO:
            self._demo_setup(0)
            return
        p = QProcess(self)
        p.setProcessChannelMode(QProcess.ProcessChannelMode.MergedChannels)
        p.readyReadStandardOutput.connect(lambda: self._setup_output(p))
        p.finished.connect(lambda code, _s: self._setup_finished(code))
        p.start("pkexec", [A.SETUP])
        self._proc = p

    def _demo_setup(self, i):
        steps = [("descargar", 20), ("descargar", 55), ("descargar", 90), ("grafica", 92), ("arm", 96), ("servicio", 100)]
        if i >= len(steps):
            self._setup_finished(0)
            return
        self._setup = {**self._setup, "step": steps[i][0], "progress": steps[i][1]}
        self.setupChanged.emit()
        QTimer.singleShot(700, lambda: self._demo_setup(i + 1))

    def _setup_output(self, p):
        for line in bytes(p.readAllStandardOutput()).decode(errors="replace").splitlines():
            if line.startswith("PASO:"):
                self._setup = {**self._setup, "step": line[5:]}
            elif line.startswith("AVANCE:"):
                try:
                    self._setup = {**self._setup, "progress": int(line[7:])}
                except ValueError:
                    pass
            elif line.startswith("ERROR:"):
                self._setup = {**self._setup, "error": line[6:]}
        self.setupChanged.emit()

    def _setup_finished(self, code):
        err = self._setup.get("error")
        if code in (126, 127) and not err:
            err = "cancelado"               # no se escribió la contraseña
        elif code != 0 and not err:
            err = "otro"
        self._setup = {"busy": False, "step": "listo" if not err else self._setup.get("step", ""),
                       "progress": 100 if not err else self._setup.get("progress", 0), "error": err or ""}
        self.setupChanged.emit()
        if not err:
            self._status = "stopped"
            self.toggleAndroid()            # encenderlo por primera vez

    @pyqtSlot()
    def toggleAndroid(self):
        if self._starting:
            return
        if self._status == "running":
            self._run("refresh", lambda: (A.stop_session(), ("stopped", self._apps))[1])
            self._status = "stopped"
            self.changed.emit()
        else:
            self._starting = True
            self.changed.emit()
            self._run("start", A.start_session)

    @pyqtSlot(str)
    def launch(self, pkg):
        A.launch(pkg)

    @pyqtSlot(str, str)
    def install(self, pkg, name):
        """Desde F-Droid: descarga el APK y lo instala."""
        if pkg in self._jobs:
            return
        self._jobs[pkg] = {"name": name, "progress": 0, "phase": "download"}
        self.jobsChanged.emit()

        def work():
            apk = A.download_apk(pkg, lambda p: self._tick.emit(pkg, p))
            self._jobs[pkg] = {**self._jobs.get(pkg, {}), "phase": "install"}
            self._tick.emit(pkg, 1.0)
            return A.install_apk(apk)
        self._run("install:" + pkg, work)

    @pyqtSlot(str)
    def installFile(self, url):
        """Un .apk/.xapk/.apkm/.apks del PC (doble clic, arrastrado o elegido)."""
        path = QUrl(url).toLocalFile() if url.startswith("file:") else url
        if not path.lower().endswith(A.apk.SUPPORTED_EXTENSIONS) or not os.path.exists(path):
            self.toast.emit(_("Ese archivo no es un paquete de Android (.apk, .xapk, .apkm o .apks)."))
            return
        key = "file:" + path
        self._jobs[key] = {"name": Path(path).stem, "progress": 0.05, "phase": "install"}
        self.jobsChanged.emit()
        self._run("install:" + key, A.install_apk, path)

    @pyqtSlot(str, str, str)
    def openDetails(self, pkg, name="", summary=""):
        """Abre la ficha de una app (instalada o de F-Droid) y carga sus datos."""
        pkg = (pkg or "").strip()
        if not pkg:
            return
        hint = {"name": name or pkg}
        if summary:
            hint["summary"] = summary
        self._details = {"open": True, "loading": True, "pkg": pkg, "info": {"package": pkg, **hint}}
        self.detailsChanged.emit()
        self._run("details:" + pkg, A.package_details, pkg, hint)

    @pyqtSlot()
    def closeDetails(self):
        if not self._details.get("open"):
            return
        self._details = {"open": False, "loading": False, "pkg": "", "info": {}}
        self.detailsChanged.emit()

    @pyqtSlot(str)
    def searchAurora(self, query):
        """Busca el texto en Aurora Store; si no está instalado, lo instala."""
        query = (query or "").strip()
        if not query:
            return
        self._run("aurora", A.open_aurora_search, query)

    @pyqtSlot(str, str)
    def installDetail(self, pkg, name):
        if not pkg or (any(a["id"] == pkg for a in self._apps)):
            return
        self.closeDetails()
        self.install(pkg, name or pkg)

    @pyqtSlot(str, str)
    def remove(self, pkg, name):
        self._run("remove:" + name, A.remove, pkg)

    @pyqtSlot(str)
    def search(self, q):
        q = q.strip()
        self._query = q
        if len(q) < 2:
            self._results, self._searching = [], False
            self.resultsChanged.emit()
            return
        self._searching = True
        self.resultsChanged.emit()
        self._run("search", lambda: (q, A.search(q)))

    @pyqtSlot()
    def uninstallAndroid(self):
        """Borra Android y todas sus apps (libera varios GB)."""
        if A.DEMO:
            return
        p = QProcess(self)
        p.finished.connect(lambda code, _s: (self.toast.emit(_("Android se quitó de tu PC.") if code == 0 else _("No se quitó nada.")),
                                             self.refresh()))
        p.start("pkexec", [A.SETUP, "--quitar"])
        self._proc = p


def main():
    app = QGuiApplication(sys.argv)
    app.setApplicationName("andromeda")
    app.setDesktopFileName("andromeda")
    QIcon.setThemeName(os.environ.get("QUANTUM_ICON_THEME", "Papirus-Dark"))
    app.setWindowIcon(QIcon.fromTheme("andromeda"))
    if "Inter" in QFontDatabase.families():
        app.setFont(QFont("Inter", 10))
    a = Andromeda()
    a._status = A.status()
    A.cleanup_bundles()
    a.load_icons()
    if a._status == "running":
        a._apps = A.apps()
    engine = QQmlApplicationEngine()
    try:
        import quantum_i18n
        quantum_i18n.qml(engine)          # tr.t("…") en QML
    except ImportError:
        class _Tr(QObject):
            @pyqtSlot(str, result=str)
            def t(self, s):
                return s
        engine._tr = _Tr(engine)
        engine.rootContext().setContextProperty("tr", engine._tr)
    engine.addImageProvider("icon", IconProvider())
    engine.addImageProvider("web", WebImageProvider())
    engine.rootContext().setContextProperty("andromeda", a)
    engine.rootContext().setContextProperty("store", a)       # Theme.qml lee store.colors
    engine.rootContext().setContextProperty("startTab", os.environ.get("ANDROMEDA_TAB", ""))
    engine.warnings.connect(lambda ws: [print("QML:", w.toString(), file=sys.stderr) for w in ws])
    engine.load(QUrl.fromLocalFile(str(HERE / "qml" / "Main.qml")))
    if not engine.rootObjects():
        return 1
    # abrir con un .apk/.xapk/.apkm/.apks (doble clic o arrastrar): instalarlo
    for arg in sys.argv[1:]:
        if arg.lower().endswith((".apk", ".xapk", ".apkm", ".apks", ".zip")):
            QTimer.singleShot(400, lambda f=arg: a.installFile(os.path.abspath(f)))
    win = engine.rootObjects()[0]
    if os.environ.get("ANDROMEDA_SIZE"):
        w, h = map(int, os.environ["ANDROMEDA_SIZE"].split("x"))
        win.setProperty("width", w)
        win.setProperty("height", h)
    shot = os.environ.get("ANDROMEDA_SCREENSHOT")
    if shot:
        QTimer.singleShot(int(os.environ.get("ANDROMEDA_WAIT", "3000")), lambda: (win.grabWindow().save(shot), app.quit()))
    # Atajo de desarrollo para capturas de la ficha sin clics.
    if os.environ.get("ANDROMEDA_DETAILS"):
        QTimer.singleShot(int(os.environ.get("ANDROMEDA_DETAILS_WAIT", "600")),
                          lambda: a.openDetails(os.environ["ANDROMEDA_DETAILS"],
                                                os.environ.get("ANDROMEDA_DETAILS_NAME", "")))
    return app.exec()
