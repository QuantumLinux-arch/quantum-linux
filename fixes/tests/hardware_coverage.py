#!/usr/bin/env python3
"""Auditoría estática de cobertura de drivers y firmware del ISO Quantum Linux.

No es una prueba física de hardware: simula los IDs reales de PCI y USB de hwdata
contra los alias de módulos del kernel (modules.alias + modules.builtin.modinfo)
del rootfs del ISO, y comprueba que las dependencias de módulos y los firmware
referenciados existan en la imagen. Uso:

  python3 hardware_coverage.py --root /root/iso-rootfs --kernel 7.3.8-zen1-1-zen \
      --out reporte.txt --json reporte.json
"""
from __future__ import annotations

import argparse
import glob
import json
import os
import random
import re
import sys
from collections import Counter
from pathlib import Path

PCI_ALIAS_RE = re.compile(r"^pci:v([0-9A-Fa-f]{8})d([0-9A-Fa-f]{8})")
USB_ALIAS_RE = re.compile(r"^usb:v([0-9A-Fa-f]{4})p([0-9A-Fa-f]{4})")
USB_VENDOR_ALIAS_RE = re.compile(r"^usb:v([0-9A-Fa-f]{4})p\*")


def parse_pci_ids(path: Path):
    devices, vendors = {}, {}
    vendor = None
    for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
        if not line.strip() or line.startswith("#"):
            continue
        if line.startswith("C ") or (line[:1] not in ("\t", " ") and not re.match(r"^[0-9A-Fa-f]{4}\s", line)):
            if line.startswith("C "):
                vendor = None
            continue
        if not line.startswith("\t"):
            m = re.match(r"^([0-9A-Fa-f]{4})\s+(.*)$", line)
            if m:
                vendor = m.group(1).lower()
                vendors.setdefault(vendor, m.group(2).strip())
            continue
        if line.startswith("\t\t"):
            continue
        m = re.match(r"^\t([0-9A-Fa-f]{4})\s+(.*)$", line)
        if m and vendor:
            devices.setdefault(vendor, {})[m.group(1).lower()] = m.group(2).strip()
    return vendors, devices


def parse_usb_ids(path: Path):
    devices, vendors = {}, {}
    vendor = None
    for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
        if not line.strip() or line.startswith("#"):
            continue
        if line.startswith("C "):
            vendor = None
            continue
        if not line.startswith("\t"):
            m = re.match(r"^([0-9A-Fa-f]{4})\s+(.*)$", line)
            if m:
                vendor = m.group(1).lower()
                vendors.setdefault(vendor, m.group(2).strip())
            else:
                vendor = None
            continue
        if line.startswith("\t\t"):
            continue
        m = re.match(r"^\t([0-9A-Fa-f]{4})\s+(.*)$", line)
        if m and vendor:
            devices.setdefault(vendor, {})[m.group(1).lower()] = m.group(2).strip()
    return vendors, devices


def parse_aliases(module_dir: Path):
    pci_exact, usb_exact, usb_vendor = {}, {}, {}
    pci_generic = usb_generic = 0
    source_counts = Counter()

    def add(pat: str, module: str, source: str):
        nonlocal pci_generic, usb_generic
        pat = pat.strip()
        if pat.startswith("pci:"):
            m = PCI_ALIAS_RE.match(pat)
            if m:
                vid = f"{int(m.group(1), 16) & 0xFFFF:04x}"
                did = f"{int(m.group(2), 16) & 0xFFFF:04x}"
                pci_exact.setdefault((vid, did), module)
            else:
                pci_generic += 1
            source_counts[f"pci:{source}"] += 1
        elif pat.startswith("usb:"):
            m = USB_ALIAS_RE.match(pat)
            if m:
                usb_exact.setdefault((m.group(1).lower(), m.group(2).lower()), module)
            else:
                m2 = USB_VENDOR_ALIAS_RE.match(pat)
                if m2:
                    usb_vendor.setdefault(m2.group(1).lower(), module)
                else:
                    usb_generic += 1
            source_counts[f"usb:{source}"] += 1

    for line in (module_dir / "modules.alias").read_text(encoding="utf-8", errors="replace").splitlines():
        parts = line.split()
        if len(parts) >= 3 and parts[0] == "alias":
            add(parts[1], parts[2], "modules.alias")
    builtin = (module_dir / "modules.builtin.modinfo").read_bytes().split(b"\0")
    for entry in builtin:
        if b".alias=" not in entry:
            continue
        try:
            name, val = entry.decode("utf-8", "replace").split(".alias=", 1)
        except ValueError:
            continue
        if val.startswith(("pci:", "usb:")):
            add(val, name, "builtin")
    return pci_exact, usb_exact, usb_vendor, pci_generic, usb_generic, source_counts


def audit_bus(vendors, devices, exact, vendor_fallback=None):
    total = exact_ok = vendor_ok = 0
    missing = []
    per_vendor_total, per_vendor_ok = Counter(), Counter()
    for vid, devs in devices.items():
        for did, dname in devs.items():
            total += 1
            per_vendor_total[vid] += 1
            if (vid, did) in exact:
                exact_ok += 1
                per_vendor_ok[vid] += 1
            elif vendor_fallback and vid in vendor_fallback:
                vendor_ok += 1
                per_vendor_ok[vid] += 1
            else:
                missing.append((vid, did, dname))
    top_missing = []
    for vid, n in per_vendor_total.items():
        miss = n - per_vendor_ok[vid]
        if miss:
            top_missing.append((miss, n, vid, vendors.get(vid, "")))
    top_missing.sort(reverse=True)
    return {
        "total": total, "exact": exact_ok, "vendor_fallback": vendor_ok,
        "unsupported": len(missing), "pct_exact": round(100.0 * exact_ok / total, 1) if total else 0.0,
        "pct_any": round(100.0 * (exact_ok + vendor_ok) / total, 1) if total else 0.0,
        "top_missing_vendors": [{"vendor": v, "name": n, "missing": m, "total": t} for m, t, v, n in top_missing[:12]],
        "missing_sample": missing[:20],
    }


def firmware_present(root: Path, rel: str) -> bool:
    fw = root / "usr/lib/firmware"
    # el nombre puede venir con ruta y a veces con espacios
    rel = rel.strip().lstrip("/")
    if not rel:
        return True
    if "*" in rel or "?" in rel or "[" in rel:
        # el nombre puede ser un patrón (p. ej. brcm/brcmbt4388*.ptb)
        base = str(fw / rel)
        for pat in (base, base + ".zst", base + ".xz"):
            for hit in glob.glob(pat):
                p = Path(hit)
                if p.is_file():
                    return True
                if p.is_symlink():
                    try:
                        if p.resolve().is_file():
                            return True
                    except OSError:
                        pass
        return False
    cands = [rel, rel + ".zst", rel + ".xz"]
    # los módulos modernos a veces piden un fichero dentro de un .zst con nombre sin comprimir
    for c in cands:
        p = fw / c
        if p.is_file():
            return True
        if p.is_symlink():
            try:
                target = p.resolve()
                if target.is_file() or Path(str(target) + ".zst").is_file() or Path(str(target) + ".xz").is_file():
                    return True
            except OSError:
                pass
    return False


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", default="/root/iso-rootfs")
    ap.add_argument("--kernel", default="7.3.8-zen1-1-zen")
    ap.add_argument("--out", default="")
    ap.add_argument("--json", default="")
    args = ap.parse_args()
    root = Path(args.root)
    mod_dir = root / "usr/lib/modules" / args.kernel
    hw = root / "usr/share/hwdata"
    pci_vendors, pci_devs = parse_pci_ids(hw / "pci.ids")
    usb_vendors, usb_devs = parse_usb_ids(hw / "usb.ids")
    pci_exact, usb_exact, usb_vendor, pci_generic, usb_generic, src = parse_aliases(mod_dir)
    pci = audit_bus(pci_vendors, pci_devs, pci_exact)
    usb = audit_bus(usb_vendors, usb_devs, usb_exact, usb_vendor)
    # Muestra determinista de 5000 IDs (2500 PCI + 2500 USB) para la prueba solicitada
    rng = random.Random(20261226)
    def sample(devices, n):
        items = [(v, d, dn) for v, devs in devices.items() for d, dn in devs.items()]
        return rng.sample(items, min(n, len(items)))
    sp, su = sample(pci_devs, 2500), sample(usb_devs, 2500)
    sp_ok = sum(1 for v, d, _ in sp if (v, d) in pci_exact)
    su_exact = sum(1 for v, d, _ in su if (v, d) in usb_exact)
    su_any = sum(1 for v, d, _ in su if (v, d) in usb_exact or v in usb_vendor)
    sample5000 = {"total": len(sp) + len(su), "pci": len(sp), "usb": len(su),
                  "pci_exact": sp_ok, "usb_exact": su_exact, "usb_any": su_any,
                  "coverage_exact_pct": round(100.0 * (sp_ok + su_exact) / (len(sp) + len(su)), 1),
                  "coverage_any_pct": round(100.0 * (sp_ok + su_any) / (len(sp) + len(su)), 1)}
    # Dependencias de módulos
    dep_missing = []
    dep_lines = (mod_dir / "modules.dep").read_text(encoding="utf-8", errors="replace").splitlines()
    module_files = 0
    for line in dep_lines:
        if ":" not in line:
            continue
        mod, deps = line.split(":", 1)
        for rel in [mod.strip()] + [d.strip() for d in deps.split() if d.strip()]:
            if not rel:
                continue
            if not (mod_dir / rel).is_file():
                dep_missing.append(rel)
            else:
                module_files += 1
    # Firmware referenciado por módulos comprimidos (.ko.zst)
    fw_refs = {}
    try:
        from compression import zstd as _zstd  # Python 3.14+
    except Exception:
        _zstd = None
    ko_files = sorted(mod_dir.rglob("*.ko.zst"))
    if _zstd is not None:
        for ko in ko_files:
            try:
                data = _zstd.decompress(ko.read_bytes())
            except Exception:
                continue
            for m in re.finditer(rb"firmware=([^\x00\s]+)", data):
                name = m.group(1).decode("utf-8", "replace")
                fw_refs.setdefault(name, set()).add(ko.name.replace(".ko.zst", ""))
    # builtin firmware
    for entry in (mod_dir / "modules.builtin.modinfo").read_bytes().split(b"\0"):
        if b".firmware=" in entry:
            try:
                name, val = entry.decode("utf-8", "replace").split(".firmware=", 1)
            except ValueError:
                continue
            fw_refs.setdefault(val.strip(), set()).add(name + " (builtin)")
    missing_fw = {k: sorted(v) for k, v in fw_refs.items() if not firmware_present(root, k)}
    fw_total = len(fw_refs)
    report = {
        "root": str(root), "kernel": args.kernel,
        "modules_ko": len(ko_files), "module_files_resolved": module_files,
        "alias_counts": {"pci_exact": len(pci_exact), "usb_exact": len(usb_exact),
                         "usb_vendor": len(usb_vendor), "pci_generic": pci_generic,
                         "usb_generic": usb_generic, "sources": dict(src)},
        "pci": pci, "usb": usb, "sample5000": sample5000,
        "module_dep_missing": sorted(set(dep_missing))[:50],
        "module_dep_missing_count": len(set(dep_missing)),
        "firmware": {"referenced_unique": fw_total, "present": fw_total - len(missing_fw),
                     "missing_unique": len(missing_fw),
                     "missing_sample": [{"file": k, "modules": v[:4]} for k, v in list(missing_fw.items())[:25]]},
        "firmware_zstd_available": _zstd is not None,
    }
    lines = []
    lines.append("== Auditoría de hardware/drivers/firmware del ISO Quantum Linux 2.7 ==")
    lines.append(f"Kernel {args.kernel} · módulos .ko.zst: {len(ko_files)} · alias PCI exactos: {len(pci_exact)} · alias USB exactos: {len(usb_exact)} · USB por fabricante: {len(usb_vendor)}")
    lines.append(f"PCI (hwdata {pci['total']} IDs): con alias exacto {pci['exact']} ({pci['pct_exact']} %), sin alias {pci['unsupported']}")
    lines.append(f"USB (hwdata {usb['total']} IDs): con alias exacto {usb['exact']} ({usb['pct_exact']} %), +fallback por fabricante {usb['vendor_fallback']} → {usb['pct_any']} %, sin alias {usb['unsupported']}")
    lines.append("Nota: los controladores genéricos por clase USB (HID, almacenamiento, audio, vídeo, serie) no se asignan a un ID concreto; la cifra exacta es la cota inferior conservadora.")
    lines.append(f"Muestra de 5000 IDs reales (2500 PCI + 2500 USB, semilla 20261226): cobertura exacta {sample5000['coverage_exact_pct']} % · con fallback USB {sample5000['coverage_any_pct']} %")
    lines.append("")
    lines.append("PCI: fabricantes con más IDs sin alias de módulo:")
    for v in pci["top_missing_vendors"]:
        lines.append(f"  - {v['vendor']} {v['name']}: {v['missing']}/{v['total']}")
    lines.append("USB: fabricantes con más IDs sin alias de módulo:")
    for v in usb["top_missing_vendors"]:
        lines.append(f"  - {v['vendor']} {v['name']}: {v['missing']}/{v['total']}")
    lines.append("")
    lines.append(f"Dependencias de módulos: {report['module_dep_missing_count']} rutas faltantes en modules.dep")
    lines.append(f"Firmware referenciado único: {fw_total} · presente: {report['firmware']['present']} · faltante: {len(missing_fw)}")
    for item in report["firmware"]["missing_sample"]:
        lines.append(f"  - falta {item['file']} (referenciado por {', '.join(item['modules'][:3])})")
    text = "\n".join(lines) + "\n"
    print(text)
    if args.out:
        Path(args.out).write_text(text, encoding="utf-8")
    if args.json:
        Path(args.json).write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
