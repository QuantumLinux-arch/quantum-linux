"""Pruebas de Fase 1 de Andrómeda (sin Waydroid real).

Cubren el parser APK (AXML propio), preparación segura de lotes XAPK/APKS,
selección de splits por ABI, OBB, caché de iconos con TTL, parseo de dumpsys,
flujo de instalación con binarios falsos de waydroid/adb en PATH y la caché de
imágenes WebImageProvider de Quantum Store.

Uso: python3 -m unittest discover -s tests/andromeda -v
Para probar un APK real: ANDROMEDA_TEST_APK=/ruta/app.apk python3 -m unittest ...
"""
from __future__ import annotations

import importlib
import json
import os
import stat
import struct
import sys
import tempfile
import threading
import time
import unittest
import urllib.parse
import zipfile
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
ANDROMEDA_SRC = REPO / "packages" / "quantum-andromeda" / "src"
STORE_SRC = REPO / "packages" / "quantum-store" / "src"
for p in (str(ANDROMEDA_SRC), str(STORE_SRC)):
    if p not in sys.path:
        sys.path.insert(0, p)

# Entorno aislado ANTES de importar andromeda.android (sus rutas se calculan al importar).
_TMP_ROOT = Path(tempfile.mkdtemp(prefix="andromeda-test-"))
os.environ["HOME"] = str(_TMP_ROOT / "home")
os.environ["XDG_CACHE_HOME"] = str(_TMP_ROOT / "cache")
os.environ["XDG_DATA_HOME"] = str(_TMP_ROOT / "data")
os.environ["XDG_CONFIG_HOME"] = str(_TMP_ROOT / "config")
os.environ["XDG_STATE_HOME"] = str(_TMP_ROOT / "state")
os.environ["ANDROMEDA_DEMO"] = "0"
os.environ["ANDROMEDA_TEST_SRC"] = str(ANDROMEDA_SRC)
os.environ["ANDROMEDA_TEST_STATE"] = str(_TMP_ROOT / "fake-state.json")
for key in ("HOME", "XDG_CACHE_HOME", "XDG_DATA_HOME", "XDG_CONFIG_HOME", "XDG_STATE_HOME"):
    Path(os.environ[key]).mkdir(parents=True, exist_ok=True)

from andromeda import android as A  # noqa: E402
from andromeda import apk  # noqa: E402

_FAKE_BIN = _TMP_ROOT / "fakebin"
_FAKE_BIN.mkdir(parents=True, exist_ok=True)


# ------------------------------------------------------------------ AXML mínimo de prueba

def _enc_len(n: int) -> bytes:
    if n > 0x7F:
        return bytes([0x80 | (n >> 8), n & 0xFF])
    return bytes([n])


def _string_pool(strings: list[str]) -> bytes:
    offsets: list[int] = []
    blob = bytearray()
    for s in strings:
        b = s.encode("utf-8")
        u16 = len(s.encode("utf-16-le")) // 2
        offsets.append(len(blob))
        blob += _enc_len(u16) + _enc_len(len(b)) + b + b"\x00"
    header_size = 28
    strings_start = header_size + 4 * len(strings)
    raw = b"".join(struct.pack("<I", o) for o in offsets) + bytes(blob)
    size = strings_start + len(blob)
    pad = (-size) % 4
    return (struct.pack("<HHI", 0x0001, 28, size + pad) +
            struct.pack("<IIIII", len(strings), 0, 0x100, strings_start, 0) +
            raw + b"\x00" * pad)


def _start_element(strings: list[str], tag: str, attrs: list[tuple[str, str, object]]) -> bytes:
    def idx(s: str) -> int:
        if s not in strings:
            strings.append(s)
        return strings.index(s)

    nodes: list[bytes] = []
    packed = bytearray()
    for name, kind, value in attrs:
        name_idx = idx(name)
        if kind == "str":
            si = idx(str(value))
            packed += struct.pack("<IIIHBBI", 0xFFFFFFFF, name_idx, si, 8, 0, 0x03, si)
        elif kind == "int":
            packed += struct.pack("<IIIHBBI", 0xFFFFFFFF, name_idx, 0xFFFFFFFF, 8, 0, 0x10, int(value))
        elif kind == "ref":
            packed += struct.pack("<IIIHBBI", 0xFFFFFFFF, name_idx, 0xFFFFFFFF, 8, 0, 0x01, int(value))
        else:
            raise ValueError(kind)
    name_idx = idx(tag)
    size = 16 + 20 + 20 * len(attrs)
    head = struct.pack("<HHIII", 0x0102, 16, size, 1, 0xFFFFFFFF)
    ext = struct.pack("<IIHHHHHH", 0xFFFFFFFF, name_idx, 20, 20, len(attrs), 0, 0, 0)
    return head + ext + bytes(packed)


def _end_element(strings: list[str], tag: str) -> bytes:
    if tag not in strings:
        strings.append(tag)
    name_idx = strings.index(tag)
    return struct.pack("<HHIIIII", 0x0103, 16, 24, 1, 0xFFFFFFFF, 0xFFFFFFFF, name_idx)


def build_axml(tree: dict) -> bytes:
    """tree = {"tag", "attrs": [(name, kind, value)], "children": [...]}"""
    strings: list[str] = []
    chunks: list[bytes] = []

    def walk(node: dict) -> None:
        chunks.append(_start_element(strings, node["tag"], node.get("attrs", [])))
        for child in node.get("children", []):
            walk(child)
        chunks.append(_end_element(strings, node["tag"]))

    walk(tree)
    pool = _string_pool(strings)
    body = pool + b"".join(chunks)
    return struct.pack("<HHI", 0x0003, 8, 8 + len(body)) + body


def manifest_tree(package: str, name: str, *, split: str = "", version_name: str = "1.0",
                  version_code: int = 1, min_sdk: int = 21, target_sdk: int = 34,
                  permissions: tuple[str, ...] = ("android.permission.INTERNET",)) -> dict:
    attrs = [("package", "str", package), ("versionCode", "int", version_code),
             ("versionName", "str", version_name)]
    if split:
        attrs.append(("split", "str", split))
    children = [
        {"tag": "uses-sdk", "attrs": [("minSdkVersion", "int", min_sdk), ("targetSdkVersion", "int", target_sdk)]},
        *[{"tag": "uses-permission", "attrs": [("name", "str", p)]} for p in permissions],
        {"tag": "application", "attrs": [("label", "str", name)], "children": [
            {"tag": "activity", "attrs": [("name", "str", f"{package}.MainActivity")], "children": [
                {"tag": "intent-filter", "children": [
                    {"tag": "action", "attrs": [("name", "str", "android.intent.action.MAIN")]},
                    {"tag": "category", "attrs": [("name", "str", "android.intent.category.LAUNCHER")]},
                ]},
            ]},
        ]},
    ]
    return {"tag": "manifest", "attrs": attrs, "children": children}


def make_apk(path: Path, package: str, name: str, **kwargs) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("AndroidManifest.xml", build_axml(manifest_tree(package, name, **kwargs)))
    return path


def make_bundle(path: Path, files: dict[str, bytes]) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as zf:
        for name, data in files.items():
            zf.writestr(name, data)
    return path


# ------------------------------------------------------------------ waydroid / adb falsos

_WAYDROID = r'''#!/usr/bin/env python3
import json, os, sys
sys.path.insert(0, os.environ["ANDROMEDA_TEST_SRC"])
state_path = os.environ["ANDROMEDA_TEST_STATE"]
try:
    state = json.load(open(state_path))
except Exception:
    state = {}
state.setdefault("apps", {})
state.setdefault("calls", [])
state.setdefault("adb_installs", [])
state.setdefault("adb_pushes", [])
args = sys.argv[1:]
state["calls"].append(["waydroid"] + args)

def save():
    with open(state_path, "w") as fh:
        json.dump(state, fh)

if args[:1] == ["status"]:
    print("Session: RUNNING"); save(); sys.exit(0)
if args[:2] == ["app", "list"]:
    for pkg, meta in state["apps"].items():
        print("Name: %s" % meta.get("name", pkg))
        print("packageName: %s" % pkg)
        print("")
    save(); sys.exit(0)
if args[:2] == ["app", "install"]:
    from andromeda import apk
    info = apk.parse_apk(args[2])
    state["apps"][info["package"]] = {"name": info["name"]}
    print("Success"); save(); sys.exit(0)
if args[:2] == ["app", "remove"]:
    state["apps"].pop(args[2], None); save(); sys.exit(0)
if args[:3] == ["shell", "getprop", "ro.product.cpu.abilist"]:
    print(state.get("abilist", "x86_64,x86,arm64-v8a,armeabi-v7a")); save(); sys.exit(0)
if args[:2] == ["shell", "dumpsys"]:
    print(state.get("dumpsys", "")); save(); sys.exit(0)
if args[:1] == ["shell"]:
    print("Starting: Intent { act=android.intent.action.VIEW }"); save(); sys.exit(0)
save(); sys.exit(0)
'''

_ADB = r'''#!/usr/bin/env python3
import json, os, sys
sys.path.insert(0, os.environ["ANDROMEDA_TEST_SRC"])
state_path = os.environ["ANDROMEDA_TEST_STATE"]
try:
    state = json.load(open(state_path))
except Exception:
    state = {}
state.setdefault("apps", {})
state.setdefault("calls", [])
state.setdefault("adb_installs", [])
state.setdefault("adb_pushes", [])
args = sys.argv[1:]
state["calls"].append(["adb"] + args)

def save():
    with open(state_path, "w") as fh:
        json.dump(state, fh)

if args[:1] == ["connect"]:
    print("connected to %s" % args[1]); save(); sys.exit(0)
if args[:1] == ["devices"]:
    print("List of devices attached\n192.168.240.112:5555\tdevice\n"); save(); sys.exit(0)
if args[:2] == ["-s", "192.168.240.112:5555"]:
    rest = args[2:]
    if rest[:1] == ["install-multiple"]:
        paths = [p for p in rest[1:] if not p.startswith("-")]
        from andromeda import apk
        base = None
        for p in paths:
            info = apk.parse_apk(p)
            if not info.get("split"):
                base = info
        if base is None:
            print("Failure [no base]"); save(); sys.exit(1)
        state["adb_installs"].append({"paths": paths, "package": base["package"]})
        state["apps"][base["package"]] = {"name": base["name"]}
        save(); print("Success"); sys.exit(0)
    if rest[:1] == ["push"]:
        state["adb_pushes"].append(rest[1:3]); save(); print("1 file pushed."); sys.exit(0)
    if rest[:1] == ["shell"]:
        print(""); save(); sys.exit(0)
save(); sys.exit(0)
'''


def _write_fake_tools() -> None:
    for name, body in (("waydroid", _WAYDROID), ("adb", _ADB)):
        p = _FAKE_BIN / name
        p.write_text(body, encoding="utf-8")
        p.chmod(0o755)


def _state() -> dict:
    try:
        return json.loads(Path(os.environ["ANDROMEDA_TEST_STATE"]).read_text())
    except (OSError, ValueError):
        return {"apps": {}, "calls": [], "adb_installs": [], "adb_pushes": []}


def _set_state(data: dict) -> None:
    Path(os.environ["ANDROMEDA_TEST_STATE"]).write_text(json.dumps(data))


def _reset_state(**extra) -> None:
    data = {"apps": {}, "calls": [], "adb_installs": [], "adb_pushes": []}
    data.update(extra)
    _set_state(data)


# ------------------------------------------------------------------ pruebas

class ApkParserTests(unittest.TestCase):
    def test_minimal_apk_metadata_and_launchable(self):
        d = _TMP_ROOT / "case-basic"
        p = make_apk(d / "demo.apk", "com.ejemplo.demo", "Demo Prueba", version_name="2.4",
                     version_code=24, min_sdk=23, target_sdk=35,
                     permissions=("android.permission.INTERNET", "android.permission.CAMERA"))
        info = apk.parse_apk(p)
        self.assertEqual(info["package"], "com.ejemplo.demo")
        self.assertEqual(info["name"], "Demo Prueba")
        self.assertEqual(info["version"], "2.4")
        self.assertEqual(info["version_code"], 24)
        self.assertEqual(info["min_sdk"], 23)
        self.assertEqual(info["target_sdk"], 35)
        self.assertEqual(info["permissions"], ["android.permission.INTERNET", "android.permission.CAMERA"])
        self.assertEqual(info["launchable"], "com.ejemplo.demo.MainActivity")
        self.assertEqual(info["split"], "")
        self.assertEqual(info["size"], p.stat().st_size)

    def test_real_apk_optional(self):
        real = os.environ.get("ANDROMEDA_TEST_APK")
        if not real:
            self.skipTest("define ANDROMEDA_TEST_APK=/ruta/app.apk para probar un APK real")
        out = _TMP_ROOT / "real-icon.png"
        info = apk.parse_apk(Path(real), icon_out=out)
        self.assertTrue(info["package"])
        self.assertTrue(info["name"])
        self.assertTrue(info["version"])
        self.assertTrue(info["has_icon"])
        self.assertTrue(apk.is_image(out.read_bytes()))
        self.assertTrue(info["signature"])

    def test_zip_slip_and_symlink_bundle_rejected(self):
        d = _TMP_ROOT / "case-slip"
        d.mkdir(exist_ok=True)
        evil = d / "evil.apk"
        with zipfile.ZipFile(evil, "w") as zf:
            zf.writestr("AndroidManifest.xml", build_axml(manifest_tree("com.mal", "Mal")))
            zf.writestr("../fuera.txt", b"mal")
        outside = d / "fuera.txt"
        dest = d / "extract"
        with self.assertRaises(apk.BundleError):
            apk.safe_extract_bundle(evil, dest)
        self.assertFalse(outside.exists())
        sym = d / "sym.apk"
        with zipfile.ZipFile(sym, "w") as zf:
            info = zipfile.ZipInfo("link")
            info.external_attr = (stat.S_IFLNK | 0o777) << 16
            zf.writestr(info, "../fuera")
        with self.assertRaises(apk.BundleError):
            apk.safe_extract_bundle(sym, dest)


class BundleTests(unittest.TestCase):
    def test_prepare_xapk_splits_obb_and_abi_selection(self):
        d = _TMP_ROOT / "case-bundle"
        cache = d / "cache"
        base = make_apk(d / "src" / "base.apk", "com.ejemplo.lote", "Lote Demo", version_name="3.1",
                        version_code=31)
        split_x86 = make_apk(d / "src" / "config.x86_64.apk", "com.ejemplo.lote", "Lote Demo",
                             split="config.x86_64", version_name="3.1", version_code=31)
        split_arm = make_apk(d / "src" / "config.arm64_v8a.apk", "com.ejemplo.lote", "Lote Demo",
                             split="config.arm64_v8a", version_name="3.1", version_code=31)
        manifest = json.dumps({
            "package_name": "com.ejemplo.lote", "name": "Lote Demo", "version_name": "3.1",
            "version_code": 31,
            "expansions": [{"file_name": "Android/obb/com.ejemplo.lote/main.1.com.ejemplo.lote.obb",
                            "install_path": "Android/obb/com.ejemplo.lote/main.1.com.ejemplo.lote.obb"}],
        }).encode()
        bundle_path = make_bundle(d / "juego.xapk", {
            "manifest.json": manifest,
            "base.apk": base.read_bytes(),
            "config.x86_64.apk": split_x86.read_bytes(),
            "config.arm64_v8a.apk": split_arm.read_bytes(),
            "Android/obb/com.ejemplo.lote/main.1.com.ejemplo.lote.obb": b"OBB-DATA",
            "icon.png": b"not-used",
        })
        icon = d / "icon.png"
        bundle = apk.prepare_bundle(bundle_path, cache, icon_out=icon)
        self.assertEqual(bundle["info"]["package"], "com.ejemplo.lote")
        self.assertEqual(bundle["info"]["name"], "Lote Demo")
        self.assertEqual(bundle["info"]["version"], "3.1")
        self.assertEqual(len(bundle["splits"]), 2)
        self.assertEqual(len(bundle["obb"]), 1)
        self.assertEqual(bundle["obb"][0]["remote"],
                         "/sdcard/Android/obb/com.ejemplo.lote/main.1.com.ejemplo.lote.obb")
        self.assertEqual(Path(bundle["base"]).read_bytes(), base.read_bytes())
        # Reutiliza la extracción cacheada
        again = apk.prepare_bundle(bundle_path, cache)
        self.assertTrue(again.get("cached"))
        entries = [{"path": bundle["base"], "split": "com.ejemplo.lote"},
                   *[{"path": s["path"], "split": s["split"]} for s in bundle["splits"]]]
        chosen_x86 = apk.select_bundle_apks(entries, ["x86_64", "x86"])
        self.assertEqual(sorted(Path(x["path"]).name for x in chosen_x86),
                         ["base.apk", "config.x86_64.apk"])
        chosen_arm = apk.select_bundle_apks(entries, ["arm64-v8a"])
        self.assertEqual(sorted(Path(x["path"]).name for x in chosen_arm),
                         ["base.apk", "config.arm64_v8a.apk"])
        chosen_unknown = apk.select_bundle_apks(entries, [])
        self.assertEqual(len(chosen_unknown), 3)

    def test_apks_uses_splits_not_standalones(self):
        d = _TMP_ROOT / "case-apks"
        cache = d / "cache"
        base = make_apk(d / "src" / "base-master.apk", "com.ejemplo.apks", "APKS Demo")
        split = make_apk(d / "src" / "config.x86_64.apk", "com.ejemplo.apks", "APKS Demo", split="config.x86_64")
        standalone = make_apk(d / "src" / "standalone.apk", "com.ejemplo.apks", "APKS Demo")
        bundle = make_bundle(d / "app.apks", {
            "splits/base-master.apk": base.read_bytes(),
            "splits/config.x86_64.apk": split.read_bytes(),
            "standalones/standalone.apk": standalone.read_bytes(),
            "toc.pb": b"\x00\x01",
        })
        res = apk.prepare_bundle(bundle, cache)
        self.assertEqual(Path(res["base"]).name, "base-master.apk")
        self.assertEqual([Path(s["path"]).name for s in res["splits"]], ["config.x86_64.apk"])


class CacheAndDetailsTests(unittest.TestCase):
    def test_resolve_icons_ttl_and_failure_retry(self):
        old_cache = A.ICON_FILE
        old_search = A.search
        old_fetch = A._fetch_image_ok
        old_url = A.icon_url
        tmp = _TMP_ROOT / "icons-test.json"
        A.ICON_FILE = tmp
        calls: list[str] = []

        def fake_url(pkg):
            return f"https://icons.test/{pkg}.png"

        def fake_fetch(url, limit=2 * 1024 * 1024):
            calls.append(url)
            return "/ok." in url

        A.icon_url = fake_url
        A._fetch_image_ok = fake_fetch
        A.search = lambda q, limit=30: []
        try:
            tmp.unlink(missing_ok=True)
            res = A.resolve_icons([("ok.pkg", "Ok"), ("bad.pkg", "Bad")])
            self.assertEqual(res["ok.pkg"], "https://icons.test/ok.pkg.png")
            self.assertEqual(res["bad.pkg"], "")
            self.assertEqual(len(calls), 2)
            data = json.loads(tmp.read_text())
            self.assertTrue(data["ok.pkg"]["ok"])
            self.assertFalse(data["bad.pkg"]["ok"])
            # Dentro del TTL no se vuelve a la red ni para el bueno ni para el fallo
            res2 = A.resolve_icons([("ok.pkg", "Ok"), ("bad.pkg", "Bad")])
            self.assertEqual(len(calls), 2)
            self.assertEqual(res2["ok.pkg"], "https://icons.test/ok.pkg.png")
            # Pasado el TTL de fallo, se reintenta solo el fallido
            data["bad.pkg"]["checked"] = int(time.time()) - A.ICON_FAIL_TTL - 1
            tmp.write_text(json.dumps(data))
            calls.clear()
            A._fetch_image_ok = lambda url, limit=2 * 1024 * 1024: (calls.append(url), True)[1]
            res3 = A.resolve_icons([("bad.pkg", "Bad")])
            self.assertEqual(len(calls), 1)
            self.assertEqual(res3["bad.pkg"], "https://icons.test/bad.pkg.png")
            self.assertTrue(json.loads(tmp.read_text())["bad.pkg"]["ok"])
        finally:
            A.ICON_FILE = old_cache
            A.search = old_search
            A._fetch_image_ok = old_fetch
            A.icon_url = old_url

    def test_dumpsys_and_permission_labels(self):
        sample = """
        Packages:
          Package [com.ejemplo.app] (abc):
            versionCode=42 minSdk=24 targetSdk=34
            versionName=4.2.0
            primaryCpuAbi=arm64-v8a
            secondaryCpuAbi=null
            codePath=/data/app/~~abc/com.ejemplo.app-xyz/base.apk
            requested permissions:
              android.permission.INTERNET
              android.permission.CAMERA
        """
        info = A._dumpsys_info(sample)
        self.assertEqual(info["version"], "4.2.0")
        self.assertEqual(info["version_code"], 42)
        self.assertEqual(info["min_sdk"], 24)
        self.assertEqual(info["target_sdk"], 34)
        self.assertEqual(info["abis"], ["arm64-v8a"])
        self.assertIn("android.permission.INTERNET", info["permissions"])
        self.assertEqual(A.permission_label("android.permission.CAMERA"), "Cámara")
        self.assertEqual(A.permission_label("com.x.permission.RARO"), "Raro")


class FakeInstallFlowTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        _write_fake_tools()
        cls._old_path = os.environ["PATH"]
        os.environ["PATH"] = str(_FAKE_BIN) + os.pathsep + os.environ["PATH"]
        A.DEMO = False
        # Estado limpio
        _reset_state()
        for p in (A.META_FILE, A.ICON_FILE):
            p.unlink(missing_ok=True)
        # Asegura que las pruebas no dependan de una caché previa
        A.CACHE.mkdir(parents=True, exist_ok=True)

    @classmethod
    def tearDownClass(cls):
        os.environ["PATH"] = cls._old_path

    def setUp(self):
        _reset_state()
        self.d = _TMP_ROOT / f"flow-{self._testMethodName}"
        self.d.mkdir(parents=True, exist_ok=True)

    def test_install_single_apk_and_bundle_with_fake_adb(self):
        apk_path = make_apk(self.d / "sola.apk", "com.ejemplo.sola", "Sola", version_name="1.2",
                            version_code=12)
        pkg = A.install_apk(apk_path)
        self.assertEqual(pkg, "com.ejemplo.sola")
        state = _state()
        self.assertIn("com.ejemplo.sola", state["apps"])
        self.assertTrue(any(c[:3] == ["waydroid", "app", "install"] for c in state["calls"]))
        meta = A.cached_info("com.ejemplo.sola")
        self.assertEqual(meta["name"], "Sola")
        self.assertEqual(meta["version"], "1.2")
        apps = {a["id"]: a for a in A.apps()}
        self.assertIn("com.ejemplo.sola", apps)
        self.assertEqual(apps["com.ejemplo.sola"]["version"], "1.2")

        # Lote con splits y OBB -> usa adb install-multiple y adb push
        _reset_state(apps={}, abilist="x86_64,x86")
        base = make_apk(self.d / "lote" / "base.apk", "com.ejemplo.lote", "Lote",
                        version_name="3.0", version_code=30)
        x86 = make_apk(self.d / "lote" / "config.x86_64.apk", "com.ejemplo.lote", "Lote",
                       split="config.x86_64", version_name="3.0", version_code=30)
        arm = make_apk(self.d / "lote" / "config.arm64_v8a.apk", "com.ejemplo.lote", "Lote",
                       split="config.arm64_v8a", version_name="3.0", version_code=30)
        manifest = json.dumps({
            "package_name": "com.ejemplo.lote", "name": "Lote", "version_name": "3.0", "version_code": 30,
            "expansions": [{"file_name": "Android/obb/com.ejemplo.lote/main.1.obb",
                            "install_path": "Android/obb/com.ejemplo.lote/main.1.obb"}],
        }).encode()
        xapk = make_bundle(self.d / "lote.xapk", {
            "manifest.json": manifest,
            "base.apk": base.read_bytes(),
            "config.x86_64.apk": x86.read_bytes(),
            "config.arm64_v8a.apk": arm.read_bytes(),
            "Android/obb/com.ejemplo.lote/main.1.obb": b"OBB",
        })
        pkg2 = A.install_apk(xapk)
        self.assertEqual(pkg2, "com.ejemplo.lote")
        state = _state()
        self.assertEqual(len(state["adb_installs"]), 1)
        names = sorted(Path(p).name for p in state["adb_installs"][0]["paths"])
        self.assertEqual(names, ["base.apk", "config.x86_64.apk"])
        self.assertEqual(len(state["adb_pushes"]), 1)
        self.assertEqual(state["adb_pushes"][0][1], "/sdcard/Android/obb/com.ejemplo.lote/main.1.obb")
        self.assertIn("com.ejemplo.lote", state["apps"])
        meta2 = A.cached_info("com.ejemplo.lote")
        self.assertEqual(meta2["version"], "3.0")
        # La extracción temporal se borra tras instalar
        self.assertFalse(list(A.BUNDLE_DIR.glob("*")))
        # Detalles de app instalada desde caché
        det = A.package_details("com.ejemplo.lote")
        self.assertEqual(det["name"], "Lote")
        self.assertEqual(det["version"], "3.0")

    def test_open_aurora_search_requires_and_uses_aurora(self):
        _reset_state(apps={})
        self.assertFalse(A.open_aurora_search("gta"))
        _reset_state(apps={A.AURORA: {"name": "Aurora Store"}})
        self.assertTrue(A.open_aurora_search("gta"))
        calls = _state()["calls"]
        self.assertTrue(any(c[:2] == ["waydroid", "shell"] and any("market://search?q=gta" in str(x) for x in c)
                            for c in calls), calls)


class WebImageProviderTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        try:
            from PyQt6.QtCore import QBuffer, QByteArray, QIODevice, QSize
            from PyQt6.QtGui import QColor, QImage
        except ImportError as exc:
            raise unittest.SkipTest(f"PyQt6 no disponible: {exc}")
        from quantum_store import app as store_app
        cls.QSize = QSize
        cls.QImage = QImage
        cls.store_app = store_app
        cls.tmp = _TMP_ROOT / "webimg"
        cls.tmp.mkdir(parents=True, exist_ok=True)
        img = QImage(16, 16, QImage.Format.Format_ARGB32)
        img.fill(QColor("#ff8800"))
        ba = QByteArray()
        buf = QBuffer(ba)
        buf.open(QIODevice.OpenModeFlag.WriteOnly)
        img.save(buf, "PNG")
        buf.close()
        cls.png = bytes(ba)
        cls.hits = {"ok": 0, "html": 0, "stale": 0, "bad": 0}

        class Handler(BaseHTTPRequestHandler):
            def log_message(self, *args):
                pass

            def do_GET(self):
                path = cls_path = self.path
                if path == "/ok.png":
                    cls.hits["ok"] += 1
                    self.send_response(200)
                    self.send_header("Content-Type", "image/png")
                    self.end_headers()
                    self.wfile.write(cls.png)
                elif path == "/html":
                    cls.hits["html"] += 1
                    self.send_response(200)
                    self.send_header("Content-Type", "text/html")
                    self.end_headers()
                    self.wfile.write(b"<html>error</html>")
                elif path == "/bad.png":
                    cls.hits["bad"] += 1
                    self.send_response(200)
                    self.send_header("Content-Type", "image/png")
                    self.end_headers()
                    self.wfile.write(b"\x89PNG\r\n\x1a\nbasura")
                elif path == "/stale.png":
                    cls.hits["stale"] += 1
                    if cls.hits["stale"] == 1:
                        self.send_response(200)
                        self.send_header("Content-Type", "image/png")
                        self.end_headers()
                        self.wfile.write(cls.png)
                    else:
                        self.send_response(404)
                        self.end_headers()
                else:
                    self.send_response(404)
                    self.end_headers()

        cls.server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        cls.base_url = f"http://127.0.0.1:{cls.server.server_address[1]}"
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()

    @classmethod
    def tearDownClass(cls):
        try:
            cls.server.shutdown()
        except Exception:
            pass

    def setUp(self):
        from pathlib import Path as _P
        self.old_cache = self.store_app.CACHE
        # WebImageProvider solo acepta https publico desde la ronda 27; estas
        # pruebas usan un servidor local http://127.0.0.1 para comprobar la cache.
        # Se permite unicamente la URL base del servidor de prueba y se mantiene
        # la validacion real para cualquier otra URL.
        self.old_safe = self.store_app._safe_image_url
        base, orig = self.base_url, self.old_safe
        self.store_app._safe_image_url = (
            lambda url, resolve=True: url.startswith(base + "/") or orig(url, resolve=resolve)
        )
        self.cache = self.tmp / f"cache-{self._testMethodName}"
        self.cache.mkdir(parents=True, exist_ok=True)
        self.store_app.CACHE = self.cache
        self.provider = self.store_app.WebImageProvider()
        self.size = self.QSize(32, 32)

    def tearDown(self):
        self.store_app._safe_image_url = self.old_safe
        self.store_app.CACHE = self.old_cache

    def img_path(self, url: str):
        import hashlib
        return self.cache / "images" / hashlib.sha1(url.encode()).hexdigest()

    def request(self, url: str):
        encoded = urllib.parse.quote(url, safe="")
        return self.provider.requestImage(encoded, self.size)

    def test_html_and_corrupt_not_cached(self):
        for path in ("/html", "/bad.png"):
            url = self.base_url + path
            img, size = self.request(url)
            self.assertTrue(img.isNull())
            self.assertFalse(self.img_path(url).exists(), f"{path} envenenó la caché")
        img, _ = self.request(self.base_url + "/ok.png")
        self.assertFalse(img.isNull())
        self.assertEqual((img.width(), img.height()), (32, 32))
        self.assertTrue(self.img_path(self.base_url + "/ok.png").is_file())
        # Un archivo corrupto existente se descarta y se vuelve a pedir
        bad_url = self.base_url + "/ok.png?corrupta"
        key = self.img_path(bad_url)
        key.parent.mkdir(parents=True, exist_ok=True)
        key.write_text("<html>no es imagen</html>")
        # El servidor no conoce ?corrupta -> 404; no debe devolver la basura
        img, _ = self.request(bad_url)
        self.assertTrue(img.isNull())
        self.assertFalse(key.exists())

    def test_stale_valid_fallback_when_network_fails(self):
        url = self.base_url + "/stale.png"
        img, _ = self.request(url)
        self.assertFalse(img.isNull())
        path = self.img_path(url)
        old = time.time() - self.store_app.WebImageProvider.TTL - 60
        os.utime(path, (old, old))
        # Segunda petición: caducó, el servidor da 404, se sirve la copia buena
        img2, _ = self.request(url)
        self.assertFalse(img2.isNull())
        self.assertTrue(path.is_file())


if __name__ == "__main__":
    unittest.main(verbosity=2)
