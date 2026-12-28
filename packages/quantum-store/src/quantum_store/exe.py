"""quantum-exe: abre programas de Windows (.exe, .msi, .msix, .appx) con Wine.

- Cada programa usa su propio prefijo Wine en ~/.local/share/quantum/exe/<id>/prefix.
- Un instalador (.exe de instalación o .msi) se ejecuta dentro de ese prefijo y, al
  terminar, se busca el ejecutable principal y se crea un lanzador en el menú de apps.
- Los .msix/.appx se descomprimen de forma segura y se lanza su ejecutable.
- El entorno conserva el idioma del sistema (o es_CL.UTF-8 si falta) para que Wine
  muestre la interfaz de Windows en español cuando el programa trae traducción.

Uso: quantum-exe ARCHIVO.exe|.msi|.msix|.appx
     quantum-exe --run-app ID
     quantum-exe --list
"""
import json
import os
import shutil
import sys
import threading
import urllib.parse
from pathlib import Path

from PyQt6.QtCore import QObject, QProcess, QTimer, QUrl, pyqtProperty, pyqtSignal, pyqtSlot
from PyQt6.QtGui import QFont, QFontDatabase, QGuiApplication, QIcon
from PyQt6.QtQml import QQmlApplicationEngine

from . import wine as W
from .app import IconProvider

HERE = Path(__file__).resolve().parent
CONFIG = Path(os.environ.get("XDG_CONFIG_HOME", Path.home() / ".config")) / "quantum" / "exe.json"
STATE = Path(os.environ.get("XDG_STATE_HOME", Path.home() / ".local" / "state")) / "quantum"


def arg_path(arg: str) -> Path:
    """Ruta normal o URI file:// (con %20, apóstrofos…); no recorta el prefijo a ciegas."""
    u = urllib.parse.urlparse(arg)
    if u.scheme == "file":
        return Path(urllib.parse.unquote(u.path))
    return Path(arg)


def load_prefs():
    try:
        return json.loads(CONFIG.read_text())
    except (OSError, ValueError):
        return {}


def save_prefs(data):
    CONFIG.parent.mkdir(parents=True, exist_ok=True)
    CONFIG.write_text(json.dumps(data))


class Exe(QObject):
    stateChanged = pyqtSignal()
    _prepared = pyqtSignal(object)

    def __init__(self, path: Path):
        super().__init__()
        self.path = path
        self._state = "ask"          # ask | installing | preparing | running | done | error
        self._line = ""
        self._colors = {}
        self._installed = None       # (exe, prefijo) cuando ya está listo para abrir
        self._slug = ""
        self._display = ""
        self._prefix = None
        self._package_exe = None
        self._before: set[str] = set()
        self._wait_left = 0
        self._installer_code = None
        self._installer_proc = None
        self._installer_timer = QTimer(self)
        self._installer_timer.setSingleShot(True)
        self._installer_timer.timeout.connect(self._installer_timeout)
        self._timed_out = False
        self._boot_proc = None
        self._boot_timer = QTimer(self)
        self._boot_timer.setSingleShot(True)
        self._boot_timer.timeout.connect(self._boot_timeout)
        self._boot_timed_out = False
        self._existing_launch = None
        try:
            self._colors = json.loads((STATE / "colors.json").read_text())
        except (OSError, ValueError):
            pass
        self._prepared.connect(self._on_prepared)

    @pyqtProperty(str, constant=True)
    def fileName(self): return self.path.name

    @pyqtProperty(bool, constant=True)
    def installer(self):
        return W.is_installer(self.path) or W.is_package(self.path)

    @pyqtProperty(bool, notify=stateChanged)
    def hasWine(self): return shutil.which("wine") is not None

    @pyqtProperty(str, notify=stateChanged)
    def state(self): return self._state

    @pyqtProperty(str, notify=stateChanged)
    def line(self): return self._line

    @pyqtProperty(bool, notify=stateChanged)
    def canOpen(self): return self._installed is not None

    @pyqtProperty("QVariant", constant=True)
    def colors(self): return self._colors

    def _set(self, state, line=""):
        self._state, self._line = state, line
        self.stateChanged.emit()

    @staticmethod
    def _apply_env(proc: QProcess, env: dict):
        pe = proc.processEnvironment()
        for k, v in env.items():
            pe.insert(k, str(v))
        proc.setProcessEnvironment(pe)

    def _read_proc(self, proc: QProcess):
        text = bytes(proc.readAll()).decode(errors="ignore").strip().splitlines()
        if text:
            self._line = text[-1][-100:]
            self.stateChanged.emit()

    def _proc(self, cmd, env=None, then=None, fail="Algo salió mal"):
        p = QProcess(self)
        p.setProcessChannelMode(QProcess.ProcessChannelMode.MergedChannels)
        if env:
            self._apply_env(p, env)

        def done(code, _status):
            if code == 0 and then:
                then()
            elif code != 0:
                self._set("error", fail)

        def failed(err):
            # Si el proceso ni arranca, `finished` no llega: hay que avisar aquí.
            if err == QProcess.ProcessError.FailedToStart:
                self._set("error", fail)

        p.readyRead.connect(lambda p=p: self._read_proc(p))
        p.finished.connect(done)
        p.errorOccurred.connect(failed)
        p.start(cmd[0], cmd[1:])
        return p

    @pyqtSlot(bool)
    def open(self, remember):
        if remember:
            save_prefs({**load_prefs(), "ask": False})
        if not self.hasWine:
            self._set("installing", "Instalando Wine (solo esta vez)…")
            self._proc(["pkexec", "pacman", "-Syu", "--needed", "--noconfirm",
                        "wine", "wine-mono", "wine-gecko"],
                       then=self._start, fail="No se pudo instalar Wine")
            return
        self._start()

    def _start(self):
        if (self.path.suffix.lower() in (".exe", ".com")
                and not W.looks_like_windows_exe(self.path)):
            self._set("error", "El archivo no parece un ejecutable de Windows válido.")
            return
        existing = W.find_app_by_source(self.path)
        if existing:
            self._slug, meta = existing
            self._display = W.clean_text(meta.get("name") or W.display_name(self.path))
            launch = Path(str(meta.get("launch") or ""))
            if launch.is_file():
                self._existing_launch = launch
        else:
            self._display = W.display_name(self.path)
            self._slug = W.unique_slug(self._display)
        self._prefix = W.prefix_path(self._slug)

        if W.is_package(self.path):
            self._set("preparing", "Desempaquetando el paquete…")

            def work():
                try:
                    res = W.unpack_msix(self.path, self._slug, self._display)
                except Exception as exc:  # se devuelve a la interfaz como error legible
                    res = exc
                self._prepared.emit(res)

            threading.Thread(target=work, daemon=True).start()
        elif W.is_installer(self.path):
            self._wait_left = 5
            self._ensure_prefix(self._start_installer)
        else:
            self._ensure_prefix(self._launch_portable)

    def _ensure_prefix(self, then):
        self._prefix.mkdir(parents=True, exist_ok=True)
        if (self._prefix / "system.reg").exists():
            then()
            return
        self._set("preparing", "Preparando el espacio de Wine (la primera vez tarda un poco)…")
        p = QProcess(self)
        p.setProcessChannelMode(QProcess.ProcessChannelMode.MergedChannels)
        self._apply_env(p, W.wine_env(self._prefix))

        def done(code, _status, then=then, p=p):
            if p is self._boot_proc:
                self._boot_timer.stop()
                self._boot_proc = None
            if self._boot_timed_out:
                return
            if code == 0:
                then()
            else:
                self._set("error", "No se pudo preparar Wine para este programa.")

        def failed(err, p=p):
            if err != QProcess.ProcessError.FailedToStart or p is not self._boot_proc:
                return
            self._boot_timer.stop()
            self._boot_proc = None
            self._set("error", "No se pudo preparar Wine para este programa.")

        p.readyRead.connect(lambda p=p: self._read_proc(p))
        p.finished.connect(done)
        p.errorOccurred.connect(failed)
        self._boot_proc = p
        self._boot_timed_out = False
        try:
            boot_limit = float(os.environ.get("QUANTUM_WINEBOOT_TIMEOUT", "600"))
        except ValueError:
            boot_limit = 600.0
        if boot_limit > 0:
            self._boot_timer.start(int(boot_limit * 1000))
        p.start("wineboot", ["-u"])

    def _boot_timeout(self):
        p = self._boot_proc
        if p is None or p.state() == QProcess.ProcessState.NotRunning:
            return
        self._boot_timed_out = True
        self._boot_proc = None
        p.kill()
        W.kill_prefix(self._prefix)
        self._set("error", "No se pudo preparar Wine para este programa.")

    # ------------------------------------------------------- paquetes .msix/.appx
    def _on_prepared(self, res):
        if isinstance(res, Exception):
            self._set("error", f"No pude abrir el paquete: {res}")
            return
        self._display = res.get("display") or self._display
        self._package_exe = res["exe"]
        self._ensure_prefix(self._start_msix)

    def _start_msix(self):
        exe = self._package_exe
        if not exe or not exe.is_file():
            self._set("error", "No encontré el ejecutable del paquete.")
            return
        W.save_app(self._slug, self._display, "msix", exe, self._prefix, self.path)
        W.write_desktop(self._slug, self._display)
        self._installed = (exe, self._prefix)
        try:
            W.spawn_wine(exe, self._prefix, cwd=exe.parent)
        except OSError as exc:
            self._set("error", f"No se pudo abrir con Wine: {exc}")
            return
        self._set("done", f"Abriendo {self._display}…")
        QTimer.singleShot(1800, QGuiApplication.quit)

    # -------------------------------------------------------------- portables
    def _launch_portable(self):
        W.save_app(self._slug, self._display, "portable", self.path, self._prefix, self.path)
        W.write_desktop(self._slug, self._display)
        try:
            W.spawn_wine(self.path, self._prefix)
        except OSError as exc:
            self._set("error", f"No se pudo abrir con Wine: {exc}")
            return
        self._set("done", f"Abriendo {self._display}…")
        QTimer.singleShot(1800, QGuiApplication.quit)

    # -------------------------------------------------------------- instaladores
    def _start_installer(self):
        self._before = W.snapshot_executables(self._prefix)
        self._set("running", f"Ejecutando {self.path.name}…")
        cmd = (["wine", "msiexec", "/i", str(self.path)] if self.path.suffix.lower() == ".msi"
               else ["wine", str(self.path)])
        p = QProcess(self)
        p.setProcessChannelMode(QProcess.ProcessChannelMode.MergedChannels)
        self._apply_env(p, W.wine_env(self._prefix))
        p.setWorkingDirectory(str(self.path.parent))
        p.readyRead.connect(lambda p=p: self._read_proc(p))
        p.finished.connect(lambda code, _status, p=p: self._installer_done(code, p))
        p.errorOccurred.connect(lambda err, p=p: self._installer_start_failed(err, p))
        self._installer_proc = p
        self._timed_out = False
        try:
            limit = float(os.environ.get("QUANTUM_EXE_TIMEOUT", "1800"))
        except ValueError:
            limit = 1800.0
        if limit > 0:
            self._installer_timer.start(int(limit * 1000))
        p.start(cmd[0], cmd[1:])

    def _installer_timeout(self):
        p = self._installer_proc
        if p is None or p.state() == QProcess.ProcessState.NotRunning:
            return
        self._timed_out = True
        p.kill()
        W.kill_prefix(self._prefix)
        try:
            p.waitForFinished(3000)
        except Exception:  # noqa: BLE001 (si Qt ya destruyó el proceso)
            pass
        self._set("error", "El instalador tardó demasiado y se cerró.")

    def _installer_start_failed(self, err, proc):
        if err != QProcess.ProcessError.FailedToStart or proc is not self._installer_proc:
            return
        self._installer_timer.stop()
        self._installer_proc = None
        self._set("error", "No se pudo ejecutar el instalador.")

    def _installer_done(self, code, proc=None):
        if proc is self._installer_proc:
            self._installer_timer.stop()
            self._installer_proc = None
        if self._timed_out:
            return
        self._installer_code = code
        self._check_installed()

    def _check_installed(self):
        found = W.new_executables(self._prefix, self._before, self._display)
        exe = found[0] if found else None
        if exe is None and self._existing_launch and self._existing_launch.is_file():
            exe = self._existing_launch
        if exe is not None:
            if W.is_generic_name(self._display):
                self._display = W.name_from_exe(exe)
            W.save_app(self._slug, self._display, "installer", exe, self._prefix, self.path)
            W.write_desktop(self._slug, self._display)
            self._installed = (exe, self._prefix)
            self._set("done", f"Listo: {self._display} está en tu menú de apps.")
            return
        if self._installer_code == 0 and self._wait_left > 0:
            self._wait_left -= 1
            self._set("running", "Esperando a que el instalador termine…")
            QTimer.singleShot(2000, self._check_installed)
            return
        if self._installer_code != 0:
            self._set("error", "El instalador terminó con errores.")
        else:
            self._set("error", "No encontré el programa instalado. Si terminó bien, agrégalo desde Fotón con «Ya está instalado».")

    @pyqtSlot()
    def openInstalled(self):
        if not self._installed:
            return
        exe, prefix = self._installed
        try:
            W.spawn_wine(exe, prefix, cwd=exe.parent)
        except OSError as exc:
            self._set("error", f"No se pudo abrir: {exc}")
            return
        self._set("done", f"Abriendo {self._display}…")
        QTimer.singleShot(1500, QGuiApplication.quit)

    @pyqtSlot()
    def searchStore(self):
        name = self.path.stem.split("_")[0].split("-")[0].replace("Setup", "").replace("setup", "").strip()
        QProcess.startDetached("quantum-store", ["--search", name or self.path.stem])
        QGuiApplication.quit()


def main():
    args = sys.argv[1:]
    if args and args[0] == "--run-app":
        if len(args) < 2:
            print("Uso: quantum-exe --run-app ID", file=sys.stderr)
            return 2
        meta = W.load_meta(args[1])
        if not meta:
            print(f"No existe la app {args[1]}", file=sys.stderr)
            return 1
        exe = Path(str(meta.get("launch") or ""))
        if not exe.is_file():
            print(f"No se encuentra el ejecutable: {exe}", file=sys.stderr)
            return 1
        if not shutil.which("wine"):
            print("Wine no está instalado.", file=sys.stderr)
            return 1
        prefix_raw = meta.get("prefix")
        prefix = Path(prefix_raw) if isinstance(prefix_raw, str) and prefix_raw else W.prefix_path(args[1])
        try:
            W.spawn_wine(exe, prefix, cwd=exe.parent)
        except OSError as exc:
            print(f"No se pudo abrir: {exc}", file=sys.stderr)
            return 1
        return 0
    if args and args[0] == "--list":
        for app_id, meta in W.list_apps():
            print(f"{app_id}\t{meta.get('name', '')}\t{meta.get('launch', '')}")
        return 0
    if not args:
        print("Uso: quantum-exe ARCHIVO.exe|.msi|.msix|.appx", file=sys.stderr)
        return 2
    path = arg_path(args[0]).resolve()
    if not path.is_file():
        print(f"No existe: {path}", file=sys.stderr)
        return 1

    # «Abrir siempre sin preguntar»: solo si ya se preparó este archivo antes
    if load_prefs().get("ask") is False and shutil.which("wine"):
        found = W.find_app_by_source(path)
        if found and found[1].get("kind") == "portable":
            app_id, meta = found
            exe = Path(str(meta.get("launch") or ""))
            if exe.is_file():
                prefix_raw = meta.get("prefix")
                prefix = Path(prefix_raw) if isinstance(prefix_raw, str) and prefix_raw else W.prefix_path(app_id)
                try:
                    W.spawn_wine(exe, prefix, cwd=exe.parent)
                    return 0
                except OSError:
                    pass

    app = QGuiApplication(sys.argv[:1])
    app.setApplicationName("quantum-exe")
    app.setDesktopFileName("quantum-exe")
    QIcon.setThemeName(os.environ.get("QUANTUM_ICON_THEME", "Papirus-Dark"))
    if "Inter" in QFontDatabase.families():
        app.setFont(QFont("Inter", 10))
    exe = Exe(path)
    engine = QQmlApplicationEngine()
    engine.addImageProvider("icon", IconProvider())
    # Theme.qml lee los colores desde «store.colors»
    engine.rootContext().setContextProperty("store", exe)
    engine.rootContext().setContextProperty("exe", exe)
    engine.warnings.connect(lambda ws: [print("QML:", w.toString(), file=sys.stderr) for w in ws])
    engine.load(QUrl.fromLocalFile(str(HERE / "qml" / "Exe.qml")))
    if not engine.rootObjects():
        return 1
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
