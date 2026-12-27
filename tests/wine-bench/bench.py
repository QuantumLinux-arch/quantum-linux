#!/usr/bin/env python3
"""Benchmark duro de Wine/.exe para Quantum Linux.

- Ejecuta el código real de `quantum-store` (`quantum-exe`) con Wine real, Xvfb y
  un HOME/XDG aislado por caso. No hay mocks en la capa end-to-end.
- La compuerta es dura: todos los casos obligatorios deben pasar; un fallo, un
  timeout o un caso omitido hacen fallar el benchmark (código de salida 1).
- Niveles: T0 precondiciones, T1 formatos, T2 rutas/locale/seguridad, T3
  robustez/timeouts/limpieza y T4 rendimiento con baseline JSON informativo.

Uso: python3 tests/wine-bench/bench.py [--tier T0,T1,...] [--json informe.json]
Requiere: wine, wineboot/wineserver, xvfb-run, python3, PyQt6, mingw-w64-gcc,
msitools (wixl) y bash. Ver README.md.
"""
from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import os
import platform
import pwd
import re
import shutil
import signal
import socket
import statistics
import stat
import subprocess
import sys
import tempfile
import time
import zipfile
from dataclasses import dataclass, field
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
APP_SRC = REPO / "packages" / "quantum-store" / "src"
HARNESS = HERE / "harness.py"
FIXTURE_SRC = HERE / "fixtures"
if str(APP_SRC) not in sys.path:
    sys.path.insert(0, str(APP_SRC))

from quantum_store import wine as W  # noqa: E402

MARK_PORTABLE = b"QUANTUM_BENCH_PORTABLE=ok\n"
MARK_INSTALLER = b"QUANTUM_BENCH_INSTALLER=ok\n"
MARK_BAD = b"QUANTUM_BENCH_BAD_INSTALLER=ran\n"
MARK_HANG = b"QUANTUM_BENCH_HANG=started\n"

FIXTURE_NAMES = (
    "portable.exe", "payload.exe", "QuantumBenchSetup.exe",
    "QuantumBenchBadSetup.exe", "QuantumBenchHangSetup.exe", "locale.exe",
    "bench.msi", "bench.msix",
)
TIERS = ("T0", "T1", "T2", "T3", "T4")

# Presupuestos duros y generosos para no depender de la velocidad de la máquina.
BUDGET_COLD_PREFIX = 120.0
BUDGET_WARM_PREFIX = 30.0
BUDGET_PORTABLE_LAUNCH = 30.0
BUDGET_INSTALLER = 60.0
BUDGET_PORTABLE_RSS_MIB = 2048.0


class BenchFail(AssertionError):
    """Fallo de una aserción del benchmark."""


def need(cond: bool, msg: str) -> None:
    if not cond:
        raise BenchFail(msg)


@dataclass
class Case:
    id: str
    tier: str
    title: str
    func_name: str
    required: bool = True


@dataclass
class RunResult:
    rc: int
    stdout: str
    stderr: str
    timed_out: bool
    duration_s: float


@dataclass
class CaseResult:
    id: str
    tier: str
    title: str
    status: str
    duration_s: float
    detail: str = ""
    metrics: dict = field(default_factory=dict)


class Bench:
    def __init__(self, args: argparse.Namespace):
        self.args = args
        if args.work_dir:
            self.work = Path(args.work_dir).expanduser().resolve()
            self._work_owned = not self.work.exists()
        else:
            self.work = Path(tempfile.mkdtemp(prefix="quantum-wine-bench-"))
            self._work_owned = True
        self.work.mkdir(parents=True, exist_ok=True)
        self.fixtures = Path(args.fixtures).expanduser().resolve() if args.fixtures else self.work / "fixtures"
        self.fixture_error = ""
        self._report_counter = 0
        self.results: list[CaseResult] = []
        self.perf: dict = {}
        self.perf_samples: dict = {}
        self.wine_version = ""
        user = os.environ.get("USER") or pwd.getpwuid(os.getuid()).pw_name
        self.user = user
        self.display = os.environ.get("DISPLAY", "")
        self.xauthority = os.environ.get("XAUTHORITY", "")
        try:
            self.wine_version = subprocess.run(
                ["wine", "--version"], capture_output=True, text=True, timeout=20
            ).stdout.strip()
        except (OSError, subprocess.SubprocessError):
            self.wine_version = ""
        if not self.display:
            raise BenchFail("no hay DISPLAY (el benchmark debe ejecutarse bajo Xvfb)")

    # ------------------------------------------------------------ entorno aislado
    def case_dir(self, cid: str) -> Path:
        root = self.work / "cases" / cid
        root.mkdir(parents=True, exist_ok=True)
        return root

    def env(self, cid: str, extra: dict | None = None) -> dict[str, str]:
        root = self.case_dir(cid)
        home = root / "home"
        data = root / "xdg-data"
        config = root / "config"
        cache = root / "cache"
        state = root / "state"
        tmp = root / "tmp"
        runtime = root / "runtime"
        out = root / "out"
        for d in (home, data, config, cache, state, tmp, runtime, out):
            d.mkdir(parents=True, exist_ok=True)
        try:
            runtime.chmod(0o700)
        except OSError:
            pass
        env = {
            "PATH": os.environ.get("PATH", "/usr/local/bin:/usr/bin:/bin"),
            "HOME": str(home),
            "USER": self.user,
            "LOGNAME": self.user,
            "XDG_DATA_HOME": str(data),
            "XDG_CONFIG_HOME": str(config),
            "XDG_CACHE_HOME": str(cache),
            "XDG_STATE_HOME": str(state),
            "TMPDIR": str(tmp),
            "XDG_RUNTIME_DIR": str(runtime),
            "DISPLAY": self.display,
            "QT_QPA_PLATFORM": "xcb",
            "QT_QUICK_BACKEND": "software",
            "QT_OPENGL": "software",
            "WINEDEBUG": "-all",
            "WINEDLLOVERRIDES": "mscoree,mshtml=",
            "PYTHONPATH": str(APP_SRC),
            "PYTHONDONTWRITEBYTECODE": "1",
            "PYTHONIOENCODING": "utf-8",
            "PYTHONUTF8": "1",
            "PYTHONCOERCECLOCALE": "0",
            "QUANTUM_WINE_BENCH": "1",
        }
        if self.xauthority:
            env["XAUTHORITY"] = self.xauthority
        if extra:
            env.update({str(k): str(v) for k, v in extra.items()})
        return env

    # ------------------------------------------------------------ ejecución
    def run_cmd(self, cmd: list[str], env: dict[str, str], timeout: float,
                cwd: Path | None = None) -> RunResult:
        started = time.monotonic()
        try:
            proc = subprocess.Popen(
                [str(c) for c in cmd],
                env=env,
                cwd=str(cwd) if cwd else None,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                start_new_session=True,
            )
        except OSError as exc:
            return RunResult(127, "", str(exc), False, time.monotonic() - started)
        timed_out = False
        try:
            stdout, stderr = proc.communicate(timeout=timeout)
        except subprocess.TimeoutExpired:
            timed_out = True
            try:
                os.killpg(proc.pid, signal.SIGKILL)
            except (ProcessLookupError, PermissionError):
                pass
            stdout, stderr = proc.communicate()
        return RunResult(
            rc=proc.returncode if proc.returncode is not None else -9,
            stdout=stdout.decode("utf-8", "replace"),
            stderr=stderr.decode("utf-8", "replace"),
            timed_out=timed_out,
            duration_s=time.monotonic() - started,
        )

    def cli(self, cid: str, args: list[str], extra_env: dict | None = None,
            timeout: float = 60.0) -> RunResult:
        env = self.env(cid, extra_env)
        return self.run_cmd([sys.executable, "-m", "quantum_store.exe", *args],
                            env, timeout, cwd=self.case_dir(cid))

    def harness(self, cid: str, mode: str, file: Path, tag: str,
                extra_env: dict | None = None, timeout: float = 120.0,
                app_id: str = "zip-test", fallback: str = "") -> tuple[RunResult, dict]:
        self._report_counter += 1
        report = self.case_dir(cid) / "reports" / f"{self._report_counter:03d}-{tag}.json"
        report.parent.mkdir(parents=True, exist_ok=True)
        report.unlink(missing_ok=True)
        env = self.env(cid, extra_env)
        cmd = [
            sys.executable, str(HARNESS), "--mode", mode, "--file", str(file),
            "--report", str(report), "--timeout", str(min(timeout - 2.0, max(5.0, timeout - 5.0))),
        ]
        if mode == "unpack":
            cmd += ["--app-id", app_id, "--fallback", fallback]
        res = self.run_cmd(cmd, env, timeout=timeout, cwd=self.case_dir(cid))
        if res.timed_out:
            raise BenchFail(f"el arnés agotó el tiempo ({timeout:.0f}s): {res.stderr[-300:]}")
        if not report.is_file():
            raise BenchFail(f"el arnés no escribió informe (rc={res.rc}): {res.stderr[-500:]}")
        try:
            data = json.loads(report.read_text(encoding="utf-8"))
        except (OSError, ValueError) as exc:
            raise BenchFail(f"informe del arnés ilegible: {exc}") from exc
        if "harness_error" in data:
            raise BenchFail(f"error del arnés: {data['harness_error']}")
        return res, data

    # ------------------------------------------------------------ marcadores/escombros
    def wait_marker(self, path: Path, expected: bytes, timeout: float = 90.0) -> tuple[bool, bytes | None]:
        deadline = time.monotonic() + timeout
        last: bytes | None = None
        stable_since = 0.0
        while time.monotonic() < deadline:
            try:
                data = path.read_bytes()
            except FileNotFoundError:
                data = None
            except OSError:
                data = None
            if data == expected:
                return True, data
            now = time.monotonic()
            if data is not None and data != last:
                last, stable_since = data, now
            elif data and now - stable_since > 0.5:
                return False, data
            time.sleep(0.05)
        return False, last

    def need_marker(self, path: Path, expected: bytes, timeout: float = 90.0) -> None:
        ok, data = self.wait_marker(path, expected, timeout)
        need(ok, f"marca {path.name} incorrecta o ausente (esperado {expected!r}, visto {data!r})")

    def _read_meta(self, cid: str, app_id: str) -> dict:
        path = self.case_dir(cid) / "xdg-data" / "quantum" / "exe" / app_id / "meta.json"
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError) as exc:
            raise BenchFail(f"no se pudo leer meta.json de {app_id}: {exc}") from exc
        need(isinstance(data, dict), f"meta.json de {app_id} no es un objeto")
        return data

    def _proc_env(self, pid: int) -> dict[bytes, bytes] | None:
        try:
            raw = Path(f"/proc/{pid}/environ").read_bytes()
        except OSError:
            return None
        env: dict[bytes, bytes] = {}
        for part in raw.split(b"\0"):
            if b"=" in part:
                key, value = part.split(b"=", 1)
                env[key] = value
        return env

    def scan_prefix_processes(self, prefix: Path) -> list[int]:
        want = os.path.normpath(str(prefix))
        found: list[int] = []
        proc_root = Path("/proc")
        if not proc_root.is_dir():
            return found
        for entry in proc_root.iterdir():
            if not entry.name.isdigit():
                continue
            env = self._proc_env(int(entry.name))
            if not env:
                continue
            raw = env.get(b"WINEPREFIX")
            if not raw:
                continue
            value = raw.decode("utf-8", "replace")
            if os.path.normpath(value) == want:
                found.append(int(entry.name))
        return sorted(found)

    def scan_peak_rss_kb(self, prefix: Path) -> int:
        total = 0
        for pid in self.scan_prefix_processes(prefix):
            try:
                status = Path(f"/proc/{pid}/status").read_text(encoding="utf-8", errors="replace")
            except OSError:
                continue
            m = re.search(r"^VmRSS:\s+(\d+)\s+kB", status, re.M)
            if m:
                total += int(m.group(1))
        return total

    def find_prefixes(self, cid: str) -> list[Path]:
        root = self.case_dir(cid) / "xdg-data" / "quantum" / "exe"
        if not root.is_dir():
            return []
        return sorted(p for p in root.glob("*/prefix") if p.is_dir())

    def wait_no_prefix_processes(self, prefix: Path, timeout: float = 8.0) -> list[int]:
        deadline = time.monotonic() + timeout
        pids = self.scan_prefix_processes(prefix)
        while pids and time.monotonic() < deadline:
            time.sleep(0.1)
            pids = self.scan_prefix_processes(prefix)
        return pids

    def wait_wineserver_flush(self, cid: str, prefix: Path, timeout: float = 15.0) -> None:
        """Espera a que el wineserver del prefijo salga y vuelque el registro (reposo)."""
        env = W.wine_env(prefix, self.env(cid))
        t0 = time.monotonic()
        deadline = t0 + timeout
        # wineserver -w espera a que terminen los wineservers del prefijo; si el
        # cliente aún vive, se reintenta brevemente hasta que el registro exista.
        while time.monotonic() < deadline and not (prefix / "system.reg").is_file():
            try:
                subprocess.run(["wineserver", "-w"], env=env, stdout=subprocess.DEVNULL,
                               stderr=subprocess.DEVNULL, timeout=max(1.0, deadline - time.monotonic()))
            except subprocess.TimeoutExpired:
                return
            except OSError:
                return
            time.sleep(0.1)

    def force_cleanup(self, cid: str) -> None:
        prefixes = self.find_prefixes(cid)
        if not prefixes:
            return
        env = self.env(cid)
        for prefix in prefixes:
            W.kill_prefix(prefix, base=env)
        deadline = time.monotonic() + 3.0
        remaining: dict[Path, list[int]] = {}
        while time.monotonic() < deadline:
            remaining = {p: self.scan_prefix_processes(p) for p in prefixes}
            remaining = {p: ids for p, ids in remaining.items() if ids}
            if not remaining:
                return
            time.sleep(0.1)
        # Último recurso del banco (no es parte de la compuerta del producto).
        for p, pids in remaining.items():
            for pid in pids:
                try:
                    os.kill(pid, signal.SIGKILL)
                except OSError:
                    pass
        time.sleep(0.1)

    # ------------------------------------------------------------ fixtures
    def build_fixtures(self) -> None:
        script = FIXTURE_SRC / "build_fixtures.sh"
        try:
            res = subprocess.run(["bash", str(script), str(self.fixtures)],
                                 capture_output=True, timeout=180)
        except (OSError, subprocess.SubprocessError) as exc:
            self.fixture_error = str(exc)
            return
        out = (res.stdout + res.stderr).decode("utf-8", "replace").strip()
        if res.returncode != 0:
            self.fixture_error = f"build_fixtures.sh rc={res.returncode}: {out[-800:]}"
            return
        missing = [name for name in FIXTURE_NAMES if not (self.fixtures / name).is_file()]
        if missing:
            self.fixture_error = f"faltan fixtures: {', '.join(missing)}"

    # ------------------------------------------------------------ casos T0
    def case_t0_tools(self, case: Case) -> dict:
        env = self.env(case.id)
        need(bool(self.display), "DISPLAY vacío")
        need(os.environ.get("QUANTUM_WINE_BENCH_XVFB") == "1",
             "el benchmark debe ejecutarse bajo xvfb-run (Xvfb)")
        for tool in ("wine", "wineboot", "wineserver", "xvfb-run", "bash", "python3"):
            need(shutil.which(tool) is not None, f"falta la herramienta obligatoria: {tool}")
        need(self.fixture_error == "", f"no se pudieron construir los fixtures: {self.fixture_error}")
        for name in FIXTURE_NAMES:
            need((self.fixtures / name).is_file(), f"falta el fixture {name}")
        missing_locales = [loc for loc in ("es_CL.UTF-8", "es_MX.UTF-8", "en_US.UTF-8")
                           if not W.locale_installed(loc)]
        need(not missing_locales,
             "faltan locales para la prueba: " + ", ".join(missing_locales) +
             " (genera con localedef -i <lang> -f UTF-8 <lang>.UTF-8)")
        # El arnés debe poder importar PyQt6/QML y el código de la app.
        probe = self.run_cmd(
            [sys.executable, "-c",
             "import sys; sys.path.insert(0, sys.argv[1]); "
             "from PyQt6.QtQml import QQmlApplicationEngine; "
             "from quantum_store import exe, wine; print('imports-ok')",
             str(APP_SRC)],
            env, timeout=30,
        )
        need(probe.rc == 0 and "imports-ok" in probe.stdout,
             f"imports de PyQt6/quantum_store fallaron: rc={probe.rc} {probe.stderr[-300:]}")
        wine_probe = self.run_cmd(["wine", "--version"], env, timeout=30)
        need(wine_probe.rc == 0 and wine_probe.stdout.strip().startswith("wine-"),
             f"wine --version falló: rc={wine_probe.rc} {wine_probe.stderr[-200:]}")
        self.wine_version = wine_probe.stdout.strip()
        dfv = shutil.which("desktop-file-validate")
        return {
            "wine": self.wine_version,
            "python": platform.python_version(),
            "kernel": platform.release(),
            "desktop_file_validate": dfv or "",
            "xvfb": True,
            "fixtures": len(FIXTURE_NAMES),
        }

    # ------------------------------------------------------------ casos T1
    def case_t1_portable(self, case: Case) -> dict:
        cid = case.id
        src = self.fixtures / "portable.exe"
        marker = self.case_dir(cid) / "out" / "portable.txt"
        env_marker = {"QUANTUM_TEST_OUT": str(marker)}
        _, data = self.harness(cid, "exe", src, "portable", env_marker, timeout=120)
        need(data.get("state") == "done", f"estado inesperado: {data.get('state')} ({data.get('line')!r})")
        need(data.get("line", "").startswith("Abriendo"), f"línea inesperada: {data.get('line')!r}")
        self.need_marker(marker, MARK_PORTABLE, timeout=90)
        slug = data.get("slug")
        need(slug == "portable", f"slug inesperado: {slug!r}")
        meta = data.get("meta") or {}
        need(isinstance(meta, dict) and meta.get("id") == "portable", f"meta inválida: {meta}")
        prefix = self.case_dir(cid) / "xdg-data" / "quantum" / "exe" / "portable" / "prefix"
        need(Path(meta.get("prefix", "")) == prefix, f"prefijo inesperado: {meta.get('prefix')}")
        need((prefix / "drive_c").is_dir(), "el prefijo no se inicializó (falta drive_c)")
        launch = Path(meta.get("launch", ""))
        need(launch.resolve() == src.resolve(), f"launch inesperado: {launch}")
        need(meta.get("source") == str(src.resolve()), f"source inesperado: {meta.get('source')}")
        need(meta.get("kind") == "portable", f"kind inesperado: {meta.get('kind')}")
        need(meta.get("name") == "portable", f"name inesperado: {meta.get('name')}")
        desktop_file = self.case_dir(cid) / "xdg-data" / "applications" / "quantum-exe-portable.desktop"
        need(desktop_file.is_file(), "falta el lanzador .desktop")
        desktop = desktop_file.read_text(encoding="utf-8")
        for line in ("[Desktop Entry]", "Type=Application", "Name=portable",
                     "Exec=quantum-exe --run-app portable", "Icon=wine", "Terminal=false",
                     "Categories=Wine;"):
            need(line in desktop.splitlines(), f"falta en .desktop: {line!r}")
        need(data.get("desktop") == desktop, "el .desktop devuelto no coincide con el archivo")

        # Reabrir el mismo portable no debe duplicar la app ni el prefijo.
        self.wait_wineserver_flush(cid, prefix)
        marker.unlink(missing_ok=True)
        _, data2 = self.harness(cid, "exe", src, "portable-rerun", env_marker, timeout=120)
        need(data2.get("state") == "done", f"reejecución falló: {data2.get('state')} ({data2.get('line')!r})")
        need(data2.get("slug") == "portable", f"slug cambió al reabrir: {data2.get('slug')!r}")
        self.need_marker(marker, MARK_PORTABLE, timeout=90)
        apps_root = self.case_dir(cid) / "xdg-data" / "quantum" / "exe"
        app_dirs = sorted(p.name for p in apps_root.iterdir() if p.is_dir())
        need(app_dirs == ["portable"], f"se duplicó la app al reabrir: {app_dirs}")

        # Ejecutar desde el menú mediante --run-app.
        marker.unlink(missing_ok=True)
        run = self.cli(cid, ["--run-app", "portable"], env_marker, timeout=60)
        need(not run.timed_out and run.rc == 0,
             f"--run-app falló: rc={run.rc} stderr={run.stderr[-300:]!r}")
        self.need_marker(marker, MARK_PORTABLE, timeout=90)

        # --list debe listar exactamente la app registrada.
        listing = self.cli(cid, ["--list"], timeout=30)
        need(listing.rc == 0 and not listing.timed_out, f"--list falló: {listing.stderr[-200:]}")
        listed = listing.stdout.strip().splitlines()
        need(any(line.startswith("portable\tportable\t") for line in listed),
             f"--list no contiene la app: {listed!r}")
        return {"meta": meta}
    def case_t1_installer_exe(self, case: Case) -> dict:
        cid = case.id
        src_dir = self.case_dir(cid) / "src"
        src_dir.mkdir(parents=True, exist_ok=True)
        setup = src_dir / "QuantumBenchSetup.exe"
        shutil.copy2(self.fixtures / "QuantumBenchSetup.exe", setup)
        shutil.copy2(self.fixtures / "payload.exe", src_dir / "payload.exe")
        out = self.case_dir(cid) / "out"
        marker_install = out / "installer.txt"
        marker_run = out / "run.txt"
        env = {
            "QUANTUM_TEST_OUT": str(marker_run),
            "QUANTUM_BENCH_INSTALLER_OUT": str(marker_install),
        }
        _, data = self.harness(cid, "exe", setup, "installer", env, timeout=180)
        need(data.get("state") == "done", f"estado inesperado: {data.get('state')} ({data.get('line')!r})")
        need(data.get("line", "").startswith("Listo:"), f"línea inesperada: {data.get('line')!r}")
        self.need_marker(marker_install, MARK_INSTALLER, timeout=30)
        slug = data.get("slug")
        need(slug == "quantumbench", f"slug inesperado: {slug!r}")
        meta = data.get("meta") or {}
        need(meta.get("kind") == "installer", f"kind inesperado: {meta.get('kind')!r}")
        need(meta.get("name") == "QuantumBench", f"name inesperado: {meta.get('name')!r}")
        need(meta.get("source") == str(setup.resolve()), f"source inesperado: {meta.get('source')!r}")
        prefix = self.case_dir(cid) / "xdg-data" / "quantum" / "exe" / "quantumbench" / "prefix"
        expected_launch = prefix / "drive_c" / "Program Files" / "QuantumBenchSetup" / "app.exe"
        launch = Path(meta.get("launch", ""))
        need(launch == expected_launch, f"launch inesperado: {launch}")
        need(launch.is_file(), "no existe el ejecutable instalado")
        need(launch.read_bytes() == (self.fixtures / "payload.exe").read_bytes(),
             "el ejecutable instalado no coincide con payload.exe")
        need((prefix / "drive_c").is_dir(), "falta drive_c en el prefijo")
        desktop = self.case_dir(cid) / "xdg-data" / "applications" / "quantum-exe-quantumbench.desktop"
        need(desktop.is_file(), "falta el lanzador .desktop del instalador")
        body = desktop.read_text(encoding="utf-8").splitlines()
        for line in ("Name=QuantumBench", "Exec=quantum-exe --run-app quantumbench"):
            need(line in body, f"falta en .desktop: {line!r}")
        marker_run.unlink(missing_ok=True)
        run = self.cli(cid, ["--run-app", "quantumbench"], {"QUANTUM_TEST_OUT": str(marker_run)}, timeout=60)
        need(not run.timed_out and run.rc == 0, f"--run-app falló: rc={run.rc} {run.stderr[-300:]!r}")
        self.need_marker(marker_run, MARK_PORTABLE, timeout=90)
        return {"launch": str(launch)}

    def case_t1_msi(self, case: Case) -> dict:
        cid = case.id
        msi = self.fixtures / "bench.msi"
        marker = self.case_dir(cid) / "out" / "msi-run.txt"
        env = {"QUANTUM_TEST_OUT": str(marker)}
        _, data = self.harness(cid, "exe", msi, "msi", env, timeout=180)
        need(data.get("state") == "done", f"estado inesperado: {data.get('state')} ({data.get('line')!r})")
        need(data.get("line", "").startswith("Listo:"), f"línea inesperada: {data.get('line')!r}")
        meta = data.get("meta") or {}
        need(meta.get("kind") == "installer", f"kind inesperado: {meta.get('kind')!r}")
        need(meta.get("name") == "bench", f"name inesperado: {meta.get('name')!r}")
        prefix = self.case_dir(cid) / "xdg-data" / "quantum" / "exe" / "bench" / "prefix"
        launch = Path(meta.get("launch", ""))
        try:
            rel = launch.relative_to(prefix / "drive_c")
        except ValueError as exc:
            raise BenchFail(f"el ejecutable MSI quedó fuera de drive_c: {launch}") from exc
        need(len(rel.parts) == 3 and rel.parts[0] in ("Program Files", "Program Files (x86)")
             and rel.parts[1:] == ("QuantumBenchMsi", "msitest.exe"),
             f"ruta MSI inesperada: {rel}")
        need(launch.is_file(), "no existe el ejecutable instalado por el MSI")
        need(launch.read_bytes() == (self.fixtures / "payload.exe").read_bytes(),
             "el ejecutable del MSI no coincide con payload.exe")
        need((prefix / "drive_c").is_dir(), "falta drive_c en el prefijo MSI")
        desktop = self.case_dir(cid) / "xdg-data" / "applications" / "quantum-exe-bench.desktop"
        need(desktop.is_file(), "falta el lanzador .desktop del MSI")
        body = desktop.read_text(encoding="utf-8").splitlines()
        need("Exec=quantum-exe --run-app bench" in body, f"Exec incorrecto en .desktop: {body!r}")
        marker.unlink(missing_ok=True)
        run = self.cli(cid, ["--run-app", "bench"], env, timeout=60)
        need(not run.timed_out and run.rc == 0, f"--run-app falló: rc={run.rc} {run.stderr[-300:]!r}")
        self.need_marker(marker, MARK_PORTABLE, timeout=90)
        return {"launch": str(launch)}

    def case_t1_msix(self, case: Case) -> dict:
        cid = case.id
        msix = self.fixtures / "bench.msix"
        marker = self.case_dir(cid) / "out" / "msix-run.txt"
        env = {"QUANTUM_TEST_OUT": str(marker)}
        _, data = self.harness(cid, "exe", msix, "msix", env, timeout=180)
        need(data.get("state") == "done", f"estado inesperado: {data.get('state')} ({data.get('line')!r})")
        need(data.get("line", "").startswith("Abriendo"), f"línea inesperada: {data.get('line')!r}")
        self.need_marker(marker, MARK_PORTABLE, timeout=90)
        need(data.get("slug") == "bench", f"slug inesperado: {data.get('slug')!r}")
        meta = data.get("meta") or {}
        need(meta.get("kind") == "msix", f"kind inesperado: {meta.get('kind')!r}")
        need(meta.get("name") == "Quantum Bench Msix", f"name inesperado: {meta.get('name')!r}")
        need(meta.get("source") == str(msix.resolve()), f"source inesperado: {meta.get('source')!r}")
        app_root = self.case_dir(cid) / "xdg-data" / "quantum" / "exe" / "bench"
        expected_launch = app_root / "files" / "bin" / "app.exe"
        launch = Path(meta.get("launch", ""))
        need(launch == expected_launch, f"launch inesperado: {launch}")
        need(launch.is_file(), "no existe bin/app.exe extraído del MSIX")
        need(launch.read_bytes() == (self.fixtures / "payload.exe").read_bytes(),
             "bin/app.exe no coincide con payload.exe")
        files = app_root / "files"
        rels = sorted(str(p.relative_to(files)).replace(os.sep, "/") for p in files.rglob("*") if p.is_file())
        need(rels == ["AppxManifest.xml", "bin/app.exe"], f"contenido extraído inesperado: {rels}")
        manifest = (files / "AppxManifest.xml").read_text(encoding="utf-8")
        need("Quantum.BenchMsix" in manifest, "AppxManifest.xml no se extrajo bien")
        need((app_root / "prefix" / "drive_c").is_dir(), "falta drive_c del prefijo MSIX")
        desktop = self.case_dir(cid) / "xdg-data" / "applications" / "quantum-exe-bench.desktop"
        need(desktop.is_file(), "falta el lanzador .desktop del MSIX")
        body = desktop.read_text(encoding="utf-8").splitlines()
        for line in ("Name=Quantum Bench Msix", "Exec=quantum-exe --run-app bench"):
            need(line in body, f"falta en .desktop: {line!r}")
        marker.unlink(missing_ok=True)
        run = self.cli(cid, ["--run-app", "bench"], env, timeout=60)
        need(not run.timed_out and run.rc == 0, f"--run-app falló: rc={run.rc} {run.stderr[-300:]!r}")
        self.need_marker(marker, MARK_PORTABLE, timeout=90)
        return {"launch": str(launch)}

    def case_t1_isolation_duplicates(self, case: Case) -> dict:
        cid = case.id
        marker = self.case_dir(cid) / "out" / "dup.txt"
        env = {"QUANTUM_TEST_OUT": str(marker)}
        a_dir = self.case_dir(cid) / "A"
        b_dir = self.case_dir(cid) / "B"
        a_dir.mkdir(parents=True, exist_ok=True)
        b_dir.mkdir(parents=True, exist_ok=True)
        a = a_dir / "QuantumApp.exe"
        b = b_dir / "QuantumApp.exe"
        shutil.copy2(self.fixtures / "portable.exe", a)
        shutil.copy2(self.fixtures / "portable.exe", b)

        _, data_a = self.harness(cid, "exe", a, "dup-a", env, timeout=120)
        need(data_a.get("state") == "done" and data_a.get("slug") == "quantumapp",
             f"A falló: {data_a.get('state')} slug={data_a.get('slug')!r} ({data_a.get('line')!r})")
        self.need_marker(marker, MARK_PORTABLE, timeout=90)
        marker.unlink(missing_ok=True)
        first_prefix = self.case_dir(cid) / "xdg-data" / "quantum" / "exe" / "quantumapp" / "prefix"
        self.wait_wineserver_flush(cid, first_prefix)
        _, data_a2 = self.harness(cid, "exe", a, "dup-a2", env, timeout=120)
        need(data_a2.get("state") == "done" and data_a2.get("slug") == "quantumapp",
             f"reejecución de A falló: {data_a2.get('state')} slug={data_a2.get('slug')!r}")
        self.need_marker(marker, MARK_PORTABLE, timeout=90)
        marker.unlink(missing_ok=True)

        _, data_b = self.harness(cid, "exe", b, "dup-b", env, timeout=120)
        need(data_b.get("state") == "done" and data_b.get("slug") == "quantumapp-2",
             f"B falló: {data_b.get('state')} slug={data_b.get('slug')!r} ({data_b.get('line')!r})")
        self.need_marker(marker, MARK_PORTABLE, timeout=90)

        apps_root = self.case_dir(cid) / "xdg-data" / "quantum" / "exe"
        dirs = sorted(p.name for p in apps_root.iterdir() if p.is_dir())
        need(dirs == ["quantumapp", "quantumapp-2"], f"directorios de apps inesperados: {dirs}")
        meta_a = self._read_meta(cid, "quantumapp")
        meta_b = self._read_meta(cid, "quantumapp-2")
        prefix_a = Path(meta_a.get("prefix", ""))
        prefix_b = Path(meta_b.get("prefix", ""))
        need(prefix_a != prefix_b, "las dos apps comparten prefijo")
        need(prefix_a.is_dir() and (prefix_a / "drive_c").is_dir(), "prefijo A inválido")
        need(prefix_b.is_dir() and (prefix_b / "drive_c").is_dir(), "prefijo B inválido")
        need(Path(meta_a.get("launch", "")).resolve() == a.resolve(), "A perdió su launch")
        need(Path(meta_b.get("launch", "")).resolve() == b.resolve(), "B tiene launch incorrecto")
        for app_id in ("quantumapp", "quantumapp-2"):
            desk = self.case_dir(cid) / "xdg-data" / "applications" / f"quantum-exe-{app_id}.desktop"
            need(desk.is_file(), f"falta lanzador de {app_id}")
            need(f"Exec=quantum-exe --run-app {app_id}" in desk.read_text(encoding="utf-8").splitlines(),
                 f"lanzador de {app_id} no apunta a su id")
        out = self.case_dir(cid) / "out"
        for app_id in ("quantumapp", "quantumapp-2"):
            target = out / f"{app_id}.txt"
            target.unlink(missing_ok=True)
            run = self.cli(cid, ["--run-app", app_id], {"QUANTUM_TEST_OUT": str(target)}, timeout=60)
            need(not run.timed_out and run.rc == 0,
                 f"--run-app {app_id} falló: rc={run.rc} {run.stderr[-200:]!r}")
            self.need_marker(target, MARK_PORTABLE, timeout=90)
        return {"apps": dirs}

    def case_t1_cli_errors(self, case: Case) -> dict:
        cid = case.id
        r1 = self.cli(cid, ["--run-app", "no-existe"], timeout=20)
        need(not r1.timed_out and r1.rc == 1, f"app inexistente: rc={r1.rc}")
        need("No existe la app" in r1.stderr, f"mensaje inesperado: {r1.stderr!r}")
        r2 = self.cli(cid, [str(self.case_dir(cid) / "no-existe.exe")], timeout=20)
        need(not r2.timed_out and r2.rc == 1, f"archivo inexistente: rc={r2.rc}")
        need("No existe:" in r2.stderr, f"mensaje inesperado: {r2.stderr!r}")
        r3 = self.cli(cid, [], timeout=20)
        need(not r3.timed_out and r3.rc == 2, f"sin argumentos: rc={r3.rc}")
        need("Uso:" in r3.stderr, f"mensaje inesperado: {r3.stderr!r}")
        return {}

    # ------------------------------------------------------------ casos T2
    def case_t2_paths_unicode_uri(self, case: Case) -> dict:
        cid = case.id
        src_dir = self.case_dir(cid) / "Programas con espacios" / "Ñandú's café 日本語"
        src_dir.mkdir(parents=True, exist_ok=True)
        src = src_dir / "Aplicación de prueba.exe"
        shutil.copy2(self.fixtures / "portable.exe", src)
        marker = self.case_dir(cid) / "out" / "unicode.txt"
        env = {"QUANTUM_TEST_OUT": str(marker)}
        _, data = self.harness(cid, "exe", src, "unicode", env, timeout=120)
        need(data.get("state") == "done", f"estado inesperado: {data.get('state')} ({data.get('line')!r})")
        self.need_marker(marker, MARK_PORTABLE, timeout=90)
        slug = data.get("slug")
        need(slug == "aplicacion-de-prueba", f"slug inesperado: {slug!r}")
        meta = data.get("meta") or {}
        need(meta.get("name") == "Aplicación de prueba", f"name inesperado: {meta.get('name')!r}")
        need(Path(meta.get("launch", "")) == src, f"launch perdió la ruta Unicode: {meta.get('launch')!r}")
        need(meta.get("source") == str(src.resolve()), f"source inesperado: {meta.get('source')!r}")
        desk = self.case_dir(cid) / "xdg-data" / "applications" / "quantum-exe-aplicacion-de-prueba.desktop"
        need(desk.is_file(), "falta lanzador Unicode")
        body = desk.read_text(encoding="utf-8").splitlines()
        for line in ("Name=Aplicación de prueba", "Exec=quantum-exe --run-app aplicacion-de-prueba"):
            need(line in body, f"falta en .desktop: {line!r}")

        # Segunda ejecución a través de la CLI real: con «abrir siempre» activado
        # y una URI file:// codificada debe resolver la ruta y abrir sin ventana.
        marker.unlink(missing_ok=True)
        prefs = self.case_dir(cid) / "config" / "quantum" / "exe.json"
        prefs.parent.mkdir(parents=True, exist_ok=True)
        prefs.write_text('{"ask": false}', encoding="utf-8")
        uri = src.as_uri()
        need("%20" in uri and "%C3%91" in uri, f"la URI de prueba no está codificada: {uri}")
        run = self.cli(cid, [uri], env, timeout=60)
        need(not run.timed_out and run.rc == 0,
             f"CLI con URI falló: rc={run.rc} stderr={run.stderr[-400:]!r}")
        self.need_marker(marker, MARK_PORTABLE, timeout=90)
        apps_root = self.case_dir(cid) / "xdg-data" / "quantum" / "exe"
        need(sorted(p.name for p in apps_root.iterdir() if p.is_dir()) == ["aplicacion-de-prueba"],
             "la URI creó una app duplicada o distinta")
        return {"uri": uri}

    def _locale_case(self, case: Case, extra: dict, expected: bytes) -> dict:
        cid = case.id
        marker = self.case_dir(cid) / "out" / "locale.txt"
        env = {"QUANTUM_TEST_OUT": str(marker), **extra}
        _, data = self.harness(cid, "exe", self.fixtures / "locale.exe", "locale", env, timeout=120)
        need(data.get("state") == "done", f"estado inesperado: {data.get('state')} ({data.get('line')!r})")
        self.need_marker(marker, expected, timeout=90)
        return {"probe": marker.read_text(encoding="utf-8", errors="replace"),
                "env": extra}

    def case_t2_locale_fallback(self, case: Case) -> dict:
        expected = (b"lcid=13322\nui=13322\nname=es-CL\n"
                    b"LANG=es_CL.UTF-8\nLC_ALL=es_CL.UTF-8\n")
        return self._locale_case(case, {}, expected)

    def case_t2_locale_es_mx(self, case: Case) -> dict:
        expected = (b"lcid=2058\nui=2058\nname=es-MX\n"
                    b"LANG=es_MX.UTF-8\nLC_ALL=es_MX.UTF-8\n")
        return self._locale_case(case, {"LANG": "es_MX.UTF-8"}, expected)

    def case_t2_locale_en_us(self, case: Case) -> dict:
        expected = (b"lcid=1033\nui=1033\nname=en-US\n"
                    b"LANG=en_US.UTF-8\nLC_ALL=en_US.UTF-8\n")
        return self._locale_case(case, {"LANG": "en_US.UTF-8"}, expected)

    def case_t2_corrupt_exe(self, case: Case) -> dict:
        cid = case.id
        bad = self.case_dir(cid) / "src" / "roto.exe"
        bad.parent.mkdir(parents=True, exist_ok=True)
        bad.write_bytes(b"esto no es un ejecutable de Windows\n")
        marker = self.case_dir(cid) / "out" / "marker.txt"
        _, data = self.harness(cid, "exe", bad, "corrupt-exe",
                               {"QUANTUM_TEST_OUT": str(marker)}, timeout=45)
        need(data.get("state") == "error", f"un .exe corrupto no dio error: {data}")
        need(data.get("line") == "El archivo no parece un ejecutable de Windows válido.",
             f"mensaje inesperado: {data.get('line')!r}")
        need(not marker.exists(), "el .exe corrupto llegó a ejecutarse")
        need(data.get("meta") is None, "se registró una app con un .exe corrupto")
        need(data.get("desktop_exists") is False, "se creó .desktop para un .exe corrupto")
        apps_root = self.case_dir(cid) / "xdg-data" / "quantum" / "exe"
        need(not apps_root.exists() or not any(apps_root.iterdir()),
             "se creó el directorio de una app corrupta")
        return {}

    def case_t2_corrupt_msix(self, case: Case) -> dict:
        cid = case.id
        bad = self.case_dir(cid) / "src" / "roto.msix"
        bad.parent.mkdir(parents=True, exist_ok=True)
        bad.write_bytes(b"esto no es un MSIX/ZIP\n")
        marker = self.case_dir(cid) / "out" / "marker.txt"
        _, data = self.harness(cid, "exe", bad, "corrupt-msix",
                               {"QUANTUM_TEST_OUT": str(marker)}, timeout=45)
        need(data.get("state") == "error", f"un MSIX corrupto no dio error: {data}")
        need(str(data.get("line", "")).startswith("No pude abrir el paquete:"),
             f"mensaje inesperado: {data.get('line')!r}")
        need(data.get("meta") is None, "se registró una app con un MSIX corrupto")
        need(data.get("desktop_exists") is False, "se creó .desktop para un MSIX corrupto")
        # Debe limpiar la extracción parcial (la carpeta files no puede quedar).
        files = self.case_dir(cid) / "xdg-data" / "quantum" / "exe" / "roto" / "files"
        need(not files.exists(), "quedó una extracción parcial del MSIX corrupto")
        return {}

    def _make_zip(self, path: Path, entries: list[tuple[str, bytes]],
                  symlink_name: str = "") -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as zf:
            for name, content in entries:
                if symlink_name and name == symlink_name:
                    info = zipfile.ZipInfo(name)
                    info.external_attr = (stat.S_IFLNK | 0o777) << 16
                    zf.writestr(info, content)
                else:
                    zf.writestr(zipfile.ZipInfo(name), content)

    def case_t2_zip_slip(self, case: Case) -> dict:
        cid = case.id
        root = self.case_dir(cid)
        manifest = (b'<?xml version="1.0"?><Package><Identity Name="X.Y"/>'
                    b'<Applications><Application Executable="app.exe"/></Applications></Package>')
        outside = root / "outside"
        abs_target = outside / "abs.txt"
        subcases = [
            ("traversal", [("AppxManifest.xml", manifest), ("../fuera.txt", b"mal")],
             "fuera del paquete"),
            ("backslash", [("AppxManifest.xml", manifest), ("..\\fuera.txt", b"mal")],
             "fuera del paquete"),
            ("absolute", [("AppxManifest.xml", manifest), (str(abs_target), b"mal")],
             "ruta absoluta"),
            ("symlink", [("AppxManifest.xml", manifest), ("link", b"../outside/abs.txt")],
             "enlace simbólico"),
        ]
        for name, entries, expected_msg in subcases:
            zip_path = root / "src" / f"{name}.msix"
            self._make_zip(zip_path, entries, symlink_name="link" if name == "symlink" else "")
            _, data = self.harness(cid, "unpack", zip_path, f"zip-{name}", timeout=30,
                                   app_id=f"zip-{name}")
            need(data.get("ok") is False, f"{name}: se aceptó un ZIP malicioso: {data}")
            need(data.get("error_type") == "ValueError",
                 f"{name}: se esperaba ValueError, llegó {data.get('error_type')}")
            need(expected_msg in str(data.get("error", "")),
                 f"{name}: mensaje inesperado: {data.get('error')!r}")
            app_files = root / "xdg-data" / "quantum" / "exe" / f"zip-{name}" / "files"
            need(not app_files.exists(), f"{name}: quedó una extracción parcial")
        need(not (outside / "abs.txt").exists(), "zip-slip absoluto escribió fuera del paquete")
        need(not (root / "xdg-data" / "quantum" / "exe" / "zip-traversal" / "fuera.txt").exists(),
             "zip-slip traversal escribió fuera de files")
        return {}

    def case_t2_failed_installer(self, case: Case) -> dict:
        cid = case.id
        bad = self.fixtures / "QuantumBenchBadSetup.exe"
        marker = self.case_dir(cid) / "out" / "bad.txt"
        env = {"QUANTUM_TEST_OUT": str(marker)}
        _, data = self.harness(cid, "exe", bad, "bad-installer", env, timeout=120)
        need(data.get("state") == "error", f"un instalador rc=7 no dio error: {data}")
        need(data.get("line") == "El instalador terminó con errores.",
             f"mensaje inesperado: {data.get('line')!r}")
        self.need_marker(marker, MARK_BAD, timeout=30)
        need(data.get("meta") is None, "se registró una app tras fallar el instalador")
        need(data.get("desktop_exists") is False, "se creó .desktop tras fallar el instalador")
        prefix = Path(data.get("prefix", ""))
        need(prefix.is_dir() and (prefix / "drive_c").is_dir(),
             "el prefijo del instalador fallido no se preparó")
        installed = prefix / "drive_c" / "Program Files" / "QuantumBenchSetup" / "app.exe"
        need(not installed.exists(), "el instalador fallido dejó un ejecutable instalado")
        apps_root = self.case_dir(cid) / "xdg-data" / "quantum" / "exe"
        metas = list(apps_root.glob("*/meta.json"))
        need(not metas, f"quedaron metadatos de un instalador fallido: {metas}")
        return {}

    # ------------------------------------------------------------ casos T3
    def case_t3_timeout_cleanup(self, case: Case) -> dict:
        cid = case.id
        hang = self.fixtures / "QuantumBenchHangSetup.exe"
        marker = self.case_dir(cid) / "out" / "hang.txt"
        env = {"QUANTUM_TEST_OUT": str(marker), "QUANTUM_EXE_TIMEOUT": "3"}
        _, data = self.harness(cid, "exe", hang, "hang", env, timeout=60)
        need(data.get("state") == "error", f"el instalador colgado no dio error: {data}")
        need(data.get("line") == "El instalador tardó demasiado y se cerró.",
             f"mensaje de timeout inesperado: {data.get('line')!r}")
        self.need_marker(marker, MARK_HANG, timeout=30)
        need(data.get("meta") is None, "se registró una app tras el timeout")
        need(data.get("desktop_exists") is False, "se creó .desktop tras el timeout")
        prefix = Path(data.get("prefix", ""))
        need(prefix.is_dir(), "no quedó prefijo donde comprobar la limpieza")
        leftover = self.wait_no_prefix_processes(prefix, timeout=8.0)
        need(not leftover, f"el timeout dejó procesos Wine vivos en el prefijo: {leftover}")
        return {"leftover": leftover}

    def case_t3_kill_prefix(self, case: Case) -> dict:
        cid = case.id
        prefix = self.case_dir(cid) / "xdg-data" / "quantum" / "exe" / "hangup" / "prefix"
        marker = self.case_dir(cid) / "out" / "hangup.txt"
        base = self.env(cid)
        base["QUANTUM_TEST_OUT"] = str(marker)
        proc = W.spawn_wine(self.fixtures / "QuantumBenchHangSetup.exe", prefix, base=base)
        try:
            self.need_marker(marker, MARK_HANG, timeout=45)
            pids = self.scan_prefix_processes(prefix)
            need(bool(pids), "el proceso Wine de prueba no aparece asociado al prefijo")
            W.kill_prefix(prefix, base=base)
            leftover = self.wait_no_prefix_processes(prefix, timeout=10.0)
            need(not leftover, f"wineserver -k dejó procesos vivos: {leftover}")
        finally:
            try:
                proc.wait(timeout=5)
            except subprocess.TimeoutExpired:
                try:
                    os.killpg(proc.pid, signal.SIGKILL)
                except OSError:
                    pass
                proc.wait(timeout=5)
        return {}

    # ------------------------------------------------------------ casos T4
    def _wineboot(self, prefix: Path, base: dict, timeout: float) -> float:
        prefix.mkdir(parents=True, exist_ok=True)
        env = W.wine_env(prefix, base)
        t0 = time.monotonic()
        res = self.run_cmd(["wineboot", "-u"], env, timeout=timeout)
        elapsed = time.monotonic() - t0
        need(not res.timed_out, f"wineboot agotó {timeout:.0f}s")
        need(res.rc == 0, f"wineboot rc={res.rc}: {res.stderr[-300:]!r}")
        need((prefix / "drive_c").is_dir(), f"wineboot no creó drive_c en {prefix}")
        return elapsed

    def _measure_portable(self, prefix: Path, base: dict, marker: Path,
                          timeout: float = BUDGET_PORTABLE_LAUNCH) -> tuple[float, int]:
        marker.unlink(missing_ok=True)
        run_env = dict(base)
        run_env["QUANTUM_TEST_OUT"] = str(marker)
        started = time.monotonic()
        proc = W.spawn_wine(self.fixtures / "portable.exe", prefix, base=run_env)
        peak_kb = 0
        ok = False
        try:
            deadline = started + timeout
            while time.monotonic() < deadline:
                peak_kb = max(peak_kb, self.scan_peak_rss_kb(prefix))
                try:
                    if marker.read_bytes() == MARK_PORTABLE:
                        ok = True
                        break
                except OSError:
                    pass
                if proc.poll() is not None:
                    try:
                        ok = marker.read_bytes() == MARK_PORTABLE
                    except OSError:
                        ok = False
                    break
                time.sleep(0.02)
            elapsed = time.monotonic() - started
            if not ok:
                raise BenchFail(f"portable no escribió la marca en {elapsed:.1f}s (timeout={timeout:.0f}s)")
            need(elapsed <= timeout, f"portable tardó {elapsed:.2f}s > {timeout:.0f}s")
            if proc.poll() is None:
                try:
                    proc.wait(timeout=10)
                except subprocess.TimeoutExpired:
                    raise BenchFail("el portable no terminó tras escribir la marca")
            need(proc.returncode == 0, f"el portable terminó con rc={proc.returncode}")
            return elapsed, peak_kb
        finally:
            if proc.poll() is None:
                try:
                    os.killpg(proc.pid, signal.SIGKILL)
                except OSError:
                    pass
                try:
                    proc.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    pass

    def case_t4_performance(self, case: Case) -> dict:
        cid = case.id
        base = self.env(cid)
        exe_root = self.case_dir(cid) / "xdg-data" / "quantum" / "exe"
        marker_dir = self.case_dir(cid) / "out"
        marker_dir.mkdir(parents=True, exist_ok=True)

        cold_samples: list[float] = []
        prefixes = []
        for i in range(3):
            prefix = exe_root / f"perf-cold-{i}" / "prefix"
            prefixes.append(prefix)
            elapsed = self._wineboot(prefix, base, timeout=BUDGET_COLD_PREFIX)
            need(elapsed <= BUDGET_COLD_PREFIX,
                 f"prefijo frío tardó {elapsed:.2f}s > {BUDGET_COLD_PREFIX:.0f}s")
            cold_samples.append(elapsed)
        warm_prefix = prefixes[0]
        for prefix in prefixes[1:]:
            W.kill_prefix(prefix, base=base)

        warm_samples = []
        for _ in range(3):
            res = self.run_cmd(["wine", "cmd", "/c", "exit"], W.wine_env(warm_prefix, base),
                               timeout=BUDGET_WARM_PREFIX)
            need(not res.timed_out and res.rc == 0,
                 f"prefijo caliente falló: rc={res.rc} timeout={res.timed_out} {res.stderr[-200:]!r}")
            need(res.duration_s <= BUDGET_WARM_PREFIX,
                 f"prefijo caliente tardó {res.duration_s:.2f}s > {BUDGET_WARM_PREFIX:.0f}s")
            warm_samples.append(res.duration_s)

        portable_samples: list[float] = []
        rss_samples_kb: list[int] = []
        marker = marker_dir / "perf-portable.txt"
        for _ in range(3):
            elapsed, peak_kb = self._measure_portable(warm_prefix, base, marker)
            portable_samples.append(elapsed)
            rss_samples_kb.append(peak_kb)
            need(peak_kb / 1024.0 <= BUDGET_PORTABLE_RSS_MIB,
                 f"el portable usó {peak_kb / 1024.0:.0f} MiB > {BUDGET_PORTABLE_RSS_MIB:.0f} MiB")
        rss_samples_mib = [kb / 1024.0 for kb in rss_samples_kb]

        installer_samples: list[float] = []
        marker_inst = marker_dir / "perf-installer.txt"
        setup = self.fixtures / "QuantumBenchSetup.exe"
        for _ in range(3):
            marker_inst.unlink(missing_ok=True)
            env = W.wine_env(warm_prefix, {**base, "QUANTUM_BENCH_INSTALLER_OUT": str(marker_inst)})
            res = self.run_cmd(["wine", str(setup)], env, timeout=BUDGET_INSTALLER, cwd=self.fixtures)
            need(not res.timed_out and res.rc == 0,
                 f"instalador de rendimiento falló: rc={res.rc} timeout={res.timed_out} {res.stderr[-200:]!r}")
            need(res.duration_s <= BUDGET_INSTALLER,
                 f"instalador tardó {res.duration_s:.2f}s > {BUDGET_INSTALLER:.0f}s")
            self.need_marker(marker_inst, MARK_INSTALLER, timeout=10)
            installed = warm_prefix / "drive_c" / "Program Files" / "QuantumBenchSetup" / "app.exe"
            need(installed.is_file(), "el instalador de rendimiento no copió app.exe")
            installer_samples.append(res.duration_s)

        metrics = {
            "cold_prefix_s": round(statistics.median(cold_samples), 4),
            "warm_prefix_s": round(statistics.median(warm_samples), 4),
            "portable_launch_s": round(statistics.median(portable_samples), 4),
            "portable_peak_rss_mib": round(statistics.median(rss_samples_mib), 2),
            "installer_s": round(statistics.median(installer_samples), 4),
        }
        self.perf = dict(metrics)
        self.perf_samples = {
            "cold_prefix_s": [round(x, 4) for x in cold_samples],
            "warm_prefix_s": [round(x, 4) for x in warm_samples],
            "portable_launch_s": [round(x, 4) for x in portable_samples],
            "portable_peak_rss_mib": [round(x, 2) for x in rss_samples_mib],
            "installer_s": [round(x, 4) for x in installer_samples],
            "budgets": {
                "cold_prefix_s": BUDGET_COLD_PREFIX,
                "warm_prefix_s": BUDGET_WARM_PREFIX,
                "portable_launch_s": BUDGET_PORTABLE_LAUNCH,
                "portable_peak_rss_mib": BUDGET_PORTABLE_RSS_MIB,
                "installer_s": BUDGET_INSTALLER,
            },
        }
        return metrics

    # ------------------------------------------------------------ catálogo
    def cases(self) -> list[Case]:
        return [
            Case("T0.tools", "T0", "Herramientas, Xvfb, PyQt6 y fixtures", "case_t0_tools"),
            Case("T1.portable", "T1", "Portable .exe: abrir, reabrir, lanzador, --run-app y --list", "case_t1_portable"),
            Case("T1.installer_exe", "T1", "Instalador .exe: instala, detecta, registra y ejecuta", "case_t1_installer_exe"),
            Case("T1.msi", "T1", "Instalador .msi con msiexec", "case_t1_msi"),
            Case("T1.msix", "T1", "Paquete .msix: extracción, manifiesto y ejecución", "case_t1_msix"),
            Case("T1.isolation_duplicates", "T1", "Prefijos aislados, reejecución y nombres duplicados", "case_t1_isolation_duplicates"),
            Case("T1.cli_errors", "T1", "Códigos de salida de la CLI ante errores", "case_t1_cli_errors"),
            Case("T2.paths_unicode_uri", "T2", "Rutas con espacios/acentos/apóstrofes/Unicode y URI file://", "case_t2_paths_unicode_uri"),
            Case("T2.locale_fallback", "T2", "Sin LANG: respaldo es_CL.UTF-8 y LCID es-CL", "case_t2_locale_fallback"),
            Case("T2.locale_es_mx", "T2", "LANG=es_MX.UTF-8 se respeta y llega como es-MX", "case_t2_locale_es_mx"),
            Case("T2.locale_en_us", "T2", "LANG=en_US.UTF-8 se respeta y llega como en-US", "case_t2_locale_en_us"),
            Case("T2.corrupt_exe", "T2", ".exe corrupto se rechaza sin registrar app", "case_t2_corrupt_exe"),
            Case("T2.corrupt_msix", "T2", ".msix corrupto se rechaza y limpia la extracción", "case_t2_corrupt_msix"),
            Case("T2.zip_slip", "T2", "Zip-slip, rutas absolutas y symlinks en .msix", "case_t2_zip_slip"),
            Case("T2.failed_installer", "T2", "Instalador con código 7 falla sin registrar app", "case_t2_failed_installer"),
            Case("T3.timeout_cleanup", "T3", "Instalador colgado: timeout, error y cero procesos vivos", "case_t3_timeout_cleanup"),
            Case("T3.kill_prefix", "T3", "wineserver -k limpia todos los procesos del prefijo", "case_t3_kill_prefix"),
            Case("T4.performance", "T4", "Rendimiento: prefijo frío/caliente, portable, RSS e instalador", "case_t4_performance"),
        ]

    # ------------------------------------------------------------ ejecución global
    def run(self, selected_tiers: set[str]) -> dict:
        started_wall = dt.datetime.now(dt.timezone.utc)
        started = time.monotonic()
        cases = [c for c in self.cases() if c.tier in selected_tiers]
        if not cases:
            raise BenchFail(f"no hay casos para los niveles seleccionados: {sorted(selected_tiers)}")
        self.build_fixtures()
        for case in cases:
            t0 = time.monotonic()
            if case.tier != "T0" and self.fixture_error:
                result = CaseResult(case.id, case.tier, case.title, "FAIL",
                                    round(time.monotonic() - t0, 3),
                                    f"fixtures no disponibles: {self.fixture_error}")
            else:
                try:
                    metrics = getattr(self, case.func_name)(case) or {}
                    result = CaseResult(case.id, case.tier, case.title, "PASS",
                                        round(time.monotonic() - t0, 3), "", metrics)
                except BenchFail as exc:
                    result = CaseResult(case.id, case.tier, case.title, "FAIL",
                                        round(time.monotonic() - t0, 3), str(exc) or "fallo")
                except Exception as exc:
                    result = CaseResult(case.id, case.tier, case.title, "FAIL",
                                        round(time.monotonic() - t0, 3),
                                        f"{type(exc).__name__}: {exc}")
                finally:
                    self.force_cleanup(case.id)
            self.results.append(result)
            shown = f"[{result.status}] {result.id} ({result.duration_s:.2f}s)"
            if result.detail:
                shown += f" — {result.detail}"
            print(shown, flush=True)

        total = len(self.results)
        passed = sum(1 for r in self.results if r.status == "PASS")
        failed = sum(1 for r in self.results if r.status == "FAIL")
        skipped = sum(1 for r in self.results if r.status == "SKIP")
        gate = "PASS" if total > 0 and passed == total and failed == 0 and skipped == 0 else "FAIL"

        baseline_info = self.compare_baseline()
        report = {
            "schema": 1,
            "benchmark": "quantum-wine-hard-bench",
            "required_gate": True,
            "started_utc": started_wall.isoformat(),
            "duration_s": round(time.monotonic() - started, 3),
            "environment": {
                "hostname": socket.gethostname(),
                "kernel": platform.release(),
                "machine": platform.machine(),
                "python": platform.python_version(),
                "wine": self.wine_version,
                "display_server": "Xvfb",
                "work_dir": str(self.work),
            },
            "summary": {
                "total": total, "passed": passed, "failed": failed, "skipped": skipped,
                "gate": gate,
            },
            "cases": [
                {
                    "id": r.id, "tier": r.tier, "title": r.title, "required": True,
                    "status": r.status, "duration_s": r.duration_s,
                    "detail": r.detail, "metrics": r.metrics,
                }
                for r in self.results
            ],
            "performance": self.perf,
            "performance_samples": self.perf_samples,
            "baseline": baseline_info,
        }
        if self.args.save_baseline:
            target = Path(self.args.save_baseline).expanduser().resolve()
            target.parent.mkdir(parents=True, exist_ok=True)
            baseline = {
                "schema": 1,
                "note": "Baseline informativo: la compuerta dura usa presupuestos absolutos, no este archivo.",
                "created_utc": report["started_utc"],
                "environment": report["environment"],
                "metrics": self.perf,
                "budgets": self.perf_samples.get("budgets", {}),
                "cases": {r.id: r.status for r in self.results},
            }
            target.write_text(json.dumps(baseline, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        return report

    def compare_baseline(self) -> dict:
        if self.args.baseline:
            path = Path(self.args.baseline).expanduser().resolve()
        else:
            candidate = HERE / "baseline.json"
            path = candidate if candidate.is_file() else None
        if path is None:
            return {"used": False, "reason": "sin baseline"}
        if not path.is_file():
            return {"used": False, "path": str(path), "reason": "archivo de baseline no encontrado"}
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
            base_metrics = data.get("metrics", {})
        except (OSError, ValueError) as exc:
            return {"used": False, "path": str(path), "reason": f"baseline ilegible: {exc}"}
        comparison: dict[str, dict] = {}
        warnings: list[str] = []
        for key, current in self.perf.items():
            base = base_metrics.get(key)
            if not isinstance(base, (int, float)) or base <= 0:
                continue
            ratio = round(float(current) / float(base), 3)
            status = "warn" if ratio > 2.5 else "ok"
            comparison[key] = {"baseline": base, "current": current, "ratio": ratio, "status": status}
            if status == "warn":
                warnings.append(f"{key}: {current} es {ratio}x el baseline {base} (solo aviso)")
        return {
            "used": True, "path": str(path), "policy": "informativo (nunca decide la compuerta)",
            "comparison": comparison, "warnings": warnings,
        }

    def cleanup_work(self) -> None:
        # Asegura que no quede ningún wineserver de ningún caso antes de borrar.
        # Un --work-dir preexistente del usuario no se borra entero: solo lo nuestro.
        if not self.work.is_dir() or self.args.keep:
            return
        if getattr(self, "_work_owned", False):
            shutil.rmtree(self.work, ignore_errors=True)
        else:
            for sub in ("cases", "fixtures"):
                shutil.rmtree(self.work / sub, ignore_errors=True)


def ensure_xvfb(argv: list[str]) -> None:
    """Reejecuta el benchmark dentro de Xvfb si aún no se hizo."""
    if os.environ.get("QUANTUM_WINE_BENCH_XVFB") == "1":
        return
    xvfb = shutil.which("xvfb-run")
    if not xvfb:
        print("ERROR: falta xvfb-run (instala xorg-server-xvfb o xvfb).", file=sys.stderr)
        sys.exit(2)
    cmd = [
        xvfb, "-a", "env", "-u", "WAYLAND_DISPLAY",
        "QT_QPA_PLATFORM=xcb", "QUANTUM_WINE_BENCH_XVFB=1",
        sys.executable, str(Path(__file__).resolve()), *argv,
    ]
    os.execvp(cmd[0], cmd)


def parse_tiers(value: str) -> set[str]:
    tiers = {part.strip().upper() for part in value.split(",") if part.strip()}
    bad = sorted(t for t in tiers if t not in TIERS)
    if bad:
        raise argparse.ArgumentTypeError(f"niveles inválidos: {', '.join(bad)}")
    return tiers


def main(argv: list[str] | None = None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)
    parser = argparse.ArgumentParser(description="Benchmark duro de Wine/.exe para Quantum Linux")
    parser.add_argument("--tier", type=parse_tiers, default=set(TIERS),
                        help="niveles a ejecutar, separados por coma (por defecto: T0,T1,T2,T3,T4)")
    parser.add_argument("--json", help="guardar el informe JSON en esta ruta")
    parser.add_argument("--baseline", help="JSON de baseline para comparar (informativo)")
    parser.add_argument("--save-baseline", help="guardar las métricas actuales como baseline JSON")
    parser.add_argument("--work-dir", help="directorio de trabajo (por defecto, temporal)")
    parser.add_argument("--fixtures", help="directorio donde construir/leer los fixtures")
    parser.add_argument("--keep", action="store_true", help="no borrar el directorio de trabajo")
    parser.add_argument("--list", action="store_true", help="listar los casos y salir")
    args = parser.parse_args(argv)

    if args.list:
        # Evita exigir DISPLAY solo para listar.
        print("T0.tools\nT1.portable\nT1.installer_exe\nT1.msi\nT1.msix\n"
              "T1.isolation_duplicates\nT1.cli_errors\n"
              "T2.paths_unicode_uri\nT2.locale_fallback\nT2.locale_es_mx\nT2.locale_en_us\n"
              "T2.corrupt_exe\nT2.corrupt_msix\nT2.zip_slip\nT2.failed_installer\n"
              "T3.timeout_cleanup\nT3.kill_prefix\nT4.performance")
        return 0

    ensure_xvfb(argv)
    try:
        bench = Bench(args)
        report = bench.run(args.tier)
    except (BenchFail, OSError, ValueError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2
    if args.json:
        target = Path(args.json).expanduser().resolve()
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    base = report.get("baseline", {})
    for warning in base.get("warnings", []):
        print(f"AVISO baseline: {warning}", flush=True)
    summary = report["summary"]
    print(f"RESULTADO: {summary['gate']} — {summary['passed']}/{summary['total']} casos, "
          f"{report['duration_s']:.1f}s", flush=True)
    if args.keep:
        print(f"Directorio de trabajo conservado: {bench.work}", flush=True)
    bench.cleanup_work()
    return 0 if summary["gate"] == "PASS" else 1


if __name__ == "__main__":
    sys.exit(main())
