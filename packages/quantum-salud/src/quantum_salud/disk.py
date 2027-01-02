"""Lectura del estado de Btrfs y resumen del scrub del sistema raíz."""

import json
import os
import re
import subprocess
import sys
from pathlib import Path


ROOT_MESSAGE = re.compile(r"\bBTRFS (?:error|warning) \(device ([^\s)]+)(?: state [^)]+)?\): (.*)", re.I)
READ_ERROR = re.compile(
    r"csum failed|checksum (?:error|verify failed)|decompression failed|read error|corrupt|I/O error",
    re.I,
)
DEVICE_STAT = re.compile(r"^\[(.+)\]\.(\w+_errs)\s+(\d+)$", re.M)


def kernel_errors(lines, devices):
    """Cuenta los mensajes de lectura dañada de los dispositivos de la raíz."""
    total = 0
    for line in lines:
        match = ROOT_MESSAGE.search(line)
        if match and os.path.basename(match[1]) in devices and READ_ERROR.search(match[2]):
            total += 1
    return total


def run_command(args, timeout=8):
    try:
        return subprocess.run(args, capture_output=True, encoding="utf-8", errors="replace", timeout=timeout)
    except (OSError, subprocess.SubprocessError):
        return None


def output(args):
    result = run_command(args)
    return result.stdout if result and result.returncode == 0 else ""


def inspect_root():
    result = {"btrfs": None, "kernel": None, "stats": None}
    root = output(["findmnt", "-nr", "-o", "FSTYPE,SOURCE,UUID", "--target", "/"]).split()
    if not root:
        return result
    result["btrfs"] = root[0] == "btrfs"
    if not result["btrfs"]:
        return result

    devices = set()
    if len(root) >= 2:
        source = root[1].split("[", 1)[0]
        devices.add(Path(source).resolve().name)
    if len(root) == 3:
        try:
            devices.update(p.name for p in (Path("/sys/fs/btrfs") / root[2] / "devices").iterdir())
        except OSError:
            pass

    stats = DEVICE_STAT.findall(output(["btrfs", "device", "stats", "/"]))
    if stats:
        result["stats"] = {f"{device}:{name}": int(value) for device, name, value in stats}
        devices.update(Path(device).resolve().name for device, _, _ in stats)

    if devices:
        log = output(["journalctl", "-k", "-b", "--no-pager", "-o", "cat"]) or output(["dmesg"])
        if log:
            result["kernel"] = kernel_errors(log.splitlines(), devices)
    return result


def check_root():
    result = inspect_root()
    if result["btrfs"] and (result["kernel"] is None or result["stats"] is None):
        elevated = run_command(
            ["/usr/bin/pkexec", "--disable-internal-agent", "/usr/lib/quantum/repair", "disk-status"],
            timeout=25,
        )
        if elevated and elevated.returncode == 0:
            for key, value in json.loads(elevated.stdout).items():
                if value is not None:
                    result[key] = value
    return result


def scrub_counts(log):
    """Devuelve los totales de bloques corregidos y no corregibles."""
    corrected = re.search(r"^\s*Corrected:\s*(\d+)", log, re.M)
    uncorrectable = re.search(r"^\s*Uncorrectable:\s*(\d+)", log, re.M)
    if corrected and uncorrectable:
        return int(corrected[1]), int(uncorrectable[1])
    if re.search(r"^\s*Error summary:\s*no errors found\s*$", log, re.M):
        return 0, 0
    return None


if __name__ == "__main__":
    print(json.dumps(inspect_root() if sys.argv[1:] == ["--privileged"] else check_root()))
