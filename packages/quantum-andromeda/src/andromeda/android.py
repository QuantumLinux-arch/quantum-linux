"""Andrómeda: todo lo que habla con Waydroid (Android) y F-Droid, sin Qt.

Waydroid corre Android 13 (LineageOS 20, sin Google) en un contenedor. Las apps
sueltas se instalan con `waydroid app install`; los lotes .xapk/.apkm/.apks usan
adb install-multiple y los OBB se copian a /sdcard/Android/obb/<paquete>/.

Para modo demostración (capturas sin Waydroid): ANDROMEDA_DEMO=1.
"""
from __future__ import annotations

import json
import os
import posixpath
import re
import shlex
import shutil
import subprocess
import threading
import time
import urllib.parse
import urllib.request
from pathlib import Path

from . import apk

HOME = Path.home()
CACHE = Path(os.environ.get("XDG_CACHE_HOME", HOME / ".cache")) / "quantum-andromeda"
ICONS = HOME / ".local/share/waydroid/data/icons"
DEMO = os.environ.get("ANDROMEDA_DEMO") == "1"
UA = "QuantumLinux-Andromeda/1.0"
SETUP = os.environ.get("ANDROMEDA_SETUP", "/usr/lib/quantum-andromeda/andromeda-setup")

META_FILE = CACHE / "meta.json"
ICON_FILE = CACHE / "icons.json"
FDROID_CACHE = CACHE / "fdroid.json"
ICON_DIR = CACHE / "icons"
BUNDLE_DIR = CACHE / "bundles"
ICON_OK_TTL = 30 * 24 * 3600       # un icono resuelto vale 30 días
ICON_FAIL_TTL = 6 * 3600           # un fallo se reintenta a las 6 horas
FDROID_TTL = 24 * 3600
MAX_JSON_BYTES = 4 * 1024 * 1024
MAX_CACHE_BYTES = 16 * 1024 * 1024
MAX_APK_DOWNLOAD = 2 * 1024 ** 3
_CACHE_LOCK = threading.RLock()


def _safe_int(value, default: int = 0) -> int:
    try:
        return int(value)
    except (TypeError, ValueError, OverflowError):
        return default


def _safe_float(value, default: float = 0.0) -> float:
    try:
        return float(value)
    except (TypeError, ValueError, OverflowError):
        return default

# apps que trae Android: van aparte, en «Del sistema»
SYSTEM_PREFIXES = ("com.android.", "org.lineageos.", "com.google.android.", "org.chromium.", "com.waydroid.", "android")

def _(s):
    """Marca para traducir (la traducción se hace en la app)."""
    return s


# Para empezar: apps y juegos libres de F-Droid que funcionan bien en el PC (resumen en español; se traduce en la app)
FEATURED = {
    "games": [
        ("io.anuke.mindustry", "Mindustry", _("Fábricas, defensa de torres y estrategia.")),
        ("com.shatteredpixel.shatteredpixeldungeon", "Shattered Pixel Dungeon", _("Mazmorras retro: cada partida es distinta.")),
        ("com.unciv.app", "Unciv", _("Construye una civilización, turno a turno.")),
        ("org.supertuxkart.stk", "SuperTuxKart", _("Carreras de karts con amigos.")),
        ("dev.lucanlm.antimine", "Antimine", _("El buscaminas de siempre, bonito.")),
        ("name.boyle.chris.sgtpuzzles", "Puzzles", _("Cuarenta juegos de lógica para pensar.")),
    ],
    "apps": [
        ("org.videolan.vlc", "VLC", _("Reproduce cualquier video o música.")),
        ("org.telegram.messenger", "Telegram FOSS", _("Mensajes con tus amigos.")),
        ("app.organicmaps", "Organic Maps", _("Mapas sin internet para viajar.")),
        ("de.danoeh.antennapod", "AntennaPod", _("Tus podcasts favoritos.")),
        ("org.mozilla.fennec_fdroid", "Fennec", _("Firefox para Android.")),
        ("im.vector.app", "Element", _("Chat seguro y privado.")),
    ],
}
AURORA = "com.aurora.store"

PERMISSION_LABELS = {
    "android.permission.INTERNET": "Internet",
    "android.permission.ACCESS_NETWORK_STATE": "Estado de la red",
    "android.permission.ACCESS_WIFI_STATE": "Estado del WiFi",
    "android.permission.WAKE_LOCK": "Mantener activo",
    "android.permission.VIBRATE": "Vibración",
    "android.permission.POST_NOTIFICATIONS": "Notificaciones",
    "android.permission.RECEIVE_BOOT_COMPLETED": "Inicio automático",
    "android.permission.FOREGROUND_SERVICE": "Servicio en segundo plano",
    "android.permission.READ_EXTERNAL_STORAGE": "Leer archivos",
    "android.permission.WRITE_EXTERNAL_STORAGE": "Escribir archivos",
    "android.permission.CAMERA": "Cámara",
    "android.permission.RECORD_AUDIO": "Micrófono",
    "android.permission.ACCESS_FINE_LOCATION": "Ubicación precisa",
    "android.permission.ACCESS_COARSE_LOCATION": "Ubicación aproximada",
    "android.permission.BLUETOOTH": "Bluetooth",
    "android.permission.BLUETOOTH_CONNECT": "Bluetooth",
    "android.permission.READ_CONTACTS": "Contactos",
    "android.permission.CALL_PHONE": "Llamadas",
    "android.permission.SEND_SMS": "SMS",
    "android.permission.READ_SMS": "Leer SMS",
    "android.permission.NFC": "NFC",
    "android.permission.SCHEDULE_EXACT_ALARM": "Alarmas exactas",
    "android.permission.USE_BIOMETRIC": "Biometría",
    "android.permission.REQUEST_INSTALL_PACKAGES": "Instalar apps",
}


def permission_label(perm: str) -> str:
    return PERMISSION_LABELS.get(perm) or perm.rsplit(".", 1)[-1].replace("_", " ").capitalize()


def run(cmd, timeout=20):
    try:
        return subprocess.run(cmd, capture_output=True, text=True, timeout=timeout).stdout
    except (OSError, subprocess.SubprocessError):
        return ""


def _load_json(path: Path, default):
    with _CACHE_LOCK:
        try:
            with open(path, "rb") as fh:
                raw = fh.read(MAX_CACHE_BYTES + 1)
            if len(raw) > MAX_CACHE_BYTES:
                return default
            data = json.loads(raw.decode("utf-8"))
        except (OSError, ValueError):
            return default
    return data if isinstance(data, type(default)) else default


def _save_json(path: Path, data) -> None:
    with _CACHE_LOCK:
        try:
            path.parent.mkdir(parents=True, exist_ok=True)
            tmp = path.with_name(f".{path.name}.{os.getpid()}.tmp")
            tmp.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
            tmp.replace(path)
        except OSError:
            pass


def _valid_image_file(path: Path) -> bool:
    try:
        with open(path, "rb") as fh:
            return apk.is_image(fh.read(16))
    except OSError:
        return False


# ------------------------------------------------------------------ estado de Android

def status():
    """missing (no está Waydroid) | uninitialized (falta preparar) | stopped | running"""
    if DEMO:
        return os.environ.get("ANDROMEDA_DEMO_STATUS", "running")
    if not shutil.which("waydroid"):
        return "missing"
    out = run(["waydroid", "status"], timeout=10)
    if not out.strip() or "not initialized" in out.lower():
        return "uninitialized"
    return "running" if re.search(r"Session:\s*RUNNING", out) else "stopped"


def start_session(timeout=120):
    """Enciende Android en segundo plano y espera a que responda."""
    if DEMO or status() == "running":
        return True
    subprocess.Popen(["waydroid", "session", "start"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                     start_new_session=True)
    end = time.time() + timeout
    while time.time() < end:
        time.sleep(2)
        if status() == "running" and run(["waydroid", "app", "list"], timeout=15).strip():
            return True
    return False


def stop_session():
    if not DEMO:
        run(["waydroid", "session", "stop"], timeout=30)


# ------------------------------------------------------------------ caché de metadatos e iconos

def _icon_target(pkg: str) -> Path:
    return ICON_DIR / (re.sub(r"[^A-Za-z0-9._-]", "_", pkg) + ".png")


def cached_info(pkg: str) -> dict:
    data = _load_json(META_FILE, {})
    item = data.get(pkg)
    return dict(item) if isinstance(item, dict) else {}


def save_info(info: dict) -> None:
    pkg = str(info.get("package") or "")
    if not pkg:
        return
    data = _load_json(META_FILE, {})
    # Una caché corrupta (entradas no-dict) no debe tumbar al guardar una app nueva.
    data = {k: v for k, v in data.items() if isinstance(v, dict)}
    with _CACHE_LOCK:
        entry = dict(info)
        entry["cached_at"] = int(time.time())
        entry["package"] = pkg
        data[pkg] = entry
        # Poda: como máximo 400 apps en la caché local.
        if len(data) > 400:
            def _ts(k):
                v = data.get(k)
                return _safe_int(v.get("cached_at")) if isinstance(v, dict) else 0
            for old in sorted(data, key=_ts)[:len(data) - 400]:
                data.pop(old, None)
    _save_json(META_FILE, data)


def _icons_cache() -> dict:
    return _load_json(ICON_FILE, {})


def _inspect_and_cache(path: Path) -> dict:
    """Inspecciona un APK/lote, guarda su icono en la caché y devuelve la info."""
    path = Path(path)
    ICON_DIR.mkdir(parents=True, exist_ok=True)
    tmp = ICON_DIR / f".tmp-{os.getpid()}-{time.time_ns()}.img"
    try:
        info = apk.inspect_file(path, CACHE, icon_out=tmp)
        pkg = str(info.get("package") or "")
        final: Path | None = None
        if pkg and tmp.is_file():
            final = _icon_target(pkg)
            tmp.replace(final)
            info["icon"] = str(final)
        elif tmp.exists():
            tmp.unlink(missing_ok=True)
            info["icon"] = ""
        # Asegura tipos serializables
        info["version"] = str(info.get("version") or "")
        info["abis"] = [str(x) for x in (info.get("abis") or [])]
        info["permissions"] = [str(x) for x in (info.get("permissions") or [])]
        info["signature"] = [str(x) for x in (info.get("signature") or [])]
        return info
    finally:
        tmp.unlink(missing_ok=True)


def _choose_icon(pkg: str) -> str:
    """Icono local fiable: Waydroid -> extraído del APK -> URL resuelta válida."""
    waydroid_icon = ICONS / f"{pkg}.png"
    if _valid_image_file(waydroid_icon):
        return str(waydroid_icon)
    cached = _icon_target(pkg)
    if _valid_image_file(cached):
        return str(cached)
    entry = _icons_cache().get(pkg)
    if isinstance(entry, dict) and entry.get("ok") and isinstance(entry.get("url"), str) and entry["url"].startswith("http"):
        return entry["url"]
    return ""


# ------------------------------------------------------------------ apps instaladas

def apps():
    """Apps con datos de la caché: [{id, name, icon, system, version, ...}]."""
    if DEMO:
        demo = [("io.anuke.mindustry", "Mindustry"), ("org.videolan.vlc", "VLC"), ("com.aurora.store", "Aurora Store"),
                ("com.shatteredpixel.shatteredpixeldungeon", "Shattered Pixel Dungeon"),
                ("com.android.settings", "Settings"), ("org.lineageos.jelly", "Browser"), ("com.android.gallery3d", "Gallery")]
        return [{"id": i, "name": n, "icon": f"https://f-droid.org/repo/{i}/en-US/icon.png" if not i.startswith(SYSTEM_PREFIXES) else "",
                 "system": i.startswith(SYSTEM_PREFIXES)} for i, n in demo]
    out, cur, res = run(["waydroid", "app", "list"], timeout=20), {}, []
    for line in out.splitlines():
        if line.startswith("Name:"):
            cur = {"name": line.split(":", 1)[1].strip()}
        elif line.startswith("packageName:") and cur:
            pkg = line.split(":", 1)[1].strip()
            meta = cached_info(pkg)
            meta_name = meta.get("name")
            item = {
                "id": pkg,
                "name": meta_name if isinstance(meta_name, str) and meta_name else (cur.get("name") or pkg),
                "icon": _choose_icon(pkg),
                "system": pkg.startswith(SYSTEM_PREFIXES),
            }
            for key in ("version", "version_code", "size", "abis", "permissions", "format", "kind", "signature"):
                if meta.get(key) not in (None, "", []):
                    item[key] = meta[key]
            if meta:
                item["detailed"] = True
            res.append(item)
            cur = {}
    res.sort(key=lambda a: a["name"].lower())
    return res


def launch(pkg):
    if not apk.is_valid_package(pkg):
        return
    if not DEMO:
        subprocess.Popen(["waydroid", "app", "launch", pkg], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                         start_new_session=True)


def remove(pkg):
    if not apk.is_valid_package(pkg):
        raise RuntimeError("apk")
    if DEMO:
        return
    if not start_session():
        raise RuntimeError("android")
    subprocess.run(["waydroid", "app", "remove", pkg], capture_output=True, text=True, timeout=120)


# ------------------------------------------------------------------ F-Droid

def _get(url, timeout=20):
    """GET con tope de tamaño y plazo total (un servidor lento no cuelga el hilo)."""
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    deadline = time.monotonic() + timeout
    chunks: list[bytes] = []
    total = 0
    with urllib.request.urlopen(req, timeout=min(timeout, 10)) as r:
        while True:
            if time.monotonic() > deadline:
                raise ValueError("tiempo agotado")
            chunk = r.read(1 << 16)
            if not chunk:
                break
            total += len(chunk)
            if total > MAX_JSON_BYTES:
                raise ValueError("respuesta demasiado grande")
            chunks.append(chunk)
    return b"".join(chunks)


def _fetch_image_ok(url: str, limit: int = 2 * 1024 * 1024) -> bool:
    if not url.startswith("http"):
        return False
    try:
        req = urllib.request.Request(url, headers={"User-Agent": UA})
        with urllib.request.urlopen(req, timeout=8) as r:
            data = r.read(limit + 1)
        return len(data) <= limit and apk.is_image(data)
    except (OSError, ValueError):
        return False


def icon_url(pkg):
    return f"https://f-droid.org/repo/{pkg}/en-US/icon.png"


def _icon_entry(raw) -> dict:
    """Normaliza la caché de iconos (versiones antiguas guardaban solo una cadena)."""
    if isinstance(raw, dict):
        url = raw.get("url") if isinstance(raw.get("url"), str) else ""
        return {"url": url, "checked": _safe_int(raw.get("checked")),
                "ok": bool(raw.get("ok"))}
    if isinstance(raw, str):
        url = raw if raw.startswith("http") and "ic_repo_app_default" not in raw else ""
        return {"url": url, "checked": int(time.time()) if url else 0, "ok": bool(url)}
    return {"url": "", "checked": 0, "ok": False}


def _icon_from_apk(pkg: str) -> str:
    """Icono extraído del APK de F-Droid (respaldo cuando F-Droid no publica
    icono para la app: SuperTuxKart, Simon Tatham's Puzzles...). El APK se
    borra tras extraer; el icono queda en la caché de iconos."""
    path = None
    for _ in range(2):          # la descarga puede fallar por un corte de red
        try:
            path = download_apk(pkg, max_bytes=384 * 1024 ** 2)
            break
        except Exception:  # noqa: BLE001 (sin red, versión desconocida...)
            path = None
    if path is None:
        return ""
    try:
        icon = str(_inspect_and_cache(path).get("icon") or "")
    except Exception:  # noqa: BLE001
        icon = ""
    finally:
        path.unlink(missing_ok=True)
    return icon if icon and _valid_image_file(Path(icon)) else ""


def resolve_icons(pkgs_names, progress=None):
    """Íconos reales de F-Droid para [(paquete, nombre)] con caché y TTL.

    Un fallo ya no se guarda para siempre: se reintenta pasadas 6 horas. Un icono
    correcto se sirve 30 días; si la red falla al renovarlo se conserva el anterior.
    """
    raw_cache = _icons_cache()
    known = {pkg: _icon_entry(entry) for pkg, entry in raw_cache.items()}
    changed = False
    now = time.time()
    for pkg, name in pkgs_names:
        entry = known.get(pkg) or {"url": "", "checked": 0, "ok": False}
        if entry["ok"] and entry["url"]:
            if now - entry["checked"] < ICON_OK_TTL:
                if progress:
                    progress(pkg, entry["url"])
                continue
        elif now - entry["checked"] < ICON_FAIL_TTL:
            if progress:
                # aunque el último intento falló, puede haber un icono local válido
                progress(pkg, _choose_icon(pkg))
            continue
        found = ""
        candidates = []
        if entry["url"] and entry["url"].startswith("http") and "ic_repo_app_default" not in entry["url"]:
            candidates.append(entry["url"])
        u = icon_url(pkg)
        if u not in candidates:
            candidates.append(u)
        for cand in candidates:
            if _fetch_image_ok(cand):
                found = cand
                break
        if not found:
            try:
                for item in search(name, 10):
                    icon = item.get("icon") or ""
                    if item.get("id") == pkg and icon.startswith("http") and "ic_repo_app_default" not in icon and _fetch_image_ok(icon):
                        found = icon
                        break
            except (OSError, ValueError):
                found = ""
        if not found and not (entry["ok"] and entry["url"]):
            # F-Droid no publica icono para algunas apps (p. ej. SuperTuxKart o
            # Simon Tatham's Puzzles): el suyo va dentro del APK.
            found = _icon_from_apk(pkg)
        if found:
            known[pkg] = {"url": found, "checked": int(now), "ok": True}
            changed = True
        elif entry["ok"] and entry["url"]:
            # Sin red o fallo temporal: conservar el icono bueno, reintentar en 6 h.
            known[pkg] = {"url": entry["url"], "checked": int(now - ICON_OK_TTL + ICON_FAIL_TTL), "ok": True}
            changed = True
        else:
            known[pkg] = {"url": "", "checked": int(now), "ok": False}
            changed = True
        if progress:
            try:
                _entry = known[pkg]
                progress(pkg, _entry["url"] if _entry["ok"] else "")
            except Exception:  # noqa: BLE001 (el progreso es solo un aviso)
                pass
        if changed:
            _save_json(ICON_FILE, known)   # guarda el avance aunque la app se cierre
    if changed:
        _save_json(ICON_FILE, known)
    return {pkg: (entry["url"] if entry["ok"] and "ic_repo_app_default" not in entry["url"] else "")
            for pkg, entry in known.items()}


def _cached_icon_url(pkg: str) -> str:
    entry = _icons_cache().get(pkg)
    if isinstance(entry, dict) and entry.get("ok") and isinstance(entry.get("url"), str):
        return entry["url"]
    return ""


def search(q, limit=30):
    """Busca en F-Droid (apps libres). [{id, name, summary, icon}]"""
    data = json.loads(_get("https://search.f-droid.org/api/search_apps?q=" + urllib.parse.quote(str(q))))
    if not isinstance(data, dict):
        return []
    apps = data.get("apps")
    if not isinstance(apps, list):
        return []
    out = []
    for a in apps[:limit]:
        if not isinstance(a, dict):
            continue
        pkg = str(a.get("url") or "").rstrip("/").rsplit("/", 1)[-1]
        if pkg:
            icon = str(a.get("icon") or "")
            if "ic_repo_app_default" in icon:
                icon = _cached_icon_url(pkg) or icon_url(pkg)
            elif not icon:
                icon = _cached_icon_url(pkg) or icon_url(pkg)
            out.append({"id": pkg, "name": str(a.get("name") or pkg),
                        "summary": str(a.get("summary") or ""), "icon": icon})
    return out


def fdroid_package(pkg: str, force: bool = False) -> dict:
    """Versiones publicadas en F-Droid (con caché de 1 día)."""
    cache = _load_json(FDROID_CACHE, {})
    entry = cache.get(pkg) if isinstance(cache.get(pkg), dict) else None
    now = time.time()
    if entry and not force and now - _safe_float(entry.get("ts")) < FDROID_TTL:
        return dict(entry.get("data") or {}) if isinstance(entry.get("data"), dict) else {}
    try:
        d = json.loads(_get(f"https://f-droid.org/api/v1/packages/{urllib.parse.quote(pkg)}", timeout=15))
    except (OSError, ValueError):
        return dict(entry.get("data") or {}) if entry and isinstance(entry.get("data"), dict) else {}
    if not isinstance(d, dict):
        return dict(entry.get("data") or {}) if entry and isinstance(entry.get("data"), dict) else {}
    raw_packages = d.get("packages")
    packages = [p for p in raw_packages if isinstance(p, dict)] if isinstance(raw_packages, list) else []
    latest = None
    code = _safe_int(d.get("suggestedVersionCode"))
    for p in packages:
        if _safe_int(p.get("versionCode")) == code and code:
            latest = p
            break
    if latest is None and packages:
        latest = packages[0]
        code = _safe_int(latest.get("versionCode"))
    data = {
        "package": pkg,
        "version_name": str((latest or {}).get("versionName") or ""),
        "version_code": code,
        "versions": [{"version_name": str(p.get("versionName") or ""),
                      "version_code": _safe_int(p.get("versionCode"))} for p in packages[:12]],
    }
    cache[pkg] = {"ts": now, "data": data}
    _save_json(FDROID_CACHE, cache)
    return data


def apk_url(pkg):
    d = fdroid_package(pkg)
    code = _safe_int(d.get("suggestedVersionCode") or d.get("version_code"))
    if not code:
        raw = json.loads(_get(f"https://f-droid.org/api/v1/packages/{urllib.parse.quote(pkg)}"))
        if isinstance(raw, dict):
            code = _safe_int(raw.get("suggestedVersionCode"))
            if not code:
                pkgs = raw.get("packages")
                if isinstance(pkgs, list):
                    dicts = [p for p in pkgs if isinstance(p, dict)]
                    code = _safe_int(dicts[0].get("versionCode")) if dicts else 0
    if not code:
        raise RuntimeError("version")
    return f"https://f-droid.org/repo/{pkg}_{code}.apk"


def download_apk(pkg, progress=None, max_bytes: int = MAX_APK_DOWNLOAD):
    """Descarga el APK de F-Droid a la caché. progress(0..1)."""
    if DEMO:
        for i in range(10):
            time.sleep(0.15)
            progress and progress(i / 10)
        return CACHE / "demo.apk"
    CACHE.mkdir(parents=True, exist_ok=True)
    dest = CACHE / "apk" / f"{re.sub(r'[^A-Za-z0-9._-]', '_', pkg)}.apk"
    dest.parent.mkdir(parents=True, exist_ok=True)
    req = urllib.request.Request(apk_url(pkg), headers={"User-Agent": UA})
    part = dest.with_suffix(".part")
    try:
        with urllib.request.urlopen(req, timeout=60) as r, open(part, "wb") as f:
            total = _safe_int(r.headers.get("Content-Length"))
            if total and total > max_bytes:
                raise RuntimeError("descarga demasiado grande")
            done = 0
            while chunk := r.read(1 << 16):
                done += len(chunk)
                if done > max_bytes:
                    raise RuntimeError("descarga demasiado grande")
                f.write(chunk)
                if progress and total:
                    progress(min(0.99, done / total))
    except Exception:
        part.unlink(missing_ok=True)
        raise
    part.replace(dest)
    return dest


# ------------------------------------------------------------------ detalles

def _dumpsys_info(text: str) -> dict:
    """Extrae metadatos de `dumpsys package <pkg>` (texto de Android 13)."""
    out: dict = {}
    if not text:
        return out

    def grab(pat):
        m = re.search(pat, text)
        return m.group(1).strip() if m else ""

    vn = grab(r"versionName=([^\s]+)")
    vc = grab(r"versionCode=(\d+)")
    if vn:
        out["version"] = vn
        out["version_name"] = vn
    if vc:
        out["version_code"] = int(vc)
    if vn or vc:
        out["version"] = vn or vc
    for key, pat in (("min_sdk", r"minSdk=(\d+)"), ("target_sdk", r"targetSdk=(\d+)")):
        m = re.search(pat, text)
        if m:
            out[key] = int(m.group(1))
    abis = []
    for pat in (r"primaryCpuAbi=([^\s]+)", r"secondaryCpuAbi=([^\s]+)"):
        m = re.search(pat, text)
        if m and m.group(1) not in ("null", "") and m.group(1) not in abis:
            abis.append(m.group(1))
    if abis:
        out["abis"] = abis
    code_path = grab(r"codePath=([^\s]+)")
    if code_path:
        out["code_path"] = code_path
    perms = apk._permissions_from_dumpsys(text)
    if perms:
        out["permissions"] = perms
    return out


def installed_package_info(pkg: str) -> dict:
    if DEMO or not apk.is_valid_package(pkg) or status() != "running":
        return {}
    return _dumpsys_info(run(["waydroid", "shell", "dumpsys", "package", pkg], timeout=20))


def package_details(pkg: str, hint: dict | None = None) -> dict:
    """Ficha completa para la UI: APK instalado, F-Droid y dumpsys como respaldo."""
    info = cached_info(pkg)
    hint = hint or {}
    for key, value in hint.items():
        if value not in (None, "", []) and info.get(key) in (None, "", []):
            info[key] = value
    if not info.get("version") or not info.get("version_code"):
        fd = fdroid_package(pkg)
        if fd:
            info.setdefault("version", fd.get("version_name") or "")
            info.setdefault("version_name", fd.get("version_name") or "")
            if fd.get("version_code") and not info.get("version_code"):
                info["version_code"] = fd["version_code"]
            if fd.get("versions") and not info.get("versions"):
                info["versions"] = fd["versions"]
    if not info.get("version") or not info.get("abis") or not info.get("permissions"):
        dump = installed_package_info(pkg)
        for key, value in dump.items():
            if value not in (None, "", []) and info.get(key) in (None, "", []):
                info[key] = value
    info["package"] = pkg
    info["id"] = pkg
    info["name"] = info.get("name") or hint.get("name") or pkg
    icon = _choose_icon(pkg)
    if icon:
        info["icon"] = icon
    info["permissions"] = [str(x) for x in (info.get("permissions") or [])]
    info["abis"] = [str(x) for x in (info.get("abis") or [])]
    info["signature"] = [str(x) for x in (info.get("signature") or [])]
    return info


# ------------------------------------------------------------------ adb y lotes

def adb_connect() -> str:
    """Conecta adb al contenedor Waydroid; devuelve el serial o ''."""
    if not shutil.which("adb"):
        return ""
    for host in ("192.168.240.112:5555", "192.168.240.2:5555"):
        run(["adb", "connect", host], timeout=15)
        devices = run(["adb", "devices"], timeout=10)
        for line in devices.splitlines():
            parts = line.split()
            if len(parts) >= 2 and parts[0] == host and parts[1] == "device":
                return host
    return ""


def device_abis() -> list[str]:
    out = run(["waydroid", "shell", "getprop", "ro.product.cpu.abilist"], timeout=15).strip()
    if not out:
        target = adb_connect()
        if target:
            out = run(["adb", "-s", target, "shell", "getprop", "ro.product.cpu.abilist"], timeout=15).strip()
    return [x.strip() for x in out.replace(" ", "").split(",") if x.strip()]


def _adb(target: str, args: list[str], timeout: int = 600) -> subprocess.CompletedProcess:
    return subprocess.run(["adb", "-s", target, *args], capture_output=True, text=True, timeout=timeout)


def _wait_pkg(pkg: str, timeout: float = 30.0) -> str:
    end = time.time() + timeout
    while time.time() < end:
        ids = {a["id"] for a in apps()}
        if pkg in ids:
            return pkg
        time.sleep(1.5)
    return ""


def _install_bundle(path: Path, info: dict, progress=None) -> str:
    pkg = str(info.get("package") or "")
    bundle = apk.prepare_bundle(path, CACHE)
    entries = [{"path": bundle["base"], "split": "", "package": pkg}]
    for s in bundle["splits"]:
        entries.append({"path": s["path"], "split": s.get("split") or Path(s["path"]).stem,
                        "package": s.get("package") or pkg})
    chosen = apk.select_bundle_apks(entries, device_abis())
    apk_paths = [str(x["path"]) for x in chosen]
    obb = bundle.get("obb") or []
    if progress:
        progress(0.92)
    if len(apk_paths) == 1 and not obb:
        r = subprocess.run(["waydroid", "app", "install", apk_paths[0]], capture_output=True, text=True, timeout=300)
        if r.returncode != 0:
            msg = (r.stderr or r.stdout).strip().splitlines()
            raise RuntimeError(msg[-1][-300:] if msg else "waydroid")
    else:
        target = adb_connect()
        if not target:
            raise RuntimeError("adb: no se pudo conectar con Android (¿falta android-tools?)")
        r = _adb(target, ["install-multiple", "-r", *apk_paths], timeout=600)
        out = (r.stdout + "\n" + r.stderr).strip()
        if r.returncode != 0 or "Success" not in out:
            msg = [ln for ln in out.splitlines() if ln.strip()]
            raise RuntimeError(msg[-1][-300:] if msg else "adb install-multiple")
        for item in obb:
            remote = posixpath.normpath(str(item.get("remote") or ""))
            local = str(item.get("local") or "")
            expected_prefix = f"/sdcard/Android/obb/{pkg}/"
            if (not apk.is_valid_package(pkg) or not remote.startswith(expected_prefix)
                    or not remote.endswith(".obb") or not Path(local).is_file()):
                raise RuntimeError("obb")
            parent = remote.rsplit("/", 1)[0]
            _adb(target, ["shell", "mkdir", "-p", shlex.quote(parent)], timeout=30)
            pushed = _adb(target, ["push", local, remote], timeout=600)
            if pushed.returncode != 0:
                raise RuntimeError((pushed.stderr or pushed.stdout).strip()[-300:] or "adb push")
    if progress:
        progress(1.0)
    found = _wait_pkg(pkg, timeout=30)
    save_info(info)
    bundle_dir = Path(bundle.get("dir", "") or "")
    try:
        bundles_root = BUNDLE_DIR.resolve()
        resolved_dir = bundle_dir.resolve()
        inside = resolved_dir.is_relative_to(bundles_root) and resolved_dir != bundles_root
    except (OSError, RuntimeError, ValueError):
        inside = False
    if inside:
        shutil.rmtree(resolved_dir, ignore_errors=True)
    return found or pkg


def install_apk(path, progress=None):
    """Instala un .apk o un lote .xapk/.apkm/.apks/.zip y devuelve el paquete."""
    if DEMO:
        time.sleep(1.5)
        return "demo.app"
    path = Path(path)
    ext = path.suffix.lower()
    if ext not in apk.SUPPORTED_EXTENSIONS:
        raise RuntimeError("formato")
    info = _inspect_and_cache(path)
    pkg = str(info.get("package") or "")
    if not pkg:
        raise RuntimeError("apk")
    if ext == ".apk":
        if not start_session():
            raise RuntimeError("android")
        if progress:
            progress(0.95)
        r = subprocess.run(["waydroid", "app", "install", str(path)], capture_output=True, text=True, timeout=300)
        if r.returncode != 0:
            msg = (r.stderr or r.stdout).strip().splitlines()
            raise RuntimeError(msg[-1][-300:] if msg else "waydroid")
        if progress:
            progress(1.0)
        found = _wait_pkg(pkg, timeout=30)
        save_info(info)
        return found or pkg
    if not start_session():
        raise RuntimeError("android")
    return _install_bundle(path, info, progress)


# Compatibilidad con el nombre antiguo
install_file = install_apk


def open_aurora_search(query: str) -> bool:
    """Abre la búsqueda de Aurora Store (si está instalado). Devuelve True si la lanzó."""
    query = (query or "").strip()
    if not query:
        return False
    if DEMO:
        return True
    if not start_session():
        return False
    if AURORA not in {a["id"] for a in apps()}:
        return False
    url = "market://search?q=" + urllib.parse.quote(query, safe="")
    r = subprocess.run(["waydroid", "shell", "am", "start", "-a", "android.intent.action.VIEW",
                        "-d", url, "-p", AURORA], capture_output=True, text=True, timeout=25)
    out = (r.stdout or "") + (r.stderr or "")
    if r.returncode != 0 or "Error" in out or "Exception" in out:
        # Respaldo: abrir Aurora Store; la búsqueda se hace dentro.
        run(["waydroid", "shell", "monkey", "-p", AURORA, "-c", "android.intent.category.LAUNCHER", "1"], timeout=20)
    return True


def cleanup_bundles(max_age_days: int = 7) -> None:
    """Borra extracciones temporales antiguas de lotes."""
    if not BUNDLE_DIR.is_dir():
        return
    cutoff = time.time() - max_age_days * 86400
    for p in BUNDLE_DIR.iterdir():
        try:
            if p.is_dir() and p.stat().st_mtime < cutoff:
                shutil.rmtree(p, ignore_errors=True)
        except OSError:
            pass


if __name__ == "__main__":
    print("estado:", status())
    for a in apps():
        print(a)
