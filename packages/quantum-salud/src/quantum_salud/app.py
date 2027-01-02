"""Quantum Salud: revisa los problemas más comunes del sistema y los repara (PyQt6 + QML).

La revisión la hace /usr/lib/quantum/repair como usuario (sin contraseña); las reparaciones piden la
contraseña con pkexec y muestran el avance aquí mismo. También mide el almacenamiento, busca archivos
repetidos, revisa la salud del disco y puede revisar una vez al día en silencio (avisa solo si algo falla).

  quantum-salud               abre la app
  quantum-salud --notify      revisa sin ventana y avisa con una notificación si hay algo por arreglar

Variables para desarrollo:
  QUANTUM_REPAIR=/ruta/repair    otro ayudante (pruebas)
  QUANTUM_SALUD_SCREENSHOT=a.png guarda una captura y sale
"""
import datetime as dt
import fcntl
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

from PyQt6.QtCore import QObject, QProcess, QThread, QTimer, QUrl, pyqtProperty, pyqtSignal, pyqtSlot
from PyQt6.QtGui import QGuiApplication, QIcon
from PyQt6.QtQml import QQmlApplicationEngine

from .disk import scrub_counts

try:
    from quantum_i18n import _
except ImportError:          # sin el módulo de idiomas: en español
    def _(s):
        return s


HERE = Path(__file__).resolve().parent
HELPER = os.environ.get("QUANTUM_REPAIR", "/usr/lib/quantum/repair")
CONFIG = Path(os.environ.get("XDG_CONFIG_HOME", Path.home() / ".config"))
STATE = Path(os.environ.get("XDG_STATE_HOME", Path.home() / ".local" / "state")) / "quantum"
LIVE = Path("/run/archiso").exists()
ROOT_FIXES = {"unlock", "mirrors", "keyring", "update", "clean", "units", "smart"}
ORDER = ["unlock", "mirrors", "keyring", "update", "clean", "units", "keyboard", "userunits"]
FIX_LABEL = {"unlock": _("Quitar el candado"), "mirrors": _("Elegir servidores"), "keyring": _("Renovar claves"),
             "update": _("Terminar la actualización"), "clean": _("Liberar espacio"), "units": _("Reiniciar servicios"),
             "keyboard": _("Usar el teclado del inicio"), "userunits": _("Reiniciar")}
TIMER = "quantum-salud-check.timer"


def disk_report(raw):
    try:
        parsed = json.loads(raw)
    except ValueError:
        return {}
    return parsed if isinstance(parsed, dict) else {}


def disk_has_errors(report):
    return bool(report.get("kernel") or any((report.get("stats") or {}).values()))


def human(n):
    for u in ("B", "KB", "MB", "GB", "TB"):
        if n < 1024 or u == "TB":
            return (f"{n:.1f} {u}" if u not in ("B", "KB") else f"{int(n)} {u}").replace(".", ",")
        n /= 1024


def parse(out):
    rows = []
    for line in out.splitlines():
        p = line.split("|")
        if len(p) >= 5:
            rows.append({"id": p[0], "state": p[1], "title": p[2], "detail": p[3], "fix": p[4],
                         "label": FIX_LABEL.get(p[4], _("Reparar")), "root": p[4] in ROOT_FIXES})
    return rows


def score(rows):
    s = 100 - 20 * sum(r["state"] == "error" for r in rows) - 8 * sum(r["state"] == "warn" for r in rows)
    return max(5, min(100, s))


class DupeScan(QThread):
    """Archivos repetidos de 1 MB o más en la carpeta personal (sin carpetas ocultas)."""
    found = pyqtSignal(list)

    def run(self):
        home = str(Path.home())
        by_size = {}
        for root, dirs, files in os.walk(home):
            dirs[:] = [d for d in dirs if not d.startswith(".") and d not in ("node_modules", "venv")]
            for f in files:
                p = os.path.join(root, f)
                try:
                    if os.path.islink(p):
                        continue
                    n = os.path.getsize(p)
                except OSError:
                    continue
                if n >= 1 << 20:
                    by_size.setdefault(n, []).append(p)

        def digest(p, full):
            d = hashlib.sha1()
            with open(p, "rb") as fh:
                if not full:
                    d.update(fh.read(1 << 16))
                else:
                    for b in iter(lambda: fh.read(1 << 20), b""):
                        d.update(b)
            return d.hexdigest()

        groups = []
        for n, ps in by_size.items():
            if len(ps) < 2:
                continue
            for full in (False, True):
                buckets = {}
                for p in ps:
                    try:
                        buckets.setdefault(digest(p, full), []).append(p)
                    except OSError:
                        pass
                ps = [p for g in buckets.values() if len(g) > 1 for p in g]
                if not ps:
                    break
            if ps:
                for g in buckets.values():
                    if len(g) > 1:
                        groups.append([n, sorted(g, key=os.path.getmtime)])
        groups.sort(key=lambda g: -g[0] * (len(g[1]) - 1))
        self.found.emit(groups)


class Salud(QObject):
    changed = pyqtSignal()
    colorsChanged = pyqtSignal()
    workChanged = pyqtSignal()
    storageChanged = pyqtSignal()
    toast = pyqtSignal(str)

    def __init__(self):
        super().__init__()
        self._colors, self._serp = {}, False
        self._rows, self._checking, self._last = [], False, None
        self._disk, self._checking_disk = {}, False
        self._work, self._workText, self._workLog = "", "", []
        self._du, self._dupes, self._scanning = [], None, ""
        self._auto = self._timer_enabled()
        self._load_colors()
        t = QTimer(self, interval=3000, timeout=self._load_colors)
        t.start()

    # ------------------------------------------------------------ tema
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

    @pyqtProperty(bool, constant=True)
    def live(self): return LIVE

    # ------------------------------------------------------------ revisión
    @pyqtProperty("QVariant", notify=changed)
    def problems(self): return [r for r in self._rows if r["state"] in ("error", "warn", "info") and r["id"] != "restore"]

    @pyqtProperty("QVariant", notify=changed)
    def oks(self): return [r["title"] for r in self._rows if r["state"] == "ok"]

    @pyqtProperty(int, notify=changed)
    def score(self):
        rows = self._rows + ([{"state": "error"}] if disk_has_errors(self._disk) else [])
        return score(rows) if rows else 0

    @pyqtProperty(int, notify=changed)
    def todo(self):
        return sum(r["state"] in ("error", "warn") for r in self._rows) + int(disk_has_errors(self._disk))

    @pyqtProperty(bool, notify=changed)
    def canFixAll(self):
        return any(r["state"] in ("error", "warn") and r["fix"] for r in self._rows)

    @pyqtProperty(bool, notify=changed)
    def checking(self): return self._checking or self._checking_disk

    @pyqtProperty(str, notify=changed)
    def lastText(self):
        if not self._last:
            return ""
        m = int((dt.datetime.now() - self._last).total_seconds() // 60)
        return _("Última revisión: recién") if m < 1 else _("Última revisión: hace {0} min").format(m)

    @pyqtSlot()
    def check(self):
        if self.checking:
            return
        self._checking = True
        self._check_disk()
        p = QProcess(self)

        def done(*_a):
            self._rows = parse(bytes(p.readAllStandardOutput()).decode(errors="replace"))
            self._checking, self._last = False, dt.datetime.now()
            self.changed.emit()
            p.deleteLater()
        p.finished.connect(done)
        p.errorOccurred.connect(lambda error: done() if error == QProcess.ProcessError.FailedToStart else None)
        p.start(HELPER, ["check"])

    @pyqtProperty("QVariant", notify=changed)
    def diskStatus(self):
        if disk_has_errors(self._disk):
            return {"state": "error", "detail": _(
                "Tu disco está dando errores de lectura. Puede ser el disco o la memoria. "
                "Respalda tus archivos importantes cuanto antes."
            )}
        if self._checking_disk:
            return {"state": "info", "detail": _("Revisando…")}
        if self._disk.get("btrfs") is False:
            return {"state": "info", "detail": _("No aplica")}
        if self._disk.get("kernel") is not None and self._disk.get("stats") is not None:
            return {"state": "ok", "detail": _("Sin errores de lectura")}
        return {"state": "info", "detail": _("No se pudo completar la revisión del disco.")}

    def _check_disk(self):
        if self._checking_disk:
            return
        self._checking_disk = True
        self.changed.emit()
        p = QProcess(self)

        def done():
            self._disk = disk_report(bytes(p.readAllStandardOutput()))
            self._checking_disk = False
            self.changed.emit()
            p.deleteLater()

        p.finished.connect(done)
        p.errorOccurred.connect(lambda error: done() if error == QProcess.ProcessError.FailedToStart else None)
        p.start(HELPER, ["disk-check"])

    @pyqtSlot()
    def scrubDisk(self):
        if not LIVE and disk_has_errors(self._disk):
            self._run_root([], _("Revisando el disco…"), scrub=True)

    # ------------------------------------------------------------ reparar
    @pyqtProperty(str, notify=workChanged)
    def work(self): return self._work                       # "" | running | done | error

    @pyqtProperty(str, notify=workChanged)
    def workText(self): return self._workText

    @pyqtProperty(str, notify=workChanged)
    def workLog(self): return "\n".join(self._workLog[-6:])

    @pyqtSlot()
    def fixAll(self):
        self.fix([r["fix"] for r in self._rows if r["state"] in ("error", "warn") and r["fix"]])

    @pyqtSlot("QVariant")
    def fix(self, ids):
        ids = sorted(set(i for i in ids if i), key=lambda f: ORDER.index(f) if f in ORDER else 99)
        for i in ids:
            if i == "keyboard":
                subprocess.Popen(["quantum-theme", "set", "keyboard.layout", ""], start_new_session=True)
                subprocess.Popen(["quantum-theme", "set", "keyboard.variant", ""], start_new_session=True)
            elif i == "userunits":
                subprocess.Popen(["sh", "-c", "for u in $(systemctl --user --failed --no-legend --plain | awk '{print $1}'); "
                                  "do systemctl --user restart \"$u\"; done; systemctl --user reset-failed"])
        root = [i for i in ids if i in ROOT_FIXES]
        if not root:
            self.toast.emit(_("Listo"))
            QTimer.singleShot(1500, self.check)
            return
        self._run_root(root, _("Reparando…"))

    def _run_root(self, args, text, after=None, scrub=False):
        if self._work == "running":
            return
        self._work, self._workText, self._workLog = "running", text, []
        self.workChanged.emit()
        p = QProcess(self)
        p.setProcessChannelMode(QProcess.ProcessChannelMode.MergedChannels)

        def read():
            for line in bytes(p.readAll()).decode(errors="ignore").splitlines():
                line = re.sub(r"\x1b\[[0-9;]*m", "", line).strip()
                if not line:
                    continue
                if line.startswith("==>"):
                    self._workText = line[3:].strip()
                else:
                    self._workLog.append(line)
            self.workChanged.emit()

        def done(code, _st):
            if not scrub:
                read()
            if code in (126, 127):
                self._work, self._workText = "", ""
                self.toast.emit(_("No escribiste la contraseña: no cambió nada"))
            elif scrub:
                log = bytes(p.readAll()).decode(errors="replace")
                counts = scrub_counts(log) if code in (0, 3) else None
                self._work = "done" if code == 0 and counts and not counts[1] else "error"
                self._workText = _("Revisión del disco terminada.") if code in (0, 3) else _(
                    "No se pudo completar la revisión del disco."
                )
                if counts:
                    self._workLog = [_("Errores corregidos: {0}. Errores no corregibles: {1}.").format(*counts)]
                elif code in (0, 3):
                    self._workLog = [_("No se pudo leer el resumen de la revisión.")]
                if code == 3 or (counts and counts[1]):
                    self._workLog.append(_("Respalda tus archivos importantes y considera cambiar el disco."))
            else:
                self._work = "done" if code == 0 else "error"
                self._workText = _("Listo. Todo quedó reparado.") if code == 0 else _("Algunas cosas no se pudieron reparar.")
            self.workChanged.emit()
            if after:
                after()
            QTimer.singleShot(800, self.check)
            p.deleteLater()
        if not scrub:
            p.readyRead.connect(read)
        p.finished.connect(done)
        p.errorOccurred.connect(lambda error: done(127, None) if error == QProcess.ProcessError.FailedToStart else None)
        p.start("pkexec", [HELPER, "disk-scrub"] if scrub else [HELPER, "fix"] + list(args))

    @pyqtSlot()
    def closeWork(self):
        self._work, self._workText, self._workLog = "", "", []
        self.workChanged.emit()

    # ------------------------------------------------------------ almacenamiento
    @pyqtProperty("QVariant", notify=storageChanged)
    def disks(self):
        out = []
        for mp, name in (("/", _("Sistema")), ("/home", _("Tus archivos"))):
            try:
                st = os.statvfs(mp)
            except OSError:
                continue
            if mp == "/home":                 # en Btrfs /home es otro subvolumen del mismo disco: no se repite
                r = os.statvfs("/")
                if (r.f_blocks, r.f_bfree) == (st.f_blocks, st.f_bfree):
                    continue
            total, free = st.f_blocks * st.f_frsize, st.f_bavail * st.f_frsize
            out.append({"name": name, "used": (total - free) / max(1, total), "free": _("{0} libres").format(human(free))})
        return out

    @pyqtProperty(str, notify=storageChanged)
    def scanning(self): return self._scanning

    @pyqtProperty("QVariant", notify=storageChanged)
    def du(self): return self._du

    @pyqtProperty("QVariant", notify=storageChanged)
    def dupes(self):
        if self._dupes is None:
            return None
        g = self._dupes
        home = str(Path.home())
        return {"count": sum(len(x[1]) - 1 for x in g), "wasted": human(sum(n * (len(x) - 1) for n, x in g)),
                "groups": [{"size": human(n), "files": [p.replace(home, "~") for p in x[:3]], "more": max(0, len(x) - 3)} for n, x in g[:5]]}

    @pyqtSlot()
    def measure(self):
        if self._scanning:
            return
        self._scanning = "du"
        self.storageChanged.emit()
        p = QProcess(self)

        def done(*_a):
            home = str(Path.home())
            rows = []
            for line in bytes(p.readAllStandardOutput()).decode(errors="replace").splitlines():
                try:
                    n, path = line.split("\t", 1)
                except ValueError:
                    continue
                if path != home:
                    rows.append((int(n), path))
            rows.sort(reverse=True)
            total = sum(n for n, _p in rows) or 1
            self._du = [{"name": Path(x).name, "path": x, "size": human(n), "part": n / total} for n, x in rows[:6]]
            self._scanning = ""
            self.storageChanged.emit()
        p.finished.connect(done)
        p.start("du", ["-xb", "-d1", str(Path.home())])

    @pyqtSlot()
    def findDupes(self):
        if self._scanning:
            return
        self._scanning = "dupes"
        self.storageChanged.emit()
        self._scan = DupeScan(self)

        def got(groups):
            self._dupes, self._scanning = groups, ""
            self.storageChanged.emit()
        self._scan.found.connect(got)
        self._scan.start()

    @pyqtSlot()
    def trashDupes(self):
        extra = [p for _n, g in (self._dupes or []) for p in g[1:]]
        for i in range(0, len(extra), 50):
            subprocess.run(["gio", "trash", "--"] + extra[i:i + 50], capture_output=True)
        self.toast.emit(_("Las copias están en la papelera ({0}). Puedes recuperarlas desde ahí.").format(len(extra)))
        self._dupes = []
        self.storageChanged.emit()

    @pyqtSlot(str)
    def openPath(self, p):
        subprocess.Popen(["xdg-open", p], start_new_session=True)

    # ------------------------------------------------------------ disco
    @pyqtProperty(str, notify=storageChanged)
    def diskModel(self):
        try:
            src = subprocess.run(["findmnt", "-no", "SOURCE", "/"], capture_output=True, text=True, timeout=3).stdout.strip()
            src = re.sub(r"\[.*\]$", "", src)
            disk = subprocess.run(["lsblk", "-no", "PKNAME", src], capture_output=True, text=True, timeout=3).stdout.split()
            name = "/dev/" + disk[0] if disk else src
            model = subprocess.run(["lsblk", "-dno", "MODEL", name], capture_output=True, text=True, timeout=3).stdout.strip()
            return model or _("Disco del sistema")
        except (OSError, subprocess.SubprocessError, IndexError):
            return _("Disco del sistema")

    @pyqtProperty("QVariant", notify=storageChanged)
    def diskHealth(self):
        try:
            st, day = Path("/var/lib/quantum/disk-health").read_text().split()[:2]
        except (OSError, ValueError):
            return {"state": "", "when": _("Sin revisar todavía")}
        d = dt.date.fromisoformat(day)
        when = _("revisado hoy") if d == dt.date.today() else _("revisado el {0}").format(d.strftime("%d-%m"))
        return {"state": st, "when": when}

    @pyqtSlot()
    def checkDisk(self):
        self._run_root(["smart"], _("Revisando la salud del disco…"), after=self.storageChanged.emit)

    # ------------------------------------------------------------ revisión diaria
    def _timer_enabled(self):
        r = subprocess.run(["systemctl", "--user", "is-enabled", TIMER], capture_output=True, text=True)
        return r.stdout.strip() == "enabled"

    @pyqtProperty(bool, notify=changed)
    def auto(self): return self._auto

    @pyqtSlot(bool)
    def setAuto(self, on):
        subprocess.run(["systemctl", "--user", "enable" if on else "disable", "--now", TIMER], capture_output=True)
        self._auto = self._timer_enabled()
        self.changed.emit()

    @pyqtSlot()
    def openCronos(self):
        subprocess.Popen(["quantum-cronos"], start_new_session=True)


def notify_disk(report):
    """Avisa una vez por arranque y conserva los contadores de Btrfs entre arranques."""
    if not report.get("btrfs") or (report.get("kernel") is None and report.get("stats") is None):
        return
    try:
        boot = Path("/proc/sys/kernel/random/boot_id").read_text().strip()
        STATE.mkdir(parents=True, exist_ok=True)
        path = STATE / "salud-disk.json"
        with path.with_suffix(".lock").open("a") as lock:
            fcntl.flock(lock, fcntl.LOCK_EX)
            old = disk_report(path.read_bytes()) if path.exists() else {}
            old_kernel = old.get("kernel", 0) if old.get("boot") == boot else 0
            old_stats = old.get("stats", {})
            kernel, stats = report.get("kernel"), report.get("stats")
            new_errors = (kernel is not None and kernel > old_kernel) or any(
                value > old_stats.get(key, 0) for key, value in (stats or {}).items()
            )
            notified = old.get("notified")
            if new_errors and notified != boot:
                notice = subprocess.run([
                    "notify-send", "-a", "Quantum Salud", "-i", "quantum-salud", "-u", "critical",
                    _("Quantum Salud: tu disco está dando errores."), _("Abre Salud para revisar."),
                ], capture_output=True, timeout=10)
                if notice.returncode != 0:
                    return
                notified = boot
            snapshot = {"boot": boot, "notified": notified, "kernel": old_kernel if kernel is None else kernel,
                        "stats": old_stats if stats is None else stats}
            pending = path.with_suffix(".tmp")
            pending.write_text(json.dumps(snapshot))
            pending.replace(path)
    except (OSError, subprocess.SubprocessError):
        return


def notify_check():
    """Revisión diaria en silencio: solo avisa si hay algo por arreglar."""
    try:
        disk = subprocess.run([HELPER, "disk-check"], capture_output=True, timeout=55)
        if disk.returncode == 0:
            notify_disk(disk_report(disk.stdout))
    except (OSError, subprocess.SubprocessError):
        pass
    try:
        out = subprocess.run([HELPER, "check"], capture_output=True, text=True, timeout=120).stdout
    except (OSError, subprocess.SubprocessError):
        return 0
    rows = parse(out)
    bad = [r for r in rows if r["state"] in ("error", "warn")]
    if not bad or not shutil.which("notify-send"):
        return 0
    title = _("Quantum Salud encontró {0} cosa(s) por arreglar").format(len(bad))
    body = bad[0]["title"] + (_(" y {0} más").format(len(bad) - 1) if len(bad) > 1 else "")
    r = subprocess.run(["notify-send", "-a", "Quantum Salud", "-i", "quantum-salud", "--action=open=" + _("Arreglar"),
                        "--wait", title, body], capture_output=True, text=True)
    if r.stdout.strip() == "open":
        subprocess.Popen(["quantum-salud"], start_new_session=True)
    return 0


def main():
    if "--notify" in sys.argv:
        sys.exit(notify_check())
    os.environ.setdefault("QT_QUICK_CONTROLS_STYLE", "Basic")
    app = QGuiApplication(sys.argv)
    app.setApplicationName("Quantum Salud")
    app.setDesktopFileName("quantum-salud")
    app.setWindowIcon(QIcon.fromTheme("quantum-salud", QIcon(str(HERE / "assets" / "quantum-salud.svg"))))
    s = Salud()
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
    ctx.setContextProperty("salud", s)
    ctx.setContextProperty("assetsDir", QUrl.fromLocalFile(str(HERE / "assets")).toString())
    engine.warnings.connect(lambda ws: [print("QML:", w.toString(), file=sys.stderr) for w in ws])
    engine.load(QUrl.fromLocalFile(str(HERE / "qml" / "Main.qml")))
    if not engine.rootObjects():
        sys.exit(1)
    QTimer.singleShot(300, s.check)
    shot = os.environ.get("QUANTUM_SALUD_SCREENSHOT")
    if shot:
        win = engine.rootObjects()[0]
        QTimer.singleShot(int(os.environ.get("QUANTUM_SALUD_SHOT_MS", "5000")), lambda: (win.grabWindow().save(shot), app.quit()))
    sys.exit(app.exec())
