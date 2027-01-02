"""Quantum Store: la tienda de apps de Quantum Linux (PyQt6 + QML).

Uso: quantum-store [--page inicio|juegos|instaladas]
Variables para desarrollo:
  QUANTUM_STORE_DRYRUN=1   no instala nada: solo muestra los comandos
  QUANTUM_STORE_SCREENSHOT=archivo.png  guarda capturas de cada página y sale
"""
import argparse
import hashlib
import http.client
import ipaddress
import socket
import urllib.parse
import json
import os
import re
import shutil
import subprocess
import sys
import threading
import time
import urllib.request
from pathlib import Path

from PyQt6.QtCore import (Qt, QObject, QMetaObject, Q_ARG, QProcess, QProcessEnvironment, QSize, QTimer, QUrl, pyqtProperty, pyqtSignal, pyqtSlot)
from PyQt6.QtGui import QFont, QFontDatabase, QGuiApplication, QIcon, QImage
from PyQt6.QtQml import QQmlApplicationEngine
from PyQt6.QtQuick import QQuickImageProvider

from .backends import CACHE, SOURCES, UA, item
try:
    from quantum_i18n import _
except ImportError:          # sin el módulo de idiomas: en español
    def _(s):
        return s


HERE = Path(__file__).resolve().parent
DRYRUN = bool(os.environ.get("QUANTUM_STORE_DRYRUN"))
STATE = Path(os.environ.get("XDG_STATE_HOME", Path.home() / ".local" / "state")) / "quantum"

# Destacados de la portada (Flathub): apps que más piden quienes vienen de Windows
HERO = [
    {"id": "com.valvesoftware.Steam", "title": _("Steam"), "text": _("Tus juegos de Windows, aquí. Proton incluido."),
     "a": "#1B2838", "b": "#2A475E"},
    {"id": "com.discordapp.Discord", "title": _("Discord"), "text": _("Habla con tus amigos mientras juegas."),
     "a": "#404EED", "b": "#5865F2"},
    {"id": "com.spotify.Client", "title": _("Spotify"), "text": _("Toda tu música, en tu PC."),
     "a": "#0B6B30", "b": "#1DB954"},
    {"id": "com.obsproject.Studio", "title": _("OBS Studio"), "text": _("Graba y transmite tus partidas."),
     "a": "#1E1F26", "b": "#4B4D5C"},
]


class IconProvider(QQuickImageProvider):
    """image://icon/<nombre> → ícono del tema (Papirus), con respaldo genérico."""

    def __init__(self):
        super().__init__(QQuickImageProvider.ImageType.Image)

    def requestImage(self, name, requested):
        s = requested if requested.width() > 0 else QSize(128, 128)
        icon = QIcon.fromTheme(name)
        if icon.isNull():
            icon = QIcon.fromTheme(name.split(".")[-1].lower())
        if icon.isNull():
            icon = QIcon.fromTheme("package-x-generic")
        img = icon.pixmap(s).toImage()
        return img, img.size()


MAX_IMAGE_BYTES = 8 * 1024 * 1024
IMAGE_TIMEOUT = 15.0
IMAGE_CACHE_MAX_BYTES = 256 * 1024 * 1024


def _resolve_public(host: str, port: int = 443):
    """Resuelve una vez y devuelve solo info de IPs publicas; lista vacia si hay alguna privada."""
    if not host:
        return []
    try:
        infos = socket.getaddrinfo(host, port, type=socket.SOCK_STREAM)
    except OSError:
        return []
    good = []
    for info in infos:
        addr = str(info[4][0]).split("%", 1)[0]
        try:
            ip = ipaddress.ip_address(addr)
        except ValueError:
            return []
        if isinstance(ip, ipaddress.IPv6Address) and ip.ipv4_mapped is not None:
            ip = ip.ipv4_mapped
        if not ip.is_global:
            return []
        good.append(info)
    return good


def _host_is_public(host: str) -> bool:
    """True solo si todas las IPs resueltas son publicas (bloquea localhost/LAN)."""
    return bool(_resolve_public(host, 443))


def _safe_image_url(url: str, resolve: bool = True) -> bool:
    """Solo https, sin credenciales y, si resolve, con host publico (anti-SSRF)."""
    try:
        parts = urllib.parse.urlsplit(url)
        _ = parts.port
    except ValueError:
        return False
    if parts.scheme != "https" or not parts.hostname or parts.username or parts.password:
        return False
    return not resolve or _host_is_public(parts.hostname)


class _SafeRedirectHandler(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        if not _safe_image_url(newurl):
            raise OSError("redireccion de imagen no permitida")
        return super().redirect_request(req, fp, code, msg, headers, newurl)


class _PinnedHTTPSConnection(http.client.HTTPSConnection):
    """HTTPS conectando a la IP ya validada (evita DNS rebinding entre comprobar y conectar)."""

    def connect(self):
        infos = _resolve_public(self.host, self.port)
        if not infos:
            raise OSError("host sin IP publica")
        last = None
        for family, socktype, proto, _canon, sockaddr in infos:
            sock = None
            try:
                sock = socket.socket(family, socktype, proto)
                if self.timeout is not socket._GLOBAL_DEFAULT_TIMEOUT:
                    sock.settimeout(self.timeout)
                if self.source_address:
                    sock.bind(self.source_address)
                sock.connect(sockaddr)
                if self._tunnel_host:
                    self.sock = sock
                    self._tunnel()
                    sock = self.sock
                self.sock = self._context.wrap_socket(sock, server_hostname=self._tunnel_host or self.host)
                return
            except OSError as exc:
                last = exc
                if sock is not None:
                    try:
                        sock.close()
                    except OSError:
                        pass
        raise last or OSError("no se pudo conectar")


class _PinnedHTTPSHandler(urllib.request.HTTPSHandler):
    def https_open(self, req):
        return self.do_open(_PinnedHTTPSConnection, req, context=self._context)


_IMAGE_OPENER = urllib.request.build_opener(_SafeRedirectHandler(), _PinnedHTTPSHandler())


def _read_capped(resp, limit: int, deadline: float) -> bytes:
    parts: list[bytes] = []
    total = 0
    while True:
        if time.monotonic() > deadline:
            raise TimeoutError("imagen: tiempo agotado")
        chunk = resp.read(1 << 16)
        if not chunk:
            break
        total += len(chunk)
        if total > limit:
            raise ValueError("imagen demasiado grande")
        parts.append(chunk)
    return b"".join(parts)


def _prune_image_cache(images_dir: Path, keep: Path) -> None:
    try:
        files = [p for p in images_dir.iterdir() if p.is_file() and p != keep]
        files.sort(key=lambda p: p.stat().st_mtime)
        total = sum(p.stat().st_size for p in files)
        for p in files:
            if total <= IMAGE_CACHE_MAX_BYTES:
                break
            try:
                size = p.stat().st_size
                p.unlink()
                total -= size
            except OSError:
                pass
    except OSError:
        pass


class WebImageProvider(QQuickImageProvider):
    """image://web/<url> -> iconos y capturas de internet guardados en disco."""

    TTL = 7 * 24 * 3600

    def __init__(self):
        super().__init__(QQuickImageProvider.ImageType.Image)

    def requestImage(self, url, requested):
        url = urllib.parse.unquote(url)
        if not _safe_image_url(url):
            return QImage(), QSize()
        path = CACHE / "images" / hashlib.sha1(url.encode()).hexdigest()
        fresh = False
        try:
            fresh = path.is_file() and (time.time() - path.stat().st_mtime) < self.TTL
        except OSError:
            fresh = False
        if not fresh:
            try:
                req = urllib.request.Request(url, headers={"User-Agent": UA})
                deadline = time.monotonic() + IMAGE_TIMEOUT
                with _IMAGE_OPENER.open(req, timeout=min(IMAGE_TIMEOUT, 10)) as r:
                    if not (r.headers.get_content_type() or "").startswith("image/"):
                        return QImage(), QSize()
                    if not _safe_image_url(r.geturl()):
                        return QImage(), QSize()
                    data = _read_capped(r, MAX_IMAGE_BYTES, deadline)
                # No cachear bytes que no decodifican como imagen (Content-Type es
                # controlado por el servidor y no basta para validar el contenido).
                if not data or QImage.fromData(data).isNull():
                    return QImage(), QSize()
                path.parent.mkdir(parents=True, exist_ok=True)
                tmp = path.with_name(f"{path.name}.{os.getpid()}.{threading.get_ident()}.tmp")
                tmp.write_bytes(data)
                tmp.replace(path)
                _prune_image_cache(path.parent, path)
            except (OSError, ValueError, TimeoutError):
                # Si la red falla y habia una copia valida, se sirve la copia.
                if not path.is_file():
                    return QImage(), QSize()
        img = QImage(str(path))
        if img.isNull():
            # Cache envenenada/corrupta: se descarta para que el siguiente intento la renueve.
            try:
                path.unlink()
            except OSError:
                pass
            return QImage(), QSize()
        if requested.width() > 0 and requested.height() > 0:
            img = img.scaled(requested, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation)
        return img, img.size()

class Store(QObject):
    homeChanged = pyqtSignal()
    resultsChanged = pyqtSignal()
    detailsChanged = pyqtSignal()
    jobsChanged = pyqtSignal()
    installedChanged = pyqtSignal()
    busyChanged = pyqtSignal()
    colorsChanged = pyqtSignal()
    toast = pyqtSignal(str)
    _done = pyqtSignal(str, object)       # resultados desde hilos de fondo

    def __init__(self):
        super().__init__()
        self._home, self._results, self._details = {}, {}, {}
        self._home_error = False
        self._jobs, self._installed = [], []
        self._busy = set()
        self._colors = {}
        self._procs = {}
        self._commands = {}
        self._details_gen = 0
        self._search_gen = 0
        self._fake = set()      # instaladas en modo simulación
        self._done.connect(self._on_done)
        self._load_colors()
        self.colors_timer = QTimer(self, interval=1500, timeout=self._load_colors)
        self.colors_timer.start()

    # ---------------------------------------------------------- propiedades
    @pyqtProperty("QVariant", notify=homeChanged)
    def home(self): return self._home

    @pyqtProperty(bool, notify=homeChanged)
    def homeError(self): return self._home_error

    @pyqtProperty("QVariant", notify=resultsChanged)
    def results(self): return self._results

    @pyqtProperty("QVariant", notify=detailsChanged)
    def details(self): return self._details

    @pyqtProperty("QVariant", notify=jobsChanged)
    def jobs(self): return self._jobs

    @pyqtProperty("QVariant", notify=installedChanged)
    def installed(self): return self._installed

    @pyqtProperty("QVariant", notify=busyChanged)
    def busy(self): return sorted(self._busy)

    @pyqtProperty("QVariant", notify=colorsChanged)
    def colors(self): return self._colors

    @pyqtProperty(bool, constant=True)
    def dryrun(self): return DRYRUN

    def _load_colors(self):
        try:
            c = json.loads((STATE / "colors.json").read_text())
        except (OSError, ValueError):
            c = {}
        if c != self._colors:
            self._colors = c
            self.colorsChanged.emit()

    # -------------------------------------------------------- trabajo de fondo
    def _bg(self, tag, fn, *args):
        self._busy.add(tag)
        self.busyChanged.emit()

        def work():
            try:
                res = fn(*args)
            except Exception as e:  # sin internet, API caída, etc.
                res = e
            self._done.emit(tag, res)
        threading.Thread(target=work, daemon=True).start()

    def _on_done(self, tag, res):
        self._busy.discard(tag)
        self.busyChanged.emit()
        if tag.startswith("command:"):
            self._commands.pop(tag)(res)
            return
        if isinstance(res, Exception):
            if not tag.startswith("search"):
                self.toast.emit(_("No pude conectarme. Revisa tu internet."))
            res = None
        kind = tag.split(":", 1)[0]
        if kind == "home":
            self._home_error = res is None and not self._home
            if res is not None:
                self._home = res
            self.homeChanged.emit()
        elif kind == "search":
            gen, src = tag.split(":")[1:3]
            if int(gen) == self._search_gen:
                self._results = {**self._results, src: res or [], "error": res is None}
                self.resultsChanged.emit()
        elif kind == "details" and tag == f"details:{self._details_gen}":
            if res is None:
                res = {**self._details, "loading": False}
            if DRYRUN and res.get("key") in self._fake:
                res = {**res, "installed": True}
            self._details = res
            self.detailsChanged.emit()
        elif kind == "installed":
            self._installed = res or []
            self.installedChanged.emit()

    # ---------------------------------------------------------------- portada
    @pyqtSlot()
    def loadHome(self):
        def build():
            fh = SOURCES["flathub"]
            installed = {app: (name, version) for app, _scope, _ref, name, version in reversed(fh.deployments())}
            hero = []
            for h in HERO:
                try:
                    d = fh.details(h["id"], installed)
                    hero.append({**h, "icon": d["icon"], "key": d["key"], "installed": d["installed"],
                                 "shot": (d["screenshots"] or [""])[0]})
                except Exception:
                    continue
            return {
                "hero": hero,
                "popular": fh.collection("popular", 18, installed),
                "games": fh.collection("category/Game", 18, installed),
                "create": fh.collection("category/AudioVideo", 18, installed),
                "office": fh.collection("category/Office", 12, installed),
                "trending": fh.collection("trending", 12, installed),
            }
        self._bg("home", build)

    # ---------------------------------------------------------------- búsqueda
    @pyqtSlot(str)
    def search(self, q):
        self._search_gen += 1
        self._results = {"query": q}
        self.resultsChanged.emit()
        q = q.strip()
        if len(q) < 2:
            return
        for src in ("flathub", "arch", "aur"):
            self._bg(f"search:{self._search_gen}:{src}", SOURCES[src].search, q)

    # ---------------------------------------------------------------- detalles
    @pyqtSlot(str)
    def openDetails(self, key):
        src, id_ = key.split(":", 1)
        self._details = {"key": key, "loading": True}
        self.detailsChanged.emit()
        self._details_gen += 1
        self._bg(f"details:{self._details_gen}", SOURCES[src].details, id_)

    # --------------------------------------------------------------- acciones
    def _job(self, key, name, kind, make_command, id_):
        if key in self._procs:
            return
        source = key.split(":", 1)[0]
        stage = _("Desinstalando…") if kind == "remove" else _("Preparando…")
        job = {"key": key, "name": name, "kind": kind, "progress": -1, "line": stage, "state": "running"}
        self._jobs = [j for j in self._jobs if j["key"] != key] + [job]
        self.jobsChanged.emit()
        p = QProcess(self)
        p.setProcessChannelMode(QProcess.ProcessChannelMode.MergedChannels)
        env = QProcessEnvironment.systemEnvironment()
        env.remove("LC_ALL")
        env.insert("LC_MESSAGES", "C")
        p.setProcessEnvironment(env)
        self._procs[key] = p

        pending = b""
        error_detail = ""
        last_line = ""
        command = []
        auth_error = ""
        flatpak_denied = False
        refresh = QTimer(p, interval=100, singleShot=True)
        refresh.timeout.connect(self.jobsChanged.emit)

        def set_stage(label):
            if label != job["line"]:
                job.update(line=label, progress=-1)

        def out(flush=False):
            nonlocal pending, error_detail, last_line, auth_error, flatpak_denied
            pending += bytes(p.readAll())
            lines = re.split(rb"[\r\n]+", pending)
            pending = b"" if flush else lines.pop()
            for raw in lines:
                line = re.sub(r"\x1b\[[0-?]*[ -/]*[@-~]", "", raw.decode(errors="replace")).strip()
                if not line:
                    continue
                last_line = line
                lower = line.lower()
                if lower.startswith(("error:", "error ", "fatal:", "failed ")):
                    error_detail = line
                if "no authentication agent found" in lower:
                    auth_error = _("No se pudo pedir la contraseña. El agente de autenticación del escritorio no está disponible.")
                elif "request dismissed" in lower:
                    auth_error = _("Cancelaste la autenticación.")
                elif "error checking for authorization" in lower:
                    auth_error = _("No se pudo pedir la contraseña al servicio de autenticación.")
                elif "error executing command as another user: not authorized" in lower:
                    auth_error = _("Polkit no autorizó la operación. Revisa el aviso del escritorio.")
                if "flatpak system operation uninstall not allowed" in lower:
                    flatpak_denied = True
                if kind == "remove":
                    continue
                if "synchronizing package databases" in lower:
                    set_stage(_("Actualizando la lista de paquetes…"))
                elif re.search(r"retrieving packages|retrieving sources|downloading|cloning|fetching", lower):
                    set_stage(_("Descargando…"))
                elif source == "aur" and re.search(
                    r"starting (?:prepare|build|check|package)|making package|building|compiling|entering fakeroot", lower
                ):
                    set_stage(_("Compilando y preparando el paquete…"))
                elif re.search(
                    r"installing|upgrading|processing package changes|checking (?:package integrity|keys in keyring)", lower
                ):
                    set_stage(_("Instalando…"))
                percent = re.search(r"(?<!\d)(\d{1,3})(?:[.,]\d+)?\s*%", line)
                if percent:
                    job["progress"] = min(100, int(percent[1])) / 100
            if not refresh.isActive():
                refresh.start()

        def complete(ok, message):
            self._procs.pop(key, None)
            refresh.stop()
            p.deleteLater()
            job.update(state="done" if ok else "error", line=message, progress=1 if ok else -1)
            self.jobsChanged.emit()
            self.toast.emit(f"{name} · {message}")
            if ok and DRYRUN:
                (self._fake.add if kind == "install" else self._fake.discard)(key)
            if self._details.get("key") == key:
                self.openDetails(key)
            self.refreshInstalled()
            QTimer.singleShot(6000, lambda: self._clear_job(job))

        def finished(code, exit_status):
            nonlocal error_detail, last_line, auth_error, flatpak_denied
            out(flush=True)
            if code == 0 and exit_status == QProcess.ExitStatus.NormalExit:
                complete(True, _("Listo"))
            elif p.property("cancelRequested"):
                complete(False, _("Cancelaste la operación."))
            elif (flatpak_denied and "--noninteractive" in command and "--user" not in command):
                # El helper de Flatpak rechaza la petición si necesita autenticar y
                # se prohibieron las preguntas. «-y» mantiene la confirmación automática.
                command.remove("--noninteractive")
                error_detail = last_line = auth_error = ""
                flatpak_denied = False
                set_stage(_("Esperando autorización del escritorio…"))
                self.jobsChanged.emit()
                p.start(command[0], command[1:])
            elif auth_error:
                complete(False, auth_error)
            elif command[0] == "pkexec" and code in (126, 127):
                complete(False, _("Cancelaste la autenticación.") if code == 126
                         else _("Polkit no pudo autorizar la operación."))
            elif flatpak_denied:
                complete(False, _("Polkit no autorizó la desinstalación de Flatpak."))
            else:
                complete(False, error_detail or last_line or _("La operación no terminó."))

        def failed(error):
            if error == QProcess.ProcessError.FailedToStart:
                complete(False, _("No se pudo iniciar {0}.").format(command[0]))

        def start(result):
            if p.property("cancelRequested"):
                complete(False, _("Cancelaste la operación."))
                return
            if isinstance(result, Exception):
                complete(False, str(result))
                return
            command.extend(result)
            if command[0] == "pkexec":
                set_stage(_("Esperando autorización del escritorio…"))
            elif kind == "install":
                set_stage(_("Descargando…"))
            self.jobsChanged.emit()
            p.start(command[0], command[1:])

        p.readyRead.connect(out)
        p.started.connect(p.closeWriteChannel)
        p.finished.connect(finished)
        p.errorOccurred.connect(failed)
        if DRYRUN:
            start(["sh", "-c", 'echo "downloading"; echo "25%"; sleep 0.5; '
                   'echo "starting build"; sleep 0.5; echo "installing"; echo "100%"; sleep 0.5'])
        elif kind == "remove":
            tag = f"command:{key}"
            self._commands[tag] = start
            self._bg(tag, make_command, id_)
        else:
            start(make_command(id_))

    @pyqtSlot(result=bool)
    def busyJobs(self):
        return bool(self._procs)

    @pyqtSlot()
    def quitWhenIdle(self):
        # se cerró la ventana: no cortar pacman/flatpak a medias
        if not self._procs:
            QGuiApplication.quit()
            return
        self.toast.emit(_("Terminando en segundo plano…"))
        QTimer.singleShot(1000, self.quitWhenIdle)

    @pyqtSlot(str)
    def mark(self, name):
        # marcas de tiempo de la demo guiada (para montar el video)
        path = os.environ.get("QUANTUM_STORE_MARKS")
        if path:
            with open(path, "a") as f:
                f.write(f"{time.time():.3f} {name}\n")

    def _clear_job(self, job):
        self._jobs = [j for j in self._jobs if j is not job]
        self.jobsChanged.emit()

    @pyqtSlot(str, str)
    def install(self, key, name):
        src, id_ = key.split(":", 1)
        if src == "aur" and not shutil.which("yay") and not DRYRUN:
            self.toast.emit(_("Falta yay para instalar desde AUR"))
            return
        self._job(key, name, "install", SOURCES[src].install_cmd, id_)

    @pyqtSlot(str, str)
    def remove(self, key, name):
        src, id_ = key.split(":", 1)
        self._job(key, name, "remove", SOURCES[src].remove_cmd, id_)

    @pyqtSlot(str)
    def launch(self, key):
        try:
            src, id_ = key.split(":", 1)
        except ValueError:
            return
        if DRYRUN:
            self.toast.emit(_("[simulación] abrir {0}").format(id_))
            return
        if src == "flathub":
            if not re.fullmatch(r"[A-Za-z0-9_][A-Za-z0-9_.-]{0,254}", id_ or ""):
                self.toast.emit(_("Identificador de app no válido."))
                return
            QProcess.startDetached("flatpak", ["run", id_])
            return
        if src not in ("arch", "aur"):
            return
        # Nombre de paquete Arch/AUR estricto: jamás se interpola en un shell.
        if not re.fullmatch(r"[a-z0-9@._+-]{1,255}", id_ or ""):
            self.toast.emit(_("Nombre de paquete no válido."))
            return
        try:
            out = subprocess.run(["pacman", "-Qlq", "--", id_], capture_output=True, text=True, timeout=10).stdout
        except (OSError, subprocess.SubprocessError):
            out = ""
        desktop = ""
        for line in out.splitlines():
            parts = line.split(None, 1)
            if len(parts) != 2:
                continue
            path = Path(parts[1])
            if (str(path).startswith("/usr/share/applications/") and path.name.endswith(".desktop")
                    and "/" not in path.name and path.is_file()):
                desktop = path.name
                break
        if desktop:
            QProcess.startDetached("gtk-launch", [desktop])
        else:
            self.toast.emit(_("No se encontró el lanzador de {0}.").format(id_))

    @pyqtSlot(str)
    def cancel(self, key):
        p = self._procs.get(key)
        if p:
            p.setProperty("cancelRequested", True)
            if p.state() != QProcess.ProcessState.NotRunning:
                p.kill()

    # -------------------------------------------------------------- instaladas
    @pyqtSlot()
    def refreshInstalled(self):
        def collect():
            out = []
            seen = set()
            for app, _scope, _ref, name, version in SOURCES["flathub"].deployments():
                if app not in seen:
                    seen.add(app)
                    out.append(item("flathub", app, name, "", f"theme:{app}", True, version, _("Flathub")))
            for name in sorted(SOURCES["aur"].installed()):
                out.append(item("aur", name, name, "", f"theme:{name}", True, badge=_("Comunidad")))
            return out
        self._bg("installed", collect)


def main():
    ap = argparse.ArgumentParser(description=_("Quantum Store"))
    ap.add_argument("--page", default="inicio")
    ap.add_argument("--search", help=_("abre la búsqueda con este texto"))
    ap.add_argument("--app", help=_("abre la ficha de una app (p. ej. flathub:com.heroicgameslauncher.hgl)"))
    args, qt_args = ap.parse_known_args()

    app = QGuiApplication([sys.argv[0]] + qt_args)
    app.setApplicationName("quantum-store")
    app.setDesktopFileName("quantum-store")
    app.setQuitOnLastWindowClosed(False)
    app.setWindowIcon(QIcon.fromTheme("quantum-store", QIcon.fromTheme("system-software-install")))
    QIcon.setThemeName(os.environ.get("QUANTUM_ICON_THEME", "Papirus-Dark"))
    if "Inter" in QFontDatabase.families():
        app.setFont(QFont("Inter", 10))
    for f in [Path("/usr/share/fonts/quantum/MaterialSymbolsRounded.ttf"),
              Path(os.environ.get("QUANTUM_ICON_FONT", "/nonexistent"))]:
        if f.exists():
            QFontDatabase.addApplicationFont(str(f))

    store = Store()
    engine = QQmlApplicationEngine()
    try:
        import quantum_i18n
        quantum_i18n.qml(engine)          # tr.t("…") en QML
    except ImportError:
        from PyQt6.QtCore import QObject, pyqtSlot

        class _Tr(QObject):
            @pyqtSlot(str, result=str)
            def t(self, s):
                return s
        _tr = _Tr(engine)
        engine.rootContext().setContextProperty("tr", _tr)
    engine.addImageProvider("icon", IconProvider())
    engine.addImageProvider("web", WebImageProvider())
    engine.rootContext().setContextProperty("store", store)
    engine.rootContext().setContextProperty("startPage", args.page)
    engine.rootContext().setContextProperty("demoMode", bool(os.environ.get("QUANTUM_STORE_DEMO")))
    engine.warnings.connect(lambda ws: [print("QML:", w.toString(), file=sys.stderr) for w in ws])
    engine.load(QUrl.fromLocalFile(str(HERE / "qml" / "Main.qml")))
    if not engine.rootObjects():
        return 1
    store.loadHome()
    store.refreshInstalled()
    win = engine.rootObjects()[0]
    if args.search:
        store.search(args.search)
        win.setProperty("page", "buscar")
    elif args.app:
        store.openDetails(args.app)
        win.setProperty("page", "detalle")

    shot = os.environ.get("QUANTUM_STORE_SCREENSHOT")
    if shot:
        win = engine.rootObjects()[0]
        pages = os.environ.get("QUANTUM_STORE_PAGES", "inicio").split(",")
        state = {"i": 0}

        def snap():
            if state["i"] > 0:
                win.grabWindow().save(shot.replace(".png", f"-{pages[state['i'] - 1]}.png"))
            if state["i"] >= len(pages):
                app.quit()
                return
            page = pages[state["i"]]
            if page.startswith("buscar="):
                # como si lo escribieras: entiende la intención («algo como Photoshop»)
                QMetaObject.invokeMethod(win, "buscar", Q_ARG("QVariant", page.split("=", 1)[1]))
            elif page.startswith("obtener="):
                store.install(page.split("=", 1)[1], _("Prueba"))
            elif page.startswith("instalar="):
                store.openDetails(page.split("=", 1)[1])
                store.install(page.split("=", 1)[1], _("Prueba"))
                win.setProperty("page", "detalle")
            elif page.startswith("app="):
                store.openDetails(page.split("=", 1)[1])
                win.setProperty("page", "detalle")
            else:
                win.setProperty("page", page)
            state["i"] += 1
            QTimer.singleShot(int(os.environ.get("QUANTUM_STORE_WAIT", "6000")), snap)
        QTimer.singleShot(4000, snap)
    code = app.exec()
    # Libera las vinculaciones QML mientras el objeto de contexto sigue vivo.
    del engine
    return code
