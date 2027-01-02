"""Andrómeda: todo lo que habla con Waydroid (Android) y con F-Droid. Sin Qt: se puede probar desde la terminal.

Waydroid corre Android 13 (LineageOS, sin Google) en un contenedor. Las apps se instalan con
`waydroid app install` y se abren con `waydroid app launch` (que enciende Android si hace falta).
Para modo demostración (capturas sin Waydroid): ANDROMEDA_DEMO=1."""
import json
import os
import re
import shutil
import subprocess
import time
import urllib.parse
import urllib.request
from pathlib import Path

HOME = Path.home()
CACHE = Path(os.environ.get("XDG_CACHE_HOME", HOME / ".cache")) / "quantum-andromeda"
ICONS = HOME / ".local/share/waydroid/data/icons"
DEMO = os.environ.get("ANDROMEDA_DEMO") == "1"
UA = "QuantumLinux-Andromeda/1.0"
SETUP = os.environ.get("ANDROMEDA_SETUP", "/usr/lib/quantum-andromeda/andromeda-setup")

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


def run(cmd, timeout=20):
    try:
        return subprocess.run(cmd, capture_output=True, text=True, timeout=timeout).stdout
    except (OSError, subprocess.SubprocessError):
        return ""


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


# ------------------------------------------------------------------ apps instaladas

def apps():
    """Apps con ícono en Android: [{id, name, icon, system}]. Hace falta que Android esté encendido."""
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
            icon = ICONS / f"{pkg}.png"
            res.append({"id": pkg, "name": cur["name"], "icon": str(icon) if icon.exists() else "",
                        "system": pkg.startswith(SYSTEM_PREFIXES)})
            cur = {}
    res.sort(key=lambda a: a["name"].lower())
    return res


def launch(pkg):
    if not DEMO:
        subprocess.Popen(["waydroid", "app", "launch", pkg], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                         start_new_session=True)


def install_apk(path):
    """Instala un .apk (enciende Android si hace falta). Devuelve el paquete nuevo o "" si no se notó."""
    if DEMO:
        time.sleep(1.5)
        return "demo.app"
    if not start_session():
        raise RuntimeError("android")
    before = {a["id"] for a in apps()}
    r = subprocess.run(["waydroid", "app", "install", str(path)], capture_output=True, text=True, timeout=300)
    # la app aparece en la lista unos segundos después
    for _ in range(20):
        new = [a for a in apps() if a["id"] not in before]
        if new:
            return new[0]["id"]
        time.sleep(1.5)
    if r.returncode != 0:
        raise RuntimeError((r.stderr or r.stdout).strip()[-300:] or "install")
    return ""


def remove(pkg):
    if DEMO:
        return
    if not start_session():
        raise RuntimeError("android")
    subprocess.run(["waydroid", "app", "remove", pkg], capture_output=True, text=True, timeout=120)


# ------------------------------------------------------------------ F-Droid

def _get(url, timeout=20):
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read()


def icon_url(pkg):
    return f"https://f-droid.org/repo/{pkg}/en-US/icon.png"


def resolve_icons(pkgs_names):
    """Íconos reales de F-Droid para una lista de (paquete, nombre); se guardan en la caché."""
    f = CACHE / "icons.json"
    try:
        known = json.loads(f.read_text())
    except (OSError, ValueError):
        known = {}
    changed = False
    for pkg, name in pkgs_names:
        if pkg in known:
            continue
        url = ""
        try:
            req = urllib.request.Request(icon_url(pkg), method="HEAD", headers={"User-Agent": UA})
            with urllib.request.urlopen(req, timeout=10) as r:
                url = icon_url(pkg) if r.status == 200 else ""
        except OSError:
            pass
        if not url:
            try:
                url = next((a["icon"] for a in search(name, 10) if a["id"] == pkg), "")
            except (OSError, ValueError):
                continue                    # sin internet: se intenta la próxima vez
        known[pkg] = url
        changed = True
    if changed:
        CACHE.mkdir(parents=True, exist_ok=True)
        f.write_text(json.dumps(known))
    # el ícono genérico de F-Droid no ayuda: mejor la inicial sobre menta
    return {k: ("" if "ic_repo_app_default" in v else v) for k, v in known.items()}


def search(q, limit=30):
    """Busca en F-Droid (apps libres). [{id, name, summary, icon}]"""
    data = json.loads(_get("https://search.f-droid.org/api/search_apps?q=" + urllib.parse.quote(q)))
    out = []
    for a in data.get("apps", [])[:limit]:
        pkg = a.get("url", "").rstrip("/").rsplit("/", 1)[-1]
        if pkg:
            out.append({"id": pkg, "name": a.get("name") or pkg, "summary": a.get("summary") or "", "icon": "" if "ic_repo_app_default" in (a.get("icon") or "") else (a.get("icon") or icon_url(pkg))})
    return out


def apk_url(pkg):
    d = json.loads(_get(f"https://f-droid.org/api/v1/packages/{urllib.parse.quote(pkg)}"))
    code = d.get("suggestedVersionCode") or (d.get("packages") or [{}])[0].get("versionCode")
    if not code:
        raise RuntimeError("version")
    return f"https://f-droid.org/repo/{pkg}_{code}.apk"


def download_apk(pkg, progress=None):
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
    with urllib.request.urlopen(req, timeout=60) as r, open(dest.with_suffix(".part"), "wb") as f:
        total, done = int(r.headers.get("Content-Length") or 0), 0
        while chunk := r.read(1 << 16):
            f.write(chunk)
            done += len(chunk)
            if progress and total:
                progress(min(0.99, done / total))
    dest.with_suffix(".part").replace(dest)
    return dest


if __name__ == "__main__":
    print("estado:", status())
    for a in apps():
        print(a)
