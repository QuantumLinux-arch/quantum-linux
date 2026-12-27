#!/usr/bin/env python3
"""Arnés del benchmark Wine: ejecuta el código real de quantum-exe dentro de un
proceso aislado y devuelve el resultado en JSON. No usa mocks ni sustituye Wine."""
from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
APP_SRC = REPO / "packages" / "quantum-store" / "src"
if str(APP_SRC) not in sys.path:
    sys.path.insert(0, str(APP_SRC))


def write_report(path: str, data: dict) -> None:
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")


def run_exe(args: argparse.Namespace) -> dict:
    from PyQt6.QtCore import QEventLoop, QTimer
    from PyQt6.QtGui import QGuiApplication

    from quantum_store import exe as E
    from quantum_store import wine as W

    _app = QGuiApplication([])
    _app.setApplicationName("quantum-exe-bench")
    obj = E.Exe(Path(args.file))
    obj.open(False)

    loop = QEventLoop()
    deadline = time.monotonic() + args.timeout
    poll = QTimer()
    poll.setInterval(50)

    def check() -> None:
        pending = getattr(obj, "_installer_proc", None) is not None
        if (obj.state in ("done", "error") and not pending) or time.monotonic() >= deadline:
            loop.quit()

    poll.timeout.connect(check)
    poll.start()
    QTimer.singleShot(0, check)
    loop.exec()
    poll.stop()
    # Si el QProcess del instalador sigue vivo, se espera a que Qt lo recoja
    # antes de destruir el objeto (evita el aborto de QProcess en el teardown).
    proc = getattr(obj, "_installer_proc", None)
    if proc is not None:
        try:
            proc.kill()
            proc.waitForFinished(5000)
        except Exception:
            pass

    slug = obj._slug or ""
    meta = W.load_meta(slug) if slug else None
    desktop = W.desktop_path(slug) if slug else None
    desktop_exists = bool(desktop and desktop.is_file())
    return {
        "completed": obj.state in ("done", "error"),
        "state": obj.state,
        "line": obj.line,
        "slug": slug,
        "meta": meta,
        "desktop_exists": desktop_exists,
        "desktop": desktop.read_text(encoding="utf-8") if desktop_exists else "",
        "prefix": str(obj._prefix) if obj._prefix else "",
    }


def run_unpack(args: argparse.Namespace) -> dict:
    from quantum_store import wine as W

    try:
        res = W.unpack_msix(Path(args.file), args.app_id, args.fallback)
    except Exception as exc:  # se informa al runner, que decide si era lo esperado
        return {"ok": False, "error": str(exc), "error_type": type(exc).__name__}
    return {
        "ok": True,
        "display": res.get("display", ""),
        "exe": str(res.get("exe", "")),
        "files": str(res.get("files", "")),
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--mode", choices=("exe", "unpack"), required=True)
    parser.add_argument("--file", required=True)
    parser.add_argument("--report", required=True)
    parser.add_argument("--timeout", type=float, default=120.0)
    parser.add_argument("--app-id", default="zip-test")
    parser.add_argument("--fallback", default="")
    args = parser.parse_args()

    try:
        data = run_exe(args) if args.mode == "exe" else run_unpack(args)
    except Exception as exc:
        data = {"harness_error": f"{type(exc).__name__}: {exc}"}
    write_report(args.report, data)
    return 0


if __name__ == "__main__":
    sys.exit(main())
