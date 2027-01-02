"""Beer: el cerebro. Analiza el programa, elige el motor, arma la botella, instala lo que falta, integra lo instalado
al menú Inicio y traduce los errores. No usa Qt: la ventana (app.py) y la línea de comandos (__main__.py) lo llaman.

Motores (por dentro):
  - «wine»:   Wine Staging del sistema. Para programas: funciona sin internet desde el primer momento.
  - «proton»: Proton-GE con umu-launcher (DXVK, VKD3D, arreglos para juegos). Se descarga solo la primera vez.
Botellas: ~/.local/share/beer/botellas/<nombre>/ con pfx/ (el «disco C:») y beer.json. Una por programa instalado o
juego; los programas sueltos chicos comparten la botella «general».
"""
import fnmatch
import glob
import hashlib
import json
import os
import re
import shutil
import struct
import subprocess
import time
import unicodedata
from pathlib import Path

HOME = Path.home()
DATOS = Path(os.environ.get("XDG_DATA_HOME", HOME / ".local" / "share"))
BEER = DATOS / "beer"
BOTELLAS = BEER / "botellas"
ESTADO = Path(os.environ.get("XDG_STATE_HOME", HOME / ".local" / "state")) / "beer"
APPS = DATOS / "applications"
ICONOS = BEER / "iconos"
ARCHIVOS = BEER / "archivos.json"           # ruta de un programa suelto → botella donde se abrió
AQUI = Path(__file__).resolve().parent
RECETAS = AQUI / "recetas.json"
PROTON_DIRS = [DATOS / "Steam" / "compatibilitytools.d", HOME / ".steam" / "root" / "compatibilitytools.d", DATOS / "umu" / "compatibilitytools"]


def _carga(p, defecto):
    try:
        return json.loads(Path(p).read_text())
    except (OSError, ValueError):
        return defecto


def _guarda(p, dato):
    p = Path(p)
    p.parent.mkdir(parents=True, exist_ok=True)
    tmp = p.with_suffix(p.suffix + ".tmp")
    tmp.write_text(json.dumps(dato, ensure_ascii=False, indent=1))
    tmp.replace(p)


def slug(texto):
    t = unicodedata.normalize("NFKD", texto).encode("ascii", "ignore").decode().lower()
    t = re.sub(r"[^a-z0-9]+", "-", t).strip("-")
    return t[:40] or "programa"


# ======================= análisis del programa =======================
PALABRAS_INSTALADOR = ("setup", "install", "instalar", "instalador", "installer", "instalacion")
FIRMAS_INSTALADOR = {b"Inno Setup": "Inno Setup", b"Nullsoft": "NSIS", b"InstallShield": "InstallShield",
                     b"WiX Toolset": "WiX", b"Setup Factory": "Setup Factory", b"InstallAware": "InstallAware",
                     b"Advanced Installer": "Advanced Installer", b"Squirrel": "Squirrel", b"Clickteam Install": "Clickteam"}
# pistas de juego: lo que el .exe pide (d3d11/dxgi solos no: muchos programas normales los usan) y lo que trae al lado
DLL_JUEGO = ("d3d9.dll", "d3d12.dll", "vulkan-1.dll", "xinput1_3.dll", "xinput1_4.dll", "xinput9_1_0.dll", "dinput8.dll",
             "steam_api.dll", "steam_api64.dll", "x3daudio1_7.dll", "xaudio2_7.dll", "physxloader.dll", "binkw32.dll",
             "bink2w64.dll", "fmod.dll", "fmodex.dll", "eossdk-win64-shipping.dll", "galaxy.dll", "galaxy64.dll")
VECINOS_JUEGO = ("steam_api.dll", "steam_api64.dll", "unityplayer.dll", "gameoverlayrenderer64.dll", "binkw32.dll", "bink2w64.dll",
                 "fmod.dll", "fmodex.dll", "physxloader.dll", "eossdk-win64-shipping.dll", "galaxy.dll", "galaxy64.dll",
                 "steam_appid.txt", "goggame.dll")
# archivo de Windows que pide el programa → receta de winetricks que lo trae
DEPS = [("msvcp140*.dll", "vcrun2022"), ("vcruntime140*.dll", "vcrun2022"), ("concrt140.dll", "vcrun2022"), ("vcomp140.dll", "vcrun2022"),
        ("mfc140*.dll", "vcrun2022"), ("msvcp120.dll", "vcrun2013"), ("msvcr120.dll", "vcrun2013"), ("mfc120*.dll", "vcrun2013"),
        ("msvcp110.dll", "vcrun2012"), ("msvcr110.dll", "vcrun2012"), ("msvcp100.dll", "vcrun2010"), ("msvcr100.dll", "vcrun2010"),
        ("mfc100*.dll", "vcrun2010"), ("msvcp90.dll", "vcrun2008"), ("msvcr90.dll", "vcrun2008"), ("msvcp80.dll", "vcrun2005"),
        ("msvcr80.dll", "vcrun2005"), ("mfc42*.dll", "mfc42"), ("msvbvm60.dll", "vb6run"), ("d3dx9_*.dll", "d3dx9"),
        ("d3dx10_*.dll", "d3dx10"), ("d3dx11_*.dll", "d3dx11_43"), ("d3dcompiler_43.dll", "d3dcompiler_43"),
        ("d3dcompiler_47.dll", "d3dcompiler_47"), ("xact*.dll", "xact"), ("x3daudio*.dll", "xact"), ("physxloader.dll", "physx"),
        ("xinput1_1.dll", "xinput"), ("xinput1_2.dll", "xinput"), ("gdiplus.dll", "gdiplus")]
NOMBRE_DEP = {"vcrun2022": "Visual C++ 2015–2022", "vcrun2013": "Visual C++ 2013", "vcrun2012": "Visual C++ 2012",
              "vcrun2010": "Visual C++ 2010", "vcrun2008": "Visual C++ 2008", "vcrun2005": "Visual C++ 2005",
              "mfc42": "MFC 4.2", "vb6run": "Visual Basic 6", "d3dx9": "DirectX 9", "d3dx10": "DirectX 10",
              "d3dx11_43": "DirectX 11", "d3dcompiler_43": "compilador de DirectX", "d3dcompiler_47": "compilador de DirectX",
              "xact": "sonido de DirectX", "physx": "PhysX", "xinput": "controles de Xbox", "gdiplus": "GDI+",
              "dotnet48": ".NET Framework 4.8", "dotnet40": ".NET Framework 4.0", "dotnet35": ".NET Framework 3.5",
              "dotnetdesktop8": ".NET 8 (escritorio)", "dotnetdesktop6": ".NET 6 (escritorio)", "corefonts": "fuentes de Windows",
              "dxvk": "DXVK", "vkd3d": "VKD3D"}


def dep_de_dll(dll):
    dll = dll.lower()
    for patron, verbo in DEPS:
        if fnmatch.fnmatch(dll, patron):
            return verbo
    return None


def analizar(ruta):
    """Lee el programa por dentro (sin abrirlo): tipo, 32/64 bits, qué archivos de Windows pide, nombre y empresa."""
    ruta = Path(ruta)
    info = {"ruta": str(ruta), "archivo": ruta.name, "ext": ruta.suffix.lower(), "tipo": "programa", "instalador": None,
            "bits": 64, "dlls": [], "deps": [], "dotnet": None, "producto": "", "empresa": "", "descripcion": "", "juego": False}
    n = ruta.name.lower()
    if info["ext"] == ".msi":
        info.update(tipo="instalador", instalador="MSI")
    elif info["ext"] in (".bat", ".cmd", ".lnk"):
        return info
    try:
        from .pe import PE
        pe = PE(ruta)
        info["bits"] = pe.bits
        info["dlls"] = pe.dlls()
        v = pe.version()
        info["producto"] = v.get("ProductName", "").strip()
        info["empresa"] = v.get("CompanyName", "").strip()
        info["descripcion"] = v.get("FileDescription", "").strip()
        if pe.es_dotnet():
            info["dotnet"] = "4"
            m = re.search(rb"v(\d)\.\d\.\d{4,5}", pe.d[:4 * 1024 * 1024])
            if m:
                info["dotnet"] = m.group(1).decode()
        # instaladores conocidos: su firma está en los recursos o en lo que va pegado al final del .exe
        with open(ruta, "rb") as f:
            cabeza = f.read(3 * 1024 * 1024)
            try:
                f.seek(max(0, ruta.stat().st_size - 512 * 1024))
                cola = f.read()
            except OSError:
                cola = b""
        for firma, nombre in FIRMAS_INSTALADOR.items():
            if firma in cabeza or firma in cola:
                info.update(tipo="instalador", instalador=nombre)
                break
    except Exception as e:
        info["error_pe"] = str(e)
    if info["tipo"] != "instalador" and any(w in n for w in PALABRAS_INSTALADOR):
        info.update(tipo="instalador", instalador=info["instalador"] or "desconocido")
    # ¿juego? por lo que pide y por lo que hay al lado (Unity, Unreal, Steam)
    carpeta = ruta.parent
    vecinos = set()
    try:
        vecinos = {p.name.lower() for p in carpeta.iterdir()}
    except OSError:
        pass
    if any(d in info["dlls"] for d in DLL_JUEGO) or any(v in vecinos for v in VECINOS_JUEGO) or any(v.endswith("_data") for v in vecinos) or (carpeta / "Engine" / "Binaries").exists():
        info["juego"] = True
    if re.search(r"(?i)\b(game|juego|gog\.com)\b", " ".join([info["descripcion"], info["empresa"], info["producto"]])):
        info["juego"] = True
    # lo que falta: lo que pide y no trae al lado
    deps = []
    for d in info["dlls"]:
        v = dep_de_dll(d)
        if v and d not in vecinos and v not in deps:
            deps.append(v)
    info["deps"] = deps
    info["nombre"] = nombre_bonito(info)
    return info


def nombre_bonito(info):
    p = info.get("producto") or ""
    if p and not re.search(r"(?i)^(setup|installer|instalador)$", p):
        return p.strip()
    base = Path(info["archivo"]).stem
    base = re.sub(r"(?i)[ _.-]*(setup|installer|install|instalador|win(32|64)?|x64|x86|amd64|portable)\b", "", base)
    base = re.sub(r"[ _.-]*v?\d+([._]\d+)+.*$", "", base)
    base = re.sub(r"[_]+", " ", base).strip(" -._")
    return base or Path(info["archivo"]).stem


# ======================= recetas: lo que sabemos de programas conocidos =======================
def receta_para(info):
    """La receta que corresponde (la primera que coincide) o {}."""
    datos = _carga(RECETAS, {"recetas": []})
    campos = {"archivo": info.get("archivo", ""), "producto": info.get("producto", ""), "empresa": info.get("empresa", ""),
              "descripcion": info.get("descripcion", "")}
    for r in datos.get("recetas", []):
        for campo, patron in r.get("coincide", {}).items():
            if campos.get(campo) and re.search(patron, campos[campo]):
                return r
    return {}


# ======================= motores =======================
def proton_local():
    """La carpeta del Proton-GE más nuevo ya descargado, o None."""
    cands = []
    for d in PROTON_DIRS:
        cands += [Path(p).parent for p in glob.glob(str(d / "GE-Proton*" / "proton"))]
    if not cands:
        return None
    def clave(p):
        return [int(x) for x in re.findall(r"\d+", p.name)] or [0]
    return max(cands, key=clave)


def hay_umu():
    return shutil.which("umu-run") is not None


def hay_wine():
    return shutil.which("wine") is not None


def hay_internet(timeout=3):
    import socket
    try:
        socket.create_connection(("github.com", 443), timeout=timeout).close()
        return True
    except OSError:
        return False


PRECARGA = BEER / ".precarga"


def en_vivo():
    """Sistema en vivo (el pendrive del instalador): lo escrito va a la memoria, con poco espacio."""
    return Path("/run/archiso").is_dir()


def libre_mb(ruta=None):
    r = Path(ruta or BEER)
    while not r.exists() and r != r.parent:
        r = r.parent
    try:
        return shutil.disk_usage(r).free // (1024 * 1024)
    except OSError:
        return 1 << 30


# lo que ocupa un disco C: nuevo de Wine (~380 MB) más margen para instalar algo; en Btrfs las botellas
# siguientes casi no ocupan, pero la primera vez (o sin Btrfs) se necesita todo
ESPACIO_PLANTILLA_MB = 600
ESPACIO_PROTON_MB = 2500


def falta_espacio(motor="wine"):
    """Devuelve cuántos MB faltan para preparar una botella (0 si alcanza)."""
    necesita = ESPACIO_PROTON_MB if motor == "proton" and not proton_local() else 0
    if not (PLANTILLA / "system.reg").exists():
        necesita += ESPACIO_PLANTILLA_MB
    else:
        necesita += 150
    return max(0, necesita - libre_mb())


def precargar_proton(progreso=None):
    """Descarga Proton-GE y el entorno de umu (solo la primera vez). Devuelve True si quedó listo."""
    if proton_local() and (DATOS / "umu").exists():
        return True
    if not hay_umu():
        return False
    lock = BEER / ".precarga.lock"
    BEER.mkdir(parents=True, exist_ok=True)
    try:
        fd = os.open(lock, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
        os.write(fd, str(os.getpid()).encode())
        os.close(fd)
    except FileExistsError:
        try:   # otro Beer ya lo está bajando: esperar a que termine
            pid = int(lock.read_text() or 0)
            os.kill(pid, 0)
        except (ValueError, OSError):
            lock.unlink(missing_ok=True)
            return precargar_proton(progreso)
        while lock.exists():
            if progreso:
                progreso("Preparando el motor para juegos (solo la primera vez)…", estado_descarga(), None)
            time.sleep(1)
        return proton_local() is not None
    try:
        env = dict(os.environ, WINEPREFIX=str(PRECARGA), GAMEID="0", PROTONPATH="GE-Proton", STORE="none", UMU_LOG="0",
                   PROTON_USE_XALIA="0")
        p = subprocess.Popen(["umu-run", "wineboot", "-u"], env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        while p.poll() is None:
            if progreso:
                progreso("Preparando el motor para juegos (solo la primera vez)…", estado_descarga(), None)
            time.sleep(1)
        shutil.rmtree(PRECARGA, ignore_errors=True)
        return proton_local() is not None
    finally:
        lock.unlink(missing_ok=True)


def tam_descarga():
    """MB bajados de verdad (los archivos comprimidos de Proton y del entorno de umu), sin contar lo descomprimido."""
    t = 0
    for d in [DATOS / "umu", HOME / ".cache" / "umu", *PROTON_DIRS]:
        for raiz, _, archivos in os.walk(d):
            for a in archivos:
                if re.search(r"\.(tar(\.\w+)?|tgz|zst|xz|gz)$", a):
                    try:
                        t += os.lstat(os.path.join(raiz, a)).st_size
                    except OSError:
                        pass
    return t // (1024 * 1024)


_descarga = {"mb": -1, "quieto": 0}


def estado_descarga():
    """Texto bajo la barra mientras se prepara Proton: conectando, cuánto bajó, o descomprimiendo."""
    mb = tam_descarga()
    _descarga["quieto"] = _descarga["quieto"] + 1 if mb == _descarga["mb"] else 0
    _descarga["mb"] = mb
    if mb == 0:
        return "Conectando… (se descargan unos 600 MB)"
    if _descarga["quieto"] >= 3:      # el archivo dejó de crecer: ya bajó y lo está descomprimiendo
        return f"Descomprimiendo… ({mb} MB descargados)"
    return f"{mb} MB descargados"


# ======================= botellas =======================
class Botella:
    def __init__(self, nombre):
        self.nombre = nombre
        self.dir = BOTELLAS / nombre
        self.pfx = self.dir / "pfx"
        self.cfg = _carga(self.dir / "beer.json", {})

    @property
    def motor(self):
        return self.cfg.get("motor", "wine")

    def existe(self):
        return (self.pfx / "system.reg").exists()

    def guardar(self):
        _guarda(self.dir / "beer.json", self.cfg)

    @classmethod
    def nueva(cls, base, motor, titulo, tipo):
        n, k = slug(base), 2
        while (BOTELLAS / n).exists():
            n, k = f"{slug(base)}-{k}", k + 1
        b = cls(n)
        b.dir.mkdir(parents=True)
        b.cfg = {"titulo": titulo, "motor": motor, "tipo": tipo, "creada": time.strftime("%Y-%m-%d %H:%M"), "deps": [], "atajos": []}
        b.guardar()
        return b

    @classmethod
    def todas(cls):
        if not BOTELLAS.exists():
            return []
        return [cls(p.name) for p in sorted(BOTELLAS.iterdir()) if (p / "beer.json").exists()]

    # --- entorno y comandos ---
    def entorno(self, extra=None):
        env = dict(os.environ)
        env["WINEPREFIX"] = str(self.pfx)
        env["WINEDEBUG"] = "fixme-all"
        env["WINEDLLOVERRIDES"] = "winemenubuilder.exe=d" + (";" + self.cfg["dll"] if self.cfg.get("dll") else "")
        if self.motor == "proton":
            pl = proton_local()
            env["PROTONPATH"] = str(pl) if pl else "GE-Proton"
            env["GAMEID"] = self.cfg.get("gameid", "0")
            env["STORE"] = "none"
            env["UMU_LOG"] = "0"
            env["PROTON_USE_XALIA"] = "0"   # ayudante de accesibilidad para mandos de Proton: falla sin pantalla y ensucia el registro
        env.update(self.cfg.get("env", {}))
        env.update(extra or {})
        return env

    def comando(self, args):
        return (["umu-run"] if self.motor == "proton" else ["wine"]) + list(args)

    def preparar(self, progreso=None):
        """Crea el disco C: de la botella (solo la primera vez)."""
        if self.existe():
            return True
        self.pfx.mkdir(parents=True, exist_ok=True)
        if self.motor == "proton":
            if progreso:
                progreso("Preparando un espacio para este juego…", "Solo la primera vez: tarda unos segundos.", None)
            r = subprocess.run(self.comando(["wineboot", "-u"]), env=self.entorno(), stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            self._separar_escritorio()
            return r.returncode == 0 and self.existe()
        # Wine: copia de la plantilla (en Btrfs es instantánea y casi no ocupa espacio)
        if not plantilla_wine(progreso):
            return False
        shutil.rmtree(self.pfx, ignore_errors=True)
        if copia_liviana():
            r = subprocess.run(["cp", "-a", "--reflink=auto", str(PLANTILLA), str(self.pfx)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            ok = r.returncode == 0
        else:
            # sin copia liviana (sesión en vivo: todo va a la memoria) copiarla ocuparía otros ~400 MB:
            # esta botella se queda con la plantilla, y la próxima la vuelve a hacer
            PLANTILLA.rename(self.pfx)
            ok = True
        (self.pfx / ".beer-plantilla").unlink(missing_ok=True)
        return ok and self.existe()

    def _separar_escritorio(self):
        """Wine une el Escritorio de Windows con el tuyo: así los instaladores dejarían accesos .lnk en tu escritorio.
        Beer lo separa y crea él mismo accesos de Quantum (.desktop) solo si el instalador puso uno."""
        for u in (self.pfx / "drive_c" / "users").glob("*"):
            d = u / "Desktop"
            if d.is_symlink():
                d.unlink()
                d.mkdir(exist_ok=True)

    def unix(self, ruta_win):
        """C:\\Program Files\\App\\app.exe → ruta real dentro de la botella (sin importar mayúsculas)."""
        ruta_win = ruta_win.strip().strip('"')
        m = re.match(r"^([A-Za-z]):[\\/]*(.*)$", ruta_win)
        if not m:
            return None
        base = self.pfx / "dosdevices" / (m.group(1).lower() + ":")
        try:
            base = base.resolve()
        except OSError:
            return None
        actual = base
        for parte in [p for p in re.split(r"[\\/]+", m.group(2)) if p]:
            hijo = actual / parte
            if not hijo.exists():
                try:
                    hijo = next((c for c in actual.iterdir() if c.name.lower() == parte.lower()), hijo)
                except OSError:
                    pass
            actual = hijo
        return actual

    def eliminar(self):
        for a in self.cfg.get("atajos", []):
            for k in ("desktop", "escritorio", "icono"):
                if a.get(k):
                    Path(a[k]).unlink(missing_ok=True)
        idx = _carga(ARCHIVOS, {})
        _guarda(ARCHIVOS, {k: v for k, v in idx.items() if v.get("botella") != self.nombre})
        subprocess.run(["wineserver", "-k"], env=self.entorno(), stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        shutil.rmtree(self.dir, ignore_errors=True)
        _actualizar_menu()


PLANTILLA = BEER / "plantilla-wine"


def version_wine():
    try:
        return subprocess.run(["wine", "--version"], capture_output=True, text=True, timeout=10).stdout.strip()
    except (OSError, subprocess.TimeoutExpired):
        return ""


_liviana = {}


def copia_liviana():
    """¿El disco copia sin duplicar (reflink de Btrfs/XFS)? En la sesión en vivo (overlay en memoria) no."""
    if "ok" not in _liviana:
        BEER.mkdir(parents=True, exist_ok=True)
        a, b = BEER / ".prueba-reflink", BEER / ".prueba-reflink-2"
        try:
            a.write_bytes(b"beer")
            r = subprocess.run(["cp", "--reflink=always", str(a), str(b)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            _liviana["ok"] = r.returncode == 0
        finally:
            a.unlink(missing_ok=True)
            b.unlink(missing_ok=True)
    return _liviana["ok"]


def botella_compartida(nombre, excepto=None):
    """¿Otro archivo abre sus programas con esta botella?"""
    ex = str(Path(excepto).resolve()) if excepto else None
    return any(v.get("botella") == nombre and k != ex for k, v in _carga(ARCHIVOS, {}).items())


def plantilla_wine(progreso=None):
    """Un disco C: de Wine recién hecho, del que salen todas las botellas. Se rehace si Wine se actualiza."""
    marca = PLANTILLA / ".beer-plantilla"
    v = version_wine()
    if (PLANTILLA / "system.reg").exists() and marca.exists() and marca.read_text().strip() == v:
        return True
    if progreso:
        progreso("Preparando Beer…", "Solo la primera vez (y cuando Wine se actualiza): tarda unos segundos.", None)
    tmp = BEER / ".plantilla-nueva"
    shutil.rmtree(tmp, ignore_errors=True)
    tmp.mkdir(parents=True)
    # sin pantalla: así Wine no muestra su aviso «La configuración de Wine está siendo actualizada»
    env = dict(os.environ, WINEPREFIX=str(tmp), WINEDEBUG="-all", DISPLAY="", WAYLAND_DISPLAY="", WINEDLLOVERRIDES="winemenubuilder.exe=d")
    if not Path("/usr/share/wine/mono").exists():       # sin wine-mono instalado, Wine preguntaría si descargarlo
        env["WINEDLLOVERRIDES"] += ";mscoree,mshtml="
    ESTADO.mkdir(parents=True, exist_ok=True)
    with open(ESTADO / "plantilla.log", "w") as log:
        r = subprocess.run(["wineboot", "-i"], env=dict(env, WINEDEBUG="err+all"), stdout=log, stderr=subprocess.STDOUT)
        subprocess.run(["wineserver", "-w"], env=env)
    if r.returncode != 0 or not (tmp / "system.reg").exists():
        shutil.rmtree(tmp, ignore_errors=True)
        return False
    for u in (tmp / "drive_c" / "users").glob("*"):     # Escritorio de Windows separado del tuyo (ver _separar_escritorio)
        d = u / "Desktop"
        if d.is_symlink():
            d.unlink()
            d.mkdir(exist_ok=True)
    (tmp / ".beer-plantilla").write_text(v)
    shutil.rmtree(PLANTILLA, ignore_errors=True)
    tmp.rename(PLANTILLA)
    return True


def botella_para(info, receta, motor_forzado=None):
    """Elige (o crea) la botella y el motor para este programa."""
    juego = info.get("juego") or receta.get("juego")
    motor = motor_forzado or receta.get("motor") or ("proton" if juego else "wine")
    if motor == "proton" and not hay_umu():
        motor = "wine"
    if motor == "proton" and not proton_local() and not hay_internet():
        motor = "wine"          # sin internet todavía no hay Proton: Wine lo intenta igual
    previa = None
    if info["tipo"] == "instalador" and not motor_forzado:
        # reinstalar o actualizar (npp.8.9.9 → npp.8.9.10): va a la botella donde ya está ese programa
        previa = next((x for x in Botella.todas() if x.cfg.get("tipo") == "instalador" and x.existe()
                       and x.cfg.get("titulo") == info["nombre"]), None)
    if previa:
        b = previa
    elif info["tipo"] == "instalador" or juego or receta.get("botella_propia") or motor == "proton":
        b = Botella.nueva(info["nombre"], motor, info["nombre"], "juego" if juego else info["tipo"])
    else:
        b = Botella("general")
        if not b.cfg:
            b.dir.mkdir(parents=True, exist_ok=True)
            b.cfg = {"titulo": "Programas sueltos", "motor": "wine", "tipo": "general", "deps": [], "atajos": []}
            b.guardar()
    for k in ("env", "dll", "gameid"):
        if receta.get(k) and not b.cfg.get(k):
            b.cfg[k] = receta[k]
    b.guardar()
    return b


# ======================= instalar lo que falta =======================
def instalar_deps(botella, verbos, progreso=None):
    """winetricks con cada receta que falte. Devuelve (instaladas, fallidas)."""
    hechas, fallas = [], []
    for v in verbos:
        if v in botella.cfg.get("deps", []):
            continue
        if progreso:
            progreso(f"Instalando {NOMBRE_DEP.get(v, v)}…", "Lo que este programa necesita de Windows. Solo esta vez.", None)
        if botella.motor == "proton":
            cmd = ["umu-run", "winetricks", "-q", v]
        else:
            cmd = ["winetricks", "-q", "--unattended", v]
        r = subprocess.run(cmd, env=botella.entorno({"WINE": "wine"}), stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        if botella.motor != "proton":
            subprocess.run(["wineserver", "-w"], env=botella.entorno())
        if r.returncode == 0:
            botella.cfg.setdefault("deps", []).append(v)
            hechas.append(v)
        else:
            fallas.append(v)
    botella.guardar()
    return hechas, fallas


# ======================= accesos .lnk de Windows =======================
def leer_lnk(ruta):
    """Lee un acceso directo de Windows: {destino, argumentos, carpeta, icono}. Solo lo necesario del formato."""
    d = Path(ruta).read_bytes()
    if len(d) < 0x4C or d[:4] != b"\x4c\x00\x00\x00":
        return None
    flags = struct.unpack_from("<I", d, 0x14)[0]
    o = 0x4C
    if flags & 0x01:                                   # lista de IDs del destino (se salta)
        o += 2 + struct.unpack_from("<H", d, o)[0]
    destino = ""
    if flags & 0x02:                                   # LinkInfo: ruta local
        tam, cab, lflags = struct.unpack_from("<III", d, o)
        base_off, sufijo_off = struct.unpack_from("<I", d, o + 16)[0], struct.unpack_from("<I", d, o + 24)[0]
        def cz(off):
            fin = d.index(b"\0", o + off)
            return d[o + off:fin].decode("mbcs" if os.name == "nt" else "latin-1", errors="ignore")
        if cab >= 0x24:
            bu = struct.unpack_from("<I", d, o + 28)[0]
            if bu:
                fin = o + bu
                while d[fin:fin + 2] != b"\0\0":
                    fin += 2
                destino = d[o + bu:fin].decode("utf-16-le", errors="ignore")
        if not destino and lflags & 1 and base_off:
            destino = cz(base_off) + (cz(sufijo_off) if sufijo_off else "")
        o += tam
    uni = bool(flags & 0x80)
    textos = {}
    for bit, nombre in ((0x04, "nombre"), (0x08, "relativa"), (0x10, "carpeta"), (0x20, "argumentos"), (0x40, "icono")):
        if flags & bit and o + 2 <= len(d):
            n = struct.unpack_from("<H", d, o)[0]
            o += 2
            largo = n * 2 if uni else n
            textos[nombre] = d[o:o + largo].decode("utf-16-le" if uni else "latin-1", errors="ignore")
            o += largo
    textos = {k: v.replace("\0", "").strip() for k, v in textos.items()}
    destino = destino.replace("\0", "").strip()
    return {"destino": destino, "relativa": textos.get("relativa", ""), "carpeta": textos.get("carpeta", ""),
            "argumentos": textos.get("argumentos", ""), "icono": textos.get("icono", ""), "nombre": textos.get("nombre", "")}


def _carpetas_lnk(botella):
    c = botella.pfx / "drive_c"
    yield c / "ProgramData" / "Microsoft" / "Windows" / "Start Menu", False
    for u in (c / "users").glob("*"):
        yield u / "AppData" / "Roaming" / "Microsoft" / "Windows" / "Start Menu", False
        yield u / "Desktop", True


def foto_lnk(botella):
    """Todos los accesos .lnk de la botella: {ruta: (mtime, es_escritorio)}."""
    out = {}
    for carpeta, esc in _carpetas_lnk(botella):
        for p in carpeta.rglob("*.lnk") if carpeta.exists() else []:
            try:
                out[str(p)] = (p.stat().st_mtime, esc)
            except OSError:
                pass
    return out


NO_ES_PROGRAMA = re.compile(r"(?i)(unins\d*|uninstall|desinstal|remove|readme|leeme|help|ayuda|manual|website|web site|license|licencia|changelog|update)")


def integrar(botella, antes, info_instalador=None, progreso=None):
    """Tras un instalador: crea en el menú Inicio (y en el escritorio, si el instalador puso uno) un acceso por cada
    programa nuevo, con su ícono real. Devuelve la lista de atajos creados."""
    despues = foto_lnk(botella)
    nuevos = [(p, esc) for p, (mt, esc) in despues.items() if p not in antes or antes[p][0] != mt]
    vistos, atajos = {}, []
    for p, esc in sorted(nuevos, key=lambda x: x[1]):          # primero los del menú, después los del escritorio
        try:
            l = leer_lnk(p)
        except Exception:
            l = None
        if not l:
            continue
        nombre = Path(p).stem
        if NO_ES_PROGRAMA.search(nombre):
            continue
        destino = botella.unix(l["destino"]) if l["destino"] else None
        if (not destino or not destino.exists()) and l["relativa"]:
            destino = (Path(p).parent / l["relativa"].replace("\\", "/")).resolve()
        if not destino or not destino.exists() or destino.suffix.lower() not in (".exe", ".bat", ".msc", ".lnk"):
            continue
        if NO_ES_PROGRAMA.search(destino.stem):
            continue
        clave = str(destino).lower() + "|" + l["argumentos"].strip()
        if clave in vistos:
            if esc:
                vistos[clave]["escritorio_pedido"] = True
            continue
        l = {k: (v or "").strip() for k, v in l.items()}
        a = {"nombre": nombre, "exe": str(destino), "args": l["argumentos"], "carpeta": str(botella.unix(l["carpeta"]) or destino.parent) if l["carpeta"] else str(destino.parent),
             "escritorio_pedido": esc}
        vistos[clave] = a
        atajos.append(a)
    if not atajos:                                     # el instalador no dejó accesos: buscar el .exe principal
        a = exe_principal(botella, info_instalador)
        if a:
            atajos.append(a)
    for i, a in enumerate(atajos):
        crear_desktop(botella, a, i)
    nuevos_ = {(a["exe"].lower(), a.get("args", "")) for a in atajos}     # al reinstalar, los accesos se reemplazan
    botella.cfg["atajos"] = [a for a in botella.cfg.get("atajos", []) if (a.get("exe", "").lower(), a.get("args", "")) not in nuevos_] + atajos
    botella.guardar()
    _actualizar_menu()
    return atajos


def exe_principal(botella, info):
    pf = [botella.pfx / "drive_c" / "Program Files", botella.pfx / "drive_c" / "Program Files (x86)"]
    nombre = slug((info or {}).get("nombre", ""))
    mejor, puntos = None, -1
    for raiz in pf:
        for e in raiz.rglob("*.exe") if raiz.exists() else []:
            if NO_ES_PROGRAMA.search(e.stem) or "common files" in str(e).lower() or "windows nt" in str(e).lower() or "internet explorer" in str(e).lower():
                continue
            pts = e.stat().st_size / 1e6 + (50 if nombre and slug(e.stem) in nombre or nombre in slug(e.stem) else 0)
            if pts > puntos:
                mejor, puntos = e, pts
    if not mejor:
        return None
    return {"nombre": (info or {}).get("nombre") or mejor.stem, "exe": str(mejor), "args": "", "carpeta": str(mejor.parent), "escritorio_pedido": False}


def icono_de(exe, salida):
    """Ícono real del programa (lo saca quantum-exe-thumbnailer, de Archivos)."""
    try:
        r = subprocess.run(["quantum-exe-thumbnailer", "-s", "256", str(exe), str(salida)], capture_output=True, timeout=20)
        return r.returncode == 0 and Path(salida).exists()
    except (OSError, subprocess.TimeoutExpired):
        return False


def _q(s):
    """Comillas para Exec= de un .desktop."""
    return '"' + str(s).replace("\\", "\\\\").replace('"', '\\"').replace("`", "\\`").replace("$", "\\$") + '"'


def escritorio_xdg():
    try:
        r = subprocess.run(["xdg-user-dir", "DESKTOP"], capture_output=True, text=True, timeout=3)
        p = Path(r.stdout.strip())
        if r.returncode == 0 and p != HOME and p.is_dir():
            return p
    except (OSError, subprocess.TimeoutExpired):
        pass
    for n in ("Escritorio", "Desktop"):
        if (HOME / n).is_dir():
            return HOME / n
    return None


def crear_desktop(botella, a, i=0):
    ICONOS.mkdir(parents=True, exist_ok=True)
    APPS.mkdir(parents=True, exist_ok=True)
    base = f"beer-{botella.nombre}-{slug(a['nombre'])}"
    ico = ICONOS / f"{base}.png"
    icono = str(ico) if icono_de(a["exe"], ico) else "beer"
    juego = botella.cfg.get("tipo") == "juego"
    exec_ = f"beer --botella {botella.nombre} --abrir {_q(a['exe'])}" + (f" -- {a['args']}" if a.get("args") else "")
    txt = "\n".join(["[Desktop Entry]", "Type=Application", f"Name={a['nombre']}", f"Comment=Programa de Windows (con Beer)",
                     f"Exec={exec_}", f"Path={a['carpeta']}", f"Icon={icono}", "Terminal=false",
                     f"Categories={'Game;' if juego else 'Utility;'}", f"StartupWMClass={Path(a['exe']).name.lower()}",
                     f"X-Beer-Botella={botella.nombre}", ""])
    d = APPS / f"{base}.desktop"
    d.write_text(txt)
    a["desktop"], a["icono"] = str(d), (str(ico) if icono != "beer" else "")
    if a.get("escritorio_pedido"):
        esc = escritorio_xdg()
        if esc:
            e = esc / f"{a['nombre']}.desktop"
            e.write_text(txt)
            e.chmod(0o755)
            a["escritorio"] = str(e)
    return d


def _actualizar_menu():
    if shutil.which("update-desktop-database"):
        subprocess.run(["update-desktop-database", "-q", str(APPS)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


# ======================= errores: qué pasó, en español, y cómo arreglarlo =======================
ANTITRAMPAS = re.compile(r"(?i)(EasyAntiCheat_EOS|EasyAntiCheat\.sys|BEService|BattlEye|vgk\.sys|vgc\.exe|Vanguard|nProtect|GameGuard|XIGNCODE|mhyprot|Hyperion|ACE-BASE|faceit)")


def _sin_ayudantes(log):
    """Quita del registro los errores de los ayudantes de Proton (Xalia está hecho en .NET: su error no es del juego)."""
    fuera, salto = [], False
    for linea in log.splitlines():
        if "Xalia" in linea:
            salto = True
            continue
        if salto and (linea[:1].isspace() or linea.startswith(("[ERROR] FATAL UNHANDLED EXCEPTION", "System."))):
            continue
        salto = False
        fuera.append(linea)
    return "\n".join(fuera)


def diagnosticar(log, codigo, segundos, botella):
    """Lee el registro de Wine y devuelve {titulo, texto, acciones:[{id, texto}]} o None si todo parece bien."""
    log = _sin_ayudantes(log)
    if ANTITRAMPAS.search(log):
        return {"titulo": "Usa un antitrampas que no funciona en Linux",
                "texto": "Este juego tiene una protección (antitrampas) que solo acepta Windows. Ningún programa lo puede arreglar desde Linux: depende de la empresa del juego.",
                "acciones": []}
    if re.search(r"(?i)(winevdm|16-bit|NE executable|is a 16-bit)", log):
        return {"titulo": "Es un programa de 16 bits",
                "texto": "Es un programa muy antiguo (de la época de Windows 3.1 o 95). Ni Windows 10 lo abre ya. Prueba buscar una versión más nueva.",
                "acciones": []}
    if re.search(r"(?i)(\.sys\b.*(failed|not found|could not)|CreateService.*(fail|error)|ntoskrnl\.exe)", log) and codigo != 0:
        return {"titulo": "Necesita un controlador de Windows",
                "texto": "Este programa instala un controlador (driver) de Windows, y esos no funcionan en Linux. Si es para tu tarjeta gráfica, en Quantum usa la app Drivers.",
                "acciones": [{"id": "drivers", "texto": "Abrir Drivers"}]}
    faltan = []
    for m in re.finditer(r"err:module:import_dll (?:Library|Loading library) (\S+?\.dll)\S* .*?not found", log, re.I):
        dll = m.group(1).lower()
        if dll not in faltan:
            faltan.append(dll)
    if faltan:
        verbos = [v for v in dict.fromkeys(dep_de_dll(d) for d in faltan) if v and v not in botella.cfg.get("deps", [])]
        if verbos:
            return {"titulo": "Le falta un componente de Windows",
                    "texto": f"Pide {', '.join(faltan[:3])}, que viene en {', '.join(NOMBRE_DEP.get(v, v) for v in verbos)}. Beer lo instala y lo vuelve a abrir.",
                    "acciones": [{"id": "deps:" + ",".join(verbos), "texto": "Instalar y reintentar"}]}
        return {"titulo": "Le falta un archivo de Windows",
                "texto": f"Pide {', '.join(faltan[:3])} y Beer no sabe todavía de dónde sacarlo. Puede que funcione con el otro motor.",
                "acciones": [{"id": "otro_motor", "texto": "Probar con el otro motor"}]}
    sin_vulkan = re.search(r"(?i)(vkCreateInstance failed|VK_ERROR_INCOMPATIBLE_DRIVER|No vulkan|DXVK: .*(failed|No adapters)|vkd3d.*(failed|No suitable))", log) \
        or (botella.motor == "proton" and re.search(r"(?i)(err:vulkan:init_physical_devices|Failed to enumerate physical devices)", log))
    if sin_vulkan and (codigo not in (0, None) or segundos < 20):
        return {"titulo": "Tu tarjeta gráfica no está lista para este juego",
                "texto": "El juego necesita Vulkan y tu tarjeta gráfica o su driver no lo tiene. Revisa la app Drivers. Si tu PC es muy antiguo, puede que no lo soporte.",
                "acciones": [{"id": "drivers", "texto": "Abrir Drivers"}, {"id": "otro_motor", "texto": "Probar con el otro motor"}]}
    if re.search(r"(?i)(mscoree|\.NET Framework|CLR error|Mono: |System\.\w+Exception|wine-mono)", log) and codigo != 0 and "dotnet48" not in botella.cfg.get("deps", []):
        return {"titulo": "Necesita .NET Framework",
                "texto": "Está hecho con .NET de Microsoft. Beer puede instalar el oficial (.NET Framework 4.8). Tarda unos minutos y necesita internet.",
                "acciones": [{"id": "deps:dotnet48", "texto": "Instalar .NET y reintentar"}]}
    if codigo not in (0, None) and segundos < 20:
        return {"titulo": "Se cerró al empezar",
                "texto": "El programa se cerró apenas abrió. A veces funciona con el otro motor de Beer.",
                "acciones": [{"id": "otro_motor", "texto": "Probar con el otro motor"}]}
    return None


# ======================= abrir =======================
def registrar_archivo(ruta, botella):
    idx = _carga(ARCHIVOS, {})
    idx[str(Path(ruta).resolve())] = {"botella": botella.nombre, "visto": time.strftime("%Y-%m-%d %H:%M")}
    _guarda(ARCHIVOS, idx)


def botella_de_archivo(ruta):
    e = _carga(ARCHIVOS, {}).get(str(Path(ruta).resolve()))
    if e and (BOTELLAS / e["botella"] / "beer.json").exists():
        return Botella(e["botella"])
    return None


def argumentos_para(ruta, extra=()):
    ruta = str(ruta)
    ext = Path(ruta).suffix.lower()
    if ext == ".msi":
        return ["msiexec", "/i", ruta]
    if ext in (".bat", ".cmd"):
        return ["cmd", "/c", ruta]
    if ext == ".lnk":
        return ["start", "/wait", ruta]
    return [ruta, *extra]


# procesos propios de Wine (quedan unos segundos al final) y los que delatan que la instalación sigue
PROCESOS_WINE = {"services.exe", "winedevice.exe", "plugplay.exe", "explorer.exe", "rpcss.exe", "svchost.exe", "conhost.exe",
                 "start.exe", "tabtip.exe", "wineboot.exe", "rundll32.exe", "winemenubuilder.exe", "mscorsvw.exe", "ngen.exe",
                 "wineserver", "wine", "wine64", "wine-preloader", "wine64-preloader", "cmd.exe"}
INSTALANDO = re.compile(r"(?i)(msiexec|setup|instal|unins|redist|dotnet|dxsetup|\.tmp$|^is-|^au_\.exe$|^_iu14d2n\.tmp$)")


def _procesos_de(botella):
    """Nombres de los programas de Windows que corren en esta botella (leyendo /proc)."""
    marca = f"WINEPREFIX={botella.pfx}".encode()
    nombres = []
    for d in Path("/proc").iterdir():
        if not d.name.isdigit():
            continue
        try:
            if marca not in (d / "environ").read_bytes().split(b"\0"):
                continue
            arg0 = (d / "cmdline").read_bytes().split(b"\0")[0].decode(errors="ignore")
        except OSError:
            continue
        nombres.append(re.split(r"[\\/]", arg0)[-1].lower())
    return nombres


def esperar_instalacion(botella):
    """Espera a que termine la instalación, no a que se cierre todo: muchos instaladores abren el programa al final
    («Ejecutar Notepad++») y Beer no debe quedarse esperando a que la persona lo cierre para dejarlo en el menú."""
    quieto = 0
    while True:
        otros = [n for n in _procesos_de(botella) if n and n not in PROCESOS_WINE]
        if not otros:
            break
        if any(INSTALANDO.search(n) for n in otros):
            quieto = 0
        else:
            quieto += 1
            if quieto >= 3:      # solo queda lo que el instalador abrió: la instalación ya terminó
                break
        time.sleep(1)
    time.sleep(1)                # que Wine termine de escribir el registro y los accesos


def ejecutar(botella, ruta, extra=(), esperar_todo=False):
    """Abre el programa y espera a que termine. Devuelve (código, segundos, registro)."""
    ESTADO.mkdir(parents=True, exist_ok=True)
    log = ESTADO / f"{botella.nombre}.log"
    t0 = time.time()
    with open(log, "wb") as f:
        p = subprocess.Popen(botella.comando(argumentos_para(ruta, extra)), env=botella.entorno(), cwd=str(Path(ruta).parent),
                             stdout=f, stderr=subprocess.STDOUT)
        codigo = p.wait()
        if esperar_todo and botella.motor == "wine":
            esperar_instalacion(botella)
    try:
        texto = log.read_bytes()[-400_000:].decode(errors="ignore")
    except OSError:
        texto = ""
    return codigo, time.time() - t0, texto


def notificar(titulo, cuerpo="", icono="beer"):
    if shutil.which("notify-send"):
        subprocess.Popen(["notify-send", "-a", "Beer", "-i", icono, titulo, cuerpo], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def huella(ruta):
    h = hashlib.sha1()
    with open(ruta, "rb") as f:
        h.update(f.read(1024 * 1024))
    return h.hexdigest()[:12]
