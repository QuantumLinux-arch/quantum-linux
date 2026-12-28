"""Gestión de programas Windows con Wine para Quantum Linux.

- Un prefijo Wine por aplicación en ~/.local/share/quantum/exe/<id>/prefix.
- Instaladores .exe/.msi, paquetes .msix/.appx (extracción segura + manifiesto) y
  ejecutables portables.
- Lanzadores .desktop para que lo instalado aparezca en el menú de aplicaciones.
- Entorno con locale del sistema (o es_CL.UTF-8 si falta) para que Wine traduzca
  la interfaz de Windows cuando el programa trae recursos en español.
"""
from __future__ import annotations

import json
import os
import re
import shutil
import stat
import subprocess
import time
import unicodedata
import xml.etree.ElementTree as ET
import zipfile
from functools import lru_cache
from pathlib import Path

DATA = Path(os.environ.get("XDG_DATA_HOME", Path.home() / ".local" / "share"))
APPS_ROOT = DATA / "quantum" / "exe"
APPS_DIR = DATA / "applications"
DEFAULT_LOCALE = "es_CL.UTF-8"
MAX_META_BYTES = 1024 * 1024
MAX_UNPACK = 4 * 1024 ** 3          # 4 GiB como límite de seguridad para MSIX/ZIP

INSTALLER_RE = re.compile(r"(setup|install|instalar|installer|instalador|update|actualiz)", re.I)
NOT_APP_RE = re.compile(
    r"(unins|uninstall|setup|install|installer|instalador|redist|vcredist|vc_redist|dxsetup|"
    r"directx|dotnet|crash|report|ue4prereq|prereq|update|patch|helper|config|launcherhelper|"
    r"easyanticheat|battleye|cefprocess|notification|server|wineboot|winemenubuilder)", re.I)
SYSTEM_DIRS = {
    "internet explorer", "common files", "windows nt", "windows mail",
    "windows media player", "windows photo viewer", "windows portable devices",
    "windows sidebar", "windows defender", "windowsapps", "reference assemblies",
}
SYSTEM_EXES = {"iexplore.exe", "winedbg.exe", "notepad.exe", "regedit.exe", "wineboot.exe",
               "winemenubuilder.exe", "msiexec.exe", "cmd.exe", "explorer.exe", "rundll32.exe"}


# ------------------------------------------------------------------ utilidades

def slug(text: str) -> str:
    raw = unicodedata.normalize("NFKD", str(text or "")).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]+", "-", raw.lower()).strip("-")[:48] or "programa"


def clean_text(text: str, fallback: str = "Programa de Windows") -> str:
    cleaned = re.sub(r"[\x00-\x1f\x7f]+", " ", str(text or "")).strip()
    return cleaned[:80] or fallback


GENERIC_NAMES = {"programa-de-windows", "setup", "instalador", "installer", "install", "instalar", "actualizador"}


def display_name(path: Path) -> str:
    stem = re.sub(r"(?i)([._ -]*(setup|installer|instalador|install|instalar|update))+$",
                  "", path.stem).strip(" ._-")
    if not stem:
        return "Programa de Windows"
    return clean_text(stem, "Programa de Windows")


def name_from_exe(exe: Path) -> str:
    stem = re.sub(r"(?i)([._ -]*(setup|installer|instalador|install|instalar))+$",
                  "", Path(exe).stem).strip(" ._-")
    return clean_text(stem, "Programa de Windows")


def is_generic_name(name: str) -> bool:
    return slug(name) in GENERIC_NAMES


def is_installer(path: Path) -> bool:
    return (path.suffix.lower() in (".msi", ".msix", ".appx")
            or bool(INSTALLER_RE.search(path.stem)))


def is_package(path: Path) -> bool:
    return path.suffix.lower() in (".msix", ".appx")


# ------------------------------------------------------------------ entorno Wine

def _norm_locale(name: str) -> str:
    return re.sub(r"[-_.]", "", name.strip().lower())


@lru_cache(maxsize=1)
def _available_locales() -> frozenset[str]:
    try:
        out = subprocess.run(["locale", "-a"], capture_output=True, text=True, timeout=10).stdout
    except (OSError, subprocess.SubprocessError):
        return frozenset()
    return frozenset(_norm_locale(line) for line in out.splitlines() if line.strip())


def locale_installed(name: str) -> bool:
    """¿El locale existe en el sistema (comparando es_CL.UTF-8 == es_CL.utf8)?"""
    available = _available_locales()
    if not available:
        return True          # sin locale(1) no se puede comprobar; se confía en el nombre
    return _norm_locale(name) in available


def locale_env(base: dict | None = None) -> dict:
    """Entorno con un locale utilizable: Wine toma de LC_ALL el idioma de Windows.

    Wine solo cambia el LCID si LC_ALL es un locale UTF-8 instalado (probado con
    Wine 11: LANG=es_CL.UTF-8 deja LCID 1033). Si el locale pedido no está
    instalado se usa C.UTF-8 para no romper rutas Unicode; sin LANG/LC_ALL se
    elige es_CL.UTF-8.
    """
    env = dict(os.environ if base is None else base)
    raw = (env.get("LC_ALL") or env.get("LC_MESSAGES") or env.get("LANG") or "").strip()
    chosen = raw or DEFAULT_LOCALE
    if not locale_installed(chosen):
        for fallback in ("C.UTF-8", "C.utf8", "C"):
            if locale_installed(fallback):
                chosen = fallback
                break
    if not env.get("LANG"):
        env["LANG"] = chosen
    env["LC_ALL"] = chosen
    return env


def wine_env(prefix: Path, base: dict | None = None) -> dict:
    env = locale_env(base)
    env["WINEPREFIX"] = str(prefix)
    env.setdefault("WINEDEBUG", "-all")
    return env


def kill_prefix(prefix: Path, base: dict | None = None, timeout: int = 15) -> None:
    """Cierra todos los procesos Wine de un prefijo (wineserver -k)."""
    try:
        subprocess.run(["wineserver", "-k"], env=wine_env(prefix, base),
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=timeout)
    except (OSError, subprocess.SubprocessError):
        pass


def looks_like_windows_exe(path: Path) -> bool:
    """Comprueba la cabecera MZ y la firma PE/NE/LE (no abre binarios basura con Wine)."""
    try:
        with open(path, "rb") as fh:
            head = fh.read(64)
            if len(head) < 64 or head[:2] != b"MZ":
                return False
            offset = int.from_bytes(head[0x3C:0x40], "little")
            if offset < 64 or offset + 4 > path.stat().st_size:
                return False
            fh.seek(offset)
            signature = fh.read(4)
            return signature in (b"PE\0\0", b"NE\0\0", b"LE\0\0")
    except OSError:
        return False


# ------------------------------------------------------------------ carpetas/meta

_APP_ID_RE = re.compile(r"^[a-z0-9][a-z0-9-]{0,63}$")


def _safe_app_id(app_id: str) -> str:
    """Un id de app no puede contener separadores ni salir de APPS_ROOT."""
    if not isinstance(app_id, str) or not _APP_ID_RE.match(app_id):
        raise ValueError("identificador de app inválido")
    return app_id


def app_dir(app_id: str) -> Path:
    return APPS_ROOT / _safe_app_id(app_id)


def prefix_path(app_id: str) -> Path:
    return app_dir(app_id) / "prefix"


def meta_path(app_id: str) -> Path:
    return app_dir(app_id) / "meta.json"


def desktop_path(app_id: str) -> Path:
    return APPS_DIR / f"quantum-exe-{_safe_app_id(app_id)}.desktop"


def unique_slug(base: str) -> str:
    base = slug(base)
    cand, n = base, 2
    while app_dir(cand).exists():
        cand = f"{base}-{n}"
        n += 1
    return cand


def _read_meta_file(path: Path) -> dict | None:
    """Lee un meta.json con tope: un archivo gigante no debe frenar --list ni aperturas."""
    try:
        with open(path, "rb") as fh:
            raw = fh.read(MAX_META_BYTES + 1)
    except OSError:
        return None
    if len(raw) > MAX_META_BYTES:
        return None
    try:
        data = json.loads(raw.decode("utf-8"))
    except ValueError:
        return None
    return data if isinstance(data, dict) else None


def load_meta(app_id: str) -> dict | None:
    try:
        path = meta_path(app_id)
    except ValueError:
        return None
    return _read_meta_file(path)


def list_apps() -> list[tuple[str, dict]]:
    out = []
    if not APPS_ROOT.is_dir():
        return out
    for m in sorted(APPS_ROOT.glob("*/meta.json")):
        data = _read_meta_file(m)
        if data is not None:
            out.append((m.parent.name, data))
    return out


def find_app_by_source(source: Path) -> tuple[str, dict] | None:
    try:
        want = str(Path(source).expanduser().resolve())
    except OSError:
        return None
    for app_id, meta in list_apps():
        if str(meta.get("source", "")) == want:
            return app_id, meta
    return None


def save_app(app_id: str, name: str, kind: str, launch: Path, prefix: Path,
             source: Path | None = None, icon: str = "wine") -> dict:
    app_dir(app_id).mkdir(parents=True, exist_ok=True)
    meta = {
        "id": app_id,
        "name": clean_text(name),
        "kind": kind,                    # portable | installer | msix
        "launch": str(launch),
        "prefix": str(prefix),
        "source": str(Path(source).expanduser().resolve()) if source else "",
        "icon": icon,
        "updated": int(time.time()),
    }
    tmp = meta_path(app_id).with_suffix(".tmp")
    tmp.write_text(json.dumps(meta, ensure_ascii=False, indent=2))
    tmp.replace(meta_path(app_id))
    return meta


def write_desktop(app_id: str, name: str, icon: str = "wine") -> Path:
    """Crea el lanzador del menú. Exec usa --run-app para aplicar el entorno correcto."""
    _safe_app_id(app_id)
    APPS_DIR.mkdir(parents=True, exist_ok=True)
    label = clean_text(name).replace("\\", "\\\\")
    # El icono va en una línea propia: nada de saltos de línea ni espacios.
    icon_clean = re.sub(r"[^A-Za-z0-9_.\-]+", "-", clean_text(icon, "wine")).strip("-") or "wine"
    body = "\n".join([
        "[Desktop Entry]",
        "Type=Application",
        f"Name={label}",
        "Comment=Programa de Windows ejecutado con Wine (Quantum Linux)",
        f"Exec=quantum-exe --run-app {app_id}",
        f"Icon={icon_clean}",
        "Terminal=false",
        "Categories=Wine;",
        "StartupNotify=true",
        "",
    ])
    path = desktop_path(app_id)
    path.write_text(body, encoding="utf-8")
    return path


def remove_desktop(app_id: str) -> None:
    try:
        desktop_path(app_id).unlink()
    except OSError:
        pass


# ------------------------------------------------------------------ ejecutables

def _scan_exes(folder: Path, depth: int = 8) -> list[tuple[Path, Path, int]]:
    """Escaneo acotado: no baja más de `depth`, no sigue symlinks y topa el trabajo.

    Un instalador hostil no puede colgar la interfaz creando millones de carpetas:
    el recorrido se detiene a las 20000 entradas / 5000 resultados.
    """
    folder = Path(folder)
    if not folder.is_dir():
        return []
    out: list[tuple[Path, Path, int]] = []
    visited = 0
    stack: list[tuple[Path, tuple[str, ...]]] = [(folder, ())]
    while stack:
        cur, rel_parts = stack.pop()
        try:
            entries = list(os.scandir(cur))
        except OSError:
            continue
        for e in entries:
            visited += 1
            if visited > 20000:
                return out
            try:
                is_dir = e.is_dir(follow_symlinks=False)
                is_file = e.is_file(follow_symlinks=False)
            except OSError:
                continue
            rel = rel_parts + (e.name,)
            if is_dir:
                low_name = e.name.lower()
                if len(rel) < depth and low_name not in SYSTEM_DIRS and low_name != "windows":
                    stack.append((Path(e.path), rel))
                continue
            if not is_file or len(rel) > depth:
                continue
            if e.name.lower() in SYSTEM_EXES or not e.name.lower().endswith(".exe"):
                continue
            parents = {part.lower() for part in rel[:-1]}
            if parents & SYSTEM_DIRS or "windows" in parents:
                continue
            if NOT_APP_RE.search(Path(e.name).stem):
                continue
            low = "/".join(rel).lower()
            if any(x in low for x in ("_commonredist", "redist/", "directx/", "support/", "windows/")):
                continue
            try:
                st = e.stat(follow_symlinks=False)
            except OSError:
                continue
            if not stat.S_ISREG(st.st_mode):
                continue
            out.append((Path(e.path), Path(*rel), st.st_size))
            if len(out) >= 5000:
                return out
    return out


def find_executables(prefix: Path, name: str = "", limit: int = 200) -> list[Path]:
    """Candidatos a programa principal dentro de un prefijo, ordenados por probabilidad."""
    drive = Path(prefix) / "drive_c"
    roots = [
        (drive / "Program Files", 8),
        (drive / "Program Files (x86)", 8),
        (drive / "Games", 8),
        (drive / "users", 9),
        (drive, 2),
    ]
    found: dict[str, tuple[Path, int]] = {}
    for root, depth in roots:
        for p, rel, size in _scan_exes(root, depth):
            found.setdefault(str(p), (p, size))
    target = slug(name)
    scored = []
    for p, size in found.values():
        st = slug(p.stem)
        score = 4 if target and (st == target or (len(st) > 4 and (st in target or target in st))) else 0
        low = str(p).lower()
        if "program files" in low or "/games/" in low:
            score += 2
        if "64" in p.parent.name.lower() or "binaries" in low:
            score += 1
        scored.append((score, size, p))
    scored.sort(key=lambda x: (-x[0], -x[1], len(str(x[2]))))
    return [p for _, _, p in scored[:limit]]


def snapshot_executables(prefix: Path) -> set[str]:
    return {str(p) for p in find_executables(prefix, limit=1000)}


def new_executables(prefix: Path, before: set[str], name: str = "", limit: int = 8) -> list[Path]:
    return [p for p in find_executables(prefix, name, limit=200) if str(p) not in before][:limit]


def spawn_wine(exe: Path, prefix: Path, cwd: Path | None = None,
               base: dict | None = None) -> subprocess.Popen:
    """Lanza un .exe con Wine en su prefijo; no bloquea la interfaz."""
    exe = Path(exe)
    prefix = Path(prefix)
    prefix.mkdir(parents=True, exist_ok=True)
    return subprocess.Popen(
        ["wine", str(exe)],
        env=wine_env(prefix, base),
        cwd=str(cwd or exe.parent),
        start_new_session=True,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )


# ------------------------------------------------------------------ MSIX/APPX

def safe_extract_zip(archive: Path, dest: Path) -> None:
    """Extrae un ZIP/MSIX sin permitir rutas absolutas, .., symlinks ni tamaños abusivos."""
    dest = Path(dest)
    dest.mkdir(parents=True, exist_ok=True)
    root = dest.resolve()
    total = 0
    actual_total = 0
    count = 0
    with zipfile.ZipFile(archive) as zf:
        for info in zf.infolist():
            raw = info.filename.replace("\\", "/")
            if info.is_dir() or not raw:
                continue
            if raw.startswith("/") or re.match(r"^[A-Za-z]:", raw):
                raise ValueError("ruta absoluta dentro del paquete")
            parts = [part for part in raw.split("/") if part not in ("", ".")]
            if not parts or any(part == ".." for part in parts):
                raise ValueError("ruta fuera del paquete")
            if stat.S_ISLNK(info.external_attr >> 16):
                raise ValueError("enlace simbólico dentro del paquete")
            count += 1
            total += info.file_size
            if count > 200000 or total > MAX_UNPACK:
                raise ValueError("el paquete descomprimido es demasiado grande")
            target = (dest / Path(*parts)).resolve()
            try:
                target.relative_to(root)
            except ValueError:
                raise ValueError("ruta fuera del paquete")
            target.parent.mkdir(parents=True, exist_ok=True)
            try:
                with zf.open(info) as src, open(target, "wb") as out:
                    while chunk := src.read(1024 * 1024):
                        # Tope sobre bytes reales escritos, no solo el declarado.
                        if actual_total + len(chunk) > MAX_UNPACK:
                            raise ValueError("el paquete descomprimido es demasiado grande")
                        actual_total += len(chunk)
                        out.write(chunk)
            except ValueError:
                try:
                    target.unlink()
                except OSError:
                    pass
                raise
            except (OSError, zipfile.BadZipFile, RuntimeError) as exc:
                try:
                    target.unlink()
                except OSError:
                    pass
                raise ValueError("el paquete no es un MSIX/ZIP válido") from exc


def parse_appx_manifest(manifest: Path) -> dict:
    out = {"display": "", "executable": ""}
    try:
        # Un manifiesto legítimo es pequeño; acotar antes de tocar expat (entidades).
        p = Path(manifest)
        if p.stat().st_size > 2 * 1024 * 1024:
            return out
        raw = p.read_bytes()
        if len(raw) > 2 * 1024 * 1024:
            return out
        # Sin DOCTYPE/ENTITY (XXE y expansión de entidades); se revisa también UTF-16.
        probe = raw.decode("utf-16", errors="ignore") if raw[:2] in (b"\xff\xfe", b"\xfe\xff") else raw.decode("utf-8", errors="ignore")
        if re.search(r"<!\s*(DOCTYPE|ENTITY)\b", probe, re.I):
            return out
        root = ET.fromstring(raw)
    except (ET.ParseError, OSError, ValueError):
        return out
    identity = ""
    for el in root.iter():
        tag = el.tag.rsplit("}", 1)[-1]
        if tag == "Identity" and not identity:
            identity = el.attrib.get("Name", "")
        if tag == "DisplayName" and not out["display"]:
            text = (el.text or "").strip()
            if text and not text.lower().startswith("ms-resource:"):
                out["display"] = text
        if tag == "Application" and not out["executable"]:
            out["executable"] = el.attrib.get("Executable", "")
    if not out["display"] and identity:
        out["display"] = identity.split(".")[-1] if "." in identity else identity
    return out


def unpack_msix(archive: Path, app_id: str, fallback_name: str = "") -> dict:
    """Extrae un .msix/.appx en su carpeta y devuelve {display, exe, files}."""
    archive = Path(archive)
    app = app_dir(app_id)
    files = app / "files"
    if files.exists():
        shutil.rmtree(files)
    app.mkdir(parents=True, exist_ok=True)
    try:
        safe_extract_zip(archive, files)
    except (zipfile.BadZipFile, OSError) as exc:
        shutil.rmtree(files, ignore_errors=True)
        raise ValueError("el paquete no es un MSIX/ZIP válido") from exc
    except ValueError:
        shutil.rmtree(files, ignore_errors=True)
        raise
    manifest_file = next((p for p in files.rglob("*") if p.name.lower() == "appxmanifest.xml"), None)
    info = parse_appx_manifest(manifest_file) if manifest_file else {"display": "", "executable": ""}
    display = clean_text(info.get("display") or fallback_name or display_name(archive),
                         display_name(archive))
    exe: Path | None = None
    raw_exe = info.get("executable") or ""
    if raw_exe:
        rel = raw_exe.replace("\\", "/").lstrip("/")
        cand = (files / rel).resolve()
        try:
            cand.relative_to(files.resolve())
            if cand.is_file():
                exe = cand
        except ValueError:
            exe = None
    if exe is None:
        cands = find_executables(files, display, limit=4)
        if not cands:
            cands = [p for p, _rel, _size in _scan_exes(files, depth=8)]
        if cands:
            exe = sorted(cands, key=lambda p: (len(p.parts), -p.stat().st_size))[0]
    if exe is None:
        shutil.rmtree(files, ignore_errors=True)
        raise ValueError("no encontré un ejecutable dentro del paquete")
    return {"display": display, "exe": exe, "files": files}
