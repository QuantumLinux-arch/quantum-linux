"""Ayudante de Quarki (el asistente de Quantum Shell): busca, instala y desinstala apps con
las mismas fuentes que Quantum Store, y responde en JSON para que el shell lo muestre.

  python3 -m quantum_store.quarki search "minecraft"     → la mejor opción y alternativas
  python3 -m quantum_store.quarki owner firefox.desktop  → de qué paquete es una app (para desinstalar)
  python3 -m quantum_store.quarki launch flathub com.spotify.Client
  python3 -m quantum_store.quarki games                 → los juegos instalados (los mismos que muestra Fotón)
  python3 -m quantum_store.quarki ai-status MODELO      → código 0 si el modelo está disponible
  python3 -m quantum_store.quarki ai-install MODELO     → instala y emite progreso en líneas JSON
"""
import json
import os
import re
import shutil
import signal
import subprocess
import sys
import time
import unicodedata
from urllib.error import HTTPError
from urllib.request import ProxyHandler, Request, build_opener, urlopen

from .backends import Arch, Aur, Flathub, PKEXEC, http_json, run
try:
    from quantum_i18n import _
except ImportError:          # sin el módulo de idiomas: en español
    def _(s):
        return s


# Lo que sostiene el escritorio: Quarki no lo desinstala aunque se lo pidan
PROTECTED = re.compile(r"^(quantum-.*|base|base-devel|linux(-zen|-lts)?(-headers)?|linux-firmware.*|systemd.*|glibc|pacman|"
                       r"wayfire.*|quickshell.*|pipewire.*|wireplumber|networkmanager|sddm|mesa|vulkan-.*|polkit|sudo|"
                       r"grub|snapper|btrfs-progs|flatpak|kitty|python|python-pyqt6|qt6-.*|xdg-.*|dbus.*|matugen)$")

LIBRARY = re.compile(r"^(lib|python-|perl-|ruby-|haskell-|lua-|nodejs-|rust-|go-|ttf-|otf-|texlive-)|(-docs?|-devel|-headers|-data|-common)$")


def norm(s):
    s = unicodedata.normalize("NFD", s or "")
    return re.sub(r"[^a-z0-9]+", " ", "".join(c for c in s if unicodedata.category(c) != "Mn").lower()).strip()


def score(it, q):
    """0 = es exactamente eso … 4 = parecido; menos es mejor."""
    name, iid = norm(it["name"]), it["id"].lower()
    last = iid.split(".")[-1]
    qs = q.replace(" ", "")
    if name == q or name.replace(" ", "") == qs or iid == qs or last == qs:
        return 0
    if name.startswith(q) or iid.startswith(qs) or last.startswith(qs):
        return 1
    if q in name or qs in iid:
        return 2
    return 4


def search(q):
    qn = norm(q)
    found = []
    for i, it in enumerate(Arch().search(q, limit=25)):
        if LIBRARY.search(it["id"]):
            continue
        found.append((score(it, qn), 0, i, it))
    try:
        for i, it in enumerate(Flathub().search(q, limit=12)):
            # Flathub ya ordena por relevancia: se respeta ese orden dentro del mismo puntaje
            found.append((min(score(it, qn), 3), 1, i, it))
    except Exception:
        pass   # sin internet: solo lo de Arch (pacman tiene su lista local)
    # las parecidas solo si comparten alguna palabra con lo pedido (Flathub a veces devuelve cualquier cosa)
    words = [w for w in qn.split() if len(w) >= 3]
    def related(it):
        text = norm(it["name"] + " " + it["id"].replace(".", " ") + " " + it.get("summary", ""))
        return any(w in text for w in words)
    good = [f for f in found if f[0] <= 2 or (f[0] == 3 and related(f[3]))]
    if not good:
        try:
            # del AUR solo lo que se llama igual (con o sin -bin/-git); lo demás, como «¿es alguno de estos?»
            qs = qn.replace(" ", "-")
            for i, it in enumerate(Aur().search(q, limit=8)):
                same = it["id"].lower() in (qs, qs + "-bin", qs + "-git", qs + "-appimage", qn.replace(" ", ""))
                if same:
                    good.append((1, 2, i, it))
                elif score(it, qn) <= 2:
                    good.append((3, 2, i, it))
        except Exception:
            pass
    good.sort(key=lambda f: (f[0], f[1], f[2]))
    # nombre bonito para los paquetes de Arch: el de Flathub si es la misma app, o con mayúscula
    pretty = {norm(f[3]["name"]).replace(" ", ""): f[3]["name"] for f in good if f[3]["source"] == "flathub"}
    out = []
    for s, _a, _b, it in good[:4]:
        if it["source"] != "flathub":
            key = it["id"].lower().replace("-", "")
            it = dict(it, name=pretty.get(key) or it["name"][:1].upper() + it["name"][1:])
        src = it["source"]
        back = {"arch": Arch, "flathub": Flathub, "aur": Aur}[src]()
        it = dict(it, exact=s == 0, weak=s >= 3, install=back.install_cmd(it["id"]),
                  sourceLabel={"arch": _("Arch Linux"), "flathub": _("Flathub"), "aur": _("AUR (comunidad)")}[src])
        if src == "aur":
            it["warning"] = _("Lo publica la comunidad y se compila en tu PC: puede tardar varios minutos.")
        out.append(it)
    if out:
        out[0]["size"] = size_of(out[0])
    return out


def human(n):
    n = float(n)
    for u in ("B", "KB", "MB", "GB"):
        if n < 1024 or u == "GB":
            return f"{n:.0f} {u}" if u in ("B", "KB") else f"{n:.1f} {u}".replace(".", ",")
        n /= 1024


def size_of(it):
    try:
        if it["source"] == "arch":
            m = re.search(r"^Download Size\s*:\s*([\d.]+)\s*(\w+)", run(["pacman", "-Si", "--", it["id"]]), re.M)
            if not m:
                return ""
            mult = {"B": 1, "KiB": 1024, "MiB": 1024 ** 2, "GiB": 1024 ** 3}.get(m.group(2), 1)
            return human(float(m.group(1)) * mult)
        if it["source"] == "flathub":
            d = http_json(f"{Flathub.API}/summary/{it['id']}", ttl=6 * 3600, cache_name=f"fh-sum-{re.sub(r'[^A-Za-z0-9._-]', '_', it['id'])}.json")
            n = d.get("download_size") or d.get("installed_size")
            return human(n) if n else ""
    except Exception:
        pass
    return ""


def owner(desktop_id):
    """De qué paquete viene una app del menú (para desinstalarla)."""
    did = desktop_id if desktop_id.endswith(".desktop") else desktop_id + ".desktop"
    app = did[:-8]
    flat = run(["flatpak", "list", "--app", "--columns=application,name"])
    for line in flat.splitlines():
        parts = line.split("\t")
        if parts and parts[0] == app:
            return {"source": "flathub", "id": app, "name": parts[1] if len(parts) > 1 else app,
                    "remove": Flathub().remove_cmd(app)}
    for d in (os.path.expanduser("~/.local/share/applications"), "/usr/share/applications", "/usr/local/share/applications"):
        path = os.path.join(d, did)
        if os.path.exists(path):
            pkg = run(["pacman", "-Qqo", path]).strip()
            if not pkg:
                return {"error": "manual", "path": path}
            if PROTECTED.match(pkg):
                return {"error": "protected", "id": pkg}
            info = run(["pacman", "-Qi", pkg])
            req = re.search(r"^Required By\s*:\s*(.+)$", info, re.M)
            req = [] if not req or req.group(1).strip() == "None" else req.group(1).split()
            src = "aur" if pkg in Aur().installed() else "arch"
            return {"source": src, "id": pkg, "name": pkg, "requiredBy": req[:5],
                    "remove": ["pkexec", "pacman", "-Rns", "--noconfirm", pkg]}
    return {"error": "notfound"}


def launch(src, id_):
    if not id_ or str(id_).startswith("-"):
        return 1
    if src == "flathub":
        cmd = ["flatpak", "run", id_]
    else:
        desk = [l for l in run(["pacman", "-Qlq", "--", id_]).splitlines() if re.match(r"/usr/share/applications/.*\.desktop$", l)]
        if not desk:
            return 1
        cmd = ["gtk-launch", os.path.basename(desk[0])]
    subprocess.Popen(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)
    return 0


def games():
    """Los juegos que ve Fotón (Steam, Heroic, los instalados y los de Windows), sin internet."""
    sys.path.insert(0, os.environ.get("QUANTUM_FOTON_SRC") or "/usr/lib/quantum-foton")
    try:
        from foton.library import all_games
        found = all_games(lookup=False)
    except Exception as e:      # sin Fotón o con algo raro en una biblioteca: lista vacía
        print(f"quarki: no pude leer los juegos ({e})", file=sys.stderr)
        return []
    return [{"name": g["name"], "source": g["source"], "launch": g["launch"]} for g in found if g.get("launch")]


OLLAMA_LOCAL = "http://127.0.0.1:11434"
OLLAMA_HOST = (os.environ.get("QUANTUM_OLLAMA_HOST") or OLLAMA_LOCAL).rstrip("/")
OLLAMA_HTTP = build_opener(ProxyHandler({}))
PULL_IDLE_SECONDS = 60


def ollama_models():
    """Devuelve los modelos de un servicio disponible, o None si no responde."""
    try:
        with OLLAMA_HTTP.open(OLLAMA_HOST + "/api/tags", timeout=2) as response:
            return {model["name"] for model in json.load(response)["models"]}
    except (OSError, ValueError, KeyError, TypeError):
        return None


def model_present(model, models):
    # Ollama incluye la etiqueta «latest» cuando se pide el nombre sin etiqueta.
    tag = model if ":" in model.rsplit("/", 1)[-1] else model + ":latest"
    return models is not None and (model in models or tag in models)


def ai_event(**event):
    print(json.dumps(event, ensure_ascii=False), flush=True)


def ai_command(command, failure):
    result = subprocess.run([*PKEXEC, *command], capture_output=True, text=True, errors="replace")
    if result.returncode:
        raise RuntimeError(failure + " " + result.stderr.strip())


def new_pull_bytes(event, layers):
    digest, completed = event.get("digest"), event.get("completed")
    if not digest or not isinstance(completed, int) or completed < 0:
        return 0
    previous = layers.get(digest, completed)
    layers[digest] = max(previous, completed)
    return max(0, completed - previous)


def pull_model(model):
    request = Request(OLLAMA_HOST + "/api/pull", json.dumps({"model": model, "stream": True}).encode(),
                      {"Content-Type": "application/json"})

    def stalled(_signum, _frame):
        raise RuntimeError(_("La descarga lleva 60 segundos sin avanzar. Revisa tu conexión y reintenta."))

    # El plazo mide avance real, incluso si Ollama sigue enviando el mismo progreso.
    previous_handler = signal.signal(signal.SIGALRM, stalled)
    signal.setitimer(signal.ITIMER_REAL, PULL_IDLE_SECONDS)
    layers, downloaded, last_message = {}, 0, ""
    try:
        with OLLAMA_HTTP.open(request) as response:
            for line in response:
                event = json.loads(line)
                if event.get("error"):
                    raise RuntimeError(event["error"])
                status = event.get("status", "")
                if status == "success":
                    return
                added = new_pull_bytes(event, layers)
                if added:
                    signal.setitimer(signal.ITIMER_REAL, PULL_IDLE_SECONDS)
                    downloaded += added
                if status == "pulling manifest":
                    message = _("Conectando con el servidor de modelos…")
                elif status.startswith("pulling "):
                    message = _("Descargando el modelo… {0} MB").format(downloaded // (1024 * 1024))
                elif status == "verifying sha256 digest":
                    message = _("Verificando el modelo…")
                elif status in ("writing manifest", "removing any unused layers"):
                    message = _("Preparando el modelo…")
                else:
                    continue
                if message != last_message:
                    ai_event(message=message)
                    last_message = message
        raise RuntimeError(_("Ollama cerró la descarga antes de terminar."))
    except HTTPError as exc:
        with exc:
            try:
                detail = json.loads(exc.read(8192)).get("error")
            except ValueError:
                detail = None
        raise RuntimeError(detail or f"HTTP {exc.code}: {exc.reason}") from exc
    finally:
        signal.setitimer(signal.ITIMER_REAL, 0)
        signal.signal(signal.SIGALRM, previous_handler)


def install_ai(model):
    try:
        models = ollama_models()
        if model_present(model, models):
            return 0
        ai_event(message=_("Conectando con el servidor de modelos…"))
        try:
            with urlopen("https://huggingface.co/" if model.startswith("shade-") else "https://registry.ollama.ai/v2/", timeout=8):
                pass
        except HTTPError as exc:
            exc.close()  # El registro puede pedir autenticación y aun así ser accesible.
        except OSError as exc:
            raise RuntimeError(_("No se pudo conectar con el servidor de modelos. Revisa tu conexión a internet.") +
                               f" ({exc})") from exc

        if models is None and OLLAMA_HOST == OLLAMA_LOCAL:
            if not shutil.which("ollama"):
                ai_event(message=_("Instalando Ollama… Confirma la autorización si te la pide."))
                ai_command(["timeout", "180s", "pacman", "-S", "--needed", "--noconfirm", "ollama"],
                           _("No se pudo instalar el paquete de Ollama."))
            ai_event(message=_("Iniciando Ollama… Confirma la autorización si te la pide."))
            ai_command(["timeout", "15s", "systemctl", "enable", "--now", "--no-block", "ollama.service"],
                       _("No se pudo activar el servicio de Ollama."))
            deadline = time.monotonic() + 15
            while models is None and time.monotonic() < deadline:
                models = ollama_models()
                if models is None:
                    time.sleep(0.5)
        if models is None:
            raise RuntimeError(_("El servicio de Ollama no responde."))
        if not model_present(model, models):
            if model.startswith("shade-"):
                # los modelos de Shade están en Hugging Face; se descargan y quedan con su nombre corto
                origen = f"hf.co/{os.environ.get('SHADE_HF', 'quantumlinux')}/{model}-GGUF:Q4_K_M"
                pull_model(origen)
                urlopen(Request(OLLAMA_HOST + "/api/copy", json.dumps({"source": origen, "destination": model}).encode(),
                                {"Content-Type": "application/json"}), timeout=60).read()
            else:
                pull_model(model)
    except (OSError, ValueError, RuntimeError) as exc:
        error = " ".join(str(exc).split())[:400]
    else:
        error = _("El modelo todavía no aparece en la lista de Ollama.")
    if model_present(model, ollama_models()):
        return 0
    ai_event(error=error)
    return 1


def main(argv):
    if len(argv) >= 2 and argv[0] == "search":
        print(json.dumps(search(" ".join(argv[1:])), ensure_ascii=False))
    elif len(argv) == 2 and argv[0] == "owner":
        print(json.dumps(owner(argv[1]), ensure_ascii=False))
    elif argv == ["games"]:
        print(json.dumps(games(), ensure_ascii=False))
    elif len(argv) == 3 and argv[0] == "launch":
        return launch(argv[1], argv[2])
    elif len(argv) == 2 and argv[0] == "ai-status":
        return 0 if model_present(argv[1], ollama_models()) else 1
    elif len(argv) == 2 and argv[0] == "ai-install":
        return install_ai(argv[1])
    else:
        print(__doc__.strip(), file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
