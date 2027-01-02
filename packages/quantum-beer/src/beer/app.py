"""Beer: la parte que se ve. Casi siempre no se ve nada: doble clic y el programa abre. La ventana aparece solo cuando
hay algo que contar (preparar por primera vez, instalar lo que falta, un instalador que terminó, un error con solución)
o cuando abres «Beer» desde el menú (la lista de tus programas de Windows)."""
import json
import os
import sys
import threading
from pathlib import Path

from PyQt6.QtCore import QObject, QProcess, QTimer, QUrl, pyqtProperty, pyqtSignal, pyqtSlot
from PyQt6.QtGui import QFont, QFontDatabase, QGuiApplication, QIcon
from PyQt6.QtQml import QQmlApplicationEngine

from . import nucleo as N

AQUI = Path(__file__).resolve().parent
COLORES = Path(os.environ.get("XDG_STATE_HOME", Path.home() / ".local" / "state")) / "quantum" / "colors.json"


class Puente(QObject):
    """Lo que QML ve. El trabajo pesado corre en otro hilo y manda los cambios con «_cambio» (llega al hilo de Qt)."""
    cambiado = pyqtSignal()
    _cambio = pyqtSignal(dict)
    _mostrar = pyqtSignal(bool)
    terminar = pyqtSignal()

    def __init__(self, app):
        super().__init__()
        self.app = app
        self.win = None
        self._d = {"modo": "progreso", "titulo": "", "texto": "", "detalle": "", "acciones": [], "atajos": [], "programas": [],
                   "icono": "", "nombre": ""}
        self._eleccion = None
        self._evento = threading.Event()
        self._cambio.connect(self._aplicar)
        self._mostrar.connect(self._ver)
        try:
            self._colores = json.loads(COLORES.read_text())
        except (OSError, ValueError):
            self._colores = {}

    # ---------- propiedades para QML ----------
    def _p(k, s=cambiado):
        return pyqtProperty("QVariant", lambda self: self._d.get(k), notify=s)
    modo = _p("modo"); titulo = _p("titulo"); texto = _p("texto"); detalle = _p("detalle"); acciones = _p("acciones")
    atajos = _p("atajos"); programas = _p("programas"); icono = _p("icono"); nombre = _p("nombre")
    botellaLog = _p("botella_log")

    @pyqtProperty("QVariant", constant=True)
    def colors(self):
        return self._colores

    @pyqtSlot(dict)
    def _aplicar(self, d):
        self._d.update(d)
        self.cambiado.emit()

    @pyqtSlot(bool)
    def _ver(self, si):
        if not self.win:
            return
        if si:
            self.win.show()
            self.win.raise_()
            self.win.requestActivate()
        else:
            self.win.hide()

    # ---------- llamadas desde el hilo de trabajo ----------
    def poner(self, **d):
        self._cambio.emit(d)

    def ver(self, si=True):
        self._mostrar.emit(si)

    def progreso(self, titulo, texto="", frac=None):
        self.poner(modo="progreso", titulo=titulo, texto=texto or "")
        self.ver(True)

    def preguntar(self, **d):
        """Muestra una pantalla con botones y espera a que se elija uno. Devuelve el id elegido (o «cerrar»)."""
        self._evento.clear()
        self._eleccion = None
        d.setdefault("botella_log", "")
        self.poner(**d)
        self.ver(True)
        self._evento.wait()
        return self._eleccion

    # ---------- botones (desde QML) ----------
    @pyqtSlot(str)
    def elegir(self, ident):
        if self._evento.is_set() or self._eleccion is not None:
            return
        self._eleccion = ident
        self._evento.set()

    @pyqtSlot()
    def cerrar(self):
        if not self._evento.is_set():
            self._eleccion = "cerrar"
            self._evento.set()
        if self._d.get("modo") != "progreso":
            self.ver(False)
            if self._d.get("modo") == "gestor":
                QGuiApplication.quit()

    # ---------- gestor ----------
    @pyqtSlot()
    def recargar(self):
        progs = []
        for b in N.Botella.todas():
            for a in b.cfg.get("atajos", []):
                progs.append({"nombre": a.get("nombre", "?"), "icono": a.get("icono", ""), "botella": b.nombre, "exe": a.get("exe", ""),
                              "args": a.get("args", ""), "motor": "Motor para juegos" if b.motor == "proton" else "Motor para programas",
                              "titulo": b.cfg.get("titulo", b.nombre), "suelto": False})
        idx = N._carga(N.ARCHIVOS, {})
        for ruta, e in sorted(idx.items(), key=lambda kv: kv[1].get("visto", ""), reverse=True):
            if Path(ruta).exists():
                progs.append({"nombre": Path(ruta).stem, "icono": icono_cache(ruta), "botella": e["botella"], "exe": ruta, "args": "",
                              "motor": "Programa suelto", "titulo": "", "suelto": True})
        self.poner(modo="gestor", programas=progs)

    @pyqtSlot(str, str, str)
    def abrirPrograma(self, botella, exe, args):
        a = ["--botella", botella, "--abrir", exe] + (["--", *args.split()] if args else [])
        QProcess.startDetached("beer", a)

    @pyqtSlot(str)
    def abrirArchivo(self, url):
        QProcess.startDetached("beer", [QUrl(url).toLocalFile() or url])

    @pyqtSlot(str)
    def carpeta(self, botella):
        QProcess.startDetached("xdg-open", [str(N.Botella(botella).pfx / "drive_c")])

    @pyqtSlot(str, str)
    def quitar(self, botella, exe):
        b = N.Botella(botella)
        if b.cfg.get("tipo") == "general":
            idx = N._carga(N.ARCHIVOS, {})
            idx.pop(exe, None)
            N._guarda(N.ARCHIVOS, idx)
        else:
            b.eliminar()
        self.recargar()

    @pyqtSlot()
    def verRegistro(self):
        n = self._d.get("botella_log")
        if n:
            QProcess.startDetached("xdg-open", [str(N.ESTADO / f"{n}.log")])


def icono_cache(ruta):
    """Ícono real de un .exe suelto (miniatura en caché de quantum-exe-thumbnailer), o «» si no tiene."""
    import subprocess
    try:
        r = subprocess.run(["quantum-exe-thumbnailer", "--cache", ruta], capture_output=True, text=True, timeout=10)
        p = r.stdout.strip()
        return p if p and Path(p).exists() else ""
    except (OSError, subprocess.TimeoutExpired):
        return ""


# ======================= el flujo de abrir =======================
def otro(motor):
    return "wine" if motor == "proton" else "proton"


def lanzar(ui, b, ruta, extra=(), info=None, receta=None, suelto=False):
    """Abre el programa con la ventana escondida. Si falla al empezar, explica qué pasó y ofrece arreglarlo."""
    while True:
        ui.ver(False)
        codigo, seg, log = N.ejecutar(b, ruta, extra)
        diag = N.diagnosticar(log, codigo, seg, b)
        if not diag:
            return
        acciones = [a for a in diag["acciones"] if a["id"] != "otro_motor" or (suelto and N.hay_umu())]
        if not acciones and diag["acciones"] and not suelto and diag["titulo"] == "Se cerró al empezar":
            diag["texto"] += " Para probar con el otro motor, vuelve a abrir su instalador desde Beer."
        r = ui.preguntar(modo="error", titulo=diag["titulo"], texto=diag["texto"], acciones=acciones, botella_log=b.nombre)
        if r and r.startswith("deps:"):
            ok, mal = N.instalar_deps(b, r[5:].split(","), ui.progreso)
            if mal:
                ui.preguntar(modo="error", titulo="No se pudo instalar lo que falta",
                             texto="Revisa tu conexión a internet y vuelve a intentarlo.", acciones=[], botella_log=b.nombre)
                return
            continue
        if r == "otro_motor" and suelto and info is not None:
            vieja = b
            b = N.botella_para(info, receta or {}, motor_forzado=otro(b.motor))
            # la botella que no sirvió se hizo solo para este programa: no se deja ocupando espacio
            if vieja.nombre != b.nombre and vieja.nombre != "general" and not vieja.cfg.get("atajos") \
                    and not N.botella_compartida(vieja.nombre, excepto=ruta):
                vieja.eliminar()
                # la nueva todavía está vacía: toma el nombre de la que se fue («juego», no «juego-2»)
                if not vieja.dir.exists() and not b.pfx.exists():
                    b.dir.rename(vieja.dir)
                    b = N.Botella(vieja.nombre)
            if b.motor == "proton" and not N.proton_local():
                N.precargar_proton(ui.progreso)
            b.preparar(ui.progreso)
            N.instalar_deps(b, (receta or {}).get("deps", []) + info.get("deps", []), ui.progreso)
            N.registrar_archivo(ruta, b)
            continue
        if r == "drivers":
            QProcess.startDetached("quantum-drivers", [])
        return


def precarga_en_fondo():
    """La primera vez que se usa Beer, baja Proton-GE en segundo plano (para que los juegos ya lo tengan)."""
    if N.en_vivo() or N.libre_mb() < N.ESPACIO_PROTON_MB + 1000:      # en vivo o con poco disco, no se baja de antemano
        return
    if N.hay_umu() and not N.proton_local() and not (N.BEER / ".precarga.lock").exists():
        QProcess.startDetached("beer", ["--precargar"])


def flujo_archivo(ui, ruta):
    ruta = Path(ruta).resolve()
    info = N.analizar(ruta)
    receta = N.receta_para(info)
    suelto = info["tipo"] != "instalador"
    # ya abierto antes: directo
    if suelto:
        b = N.botella_de_archivo(ruta)
        if b and b.existe():
            return lanzar(ui, b, ruta, info=info, receta=receta, suelto=True)
    if receta.get("bloqueo"):
        bl = receta["bloqueo"]
        acc = []
        if bl.get("buscar"):
            acc.append({"id": "store:" + bl["buscar"], "texto": "Buscar en la Store"})
        if bl.get("accion") == "drivers":
            acc.append({"id": "drivers", "texto": "Abrir Drivers"})
        acc.append({"id": "igual", "texto": "Intentar igual", "suave": True})
        r = ui.preguntar(modo="bloqueo", titulo=bl["titulo"], texto=bl["texto"], acciones=acc, nombre=info["nombre"])
        if r and r.startswith("store:"):
            QProcess.startDetached("quantum-store", ["--search", r[6:]])
            return
        if r == "drivers":
            QProcess.startDetached("quantum-drivers", [])
            return
        if r != "igual":
            return
    elif receta.get("nativo"):
        nv = receta["nativo"]
        r = ui.preguntar(modo="nativo", titulo="Hay una versión para Quantum", texto=nv["texto"], nombre=info["nombre"],
                         acciones=[{"id": "store", "texto": "Instalarla desde la Store"}, {"id": "igual", "texto": "Abrir con Beer igual", "suave": True}])
        if r == "store":
            QProcess.startDetached("quantum-store", ["--search", nv["buscar"]])
            return
        if r != "igual":
            return
    if not N.hay_wine():
        ui.preguntar(modo="error", titulo="Falta el motor de Beer", texto="No encuentro Wine en este PC. Reinstala Beer desde la Store.", acciones=[])
        return
    precarga_en_fondo()
    b = N.botella_para(info, receta)
    if b.motor == "proton" and not N.proton_local() and N.falta_espacio("proton"):
        b.cfg["motor"] = "wine"              # sin espacio para Proton: Wine lo intenta igual
        b.guardar()
    if not b.existe() and N.falta_espacio(b.motor):
        b.eliminar()
        if N.en_vivo():
            texto = ("En la sesión en vivo, lo que se guarda va a la memoria y queda poco espacio. "
                     "Instala Quantum Linux en tu PC para usar tus programas de Windows.")
        else:
            texto = f"Beer necesita unos {N.falta_espacio(b.motor) + N.libre_mb():,} MB libres en tu disco y hay {N.libre_mb():,} MB. ".replace(",", ".") + \
                    "Libera espacio (por ejemplo, vaciando la papelera) y vuelve a intentarlo."
        ui.preguntar(modo="error", titulo="No hay espacio suficiente", texto=texto, acciones=[])
        return
    if b.motor == "proton" and not N.proton_local():
        if not N.precargar_proton(ui.progreso):
            b.cfg["motor"] = "wine"          # sin Proton (sin internet): Wine lo intenta igual
            b.guardar()
    if not b.preparar(ui.progreso):
        ui.preguntar(modo="error", titulo="No se pudo preparar Beer", texto="Algo falló al crear el espacio para este programa.",
                     acciones=[], botella_log=b.nombre)
        return
    if suelto:
        N.instalar_deps(b, receta.get("deps", []) + info.get("deps", []), ui.progreso)
        N.registrar_archivo(ruta, b)
        if receta.get("nota"):
            N.notificar(f"Abriendo {info['nombre']}", receta["nota"])
        return lanzar(ui, b, ruta, info=info, receta=receta, suelto=True)
    # instalador: lo corre, espera a que termine y deja el programa en el menú Inicio
    antes = N.foto_lnk(b)
    ui.progreso(f"Instalando {info['nombre']}…", "Sigue los pasos del instalador. Cuando termine, Beer lo deja en tu menú Inicio.")
    codigo, seg, log = N.ejecutar(b, ruta, esperar_todo=True)
    ui.progreso(f"Terminando de instalar {info['nombre']}…", "Agregándolo a tu menú Inicio.")
    atajos = N.integrar(b, antes, info)
    if not atajos:
        diag = N.diagnosticar(log, codigo, seg, b) or {"titulo": "El instalador terminó, pero no encontré el programa",
                                                        "texto": "Puede que lo hayas cancelado, o que se haya instalado en otro lugar. Puedes mirar su carpeta C:.",
                                                        "acciones": []}
        acc = [a for a in diag["acciones"] if a["id"] != "otro_motor"] + [{"id": "carpeta", "texto": "Abrir su carpeta C:", "suave": True}]
        r = ui.preguntar(modo="error", titulo=diag["titulo"], texto=diag["texto"], acciones=acc, botella_log=b.nombre)
        if r == "carpeta":
            QProcess.startDetached("xdg-open", [str(b.pfx / "drive_c")])
        elif r == "drivers":
            QProcess.startDetached("quantum-drivers", [])
        return
    # lo que necesita el programa instalado, antes de la primera vez
    deps = list(receta.get("deps", []))
    for a in atajos[:3]:
        try:
            deps += N.analizar(a["exe"]).get("deps", [])
        except Exception:
            pass
        b.cfg.setdefault("analizados", []).append(a["exe"])
    N.instalar_deps(b, list(dict.fromkeys(deps)), ui.progreso)
    b.guardar()
    principal = atajos[0]
    N.notificar(f"{info['nombre']} está listo", "Lo encuentras en tu menú Inicio.", principal.get("icono") or "beer")
    r = ui.preguntar(modo="listo", titulo=f"{info['nombre']} está listo", texto="Lo encuentras en tu menú Inicio, como cualquier app.",
                     atajos=[{"nombre": a["nombre"], "icono": a.get("icono", "")} for a in atajos],
                     acciones=[{"id": "abrir", "texto": "Abrir ahora"}])
    if r == "abrir":
        extra = principal.get("args", "").split()
        lanzar(ui, b, Path(principal["exe"]), extra)


def flujo_instalado(ui, botella, exe, extra):
    b = N.Botella(botella)
    if not b.cfg:
        ui.preguntar(modo="error", titulo="Este programa ya no está", texto="Puede que lo hayas desinstalado desde Beer.", acciones=[])
        return
    if exe not in b.cfg.get("analizados", []):
        try:
            N.instalar_deps(b, N.analizar(exe).get("deps", []), ui.progreso)
        except Exception:
            pass
        b.cfg.setdefault("analizados", []).append(exe)
        b.guardar()
    lanzar(ui, b, Path(exe), extra)


def correr(modo, *args):
    app = QGuiApplication(sys.argv[:1])
    app.setApplicationName("beer")
    app.setDesktopFileName("beer")
    app.setQuitOnLastWindowClosed(False)
    QIcon.setThemeName(os.environ.get("QUANTUM_ICON_THEME", "Papirus-Dark"))
    if "Inter" in QFontDatabase.families():
        app.setFont(QFont("Inter", 10))
    ui = Puente(app)
    engine = QQmlApplicationEngine()
    try:
        import quantum_i18n
        quantum_i18n.qml(engine)
    except ImportError:
        class _Tr(QObject):
            @pyqtSlot(str, result=str)
            def t(self, s):
                return s
        engine._tr = _Tr(engine)
        engine.rootContext().setContextProperty("tr", engine._tr)
    engine.rootContext().setContextProperty("beer", ui)
    engine.rootContext().setContextProperty("store", ui)       # Theme.qml lee store.colors
    engine.warnings.connect(lambda ws: [print("QML:", w.toString(), file=sys.stderr) for w in ws])
    engine.load(QUrl.fromLocalFile(str(AQUI / "qml" / "Beer.qml")))
    if not engine.rootObjects():
        return 1
    ui.win = engine.rootObjects()[0]
    if modo == "gestor":
        ui.recargar()
        ui.ver(True)
        app.setQuitOnLastWindowClosed(True)
        return _salir(app, engine, ui)

    def trabajo():
        try:
            if modo == "archivo":
                flujo_archivo(ui, *args)
            else:
                flujo_instalado(ui, *args)
        except Exception as e:      # nunca dejar al usuario sin respuesta
            import traceback
            traceback.print_exc()
            ui.preguntar(modo="error", titulo="Algo salió mal en Beer", texto=str(e)[:300], acciones=[])
        ui.terminar.emit()
    ui.terminar.connect(app.quit)
    threading.Thread(target=trabajo, daemon=True).start()
    return _salir(app, engine, ui)


def _salir(app, engine, ui):
    """Corre la app y al final cierra la ventana antes que el puente: si no, QML avisa «… of null» en el registro."""
    r = app.exec()
    ui.win = None
    from PyQt6 import sip
    sip.delete(engine)
    return r
