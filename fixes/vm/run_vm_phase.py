#!/usr/bin/env python3
"""Fase 4 (host WSL): arranca la VM QEMU/KVM con el ISO oficial, instala los
paquetes corregidos dentro de la VM, ejecuta vm_phase.sh y recoge evidencias."""
from __future__ import annotations

import argparse
import base64
import json
import os
import re
import shutil
import socket
import subprocess
import sys
import tarfile
import time
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
FIXES = HERE.parent
REPO = FIXES.parent
VM_DIR = Path(os.environ.get("QUANTUM_VM_DIR", "/root/vm"))
ISO = VM_DIR / "quantumlinux-2.7-2026.12.13-x86_64.iso"
SER = VM_DIR / "serial.sock"
MON = VM_DIR / "monitor.sock"
KEY = VM_DIR / "id_vm"
UNIT = "quantum-vm.service"
SSH_OPTS = [
    "-i", str(KEY), "-p", "2222",
    "-o", "StrictHostKeyChecking=no", "-o", "UserKnownHostsFile=/dev/null",
    "-o", "BatchMode=yes", "-o", "ConnectTimeout=5", "-o", "LogLevel=ERROR",
    "-o", "ServerAliveInterval=15", "-o", "ServerAliveCountMax=20",
]


class Serial:
    def __init__(self, path: str):
        self.sock = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
        self.sock.settimeout(0.2)
        last = None
        for _ in range(100):
            try:
                self.sock.connect(path)
                return
            except OSError as exc:
                last = exc
                time.sleep(0.1)
        raise last or OSError(f"no se pudo conectar a {path}")

    def read(self, seconds: float = 0.4) -> str:
        end = time.time() + seconds
        data = b""
        while time.time() < end:
            try:
                chunk = self.sock.recv(65536)
                if not chunk:
                    break
                data += chunk
            except socket.timeout:
                pass
        return data.decode("utf-8", "replace")

    def send(self, text: str) -> None:
        self.sock.sendall(text.encode())


def sh(cmd, timeout=None, check=False, env=None):
    r = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout, check=check, env=env)
    return r


def systemctl(*args: str) -> subprocess.CompletedProcess:
    return sh(["systemctl", *args], timeout=60)


def ssh_root(remote_cmd: str, timeout: int = 30):
    return sh(["ssh", *SSH_OPTS, "root@127.0.0.1", remote_cmd], timeout=timeout)


def http_ok(url: str) -> bool:
    try:
        with urllib.request.urlopen(url, timeout=3) as r:
            return r.status == 200
    except Exception:  # noqa: BLE001
        return False


def prepare_share(pkgs_dir: Path, out_dir: Path) -> None:
    share = VM_DIR / "share" / "qfix"
    if share.exists():
        shutil.rmtree(share)
    (share / "pkgs").mkdir(parents=True)
    (VM_DIR / "share" / "results").mkdir(parents=True, exist_ok=True)
    for f in sorted(pkgs_dir.glob("*.pkg.tar.zst")):
        shutil.copy2(f, share / "pkgs" / f.name)
    for src, dest in [
        (pkgs_dir / "SHA256SUMS", share / "pkgs" / "SHA256SUMS"),
        (FIXES / "phases.json", share / "phases.json"),
        (FIXES / "tests" / "verify_fixes.py", share / "verify_fixes.py"),
        (HERE / "vm_phase.sh", share / "vm_phase.sh"),
        (HERE / "vm_interact_test.py", share / "vm_interact_test.py"),
    ]:
        if not src.is_file():
            raise RuntimeError(f"falta {src}")
        shutil.copy2(src, dest)
    # Copia de los archivos QML originales del shell (108) para la medición A/B en la VM
    base_shell = Path(os.environ.get("QUANTUM_LOG_DIR", str(REPO.parent / "Quantum Linux - Log"))) / "repo-real" / "quantum-shell-1.0.0-108-any"
    rels = [
        "etc/xdg/quickshell/quantum/shell.qml",
        "etc/xdg/quickshell/quantum/services/Ai.qml",
        "etc/xdg/quickshell/quantum/services/Quarki.qml",
        "etc/xdg/quickshell/quantum/services/Settings.qml",
        "etc/xdg/quickshell/quantum/services/Shell.qml",
        "etc/xdg/quickshell/quantum/services/Updates.qml",
        "etc/xdg/quickshell/quantum/modules/assistant/Assistant.qml",
    ]
    if base_shell.is_dir():
        with tarfile.open(share / "base-shell.tar", "w") as tf:
            for rel in rels:
                src = base_shell / rel
                if src.is_file():
                    tf.add(src, arcname=rel)
    for p in share.rglob("*"):
        p.chmod(0o755 if p.is_dir() else 0o644)
    for name in ("verify-vm.out", "andromeda-fixed.png", "qs-new.log", "metrics-vm.txt", "wayfire-nested.log"):
        try:
            (VM_DIR / "share" / "results" / name).unlink()
        except FileNotFoundError:
            pass
    if not http_ok("http://127.0.0.1:8000/qfix/phases.json"):
        logf = open(VM_DIR / "share-server.log", "ab")
        subprocess.Popen([sys.executable, str(VM_DIR / "vm_share_server.py")],
                         stdin=subprocess.DEVNULL, stdout=logf, stderr=subprocess.STDOUT,
                         start_new_session=True, cwd=str(VM_DIR))
        deadline = time.time() + 10
        while time.time() < deadline and not http_ok("http://127.0.0.1:8000/qfix/phases.json"):
            time.sleep(0.3)
    if not http_ok("http://127.0.0.1:8000/qfix/vm_phase.sh"):
        raise RuntimeError("el servidor HTTP 8000 del host no sirve /qfix/vm_phase.sh")


def wait_serial_shell(ser: Serial, timeout: float = 150.0) -> bool:
    deadline = time.time() + timeout
    buf = ""
    while time.time() < deadline:
        ser.send("\n")
        buf += ser.read(1.0)
        if "[root@archlinux" in buf and "]#" in buf[buf.find("[root@archlinux"):]:
            return True
    return False


def wait_text(ser: Serial, marker: str, timeout: float = 20.0) -> str:
    deadline = time.time() + timeout
    buf = ""
    while time.time() < deadline:
        buf += ser.read(0.5)
        if marker in buf:
            return buf
    return buf


def bootstrap_vm(ser: Serial) -> None:
    pub = Path(str(KEY) + ".pub").read_text(encoding="utf-8").strip()
    bootstrap = f"""#!/bin/bash
echo QFIX_BOOTSTRAP_START
mountpoint -q /proc || mount -t proc proc /proc
mountpoint -q /sys || mount -t sysfs sysfs /sys
mountpoint -q /dev || mount -t devtmpfs devtmpfs /dev
mkdir -p /root/.ssh /etc/ssh/sshd_config.d /run/sshd
echo '{pub}' > /root/.ssh/authorized_keys
chmod 700 /root/.ssh; chmod 600 /root/.ssh/authorized_keys
cat > /etc/ssh/sshd_config.d/10-quantum-fix.conf <<'EOF'
PermitRootLogin yes
PasswordAuthentication no
PubkeyAuthentication yes
EOF
if [ -x /usr/bin/sshd ]; then
  [ -f /etc/ssh/ssh_host_ed25519_key ] || ssh-keygen -A >/dev/null 2>&1 || true
  mkdir -p /etc/systemd/system/multi-user.target.wants
  ln -sf /usr/lib/systemd/system/sshd.service /etc/systemd/system/multi-user.target.wants/sshd.service
fi
mkdir -p /etc/systemd/system/serial-getty@ttyS0.service.d
cat > /etc/systemd/system/serial-getty@ttyS0.service.d/autologin.conf <<'EOF'
[Service]
ExecStart=
ExecStart=-/sbin/agetty --autologin root --noclear %I $TERM
EOF
echo QFIX_BOOTSTRAP_DONE
"""
    b64 = base64.b64encode(bootstrap.encode()).decode()
    ser.send("echo " + b64 + " | base64 -d > /tmp/qfix_bootstrap.sh; bash /tmp/qfix_bootstrap.sh\n")
    out = wait_text(ser, "QFIX_BOOTSTRAP_DONE", timeout=25)
    if "QFIX_BOOTSTRAP_DONE" not in out:
        raise RuntimeError("el bootstrap por consola serie no terminó: " + out[-1200:])
    # esperar de vuelta el prompt de la shell PID 1 y ejecutar systemd en ella
    for _ in range(3):
        ser.send("\n")
        out = wait_text(ser, "[root@archlinux", timeout=6)
        if "[root@archlinux" in out:
            break
    ser.send("exec /usr/lib/systemd/systemd --system\n")
    time.sleep(3)
    boot_tail = ser.read(2.0)
    if boot_tail.strip():
        print("== VM serial tras exec systemd:\n" + boot_tail[-1200:], flush=True)
    # Cerrar la consola serie: si se queda conectada sin leer, el buffer de la
    # chardev se llena y systemd (que escribe en ttyS0) se queda bloqueado.
    try:
        ser.sock.close()
    except OSError:
        pass


def wait_ssh(timeout: float = 150.0) -> bool:
    deadline = time.time() + timeout
    last = ""
    while time.time() < deadline:
        r = ssh_root("echo SSH_OK", timeout=10)
        if r.returncode == 0 and "SSH_OK" in r.stdout:
            return True
        msg = (r.stderr or r.stdout or "").strip().splitlines()
        msg = msg[-1] if msg else f"rc={r.returncode}"
        if msg != last:
            print(f"   ssh esperando: {msg[:200]}", flush=True)
            last = msg
        time.sleep(2)
    return False


def wait_desktop(timeout: float = 120.0) -> bool:
    deadline = time.time() + timeout
    probe = ("test -S /run/user/1000/wayland-1 && pgrep -x qs >/dev/null && pgrep -x wayfire >/dev/null "
             "&& systemctl is-active -q sddm && echo DESKTOP_READY")
    while time.time() < deadline:
        r = ssh_root(probe, timeout=10)
        if "DESKTOP_READY" in r.stdout:
            return True
        time.sleep(2)
    return False


def hmp(cmd: str, wait: float = 0.8) -> str:
    s = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
    s.settimeout(2)
    s.connect(str(MON))
    time.sleep(0.1)
    try:
        s.recv(65536)
    except socket.timeout:
        pass
    s.sendall((cmd + "\n").encode())
    time.sleep(wait)
    out = b""
    s.settimeout(0.3)
    while True:
        try:
            b = s.recv(65536)
            if not b:
                break
            out += b
        except socket.timeout:
            break
    s.close()
    return out.decode("utf-8", "replace")


def screendump(png: Path) -> bool:
    ppm = VM_DIR / "shots" / "qfix-desktop.ppm"
    ppm.parent.mkdir(parents=True, exist_ok=True)
    try:
        if ppm.exists():
            ppm.unlink()
        hmp(f"screendump {ppm}", wait=1.0)
        if not ppm.exists() or ppm.stat().st_size < 100:
            return False
        os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
        from PyQt6.QtGui import QImage
        img = QImage(str(ppm))
        if img.isNull():
            return False
        png.parent.mkdir(parents=True, exist_ok=True)
        return bool(img.save(str(png)))
    except Exception as exc:  # noqa: BLE001
        print(f"aviso: no se pudo capturar pantalla VNC: {exc}", file=sys.stderr)
        return False


def capture_apps(ev: Path, result: dict) -> None:
    """Abre cada app corregida en el escritorio real de la VM y captura la pantalla
    completa (QEMU screendump). Si alguna no abre, se ignora sin tumbar la fase."""
    env = ("HOME=/home/liveuser USER=liveuser LOGNAME=liveuser XDG_RUNTIME_DIR=/run/user/1000 "
           "WAYLAND_DISPLAY=wayland-1 DISPLAY=:1 XDG_SESSION_TYPE=wayland XDG_SESSION_DESKTOP=quantum "
           "QT_QPA_PLATFORMTHEME=qt6ct")
    cases = [
        ("files-fixed.png", "quantum-files /home/liveuser", "[q]uantum-files|quantum_[f]iles", 12),
        ("store-fixed.png", "quantum-store", "[q]uantum-store|quantum_[s]tore", 12),
        ("foton-fixed.png", "foton", "[f]oton", 12),
        # Andrómeda: 35 s para que los iconos con respaldo en el APK (SuperTuxKart,
        # Puzzles) terminen de resolverse antes de la captura
        ("andromeda-desktop-fixed.png", "ANDROMEDA_DEMO=1 ANDROMEDA_TAB=explore ANDROMEDA_SIZE=1180x780 andromeda",
         "[a]ndromeda", 35),
    ]
    all_pat = "[q]uantum-files|quantum_[f]iles|[q]uantum-store|quantum_[s]tore|python3 -m [f]oton|/[f]oton|[a]ndromeda"
    for name, cmdline, pat, wait in cases:
        try:
            # limpiar y lanzar en SSH separados: si el pkill y el nombre de la app
            # comparten línea de comandos, pkill -f mata a su propia shell
            ssh_root(f"pkill -f '{all_pat}' >/dev/null 2>&1; sleep 0.6", timeout=10)
            ssh_root(f"setsid -f runuser -u liveuser -- env {env} {cmdline} "
                     f">/tmp/qfix/evidencia-app.log 2>&1", timeout=15)
            time.sleep(wait)
            png = ev / name
            if screendump(png) and png.stat().st_size > 10000:
                result["artifacts"].append(str(png))
        except Exception as exc:  # noqa: BLE001
            print(f"aviso: captura de {name} falló: {exc}", file=sys.stderr)
        finally:
            try:
                ssh_root(f"pkill -f '{pat}' >/dev/null 2>&1", timeout=10)
            except Exception:  # noqa: BLE001
                pass
            time.sleep(0.4)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--pkgs-dir", required=True)
    ap.add_argument("--out-dir", required=True)
    ap.add_argument("--json-out", required=True)
    ap.add_argument("--keep-vm", action="store_true", help="No apagar la VM al terminar (depuración)")
    args = ap.parse_args()
    pkgs_dir = Path(args.pkgs_dir)
    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    ev = out_dir / "evidencias"
    ev.mkdir(parents=True, exist_ok=True)
    result = {"ok": False, "started": time.strftime("%Y-%m-%d %H:%M:%S"), "inside_rc": None,
              "pass": 0, "fail": 0, "info": 0, "artifacts": [], "error": ""}
    out_log = out_dir / "vm-inside.log"
    try:
        for p in (ISO, KEY, VM_DIR / "vm_share_server.py"):
            if not p.exists():
                raise RuntimeError(f"falta infraestructura de VM: {p}")
        prepare_share(pkgs_dir, out_dir)
        print("== VM: deteniendo instancia previa y arrancando quantum-vm.service", flush=True)
        systemctl("stop", UNIT)
        time.sleep(1)
        systemctl("reset-failed", UNIT)
        try:
            (VM_DIR / "qemu.log").write_text("", encoding="utf-8")
        except OSError:
            pass
        r = systemctl("start", UNIT)
        if r.returncode != 0:
            raise RuntimeError(f"systemctl start {UNIT}: {(r.stderr or r.stdout).strip()[:300]}")
        deadline = time.time() + 25
        while time.time() < deadline and not (SER.exists() and MON.exists()):
            time.sleep(0.4)
        if not (SER.exists() and MON.exists()):
            raise RuntimeError("QEMU no creó los sockets serie/monitor: " + (VM_DIR / "qemu.log").read_text(errors="replace")[-800:])
        ser = Serial(str(SER))
        if not wait_serial_shell(ser, 150):
            raise RuntimeError("no apareció la shell init=/bin/bash en la consola serie")
        print("== VM: shell init=/bin/bash lista; bootstrap por serie", flush=True)
        bootstrap_vm(ser)
        print("== VM: systemd arrancado en PID 1; esperando SSH", flush=True)
        if not wait_ssh(int(os.environ.get("QVM_WAIT_SSH", "150"))):
            raise RuntimeError("SSH no respondió")
        print("== VM: SSH OK; esperando escritorio (Wayfire/Quickshell)", flush=True)
        if not wait_desktop(120):
            raise RuntimeError("el escritorio Wayfire/Quickshell no estuvo listo en 120 s")
        print("== VM: escritorio listo; ejecutando vm_phase.sh dentro de la VM", flush=True)
        cmd = ("curl -fsS -m 20 http://10.0.2.2:8000/qfix/vm_phase.sh -o /tmp/qfix_vm_phase.sh "
               "&& bash /tmp/qfix_vm_phase.sh")
        r = ssh_root(cmd, timeout=1200)
        inside = (r.stdout or "") + (r.stderr or "")
        out_log.write_text(inside, encoding="utf-8")
        print(inside, end="" if inside.endswith("\n") else "\n", flush=True)
        result["inside_rc"] = r.returncode
        m = re.search(r"RESUMEN_VM PASS=(\d+) FAIL=(\d+) INFO=(\d+)", inside)
        if m:
            result["pass"], result["fail"], result["info"] = map(int, m.groups())
        # recoger evidencias subidas por la VM
        for name in ("verify-vm.out", "andromeda-fixed.png", "qs-new.log", "metrics-vm.txt", "wayfire-nested.log"):
            src = VM_DIR / "share" / "results" / name
            if src.is_file():
                dst = ev / name
                shutil.copy2(src, dst)
                result["artifacts"].append(str(dst))
        # capturas reales del escritorio con cada app (mejor esfuerzo: no hace fallar la fase)
        if r.returncode == 0:
            capture_apps(ev, result)
        png = ev / "desktop-fixed.png"
        if screendump(png):
            result["artifacts"].append(str(png))
        result["ok"] = bool(r.returncode == 0 and m and result["fail"] == 0 and result["pass"] > 0)
        if not result["ok"]:
            result["error"] = f"vm_phase.sh rc={r.returncode} resumen={m.group(0) if m else 'no encontrado'}"
    except Exception as exc:  # noqa: BLE001
        import traceback
        traceback.print_exc()
        result["error"] = f"{type(exc).__name__}: {exc}"
    finally:
        if not args.keep_vm:
            systemctl("stop", UNIT)
        result["finished"] = time.strftime("%Y-%m-%d %H:%M:%S")
        Path(args.json_out).write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"VM_RESULT ok={result['ok']} pass={result['pass']} fail={result['fail']} info={result['info']} "
          f"error={result['error']}", flush=True)
    return 0 if result["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
