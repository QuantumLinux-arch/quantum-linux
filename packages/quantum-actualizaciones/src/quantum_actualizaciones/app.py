"""Actualizaciones: la ventana para poner Quantum al día (reemplaza a la terminal de quantum-update).

Busca sin pedir contraseña (checkupdates usa una copia aparte de la base de pacman), muestra lo que hay en tres grupos
(Quantum con sus novedades, Sistema y Apps de Flatpak) y actualiza con la ventana de contraseña del escritorio,
contando en qué etapa va: preparar, descargar, copia de seguridad (snap-pac), instalar, terminar y apps.

Uso: quantum-actualizaciones          la ventana (busca al abrir)
     quantum-actualizaciones --ahora  la ventana y empieza a actualizar enseguida
Desarrollo: QUANTUM_ACT_DEMO=hay|aldia|listo|error muestra ese estado con datos de ejemplo (sin tocar el sistema);
            con «hay», «Actualizar todo» simula la actualización.
"""
import json
import os
import re
import subprocess
import sys
import threading
import time
import urllib.request
from pathlib import Path

from PyQt6.QtCore import QObject, QProcess, QTimer, QUrl, pyqtProperty, pyqtSignal, pyqtSlot
from PyQt6.QtGui import QGuiApplication, QIcon
from PyQt6.QtQml import QQmlApplicationEngine

try:
    from quantum_i18n import _
except ImportError:          # sin el módulo de idiomas: en español
    def _(s):
        return s


HERE = Path(__file__).resolve().parent
DEMO = os.environ.get("QUANTUM_ACT_DEMO", "")
HELPER = "/usr/lib/quantum/actualizaciones/actualizar"
CONFIG = Path(os.environ.get("XDG_CONFIG_HOME", Path.home() / ".config"))
STATE = Path(os.environ.get("XDG_STATE_HOME", Path.home() / ".local" / "state")) / "quantum"
LOG = STATE / "actualizaciones.log"
REBOOT = Path(os.environ.get("QUANTUM_REBOOT_FILE", "/run/quantum/reboot-required"))
ENV_C = {**os.environ, "LC_ALL": "C", "LANG": "C"}

# Nombres que entiende cualquiera
NOMBRES_QUANTUM = {
    "quantum-shell": _("El escritorio"), "quantum-desktop": _("La sesión de Quantum"), "quantum-store": "Quantum Store",
    "quantum-foton": "Fotón", "quantum-center": "Centro Quantum", "quantum-beer": "Beer", "quantum-shade": "Shade",
    "quantum-branding": _("Logos, fondos y arranque"), "quantum-settings": _("Ajustes del sistema"),
    "quantum-calamares-config": _("El instalador"), "quantum-drivers": "Drivers", "quantum-ayuda": _("Ayuda y sugerencias"),
    "quantum-keyring": _("Las llaves de Quantum"), "quantum-wayfire-decor": _("Los bordes de las ventanas"),
    "quantum-actualizaciones": _("Actualizaciones"), "quantum-files": _("Archivos"), "quantum-cronos": "Cronos",
    "quantum-migrate": _("Pasar desde Windows"), "quantum-link": "Quantum Link",
}
NOMBRES_SISTEMA = [
    (r"^linux(-zen|-cachyos|-lts)?$", _("El kernel")), (r"^linux.*-headers$", _("Encabezados del kernel")),
    (r"^(lib32-)?mesa$", _("Drivers de video")), (r"^(lib32-)?vulkan-", _("Vulkan")), (r"^nvidia", _("Driver de NVIDIA")),
    (r"^firefox$", "Firefox"), (r"^steam$", "Steam"), (r"^systemd$", _("El sistema base")), (r"^glibc$", _("El sistema base")),
    (r"^(lib32-)?pipewire", _("El sonido")), (r"^wayfire$", _("El gestor de ventanas")), (r"^wine", "Wine"),
    (r"^(networkmanager|iwd|wpa_supplicant)$", _("Internet y Wi-Fi")), (r"^bluez", "Bluetooth"),
    (r"^(qt6-|pyqt6|python-pyqt6)", _("Qt, la base de las apps")), (r"^quickshell", "Quickshell"),
    (r"^(sddm|plymouth|grub)$", _("El arranque")), (r"^mangohud|^gamemode", _("Herramientas para juegos")),
]
DESTACADOS_ORDEN = [_("El kernel"), _("Drivers de video"), _("Driver de NVIDIA"), _("El sistema base"), _("El gestor de ventanas"),
                    "Firefox", "Steam", _("El sonido"), "Wine", "Vulkan"]


def nombre_sistema(pkg):
    for rx, n in NOMBRES_SISTEMA:
        if re.search(rx, pkg):
            return n
    return ""


def tam(b):
    if b >= 1 << 30:
        return f"{b / (1 << 30):.1f} GB".replace(".", ",")
    if b >= 1 << 20:
        return f"{b / (1 << 20):.0f} MB"
    if b > 0:
        return f"{max(1, b // 1024)} KB"
    return ""


def a_bytes(txt):
    m = re.match(r"([\d.]+)\s*(B|KiB|MiB|GiB)", txt.strip())
    if not m:
        return 0
    return int(float(m.group(1)) * {"B": 1, "KiB": 1 << 10, "MiB": 1 << 20, "GiB": 1 << 30}[m.group(2)])


def vercmp(a, b):
    try:
        return int(subprocess.run(["vercmp", a, b], capture_output=True, text=True, timeout=3).stdout.strip() or 0)
    except (OSError, ValueError, subprocess.SubprocessError):
        return 0


def servidor_quantum():
    """El Server de [quantum] (de ahí se baja novedades.json, junto a quantum.db)."""
    try:
        out = subprocess.run(["pacman-conf", "-r", "quantum", "Server"], capture_output=True, text=True, timeout=5).stdout
        return out.split("\n")[0].strip()
    except (OSError, subprocess.SubprocessError):
        return ""


def leer_novedades():
    """novedades.json del repo [quantum]: {"quantum-shell": [{"version": "1.0.0-114", "puntos": ["…"]}], …}."""
    s = servidor_quantum()
    if not s:
        return {}
    url = s.rstrip("/") + "/novedades.json"
    try:
        if url.startswith("file://"):
            return json.loads(Path(url[7:]).read_text())
        with urllib.request.urlopen(url, timeout=6) as r:
            return json.loads(r.read().decode())
    except (OSError, ValueError):
        return {}


def buscar():
    """Lo que hay para actualizar, en grupos. Corre en un hilo: checkupdates tarda unos segundos."""
    # 0 = hay, 2 = no hay, 1 = error (sin internet, servidores caídos, o el escritorio revisando al mismo tiempo:
    # usan la misma copia de la base y la segunda falla por el bloqueo; por eso se reintenta)
    for intento in range(4):
        r = subprocess.run(["checkupdates"], capture_output=True, text=True, env=ENV_C)
        if r.returncode != 1:
            break
        time.sleep(2.5)
    if r.returncode == 1:
        sinred = subprocess.run(["sh", "-c", "getent hosts archlinux.org >/dev/null"]).returncode != 0
        return {"error": "sinred" if sinred else "buscar", "detalle": r.stderr[-2000:]}
    paquetes = []
    for line in r.stdout.splitlines():
        p = line.split()
        if len(p) >= 4 and p[2] == "->":
            paquetes.append({"paquete": p[0], "de": p[1], "a": p[3]})
    quantum = set(subprocess.run(["sh", "-c", "pacman -Sl quantum 2>/dev/null | awk '{print $2}'"],
                                 capture_output=True, text=True).stdout.split())
    # tamaños y descripciones, de la copia de la base que dejó checkupdates
    db = os.environ.get("CHECKUPDATES_DB") or f"{os.environ.get('TMPDIR', '/tmp')}/checkup-db-{os.getuid()}"
    info, nom = {}, None
    if paquetes:
        si = subprocess.run(["pacman", "-Si", "--dbpath", db] + [p["paquete"] for p in paquetes],
                            capture_output=True, text=True, env=ENV_C).stdout
        for line in si.splitlines():
            if ":" not in line:
                continue
            k, v = (x.strip() for x in line.split(":", 1))
            if k == "Name":
                nom = v
                info[nom] = {}
            elif nom and k in ("Download Size", "Description"):
                info[nom][k] = v
    total = 0
    q, s = [], []
    for p in paquetes:
        i = info.get(p["paquete"], {})
        p["bytes"] = a_bytes(i.get("Download Size", ""))
        total += p["bytes"]
        if p["paquete"] in quantum:
            p["nombre"] = NOMBRES_QUANTUM.get(p["paquete"], p["paquete"])
            p["desc"] = i.get("Description", "")
            q.append(p)
        else:
            p["nombre"] = nombre_sistema(p["paquete"])
            s.append(p)
    # Flatpak: las apps (Sober/Roblox deja de abrir si no se actualiza)
    apps = []
    fr = subprocess.run(["sh", "-c", "command -v flatpak >/dev/null && flatpak remote-ls --updates --app "
                                     "--columns=name,application,version 2>/dev/null"], capture_output=True, text=True)
    for line in fr.stdout.splitlines():
        c = line.split("\t")
        if len(c) >= 2:
            apps.append({"paquete": c[1], "nombre": c[0], "de": "", "a": c[2] if len(c) > 2 else "", "bytes": 0})
    # novedades de cada paquete de Quantum: las versiones entre la instalada y la nueva
    nov = leer_novedades() if q else {}
    for p in q:
        puntos = []
        for e in nov.get(p["paquete"], []):
            v = e.get("version", "")
            if v and vercmp(p["de"], v) < 0 and vercmp(v, p["a"]) <= 0:
                puntos += e.get("puntos", [])
        p["novedades"] = puntos
    s.sort(key=lambda p: (p["nombre"] == "", DESTACADOS_ORDEN.index(p["nombre"]) if p["nombre"] in DESTACADOS_ORDEN else 99, p["paquete"]))
    return {"quantum": q, "sistema": s, "apps": apps, "bytes": total}


def reinicio_pendiente():
    try:
        pk = [l.strip() for l in REBOOT.read_text().splitlines() if l.strip()]
    except OSError:
        return []
    out = []
    for p in pk:
        n = NOMBRES_QUANTUM.get(p) or nombre_sistema(p) or (_("las apps de Quantum") if p.startswith("quantum-") else "")
        if n and n.lower() not in [x.lower() for x in out]:
            out.append(n)
    return out or [_("el sistema")]


def explicar(texto, codigo):
    """Mensaje claro según lo que pasó."""
    t = texto.lower()
    if codigo in (126, 127):
        return _("Se canceló: no se escribió la contraseña. No se cambió nada.")
    if any(k in t for k in ("could not resolve", "failed to connect", "couldn't resolve", "network is unreachable",
                            "timed out", "no route to host", "temporary failure in name resolution", "failed retrieving file")):
        return _("Se cortó la conexión a internet. Conéctate y vuelve a intentarlo: lo que ya se bajó no se pierde.")
    if "not enough free disk space" in t or "no space left" in t:
        return _("No hay espacio suficiente en el disco. Libera espacio (por ejemplo, vacía la papelera) e inténtalo de nuevo.")
    if "exists in filesystem" in t or "conflicting files" in t:
        return _("Un archivo de un paquete choca con otro que ya está en tu PC. Inténtalo de nuevo; si sigue, repórtalo desde Ayuda.")
    if "invalid or corrupted package" in t or "signature" in t and ("invalid" in t or "unknown trust" in t):
        return _("Una firma de seguridad no coincide. Vuelve a intentarlo en unos minutos; si sigue, repórtalo desde Ayuda.")
    if "unable to lock database" in t:
        return _("Otra instalación está usando el sistema. Espera a que termine y vuelve a intentarlo.")
    if "unresolvable package conflicts" in t or "conflicting dependencies" in t or "breaks dependency" in t:
        return _("Dos paquetes no se pueden actualizar juntos todavía. Suele arreglarse solo en unas horas: inténtalo más tarde.")
    if codigo == 10:
        return _("No se pudo leer la lista de actualizaciones de los servidores. Revisa tu conexión e inténtalo de nuevo.")
    return _("La actualización no terminó. Puedes reintentar; tu sistema sigue como estaba antes de empezar.")


ETAPAS = ["preparar", "descargar", "copia", "instalar", "terminar", "apps"]


class Actualizaciones(QObject):
    cambio = pyqtSignal()
    colorsChanged = pyqtSignal()
    logChanged = pyqtSignal()
    _hallado = pyqtSignal("QVariant")

    def __init__(self):
        super().__init__()
        self._estado = "buscando"          # buscando | aldia | hay | actualizando | listo | error | sinred
        self._datos = {"quantum": [], "sistema": [], "apps": [], "bytes": 0}
        self._etapa, self._progreso, self._actual = 0, 0.0, ""
        self._error, self._log, self._reinicio = "", [], []
        self._revisado = 0.0
        self._colors, self._serp = {}, False
        self._proc = None
        self._hallado.connect(self._al_hallar)
        self._load_colors()
        QTimer(self, interval=1500, timeout=self._load_colors).start()

    # ---- colores del sistema (como las demás apps de Quantum)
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

    # ---- estado para la ventana
    @pyqtProperty(str, notify=cambio)
    def estado(self): return self._estado

    @pyqtProperty("QVariant", notify=cambio)
    def quantum(self): return self._datos["quantum"]

    @pyqtProperty("QVariant", notify=cambio)
    def sistema(self): return self._datos["sistema"]

    @pyqtProperty("QVariant", notify=cambio)
    def apps(self): return self._datos["apps"]

    @pyqtProperty(int, notify=cambio)
    def total(self): return len(self._datos["quantum"]) + len(self._datos["sistema"]) + len(self._datos["apps"])

    @pyqtProperty(str, notify=cambio)
    def tamano(self): return tam(self._datos["bytes"])

    @pyqtProperty(int, notify=cambio)
    def etapa(self): return self._etapa

    @pyqtProperty(float, notify=cambio)
    def progreso(self): return self._progreso

    @pyqtProperty(str, notify=cambio)
    def actual(self): return self._actual

    @pyqtProperty(str, notify=cambio)
    def error(self): return self._error

    @pyqtProperty("QVariant", notify=cambio)
    def reinicio(self): return self._reinicio

    @pyqtProperty(str, notify=cambio)
    def revisado(self):
        if not self._revisado:
            return ""
        m = int((time.time() - self._revisado) // 60)
        return _("Revisado hace un momento") if m < 1 else _("Revisado hace %d min") % m

    @pyqtProperty(str, notify=logChanged)
    def log(self): return "\n".join(self._log[-500:])

    def _poner(self, **k):
        for a, v in k.items():
            setattr(self, "_" + a, v)
        self.cambio.emit()

    def _anotar(self, linea):
        self._log.append(linea)
        if len(self._log) > 4000:
            del self._log[:1000]
        self.logChanged.emit()

    # ---- buscar
    @pyqtSlot()
    def buscar(self):
        if self._estado == "actualizando":
            return
        self._poner(estado="buscando", error="")
        if DEMO:
            QTimer.singleShot(1600, lambda: self._al_hallar(demo_datos(DEMO)))
            return
        threading.Thread(target=lambda: self._hallado.emit(buscar()), daemon=True).start()

    def _al_hallar(self, d):
        self._revisado = time.time()
        if d.get("error"):
            if d.get("detalle"):
                self._anotar(d["detalle"])
            self._poner(estado="sinred" if d["error"] == "sinred" else "error",
                        error=_("No hay conexión a internet. Conéctate para buscar actualizaciones.") if d["error"] == "sinred"
                        else _("No se pudo revisar si hay actualizaciones. Inténtalo de nuevo en un rato."))
            return
        self._datos = d
        n = len(d["quantum"]) + len(d["sistema"]) + len(d["apps"])
        self._poner(estado="hay" if n else "aldia", reinicio=reinicio_pendiente() if not n and REBOOT.exists() else [])
        if DEMO in ("listo", "error"):
            QTimer.singleShot(400, self.actualizar)

    # ---- actualizar
    @pyqtSlot()
    def actualizar(self):
        if self._estado != "hay":
            return
        self._log = []
        self.logChanged.emit()
        self._poner(estado="actualizando", etapa=0, progreso=0.0, actual=_("Preparando…"), error="")
        if DEMO:
            return self._demo_actualizar()
        n_sis = len(self._datos["quantum"]) + len(self._datos["sistema"])
        # el escritorio no muestra su propio aviso de reiniciar mientras tanto (esta ventana lo ofrece al final)
        QProcess.startDetached("qs", ["-c", "quantum", "ipc", "call", "updates", "hold"])
        if n_sis:
            self._root(n_sis)
        else:
            self._flatpak()

    def _root(self, n):
        p = QProcess(self)
        self._proc = p
        p.setProcessChannelMode(QProcess.ProcessChannelMode.MergedChannels)
        cuenta = {"bajados": 0, "resto": ""}

        def leer():
            datos = cuenta["resto"] + bytes(p.readAll()).decode(errors="ignore")
            lineas = datos.split("\n")
            cuenta["resto"] = lineas.pop()
            for linea in lineas:
                self._linea_pacman(linea.rstrip("\r"), n, cuenta)

        def fin(codigo, _st):
            leer()
            if cuenta["resto"]:
                self._linea_pacman(cuenta["resto"], n, cuenta)
            self._guardar_log()
            if codigo == 0:
                self._flatpak()
            else:
                self._poner(estado="error", error=explicar("\n".join(self._log), codigo))
                avisar_shell()
        p.readyRead.connect(leer)
        p.finished.connect(fin)
        p.start("pkexec", ["--disable-internal-agent", HELPER])

    def _linea_pacman(self, linea, n, cuenta):
        self._anotar(linea)
        s = linea.strip()
        if s.startswith("ETAPA "):
            e = s[6:]
            if e == "preparar":
                self._poner(etapa=0, progreso=0.02, actual=_("Revisando los servidores…"))
            elif e == "descargar":
                self._poner(etapa=1, progreso=0.06, actual=_("Descargando…"))
            elif e == "instalar":
                self._poner(etapa=max(self._etapa, 2), progreso=max(self._progreso, 0.42), actual=_("Revisando los paquetes descargados…"))
            return
        if s.startswith("AVISO "):
            t = {"esperando": _("Esperando a que termine otra instalación…"), "servidores": _("Buscando servidores que respondan…"),
                 "bloqueo": _("Se quitó un bloqueo de una instalación anterior que no terminó")}.get(s[6:], "")
            if t:
                self._poner(actual=t)
            return
        # descarga: « mesa-1:25.0-1-x86_64 downloading...» o «downloading mesa-…»
        m = re.match(r"^(?:downloading\s+(\S+?)(?:\.pkg\.tar\.\w+)?\.\.\.|(\S+)\s+downloading\.\.\.)$", s)
        if m and self._etapa <= 1:
            cuenta["bajados"] += 1
            nom = re.sub(r"-[^-]+-[^-]+-(x86_64|any)$", "", m.group(1) or m.group(2))
            k = min(1.0, cuenta["bajados"] / max(1, n))
            self._poner(etapa=1, progreso=0.06 + 0.36 * k, actual=_("Descargando %s (%d de %d)") % (nom, min(cuenta["bajados"], n), n))
            return
        if "pre-transaction hooks" in s:
            self._poner(etapa=2, progreso=max(self._progreso, 0.43), actual=_("Guardando una copia del sistema por si algo falla…"))
            return
        m = re.match(r"^\((\d+)/(\d+)\)\s+(upgrading|installing|reinstalling|removing|downgrading)\s+(\S+)", s)
        if m and self._etapa <= 3:
            i, tot, accion, nom = int(m.group(1)), int(m.group(2)), m.group(3), m.group(4)
            verbo = _("Quitando") if accion == "removing" else _("Instalando")
            self._poner(etapa=3, progreso=0.45 + 0.40 * i / max(1, tot), actual=f"{verbo} {nom} ({i} de {tot})")
            return
        if "post-transaction hooks" in s:
            self._poner(etapa=4, progreso=max(self._progreso, 0.86), actual=_("Terminando de configurar…"))
            return
        m = re.match(r"^\((\d+)/(\d+)\)\s+(.+)$", s)
        if m and self._etapa == 4:
            i, tot = int(m.group(1)), int(m.group(2))
            self._poner(progreso=0.86 + 0.08 * i / max(1, tot))

    def _flatpak(self):
        if not self._datos["apps"]:
            return self._terminar()
        self._poner(etapa=5, progreso=max(self._progreso, 0.94), actual=_("Actualizando tus apps…"))
        p = QProcess(self)
        self._proc = p
        p.setProcessChannelMode(QProcess.ProcessChannelMode.MergedChannels)
        n = len(self._datos["apps"])

        def leer():
            for linea in bytes(p.readAll()).decode(errors="ignore").replace("\r", "\n").splitlines():
                if not linea.strip():
                    continue
                self._anotar(linea)
                m = re.search(r"(\d+)/(\d+)", linea)
                if m and int(m.group(2)) > 0:
                    i, tot = int(m.group(1)), int(m.group(2))
                    self._poner(progreso=0.94 + 0.06 * min(1, i / tot), actual=_("Actualizando tus apps (%d de %d)") % (min(i, tot), tot))

        def fin(codigo, _st):
            leer()
            self._guardar_log()
            if codigo == 0:
                self._terminar()
            else:
                self._poner(estado="error", error=_("El sistema quedó al día, pero algunas apps no se pudieron actualizar. Inténtalo de nuevo."))
                avisar_shell()
        p.readyRead.connect(leer)
        p.finished.connect(fin)
        p.start("flatpak", ["update", "-y", "--noninteractive"])
        self._n_apps = n

    def _terminar(self):
        self._poner(estado="listo", etapa=6, progreso=1.0, actual="", reinicio=reinicio_pendiente() if REBOOT.exists() else [])
        avisar_shell()

    def _guardar_log(self):
        try:
            STATE.mkdir(parents=True, exist_ok=True)
            LOG.write_text("\n".join(self._log[-3000:]) + "\n")
        except OSError:
            pass

    @pyqtSlot()
    def reiniciar(self):
        if not DEMO:
            QProcess.startDetached("systemctl", ["reboot"])

    @pyqtSlot()
    def cerrar(self):
        QGuiApplication.quit()

    @pyqtSlot(result=bool)
    def ocupado(self):
        return self._estado == "actualizando"

    @pyqtSlot()
    def copiarDetalles(self):
        QGuiApplication.clipboard().setText("\n".join(self._log[-800:]))

    # ---- demostración (para capturas y para revisar el diseño)
    def _demo_actualizar(self):
        pasos = [(0, .03, "Revisando los servidores…"), (1, .12, "Descargando linux-cachyos (1 de 23)"), (1, .25, "Descargando mesa (6 de 23)"),
                 (1, .40, "Descargando firefox (19 de 23)"), (2, .44, "Guardando una copia del sistema por si algo falla…"),
                 (3, .52, "Instalando linux-cachyos (2 de 23)"), (3, .66, "Instalando mesa (9 de 23)"), (3, .82, "Instalando quantum-shell (21 de 23)"),
                 (4, .9, "Terminando de configurar…"), (5, .96, "Actualizando tus apps (1 de 2)")]
        for i, (e, p, t) in enumerate(pasos):
            QTimer.singleShot(900 * (i + 1), lambda e=e, p=p, t=t: (self._anotar(f"[demo] {t}"), self._poner(etapa=e, progreso=p, actual=t)))
        fin = 900 * (len(pasos) + 1)
        if DEMO == "error":
            QTimer.singleShot(fin, lambda: self._poner(estado="error", error=explicar("failed retrieving file 'mesa' from mirror : Could not resolve host", 1)))
        else:
            self._reinicio = [_("El kernel"), _("El escritorio")]
            QTimer.singleShot(fin, lambda: self._poner(estado="listo", etapa=6, progreso=1.0, actual=""))


def demo_datos(modo):
    if modo == "aldia":
        return {"quantum": [], "sistema": [], "apps": [], "bytes": 0}
    q = [{"paquete": "quantum-shell", "nombre": "El escritorio", "de": "1.0.0-112", "a": "1.0.0-114", "bytes": 3 << 20,
          "desc": "Quantum Shell", "novedades": ["La bienvenida ya no vuelve a salir después de reiniciar.",
                                                  "Novedades ya no aparece en un sistema recién instalado."]},
         {"paquete": "quantum-beer", "nombre": "Beer", "de": "1.0.0-8", "a": "1.0.0-9", "bytes": 1 << 20,
          "desc": "Abre programas de Windows", "novedades": ["Al probar con el otro motor, el juego conserva su nombre."]},
         {"paquete": "quantum-branding", "nombre": "Logos, fondos y arranque", "de": "1.0.0-33", "a": "1.0.0-34", "bytes": 14 << 20,
          "desc": "", "novedades": ["Nueva animación de encendido: la estrella se vuelve el átomo."]}]
    s = [{"paquete": "linux-cachyos", "nombre": "El kernel", "de": "7.3.9-1", "a": "7.3.10-1", "bytes": 150 << 20},
         {"paquete": "mesa", "nombre": "Drivers de video", "de": "1:26.0.1-1", "a": "1:26.0.2-1", "bytes": 33 << 20},
         {"paquete": "firefox", "nombre": "Firefox", "de": "147.0-1", "a": "147.0.1-1", "bytes": 72 << 20},
         {"paquete": "pipewire", "nombre": "El sonido", "de": "1:1.6.0-1", "a": "1:1.6.1-1", "bytes": 2 << 20}]
    s += [{"paquete": f"lib{n}", "nombre": "", "de": "1.0-1", "a": "1.0-2", "bytes": 1 << 19} for n in
          ("xml2", "png", "jpeg-turbo", "archive", "curl", "drm", "input", "nghttp2", "ssh2", "tiff", "webp", "x11", "xcb", "zstd", "ffi")]
    a = [{"paquete": "org.vinegarhq.Sober", "nombre": "Sober", "de": "", "a": "1.5.2", "bytes": 0},
         {"paquete": "com.spotify.Client", "nombre": "Spotify", "de": "", "a": "1.2.60", "bytes": 0}]
    return {"quantum": q, "sistema": s, "apps": a, "bytes": sum(p["bytes"] for p in q + s)}


def avisar_shell():
    """El escritorio vuelve a revisar; si falta reiniciar, lo recuerda en 2 horas (esta ventana ya lo ofreció)."""
    if not DEMO:
        QProcess.startDetached("qs", ["-c", "quantum", "ipc", "call", "updates", "release"])


def main():
    os.environ.setdefault("QT_QUICK_CONTROLS_STYLE", "Basic")
    app = QGuiApplication(sys.argv)
    app.setApplicationName("Actualizaciones")
    app.setDesktopFileName("quantum-actualizaciones")
    app.setWindowIcon(QIcon.fromTheme("quantum-actualizaciones", QIcon(str(HERE / "assets" / "quantum-actualizaciones.svg"))))
    act = Actualizaciones()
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
    ctx = engine.rootContext()
    ctx.setContextProperty("act", act)
    ctx.setContextProperty("assetsDir", QUrl.fromLocalFile(str(HERE / "assets")).toString())
    engine.warnings.connect(lambda ws: [print("QML:", w.toString(), file=sys.stderr) for w in ws])
    engine.load(QUrl.fromLocalFile(str(HERE / "qml" / "Main.qml")))
    if not engine.rootObjects():
        return 1
    act.buscar()
    if "--ahora" in sys.argv:
        # empieza solo cuando termine de buscar
        def ver():
            if act.estado == "hay":
                act.actualizar()
            elif act.estado == "buscando":
                QTimer.singleShot(300, ver)
        QTimer.singleShot(300, ver)
    r = app.exec()
    from PyQt6 import sip
    sip.delete(engine)          # la ventana se va antes que el puente (sin avisos «… of null»)
    return r
