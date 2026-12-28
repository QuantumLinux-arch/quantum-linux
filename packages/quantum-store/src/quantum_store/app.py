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

from PyQt6.QtCore import (Qt, QObject, QProcess, QSize, QTimer, QUrl, pyqtProperty, pyqtSignal, pyqtSlot)
from PyQt6.QtGui import QFont, QFontDatabase, QGuiApplication, QIcon, QImage
from PyQt6.QtQml import QQmlApplicationEngine
from PyQt6.QtQuick import QQuickImageProvider

from .backends import CACHE, SOURCES, UA, item

HERE = Path(__file__).resolve().parent
DRYRUN = bool(os.environ.get("QUANTUM_STORE_DRYRUN"))
STATE = Path(os.environ.get("XDG_STATE_HOME", Path.home() / ".local" / "state")) / "quantum"

# Destacados de la portada (Flathub): apps que más piden quienes vienen de Windows
HERO = [
    {"id": "com.valvesoftware.Steam", "title": "Steam", "text": "Tus juegos de Windows, aquí. Proton incluido.",
     "a": "#1B2838", "b": "#2A475E"},
    {"id": "com.discordapp.Discord", "title": "Discord", "text": "Habla con tus amigos mientras juegas.",
     "a": "#404EED", "b": "#5865F2"},
    {"id": "com.spotify.Client", "title": "Spotify", "text": "Toda tu música, en tu PC.",
     "a": "#0B6B30", "b": "#1DB954"},
    {"id": "com.obsproject.Studio", "title": "OBS Studio", "text": "Graba y transmite tus partidas.",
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
        if isinstance(res, Exception):
            if not tag.startswith("search"):
                self.toast.emit("No pude conectarme. Revisa tu internet.")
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
        elif kind == "details" and res is not None:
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
            hero = []
            for h in HERO:
                try:
                    d = fh.details(h["id"])
                    hero.append({**h, "icon": d["icon"], "key": d["key"], "installed": d["installed"],
                                 "shot": (d["screenshots"] or [""])[0]})
                except Exception:
                    continue
            return {
                "hero": hero,
                "popular": fh.collection("popular", 18),
                "games": fh.collection("category/Game", 18),
                "create": fh.collection("category/AudioVideo", 18),
                "office": fh.collection("category/Office", 12),
                "trending": fh.collection("trending", 12),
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
        self._bg(f"details:{key}", SOURCES[src].details, id_)

    # --------------------------------------------------------------- acciones
    def _job(self, key, name, kind, cmd, then=None):
        if key in self._procs:
            return
        job = {"key": key, "name": name, "kind": kind, "progress": -1, "line": "Preparando…", "state": "running"}
        self._jobs = [j for j in self._jobs if j["key"] != key] + [job]
        self.jobsChanged.emit()
        if DRYRUN:
            cmd = ["sh", "-c", "echo " + json.dumps("[simulación] " + " ".join(cmd)) + "; for i in 10 30 55 80 100; do echo \"$i%\"; sleep 0.4; done"]
        p = QProcess(self)
        p.setProcessChannelMode(QProcess.ProcessChannelMode.MergedChannels)
        self._procs[key] = p

        def out():
            text = bytes(p.readAll()).decode(errors="ignore")
            for line in re.split(r"[\r\n]+", text):
                line = line.strip()
                if not line:
                    continue
                m = re.findall(r"(\d{1,3})(?:\.\d+)?%", line)
                if m:
                    job["progress"] = min(100, int(m[-1])) / 100
                job["line"] = line[-90:]
            self.jobsChanged.emit()

        def finished(code, _status):
            self._procs.pop(key, None)
            job["state"] = "done" if code == 0 else "error"
            job["progress"] = 1 if code == 0 else job["progress"]
            if code in (126, 127) or (code != 0 and "dismissed" in job["line"].lower()):
                job["line"] = "Cancelado: no se aceptó la contraseña"
            self.jobsChanged.emit()
            self.toast.emit(f"{name}: {'listo' if code == 0 else 'algo falló'}")
            if code == 0 and DRYRUN:
                (self._fake.add if kind == "install" else self._fake.discard)(key)
            if code == 0 and then:
                then()
            if self._details.get("key") == key:
                self.openDetails(key)
            self.refreshInstalled()
            QTimer.singleShot(6000, lambda: self._clear_job(key))

        p.readyRead.connect(out)
        p.finished.connect(finished)
        p.start(cmd[0], cmd[1:])

    @pyqtSlot(result=bool)
    def busyJobs(self):
        return bool(self._procs)

    @pyqtSlot()
    def quitWhenIdle(self):
        # se cerró la ventana: no cortar pacman/flatpak a medias
        if not self._procs:
            QGuiApplication.quit()
            return
        self.toast.emit("Terminando en segundo plano…")
        QTimer.singleShot(1000, self.quitWhenIdle)

    @pyqtSlot(str)
    def mark(self, name):
        # marcas de tiempo de la demo guiada (para montar el video)
        path = os.environ.get("QUANTUM_STORE_MARKS")
        if path:
            with open(path, "a") as f:
                f.write(f"{time.time():.3f} {name}\n")

    def _clear_job(self, key):
        self._jobs = [j for j in self._jobs if not (j["key"] == key and j["state"] != "running")]
        self.jobsChanged.emit()

    @pyqtSlot(str, str)
    def install(self, key, name):
        src, id_ = key.split(":", 1)
        if src == "aur" and not shutil.which("yay") and not DRYRUN:
            self.toast.emit("Falta yay para instalar desde AUR")
            return
        self._job(key, name, "install", SOURCES[src].install_cmd(id_))

    @pyqtSlot(str, str)
    def remove(self, key, name):
        src, id_ = key.split(":", 1)
        self._job(key, name, "remove", SOURCES[src].remove_cmd(id_))

    @pyqtSlot(str)
    def launch(self, key):
        try:
            src, id_ = key.split(":", 1)
        except ValueError:
            return
        if DRYRUN:
            self.toast.emit(f"[simulación] abrir {id_}")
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
            p.kill()

    # -------------------------------------------------------------- instaladas
    @pyqtSlot()
    def refreshInstalled(self):
        def collect():
            out = []
            fh = SOURCES["flathub"]
            from .backends import run
            for line in run(["flatpak", "list", "--app", "--columns=application,name,version"]).splitlines():
                parts = line.split("\t")
                if len(parts) >= 2:
                    out.append(item("flathub", parts[0], parts[1], "", f"theme:{parts[0]}", True,
                                    parts[2] if len(parts) > 2 else "", "Flathub"))
            for name in sorted(SOURCES["aur"].installed()):
                out.append(item("aur", name, name, "", f"theme:{name}", True, badge="Comunidad"))
            return out
        self._bg("installed", collect)


def main():
    ap = argparse.ArgumentParser(description="Quantum Store")
    ap.add_argument("--page", default="inicio")
    ap.add_argument("--search", help="abre la búsqueda con este texto")
    ap.add_argument("--app", help="abre la ficha de una app (p. ej. flathub:com.heroicgameslauncher.hgl)")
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
                win.setProperty("page", "buscar")
                store.search(page.split("=", 1)[1])
            elif page.startswith("instalar="):
                store.openDetails(page.split("=", 1)[1])
                store.install(page.split("=", 1)[1], "Prueba")
                win.setProperty("page", "detalle")
            elif page.startswith("app="):
                store.openDetails(page.split("=", 1)[1])
                win.setProperty("page", "detalle")
            else:
                win.setProperty("page", page)
            state["i"] += 1
            QTimer.singleShot(int(os.environ.get("QUANTUM_STORE_WAIT", "6000")), snap)
        QTimer.singleShot(4000, snap)
    return app.exec()
