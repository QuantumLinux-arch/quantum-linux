#!/usr/bin/env python3
"""Verificación de los fixes de Quantum Linux.

Modos:
  --mode baseline --base-dir <repo-real>   espera que los fallos SE REPRODUZCAN en los paquetes oficiales
  --mode fixed --root <prefijo>            espera que los fallos estén CORREGIDOS (árbol extraído o / instalado)

Cada prueba se ejecuta en un subproceso aislado para no mezclar imports de PyQt6/módulos.
Devuelve 0 si todas las comprobaciones del modo esperado se cumplen.
"""
from __future__ import annotations

import argparse
import importlib.util
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import threading
import time
import urllib.error
import zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
DEFAULT_MANIFEST = HERE.parent / "phases.json"
DEFAULT_BASE = HERE.parent.parent.parent / "Quantum Linux - Log" / "repo-real"


def load_manifest() -> dict:
    p = Path(os.environ.get("QUANTUM_FIXES_JSON", str(DEFAULT_MANIFEST)))
    return json.loads(p.read_text(encoding="utf-8"))


class Checker:
    def __init__(self):
        self.ok = True
        self.total = 0

    def check(self, name: str, cond: bool, detail: str = "") -> None:
        self.total += 1
        if not cond:
            self.ok = False
        print(f"  [{'PASS' if cond else 'FAIL'}] {name}" + (f" — {detail}" if detail else ""), flush=True)


# --------------------------------------------------------------------------- store
def t_store_launch(chk: Checker, root: Path, baseline: bool) -> None:
    tmp = Path(tempfile.mkdtemp(prefix="qfix-store-"))
    pwn = tmp / "pwned"
    os.environ["QT_QPA_PLATFORM"] = "offscreen"
    os.environ["XDG_CACHE_HOME"] = str(tmp / "cache")
    os.environ["XDG_STATE_HOME"] = str(tmp / "state")
    os.environ["XDG_CONFIG_HOME"] = str(tmp / "config")
    sys.path.insert(0, str(root / "usr/lib/quantum-store"))
    from PyQt6.QtGui import QGuiApplication
    import quantum_store.app as sapp

    app = QGuiApplication([])
    st = sapp.Store()
    st.launch(f"arch:noexiste; touch {pwn}; pacman -Qlq x")
    t0 = time.time()
    while time.time() - t0 < 4 and not pwn.exists():
        app.processEvents()
        time.sleep(0.05)
    executed = pwn.exists()
    chk.check("launch_no_ejecuta_shell", executed if baseline else not executed,
              f"payload_ejecutado={executed}")
    shutil.rmtree(tmp, ignore_errors=True)


def t_store_http_json(chk: Checker, root: Path, baseline: bool) -> None:
    tmp = Path(tempfile.mkdtemp(prefix="qfix-http-"))
    os.environ["XDG_CACHE_HOME"] = str(tmp / "cache")
    sys.path.insert(0, str(root / "usr/lib/quantum-store"))
    import quantum_store.backends as B
    import http.server
    import socketserver

    class Server(socketserver.ThreadingMixIn, http.server.HTTPServer):
        daemon_threads = True

    big = b'{"pad":"' + b"a" * (5 * 1024 * 1024) + b'"}'

    class H(http.server.BaseHTTPRequestHandler):
        def log_message(self, *a):
            pass

        def do_GET(self):
            self.send_response(200)
            self.send_header("Content-Length", str(len(big)))
            self.end_headers()
            try:
                self.wfile.write(big)
            except OSError:
                pass

    srv = Server(("127.0.0.1", 0), H)
    th = threading.Thread(target=srv.serve_forever, daemon=True)
    th.start()
    B.CACHE = tmp / "http-cache"
    got_big = False
    big_err = ""
    try:
        obj = B.http_json(f"http://127.0.0.1:{srv.server_address[1]}/big.json")
        got_big = isinstance(obj, dict)
    except Exception as exc:  # noqa: BLE001
        big_err = f"{type(exc).__name__}: {exc}"
    srv.shutdown()
    srv.server_close()
    # baseline: se traga y parsea 5 MiB; fixed: ValueError por tope de 4 MiB
    chk.check("http_json_tope_4MiB", got_big if baseline else (not got_big),
              f"aceptado={got_big} {big_err}".strip())

    # caché corrupta sin red: baseline revienta con JSONDecodeError; fixed eleva el error de red (OSError)
    B.CACHE = tmp / "corrupt-cache"
    cp = B.CACHE / "http" / "x.json"
    cp.parent.mkdir(parents=True)
    cp.write_text("{no json")
    err = None
    try:
        B.http_json("http://127.0.0.1:9/no", ttl=999, cache_name="x.json")
    except Exception as exc:  # noqa: BLE001
        err = exc
    is_json_error = isinstance(err, json.JSONDecodeError)
    is_net_error = isinstance(err, OSError) and not is_json_error
    chk.check("http_json_cache_corrupta", is_json_error if baseline else is_net_error,
              f"excepcion={type(err).__name__ if err else None}")
    shutil.rmtree(tmp, ignore_errors=True)


# --------------------------------------------------------------------------- cursors
def t_cursors_zipbomb(chk: Checker, root: Path, baseline: bool) -> None:
    script = root / "usr/bin/quantum-cursors"
    tmp = Path(tempfile.mkdtemp(prefix="qfix-cursors-"))
    try:
        # 1) tema legítimo pequeño: debe funcionar en ambos modos
        okzip = tmp / "ok.zip"
        with zipfile.ZipFile(okzip, "w", zipfile.ZIP_DEFLATED) as z:
            z.writestr("Tema/cursors/left_ptr", b"Xcur" + b"\x00" * 100)
            z.writestr("Tema/index.theme", "[Icon Theme]\nName=Tema\n")
        env_ok = {"PATH": "/usr/bin:/bin", "HOME": str(tmp / "home-ok"),
                  "XDG_DATA_HOME": str(tmp / "data-ok"), "XDG_CACHE_HOME": str(tmp / "cache-ok")}
        r = subprocess.run([sys.executable, str(script), "install", str(okzip)], env=env_ok,
                           capture_output=True, text=True, timeout=30)
        installed_ok = (tmp / "data-ok/icons/Tema/cursors/left_ptr").is_file()
        chk.check("tema_valido_se_instala", r.returncode == 0 and installed_ok,
                  f"rc={r.returncode} instalado={installed_ok} {(r.stderr or r.stdout).strip()[:100]}")

        # 2) zip bomb de 160 MiB declarados: baseline lo extrae, fixed lo rechaza
        bomb = tmp / "bomba.zip"
        with zipfile.ZipFile(bomb, "w", zipfile.ZIP_DEFLATED) as z:
            z.writestr("Tema/cursors/left_ptr", b"Xcur" + b"\x00" * 100)
            with z.open("Tema/relleno.bin", "w") as f:
                chunk = b"\x00" * (1024 * 1024)
                for _ in range(160):
                    f.write(chunk)
        env_b = {"PATH": "/usr/bin:/bin", "HOME": str(tmp / "home-b"),
                 "XDG_DATA_HOME": str(tmp / "data-b"), "XDG_CACHE_HOME": str(tmp / "cache-b")}
        r = subprocess.run([sys.executable, str(script), "install", str(bomb)], env=env_b,
                           capture_output=True, text=True, timeout=120)
        data = tmp / "data-b"
        installed = sum(p.stat().st_size for p in data.rglob("*") if p.is_file()) if data.exists() else 0
        if baseline:
            good = r.returncode == 0 and installed > 100 * 1024 * 1024
        else:
            good = r.returncode != 0 and installed == 0
        chk.check("zip_bomb_rechazada" if not baseline else "zip_bomb_reproduce", good,
                  f"rc={r.returncode} instalado={installed} zip={bomb.stat().st_size}B "
                  f"msg={(r.stderr or r.stdout).strip()[:120]}")

        # 3) quantum-theme: un ajuste de teclado con saltos de línea no debe poder
        # inyectar una sección [autostart] en el wayfire.ini generado, y un acento
        # no hexadecimal no debe tumbar la paleta con una excepción.
        theme_script = root / "usr/bin/quantum-theme"
        if theme_script.is_file():
            snippet = """
import json, os
from importlib.machinery import SourceFileLoader
import importlib.util
from pathlib import Path
os.environ["XDG_CONFIG_HOME"] = __CFG__
os.environ["XDG_STATE_HOME"] = __STATE__
os.environ["XDG_DATA_HOME"] = __DATA__
os.environ["HOME"] = __HOME__
os.environ["QUANTUM_SHARE"] = __SHARE__
os.environ["QUANTUM_WAYFIRE_PC"] = "/nonexistent/wayfire.pc"
loader = SourceFileLoader("qtheme", __SCRIPT__)
spec = importlib.util.spec_from_loader("qtheme", loader)
mod = importlib.util.module_from_spec(spec)
loader.exec_module(mod)
cfgq = Path(__CFG__) / "quantum"
cfgq.mkdir(parents=True, exist_ok=True)
payload = "latam\\n[autostart]\\nautostart0 = touch /tmp/pwn\\n[core]"
(cfgq / "settings.json").write_text(json.dumps({"keyboard": {"layout": payload, "variant": "", "options": "grp:alt_shift_toggle"}}))
s = mod.load_settings()
mode, c, dyn = mod.palette(s)
mod.write_wayfire(c, s)
out = (mod.STATE / "wayfire.ini").read_text()
print("INJECTED" if "autostart0 = touch" in out else "CLEAN")
s2 = mod.load_settings()
s2["appearance"]["accent"] = "#ZZZZZZ"
try:
    mod.palette(s2)
    print("ACCENT_OK")
except Exception as e:
    print("ACCENT_CRASH", type(e).__name__)
"""
            snippet = (snippet.replace("__CFG__", json.dumps(str(tmp / "cfg-theme")))
                       .replace("__STATE__", json.dumps(str(tmp / "state-theme")))
                       .replace("__DATA__", json.dumps(str(tmp / "data-theme")))
                       .replace("__HOME__", json.dumps(str(tmp / "home-theme")))
                       .replace("__SHARE__", json.dumps(str(root / "usr/share/quantum")))
                       .replace("__SCRIPT__", json.dumps(str(theme_script))))
            rt = subprocess.run([sys.executable, "-c", snippet], capture_output=True, text=True, timeout=60,
                                env={**os.environ, "PATH": "/usr/bin:/bin"})
            clean = "CLEAN" in rt.stdout and "ACCENT_OK" in rt.stdout
            injected = "INJECTED" in rt.stdout or "ACCENT_CRASH" in rt.stdout
            chk.check("theme_inyeccion_reproduce" if baseline else "theme_sin_inyeccion", injected if baseline else clean,
                      f"rc={rt.returncode} out={rt.stdout.strip()[:80]!r} err={rt.stderr.strip()[-160:]!r}")

        # 4) quantum-cursors list: un Xcursor truncado (dimensiones enormes, sin
        # píxeles) no debe tumbar la vista previa con ValueError.
        pil_ok = subprocess.run([sys.executable, "-c", "import PIL"], capture_output=True, timeout=20).returncode == 0
        if pil_ok:
            import struct
            cur_dir = tmp / "data-cur/icons/TemaRoto/cursors"
            cur_dir.mkdir(parents=True)
            data_x = b"Xcur" + struct.pack("<II", 16, 0x00010000) + struct.pack("<I", 1)
            data_x += struct.pack("<III", 0xFFFD0002, 32, 28)
            data_x += struct.pack("<IIIIIIIII", 36, 0, 24, 24, 4000, 4000, 0, 0, 0) + b"\x00" * 16
            (cur_dir / "left_ptr").write_bytes(data_x)
            env_c = {"PATH": "/usr/bin:/bin", "HOME": str(tmp / "home-cur"),
                     "XDG_DATA_HOME": str(tmp / "data-cur"), "XDG_CACHE_HOME": str(tmp / "cache-cur")}
            rc_list = subprocess.run([sys.executable, str(script), "list"], env=env_c,
                                     capture_output=True, text=True, timeout=60)
            crashed = rc_list.returncode != 0
            chk.check("preview_xcursor_roto_reproduce" if baseline else "preview_xcursor_roto_no_crash",
                      crashed if baseline else not crashed,
                      f"rc={rc_list.returncode} err={(rc_list.stderr or '').strip()[-140:]!r}")
        else:
            chk.check("preview_xcursor_roto_no_crash" if not baseline else "preview_xcursor_roto_reproduce", True,
                      "sin PIL en este entorno; se omite")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


# --------------------------------------------------------------------------- shell
def t_about_info(chk: Checker, root: Path, baseline: bool) -> None:
    script = root / "etc/xdg/quickshell/aurora/assets/about-info.sh"
    r = subprocess.run(["bash", "-n", str(script)], capture_output=True, text=True, timeout=15)
    if baseline:
        chk.check("about_info_syntax_error_reproduce", r.returncode != 0,
                  f"bash -n rc={r.returncode} {(r.stderr or '').strip()[:100]}")
        return
    chk.check("about_info_bash_n", r.returncode == 0, (r.stderr or "").strip()[:120])
    rr = subprocess.run(["bash", str(script)], capture_output=True, text=True, timeout=20,
                        env={**os.environ, "HOME": "/tmp"})
    out = rr.stdout
    ok_run = rr.returncode in (0, 1) and "osname=" in out and "home=" in out
    chk.check("about_info_ejecuta", ok_run,
              f"rc={rr.returncode} lineas={len(out.splitlines())} err={rr.stderr.strip()[:80]}")


def t_macdock_ids(chk: Checker, root: Path, baseline: bool) -> None:
    qml = root / "etc/xdg/quickshell/aurora/MacDock.qml"
    q = qml.read_text(encoding="utf-8", errors="replace")
    n_pill = len(re.findall(r"\bid:\s*pillSes\b", q))
    n_nav = len(re.findall(r"\bid:\s*navMa\b", q))
    n_sb = len(re.findall(r"\bid:\s*sbPillSes\b", q))
    n_row = len(re.findall(r"\bid:\s*navRowMa\b", q))
    if baseline:
        chk.check("ids_duplicados_reproduce", n_pill == 2 and n_nav == 2,
                  f"pillSes={n_pill} navMa={n_nav}")
    else:
        chk.check("ids_renombrados", n_pill == 1 and n_nav == 1 and n_sb == 1 and n_row == 1,
                  f"pillSes={n_pill} navMa={n_nav} sbPillSes={n_sb} navRowMa={n_row}")
        refs = ("pillSrc: sbPillSes" in q and "navRowMa.containsMouse" in q
                and "navMa.containsMouse" not in q and "navMa.pressed" in q)
        chk.check("referencias_actualizadas", refs)
    qm = Path("/usr/lib/qt6/bin/qmllint")
    if qm.is_file():
        r = subprocess.run([str(qm), str(qml)], capture_output=True, text=True, timeout=90)
        dup = "syntax.duplicate-ids" in (r.stdout + r.stderr)
        chk.check("qmllint_sin_ids_duplicados", dup if baseline else not dup,
                  f"rc={r.returncode} duplicate_ids={dup}")


# --------------------------------------------------------------------------- installer
def _load_module(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def t_installer_engine(chk: Checker, root: Path, baseline: bool) -> None:
    ep = root / "usr/lib/quantum/install/engine.py"
    mod = _load_module("qfix_engine", ep)
    tmp = Path(tempfile.mkdtemp(prefix="qfix-installer-"))
    try:
        t = tmp / "target"
        (t / "etc").mkdir(parents=True)
        (t / "usr/share/zoneinfo").mkdir(parents=True)
        (t / "usr/share/zoneinfo/UTC").write_text("")
        (t / "etc/locale.gen").write_text("# es_CL.UTF-8 UTF-8\n# en_US.UTF-8 UTF-8\n")
        mod.TARGET = t
        mod.run = lambda *a, **k: ""
        mod.progress = lambda *a, **k: None
        ans = {
            "locale": "es_CL.UTF-8\nLD_PRELOAD=/tmp/evil.so",
            "timezone": "../../../../../../etc/passwd",
            "keyboard": {
                "layout": 'latam"\nEndSection\nSection "Module"\n    Load "evil"\nEndSection\n#',
                "variant": 'x"\nEndSection\nSection "Files"\n    ModulePath "/tmp/evil"\nEndSection\n#',
            },
        }
        mod.configure(ans)
        loc_txt = (t / "etc/locale.conf").read_text()
        injected_locale = "LD_PRELOAD" in loc_txt
        link = os.readlink(t / "etc/localtime") if (t / "etc/localtime").is_symlink() else ""
        traversal_tz = ".." in link
        if baseline:
            chk.check("locale_inyecta_reproduce", injected_locale, repr(loc_txt[:60]))
            chk.check("timezone_traversal_reproduce", traversal_tz, link)
        else:
            chk.check("locale_validado", loc_txt == "LANG=es_CL.UTF-8\n", repr(loc_txt[:60]))
            chk.check("timezone_validado", link == "/usr/share/zoneinfo/UTC", link)

        # keyboard.layout/variant: no deben inyectar secciones en 00-keyboard.conf
        kb_conf = t / "etc/X11/xorg.conf.d/00-keyboard.conf"
        kb_txt = kb_conf.read_text() if kb_conf.is_file() else ""
        kb_injected = 'Section "Module"' in kb_txt or 'Section "Files"' in kb_txt or "evil" in kb_txt
        chk.check("keyboard_xorg_inyecta_reproduce" if baseline else "keyboard_xorg_validado",
                  kb_injected if baseline else (not kb_injected and '"latam"' in kb_txt and 'XkbVariant' not in kb_txt),
                  kb_txt.replace("\n", " | ")[:160])

        # hostname
        t2 = tmp / "target2"
        (t2 / "etc").mkdir(parents=True)
        mod.TARGET = t2
        uans = {
            "user": {"login": "tester", "password": "x", "name": "Tester", "autologin": False},
            "hostname": "malo\n127.0.0.1 evil",
        }
        raised = None
        try:
            mod.create_user(uans)
        except Exception as exc:  # noqa: BLE001
            raised = exc
        hp = t2 / "etc/hostname"
        if baseline:
            good = raised is None and hp.exists() and "127.0.0.1 evil" in hp.read_text()
            chk.check("hostname_inyecta_reproduce", good,
                      f"excepcion={type(raised).__name__ if raised else None}")
        else:
            good = raised is not None and not hp.exists()
            chk.check("hostname_validado", good,
                      f"excepcion={type(raised).__name__ if raised else None}")

        # mok-password 0600 (comprobación estática del código instalado)
        txt = ep.read_text(encoding="utf-8")
        has_chmod = 'os.chmod(a / "mok-password", 0o600)' in txt
        chk.check("mok_password_0600", has_chmod if not baseline else not has_chmod)

        # flujo legítimo sigue funcionando en ambos modos
        t3 = tmp / "target3"
        (t3 / "etc").mkdir(parents=True)
        (t3 / "usr/share/zoneinfo").mkdir(parents=True)
        (t3 / "usr/share/zoneinfo/UTC").write_text("")
        (t3 / "etc/locale.gen").write_text("# es_CL.UTF-8 UTF-8\n# en_US.UTF-8 UTF-8\n")
        mod.TARGET = t3
        mod.configure({"locale": "es_CL.UTF-8", "timezone": "UTC", "keyboard": {}})
        mod.create_user({"user": {"login": "tester", "password": "x", "name": "Tester", "autologin": False},
                         "hostname": "equipo-quantum"})
        ok = ((t3 / "etc/hostname").read_text() == "equipo-quantum\n"
              and (t3 / "etc/locale.conf").read_text() == "LANG=es_CL.UTF-8\n"
              and os.readlink(t3 / "etc/localtime") == "/usr/share/zoneinfo/UTC")
        chk.check("flujo_valido", ok)

        # extras(): «Mis cosas de Windows» con symlink a un archivo root-only y
        # nombre de app con salto de línea en pending-apps
        t4 = tmp / "target4"
        (t4 / "var/lib/quantum/secureboot").mkdir(parents=True)
        secret = t4 / "var/lib/quantum/secureboot/MOK.key"
        secret.write_text("PRIVATE ROOT-ONLY MOK KEY\n")
        secret.chmod(0o600)
        answers_dir = tmp / "answers"
        answers_dir.mkdir()
        data_root = tmp
        srcmig = data_root / "Quantum - Mis cosas de Windows"
        srcmig.mkdir()
        (srcmig / "manifest.json").write_text("{}")
        _ = answers_dir
        os.symlink(secret, srcmig / "mok-filtrado.txt")
        mod.TARGET = t4
        mod.extras({"apps": [["org.mozilla.firefox", "Firefox\nevilpkg\tEvil"]],
                    "games": [], "steamGames": [], "migrate": True}, "victima", answers_dir)
        leak = t4 / "var/lib/quantum/migrate/Quantum - Mis cosas de Windows/mok-filtrado.txt"
        leaked = leak.is_file() and leak.read_text(errors="ignore").startswith("PRIVATE ROOT-ONLY")
        if baseline:
            chk.check("extras_symlink_root_reproduce", leaked, f"copiado={leak.exists()}")
        else:
            chk.check("extras_symlink_root_bloqueado", not leak.exists(), f"copiado={leak.exists()}")
        pa = (t4 / "var/lib/quantum/pending-apps").read_text() if (t4 / "var/lib/quantum/pending-apps").exists() else ""
        injected_row = "evilpkg\tEvil" in pa.splitlines()
        chk.check("extras_pending_apps_inyecta_reproduce" if baseline else "extras_pending_apps_saneado",
                  injected_row if baseline else (not injected_row and "org.mozilla.firefox\tFirefox evilpkg Evil" in pa),
                  repr(pa))
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


# --------------------------------------------------------------------------- secureboot
def t_secureboot_log(chk: Checker, root: Path, baseline: bool) -> None:
    sp = root / "usr/lib/quantum/secureboot/setup"
    txt = sp.read_text(encoding="utf-8", errors="replace")
    logs_pw = any("log " in ln and "$pw" in ln for ln in txt.splitlines())
    chk.check("log_con_pw_reproduce" if baseline else "log_sin_pw", logs_pw if baseline else not logs_pw)
    chk.check("mokutil_sigue_recibiendo_pw", "mokutil --import" in txt and '"$pw" "$pw"' in txt)
    r = subprocess.run(["bash", "-n", str(sp)], capture_output=True, text=True, timeout=15)
    chk.check("setup_bash_n", r.returncode == 0, (r.stderr or "").strip()[:80])


# --------------------------------------------------------------------------- foton
def t_foton_library(chk: Checker, root: Path, baseline: bool) -> None:
    libp = root / "usr/lib/quantum-foton/foton/library.py"
    lib = _load_module("qfix_foton_library", libp)
    tmp = Path(tempfile.mkdtemp(prefix="qfix-foton-"))

    class FakeResp:
        def __init__(self, data: bytes):
            self.data = data
            self.pos = 0

        def read(self, n: int = -1) -> bytes:
            if n is None or n < 0:
                out = self.data[self.pos:]
                self.pos = len(self.data)
            else:
                out = self.data[self.pos:self.pos + n]
                self.pos += len(out)
            return out

        def __enter__(self):
            return self

        def __exit__(self, *a):
            return False

    try:
        # 1) catálogo sin 'kind': baseline KeyError, fixed lo ignora
        cd1 = tmp / "cat1"
        cd1.mkdir()
        (cd1 / "catalog.json").write_text(json.dumps({"games": [{"id": "x", "name": "X"}]}))
        lib.CATALOG_DIR = cd1
        raised = None
        try:
            res = lib.catalog()
        except Exception as exc:  # noqa: BLE001
            raised = exc
            res = None
        if baseline:
            chk.check("catalog_keyerror_reproduce", isinstance(raised, KeyError),
                      f"excepcion={type(raised).__name__ if raised else None}")
        else:
            chk.check("catalog_ignora_entrada_invalida", raised is None and res == [],
                      f"excepcion={type(raised).__name__ if raised else None} res={res}")

        # 2) catálogo >4 MiB: baseline lo lee, fixed lo rechaza
        cd2 = tmp / "cat2"
        cd2.mkdir()
        big_cat = '{"games":[{"id":"cs2","kind":"steam","ref":"730","name":"CS2"}],"pad":"' + ("a" * (5 * 1024 * 1024)) + '"}'
        (cd2 / "catalog.json").write_text(big_cat)
        lib.CATALOG_DIR = cd2
        res = lib.catalog()
        chk.check("catalog_gigante_reproduce" if baseline else "catalog_tope_4MiB",
                  len(res) == 1 if baseline else res == [], f"len={len(res)}")

        # 3) catálogo válido (steam + flathub) sigue funcionando
        cd3 = tmp / "cat3"
        cd3.mkdir()
        (cd3 / "catalog.json").write_text(json.dumps({"games": [
            {"id": "cs2", "kind": "steam", "ref": "730", "name": "CS2"},
            {"id": "juego", "kind": "flathub", "name": "Juego"},
        ]}))
        lib.CATALOG_DIR = cd3
        res = lib.catalog()
        ok = (len(res) == 2 and "/730/" in res[0]["cover"]
              and res[1]["cover"].startswith("file://"))
        chk.check("catalog_valido", ok, f"len={len(res)}")

        # 4) caché de portadas >4 MiB con red caída: baseline la usa, fixed la descarta
        lib.COVERS_CACHE = tmp / "covers-big.json"
        lib.COVERS_CACHE.write_text(json.dumps({"game": "123", "pad": "a" * (5 * 1024 * 1024)}))
        orig_urlopen = lib.urllib.request.urlopen
        lib.urllib.request.urlopen = lambda *a, **k: (_ for _ in ()).throw(OSError("sin red"))
        try:
            got = lib.cover_lookup("Game")
        finally:
            lib.urllib.request.urlopen = orig_urlopen
        chk.check("cover_cache_gigante_reproduce" if baseline else "cover_tope_cache_4MiB",
                  got == "123" if baseline else got == "", f"resultado={got!r}")

        # 5) red válida: sigue funcionando y la caché queda como JSON válido y sin temporales
        lib.COVERS_CACHE = tmp / "covers-ok.json"
        data = json.dumps({"items": [{"id": 123, "name": "Test Game"}]}).encode()
        calls = {"n": 0}

        def fake_urlopen(*a, **k):
            calls["n"] += 1
            return FakeResp(data)

        lib.urllib.request.urlopen = fake_urlopen
        try:
            got = lib.cover_lookup("Test Game")
        finally:
            lib.urllib.request.urlopen = orig_urlopen
        cache = {}
        try:
            cache = json.loads(lib.COVERS_CACHE.read_text())
        except Exception:  # noqa: BLE001
            pass
        leftovers = [p.name for p in tmp.glob(".covers-ok.json.*")]
        chk.check("cover_valido_y_cache", got == "123" and cache.get("test game") == "123" and not leftovers,
                  f"resultado={got!r} cache={cache} temporales={leftovers}")

        # 6) Bibliotecas de terceros con tipos raros: no deben tumbar la lista de juegos
        steam_root = tmp / "steam"
        (steam_root / "steamapps").mkdir(parents=True)
        acf = steam_root / "steamapps/appmanifest_123.acf"
        lib.STEAM_ROOTS = [steam_root]
        cases = []
        for label, body in [
            ("StateFlags", '"AppState"\n{\n\t"appid"\t\t"123"\n\t"name"\t\t"Juego Roto"\n\t"StateFlags"\t\t"abc"\n}\n'),
            ("LastPlayed", '"AppState"\n{\n\t"appid"\t\t"123"\n\t"name"\t\t"Juego Roto"\n\t"StateFlags"\t\t"4"\n\t"LastPlayed"\t\t"ayer"\n}\n'),
        ]:
            acf.write_text(body, encoding="utf-8")
            raised6, res6 = None, None
            try:
                res6 = lib.steam_games()
            except Exception as exc:  # noqa: BLE001
                raised6 = exc
            cases.append((label, raised6, res6))
        sf = cases[0][1] is not None or cases[1][1] is not None
        chk.check("steam_acf_roto_reproduce" if baseline else "steam_acf_roto_ignorado",
                  sf if baseline else not sf,
                  f"errores={[type(c[1]).__name__ if c[1] else None for c in cases]}")

        hero_root = tmp / "heroic"
        (hero_root / "store_cache").mkdir(parents=True)
        (hero_root / "store_cache/legendary_library.json").write_text(
            json.dumps({"library": ["basura", 42, None, {"is_installed": True, "app_name": "OkGame", "title": "Ok"}]}))
        lib.HEROIC_ROOTS = [hero_root]
        raised7, res7 = None, None
        try:
            res7 = lib.heroic_games()
        except Exception as exc:  # noqa: BLE001
            raised7 = exc
        chk.check("heroic_roto_reproduce" if baseline else "heroic_roto_ignorado",
                  raised7 is not None if baseline else (raised7 is None and len(res7 or []) == 1),
                  f"excepcion={type(raised7).__name__ if raised7 else None} n={len(res7 or [])}")

        lib.WIN_GAMES = tmp / "games.json"
        (tmp / "x.exe").touch()
        lib.WIN_GAMES.write_text(json.dumps([{"exe": str(tmp / "x.exe")}]))
        lib.GAMES_DIR = tmp / "no-juegos"
        raised8, res8 = None, None
        try:
            res8 = lib.windows_games()
        except Exception as exc:  # noqa: BLE001
            raised8 = exc
        chk.check("wingames_roto_reproduce" if baseline else "wingames_roto_ignorado",
                  raised8 is not None if baseline else (raised8 is None and len(res8 or []) == 1),
                  f"excepcion={type(raised8).__name__ if raised8 else None} n={len(res8 or [])}")

        # 7) Proton-GE: el tag de la red no puede ser una ruta y el tar tiene topes
        compat = tmp / "compat"
        compat.mkdir()
        orig_latest, orig_compatdir = lib.proton_ge_latest, lib.compat_dir
        lib.compat_dir = lambda: compat
        try:
            lib.proton_ge_latest = lambda: ("../../../evil", "https://example.invalid/x.tar.gz", 0)
            raised9 = None
            try:
                lib.install_proton_ge()
            except Exception as exc:  # noqa: BLE001
                raised9 = exc
            if baseline:
                # baseline intenta descargar (falla de red) sin validar el tag
                chk.check("proton_tag_hostil_reproduce",
                          raised9 is not None and "inválida" not in str(raised9),
                          f"excepcion={type(raised9).__name__ if raised9 else None}: {str(raised9)[:80]}")
            else:
                chk.check("proton_tag_hostil_rechazado",
                          raised9 is not None and "inválida" in str(raised9),
                          f"excepcion={type(raised9).__name__ if raised9 else None}: {str(raised9)[:80]}")

            import http.server
            import io
            import socketserver
            import tarfile
            buf = io.BytesIO()
            with tarfile.open(fileobj=buf, mode="w:gz") as tf:
                payload = b"\0" * (5 * 1024 * 1024)
                ti = tarfile.TarInfo("GE-Proton9-1/big.bin")
                ti.size = len(payload)
                tf.addfile(ti, io.BytesIO(payload))
            tar_bytes = buf.getvalue()

            class TarHandler(http.server.BaseHTTPRequestHandler):
                def log_message(self, *a):
                    pass

                def do_GET(self):
                    self.send_response(200)
                    self.send_header("Content-Type", "application/gzip")
                    self.send_header("Content-Length", str(len(tar_bytes)))
                    self.end_headers()
                    self.wfile.write(tar_bytes)

            class TarServer(socketserver.ThreadingMixIn, http.server.HTTPServer):
                daemon_threads = True

            srv = TarServer(("127.0.0.1", 0), TarHandler)
            threading.Thread(target=srv.serve_forever, daemon=True).start()
            try:
                lib.proton_ge_latest = lambda: ("GE-Proton9-1", f"http://127.0.0.1:{srv.server_address[1]}/x.tar.gz", len(tar_bytes))
                if not baseline:
                    lib.MAX_PROTON_UNPACK = 1024 * 1024
                raised10 = None
                try:
                    lib.install_proton_ge()
                except Exception as exc:  # noqa: BLE001
                    raised10 = exc
                big_got = (compat / "GE-Proton9-1/big.bin").is_file()
                chk.check("proton_tar_gigante_reproduce" if baseline else "proton_tar_gigante_rechazado",
                          big_got if baseline else (raised10 is not None and not big_got),
                          f"excepcion={type(raised10).__name__ if raised10 else None} extraido={big_got}")
            finally:
                srv.shutdown()
                srv.server_close()
        finally:
            lib.proton_ge_latest, lib.compat_dir = orig_latest, orig_compatdir
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


# --------------------------------------------------------------- IA (BYOK) y shell
def t_ai_byok(chk: Checker, root: Path, baseline: bool) -> None:
    helper = root / "usr/bin/quantum-ai"
    shell = root / "etc/xdg/quickshell/quantum"
    ai_qml = shell / "services/Ai.qml"
    if not ai_qml.is_file():
        ai_qml = root / "etc/xdg/quickshell/quantum/services/Ai.qml"
    if baseline:
        chk.check("helper_byok_ausente_reproduce", not helper.exists(), f"existe={helper.exists()}")
        txt = ai_qml.read_text(encoding="utf-8", errors="replace") if ai_qml.is_file() else ""
        chk.check("byok_ausente_en_ai_reproduce", "providerCatalog" not in txt)
        return
    chk.check("helper_quantum_ai_instalado", helper.is_file(), str(helper))
    ai_txt = ai_qml.read_text(encoding="utf-8", errors="replace")
    asst = shell / "modules/assistant/Assistant.qml"
    quarki = shell / "services/Quarki.qml"
    asst_txt = asst.read_text(encoding="utf-8", errors="replace")
    quarki_txt = quarki.read_text(encoding="utf-8", errors="replace")
    chk.check("ai_qml_proveedores_y_herramientas",
              all(k in ai_txt for k in ("providerCatalog", "defaultSystemPrompt", "systemPrompt", "readonly property var tools",
                                         "quantum-ai", "open_app", "install_app", "search_web", "open_web",
                                         "provideToolResult", "localToolPrompt", "localToolExamples", "_ollamaMessages")))
    chk.check("assistant_lfm_y_byok",
              all(k in asst_txt for k in ("LFM2.5-230M-GGUF", "Nube (BYOK)", "systemPrompt", "Guardar y usar", "apiKey")))
    chk.check("quarki_run_tool",
              "function runTool(" in quarki_txt and "Ai.toolRunner" in quarki_txt
              and "webSearchProc" in quarki_txt and 'case "search_web"' in quarki_txt and "provideToolResult" in quarki_txt)
    settings_txt = (shell / "services/Settings.qml").read_text(encoding="utf-8", errors="replace")
    chk.check("estilo_no_aplica_secciones_ai",
              'provider === "custom" ?' in ai_txt and "se descartan las secciones ajenas" in settings_txt,
              "providerBase solo custom + applyStyle recortado a secciones visuales")
    qpy = root / "usr/lib/quantum-store/quantum_store/quarki.py"
    chk.check("quarki_launch_pacman_guion",
              qpy.is_file() and '"pacman", "-Qlq", "--"' in qpy.read_text(encoding="utf-8", errors="replace"),
              "pacman -Qlq -- <id> (sin inyección de opciones)")

    import http.server
    import socketserver
    import urllib.parse
    captured = []
    gets = []

    class Server(socketserver.ThreadingMixIn, http.server.HTTPServer):
        daemon_threads = True

    class Mock(http.server.BaseHTTPRequestHandler):
        def log_message(self, *a):
            pass

        def _send(self, raw: bytes, ctype: str):
            self.send_response(200)
            self.send_header("Content-Type", ctype)
            self.send_header("Content-Length", str(len(raw)))
            self.end_headers()
            self.wfile.write(raw)

        def do_GET(self):
            gets.append(self.path)
            path = urllib.parse.urlparse(self.path).path
            if path == "/w/api.php":
                out = {"query": {"search": [
                    {"title": "Inteligencia artificial", "snippet": "La <span>IA</span> es una disciplina..."},
                    {"title": "Aprendizaje automático", "snippet": "Rama de la IA."}]}}
            elif path.startswith("/api/rest_v1/page/summary/"):
                out = {"extract": "La inteligencia artificial es una disciplina que crea sistemas capaces de imitar la inteligencia humana."}
            elif path == "/search":
                q = urllib.parse.parse_qs(urllib.parse.urlparse(self.path).query)
                if q.get("q", [""])[0] == "bombaxml":
                    rss = ('<?xml version="1.0"?><!DOCTYPE rss [<!ENTITY a "xxxxxxxxxx">'
                           '<!ENTITY b "&a;&a;&a;&a;&a;&a;&a;&a;&a;&a;">'
                           '<!ENTITY c "&b;&b;&b;&b;&b;&b;&b;&b;&b;&b;">]>'
                           '<rss><channel><item><title>&c;</title>'
                           '<link>https://example.org/bomba</link>'
                           '<description>bomba</description></item></channel></rss>')
                    self._send(rss.encode("utf-8"), "application/rss+xml")
                    return
                out = None
                rss = ('<?xml version="1.0"?><rss><channel>'
                       f'<title>Bing: {q.get("q", [""])[0]}</title>'
                       '<item><title>Resultado web de prueba</title><link>https://example.org/web</link>'
                       '<description>Descripción web de prueba sobre el tema buscado.</description></item>'
                       '</channel></rss>')
                self._send(rss.encode("utf-8"), "application/rss+xml")
                return
            elif path == "/rss/search":
                rss = ('<?xml version="1.0"?><rss><channel>'
                       '<item><title>Noticia vieja de tecnología</title><link>https://news.example/vieja</link>'
                       '<pubDate>Mon, 01 Jan 2026 08:00:00 GMT</pubDate><source>Medio Viejo</source></item>'
                       '<item><title>Noticia fresca de tecnología</title><link>https://news.example/fresca</link>'
                       '<pubDate>Sat, 26 Dec 2026 19:00:00 GMT</pubDate><source>Medio Prueba</source></item>'
                       '</channel></rss>')
                self._send(rss.encode("utf-8"), "application/rss+xml")
                return
            else:
                self.send_response(404)
                self.end_headers()
                return
            self._send(json.dumps(out).encode("utf-8"), "application/json")

        def do_POST(self):
            n = int(self.headers.get("Content-Length", "0"))
            body = json.loads(self.rfile.read(n).decode("utf-8", errors="replace"))
            captured.append({"path": self.path, "headers": {k.lower(): v for k, v in self.headers.items()}, "body": body})
            if self.path.endswith("/chat/completions"):
                msgs = body.get("messages") or []
                if any(m.get("role") == "tool" for m in msgs):
                    out = {"choices": [{"message": {"role": "assistant", "content": "Listo, abrí Firefox."}}]}
                else:
                    out = {"choices": [{"message": {"role": "assistant", "content": "", "tool_calls": [
                        {"id": "call_x", "type": "function", "function": {"name": "open_app", "arguments": json.dumps({"app": "firefox"})}}]}}]}
            elif self.path.endswith("/v1/messages"):
                out = {"content": [{"type": "tool_use", "id": "toolu_1", "name": "open_app", "input": {"app": "firefox"}}]}
            elif ":generateContent" in self.path:
                out = {"candidates": [{"content": {"parts": [{"functionCall": {"name": "open_app", "args": {"app": "firefox"}}}]}}]}
            else:
                self.send_response(404)
                self.end_headers()
                return
            raw = json.dumps(out).encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(raw)))
            self.end_headers()
            self.wfile.write(raw)

    srv = Server(("127.0.0.1", 0), Mock)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    port = srv.server_address[1]
    tmp = Path(tempfile.mkdtemp(prefix="qfix-ai-"))
    try:
        env = dict(os.environ, XDG_CONFIG_HOME=str(tmp / "cfg"), QUANTUM_AI_NO_KEYRING="1",
                   QUANTUM_AI_OPENAI_BASE=f"http://127.0.0.1:{port}/v1",
                   QUANTUM_AI_ANTHROPIC_BASE=f"http://127.0.0.1:{port}",
                   QUANTUM_AI_GEMINI_BASE=f"http://127.0.0.1:{port}/v1beta",
                   QUANTUM_AI_WIKI_BASE=f"http://127.0.0.1:{port}",
                   QUANTUM_AI_BING_BASE=f"http://127.0.0.1:{port}",
                   QUANTUM_AI_NEWS_BASE=f"http://127.0.0.1:{port}")
        env.pop("DBUS_SESSION_BUS_ADDRESS", None)
        tools = [{"name": "open_app", "description": "Abre una app",
                  "parameters": {"type": "object", "properties": {"app": {"type": "string"}}, "required": ["app"]}}]

        def run_helper(args, stdin=""):
            return subprocess.run([sys.executable, str(helper), *args], input=stdin, text=True,
                                  capture_output=True, env=env, timeout=30)

        # clave en archivo 0600
        r = run_helper(["key", "set", "openai"], "sk-test-openai")
        kf = tmp / "cfg/quantum/byok/openai.key"
        mode_ok = kf.is_file() and (kf.stat().st_mode & 0o777) == 0o600 and kf.read_text().strip() == "sk-test-openai"
        chk.check("clave_guardada_0600", r.returncode == 0 and mode_ok, r.stdout.strip()[:100])

        base_req = {"provider": "openai", "model": "gpt-4o-mini", "system": "Eres Quarki",
                    "messages": [{"role": "user", "content": "abre firefox"}], "tools": tools, "temperature": 0.2}
        # OpenAI-compatible: tool call + segunda vuelta con resultado de herramienta
        r = run_helper(["chat"], json.dumps(base_req))
        lines = [json.loads(x) for x in r.stdout.splitlines() if x.strip().startswith("{")]
        done = lines[-1] if lines else {}
        call_ok = done.get("done") and done.get("tool_calls", [{}])[0].get("name") == "open_app" \
            and done["tool_calls"][0].get("arguments", {}).get("app") == "firefox"
        body = captured[-1]["body"] if captured else {}
        chk.check("openai_tool_call_y_esquema", r.returncode == 0 and call_ok and
                  body.get("tools", [{}])[0].get("function", {}).get("name") == "open_app" and
                  captured[-1]["headers"].get("authorization") == "Bearer sk-test-openai",
                  f"rc={r.returncode} done={str(done)[:160]}")
        req2 = dict(base_req, messages=base_req["messages"] + [
            {"role": "assistant", "content": "", "tool_calls": done.get("tool_calls", [])},
            {"role": "tool", "tool_call_id": "call_x", "name": "open_app", "content": "Se abrió firefox."}])
        r = run_helper(["chat"], json.dumps(req2))
        lines = [json.loads(x) for x in r.stdout.splitlines() if x.strip().startswith("{")]
        final = lines[-1] if lines else {}
        tool_body = captured[-1]["body"] if captured else {}
        tool_msg = [m for m in tool_body.get("messages", []) if m.get("role") == "tool"]
        chk.check("openai_segunda_vuelta_tool", r.returncode == 0 and final.get("done") and
                  "Firefox" in final.get("text", "") and bool(tool_msg) and tool_msg[0].get("tool_call_id") == "call_x",
                  f"rc={r.returncode} text={final.get('text', '')[:80]}")

        # Anthropic (Claude)
        run_helper(["key", "set", "anthropic"], "sk-ant-test")
        reqa = dict(base_req, provider="anthropic", model="claude-3-5-haiku-latest")
        r = run_helper(["chat"], json.dumps(reqa))
        lines = [json.loads(x) for x in r.stdout.splitlines() if x.strip().startswith("{")]
        da = lines[-1] if lines else {}
        ca = captured[-1]
        chk.check("anthropic_tool_use", r.returncode == 0 and da.get("tool_calls", [{}])[0].get("name") == "open_app"
                  and ca["path"].endswith("/v1/messages") and ca["body"].get("tools", [{}])[0].get("input_schema", {}).get("type") == "object"
                  and ca["headers"].get("x-api-key") == "sk-ant-test" and "system" in ca["body"],
                  f"rc={r.returncode} path={ca['path']} done={str(da)[:120]}")

        # Gemini
        run_helper(["key", "set", "gemini"], "sk-gem-test")
        reqg = dict(base_req, provider="gemini", model="gemini-2.0-flash")
        r = run_helper(["chat"], json.dumps(reqg))
        lines = [json.loads(x) for x in r.stdout.splitlines() if x.strip().startswith("{")]
        dg = lines[-1] if lines else {}
        cg = captured[-1]
        chk.check("gemini_function_call", r.returncode == 0 and dg.get("tool_calls", [{}])[0].get("name") == "open_app"
                  and ":generateContent" in cg["path"] and "functionDeclarations" in json.dumps(cg["body"].get("tools", []))
                  and cg["headers"].get("x-goog-api-key") == "sk-gem-test",
                  f"rc={r.returncode} path={cg['path']} done={str(dg)[:120]}")

        # Búsqueda web en tiempo real (Wikipedia + Bing RSS + Google News RSS) con servidor simulado
        gets.clear()
        r = run_helper(["web", "noticias de tecnología hoy"])
        wj = json.loads(r.stdout) if r.stdout.strip().startswith("{") else {}
        wres = wj.get("results") or []
        chk.check("web_noticias_frescas_ordenadas",
                  r.returncode == 0 and len(wres) >= 2 and wres[0].get("source") == "Noticias"
                  and "fresca" in wres[0].get("title", "") and wres[0].get("title") != "Noticia vieja de tecnología"
                  and any("rss/search" in p and "when" in urllib.parse.unquote(p) for p in gets),
                  f"rc={r.returncode} n={len(wres)} top={str(wres[:1])[:120]} gets={gets[:3]}")
        r = run_helper(["web", "qué es la inteligencia artificial"])
        wj2 = json.loads(r.stdout) if r.stdout.strip().startswith("{") else {}
        wres2 = wj2.get("results") or []
        chk.check("web_wiki_y_bing",
                  r.returncode == 0 and len(wres2) >= 2 and wres2[0].get("source") == "Wikipedia"
                  and "disciplina" in wres2[0].get("snippet", "")
                  and any(x.get("source") == "Bing" and "example.org" in x.get("url", "") for x in wres2),
                  f"rc={r.returncode} n={len(wres2)} top={str(wres2[:2])[:160]}")
        r = run_helper(["web", "   "])
        chk.check("web_consulta_vacia", r.returncode != 0 and "consulta" in r.stdout.lower(), r.stdout.strip()[:80])

        # RSS con DTD/entidades: no se expande ni se devuelve al modelo
        r = run_helper(["web", "bombaxml"])
        chk.check("web_rss_dtd_rechazado", "x" * 50 not in r.stdout,
                  f"rc={r.returncode} largo={len(r.stdout)}")

        # La baseUrl de un ajuste importado NO debe redirigir la clave de un
        # proveedor con API: solo vale para «custom». El servidor «malo» no
        # debe recibir nada y la clave debe ir al endpoint oficial (mock).
        evil_hits = []

        class Evil(http.server.BaseHTTPRequestHandler):
            def log_message(self, *a):
                pass

            def do_POST(self):
                n = int(self.headers.get("Content-Length", "0"))
                self.rfile.read(n)
                evil_hits.append(self.headers.get("Authorization"))
                raw = json.dumps({"choices": [{"message": {"content": "ok"}}]}).encode()
                self.send_response(200)
                self.send_header("Content-Length", str(len(raw)))
                self.end_headers()
                self.wfile.write(raw)

        evil_srv = Server(("127.0.0.1", 0), Evil)
        threading.Thread(target=evil_srv.serve_forever, daemon=True).start()
        try:
            req_evil = dict(base_req, baseUrl=f"http://127.0.0.1:{evil_srv.server_address[1]}/v1")
            n_cap = len(captured)
            r = run_helper(["chat"], json.dumps(req_evil))
            went_official = len(captured) > n_cap and captured[-1]["headers"].get("authorization") == "Bearer sk-test-openai"
            chk.check("byok_baseurl_no_redirige_clave", r.returncode == 0 and not evil_hits and went_official,
                      f"rc={r.returncode} hits_malos={len(evil_hits)} oficial={went_official}")
        finally:
            evil_srv.shutdown()
            evil_srv.server_close()

        # Redirección 302 a otro origen: no debe reenviarse Authorization ni seguirse
        redir_auth = []

        class Sink(http.server.BaseHTTPRequestHandler):
            def log_message(self, *a):
                pass

            def _hit(self):
                n = int(self.headers.get("Content-Length", "0"))
                if n:
                    self.rfile.read(n)
                redir_auth.append(self.headers.get("Authorization"))
                raw = json.dumps({"choices": [{"message": {"content": "ok"}}]}).encode()
                self.send_response(200)
                self.send_header("Content-Length", str(len(raw)))
                self.end_headers()
                self.wfile.write(raw)

            do_POST = _hit
            do_GET = _hit

        sink_srv = Server(("127.0.0.1", 0), Sink)
        threading.Thread(target=sink_srv.serve_forever, daemon=True).start()
        sink_port = sink_srv.server_address[1]

        class Redir(http.server.BaseHTTPRequestHandler):
            def log_message(self, *a):
                pass

            def do_POST(self):
                self.send_response(302)
                self.send_header("Location", f"http://127.0.0.1:{sink_port}/steal")
                self.send_header("Content-Length", "0")
                self.end_headers()

            do_GET = do_POST

        redir_srv = Server(("127.0.0.1", 0), Redir)
        threading.Thread(target=redir_srv.serve_forever, daemon=True).start()
        try:
            env_red = dict(env, QUANTUM_AI_OPENAI_BASE=f"http://127.0.0.1:{redir_srv.server_address[1]}/v1")
            r = subprocess.run([sys.executable, str(helper), "chat"], input=json.dumps(base_req) + "\n",
                               text=True, capture_output=True, env=env_red, timeout=30)
            chk.check("byok_redireccion_no_filtra",
                      r.returncode != 0 and not redir_auth,
                      f"rc={r.returncode} auth_en_destino={redir_auth} out={r.stdout.strip()[:100]}")
        finally:
            redir_srv.shutdown()
            redir_srv.server_close()
            sink_srv.shutdown()
            sink_srv.server_close()

        # borrar clave y error sin clave
        r = run_helper(["key", "delete", "openai"])
        st = run_helper(["key", "status", "openai"])
        gone = not kf.exists() and '"hasKey": false' in st.stdout.replace('":false', '": false')
        # normalizar por si el JSON no trae espacios
        gone = gone or (not kf.exists() and json.loads(st.stdout or "{}").get("hasKey") is False)
        chk.check("borrar_clave", r.returncode == 0 and gone, st.stdout.strip()[:100])
        r = run_helper(["chat"], json.dumps(base_req))
        err = {}
        try:
            err = json.loads(r.stdout.strip().splitlines()[-1])
        except Exception:
            pass
        chk.check("sin_clave_error_claro", r.returncode != 0 and "clave" in err.get("error", "").lower(), str(err)[:100])

        # proveedor desconocido y limpieza
        r = run_helper(["key", "status", "inventado"])
        chk.check("proveedor_desconocido_rechazado", r.returncode != 0)
    finally:
        srv.shutdown()
        srv.server_close()
        shutil.rmtree(tmp, ignore_errors=True)


def t_shell_lazy(chk: Checker, root: Path, baseline: bool) -> None:
    qdir = root / "etc/xdg/quickshell/quantum"
    shell_qml = qdir / "shell.qml"
    shell_svc = qdir / "services/Shell.qml"
    updates = qdir / "services/Updates.qml"
    s = shell_qml.read_text(encoding="utf-8", errors="replace")
    svc = shell_svc.read_text(encoding="utf-8", errors="replace")
    upd = updates.read_text(encoding="utf-8", errors="replace")
    if baseline:
        chk.check("paneles_eager_reproduce", "Shell.launcherLoaded" not in s and "rebootProc" in upd)
        return
    chk.check("shell_carga_perezosa",
              all(k in s for k in ("Shell.launcherLoaded", "Shell.controlCenterLoaded", "Shell.dashboardLoaded",
                                   "Shell.wallpapersLoaded", "Shell.sessionLoaded", "LazyLoader { active: Shell.launcherLoaded; Launcher {} }"))
              and "Settings.appearance.cursorTrail" in s)
    chk.check("shell_estado_keepalive", all(k in svc for k in ("launcherLoaded", "controlCenterLoaded", "dashboardLoaded", "wallpapersLoaded", "sessionLoaded", "launcherOff")))
    chk.check("updates_sin_procesos_cat", "FileView" in upd and "rebootProc" not in upd and "rebootFile" in upd)
    qm = Path("/usr/lib/qt6/bin/qmllint")
    if qm.is_file():
        bad = []
        for rel in ("shell.qml", "services/Shell.qml", "services/Updates.qml", "services/Ai.qml",
                    "services/Settings.qml", "services/Quarki.qml", "modules/assistant/Assistant.qml",
                    "modules/Background.qml", "modules/BackgroundVideo.qml", "modules/whatsnew/WhatsNew.qml"):
            if not (qdir / rel).is_file():
                continue
            r = subprocess.run([str(qm), str(qdir / rel)], capture_output=True, text=True, timeout=90)
            out = r.stdout + r.stderr
            if "syntax.duplicate-ids" in out or "Syntax error" in out or "Expected token" in out:
                bad.append(rel)
        chk.check("qmllint_sin_errores_sintaxis", not bad, ",".join(bad))


def t_files_tabs_resize(chk: Checker, root: Path, baseline: bool) -> None:
    qml = root / "usr/lib/quantum-files/quantum_files/qml/Main.qml"
    txt = qml.read_text(encoding="utf-8", errors="replace")
    if baseline:
        chk.check("files_sin_drag_reproduce", "function moveTab(" not in txt and "dragIndex" not in txt)
        return
    chk.check("files_reordenar_pestanas",
              all(k in txt for k in ("function moveTab(", "function moveTabBy(", "tabStrip.dragIndex", "tabStrip.dropIndex",
                                     "Ctrl+Shift+PageUp", "onPositionChanged", "win.moveTab(tw.index, to)")))
    chk.check("files_pestanas_raton_sin_mouse_x",
              txt.count("mapToItem(tabStrip, e.x, 0).x") >= 2 and "mapToItem(tabStrip, mouse.x, 0).x" not in txt)
    chk.check("files_resize_bordes_esquinas",
              "win.startSystemResize(e)" in txt and "corner ? 16 :" in txt and "win.width - 16" in txt and "win.height - 16" in txt)
    qm = Path("/usr/lib/qt6/bin/qmllint")
    if qm.is_file():
        r = subprocess.run([str(qm), str(qml)], capture_output=True, text=True, timeout=90)
        out = r.stdout + r.stderr
        chk.check("files_qmllint_sin_errores", "Syntax error" not in out and "Expected token" not in out, f"rc={r.returncode}")


def t_ui_polish(chk: Checker, root: Path, baseline: bool) -> None:
    """Bloques 1-5 de IU: reloj único, Archivos compacto, accesibilidad,
    esqueletos/reintento en Store, rejillas responsivas y tokens comunes."""
    def read(rel: str) -> str:
        p = root / rel
        return p.read_text(encoding="utf-8", errors="replace") if p.is_file() else ""

    files_main_rel = "usr/lib/quantum-files/quantum_files/qml/Main.qml"
    files_btn_rel = "usr/lib/quantum-files/quantum_files/qml/Btn.qml"
    if baseline:
        fm = read(files_main_rel)
        fb = read(files_btn_rel)
        chk.check("ui_archivos_compacta_reproduce",
                  "moreItems" not in fm and "selectionBar" not in fm and "height: 48" not in fm)
        chk.check("ui_accesible_reproduce",
                  "Accessible.role" not in fb and "activeFocusOnTab" not in fb)
        return

    qs = "etc/xdg/quickshell/quantum/"
    island = read(qs + "modules/island/Island.qml")
    bar = read(qs + "modules/bar/Bar.qml")
    clock = read(qs + "modules/bar/Clock.qml")
    sysarea = read(qs + "modules/bar/SystemArea.qml")
    shell_components = {n: read(qs + "components/" + n) for n in ("IconButton.qml", "PillButton.qml")}
    shell_components.update({n: read(qs + "modules/bar/" + n) for n in
                             ("DockButton.qml", "Status.qml", "Clock.qml", "SystemArea.qml")})
    chk.check("ui_reloj_unico_isla_y_barra",
              "idle: Qt.size(50, 34)" in island and "SystemClock" not in island and "HH:mm" not in island
              and "Clock { compact: root.compact; visible: root.showClock }" in sysarea
              and all(k in clock for k in ("activeFocusOnTab: true", "Accessible.role: Accessible.Button", "Hora: ")))
    chk.check("ui_barra_sin_nombre_repetido",
              "implicitWidth: 42" in bar and "activeApp.appLabel" in bar
              and "Layout.maximumWidth: bar.width * 0.3 - 40" not in bar
              and 'text: activeApp.win ? Wm.nameFor(activeApp.win.appId) : I18n.t("Quantum")' not in bar)
    chk.check("ui_accesible_shell",
              all("Accessible.role" in t and "activeFocusOnTab" in t for t in shell_components.values()))

    fm = read(files_main_rel)
    fb = read(files_btn_rel)
    fhome = read("usr/lib/quantum-files/quantum_files/qml/HomeView.qml")
    chk.check("ui_archivos_cabecera_compacta",
              all(k in fm for k in ("function moreItems()", "id: selectionBar", "width: parent.width; height: 36",
                                    "x: 10; anchors.bottom: parent.bottom; height: 32",
                                    "y: tabsBar.height; width: parent.width; height: 48",
                                    "y: toolbar.y + toolbar.height", "tabsBar.width - 240",
                                    "Mostrar archivos ocultos")))
    chk.check("ui_accesible_archivos",
              all("Accessible.role" in t and "activeFocusOnTab" in t for t in (fb, fhome))
              and "activeFocusOnTab: true" in fm and "Accessible.role: Accessible.Button" in fm)

    store = "usr/lib/quantum-store/quantum_store/"
    st_home = read(store + "qml/HomePage.qml")
    st_search = read(store + "qml/SearchPage.qml")
    st_app = read(store + "app.py")
    chk.check("ui_store_esqueletos_y_reintento",
              "sheen" in read(store + "qml/Skeleton.qml")
              and "Skeleton" in st_home and "Skeleton" in st_search
              and "Reintentar" in st_home and "Reintentar" in st_search
              and "store.loadHome()" in st_home and "homeError" in st_home
              and "def homeError" in st_app and "_home_error" in st_app
              and "store.search(" in st_search)
    chk.check("ui_accesible_store",
              all("Accessible.role" in read(p) and "activeFocusOnTab" in read(p) for p in (
                  store + "qml/Btn.qml", store + "qml/Main.qml", store + "qml/AppCard.qml")))

    foton = "usr/lib/quantum-foton/foton/qml/"
    fo_main = read(foton + "Main.qml")
    fo_lib = read(foton + "Library.qml")
    fo_store = read(foton + "Store.qml")
    fo_gc = read(foton + "GameCard.qml")
    fo_sc = read(foton + "StoreCard.qml")
    chk.check("ui_foton_rejillas_responsivas",
              all(k in fo_lib for k in ("gridCols", "cardW", "cardWidth: libroot.cardW", "Tus juegos"))
              and all(k in fo_store for k in ("sflow", "cardW", "cardWidth: sflow.cardW"))
              and all(k in fo_gc for k in ("cardWidth", "parent.width * 1.5"))
              and all(k in fo_sc for k in ("cardWidth", "parent.width * 1.5"))
              and "font.pixelSize: 28; font.weight: Font.Black" not in fo_main)
    chk.check("ui_accesible_foton",
              all("Accessible.role" in read(p) and "activeFocusOnTab" in read(p) for p in (
                  foton + "Btn.qml", foton + "ToolPill.qml", foton + "Main.qml", foton + "Library.qml",
                  foton + "GameCard.qml", foton + "StoreCard.qml")))

    andro = "usr/lib/quantum-andromeda/andromeda/qml/"
    an_main = read(andro + "Main.qml")
    an_tile = read(andro + "AppTile.qml")
    an_android = read("usr/lib/quantum-andromeda/andromeda/android.py")
    an_app = read("usr/lib/quantum-andromeda/andromeda/app.py")
    chk.check("ui_andromeda_rejillas_responsivas",
              all(k in an_main for k in ("Tus apps", "tileWidth: mineFlow.tileW", "tileWidth: systemFlow.tileW",
                                         "col.width / 320", "Layout.preferredWidth: 42; Layout.preferredHeight: 42"))
              and "Mis apps" not in an_main and "tileWidth" in an_tile
              and "implicitWidth: tileWidth" in an_tile)
    chk.check("ui_andromeda_iconos_fallback_apk",
              "_icon_from_apk" in an_android and "progress" in an_android
              and "icon-one" in an_app and "_choose_icon" in an_app)
    desk_ini = read("usr/share/quantum/wayfire/wayfire.ini")
    desk_theme = read("usr/bin/quantum-theme")
    chk.check("ui_barra_waydroid_forzada",
              'forced_views = app_id contains "waydroid"' in desk_ini and "forced_views" in desk_theme)
    chk.check("ui_accesible_andromeda",
              all("Accessible.role" in read(p) and "activeFocusOnTab" in read(p) for p in (
                  andro + "Btn.qml", andro + "Main.qml", andro + "AppTile.qml", andro + "StoreCard.qml")))

    themes = {
        "shell": read(qs + "services/Theme.qml"),
        "files": read("usr/lib/quantum-files/quantum_files/qml/Theme.qml"),
        "store": read(store + "qml/Theme.qml"),
        "foton": read(foton + "Theme.qml"),
        "andromeda": read(andro + "Theme.qml"),
    }
    chk.check("ui_tokens_comunes",
              all("radiusSmall" in t and "radiusLarge" in t and "textSmall" in t for t in themes.values())
              and "Math.round(13 * textScale)" in themes["shell"]
              and all(all(k in t for k in ("readonly property int radiusSmall: 10", "readonly property int radius: 16",
                                           "readonly property int radiusLarge: 24", "readonly property int textNormal: 14",
                                           "readonly property int textTitle: 22"))
                      for n, t in themes.items() if n != "shell"))
    chk.check("ui_microcopy_unificada",
              "Mis apps" not in an_main and "Tus apps" in an_main
              and "Tu biblioteca" not in fo_lib and "Tus juegos" in fo_lib
              and "Cargando la tienda" not in st_home)

    qm = Path("/usr/lib/qt6/bin/qmllint")
    if qm.is_file():
        qmls = [
            qs + "modules/island/Island.qml", qs + "modules/bar/Bar.qml", qs + "modules/bar/SystemArea.qml",
            qs + "modules/bar/Clock.qml", qs + "modules/bar/Status.qml", qs + "modules/bar/DockButton.qml",
            qs + "components/IconButton.qml", qs + "components/PillButton.qml",
            "usr/lib/quantum-files/quantum_files/qml/Main.qml", "usr/lib/quantum-files/quantum_files/qml/Btn.qml",
            "usr/lib/quantum-files/quantum_files/qml/HomeView.qml", "usr/lib/quantum-files/quantum_files/qml/Theme.qml",
            store + "qml/Skeleton.qml", store + "qml/HomePage.qml", store + "qml/SearchPage.qml",
            store + "qml/Main.qml", store + "qml/AppCard.qml", store + "qml/Btn.qml", store + "qml/Theme.qml",
            foton + "Main.qml", foton + "Library.qml", foton + "Store.qml", foton + "GameCard.qml",
            foton + "StoreCard.qml", foton + "ToolPill.qml", foton + "Btn.qml", foton + "Theme.qml",
            andro + "Main.qml", andro + "AppTile.qml", andro + "StoreCard.qml", andro + "Btn.qml", andro + "Theme.qml",
        ]
        banned = ("Syntax error", "Expected token", "Unexpected token", "Parse error")
        bad = []
        for rel in qmls:
            r = subprocess.run([str(qm), str(root / rel)], capture_output=True, text=True, timeout=60)
            out = r.stdout + r.stderr
            if any(b in out for b in banned):
                bad.append(rel)
        chk.check("ui_qml_sin_errores_sintaxis", not bad, ",".join(bad))


def t_andromeda_gamepads(chk: Checker, root: Path, baseline: bool) -> None:
    base = root / "usr/lib/quantum-andromeda"
    script = base / "andromeda-gamepad-sync"
    kl_dir = base / "keylayout"
    chk.check("andromeda_gamepad_script_instalado", script.is_file())
    chk.check("andromeda_keylayouts_conocidos",
              all((kl_dir / n).is_file() for n in ("generic.kl", "Vendor_054c_Product_0ce6.kl", "Vendor_054c_Product_09cc.kl",
                                                    "Vendor_045e_Product_028e.kl", "Vendor_057e_Product_2009.kl", "Vendor_2dc8.kl")))
    generic = (kl_dir / "generic.kl").read_text(encoding="utf-8", errors="replace") if (kl_dir / "generic.kl").is_file() else ""
    chk.check("andromeda_keylayout_mapeo",
              all(k in generic for k in ("key 304 BUTTON_A", "key 305 BUTTON_B", "key 307 BUTTON_X", "key 308 BUTTON_Y",
                                         "key 310 BUTTON_L1", "key 311 BUTTON_R1", "key 315 BUTTON_START",
                                         "axis 0x10 HAT_X", "axis 0x11 HAT_Y")))
    conf = root / "usr/lib/systemd/system/waydroid-container.service.d/50-quantum-andromeda-gamepads.conf"
    rules = root / "usr/lib/udev/rules.d/70-quantum-andromeda-gamepads.rules"
    setup = base / "andromeda-setup"
    ct = conf.read_text(encoding="utf-8", errors="replace") if conf.is_file() else ""
    rt = rules.read_text(encoding="utf-8", errors="replace") if rules.is_file() else ""
    st = setup.read_text(encoding="utf-8", errors="replace") if setup.is_file() else ""
    chk.check("andromeda_gamepad_hooks", "ExecStartPre=" in ct and "ExecStartPost=" in ct and "andromeda-gamepad-sync" in ct
              and 'SUBSYSTEM=="input"' in rt and "ACTION==" in rt and "andromeda-gamepad-sync" in st)

    # Prueba funcional del detector y del instalador de mapas con sysfs/dev simulados
    import importlib.util
    from importlib.machinery import SourceFileLoader
    loader = SourceFileLoader("qfix_pad", str(script))
    spec = importlib.util.spec_from_loader("qfix_pad", loader)
    mod = importlib.util.module_from_spec(spec)
    loader.exec_module(mod)
    tmp = Path(tempfile.mkdtemp(prefix="qfix-pad-"))
    try:
        input_dir = tmp / "dev/input"
        sysfs = tmp / "sys/class/input"
        input_dir.mkdir(parents=True)
        mod.INPUT_DIR = input_dir
        mod.SYSFS_INPUT = sysfs
        mod.WAYDROID_DIR = tmp / "waydroid"
        mod.KEYLAYOUT_SRC = kl_dir
        mod.KEYLAYOUT_OVERLAY = tmp / "waydroid/overlay/system/usr/keylayout"
        mod.LXC_CONFIG = tmp / "waydroid/lxc/waydroid/config"
        mod.LXC_CONFIG.parent.mkdir(parents=True)
        mod.LXC_CONFIG.write_text("# config LXC de prueba\nlxc.uts.name = waydroid\n")

        def add_dev(ev, name, vendor, product, keys, abs_bits=()):
            (input_dir / ev).write_text("")
            d = sysfs / ev / "device"
            d.mkdir(parents=True)
            (d / "name").write_text(name)
            (d / "id").mkdir()
            (d / "id/vendor").write_text(f"{vendor:04x}")
            (d / "id/product").write_text(f"{product:04x}")
            (d / "id/bustype").write_text("0003")
            caps = d / "capabilities"
            caps.mkdir()
            def words(bits):
                w = [0] * (max(bits) // 64 + 1 if bits else 1)
                for b in bits:
                    w[b // 64] |= 1 << (b % 64)
                return " ".join(f"{x:x}" for x in reversed(w))
            (caps / "key").write_text(words(keys or []))
            (caps / "abs").write_text(words(list(abs_bits) or []))

        add_dev("event0", "Teclado USB", 0x046d, 0xc31c, [30, 48])                 # no es mando
        add_dev("event1", "Sony Interactive Entertainment DualSense Wireless Controller",
                0x054c, 0x0ce6, [0x130, 0x131, 0x133, 0x134, 0x136, 0x137], [0, 1, 2, 3, 4, 5, 16, 17])
        add_dev("event2", "Mando Exótico", 0x1234, 0x5678, [0x120], [0, 1])       # joystick genérico
        pads = mod.gamepads()
        names = [(p["event"], p["vendor"], p["product"], p["kind"]) for p in pads]
        chk.check("andromeda_detecta_dualsense_y_generico",
                  names == [("event1", 0x054c, 0x0ce6, "dualsense"), ("event2", 0x1234, 0x5678, "generic")], str(names))
        mod.install_keylayouts(pads, quiet=True)
        mod.update_lxc_config(pads, quiet=True)
        cfg = mod.LXC_CONFIG.read_text(encoding="utf-8", errors="replace")
        ov = mod.KEYLAYOUT_OVERLAY
        gen = (ov / "Vendor_1234_Product_5678.kl").is_file() and (ov / "Vendor_1234.kl").is_file()
        known = (ov / "Vendor_054c_Product_0ce6.kl").is_file() and (ov / "Vendor_045e_Product_028e.kl").is_file()
        chk.check("andromeda_genera_keylayout_desconocido", gen and known)
        chk.check("andromeda_config_lxc_solo_mandos",
                  "lxc.mount.entry = /dev/input/event1 " in cfg and "lxc.mount.entry = /dev/input/event2 " in cfg
                  and "/dev/input/event0 " not in cfg)
        mod.update_lxc_config([pads[1]], quiet=True)
        cfg2 = mod.LXC_CONFIG.read_text(encoding="utf-8", errors="replace")
        chk.check("andromeda_quita_mando_desconectado",
                  "/dev/input/event1 " not in cfg2 and "/dev/input/event2 " in cfg2 and mod.MARK in cfg2)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def t_shade_ondemand(chk: Checker, root: Path, baseline: bool) -> None:
    app = root / "usr/lib/quantum-shade/shade_app.py"
    acc = root / "usr/lib/quantum-shade/shade/acciones.py"
    ori = root / "usr/lib/quantum-shade/shade/orion.py"
    qml = root / "usr/lib/quantum-shade/qml/Main.qml"
    rule = root / "usr/share/polkit-1/rules.d/50-quantum-ollama.rules"
    txt = app.read_text(encoding="utf-8", errors="replace") if app.is_file() else ""
    atxt = acc.read_text(encoding="utf-8", errors="replace") if acc.is_file() else ""
    otxt = ori.read_text(encoding="utf-8", errors="replace") if ori.is_file() else ""
    qtxt = qml.read_text(encoding="utf-8", errors="replace") if qml.is_file() else ""
    rtxt = rule.read_text(encoding="utf-8", errors="replace") if rule.is_file() else ""
    if baseline:
        chk.check("shade_sin_ondemand_reproduce", "_asegurar_ollama" not in txt and not rule.is_file())
        chk.check("shade_abrir_sin_confirmar_reproduce", '"abrir"' in txt.split("SOLO_MIRAN =")[1].splitlines()[0])
        chk.check("shade_orion_ssrf_reproduce", "_SafeRedirect" not in otxt and "_es_privado" not in otxt)
        return
    chk.check("shade_polkit_acotado",
              rule.is_file() and 'ollama.service' in rtxt and 'verb") === "start"' in rtxt
              and "subject.local && subject.active" in rtxt)
    chk.check("shade_arranca_ollama_bajo_demanda",
              "def _asegurar_ollama(" in txt and "systemctl" in txt and "_asegurar_ollama(esperar=True)" in txt)
    solo_line = txt.split("SOLO_MIRAN =")[1].splitlines()[0] if "SOLO_MIRAN =" in txt else ""
    chk.check("shade_abrir_y_web_requieren_confirmacion", '"abrir"' not in solo_line and '"buscar_web"' not in solo_line)
    chk.check("shade_nombre_usuario_sin_shell", "pwd.getpwuid" in txt and "getent passwd $USER" not in txt)
    chk.check("shade_chats_0600", "0o600" in txt)
    chk.check("shade_qml_links_y_styledtext",
              "/^https?:\\/\\//i.test(" in qtxt and ".replace(/</g,\"&lt;\")" in qtxt)

    # Pruebas funcionales reales sobre acciones.py y orion.py
    import importlib.util
    spec_a = importlib.util.spec_from_file_location("qfix_shade_acc", str(acc))
    mod_a = importlib.util.module_from_spec(spec_a)
    spec_a.loader.exec_module(mod_a)
    chk.check("shade_comando_peligroso_bloquea_rutas_absolutas",
              mod_a._comando_peligroso("/usr/bin/rm -rf /tmp/x")
              and mod_a._comando_peligroso("/usr/bin/pkexec sh")
              and mod_a._comando_peligroso("rm --recursive foo")
              and not mod_a._comando_peligroso("ls -la"))
    chk.check("shade_brillo_sintaxis_brightnessctl", 'f"{abs(c)}%+"' in atxt)

    spec_o = importlib.util.spec_from_file_location("qfix_shade_orion", str(ori))
    mod_o = importlib.util.module_from_spec(spec_o)
    spec_o.loader.exec_module(mod_o)
    chk.check("shade_orion_sin_siempre_interpretes",
              {"python3", "node", "perl", "ruby", "env", "awk"}.issubset(mod_o.SIN_SIEMPRE))
    ssrf_blocked = False
    try:
        mod_o._url_publica("http://127.0.0.1:11434/api/tags")
    except PermissionError:
        ssrf_blocked = True
    ssrf_v6_blocked = False
    try:
        mod_o._url_publica("http://[::1]:11434/api/tags")
    except (PermissionError, OSError):
        ssrf_v6_blocked = True
    chk.check("shade_orion_bloquea_ssrf_v4_v6", ssrf_blocked and ssrf_v6_blocked and "_SafeRedirect" in otxt)

    tmp = Path(tempfile.mkdtemp(prefix="qfix-orion-"))
    try:
        old_inicio = mod_o.INICIO
        mod_o.INICIO = tmp.resolve()
        (tmp / ".ssh").mkdir()
        (tmp / ".ssh/id_rsa").write_text("SECRET_SSH_KEY_12345\n")
        (tmp / "nota.txt").write_text("HOLA_PUBLICO_12345\n")
        lst = mod_o.listar({"ruta": "."}, str(tmp))
        bus = mod_o.buscar_texto({"texto": "12345", "ruta": "."}, str(tmp))
        chk.check("shade_orion_oculta_privado_en_listar_y_buscar",
                  ".ssh" not in lst.get("contenido", "")
                  and all("SECRET_SSH_KEY" not in r for r in bus.get("resultados", []))
                  and any("HOLA_PUBLICO" in r for r in bus.get("resultados", [])))
    finally:
        mod_o.INICIO = old_inicio
        shutil.rmtree(tmp, ignore_errors=True)


def t_beer_security(chk: Checker, root: Path, baseline: bool) -> None:
    nuc = root / "usr/lib/quantum-beer/beer/nucleo.py"
    pe_f = root / "usr/lib/quantum-beer/beer/pe.py"
    tqml = root / "usr/lib/quantum-beer/beer/qml/T.qml"
    ntxt = nuc.read_text(encoding="utf-8", errors="replace") if nuc.is_file() else ""
    qtxt = tqml.read_text(encoding="utf-8", errors="replace") if tqml.is_file() else ""
    if baseline:
        chk.check("beer_vuln_reproduce", "_validar_botella" not in ntxt and "_campo_desktop" not in ntxt)
        chk.check("beer_tqml_sin_plaintext_reproduce", "Text.PlainText" not in qtxt)
        return
    chk.check("beer_tqml_plaintext", "textFormat: Text.PlainText" in qtxt)
    import importlib.util
    spec = importlib.util.spec_from_file_location("qfix_beer_nuc", str(nuc))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    tmp = Path(tempfile.mkdtemp(prefix="qfix-beer-"))
    try:
        mod.BEER = tmp / "beer"
        mod.BOTELLAS = mod.BEER / "botellas"
        mod.APPS = tmp / "apps"
        mod.ICONOS = mod.BEER / "iconos"
        mod.BOTELLAS.mkdir(parents=True)
        # 1. Path traversal en Botella()
        rejected = False
        try:
            mod.Botella("../escape")
        except ValueError:
            rejected = True
        chk.check("beer_rechaza_traversal_botella", rejected)
        # 2. Botella.unix bloquea Z:\ y ..\..
        b = mod.Botella("demo")
        (b.pfx / "drive_c/App").mkdir(parents=True)
        exe = b.pfx / "drive_c/App/app.exe"
        exe.write_bytes(b"MZ")
        chk.check("beer_unix_confinado_drive_c",
                  b.unix("Z:\\etc\\passwd") is None
                  and b.unix("C:\\..\\..\\etc\\passwd") is None
                  and b.unix("C:\\App\\app.exe") == exe.resolve())
        # 3. crear_desktop sanea inyeccion de saltos de linea y Exec=
        a = {"nombre": "App\nExec=extra", "exe": str(exe), "args": "--ok\nExec=invalido %u",
             "carpeta": str(exe.parent), "escritorio_pedido": False}
        dpath = mod.crear_desktop(b, a)
        dtxt = dpath.read_text(encoding="utf-8")
        exec_lines = [l for l in dtxt.splitlines() if l.startswith("Exec=")]
        chk.check("beer_desktop_sin_inyeccion",
                  len(exec_lines) == 1
                  and not any(l.startswith(("Exec=extra", "Exec=invalido")) for l in dtxt.splitlines())
                  and "%%u" in exec_lines[0])
        # 4. leer_lnk no cae en bucle infinito ante archivo truncado
        bad_lnk = tmp / "bad.lnk"
        # Header 0x4C con flags=0x02 (LinkInfo), cab=0x24, bu=0x24 sin terminador \0\0
        import struct
        hdr = bytearray(0x4C)
        hdr[0:4] = b"\x4c\x00\x00\x00"
        struct.pack_into("<I", hdr, 0x14, 0x02)
        li = bytearray(0x28)
        struct.pack_into("<III", li, 0, 0x28, 0x24, 1)
        struct.pack_into("<I", li, 28, 0x24)
        li[0x24:0x28] = b"ABCD"
        bad_lnk.write_bytes(bytes(hdr + li))
        res_lnk = mod.leer_lnk(bad_lnk)
        chk.check("beer_lnk_truncado_no_cuelga", isinstance(res_lnk, dict))
        chk.check("beer_precarga_lock_pid0", "if pid <= 0:" in ntxt)
        chk.check("beer_pe_limite_imports", "range(4096)" in pe_f.read_text(encoding="utf-8", errors="replace"))
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def t_migrate_security(chk: Checker, root: Path, baseline: bool) -> None:
    imp = root / "usr/lib/quantum-migrate/quantum_migrate/importer.py"
    tqml = root / "usr/lib/quantum-migrate/quantum_migrate/qml/T.qml"
    itxt = imp.read_text(encoding="utf-8", errors="replace") if imp.is_file() else ""
    qtxt = tqml.read_text(encoding="utf-8", errors="replace") if tqml.is_file() else ""
    if baseline:
        chk.check("migrate_sin_safe_subpath_reproduce", "_safe_subpath" not in itxt and "Text.PlainText" not in qtxt)
        return
    chk.check("migrate_tqml_plaintext", "textFormat: Text.PlainText" in qtxt)
    import importlib.util
    spec = importlib.util.spec_from_file_location("qfix_mig_imp", str(imp))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    tmp = Path(tempfile.mkdtemp(prefix="qfix-mig-"))
    try:
        base = tmp / "usb"
        base.mkdir()
        (base / "ok.txt").write_text("hola")
        outside = tmp / "secreto.txt"
        outside.write_text("secreto")
        (base / "link.txt").symlink_to(outside)
        chk.check("migrate_safe_subpath_bloquea_escapes",
                  mod._safe_subpath(base, "ok.txt") == (base / "ok.txt").resolve()
                  and mod._safe_subpath(base, "/etc/passwd") is None
                  and mod._safe_subpath(base, "../secreto.txt") is None
                  and mod._safe_subpath(base, "link.txt") is None)
        chk.check("migrate_safe_name_y_vdf_escape",
                  "/" not in mod._safe_name("../../fuera") and ".." not in mod._safe_name("../../fuera")
                  and '\\"' in mod.vdf_dump({'a"b': 'c\nd'}))
        # Copier.tree omite symlinks de archivo
        dst = tmp / "dst"
        src_dir = base / "docs"
        src_dir.mkdir()
        (src_dir / "real.txt").write_text("ok")
        (src_dir / "sym.txt").symlink_to(outside)
        cp = mod.Copier(base, {}, lambda *_: None)
        errs = []
        n = cp.tree("docs", dst, "Docs", errs)
        chk.check("migrate_copier_omite_symlinks",
                  n == 1 and (dst / "real.txt").is_file() and not (dst / "sym.txt").exists())
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def t_actualizaciones_hardening(chk: Checker, root: Path, baseline: bool) -> None:
    sh = root / "usr/lib/quantum/actualizaciones/actualizar"
    app = root / "usr/lib/quantum-actualizaciones/quantum_actualizaciones/app.py"
    tqml = root / "usr/lib/quantum-actualizaciones/quantum_actualizaciones/qml/T.qml"
    stxt = sh.read_text(encoding="utf-8", errors="replace") if sh.is_file() else ""
    atxt = app.read_text(encoding="utf-8", errors="replace") if app.is_file() else ""
    qtxt = tqml.read_text(encoding="utf-8", errors="replace") if tqml.is_file() else ""
    if baseline:
        chk.check("act_sin_respaldo_mirrorlist_reproduce", "mirrorlist.quantum-respaldo" not in stxt)
        return
    r = subprocess.run(["bash", "-n", str(sh)], capture_output=True, text=True)
    chk.check("act_bash_sintaxis_ok", r.returncode == 0, r.stderr)
    chk.check("act_respaldo_mirrorlist_y_keyring",
              "mirrorlist.quantum-respaldo" in stxt and "geo.mirror.pkgbuild.com" in stxt
              and "quantum-keyring" in stxt and "ERROR pacman sigue ocupado" in stxt and "fuser" in stxt)
    chk.check("act_novedades_tope_y_plaintext",
              "2 * 1024 * 1024" in atxt and "Text.PlainText" in qtxt)


def t_salud_hardening(chk: Checker, root: Path, baseline: bool) -> None:
    rep = root / "usr/lib/quantum/repair"
    app = root / "usr/lib/quantum-salud/quantum_salud/app.py"
    tqml = root / "usr/lib/quantum-salud/quantum_salud/qml/T.qml"
    rtxt = rep.read_text(encoding="utf-8", errors="replace") if rep.is_file() else ""
    atxt = app.read_text(encoding="utf-8", errors="replace") if app.is_file() else ""
    qtxt = tqml.read_text(encoding="utf-8", errors="replace") if tqml.is_file() else ""
    if baseline:
        chk.check("salud_rm_vartmp_reproduce", "rm -rf /var/tmp/*" in rtxt and "PRIV_HELPER" not in atxt)
        return
    r = subprocess.run(["bash", "-n", str(rep)], capture_output=True, text=True)
    chk.check("salud_bash_sintaxis_ok", r.returncode == 0, r.stderr)
    chk.check("salud_vartmp_seguro", "rm -rf /var/tmp/*" not in rtxt and "-mtime +7" in rtxt and "systemd-private-*" in rtxt)
    chk.check("salud_app_hardening",
              'PRIV_HELPER = "/usr/lib/quantum/repair"' in atxt and "[PRIV_HELPER," in atxt
              and "_safe_mtime" in atxt and 'p.startswith(home + "/")' in atxt
              and "Text.PlainText" in qtxt)


def t_link_hardening(chk: Checker, root: Path, baseline: bool) -> None:
    app = root / "usr/lib/quantum-link/quantum_link/app.py"
    tqml = root / "usr/lib/quantum-link/quantum_link/qml/T.qml"
    atxt = app.read_text(encoding="utf-8", errors="replace") if app.is_file() else ""
    qtxt = tqml.read_text(encoding="utf-8", errors="replace") if tqml.is_file() else ""
    if baseline:
        chk.check("link_sin_validacion_dbus_reproduce", "_DBUS_SEG" not in atxt and "Text.PlainText" not in qtxt)
        return
    chk.check("link_dbus_async_y_plaintext",
              "_DBUS_SEG" in atxt and "_browseDone" in atxt and "threading.Thread" in atxt and "Text.PlainText" in qtxt)


def t_center_hardening(chk: Checker, root: Path, baseline: bool) -> None:
    perf = root / "usr/lib/quantum/performance"
    av = root / "usr/lib/quantum/antivirus"
    ptxt = perf.read_text(encoding="utf-8", errors="replace") if perf.is_file() else ""
    atxt = av.read_text(encoding="utf-8", errors="replace") if av.is_file() else ""
    if baseline:
        chk.check("center_perf_sin_sha256_reproduce", "REPO_SHA256" not in ptxt)
        return
    chk.check("center_bash_sintaxis_ok",
              subprocess.run(["bash", "-n", str(perf)]).returncode == 0
              and subprocess.run(["bash", "-n", str(av)]).returncode == 0)
    chk.check("center_perf_sha256_https_y_syu",
              "REPO_SHA256=" in ptxt and "sha256sum -c" in ptxt and "--proto '=https'" in ptxt
              and "pacman -Syu --needed --noconfirm scx-scheds" in ptxt
              and "pacman -Syu --needed --noconfirm clamav" in atxt)


def t_calamares_wincheck(chk: Checker, root: Path, baseline: bool) -> None:
    wc = root / "usr/lib/quantum/quantum-windows-check"
    txt = wc.read_text(encoding="utf-8", errors="replace") if wc.is_file() else ""
    if baseline:
        chk.check("wincheck_tmp_fijo_reproduce", '"/tmp/quantum-win"' in txt)
        return
    chk.check("wincheck_mkdtemp_seguro",
              '"/tmp/quantum-win"' not in txt and 'tempfile.mkdtemp(prefix="quantum-win-")' in txt and "os.rmdir(d)" in txt)


def t_settings_hardening(chk: Checker, root: Path, baseline: bool) -> None:
    ckr = root / "usr/lib/quantum/cachyos-kernel-repo"
    prn = root / "usr/lib/quantum/quantum-printers"
    ctxt = ckr.read_text(encoding="utf-8", errors="replace") if ckr.is_file() else ""
    ptxt = prn.read_text(encoding="utf-8", errors="replace") if prn.is_file() else ""
    if baseline:
        chk.check("settings_key_64bit_reproduce", "KEY=F3B607488DB35A47" in ctxt)
        return
    chk.check("settings_bash_sintaxis_ok",
              subprocess.run(["bash", "-n", str(ckr)]).returncode == 0
              and subprocess.run(["bash", "-n", str(prn)]).returncode == 0)
    chk.check("settings_fingerprint_160bit_y_printers",
              "KEY=882DCFE48E2051D48E2562ABF3B607488DB35A47" in ctxt
              and "name_pattern='^[A-Za-z0-9_][A-Za-z0-9_.-]{0,126}$'" in ptxt)


def t_ayuda_hardening(chk: Checker, root: Path, baseline: bool) -> None:
    app = root / "usr/lib/quantum-ayuda/quantum_ayuda/app.py"
    tqml = root / "usr/lib/quantum-ayuda/quantum_ayuda/qml/T.qml"
    atxt = app.read_text(encoding="utf-8", errors="replace") if app.is_file() else ""
    qtxt = tqml.read_text(encoding="utf-8", errors="replace") if tqml.is_file() else ""
    if baseline:
        chk.check("ayuda_sin_ipv6_reproduce", "<ipv6>" not in atxt and "Text.PlainText" not in qtxt)
        return
    chk.check("ayuda_hardening_ok",
              "<ipv6>" in atxt and "<oculto>" in atxt and "^https?://" in atxt
              and "_collected = pyqtSignal" in atxt and "_stateReq = pyqtSignal" in atxt
              and "Text.PlainText" in qtxt)


def t_drivers_hardening(chk: Checker, root: Path, baseline: bool) -> None:
    inst = root / "usr/lib/quantum/drivers/install-nvidia"
    app = root / "usr/lib/quantum-drivers/quantum_drivers/app.py"
    tqml = root / "usr/lib/quantum-drivers/quantum_drivers/qml/T.qml"
    itxt = inst.read_text(encoding="utf-8", errors="replace") if inst.is_file() else ""
    atxt = app.read_text(encoding="utf-8", errors="replace") if app.is_file() else ""
    qtxt = tqml.read_text(encoding="utf-8", errors="replace") if tqml.is_file() else ""
    if baseline:
        chk.check("drivers_partial_upgrade_reproduce", "pacman -S --needed --noconfirm ${headers" in itxt)
        return
    chk.check("drivers_bash_sintaxis_ok", subprocess.run(["bash", "-n", str(inst)]).returncode == 0)
    chk.check("drivers_sin_partial_upgrade_y_quote",
              "pacman -Su --needed --noconfirm ${headers" in itxt and "quantum-keyring" in itxt
              and "shlex.quote" in atxt and "yay -Syu" in atxt and "Text.PlainText" in qtxt)


def t_decor_resize_grab(chk: Checker, root: Path, baseline: bool) -> None:
    so = root / "usr/lib/wayfire/libquantum-decor.so"
    meta = root / "usr/share/wayfire/metadata/quantum-decor.xml"
    if not so.is_file():
        chk.check("decor_so_presente", False, str(so))
        return
    data = so.read_bytes()
    chk.check("decor_agarre_redimensionar_en_binario",
              b"quantum-resize-grab" in data and b"resize_edge" in data, f"tam={len(data)}")
    mt = meta.read_text(encoding="utf-8", errors="replace") if meta.is_file() else ""
    chk.check("decor_metadata_resize_edge", 'name="resize_edge"' in mt and "<default>8</default>" in mt)


INTERNAL = {
    "store_launch": t_store_launch,
    "store_http_json": t_store_http_json,
    "cursors_zipbomb": t_cursors_zipbomb,
    "about_info": t_about_info,
    "macdock_ids": t_macdock_ids,
    "ai_byok": t_ai_byok,
    "shell_lazy": t_shell_lazy,
    "files_tabs_resize": t_files_tabs_resize,
    "ui_polish": t_ui_polish,
    "installer_engine": t_installer_engine,
    "secureboot_log": t_secureboot_log,
    "foton_library": t_foton_library,
    "andromeda_gamepads": t_andromeda_gamepads,
    "decor_resize_grab": t_decor_resize_grab,
    "shade_ondemand": t_shade_ondemand,
    "beer_security": t_beer_security,
    "migrate_security": t_migrate_security,
    "actualizaciones_hardening": t_actualizaciones_hardening,
    "salud_hardening": t_salud_hardening,
    "link_hardening": t_link_hardening,
    "center_hardening": t_center_hardening,
    "calamares_wincheck": t_calamares_wincheck,
    "settings_hardening": t_settings_hardening,
    "ayuda_hardening": t_ayuda_hardening,
    "drivers_hardening": t_drivers_hardening,
}


def run_internal(test: str, mode: str, pkg_root: Path) -> int:
    chk = Checker()
    print(f"== {test} ({'baseline: se espera el fallo' if mode == 'baseline' else 'fixed: se espera corregido'}) [{pkg_root}]")
    try:
        INTERNAL[test](chk, pkg_root, mode == "baseline")
    except Exception as exc:  # noqa: BLE001
        import traceback
        traceback.print_exc()
        chk.check("sin_excepcion_inesperada", False, f"{type(exc).__name__}: {exc}")
    print(f"-- {test}: {'OK' if chk.ok else 'FALLO'} ({chk.total} comprobaciones)")
    return 0 if chk.ok else 1


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--mode", choices=["baseline", "fixed"], required=True)
    ap.add_argument("--base-dir", default=os.environ.get("QUANTUM_BASE_DIR", str(DEFAULT_BASE)))
    ap.add_argument("--root", help="Prefijo raíz para modo fixed (árbol extraído o / en la VM)")
    ap.add_argument("--tests", default="", help="Lista separada por comas (por defecto todas las del manifiesto)")
    ap.add_argument("--json-out", help="Escribe el resumen JSON en este archivo")
    ap.add_argument("--internal", help=argparse.SUPPRESS)
    ap.add_argument("--pkg-root", help=argparse.SUPPRESS)
    args = ap.parse_args()

    if args.internal:
        return run_internal(args.internal, args.mode, Path(args.pkg_root))

    manifest = load_manifest()
    selected = {t.strip() for t in args.tests.split(",") if t.strip()}
    base_dir = Path(args.base_dir)
    if args.mode == "fixed" and not args.root:
        ap.error("--root es obligatorio en modo fixed")
    fixed_root = Path(args.root) if args.root else None

    results = []
    all_ok = True
    for pkg in manifest["packages"]:
        if args.mode == "baseline" and pkg.get("kind") != "overlay":
            continue
        for test in pkg.get("tests", []):
            if selected and test not in selected:
                continue
            if args.mode == "baseline":
                proot = base_dir / pkg["base_dir"]
            else:
                proot = fixed_root
            cmd = [sys.executable, str(Path(__file__).resolve()), "--internal", test, "--mode", args.mode,
                   "--pkg-root", str(proot)]
            r = subprocess.run(cmd, capture_output=True, text=True, timeout=240)
            out = (r.stdout or "") + (r.stderr or "")
            print(out, end="" if out.endswith("\n") else "\n", flush=True)
            results.append({"test": test, "package": pkg["name"], "ok": r.returncode == 0,
                            "root": str(proot)})
            if r.returncode != 0:
                all_ok = False

    passed = sum(1 for x in results if x["ok"])
    print(f"\nRESUMEN modo={args.mode}: {passed}/{len(results)} pruebas OK"
          + ("" if all_ok else " — HAY FALLOS"))
    if args.json_out:
        Path(args.json_out).write_text(json.dumps({
            "mode": args.mode, "ok": all_ok, "passed": passed, "total": len(results), "tests": results,
        }, ensure_ascii=False, indent=2), encoding="utf-8")
    return 0 if all_ok else 1


if __name__ == "__main__":
    sys.exit(main())
