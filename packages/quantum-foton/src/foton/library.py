"""Fotón: reúne los juegos instalados de Steam, Heroic (Epic, GOG, Amazon), del sistema
y de Windows (carpeta ~/Juegos y los que agregues), y la tienda con el catálogo de Quantum.

Cada juego: {key, source, id, name, cover, hero, icon, lastPlayed, launch}
`cover`/`hero` son rutas locales (file://) o URLs; `icon` es un nombre del tema.
"""
import configparser
import json
import os
import re
import shutil
import subprocess
import tarfile
import time
import urllib.parse
import urllib.request
from pathlib import Path
try:
    from quantum_i18n import _
except ImportError:          # sin el módulo de idiomas: en español
    def _(s):
        return s


HOME = Path.home()
DATA = Path(os.environ.get("XDG_DATA_HOME", HOME / ".local" / "share"))
CONFIG = Path(os.environ.get("XDG_CONFIG_HOME", HOME / ".config"))
STATE = Path(os.environ.get("XDG_STATE_HOME", HOME / ".local" / "state")) / "quantum"
HISTORY = STATE / "foton.json"
UA = "Foton/1.0 (Quantum Linux)"

STEAM_ROOTS = [DATA / "Steam", HOME / ".steam" / "steam",
               HOME / ".var/app/com.valvesoftware.Steam/.local/share/Steam"]
HEROIC_ROOTS = [CONFIG / "heroic", HOME / ".var/app/com.heroicgameslauncher.hgl/config/heroic"]
# herramientas de Steam que no son juegos
STEAM_TOOLS = re.compile(r"^(Proton|Steam Linux Runtime|Steamworks Common|SteamVR|Steam Audio)", re.I)
STEAM_CDN = "https://shared.steamstatic.com/store_item_assets/steam/apps"
CATALOG_DIR = Path(os.environ.get("FOTON_CATALOG", "/usr/share/quantum/foton"))
PENDING_GAMES = Path(os.environ.get("QUANTUM_PENDING_GAMES", "/var/lib/quantum/pending-games"))
FOTON_DATA = DATA / "quantum" / "foton"            # juegos de Windows agregados y sus prefijos
WIN_GAMES = FOTON_DATA / "games.json"
PREFIXES = FOTON_DATA / "prefixes"
GAMES_DIR = HOME / "Juegos"                        # cada carpeta con un .exe es un juego
COVERS_CACHE = Path(os.environ.get("XDG_CACHE_HOME", HOME / ".cache")) / "quantum" / "foton-covers.json"


MAX_JSON_BYTES = 4 * 1024 * 1024


def _read_json_file(path, limit=MAX_JSON_BYTES):
    try:
        path = Path(path)
        if not path.is_file() or path.stat().st_size > limit:
            return None
        return json.loads(path.read_text())
    except (OSError, ValueError):
        return None


def _read_json_response(resp, limit=MAX_JSON_BYTES):
    raw = resp.read(limit + 1)
    if len(raw) > limit:
        raise ValueError("respuesta JSON demasiado grande")
    return json.loads(raw.decode("utf-8"))


def _write_json_atomic(path, value):
    try:
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        tmp = path.with_name(f".{path.name}.{os.getpid()}.tmp")
        tmp.write_text(json.dumps(value))
        tmp.replace(path)
    except OSError:
        pass


def _safe_int(v, default=0):
    """Entero defensivo: los .acf/JSON de terceros pueden traer cualquier cosa."""
    try:
        return int(v)
    except (TypeError, ValueError):
        return default


# ------------------------------------------------------------------ utilidades

def parse_vdf(text):
    """Parser mínimo del formato KeyValues de Steam (.vdf / .acf)."""
    tokens = re.findall(r'"((?:[^"\\]|\\.)*)"|([{}])', text)
    stack, cur, key = [], {}, None
    for s, brace in tokens:
        if brace == "{":
            new = {}
            cur[key] = new
            stack.append(cur)
            cur, key = new, None
        elif brace == "}":
            cur = stack.pop() if stack else cur
        elif key is None:
            key = s
        else:
            cur[key] = s
            key = None
    return cur


def history():
    try:
        return json.loads(HISTORY.read_text())
    except (OSError, ValueError):
        return {}


def remember(key):
    h = history()
    h[key] = int(time.time())
    HISTORY.parent.mkdir(parents=True, exist_ok=True)
    HISTORY.write_text(json.dumps(h))


def file_url(p):
    return "file://" + str(p) if p else ""


def game(source, id_, name, launch, cover="", hero="", icon="", last=0):
    return {"key": f"{source}:{id_}", "source": source, "id": str(id_), "name": name,
            "cover": cover, "hero": hero, "icon": icon or "applications-games",
            "lastPlayed": _safe_int(last), "launch": launch}


# ---------------------------------------------------------------------- Steam

def steam_root():
    for r in STEAM_ROOTS:
        if (r / "steamapps").is_dir():
            return r.resolve()
    return None


def steam_art(root, appid, kind):
    """Arte local de la biblioteca de Steam (dos formatos de caché) o el del CDN."""
    cache = root / "appcache" / "librarycache"
    for p in (cache / str(appid) / f"{kind}.jpg", cache / f"{appid}_{kind}.jpg"):
        if p.exists():
            return file_url(p)
    return f"{STEAM_CDN}/{appid}/{kind}.jpg"


def steam_games():
    root = steam_root()
    if not root:
        return []
    libs = {root}
    try:
        vdf = parse_vdf((root / "steamapps" / "libraryfolders.vdf").read_text(errors="ignore"))
        folders = vdf.get("libraryfolders", {})
        if isinstance(folders, dict):
            for v in folders.values():
                if isinstance(v, dict) and v.get("path"):
                    libs.add(Path(str(v["path"])))
    except OSError:
        pass
    out, seen = [], set()
    flatpak = ".var/app/com.valvesoftware.Steam" in str(root)
    for lib in libs:
        for acf in (lib / "steamapps").glob("appmanifest_*.acf"):
            try:
                st = parse_vdf(acf.read_text(errors="ignore")).get("AppState", {})
            except OSError:
                continue
            appid, name = st.get("appid"), str(st.get("name", "") or "")
            appid = str(appid).strip() if appid is not None else ""
            if not appid.isdigit() or appid in seen or STEAM_TOOLS.match(name):
                continue
            # bit 4 = totalmente instalado
            if not _safe_int(st.get("StateFlags", "0")) & 4:
                continue
            seen.add(appid)
            url = f"steam://rungameid/{appid}"
            launch = (["flatpak", "run", "com.valvesoftware.Steam", url] if flatpak else ["steam", url])
            out.append(game("steam", appid, name, launch,
                            cover=steam_art(root, appid, "library_600x900"),
                            hero=steam_art(root, appid, "library_hero"),
                            icon="steam", last=st.get("LastPlayed", 0)))
    return out


# --------------------------------------------------------------------- Heroic

def heroic_games():
    out = []
    for root in HEROIC_ROOTS:
        cache = root / "store_cache"
        if not cache.is_dir():
            continue
        flatpak = ".var/app" in str(root)
        for file, runner, label in (("legendary_library.json", "legendary", "epic"),
                                    ("gog_library.json", "gog", "gog"),
                                    ("nile_library.json", "nile", "amazon")):
            try:
                data = json.loads((cache / file).read_text())
            except (OSError, ValueError):
                continue
            items = data.get("library") or data.get("games") or []
            if not isinstance(items, list):
                continue
            for g in items:
                if not isinstance(g, dict) or not g.get("is_installed") or not g.get("app_name"):
                    continue
                app_name = str(g["app_name"])
                url = f"heroic://launch?appName={app_name}&runner={runner}"
                launch = (["flatpak", "run", "com.heroicgameslauncher.hgl", url] if flatpak else ["xdg-open", url])
                entry = game(label, app_name, str(g.get("title") or app_name), launch,
                             cover=str(g.get("art_cover") or g.get("art_square") or ""),
                             hero=str(g.get("art_background") or g.get("art_cover") or ""),
                             icon="heroic")
                out.append(entry)
        if out:
            break
    return out


def desktop_dirs():
    dirs = [DATA] + [Path(d) for d in os.environ.get("XDG_DATA_DIRS", "/usr/local/share:/usr/share").split(":") if d]
    dirs += [HOME / ".local/share/flatpak/exports/share", Path("/var/lib/flatpak/exports/share")]
    return [d / "applications" for d in dirs]


SKIP_IDS = {"steam", "com.valvesoftware.Steam", "heroic", "com.heroicgameslauncher.hgl", "foton",
            "net.davidotek.pupgui2", "lutris", "net.lutris.Lutris"}


def desktop_games():
    out, seen = [], set()
    for d in desktop_dirs():
        if not d.is_dir():
            continue
        for f in sorted(d.glob("*.desktop")):
            did = f.stem
            if did in seen or did in SKIP_IDS:
                continue
            cp = configparser.ConfigParser(interpolation=None, strict=False)
            try:
                cp.read(f, encoding="utf-8")
                e = cp["Desktop Entry"]
            except (configparser.Error, KeyError, UnicodeDecodeError):
                continue
            seen.add(did)
            cats = e.get("Categories", "")
            exec_ = e.get("Exec", "")
            if "Game" not in cats.split(";") or e.get("NoDisplay", "false") == "true" or e.get("Hidden", "false") == "true":
                continue
            if "steam://" in exec_ or "heroic://" in exec_:
                continue  # ya aparecen como juegos de Steam / Heroic
            name = e.get("Name[es]") or e.get("Name") or did
            entry = game("local", did, name, ["gtk-launch", did], icon=e.get("Icon", ""))
            out.append(entry)
    return out


# ------------------------------------------------------------- Roblox
# Se juega con Sober (Flathub). Siempre aparece en la biblioteca: si falta, «Jugar» lo instala; al abrirlo se
# actualiza antes (Roblox deja de funcionar con un Sober viejo).
SOBER = "org.vinegarhq.Sober"
SOBER_CONFIG = Path.home() / ".var/app" / SOBER / "config/sober/config.json"
# «Gráficos papa»: solo fast flags de la lista que Roblox todavía permite (las demás las ignora desde 2025)
POTATO = {
    "DFFlagTextureQualityOverrideEnabled": True,
    "DFIntTextureQualityOverride": 0,           # texturas al mínimo
    "DFIntDebugFRMQualityLevelOverride": 1,     # calidad gráfica mínima
    "FIntDebugForceMSAASamples": 0,             # sin antialiasing
    "FIntFRMMinGrassDistance": 0,               # sin pasto
    "FIntFRMMaxGrassDistance": 0,
    "DFIntCSGLevelOfDetailSwitchingDistance": 0,      # menos detalle a lo lejos
    "DFIntCSGLevelOfDetailSwitchingDistanceL12": 0,
    "DFIntCSGLevelOfDetailSwitchingDistanceL23": 0,
    "DFIntCSGLevelOfDetailSwitchingDistanceL34": 0,
}


def roblox_launch():
    return ["sh", "-c", f"flatpak update -y --noninteractive {SOBER} >/dev/null 2>&1; exec flatpak run {SOBER}"]


def roblox_game(installed):
    c = next((x for x in catalog() if x["ref"] == SOBER), {})
    g = game("foton", SOBER, _("Roblox"), roblox_launch(), cover=c.get("cover", ""), hero=c.get("hero", ""), icon=SOBER)
    g.update(installed=installed, roblox=True)
    return g


def _sober_config():
    try:
        return json.loads(SOBER_CONFIG.read_text())
    except (OSError, ValueError):
        return {}


def potato_on():
    flags = _sober_config().get("fflags") or {}
    return all(flags.get(k) == v for k, v in POTATO.items())


def set_potato(on):
    cfg = _sober_config()
    flags = dict(cfg.get("fflags") or {})
    for k, v in POTATO.items():
        if on:
            flags[k] = v
        else:
            flags.pop(k, None)
    cfg["fflags"] = flags
    SOBER_CONFIG.parent.mkdir(parents=True, exist_ok=True)
    SOBER_CONFIG.write_text(json.dumps(cfg, indent=4))
    set_roblox_quality(on)


# Roblox ignora muchas fast flags desde 2025 (reporte #25: «gráficos papa no hace diferencia»). Por eso también se
# baja su propia calidad gráfica guardada (la del menú de Roblox) al mínimo; al desactivarlo se restaura la que había.
SOBER_ROOT = Path.home() / ".var/app" / SOBER
QUALITY_BACKUP = STATE / "foton-roblox-quality.json"
QUALITY_TOKENS = ("SavedQualityLevel", "GraphicsQualityLevel")


def roblox_settings_files():
    return list(SOBER_ROOT.rglob("GlobalBasicSettings_*.xml")) if SOBER_ROOT.is_dir() else []


def set_roblox_quality(on):
    try:
        backup = json.loads(QUALITY_BACKUP.read_text())
    except (OSError, ValueError):
        backup = {}
    for f in roblox_settings_files():
        try:
            xml = f.read_text(errors="ignore")
        except OSError:
            continue
        for tok in QUALITY_TOKENS:
            rx = re.compile(r'(<(?:token|int) name="%s">)(\d+)(</(?:token|int)>)' % tok)
            m = rx.search(xml)
            if not m:
                continue
            if on:
                backup.setdefault(str(f), {}).setdefault(tok, m.group(2))
                xml = rx.sub(lambda mm: mm.group(1) + "1" + mm.group(3), xml, count=1)
            else:
                old = (backup.get(str(f)) or {}).get(tok)
                if old is not None:
                    xml = rx.sub(lambda mm: mm.group(1) + old + mm.group(3), xml, count=1)
        try:
            f.write_text(xml)
        except OSError:
            pass
    if not on:
        backup = {}
    QUALITY_BACKUP.parent.mkdir(parents=True, exist_ok=True)
    QUALITY_BACKUP.write_text(json.dumps(backup))


def roblox_running():
    return subprocess.run(["pgrep", "-f", "[s]ober"], capture_output=True).returncode == 0


# ------------------------------------------------- personalización de la biblioteca
# Por juego: nombre, portada y fondo propios, favorito y oculto. Y las preferencias de la biblioteca (vista,
# tamaño, orden, modo minimalista). Todo en ~/.local/state/quantum/foton-custom.json; las imágenes elegidas
# del PC se copian a ~/.local/share/quantum/foton/art para que no se pierdan si borras el original.
CUSTOM = STATE / "foton-custom.json"
ART_DIR = FOTON_DATA / "art"
PREFS_DEFAULT = {"view": "grid", "size": "m", "sort": "recent", "minimal": False, "showHidden": False}


def load_custom():
    try:
        d = json.loads(CUSTOM.read_text())
        return d if isinstance(d, dict) else {}
    except (OSError, ValueError):
        return {}


def save_custom(d):
    CUSTOM.parent.mkdir(parents=True, exist_ok=True)
    tmp = CUSTOM.with_suffix(".tmp")
    tmp.write_text(json.dumps(d, ensure_ascii=False, indent=1))
    tmp.replace(CUSTOM)


def prefs():
    return {**PREFS_DEFAULT, **(load_custom().get("_prefs") or {})}


def set_pref(name, value):
    if name not in PREFS_DEFAULT:
        return
    d = load_custom()
    d.setdefault("_prefs", {})[name] = value
    save_custom(d)


def keep_image(src, key, kind):
    """Copia una imagen elegida del PC a la carpeta de Fotón y devuelve su file://."""
    p = Path(src[7:] if src.startswith("file://") else src)
    if not p.is_file():
        return ""
    ART_DIR.mkdir(parents=True, exist_ok=True)
    dst = ART_DIR / f"{slug(key)}-{kind}{p.suffix.lower() or '.png'}"
    for old in ART_DIR.glob(f"{slug(key)}-{kind}.*"):
        old.unlink(missing_ok=True)
    shutil.copyfile(p, dst)
    return file_url(dst) + f"?v={int(time.time())}"        # ?v= para que QML no use la imagen vieja en caché


def set_custom(key, changes):
    """changes: name, cover, hero (texto; "" = volver al original), fav, hidden (bool)."""
    d = load_custom()
    c = dict(d.get(key) or {})
    for k, v in changes.items():
        if k in ("cover", "hero") and isinstance(v, str) and v.startswith("file://") and str(ART_DIR) not in v:
            v = keep_image(v, key, k) or v                  # imagen del PC: se guarda una copia
        if k in ("name", "cover", "hero") and (v is None or v == ""):
            c.pop(k, None)
        elif k in ("fav", "hidden") and not v:
            c.pop(k, None)
        elif k in ("name", "cover", "hero", "fav", "hidden"):
            c[k] = v.strip() if isinstance(v, str) else bool(v)
    if c:
        d[key] = c
    else:
        d.pop(key, None)
    save_custom(d)


def reset_custom(key):
    d = load_custom()
    d.pop(key, None)
    save_custom(d)
    for old in ART_DIR.glob(f"{slug(key)}-*.*") if ART_DIR.is_dir() else []:
        old.unlink(missing_ok=True)


def apply_custom(games):
    d = load_custom()
    for g in games:
        g["origName"], g["origCover"], g["origHero"] = g["name"], g.get("cover", ""), g.get("hero", "")
        c = d.get(g["key"]) or {}
        if c.get("name"): g["name"] = c["name"]
        if c.get("cover"): g["cover"] = c["cover"]
        if c.get("hero"): g["hero"] = c["hero"]
        g["fav"] = bool(c.get("fav"))
        g["hidden"] = bool(c.get("hidden"))
        g["custom"] = bool(c.get("name") or c.get("cover") or c.get("hero"))
    return games


def art_search(term):
    """Portadas de Steam para un nombre (hasta 8 resultados): [{id, name, cover, hero}]. Sin cuenta ni clave."""
    term = term.strip()
    if not term:
        return []
    q = urllib.parse.quote(term)
    req = urllib.request.Request(f"https://store.steampowered.com/api/storesearch/?term={q}&l=spanish&cc=US",
                                 headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=12) as r:
        data = _read_json_response(r, 2 * 1024 * 1024)
    items = (data.get("items") or []) if isinstance(data, dict) else []
    if not isinstance(items, list):
        items = []
    return [{"id": str(it["id"]), "name": it.get("name", ""),
             "cover": f"{STEAM_CDN}/{it['id']}/library_600x900.jpg",
             "hero": f"{STEAM_CDN}/{it['id']}/library_hero.jpg"}
            for it in items[:8] if isinstance(it, dict) and it.get("id")]


def all_games(lookup=False):
    games = steam_games() + heroic_games() + desktop_games() + windows_games(lookup)
    h = history()
    # los juegos del catálogo instalados de Flathub usan el arte del catálogo
    art = {c["ref"]: c for c in catalog() if c["kind"] == "flathub"}
    for g in games:
        g["lastPlayed"] = max(g["lastPlayed"], h.get(g["key"], 0))
        c = art.get(g["id"]) if g["source"] == "local" else None
        if c:
            g.update(name=c["name"], cover=c["cover"], hero=c["hero"], source="foton", key="foton:" + g["id"],
                     desc=c.get("desc", ""), genre=c.get("genre", ""))
    # Roblox: siempre en la biblioteca, y al abrirlo se actualiza Sober
    rob = next((g for g in games if g["id"] == SOBER), None)
    if rob:
        rob.update(launch=roblox_launch(), installed=True, roblox=True)
    else:
        rg = roblox_game(False)
        rg["lastPlayed"] = h.get(rg["key"], 0)
        games.append(rg)
    apply_custom(games)
    games.sort(key=lambda g: (-g["lastPlayed"], g["name"].lower()))
    return games


# ------------------------------------------------------ juegos de Windows
# Corren con umu-run (el mismo sistema que usa Steam) y Proton-GE, cada uno en su
# propio prefijo para que no se mezclen. umu descarga Proton solo la primera vez.

NOT_GAME_EXE = re.compile(r"(unins|uninstall|setup|install|redist|vcredist|vc_redist|dxsetup|directx|dotnet|"
                          r"crash|report|ue4prereq|prereq|update|patch|helper|config|launcherhelper|easyanticheat"
                          r"|battleye|cefprocess|notification|server)", re.I)


def slug(s):
    return re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-") or "juego"


def load_win_games():
    data = _read_json_file(WIN_GAMES)
    if not isinstance(data, list):
        return []
    return [g for g in data if isinstance(g, dict)]


def save_win_games(games):
    WIN_GAMES.parent.mkdir(parents=True, exist_ok=True)
    WIN_GAMES.write_text(json.dumps(games, ensure_ascii=False, indent=1))


def exe_candidates(folder, depth=4):
    """Ejecutables que parecen el juego (sin desinstaladores ni instaladores de librerías)."""
    out = []
    folder = Path(folder)
    for p in folder.rglob("*.exe"):
        try:
            rel = p.relative_to(folder)
        except ValueError:
            continue
        if len(rel.parts) > depth or NOT_GAME_EXE.search(p.stem):
            continue
        low = str(rel).lower()
        if any(x in low for x in ("windows/", "_commonredist", "redist/", "directx/", "support/")):
            continue
        try:
            out.append((p, p.stat().st_size))
        except OSError:
            pass
    def score(item):
        p, size = item
        name = slug(p.stem)
        bonus = 3 if name and name in slug(folder.name) else 0
        bonus += 1 if "64" in p.parent.name.lower() or "binaries" in str(p.parent).lower() else 0
        return (bonus, size)
    out.sort(key=score, reverse=True)
    return [p for p, _ in out]


def nice_name(folder):
    return re.sub(r"[_.]+", " ", Path(folder).name).strip()


def cover_lookup(name):
    """Busca la portada en Steam por nombre (sin cuenta ni clave). Se guarda en caché."""
    cache = _read_json_file(COVERS_CACHE)
    if not isinstance(cache, dict):
        cache = {}
    cache = {k: v for k, v in cache.items() if isinstance(k, str) and isinstance(v, str)}
    key = name.lower()
    if key in cache:
        return cache[key]
    appid = ""
    try:
        q = urllib.parse.quote(name)
        req = urllib.request.Request(f"https://store.steampowered.com/api/storesearch/?term={q}&l=spanish&cc=US",
                                     headers={"User-Agent": UA})
        with urllib.request.urlopen(req, timeout=10) as r:
            data = _read_json_response(r, 2 * 1024 * 1024)
        items = (data.get("items") or []) if isinstance(data, dict) else []
        want = slug(name)
        for it in items[:5]:
            if not isinstance(it, dict):
                continue
            got = slug(str(it.get("name", "")))
            if got == want or (len(want) > 4 and (got.startswith(want) or want.startswith(got))):
                ident = it.get("id")
                if isinstance(ident, (str, int)):
                    appid = str(ident)
                break
    except Exception:
        return ""          # sin internet: se reintenta la próxima vez
    cache[key] = appid
    _write_json_atomic(COVERS_CACHE, cache)
    return appid


def win_launch(exe, prefix, steamid=""):
    return ["env", f"WINEPREFIX={prefix}", f"GAMEID=umu-{steamid or 'default'}", "PROTONPATH=GE-Proton",
            "STORE=none", "umu-run", str(exe)]


def win_game(id_, name, exe, prefix, steamid="", last=0):
    cover = hero = ""
    if steamid:
        cover, hero = f"{STEAM_CDN}/{steamid}/library_600x900.jpg", f"{STEAM_CDN}/{steamid}/library_hero.jpg"
    g = game("windows", id_, name, win_launch(exe, prefix, steamid), cover, hero, icon="wine", last=last)
    g["exe"] = str(exe)
    return g


def windows_games(lookup=False):
    """Los agregados a mano y cada carpeta de ~/Juegos que tenga un .exe."""
    out, used = [], set()
    for w in load_win_games():
        exe = w.get("exe", "")
        if not isinstance(exe, str) or not Path(exe).exists():
            continue
        gid = str(w.get("id") or slug(Path(exe).stem))
        sid = str(w.get("steamid") or "")
        out.append(win_game(gid, str(w.get("name") or Path(exe).stem), exe,
                            str(w.get("prefix") or PREFIXES / gid),
                            sid if sid.isdigit() else ""))
        used.add(str(Path(exe).resolve()))
    if GAMES_DIR.is_dir():
        for d in sorted(p for p in GAMES_DIR.iterdir() if p.is_dir()):
            exes = exe_candidates(d)
            if not exes or any(str(e.resolve()) in used for e in exes):
                continue
            name = nice_name(d)
            steamid = cover_lookup(name) if lookup else ""
            out.append(win_game("dir-" + slug(d.name), name, exes[0], PREFIXES / slug(d.name), steamid))
    return out


def add_windows_game(name, exe, prefix=None):
    """Agrega un juego de Windows ya instalado (o recién instalado en su prefijo)."""
    games = load_win_games()
    id_ = slug(name)
    base, n = id_, 2
    while any(g["id"] == id_ for g in games):
        id_, n = f"{base}-{n}", n + 1
    games.append({"id": id_, "name": name, "exe": str(exe),
                  "prefix": str(prefix or PREFIXES / id_), "steamid": cover_lookup(name)})
    save_win_games(games)
    return id_


def remove_windows_game(id_):
    save_win_games([g for g in load_win_games() if g["id"] != id_])


def run_windows_installer(name, installer):
    """Ejecuta el instalador en un prefijo nuevo; al terminar devuelve (prefijo, candidatos)."""
    prefix = PREFIXES / slug(name)
    prefix.mkdir(parents=True, exist_ok=True)
    before = set(exe_candidates(prefix / "drive_c", depth=8)) if (prefix / "drive_c").is_dir() else set()
    cmd = win_launch(installer, prefix)
    subprocess.run(cmd, cwd=str(Path(installer).parent), stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    drive = prefix / "drive_c"
    found = []
    for base in (drive / "Program Files", drive / "Program Files (x86)", drive / "Games", drive):
        if base.is_dir():
            depth = 8 if base != drive else 2
            found += [p for p in exe_candidates(base, depth) if p not in before and p not in found
                      and "windows" not in [x.lower() for x in p.parts]]
    return str(prefix), [str(p) for p in found[:8]]


# --------------------------------------------------------------- catálogo

def catalog():
    data = _read_json_file(CATALOG_DIR / "catalog.json")
    if not isinstance(data, dict) or not isinstance(data.get("games"), list):
        return []
    out = []
    for item in data["games"]:
        if not isinstance(item, dict):
            continue
        g = dict(item)
        kind, ref, gid = g.get("kind"), g.get("ref"), g.get("id")
        if not isinstance(gid, str) or not gid or "/" in gid or "\\" in gid or gid in (".", ".."):
            continue
        if kind == "steam":
            if not re.fullmatch(r"\d+", str(ref or "")):
                continue
            g["ref"] = str(ref)
            g["cover"] = f"{STEAM_CDN}/{g['ref']}/library_600x900.jpg"
            g["hero"] = f"{STEAM_CDN}/{g['ref']}/library_hero.jpg"
        elif kind == "flathub":
            g["cover"] = file_url(CATALOG_DIR / "art" / f"{gid}-cover.jpg")
            g["hero"] = file_url(CATALOG_DIR / "art" / f"{gid}-hero.jpg")
        else:
            continue
        out.append(g)
    return out


def flatpak_installed():
    try:
        r = subprocess.run(["flatpak", "list", "--app", "--columns=application"],
                           capture_output=True, text=True, timeout=20)
        return set(r.stdout.split())
    except (OSError, subprocess.SubprocessError):
        return set()


def steam_installed_ids():
    return {g["id"] for g in steam_games()}


def pending_games():
    """Juegos elegidos en el instalador (los de Steam se instalan desde Fotón)."""
    try:
        return [l.split("\t")[0] for l in PENDING_GAMES.read_text().splitlines() if l.strip()]
    except OSError:
        return []


def install_flatpak(ref, progress=None):
    """Instala un juego de Flathub para este usuario; avisa el avance (0..1)."""
    if not re.fullmatch(r"[A-Za-z][A-Za-z0-9_]*(\.[A-Za-z0-9_]+)+", str(ref or "")):
        raise RuntimeError("referencia de Flatpak inválida")
    subprocess.run(["flatpak", "remote-add", "--user", "--if-not-exists", "flathub",
                    "https://dl.flathub.org/repo/flathub.flatpakrepo"], capture_output=True)
    p = subprocess.Popen(["flatpak", "install", "--user", "-y", "--noninteractive", "flathub", ref],
                         stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    buf = b""
    while chunk := p.stdout.read1(4096):
        buf = (buf + chunk)[-2048:]
        found = re.findall(rb"(\d{1,3})%", buf)
        if found and progress:
            progress(min(100, int(found[-1])) / 100)
    if p.wait() != 0:
        raise RuntimeError(buf.decode(errors="ignore")[-300:])
    return ref


def install_steam(appid):
    """Abre el diálogo de instalación de Steam (Steam se encarga de Proton)."""
    root = steam_root()
    flatpak = root is not None and ".var/app/com.valvesoftware.Steam" in str(root)
    url = f"steam://install/{appid}"
    cmd = ["flatpak", "run", "com.valvesoftware.Steam", url] if flatpak else ["steam", url]
    subprocess.Popen(cmd, start_new_session=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


# ------------------------------------------------------------------ herramientas

MANGO_ENV = CONFIG / "environment.d" / "90-quantum-mangohud.conf"
MANGO_CONF = CONFIG / "MangoHud" / "MangoHud.conf"
MANGO_DEFAULT = """# Quantum Linux: FPS, CPU y GPU en una píldora con los colores de Quantum.
# Los FPS cambian de color: rojo (< 30), amarillo (30-60) y cian (60 o más).
# Mostrar u ocultar en el juego: Mayús derecha + F12
horizontal
hud_compact
legacy_layout=0
fps
fps_color_change
fps_value=30,60
fps_color=FF6B7A,FFB547,4FD8FF
gpu_stats
gpu_temp
cpu_stats
cpu_temp
ram
frametime=0
round_corners=14
background_color=0B0A12
background_alpha=0.78
font_size=20
text_color=E4E0EE
gpu_color=6A5CFF
cpu_color=B14DFF
ram_color=4FD8FF
gpu_text=GPU
cpu_text=CPU
position=top-left
offset_x=12
offset_y=12
toggle_hud=Shift_R+F12
"""
# la configuración anterior de Quantum (para actualizarla sin pisar una hecha a mano)
MANGO_OLD = "# Quantum Linux: FPS y uso de CPU/GPU en una línea discreta"


def gamemode_on():
    return (STATE / "gamemode").exists()


def set_gamemode(on):
    subprocess.Popen(["quantum-theme", "gamemode", "on" if on else "off"])


def fps_on():
    return MANGO_ENV.exists()


def set_fps(on):
    if on:
        MANGO_ENV.parent.mkdir(parents=True, exist_ok=True)
        MANGO_ENV.write_text("MANGOHUD=1\n")
        if not MANGO_CONF.exists() or MANGO_CONF.read_text().startswith(MANGO_OLD):
            MANGO_CONF.parent.mkdir(parents=True, exist_ok=True)
            MANGO_CONF.write_text(MANGO_DEFAULT)
    else:
        MANGO_ENV.unlink(missing_ok=True)


def compat_dir():
    root = steam_root() or (DATA / "Steam")
    return root / "compatibilitytools.d"


def proton_ge_installed():
    d = compat_dir()
    vers = sorted((p.name for p in d.glob("GE-Proton*") if p.is_dir()), reverse=True) if d.is_dir() else []
    return vers[0] if vers else ""


def proton_ge_latest():
    req = urllib.request.Request("https://api.github.com/repos/GloriousEggroll/proton-ge-custom/releases/latest",
                                 headers={"User-Agent": UA, "Accept": "application/vnd.github+json"})
    with urllib.request.urlopen(req, timeout=20) as r:
        rel = _read_json_response(r, 2 * 1024 * 1024)
    if not isinstance(rel, dict):
        raise RuntimeError("respuesta de GitHub inválida")
    tag = str(rel.get("tag_name") or "")
    assets = rel.get("assets") if isinstance(rel.get("assets"), list) else []
    tars = [a for a in assets if isinstance(a, dict) and str(a.get("name", "")).endswith(".tar.gz")]
    # la versión para PC (x86_64) se llama justo «<tag>.tar.gz»; hay otras para ARM
    asset = next((a for a in tars if a["name"] == f"{tag}.tar.gz"), None) \
        or next((a for a in tars if "aarch64" not in a["name"] and "arm" not in a["name"]), None)
    url = str((asset or {}).get("browser_download_url") or "")
    if not tag or not asset or not url.startswith("https://"):
        raise RuntimeError("no encontré la descarga de Proton-GE")
    return tag, url, _safe_int(asset.get("size"))


MAX_PROTON_DOWNLOAD = 1024 ** 3        # 1 GiB comprimido
MAX_PROTON_UNPACK = 4 * 1024 ** 3      # 4 GiB descomprimido
MAX_PROTON_FILE = 2 * 1024 ** 3        # 2 GiB por archivo


def install_proton_ge(progress=None):
    """Descarga e instala la última versión de Proton-GE para Steam."""
    tag, url, size = proton_ge_latest()
    # El tag viene de la red: jamás puede ser una ruta.
    if not re.fullmatch(r"[A-Za-z0-9._\-]+", tag) or ".." in tag or tag.startswith("."):
        raise RuntimeError("versión de Proton-GE inválida")
    d = compat_dir()
    if (d / tag).is_dir():
        return tag
    d.mkdir(parents=True, exist_ok=True)
    tmp = d / f".{tag}.tar.gz"
    try:
        req = urllib.request.Request(url, headers={"User-Agent": UA})
        with urllib.request.urlopen(req, timeout=60) as r, open(tmp, "wb") as f:
            total = _safe_int(r.headers.get("Content-Length") or size or 0)
            done = 0
            while chunk := r.read(1 << 18):
                done += len(chunk)
                if done > MAX_PROTON_DOWNLOAD:
                    raise RuntimeError("la descarga de Proton-GE es demasiado grande")
                f.write(chunk)
                if progress and total:
                    progress(done / total * 0.9)
        with tarfile.open(tmp) as t:
            members, unpacked = [], 0
            for m in t:
                if len(members) >= 200000:
                    raise RuntimeError("el paquete de Proton-GE tiene demasiados archivos")
                if m.isreg():
                    if m.size > MAX_PROTON_FILE:
                        raise RuntimeError("un archivo de Proton-GE es demasiado grande")
                    unpacked += m.size
                    if unpacked > MAX_PROTON_UNPACK:
                        raise RuntimeError("el paquete de Proton-GE es demasiado grande")
                elif not (m.isdir() or m.issym() or m.islnk()):
                    raise RuntimeError("el paquete de Proton-GE tiene elementos no permitidos")
                members.append(m)
            t.extractall(d, members=members, filter="data")
    finally:
        tmp.unlink(missing_ok=True)
    if progress:
        progress(1.0)
    return tag


def launch(g):
    env = dict(os.environ)
    if fps_on():
        env["MANGOHUD"] = "1"
    remember(g["key"])
    cmd = g["launch"]
    if cmd[0] == "gtk-launch" and not shutil.which("gtk-launch"):
        cmd = ["xdg-open", g["id"] + ".desktop"]
    # los de Windows arrancan desde su carpeta (muchos buscan ahí sus archivos)
    cwd = str(Path(g["exe"]).parent) if g.get("exe") else None
    subprocess.Popen(cmd, env=env, cwd=cwd, start_new_session=True,
                     stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
