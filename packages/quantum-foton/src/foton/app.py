"""Fotón: la biblioteca de juegos de Quantum Linux (PyQt6 + QML).

Uso: foton [--tienda]
Para capturas de desarrollo: FOTON_SCREENSHOT=archivo.png
"""
import json
import os
import re
import shutil
import sys
import threading
from pathlib import Path

from PyQt6.QtCore import QObject, QProcess, QTimer, QUrl, pyqtProperty, pyqtSignal, pyqtSlot
from PyQt6.QtGui import QDesktopServices, QFont, QFontDatabase, QGuiApplication, QIcon
from PyQt6.QtQml import QQmlApplicationEngine

from quantum_store.app import IconProvider, WebImageProvider

from . import library as L
from . import offers as O
from . import pads as P
try:
    from quantum_i18n import _
except ImportError:          # sin el módulo de idiomas: en español
    def _(s):
        return s


HERE = Path(__file__).resolve().parent


class Foton(QObject):
    gamesChanged = pyqtSignal()
    toolsChanged = pyqtSignal()
    colorsChanged = pyqtSignal()
    storeChanged = pyqtSignal()
    offersChanged = pyqtSignal()
    toast = pyqtSignal(str)
    exePicker = pyqtSignal(str, str, "QVariant")     # nombre, prefijo, candidatos
    _bg = pyqtSignal(str, object)
    _tick = pyqtSignal(str)      # avance desde un hilo: «store» o «tools»
    padsChanged = pyqtSignal()
    prefsChanged = pyqtSignal()
    artChanged = pyqtSignal()
    padStateChanged = pyqtSignal()
    _padState = pyqtSignal(object)

    def __init__(self):
        super().__init__()
        self._games, self._colors = [], {}
        self._ge = {"installed": L.proton_ge_installed(), "busy": False, "progress": 0}
        self._catalog = L.catalog()
        self._flatpaks = set()
        self._jobs = {}                 # id del catálogo -> avance (0..1) mientras se instala
        self._pending = L.pending_games()
        self._play_roblox = False       # «Jugar» en Roblox sin Sober: se instala y se abre al terminar
        self._offers = {"steam": [], "epic": [], "upcoming": [], "fetched": 0,
                        "loading": False, "cached": False, "errors": []}
        self._bg.connect(self._done)
        self._pads, self._pad_state, self._tester = [], {"buttons": [], "axes": {}}, None
        self._prefs = L.prefs()
        self._art = {"busy": False, "items": [], "error": ""}
        self._padState.connect(self._set_pad_state)
        self._tick.connect(lambda w: (self.storeChanged if w == "store" else self.toolsChanged).emit())
        self._load_colors()
        QTimer(self, interval=1500, timeout=self._load_colors).start()
        # Steam/Heroic pueden instalar juegos mientras Fotón está abierto
        QTimer(self, interval=15000, timeout=self.refresh).start()
        # ofertas: se cargan al abrir y se refrescan solas cada 30 minutos
        QTimer(self, interval=30 * 60 * 1000, timeout=self._offers_timer).start()
        self._start_offers(False)

    @pyqtProperty("QVariant", notify=offersChanged)
    def offers(self): return self._offers

    def _start_offers(self, force: bool):
        if self._offers.get("loading"):
            return
        self._offers = {**self._offers, "loading": True, "errors": []}
        self.offersChanged.emit()
        self._run("offers", O.fetch_offers, force)

    @pyqtSlot()
    def reloadOffers(self):
        """Actualiza las ofertas a petición (botón Actualizar)."""
        self._start_offers(True)

    @pyqtSlot()
    def _offers_timer(self):
        self._start_offers(False)

    @pyqtSlot(str)
    def openOffer(self, url):
        if url.startswith(("http://", "https://")):
            QDesktopServices.openUrl(QUrl(url))

    @pyqtProperty("QVariant", notify=gamesChanged)
    def games(self): return self._games

    @pyqtProperty("QVariant", notify=colorsChanged)
    def colors(self): return self._colors

    @pyqtProperty("QVariant", notify=storeChanged)
    def catalog(self):
        """El catálogo con el estado de cada juego: installed | installing | none."""
        steam = {g["id"] for g in self._games if g["source"] == "steam"}
        out = []
        for c in self._catalog:
            inst = c["ref"] in (steam if c["kind"] == "steam" else self._flatpaks)
            key = ("steam:" if c["kind"] == "steam" else "foton:") + c["ref"]
            out.append({**c, "installed": inst, "key": key,
                        "progress": self._jobs.get(c["id"], -1),
                        "pending": c["id"] in self._pending and not inst})
        return out

    @pyqtProperty("QVariant", notify=toolsChanged)
    def tools(self):
        return {"gamemode": L.gamemode_on(), "fps": L.fps_on(), "ge": self._ge,
                "steam": L.steam_root() is not None, "potato": L.potato_on()}

    # ---------------------------------------------------------------- controles
    @pyqtProperty("QVariant", notify=padsChanged)
    def pads(self): return self._pads

    @pyqtProperty("QVariant", notify=padStateChanged)
    def padState(self): return self._pad_state

    def _set_pad_state(self, st):
        self._pad_state = st
        self.padStateChanged.emit()

    @pyqtSlot()
    def refreshPads(self):
        self._run("pads", P.pads)

    @pyqtSlot(str)
    def testPad(self, path):
        """Empieza a leer los botones de ese control (para el dibujo en vivo)."""
        self.stopPadTest()
        self._set_pad_state({"buttons": [], "axes": {}})
        if path:
            self._tester = P.Tester(path, self._padState.emit)

    @pyqtSlot()
    def stopPadTest(self):
        if self._tester:
            self._tester.stop()
            self._tester = None

    @pyqtSlot(str)
    def rumble(self, path):
        self._run("rumble", P.rumble, path)

    def _load_colors(self):
        try:
            c = json.loads((L.STATE / "colors.json").read_text())
        except (OSError, ValueError):
            c = {}
        if c != self._colors:
            self._colors = c
            self.colorsChanged.emit()

    def _run(self, tag, fn, *args):
        def work():
            try:
                res = fn(*args)
            except Exception as e:
                res = e
            self._bg.emit(tag, res)
        threading.Thread(target=work, daemon=True).start()

    def _done(self, tag, res):
        if tag == "pads":
            pads = [] if isinstance(res, Exception) else res
            if pads != self._pads:
                self._pads = pads
                self.padsChanged.emit()
            return
        if tag == "art":
            if isinstance(res, Exception):
                self._art = {"busy": False, "items": [], "error": _("No pude buscar portadas. Revisa tu internet.")}
            else:
                self._art = {"busy": False, "items": res, "error": "" if res else _("No encontré portadas con ese nombre.")}
            self.artChanged.emit()
            return
        if tag == "rumble":
            if isinstance(res, Exception):
                self.toast.emit(_("Este control no deja vibrar desde el PC."))
            return
        if tag == "games" and not isinstance(res, Exception):
            games, flatpaks = res
            if games != self._games:
                self._games = games
                self.gamesChanged.emit()
            self._flatpaks = flatpaks
            self.storeChanged.emit()
        elif tag.startswith("install:"):
            cid = tag[8:]
            self._jobs.pop(cid, None)
            c = next((x for x in self._catalog if x["id"] == cid), {})
            if isinstance(res, Exception):
                self.toast.emit(_("No pude instalar {0}. Revisa tu internet.").format(c.get('name', cid)))
            elif c.get("ref") == L.SOBER and self._play_roblox:
                self._play_roblox = False
                L.launch(L.roblox_game(True))
                self.toast.emit(_("Roblox está listo. Abriéndolo… (la primera vez inicia sesión con tu cuenta)"))
            else:
                self.toast.emit(_("{0} está listo para jugar").format(c.get('name', cid)))
            self.storeChanged.emit()
            self.refresh()
        elif tag == "winsetup":
            name, (prefix, found) = res if not isinstance(res, Exception) else ("", ("", []))
            if not prefix:
                self.toast.emit(_("El instalador no terminó bien"))
            elif not found:
                self.toast.emit(_("No encontré el juego instalado. Agrégalo con «Ya está instalado»."))
            else:
                self.exePicker.emit(name, prefix, found)
        elif tag == "wingame":
            self.refresh()
        elif tag == "ge":
            self._ge.update(busy=False, progress=0)
            if isinstance(res, Exception):
                self.toast.emit(_("No pude descargar Proton-GE. Revisa tu internet."))
            else:
                self._ge["installed"] = res
                self.toast.emit(_("{0} listo. Elígelo en Steam: Propiedades → Compatibilidad.").format(res))
            self.toolsChanged.emit()
        elif tag == "offers":
            if isinstance(res, Exception):
                self._offers = {**self._offers, "loading": False, "errors": ["Steam", "Epic"]}
            else:
                self._offers = {**res, "loading": False}
            self.offersChanged.emit()

    @pyqtSlot()
    def refresh(self):
        self._run("games", lambda: (L.all_games(lookup=True), L.flatpak_installed()))

    # ------------------------------------------------------------- tienda
    @pyqtSlot(str)
    def install(self, cid):
        c = next((x for x in self._catalog if x["id"] == cid), None)
        if not c or cid in self._jobs:
            return
        if c["kind"] == "steam":
            if L.steam_root() is None and not shutil.which("steam"):
                self.toast.emit(_("Primero instala Steam desde Quantum Store"))
                return
            L.install_steam(c["ref"])
            self.toast.emit(_("Steam va a instalar {0}. Inicia sesión si te lo pide.").format(c['name']))
            return
        self._jobs[cid] = 0
        self.storeChanged.emit()

        def prog(x):
            self._jobs[cid] = x
            self._tick.emit("store")
        self._run("install:" + cid, L.install_flatpak, c["ref"], prog)

    # --------------------------------------------------- juegos de Windows
    @pyqtSlot(str, str)
    def addWindowsGame(self, path, name):
        """Un .exe: si parece instalador lo ejecuta en un prefijo nuevo; si no, lo agrega."""
        p = Path(QUrl(path).toLocalFile() if path.startswith("file:") else path)
        name = name.strip() or L.nice_name(p.parent)
        if not p.exists():
            return
        if re.search(r"setup|install|instalar", p.stem, re.I) or p.suffix.lower() == ".msi":
            self.toast.emit(_("Abriendo el instalador de {0}. La primera vez se prepara Proton y puede tardar.").format(name))
            self._run("winsetup", lambda: (name, L.run_windows_installer(name, p)))
        else:
            self._run("wingame", L.add_windows_game, name, p)
            self.toast.emit(_("{0} se agregó a tu biblioteca").format(name))

    @pyqtSlot(str, str, str)
    def chooseExe(self, name, prefix, exe):
        self._run("wingame", L.add_windows_game, name, exe, prefix)
        self.toast.emit(_("{0} se agregó a tu biblioteca").format(name))

    @pyqtSlot(str)
    def removeGame(self, key):
        if key.startswith("windows:"):
            L.remove_windows_game(key[8:])
            self.refresh()

    # ------------------------------------------------- personalizar la biblioteca
    @pyqtProperty("QVariant", notify=prefsChanged)
    def prefs(self): return self._prefs

    @pyqtSlot(str, "QVariant")
    def setPref(self, name, value):
        L.set_pref(name, value)
        self._prefs = L.prefs()
        self.prefsChanged.emit()

    @pyqtProperty("QVariant", notify=artChanged)
    def art(self): return self._art

    @pyqtSlot(str)
    def searchArt(self, term):
        """Busca portadas en Steam por nombre (en un hilo); el resultado llega en «art»."""
        self._art = {"busy": True, "items": [], "error": ""}
        self.artChanged.emit()
        self._run("art", L.art_search, term)

    def _apply_local(self, key, changes):
        """Actualiza el juego en memoria al tiro (sin esperar a volver a leer Steam/Heroic)."""
        games = []
        for g in self._games:
            if g["key"] == key:
                g = dict(g)
                for k in ("name", "cover", "hero"):
                    if k in changes:
                        g[k] = changes[k] or g.get("orig" + k.capitalize(), "")
                for k in ("fav", "hidden"):
                    if k in changes:
                        g[k] = bool(changes[k])
            games.append(g)
        self._games = games
        self.gamesChanged.emit()

    @pyqtSlot(str, "QVariant")
    def editGame(self, key, changes):
        changes = dict(changes.toVariant() if hasattr(changes, "toVariant") else changes)
        try:
            L.set_custom(key, changes)
        except OSError:
            self.toast.emit(_("No pude guardar los cambios"))
            return
        self.refresh()
        self._apply_local(key, {k: v for k, v in changes.items() if k in ("fav", "hidden")})
        if "hidden" in changes and changes["hidden"]:
            self.toast.emit(_("Juego oculto. Lo ves de nuevo con el botón «Ocultos»."))

    @pyqtSlot(str)
    def toggleFav(self, key):
        g = next((x for x in self._games if x["key"] == key), None)
        if g:
            on = not g.get("fav")
            L.set_custom(key, {"fav": on})
            self._apply_local(key, {"fav": on})

    @pyqtSlot(str)
    def resetGame(self, key):
        L.reset_custom(key)
        self.refresh()
        self.toast.emit(_("Se restauró el nombre y las imágenes originales"))

    @pyqtSlot()
    def openGamesFolder(self):
        L.GAMES_DIR.mkdir(exist_ok=True)
        QProcess.startDetached("xdg-open", [str(L.GAMES_DIR)])

    @pyqtSlot(str)
    def play(self, key):
        g = next((x for x in self._games if x["key"] == key), None)
        if not g:
            return
        if g.get("roblox") and not g.get("installed"):
            rid = next((c["id"] for c in self._catalog if c["ref"] == L.SOBER), None)
            if rid and rid not in self._jobs:
                self._play_roblox = True
                self.install(rid)
                self.toast.emit(_("Instalando Roblox (Sober). Se abre solo al terminar."))
            return
        L.launch(g)
        if g["source"] == "windows" and not (Path.home() / ".local/share/umu").exists():
            self.toast.emit(_("Preparando Proton para {0}: la primera vez tarda unos minutos").format(g['name']))
        else:
            self.toast.emit(_("Abriendo {0}…").format(g['name']))
        QTimer.singleShot(1500, self.refresh)

    @pyqtSlot(bool)
    def setGamemode(self, on):
        L.set_gamemode(on)
        self.toast.emit(_("Modo juego activado: sin notificaciones ni efectos") if on else _("Modo juego desactivado"))
        QTimer.singleShot(600, self.toolsChanged.emit)

    @pyqtSlot(bool)
    def setPotato(self, on):
        try:
            L.set_potato(on)
        except OSError:
            self.toast.emit(_("No pude cambiar la configuración de Roblox"))
            return
        if L.roblox_running():
            self.toast.emit(_("Cierra Roblox y ábrelo de nuevo para que se aplique"))
        else:
            self.toast.emit(_("Roblox con gráficos papa: más FPS en PCs modestos (se aplica al abrirlo)") if on
                            else _("Roblox con gráficos normales"))
        self.toolsChanged.emit()

    @pyqtSlot(bool)
    def setFps(self, on):
        L.set_fps(on)
        self.toast.emit(_("Los FPS se verán en los juegos que abras desde aquí y, tras volver a iniciar sesión, en todos")
                        if on else _("FPS ocultos"))
        self.toolsChanged.emit()

    @pyqtSlot()
    def installGe(self):
        if self._ge["busy"]:
            return
        self._ge.update(busy=True, progress=0)
        self.toolsChanged.emit()

        def prog(x):
            self._ge["progress"] = x
            self._tick.emit("tools")
        self._run("ge", L.install_proton_ge, prog)

    @pyqtSlot(str)
    def open(self, what):
        cmds = {"steam": ["steam"], "heroic": ["quantum-store", "--app", "flathub:com.heroicgameslauncher.hgl"],
                "store": ["quantum-store", "--page", "juegos"]}
        QProcess.startDetached(cmds[what][0], cmds[what][1:])


def main():
    app = QGuiApplication(sys.argv)
    app.setApplicationName("foton")
    app.setDesktopFileName("foton")
    QIcon.setThemeName(os.environ.get("QUANTUM_ICON_THEME", "Papirus-Dark"))
    app.setWindowIcon(QIcon.fromTheme("foton"))
    if "Inter" in QFontDatabase.families():
        app.setFont(QFont("Inter", 10))
    f = Foton()
    f._games = L.all_games()          # primera carga rápida, sin esperar al hilo
    f.refresh()                       # y luego portadas de Windows y estado de la tienda
    f.refreshPads()                   # controles conectados (la píldora se ilumina)
    app.aboutToQuit.connect(f.stopPadTest)   # que el hilo del control no avise a una ventana cerrada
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
    engine.rootContext().setContextProperty("foton", f)
    engine.rootContext().setContextProperty("store", f)   # Theme.qml lee store.colors
    tab = ("offers" if "--ofertas" in sys.argv or os.environ.get("FOTON_TAB") == "offers"
           else "store" if "--tienda" in sys.argv or os.environ.get("FOTON_TAB") == "store"
           else "")
    engine.rootContext().setContextProperty("startTab", tab)
    # para capturas de desarrollo: FOTON_OPEN=detail:<id> | add, FOTON_SCROLL=<px>, FOTON_SIZE=<an>x<al>
    engine.rootContext().setContextProperty("startOpen", os.environ.get("FOTON_OPEN", ""))
    engine.rootContext().setContextProperty("startScroll", int(os.environ.get("FOTON_SCROLL", "0")))
    engine.warnings.connect(lambda ws: [print("QML:", w.toString(), file=sys.stderr) for w in ws])
    engine.load(QUrl.fromLocalFile(str(HERE / "qml" / "Main.qml")))
    if not engine.rootObjects():
        return 1
    if os.environ.get("FOTON_SEARCH"):       # capturas de desarrollo: el panel Editar con resultados
        QTimer.singleShot(800, lambda: f.searchArt(os.environ["FOTON_SEARCH"]))
    shot = os.environ.get("FOTON_SCREENSHOT")
    if os.environ.get("FOTON_SIZE"):
        w, h = map(int, os.environ["FOTON_SIZE"].split("x"))
        engine.rootObjects()[0].setProperty("width", w)
        engine.rootObjects()[0].setProperty("height", h)
    if shot:
        win = engine.rootObjects()[0]
        QTimer.singleShot(int(os.environ.get("FOTON_WAIT", "3500")),
                          lambda: (win.grabWindow().save(shot), app.quit()))
    return app.exec()
