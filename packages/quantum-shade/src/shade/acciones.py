"""Las acciones de Shade en Quantum, de verdad (en la app de prueba se simulaban).

Cada acción devuelve (resultado, deshacer): `resultado` va de vuelta al modelo y `deshacer` es una función
que revierte el cambio (o None). Nada pide sudo: lo que necesita permisos lo hace la app que corresponde
(Quantum Store, Actualizar), donde la persona confirma.
"""
import json
import os
import re
import subprocess
from pathlib import Path

CONFIG = Path(os.environ.get("XDG_CONFIG_HOME") or Path.home() / ".config")
AJUSTES = CONFIG / "quantum" / "settings.json"


def _corre(cmd, t=8):
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=t)
        return r.returncode == 0, (r.stdout or r.stderr).strip()
    except (OSError, subprocess.TimeoutExpired) as e:
        return False, str(e)


def _suelta(cmd):
    """Lanza un programa sin esperar (queda vivo aunque Shade se cierre)."""
    try:
        subprocess.Popen(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)
        return True
    except OSError:
        return False


def _ipc(objetivo, funcion, *args):
    return _corre(["qs", "-c", "quantum", "ipc", "call", objetivo, funcion, *[str(a) for a in args]])


# ---------------------------------------------------------------- ajustes
def leer_ajuste(clave):
    try:
        nodo = json.loads(AJUSTES.read_text())
    except (OSError, ValueError):
        return None
    for parte in clave.split("."):
        if not isinstance(nodo, dict) or parte not in nodo:
            return None
        nodo = nodo[parte]
    return nodo


def cambiar_ajuste(clave, valor):
    antes = leer_ajuste(clave)
    ok, salida = _ipc("settings", "set", clave, json.dumps(valor))
    if not ok:
        return {"ok": False, "motivo": "No pude cambiar el ajuste: " + salida[:200]}, None
    deshacer = (lambda: _ipc("settings", "set", clave, json.dumps(antes))) if antes is not None else None
    return {"ok": True, "antes": antes, "ahora": valor}, deshacer


# ---------------------------------------------------------------- abrir
CARPETAS = {"descargas": "DOWNLOAD", "documentos": "DOCUMENTS", "imágenes": "PICTURES", "imagenes": "PICTURES",
            "fotos": "PICTURES", "música": "MUSIC", "musica": "MUSIC", "videos": "VIDEOS", "vídeos": "VIDEOS",
            "escritorio": "DESKTOP"}
CENTRO = {"pantalla": "--displays", "pantallas": "--displays"}
PAGINAS = {"inicio", "novedades", "apps", "windows", "ajustes", "sistema", "quantum", "comunidad", "apoyanos"}


def _escritorios():
    dirs = [Path.home() / ".local/share/applications", Path("/usr/share/applications"),
            Path("/var/lib/flatpak/exports/share/applications"), Path.home() / ".local/share/flatpak/exports/share/applications"]
    for d in dirs:
        if d.is_dir():
            yield from d.glob("*.desktop")


def _buscar_app(nombre):
    n = nombre.lower().strip()
    mejor = None
    for f in _escritorios():
        try:
            texto = f.read_text(errors="ignore")
        except OSError:
            continue
        if re.search(r"^NoDisplay=true", texto, re.M):
            continue
        m = re.search(r"^Name(?:\[es\])?=(.+)$", texto, re.M)
        nom = (m.group(1) if m else f.stem).lower()
        if nom == n or f.stem.lower() == n:
            return f.stem
        if mejor is None and (n in nom or n in f.stem.lower()):
            mejor = f.stem
    return mejor


def abrir(que):
    q = str(que).strip()
    ql = q.lower()
    if ql.startswith("ajustes:"):
        pag = ql.split(":", 1)[1]
        if pag in CENTRO:
            return {"ok": _suelta(["quantum-center", CENTRO[pag]])}, None
        if pag in ("wifi", "red", "internet"):
            return {"ok": _ipc("shell", "wifi")[0]}, None
        return {"ok": _suelta(["quantum-center", "--page", pag if pag in PAGINAS else "ajustes"])}, None
    if ql in ("personalizar", "personalización", "personalizacion"):
        return {"ok": _ipc("shell", "personalize")[0]}, None
    if ql in ("fondos", "fondos de pantalla"):
        return {"ok": _ipc("shell", "wallpapers")[0]}, None
    if ql in CARPETAS:
        ok, ruta = _corre(["xdg-user-dir", CARPETAS[ql]])
        return {"ok": ok and _suelta(["xdg-open", ruta])}, None
    if q.startswith(("/", "~")):
        ruta = os.path.expanduser(q)
        if os.path.exists(ruta):
            return {"ok": _suelta(["xdg-open", ruta])}, None
    if re.match(r"^https?://", q):
        return {"ok": _suelta(["xdg-open", q])}, None
    app = _buscar_app(q)
    if app:
        return {"ok": _suelta(["gtk-launch", app]), "app": app}, None
    return {"ok": False, "motivo": f"No encontré «{q}» en este PC. Se puede buscar en Quantum Store."}, None


# ---------------------------------------------------------------- apps
def instalar(app):
    # la instalación de verdad la hace Quantum Store (pide la contraseña y muestra el progreso)
    return {"ok": _suelta(["quantum-store", "--search", str(app)]), "nota": "Se abrió Quantum Store con la búsqueda; la persona termina allí."}, None


def desinstalar(app):
    return {"ok": _suelta(["quantum-store", "--search", str(app)]), "nota": "Se abrió Quantum Store; la persona desinstala allí."}, None


# ---------------------------------------------------------------- sonido y pantalla
def _volumen_actual():
    ok, s = _corre(["wpctl", "get-volume", "@DEFAULT_AUDIO_SINK@"])
    m = re.search(r"([\d.]+)", s) if ok else None
    return (round(float(m.group(1)) * 100), "MUTED" in s) if m else (None, False)


def volumen(a):
    antes, mudo = _volumen_actual()
    if a.get("silencio") is not None and "nivel" not in a and "cambio" not in a:
        ok, _ = _corre(["wpctl", "set-mute", "@DEFAULT_AUDIO_SINK@", "1" if a.get("silencio") else "0"])
        return {"ok": ok}, (lambda: _corre(["wpctl", "set-mute", "@DEFAULT_AUDIO_SINK@", "1" if mudo else "0"]))
    if "nivel" in a:
        arg = f"{max(0, min(100, int(float(a['nivel']))))}%"
    else:
        c = int(float(str(a.get("cambio", "+10")).replace("%", "")))
        arg = f"{abs(c)}%{'+' if c >= 0 else '-'}"
    _corre(["wpctl", "set-mute", "@DEFAULT_AUDIO_SINK@", "0"])
    ok, _ = _corre(["wpctl", "set-volume", "-l", "1.0", "@DEFAULT_AUDIO_SINK@", arg])
    deshacer = (lambda: _corre(["wpctl", "set-volume", "@DEFAULT_AUDIO_SINK@", f"{antes}%"])) if antes is not None else None
    return {"ok": ok, "antes": antes, "ahora": _volumen_actual()[0]}, deshacer


def brillo(a):
    ok, s = _corre(["brightnessctl", "-m"])
    antes = s.split(",")[3] if ok and s.count(",") >= 3 else None
    if "nivel" in a:
        arg = f"{max(1, min(100, int(float(a['nivel']))))}%"
    else:
        c = int(float(str(a.get("cambio", "+10")).replace("%", "")))
        arg = f"{'+' if c >= 0 else ''}{abs(c)}%" if c >= 0 else f"{abs(c)}%-"
    ok, s = _corre(["brightnessctl", "set", arg])
    if not ok:
        return {"ok": False, "motivo": "Este PC no deja cambiar el brillo desde aquí (pasa en monitores externos)."}, None
    return {"ok": True}, (lambda: _corre(["brightnessctl", "set", antes])) if antes else None


# ---------------------------------------------------------------- modos y sistema
def modo(a):
    n, on = str(a.get("nombre", "")).lower(), bool(a.get("activar", True))
    if n == "noche":
        return cambiar_ajuste("display.nightLight", on)
    if n == "juego":
        ok, s = _ipc("shell", "getGameMode")
        actual = s.strip() == "true" if ok else None
        if actual is None or actual != on:
            _ipc("shell", "gameMode")
        return {"ok": True}, (lambda: _ipc("shell", "gameMode"))
    return {"ok": False, "motivo": f"Quantum no tiene un modo «{n}». Existen: juego y noche (Luz nocturna)."}, None


SISTEMA = {
    "apagar": ["systemctl", "poweroff"], "reiniciar": ["systemctl", "reboot"], "suspender": ["systemctl", "suspend"],
    "captura": ["quantum-screenshot", "screen"], "captura_region": ["quantum-screenshot", "region"],
}


def sistema(a):
    acc = str(a.get("accion", ""))
    if acc in SISTEMA:
        return {"ok": _suelta(SISTEMA[acc])}, None
    if acc == "bloquear":
        return {"ok": _ipc("shell", "lock")[0]}, None
    if acc == "cerrar_sesion":
        return {"ok": _ipc("shell", "logout")[0]}, None
    if acc == "actualizar":
        return {"ok": _suelta(["quantum-update"])}, None
    return {"ok": False, "motivo": f"No conozco la acción «{acc}»."}, None


# ---------------------------------------------------------------- terminal y reporte
PELIGRO = re.compile(r"(^|[;&|`\s])(sudo|su|doas|pkexec|rm\s+-[a-z]*r|mkfs|dd\s|shred|wipefs|fdisk|parted|chmod\s+-R|chown\s+-R|:\(\)\s*\{)|>\s*/dev/sd")


def ejecutar(comando):
    c = str(comando).strip()
    if not c:
        return {"ok": False, "motivo": "No había comando."}, None
    if PELIGRO.search(c):
        return {"ok": False, "motivo": "Ese comando puede borrar datos o necesita permisos de administrador; Shade no lo ejecuta."}, None
    try:
        r = subprocess.run(["bash", "-lc", c], capture_output=True, text=True, timeout=60, cwd=str(Path.home()))
        salida = (r.stdout + ("\n" + r.stderr if r.stderr else "")).strip()
        return {"ok": r.returncode == 0, "codigo": r.returncode, "salida": salida[-3500:]}, None
    except subprocess.TimeoutExpired:
        return {"ok": False, "motivo": "El comando tardó más de un minuto y lo detuve."}, None


def reportar(a):
    return {"ok": _suelta(["quantum-ayuda", "--problema"])}, None


def hacer(nombre, a):
    """Ejecuta una acción que la persona ya confirmó con «Hacerlo»."""
    try:
        if nombre == "cambiar_ajuste": return cambiar_ajuste(a.get("clave", ""), a.get("valor"))
        if nombre == "instalar": return instalar(a.get("app", ""))
        if nombre == "desinstalar": return desinstalar(a.get("app", ""))
        if nombre == "volumen": return volumen(a)
        if nombre == "brillo": return brillo(a)
        if nombre == "modo": return modo(a)
        if nombre == "sistema": return sistema(a)
        if nombre == "ejecutar": return ejecutar(a.get("comando", ""))
        if nombre == "reportar": return reportar(a)
        if nombre == "abrir": return abrir(a.get("que", ""))
    except Exception as e:                       # una acción rota nunca debe tumbar la app
        return {"ok": False, "motivo": f"Algo falló: {e}"}, None
    return {"ok": False, "motivo": f"No conozco la acción «{nombre}»."}, None

