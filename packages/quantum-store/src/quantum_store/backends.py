"""Fuentes de apps de Quantum Store: repos de Arch, Flathub y AUR.

Cada fuente devuelve elementos con la misma forma:
    {key, source, id, name, summary, icon, installed, version, badge}
`icon` es una URL (http…) o "theme:<nombre>" para íconos del tema del sistema.
"""
import json
import os
import re
import subprocess
import time
import urllib.parse
import urllib.request
from pathlib import Path
try:
    from quantum_i18n import _
except ImportError:          # sin el módulo de idiomas: en español
    def _(s):
        return s


CACHE = Path(os.environ.get("XDG_CACHE_HOME", Path.home() / ".cache")) / "quantum-store"
UA = "QuantumStore/1.0 (+https://github.com/quantum-linux)"
C_ENV = {**os.environ, "LANG": "C", "LC_ALL": "C"}
PKEXEC = ["pkexec", "--disable-internal-agent"]


def run(cmd, timeout=60):
    try:
        out = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout, env=C_ENV)
        return out.stdout
    except (OSError, subprocess.SubprocessError):
        return ""


def http_json(url, data=None, ttl=3600, cache_name=None):
    """GET/POST JSON con caché en disco (ttl en segundos), con tope de tamaño y robusta a caché corrupta."""
    path = CACHE / "http" / cache_name if cache_name else None
    limit = 4 * 1024 * 1024

    def read_cache():
        if not path or not path.exists():
            return None
        try:
            if path.stat().st_size > limit:
                return None
            return json.loads(path.read_text())
        except (OSError, ValueError):
            return None

    if path and path.exists() and time.time() - path.stat().st_mtime < ttl:
        cached_obj = read_cache()
        if cached_obj is not None:
            return cached_obj
    body = json.dumps(data).encode() if data is not None else None
    req = urllib.request.Request(url, data=body, headers={"User-Agent": UA, "Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=20) as r:
            raw = r.read(limit + 1)
        if len(raw) > limit:
            raise ValueError("respuesta JSON demasiado grande")
        obj = json.loads(raw.decode("utf-8"))
    except (OSError, ValueError):
        # sin internet: se usa la copia vieja si existe (aunque esté corrupta, no se propaga)
        old = read_cache()
        if old is not None:
            return old
        raise
    if path:
        try:
            path.parent.mkdir(parents=True, exist_ok=True)
            tmp = path.with_name(f".{path.name}.{os.getpid()}.tmp")
            tmp.write_text(json.dumps(obj))
            tmp.replace(path)
        except OSError:
            pass
    return obj


def safe_name(s):
    return re.sub(r"[^A-Za-z0-9._-]", "_", s)


def _safe_int(v, default=0):
    try:
        return int(v)
    except (TypeError, ValueError):
        return default


def _safe_float(v, default=0.0):
    try:
        return float(v)
    except (TypeError, ValueError):
        return default


def item(source, id_, name, summary="", icon="", installed=False, version="", badge=""):
    return {"key": f"{source}:{id_}", "source": source, "id": id_, "name": name or id_,
            "summary": summary or "", "icon": icon or "theme:package-x-generic",
            "installed": bool(installed), "version": version or "", "badge": badge}


# ------------------------------------------------------------------ Arch

class Arch:
    label = _("Arch")

    def installed(self):
        return set(run(["pacman", "-Qq"]).split())

    def search(self, q, limit=40):
        out = run(["pacman", "-Ss", "--", q])
        inst = self.installed()
        res, lines = [], out.splitlines()
        for i in range(0, len(lines) - 1, 2):
            head, desc = lines[i], lines[i + 1].strip()
            m = re.match(r"(\S+)/(\S+) (\S+)", head)
            if not m:
                continue
            repo, name, ver = m.groups()
            if repo not in ("core", "extra", "multilib"):
                continue
            res.append(item("arch", name, name, desc, f"theme:{name}", name in inst, ver, repo))
        # primero las coincidencias exactas o que empiezan igual
        ql = q.lower()
        res.sort(key=lambda x: (x["id"] != ql, not x["id"].startswith(ql), len(x["id"])))
        return res[:limit]

    def details(self, id_):
        info = {}
        key = None
        for line in run(["pacman", "-Si", "--", id_]).splitlines():
            if ":" in line and not line.startswith(" "):
                key, val = line.split(":", 1)
                key = key.strip()
                info[key] = val.strip()
            elif key:
                info[key] += " " + line.strip()
        inst = id_ in self.installed()
        return {**item("arch", id_, id_, info.get("Description", ""), f"theme:{id_}", inst,
                       info.get("Version", ""), info.get("Repository", "")),
                "description": info.get("Description", ""),
                "facts": [[_("Repositorio"), info.get("Repository", "")], [_("Versión"), info.get("Version", "")],
                          [_("Tamaño"), info.get("Installed Size", "")], [_("Licencia"), info.get("Licenses", "")],
                          [_("Web"), info.get("URL", "")]],
                "screenshots": []}

    def install_cmd(self, id_):
        # Primero solo la app con la lista de paquetes que ya tiene el sistema («-S» sin «-y»: no es una
        # actualización parcial, todo queda coherente). Si esa versión ya no está en los servidores, falla y
        # recién ahí se actualiza todo con -Syu (lo seguro en Arch). Antes siempre era -Syu: instalar una app
        # actualizaba el sistema entero y podía tardar varios minutos.
        return [*PKEXEC, "sh", "-c", 'pacman -S --needed --noconfirm -- "$1" || pacman -Syu --needed --noconfirm -- "$1"', "sh", id_]

    def remove_cmd(self, id_):
        return [*PKEXEC, "pacman", "-Rns", "--noconfirm", "--", id_, *addons(id_)]


def addons(id_, installed=None):
    """Paquetes de idioma de la app (firefox-i18n-es-cl, thunderbird-i18n-es-es, libreoffice-fresh-es…), que
    dependen de ella: sin quitarlos junto con la app, pacman se niega («breaks dependency»)."""
    if installed is None:
        try:
            installed = subprocess.run(["pacman", "-Qq"], capture_output=True, text=True, timeout=20).stdout.split()
        except (OSError, subprocess.SubprocessError):
            return []
    pre = re.escape(id_)
    pat = re.compile(rf"^{pre}-(i18n|langpack|l10n|lang)-[\w-]+$|^{pre}-(es|pt|en)(-[a-z]+)?$")
    return [p for p in installed if p != id_ and pat.match(p)]


# ---------------------------------------------------------------- Flathub

class Flathub:
    label = _("Flathub")
    API = "https://flathub.org/api/v2"

    def installed(self):
        return set(run(["flatpak", "list", "--app", "--columns=application"]).split())

    def deployments(self, strict=False):
        cmd = ["flatpak", "list", "--app", "--columns=application,installation,ref,name,version"]
        try:
            listing = subprocess.run(cmd, capture_output=True, text=True, timeout=10, env=C_ENV, check=True).stdout
        except (OSError, subprocess.SubprocessError) as exc:
            if strict:
                raise RuntimeError(_("No se pudo consultar dónde está instalada la app de Flatpak.")) from exc
            return []
        deployments = []
        for line in listing.splitlines():
            id_, scope, ref, name, version = (line.split("\t") + [""] * 5)[:5]
            if id_ and scope and ref:
                deployments.append((id_, scope, ref, name, version))
        # Flatpak prefiere la copia del usuario al abrir una app con el mismo ID.
        return sorted(deployments, key=lambda row: row[1] != "user")

    def _from_hit(self, h, inst):
        return item("flathub", h["app_id"], h.get("name"), h.get("summary"), h.get("icon"),
                    h["app_id"] in inst, badge=_("Flathub"))

    def search(self, q, limit=40):
        d = http_json(f"{self.API}/search", {"query": q}, ttl=1800, cache_name=f"fh-search-{safe_name(q)}.json")
        inst = self.installed()
        hits = d.get("hits", []) if isinstance(d, dict) else []
        if not isinstance(hits, list):
            hits = []
        return [self._from_hit(h, inst) for h in hits[:limit]
                if isinstance(h, dict) and h.get("app_id") and h.get("type", "desktop-application") != "runtime"]

    def collection(self, name, limit=18, installed=None):
        d = http_json(f"{self.API}/collection/{name}?page=1&per_page={limit}", ttl=6 * 3600,
                      cache_name=f"fh-{safe_name(name)}.json")
        inst = self.installed() if installed is None else installed
        hits = d.get("hits", []) if isinstance(d, dict) else []
        if not isinstance(hits, list):
            hits = []
        return [self._from_hit(h, inst) for h in hits if isinstance(h, dict) and h.get("app_id")]

    def details(self, id_, installed=None):
        if installed is None:
            installed = {app: (name, version) for app, _scope, _ref, name, version in reversed(self.deployments())}
        local_name, local_version = installed.get(id_, ("", ""))
        try:
            d = http_json(f"{self.API}/appstream/{id_}", ttl=6 * 3600, cache_name=f"fh-app-{safe_name(id_)}.json")
        except (OSError, ValueError):
            if id_ not in installed:
                raise
            d = {}
        if not isinstance(d, dict):
            d = {}
        shots = []
        for s in (d.get("screenshots", []) or [])[:6]:
            if not isinstance(s, dict):
                continue
            sizes = [z for z in (s.get("sizes", []) or []) if isinstance(z, dict) and z.get("src")]
            # la más cercana a 750 px de ancho (nítida y liviana)
            sizes.sort(key=lambda z: abs(_safe_int(z.get("width")) - 750))
            if sizes:
                shots.append(sizes[0]["src"])
        raw_desc = d.get("description", "")
        if not isinstance(raw_desc, str):
            raw_desc = str(raw_desc or "")
        # Acotar antes del regex: `<[^>]+>` con '<' repetidos es cuadratico (ReDoS).
        desc = re.sub(r"<[^>]{0,512}>", " ", raw_desc[:8000])
        desc = re.sub(r"\s+", " ", desc).strip()[:8000]
        rels = d.get("releases") or [{}]
        rel = rels[0] if isinstance(rels, list) and rels and isinstance(rels[0], dict) else {}
        return {**item("flathub", id_, d.get("name") or local_name, d.get("summary"),
                       d.get("icon") or f"theme:{id_}", id_ in installed,
                       local_version or rel.get("version", ""), _("Flathub")),
                "description": desc,
                "facts": [[_("Desarrollador"), d.get("developer_name", "")], [_("Versión"), rel.get("version", "")],
                          [_("Licencia"), d.get("project_license", "")], [_("Fuente"), _("Flathub")]],
                "screenshots": shots}

    def install_cmd(self, id_):
        return ["flatpak", "install", "--system", "-y", "flathub", id_]

    def remove_cmd(self, id_):
        for app, scope, ref, _name, _version in self.deployments(strict=True):
            if app == id_:
                flag = f"--{scope}" if scope in ("user", "system") else f"--installation={scope}"
                return ["flatpak", "uninstall", flag, "--noninteractive", "-y", "--app", "--", ref]
        raise RuntimeError(_("La app ya no está instalada en Flatpak."))

    def launch_cmd(self, id_):
        return ["flatpak", "run", id_]


# -------------------------------------------------------------------- AUR

class Aur:
    label = "AUR"
    API = "https://aur.archlinux.org/rpc/v5"

    def installed(self):
        return set(run(["pacman", "-Qmq"]).split())

    def search(self, q, limit=30):
        if len(q) < 2:
            return []
        d = http_json(f"{self.API}/search/{urllib.parse.quote(q)}?by=name-desc", ttl=1800,
                      cache_name=f"aur-{safe_name(q)}.json")
        inst = self.installed()
        results = d.get("results", []) if isinstance(d, dict) else []
        if not isinstance(results, list):
            results = []
        rs = sorted((r for r in results if isinstance(r, dict) and r.get("Name")),
                    key=lambda r: -_safe_float(r.get("Popularity")))[:limit]
        return [item("aur", r["Name"], r["Name"], r.get("Description"), f"theme:{r['Name']}",
                     r["Name"] in inst, r.get("Version"), _("Comunidad")) for r in rs]

    def details(self, id_):
        d = http_json(f"{self.API}/info?arg[]={urllib.parse.quote(id_)}", ttl=1800, cache_name=f"aur-info-{safe_name(id_)}.json")
        r = (d.get("results") or [{}])[0]
        return {**item("aur", id_, id_, r.get("Description"), f"theme:{id_}", id_ in self.installed(),
                       r.get("Version"), _("Comunidad")),
                "description": r.get("Description", ""),
                "facts": [[_("Mantenedor"), r.get("Maintainer") or _("Sin mantenedor")], [_("Votos"), str(r.get("NumVotes", ""))],
                          [_("Versión"), r.get("Version", "")],
                          [_("Desactualizado"), _("Sí") if r.get("OutOfDate") else _("No")], [_("Web"), r.get("URL") or ""]],
                "warning": _("Este paquete lo publica la comunidad en AUR: no está revisado por Arch. "
                           "Se compila en tu PC y puede tardar varios minutos."),
                "screenshots": []}

    def install_cmd(self, id_):
        # yay compila con makepkg como usuario y usa pkexec solo para instalar
        return ["yay", "-S", "--noconfirm", "--answerdiff", "None", "--answerclean", "None",
                "--removemake", "--sudo", "pkexec", "--sudoflags=--disable-internal-agent", "--", id_]

    def remove_cmd(self, id_):
        return Arch().remove_cmd(id_)


SOURCES = {"arch": Arch(), "flathub": Flathub(), "aur": Aur()}
