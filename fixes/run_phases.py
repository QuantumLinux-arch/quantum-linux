#!/usr/bin/env python3
"""Sistema de fases para corregir, compilar y probar los fallos de Quantum Linux 2.7.

Ejecutar dentro de WSL (Arch) como root:
    python3 fixes/run_phases.py all
    python3 fixes/run_phases.py status
    python3 fixes/run_phases.py baseline | patch | build | verify | vm

Cada fase escribe su log y su estado en fixes-out/ (por defecto junto a la bitácora).
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import pwd
import re
import shlex
import shutil
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parent
DEFAULT_LOG = REPO.parent / "Quantum Linux - Log"
LOG_DIR = Path(os.environ.get("QUANTUM_LOG_DIR", str(DEFAULT_LOG)))
MANIFEST_FILE = HERE / "phases.json"
_MANIFEST_DIRS = json.loads(MANIFEST_FILE.read_text(encoding="utf-8")) if MANIFEST_FILE.is_file() else {}
BASE_DIR = Path(os.environ.get("QUANTUM_BASE_DIR", str(LOG_DIR / _MANIFEST_DIRS.get("base_dir", "repo-real"))))
OUT_DIR = Path(os.environ.get("QUANTUM_FIX_OUT", str(LOG_DIR / _MANIFEST_DIRS.get("output_dir", "fixes-out"))))
WORK_DIR = Path(os.environ.get("QUANTUM_FIX_WORK", "/home/builder/qfix"))
PKGS_DIR = OUT_DIR / "pkgs"
LOGS_DIR = OUT_DIR / "logs"
STATE_FILE = OUT_DIR / "state.json"
BUILDER_NAME = os.environ.get("QUANTUM_BUILDER", "builder")
ORDER = ["baseline", "patch", "build", "verify", "vm"]


def shq(value: str) -> str:
    return "'" + str(value).replace("'", "'\\''") + "'"


def load_manifest() -> dict:
    return json.loads(MANIFEST_FILE.read_text(encoding="utf-8"))


def load_state() -> dict:
    if STATE_FILE.is_file():
        try:
            return json.loads(STATE_FILE.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            pass
    return {"phases": {}, "packages": {}, "artifacts": []}


def save_state(state: dict) -> None:
    state["updated"] = time.strftime("%Y-%m-%d %H:%M:%S")
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    tmp = STATE_FILE.with_suffix(".json.tmp")
    tmp.write_text(json.dumps(state, ensure_ascii=False, indent=2), encoding="utf-8")
    tmp.replace(STATE_FILE)


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def parse_pkginfo(path: Path) -> dict:
    fields: dict[str, list[str]] = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.startswith("#") or " = " not in line:
            continue
        k, v = line.split(" = ", 1)
        fields.setdefault(k, []).append(v)
    return fields


def pkginfo_version(path: Path) -> str:
    return parse_pkginfo(path).get("pkgver", [""])[0]


def builder_user():
    if os.geteuid() != 0:
        return None
    try:
        return pwd.getpwnam(BUILDER_NAME)
    except KeyError:
        return None


def chown_tree(path: Path, uid: int, gid: int) -> None:
    try:
        os.lchown(path, uid, gid)
    except OSError:
        pass
    for cur, dirs, files in os.walk(path):
        for name in dirs + files:
            try:
                os.lchown(os.path.join(cur, name), uid, gid)
            except OSError:
                pass


def run_capture(cmd, log_path: Path, cwd=None, env=None, timeout=None, echo=False, tail_on_error=False):
    log_path.parent.mkdir(parents=True, exist_ok=True)
    started = time.time()
    try:
        r = subprocess.run(cmd, cwd=cwd, env=env, capture_output=True, text=True, timeout=timeout)
        out = (r.stdout or "") + (r.stderr or "")
        rc = r.returncode
    except subprocess.TimeoutExpired as exc:
        out = (exc.stdout or "") + (exc.stderr or "") if isinstance(exc.stdout, str) else ""
        out += f"\n[TIMEOUT tras {timeout}s]\n"
        rc = 124
    with open(log_path, "a", encoding="utf-8") as f:
        f.write(f"$ {' '.join(shlex.quote(str(c)) for c in cmd)}\n")
        f.write(out)
        if not out.endswith("\n"):
            f.write("\n")
        f.write(f"[rc={rc} tiempo={time.time() - started:.2f}s]\n\n")
    if echo:
        print(out, end="" if out.endswith("\n") else "\n", flush=True)
    elif tail_on_error and rc != 0:
        tail = "\n".join(out.splitlines()[-25:])
        print(tail, file=sys.stderr, flush=True)
    return rc, out


def run_makepkg(work_dir: Path, build_dir: Path, pkg_dest: Path, log_path: Path) -> int:
    build_dir.mkdir(parents=True, exist_ok=True)
    pkg_dest.mkdir(parents=True, exist_ok=True)
    bu = builder_user()
    if bu is not None:
        chown_tree(build_dir, bu.pw_uid, bu.pw_gid)
        chown_tree(pkg_dest, bu.pw_uid, bu.pw_gid)
    inner = (f"cd {shq(work_dir)} && BUILDDIR={shq(build_dir)} PKGDEST={shq(pkg_dest)} "
             f"makepkg -f -d --noconfirm --cleanbuild")
    if bu is not None:
        cmd = ["runuser", "-u", bu.pw_name, "--", "env", f"HOME={bu.pw_dir}",
               "PATH=/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin",
               "bash", "-c", inner]
    else:
        cmd = ["bash", "-c", inner]
    return run_capture(cmd, log_path, timeout=1800, tail_on_error=True)[0]


def ensure_dirs() -> None:
    for d in (OUT_DIR, LOGS_DIR, PKGS_DIR):
        d.mkdir(parents=True, exist_ok=True)
    WORK_DIR.mkdir(parents=True, exist_ok=True)
    # Los logs se abren en modo append por fase; se limpian al empezar 'all'.


def base_dir_error() -> str:
    lines = [
        f"No existe el directorio de paquetes oficiales: {BASE_DIR}",
        "Este pipeline no es autonomo: necesita los paquetes oficiales 2.7 extraidos",
        "(carpetas quantum-*-1.0.0-* con .PKGINFO) en repo-real/.",
        "Copia repo-real/ ahi o define las variables de entorno:",
        "  QUANTUM_BASE_DIR=/ruta/a/repo-real   (paquetes oficiales extraidos)",
        "  QUANTUM_LOG_DIR=/ruta/a/quantum-log  (carpeta que contiene repo-real/)",
        "  QUANTUM_FIX_OUT=/ruta/salida         (opcional: paquetes y estado)",
        "Ver fixes/README.md (seccion 'Datos externos necesarios').",
    ]
    return chr(10).join(lines) + chr(10)


# --------------------------------------------------------------------------- Fase 0
def phase_baseline(manifest: dict, state: dict) -> bool:
    log = LOGS_DIR / "00-baseline.log"
    log.write_text("", encoding="utf-8")
    if not BASE_DIR.is_dir():
        msg = base_dir_error()
        log.write_text(msg, encoding="utf-8")
        print(msg, end="", file=sys.stderr)
        return False
    ok = True
    with open(log, "a", encoding="utf-8") as f:
        f.write("== Verificación de versiones base (paquetes oficiales extraídos) ==\n")
        for pkg in manifest["packages"]:
            if pkg["kind"] != "overlay":
                f.write(f"- {pkg['name']}: paquete local {pkg['target_version']} (sin base oficial para baseline)\n")
                continue
            base = BASE_DIR / pkg["base_dir"]
            pi = base / ".PKGINFO"
            if not base.is_dir() or not pi.is_file():
                f.write(f"FALLO {pkg['name']}: no existe {base}\n")
                ok = False
                continue
            ver = pkginfo_version(pi)
            good = ver == pkg["base_version"]
            ok = ok and good
            f.write(f"{'OK' if good else 'FALLO'} {pkg['name']}: base {ver} (esperada {pkg['base_version']}) en {base}\n")
    if not ok:
        print(log.read_text(encoding="utf-8"), end="")
        return False
    json_out = OUT_DIR / "baseline.json"
    cmd = [sys.executable, str(HERE / "tests/verify_fixes.py"), "--mode", "baseline",
           "--base-dir", str(BASE_DIR), "--json-out", str(json_out)]
    rc, out = run_capture(cmd, log, cwd=str(REPO), timeout=600)
    print(out, end="" if out.endswith("\n") else "\n", flush=True)
    state["baseline"] = json.loads(json_out.read_text(encoding="utf-8")) if json_out.is_file() else {}
    return rc == 0


# --------------------------------------------------------------------------- Fase 1
def apply_mtree_modes(mtree_path: Path, target_root: Path) -> int:
    """Restaura los permisos originales del paquete desde su .MTREE.

    Los paquetes extraídos en /mnt/c (drvfs) pierden los modos (todo queda 777);
    empaquetar así dejaría directorios/archivos world-writable. El .MTREE del
    paquete oficial guarda el modo exacto de cada entrada.
    """
    if not mtree_path.is_file():
        return 0
    r = subprocess.run(["zstd", "-dc", str(mtree_path)], capture_output=True, text=True, timeout=60)
    if r.returncode != 0:
        raise RuntimeError(f"no se pudo leer {mtree_path}: {r.stderr.strip()[:200]}")
    mode = 0o644
    changed = 0
    for line in r.stdout.splitlines():
        if not line or line.startswith("#"):
            continue
        parts = line.split()
        if parts[0] == "/set":
            for tok in parts[1:]:
                if tok.startswith("mode="):
                    try:
                        mode = int(tok[5:], 8)
                    except ValueError:
                        pass
            continue
        if not parts[0].startswith("./"):
            continue  # /unset u otros
        rel = parts[0][2:]
        if rel in ("", "."):
            continue
        rel = re.sub(r"\\([0-7]{3})", lambda m: chr(int(m.group(1), 8)), rel)
        ent_mode = mode
        is_link = False
        for tok in parts[1:]:
            if tok.startswith("mode="):
                try:
                    ent_mode = int(tok[5:], 8)
                except ValueError:
                    pass
            elif tok == "type=link":
                is_link = True
        target = target_root / rel
        if not target.exists() and not target.is_symlink():
            continue
        if is_link or target.is_symlink():
            continue
        os.chmod(target, ent_mode)
        changed += 1
    return changed


def apply_patch(pkg: dict, wd: Path, log: Path) -> bool:
    src = BASE_DIR / pkg["base_dir"]
    root = wd / "root"
    if not (src / ".PKGINFO").is_file():
        print(f"FALLO {pkg['name']}: falta {src}", file=sys.stderr)
        return False
    ignore = shutil.ignore_patterns(".PKGINFO", ".MTREE", ".BUILDINFO", ".INSTALL", ".CHANGELOG")
    shutil.copytree(src, root, symlinks=True, ignore=ignore)
    install_src = src / ".INSTALL"
    if install_src.is_file():
        shutil.copy2(install_src, wd / f"{pkg['name']}.install")
    patchfile = HERE / pkg["patch"]
    if not patchfile.is_file():
        print(f"FALLO {pkg['name']}: falta parche {patchfile}", file=sys.stderr)
        return False
    lines = [f"== {pkg['name']}: aplicar {patchfile.relative_to(HERE)} sobre {src.name}\n"]
    r = subprocess.run(["patch", "-p1", "--batch", "--forward", "-i", str(patchfile)],
                       cwd=str(root), capture_output=True, text=True)
    lines.append((r.stdout or "") + (r.stderr or ""))
    lines.append(f"[patch rc={r.returncode}]\n")
    if r.returncode != 0:
        log.write_text("".join(lines), encoding="utf-8")
        print("".join(lines[-8:]), file=sys.stderr)
        return False

    changed = []
    for ln in patchfile.read_text(encoding="utf-8").splitlines():
        if ln.startswith("+++ b/"):
            rel = ln[6:].strip()
            if "\t" in rel:
                rel = rel.split("\t", 1)[0]
            changed.append(rel)
    restored = apply_mtree_modes(src / ".MTREE", root)
    lines.append(f"permisos restaurados desde .MTREE oficial: {restored} entradas\n")
    syntax_ok = True
    for rel in changed:
        target = root / rel
        if not target.is_file():
            lines.append(f"FALLO: el parche declara {rel} pero no existe\n")
            syntax_ok = False
            continue
        data = target.read_bytes()
        text = data.decode("utf-8", errors="replace")
        shebang = text.splitlines()[0] if text.splitlines() else ""
        if rel.endswith(".py") or "python" in shebang:
            try:
                compile(text, str(target), "exec")
                lines.append(f"OK sintaxis Python: {rel}\n")
            except SyntaxError as exc:
                lines.append(f"FALLO sintaxis Python en {rel}: {exc}\n")
                syntax_ok = False
        elif rel.endswith(".sh") or re.match(r"^#!.*\b(ba)?sh\b", shebang):
            rr = subprocess.run(["bash", "-n", str(target)], capture_output=True, text=True)
            lines.append(f"{'OK' if rr.returncode == 0 else 'FALLO'} sintaxis shell: {rel} {rr.stderr.strip()[:120]}\n")
            syntax_ok = syntax_ok and rr.returncode == 0
        elif rel.endswith(".qml"):
            qm = Path("/usr/lib/qt6/bin/qmllint")
            if qm.is_file():
                rr = subprocess.run([str(qm), str(target)], capture_output=True, text=True, timeout=120)
                txt = (rr.stdout or "") + (rr.stderr or "")
                bad = "syntax.duplicate-ids" in txt or "Syntax error" in txt
                lines.append(f"{'FALLO' if bad else 'OK'} QML Qt6: {rel} rc={rr.returncode} duplicados={bad}\n")
                syntax_ok = syntax_ok and not bad
            else:
                lines.append(f"INFO: qmllint Qt6 no disponible; se omite lint de {rel}\n")
        # bytecode obsoleto: si se parchea un .py, borrar sus .pyc en __pycache__
        if rel.endswith(".py"):
            stem = Path(rel).stem
            pycache = target.parent / "__pycache__"
            if pycache.is_dir():
                for pyc in pycache.glob(f"{stem}.*.pyc"):
                    pyc.unlink()
                    lines.append(f"borrado pyc obsoleto: {pyc.relative_to(root)}\n")
    log.write_text("".join(lines), encoding="utf-8")
    print("".join(lines), end="", flush=True)
    return syntax_ok


def phase_patch(manifest: dict, state: dict) -> bool:
    if not BASE_DIR.is_dir():
        print(base_dir_error(), end="", file=sys.stderr)
        return False
    if WORK_DIR.exists():
        shutil.rmtree(WORK_DIR)
    (WORK_DIR / "logs").mkdir(parents=True, exist_ok=True)
    ok = True
    for pkg in manifest["packages"]:
        wd = WORK_DIR / pkg["name"]
        wd.mkdir(parents=True, exist_ok=True)
        log = LOGS_DIR / f"01-patch-{pkg['name']}.log"
        if pkg["kind"] == "overlay":
            good = apply_patch(pkg, wd, log)
        elif pkg["kind"] == "local":
            src = REPO / pkg["source_package"]
            if not src.is_dir():
                print(f"FALLO {pkg['name']}: falta paquete local {src}", file=sys.stderr)
                good = False
            else:
                shutil.copytree(src, wd, dirs_exist_ok=True,
                                ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
                # Normalizar permisos de la copia local (drvfs los deja en 777)
                for cur, dirs, files in os.walk(wd):
                    os.chmod(cur, 0o755)
                    for fn in files:
                        os.chmod(os.path.join(cur, fn), 0o644)
                pkgbuild = (wd / "PKGBUILD").read_text(encoding="utf-8")
                mv = re.search(r"^pkgver=(.+)$", pkgbuild, re.M)
                mr = re.search(r"^pkgrel=(.+)$", pkgbuild, re.M)
                actual = f"{mv.group(1).strip() if mv else '?'}-{mr.group(1).strip() if mr else '?'}"
                good = actual == pkg["target_version"]
                log.write_text(f"== {pkg['name']}: paquete local {src} versión {actual} "
                               f"(esperada {pkg['target_version']})\n", encoding="utf-8")
                print(log.read_text(encoding="utf-8"), end="", flush=True)
        else:
            good = False
        ok = ok and good
        state.setdefault("patch", {})[pkg["name"]] = {"ok": good, "log": str(log)}
    if os.geteuid() == 0:
        try:
            bu = pwd.getpwnam(BUILDER_NAME)
            chown_tree(WORK_DIR, bu.pw_uid, bu.pw_gid)
        except KeyError:
            pass
    return ok


# --------------------------------------------------------------------------- Fase 2
def shell_array(name: str, values: list[str]) -> str:
    if not values:
        return ""
    return f"{name}=(" + " ".join(shq(v) for v in values) + ")\n"


def generate_pkgbuild(pkg: dict, wd: Path) -> None:
    src = BASE_DIR / pkg["base_dir"]
    f = parse_pkginfo(src / ".PKGINFO")
    pkgver, pkgrel = pkg["target_version"].rsplit("-", 1)
    base_pkgver = pkg["base_version"].rsplit("-", 1)[0]
    if pkgver != base_pkgver:
        raise RuntimeError(f"{pkg['name']}: pkgver {pkgver} != base {base_pkgver}")
    out = [
        f"# Generado por fixes/run_phases.py a partir de {pkg['base_dir']}/.PKGINFO\n",
        f"pkgname={pkg['name']}\n",
        f"pkgver={pkgver}\n",
        f"pkgrel={pkgrel}\n",
        f"pkgdesc={shq(f.get('pkgdesc', [pkg['name']])[0])}\n",
        f"arch=({shq(f.get('arch', ['any'])[0])})\n",
        f"url={shq(f.get('url', ['https://quantumlinux-arch.github.io'])[0])}\n",
        shell_array("license", f.get("license", ["GPL-3.0-or-later"])),
        shell_array("depends", f.get("depend", [])),
        shell_array("optdepends", f.get("optdepend", [])),
        shell_array("provides", f.get("provides", [])),
        shell_array("conflicts", f.get("conflict", [])),
        shell_array("replaces", f.get("replaces", [])),
        shell_array("backup", f.get("backup", [])),
    ]
    install_name = f"{pkg['name']}.install"
    if (wd / install_name).is_file():
        out.append(f"install={install_name}\n")
    out += [
        "options=('!strip' '!debug')\n\n",
        "package() {\n",
        '  cp -a "$startdir/root/." "$pkgdir/"\n',
        '  chown -R 0:0 "$pkgdir"\n',
        "}\n",
    ]
    (wd / "PKGBUILD").write_text("".join(out), encoding="utf-8")


def phase_build(manifest: dict, state: dict) -> bool:
    if not BASE_DIR.is_dir():
        print(base_dir_error(), end="", file=sys.stderr)
        return False
    if PKGS_DIR.exists():
        shutil.rmtree(PKGS_DIR)
    PKGS_DIR.mkdir(parents=True)
    (WORK_DIR / "makepkg").mkdir(parents=True, exist_ok=True)
    (WORK_DIR / "out").mkdir(parents=True, exist_ok=True)
    ok = True
    artifacts = []
    for pkg in manifest["packages"]:
        wd = WORK_DIR / pkg["name"]
        log = LOGS_DIR / f"02-build-{pkg['name']}.log"
        log.write_text("", encoding="utf-8")
        if pkg["kind"] == "overlay":
            generate_pkgbuild(pkg, wd)
        bu = builder_user()
        if bu is not None:
            chown_tree(wd, bu.pw_uid, bu.pw_gid)
            chown_tree(WORK_DIR / "makepkg", bu.pw_uid, bu.pw_gid)
            chown_tree(WORK_DIR / "out", bu.pw_uid, bu.pw_gid)
        bdir = WORK_DIR / "makepkg" / pkg["name"]
        pkgdest = WORK_DIR / "out" / pkg["name"]
        rc = run_makepkg(wd, bdir, pkgdest, log)
        built = sorted(pkgdest.glob("*.pkg.tar.zst")) if pkgdest.is_dir() else []
        expected_re = re.compile(rf"^{re.escape(pkg['name'])}-{re.escape(pkg['target_version'])}-(any|x86_64)\.pkg\.tar\.zst$")
        good = rc == 0 and len(built) == 1 and bool(expected_re.match(built[0].name))
        if not good:
            print(f"FALLO build {pkg['name']}: rc={rc}, paquetes={[p.name for p in built]}", file=sys.stderr)
            try:
                tail = log.read_text(encoding="utf-8", errors="replace").splitlines()[-25:]
                print("\n".join(tail), file=sys.stderr)
            except OSError:
                pass
            state.setdefault("build", {})[pkg["name"]] = {"ok": False, "log": str(log)}
            ok = False
            continue
        dest = PKGS_DIR / built[0].name
        shutil.copy2(built[0], dest)
        digest = sha256_file(dest)
        size = dest.stat().st_size
        artifacts.append({"name": pkg["name"], "version": pkg["target_version"], "file": dest.name,
                          "sha256": digest, "size": size})
        print(f"OK build {pkg['name']} {pkg['target_version']} -> {dest.name} ({size} bytes) sha256={digest[:16]}…", flush=True)
        state.setdefault("build", {})[pkg["name"]] = {"ok": True, "log": str(log), "file": dest.name,
                                                       "sha256": digest, "size": size}
    (PKGS_DIR / "SHA256SUMS").write_text(
        "".join(f"{a['sha256']}  {a['file']}\n" for a in artifacts), encoding="utf-8")
    state["artifacts"] = artifacts
    return ok


# --------------------------------------------------------------------------- Fase 3
def phase_verify(manifest: dict, state: dict) -> bool:
    root = WORK_DIR / "verify-root"
    if root.exists():
        shutil.rmtree(root)
    root.mkdir(parents=True)
    log = LOGS_DIR / "03-verify-local.log"
    log.write_text("", encoding="utf-8")
    bsdtar = shutil.which("bsdtar")
    if not bsdtar:
        print("FALLO: falta bsdtar en WSL", file=sys.stderr)
        return False
    for pkgfile in sorted(PKGS_DIR.glob("*.pkg.tar.zst")):
        rc, out = run_capture([bsdtar, "-xf", str(pkgfile), "-C", str(root)], log, timeout=120)
        if rc != 0:
            print(f"FALLO al extraer {pkgfile.name}: {out[-400:]}", file=sys.stderr)
            return False
    # comprobación de sintaxis del paquete local Andrómeda extraído
    andro = root / "usr/lib/quantum-andromeda/andromeda/app.py"
    with open(log, "a", encoding="utf-8") as f:
        if andro.is_file():
            try:
                compile(andro.read_text(encoding="utf-8"), str(andro), "exec")
                f.write("OK Andrómeda: app.py presente y compila; binario ")
                f.write(str((root / "usr/bin/andromeda").is_file()) + "\n")
            except SyntaxError as exc:
                f.write(f"FALLO Andrómeda app.py: {exc}\n")
                print(f"FALLO Andrómeda app.py: {exc}", file=sys.stderr)
                return False
        else:
            f.write("FALLO: falta app.py de Andrómeda en los paquetes extraídos\n")
            print("FALLO: falta app.py de Andrómeda", file=sys.stderr)
            return False
    json_out = OUT_DIR / "verify-local.json"
    cmd = [sys.executable, str(HERE / "tests/verify_fixes.py"), "--mode", "fixed",
           "--root", str(root), "--json-out", str(json_out)]
    rc, out = run_capture(cmd, log, cwd=str(REPO), timeout=600)
    print(out, end="" if out.endswith("\n") else "\n", flush=True)
    state["verify"] = json.loads(json_out.read_text(encoding="utf-8")) if json_out.is_file() else {}
    return rc == 0


# --------------------------------------------------------------------------- Fase 4
def phase_vm(manifest: dict, state: dict) -> bool:
    runner = HERE / "vm" / "run_vm_phase.py"
    if not runner.is_file():
        print(f"FALLO: falta {runner}", file=sys.stderr)
        return False
    log = LOGS_DIR / "04-vm.log"
    log.write_text("", encoding="utf-8")
    json_out = OUT_DIR / "vm-results.json"
    cmd = [sys.executable, str(runner), "--pkgs-dir", str(PKGS_DIR), "--out-dir", str(OUT_DIR),
           "--json-out", str(json_out)]
    rc = run_capture(cmd, log, cwd=str(REPO), timeout=1800, echo=False, tail_on_error=True)[0]
    if log.is_file():
        text = log.read_text(encoding="utf-8", errors="replace")
        # mostrar el resumen de la salida de la VM
        for line in text.splitlines():
            if any(tag in line for tag in ("PASS ", "FAIL ", "RESUMEN", "== FASE", "VM_", "INFO ")):
                print(line, flush=True)
    if json_out.is_file():
        try:
            state["vm"] = json.loads(json_out.read_text(encoding="utf-8"))
        except ValueError:
            pass
    return rc == 0


PHASE_FUNCS = {
    "baseline": phase_baseline,
    "patch": phase_patch,
    "build": phase_build,
    "verify": phase_verify,
    "vm": phase_vm,
}


def print_status(manifest: dict, state: dict) -> None:
    print("== Estado de fases ==")
    for ph in manifest["phases"]:
        pid = ph["id"]
        st = state.get("phases", {}).get(pid, {})
        status = st.get("status", "pendiente")
        icon = {"ok": "OK", "failed": "FALLO", "running": "..."}.get(status, status)
        when = st.get("finished", "")
        print(f"  Fase {ph['number']} · {pid:8s} [{icon:5s}] {ph['title']}" + (f"  ({when})" if when else ""))
    arts = state.get("artifacts", [])
    if arts:
        print("== Paquetes compilados ==")
        for a in arts:
            print(f"  {a['file']}  {a['size']} B  sha256={a['sha256']}")
    print(f"Paquetes base: {BASE_DIR}" + ("" if BASE_DIR.is_dir() else "  [FALTA: define QUANTUM_BASE_DIR o copia repo-real/]"))
    print(f"Salida: {OUT_DIR}")
    print(f"Estado: {STATE_FILE}")


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("phase", nargs="?", default="status",
                    choices=["all", *ORDER, "status"])
    ap.add_argument("--fresh", action="store_true", help="Ignora el estado anterior (solo con 'all')")
    args = ap.parse_args()
    manifest = load_manifest()
    ensure_dirs()
    state = load_state()

    if args.phase == "status":
        print_status(manifest, state)
        return 0

    if args.phase == "all":
        state = {"phases": {}, "packages": {}, "artifacts": []}
        save_state(state)
        for logf in LOGS_DIR.glob("*.log"):
            logf.unlink()
        phases_to_run = ORDER
    else:
        phases_to_run = [args.phase]
        idx = ORDER.index(args.phase)
        for prev in ORDER[:idx]:
            st = state.get("phases", {}).get(prev, {})
            if st.get("status") != "ok":
                print(f"No se puede ejecutar '{args.phase}': la fase previa '{prev}' no está OK. "
                      f"Ejecuta 'all' o completa las fases en orden.", file=sys.stderr)
                return 2

    for pid in phases_to_run:
        info = next(p for p in manifest["phases"] if p["id"] == pid)
        print(f"\n===== {info['title']} =====", flush=True)
        started = time.strftime("%Y-%m-%d %H:%M:%S")
        state.setdefault("phases", {})[pid] = {"status": "running", "started": started}
        save_state(state)
        try:
            ok = PHASE_FUNCS[pid](manifest, state)
        except Exception as exc:  # noqa: BLE001
            import traceback
            traceback.print_exc()
            ok = False
            state["phases"][pid]["error"] = f"{type(exc).__name__}: {exc}"
        state["phases"][pid]["status"] = "ok" if ok else "failed"
        state["phases"][pid]["finished"] = time.strftime("%Y-%m-%d %H:%M:%S")
        save_state(state)
        if not ok:
            print(f"\nFALLO en la fase '{pid}'. Se detiene el pipeline.", file=sys.stderr)
            print_status(manifest, state)
            return 1
        print(f"FASE {pid}: OK", flush=True)

    print_status(manifest, state)
    return 0


if __name__ == "__main__":
    sys.exit(main())
