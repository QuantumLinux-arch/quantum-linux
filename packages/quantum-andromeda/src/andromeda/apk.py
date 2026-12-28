"""Inspección y preparación de paquetes Android para Andrómeda.

- Lee APK individuales (AndroidManifest.xml binario y resources.arsc) sin depender
  de aapt: nombre, paquete, versión, SDK, permisos, ABIs, firma e icono.
- Prepara lotes .xapk/.apkm/.apks/.zip con extracción segura (sin zip-slip,
  symlinks ni tamaños abusivos), detecta el APK base, los splits y los OBB.
- No habla con Waydroid ni con adb: eso vive en android.py.
"""
from __future__ import annotations

import hashlib
import json
import posixpath
import re
import shutil
import stat
import struct
import xml.etree.ElementTree as ET
import zipfile
from dataclasses import dataclass
from pathlib import Path

SUPPORTED_EXTENSIONS = (".apk", ".xapk", ".apkm", ".apks", ".zip")
MAX_BUNDLE_UNPACK = 8 * 1024 ** 3        # 8 GiB
MAX_BUNDLE_FILES = 20000
MAX_ICON_BYTES = 8 * 1024 * 1024
MAX_MANIFEST_BYTES = 16 * 1024 * 1024
MAX_RESOURCES_BYTES = 256 * 1024 * 1024
MAX_APK_ENTRIES = 200000
PACKAGE_RE = re.compile(r"^[A-Za-z][A-Za-z0-9_]*(\.[A-Za-z][A-Za-z0-9_]*)*$")
IMAGE_MAGIC = (b"\x89PNG\r\n\x1a\n", b"RIFF", b"\xff\xd8\xff", b"GIF87a", b"GIF89a")
ABI_RE = re.compile(r"(arm64[_-]v8a|armeabi[_-]v7a|x86_64|x86)")
ABI_ALIASES = {
    "arm64_v8a": "arm64-v8a", "arm64-v8a": "arm64-v8a",
    "armeabi_v7a": "armeabi-v7a", "armeabi-v7a": "armeabi-v7a",
    "x86_64": "x86_64", "x86": "x86",
}


class ApkError(ValueError):
    """APK o lote ilegible o no soportado."""


class BundleError(ValueError):
    """Lote .xapk/.apkm/.apks inválido."""


def is_valid_package(name: object) -> bool:
    """Nombre de paquete Android sintácticamente válido (sin espacios ni metacaracteres)."""
    return isinstance(name, str) and len(name) <= 255 and bool(PACKAGE_RE.match(name))


def _read_entry(zf: zipfile.ZipFile, name: str, limit: int) -> bytes | None:
    """Lee una entrada ZIP con tope real de bytes (ni el tamaño declarado manda)."""
    try:
        info = zf.getinfo(name)
    except KeyError:
        return None
    if info.file_size > limit:
        return None
    try:
        with zf.open(name) as fh:
            data = fh.read(limit + 1)
    except (OSError, zipfile.BadZipFile, RuntimeError, ValueError):
        return None
    return data if len(data) <= limit else None


# ------------------------------------------------------------------ binario Android

def _u16(data: bytes, off: int) -> int:
    if off < 0 or off + 2 > len(data):
        raise ApkError("fin de datos inesperado")
    return struct.unpack_from("<H", data, off)[0]


def _u32(data: bytes, off: int) -> int:
    if off < 0 or off + 4 > len(data):
        raise ApkError("fin de datos inesperado")
    return struct.unpack_from("<I", data, off)[0]


def _parse_string_pool(data: bytes, start: int) -> list[str]:
    """ResStringPool (UTF-8/UTF-16): devuelve las cadenas del bloque."""
    ctype, header_size, chunk_size = _u16(data, start), _u16(data, start + 2), _u32(data, start + 4)
    if ctype != 0x0001:
        raise ApkError("bloque de cadenas inválido")
    end = min(len(data), start + chunk_size)
    count = _u32(data, start + 8)
    flags = _u32(data, start + 16)
    strings_start = _u32(data, start + 20)
    if count > 2_000_000:
        raise ApkError("demasiadas cadenas en el APK")
    offsets_pos = start + header_size
    if offsets_pos + count * 4 > end:
        raise ApkError("tabla de cadenas truncada")
    base = start + strings_start
    utf8 = bool(flags & 0x100)
    out: list[str] = []
    for i in range(count):
        off = _u32(data, offsets_pos + i * 4)
        pos = base + off
        if pos >= end:
            out.append("")
            continue
        if utf8:
            # longitud UTF-16 (1 o 2 bytes) y luego longitud en bytes UTF-8 (1 o 2 bytes)
            b = data[pos]
            pos += 1 + (1 if b & 0x80 else 0)
            if pos >= end:
                out.append("")
                continue
            b = data[pos]
            pos += 1
            if b & 0x80:
                if pos >= end:
                    out.append("")
                    continue
                blen = ((b & 0x7F) << 8) | data[pos]
                pos += 1
            else:
                blen = b
            raw = data[pos:min(end, pos + blen)]
            out.append(raw.decode("utf-8", "replace"))
        else:
            if pos + 2 > end:
                out.append("")
                continue
            n = _u16(data, pos)
            pos += 2
            if n & 0x8000:
                n = ((n & 0x7FFF) << 16) | _u16(data, pos)
                pos += 2
            raw = data[pos:min(end, pos + n * 2)]
            out.append(raw.decode("utf-16le", "replace"))
    return out


@dataclass(frozen=True)
class ResourceRef:
    id: int


def _parse_axml_start(data: bytes, pos: int, strings: list[str]) -> dict:
    ns_idx, name_idx = _u32(data, pos + 16), _u32(data, pos + 20)
    attr_start, attr_size, attr_count = (_u16(data, pos + 24), _u16(data, pos + 26),
                                         _u16(data, pos + 28))
    name = strings[name_idx] if 0 <= name_idx < len(strings) else ""
    el = {"tag": name, "attrs": {}, "types": {}, "children": []}
    if attr_size < 20 or attr_count > 5000:
        return el
    base = pos + 16 + attr_start
    for i in range(attr_count):
        a = base + i * attr_size
        if a + 20 > len(data):
            break
        aname_idx = _u32(data, a + 4)
        raw_idx = _u32(data, a + 8)
        dtype = data[a + 15]
        value = _u32(data, a + 16)
        aname = strings[aname_idx] if 0 <= aname_idx < len(strings) else ""
        if not aname:
            continue
        if raw_idx != 0xFFFFFFFF and raw_idx < len(strings):
            resolved: object = strings[raw_idx]
        elif dtype == 0x03:
            resolved = strings[value] if value < len(strings) else ""
        elif dtype == 0x01 or dtype == 0x07:
            resolved = ResourceRef(value)
        elif dtype == 0x02:
            resolved = None
        elif dtype == 0x12:
            resolved = bool(value)
        elif dtype == 0x04:
            resolved = struct.unpack("<f", struct.pack("<I", value))[0]
        else:
            resolved = value
        el["attrs"][aname] = resolved
        el["types"][aname] = dtype
    return el


def parse_axml(data: bytes) -> dict:
    """Parsea XML binario de Android (AndroidManifest.xml, adaptive-icon, etc.)."""
    if len(data) < 8:
        raise ApkError("XML binario vacío")
    ctype, header_size, total = _u16(data, 0), _u16(data, 2), _u32(data, 4)
    if ctype != 0x0003:
        raise ApkError("no es XML binario de Android")
    strings: list[str] = []
    doc = {"tag": "#document", "attrs": {}, "types": {}, "children": []}
    stack = [doc]
    elements = 0
    pos = header_size
    end = min(len(data), total if total >= 8 else len(data))
    while pos + 8 <= end:
        typ, _hsize, size = _u16(data, pos), _u16(data, pos + 2), _u32(data, pos + 4)
        if size < 8 or pos + size > end:
            break
        try:
            if typ == 0x0001:
                strings = _parse_string_pool(data, pos)
            elif typ == 0x0102:
                elements += 1
                if elements > 50000:
                    break
                el = _parse_axml_start(data, pos, strings)
                stack[-1]["children"].append(el)
                stack.append(el)
            elif typ == 0x0103 and len(stack) > 1:
                stack.pop()
        except (ApkError, struct.error, IndexError, ValueError):
            pass
        pos += size
    return doc["children"][0] if doc["children"] else doc


# ------------------------------------------------------------------ resources.arsc

@dataclass
class _ResEntry:
    dtype: int
    data: int
    density: int
    key: str
    default_config: bool


class ResourceTable:
    """Tabla de recursos mínima: resuelve cadenas, referencias e iconos raster."""

    def __init__(self, data: bytes):
        self.data = data
        self.global_strings: list[str] = []
        self.values: dict[int, list[_ResEntry]] = {}
        self._entry_budget = 2_000_000
        try:
            self._parse()
        except (ApkError, struct.error, IndexError, ValueError):
            # Una tabla rara no debe impedir abrir la app: quedan los valores ya leídos.
            pass

    def _parse(self) -> None:
        data = self.data
        header_size = _u16(data, 2)
        pos = header_size if header_size >= 8 else 12
        end = len(data)
        while pos + 8 <= end:
            typ, _hsize, size = _u16(data, pos), _u16(data, pos + 2), _u32(data, pos + 4)
            if size < 8 or pos + size > end:
                break
            if typ == 0x0001:
                self.global_strings = _parse_string_pool(data, pos)
            elif typ == 0x0200:
                self._parse_package(pos, _u16(data, pos + 2), size)
            pos += size

    def _parse_package(self, start: int, header_size: int, size: int) -> None:
        data = self.data
        pkg_id = _u32(data, start + 8)
        type_off = _u32(data, start + 268)
        key_off = _u32(data, start + 276)
        type_id_offset = _u32(data, start + 284) if header_size >= 288 else 0
        try:
            key_strings = _parse_string_pool(data, start + key_off)
        except (ApkError, struct.error, IndexError, ValueError):
            key_strings = []
        pos = start + header_size
        end = min(len(data), start + size)
        while pos + 8 <= end:
            typ, th, ts = _u16(data, pos), _u16(data, pos + 2), _u32(data, pos + 4)
            if ts < 8 or pos + ts > end:
                break
            if typ == 0x0201:
                self._parse_type(pos, th, ts, pkg_id, key_strings, type_id_offset)
            pos += ts

    def _parse_type(self, start: int, header_size: int, size: int, pkg_id: int,
                    key_strings: list[str], type_id_offset: int) -> None:
        data = self.data
        type_id = data[start + 8]
        flags = data[start + 9]
        entry_count = _u32(data, start + 12)
        if entry_count > 500000 or self._entry_budget <= 0:
            return
        entries_start = _u32(data, start + 16)
        cfg_size = _u32(data, start + 20)
        cfg = data[start + 20:start + 20 + max(0, min(cfg_size, header_size - 20))]
        density = _u16(cfg, 14) if len(cfg) >= 16 else 0
        default_config = (density == 0 and
                          (len(cfg) < 12 or (cfg[8:10] == b"\0\0" and cfg[10:12] == b"\0\0")))
        offsets_pos = start + header_size
        entries_base = start + entries_start
        if start + size > len(data):
            return
        items: list[tuple[int, int]] = []
        if flags & 0x01:      # sparse
            if offsets_pos + entry_count * 4 > start + size:
                return
            for i in range(entry_count):
                idx = _u16(data, offsets_pos + i * 4)
                off = _u16(data, offsets_pos + i * 4 + 2) * 4
                items.append((idx, off))
        elif flags & 0x02:    # offset16
            if offsets_pos + entry_count * 2 > start + size:
                return
            for idx in range(entry_count):
                off = _u16(data, offsets_pos + idx * 2)
                if off != 0xFFFF:
                    items.append((idx, off * 4))
        else:
            if offsets_pos + entry_count * 4 > start + size:
                return
            for idx in range(entry_count):
                off = _u32(data, offsets_pos + idx * 4)
                if off != 0xFFFFFFFF:
                    items.append((idx, off))
        for idx, off in items:
            if idx > 0xFFFF or self._entry_budget <= 0:
                continue
            ep = entries_base + off
            if ep + 16 > start + size or ep + 16 > len(data):
                continue
            e_flags = _u16(data, ep + 2)
            key_idx = _u32(data, ep + 4)
            key = key_strings[key_idx] if 0 <= key_idx < len(key_strings) else ""
            if e_flags & 0x0001:      # entrada complex (mapa/estilo): no es un valor simple
                continue
            dtype = data[ep + 11]
            value = _u32(data, ep + 12)
            res_id = ((pkg_id & 0xFF) << 24) | (((type_id + type_id_offset) & 0xFF) << 16) | idx
            self._entry_budget -= 1
            self.values.setdefault(res_id, []).append(
                _ResEntry(dtype, value, density, key, default_config))

    def string(self, ref_id: int, depth: int = 0, _seen: set[int] | None = None) -> str:
        if depth > 6:
            return ""
        # Visitados compartidos en toda la búsqueda: sin esto, N referencias en
        # abanico por nivel explotan exponencialmente (DoS con un .arsc hostil).
        seen = _seen if _seen is not None else set()
        if ref_id in seen:
            return ""
        seen.add(ref_id)
        entries = self.values.get(ref_id, [])
        ordered = sorted(enumerate(entries), key=lambda it: (0 if it[1].default_config else 1, it[0]))
        for _i, e in ordered:
            if e.dtype == 0x03:
                if 0 <= e.data < len(self.global_strings):
                    return self.global_strings[e.data]
            elif e.dtype == 0x01:
                got = self.string(e.data, depth + 1, seen)
                if got:
                    return got
        return ""


# ------------------------------------------------------------------ iconos

def _image_kind(data: bytes) -> str:
    if data.startswith(b"\x89PNG\r\n\x1a\n"):
        return "png"
    if data.startswith(b"RIFF") and data[8:12] == b"WEBP":
        return "webp"
    if data.startswith(b"\xff\xd8\xff"):
        return "jpg"
    if data.startswith((b"GIF87a", b"GIF89a")):
        return "gif"
    return ""


def is_image(data: bytes) -> bool:
    return bool(_image_kind(data))


def _density_score(density: int) -> int:
    return 0 if density in (0, 0xFFFF) else density


def _adaptive_icon_ref(zf: zipfile.ZipFile, xml_name: str) -> list[int]:
    """Saca referencias drawable de un <adaptive-icon> (foreground/background)."""
    data = _read_entry(zf, xml_name, 1024 * 1024)
    if data is None:
        return []
    try:
        root = parse_axml(data)
    except (OSError, ApkError, zipfile.BadZipFile):
        return []
    refs: list[int] = []
    for tag in ("foreground", "background", "monochrome"):
        for el in _iter_elements(root):
            if el["tag"] != tag:
                continue
            val = el["attrs"].get("drawable") or el["attrs"].get("src")
            if isinstance(val, ResourceRef):
                refs.append(val.id)
    return refs


def _iter_elements(el: dict):
    """Recorrido iterativo (un AXML hostil puede anidar miles de niveles)."""
    stack = [el]
    while stack:
        cur = stack.pop()
        yield cur
        stack.extend(reversed(cur.get("children", [])))


def _raster_icon(zf: zipfile.ZipFile, names: set[str], table: ResourceTable,
                 ref_id: int, depth: int = 0, seen: set[int] | None = None) -> tuple[str, bytes] | None:
    if depth > 6 or ref_id in (seen or set()):
        return None
    # `seen` se comparte (sin copiar) entre hermanos: corta el abanico exponencial.
    if seen is None:
        seen = set()
    seen.add(ref_id)
    entries = table.values.get(ref_id, [])
    raster: list[tuple[int, str]] = []
    xmls: list[str] = []
    for e in entries:
        if e.dtype == 0x03 and 0 <= e.data < len(table.global_strings):
            path = table.global_strings[e.data]
            if path not in names:
                continue
            if path.lower().endswith((".png", ".webp", ".jpg", ".jpeg")):
                raster.append((_density_score(e.density), path))
            elif path.lower().endswith(".xml"):
                xmls.append(path)
        elif e.dtype == 0x01:
            got = _raster_icon(zf, names, table, e.data, depth + 1, seen)
            if got:
                raster.append((_density_score(e.density) + 1, got[0]))
                # guardamos los bytes para no releer; se resuelve abajo por prioridad
    if raster:
        raster.sort(key=lambda it: -it[0])
        for _score, path in raster:
            data = _read_entry(zf, path, MAX_ICON_BYTES)
            if data and _image_kind(data):
                return path, data
    for xml_name in xmls:
        for child_ref in _adaptive_icon_ref(zf, xml_name):
            got = _raster_icon(zf, names, table, child_ref, depth + 1, seen)
            if got:
                return got
    return None


def _fallback_icon(zf: zipfile.ZipFile, names: list[str]) -> bytes:
    pattern = re.compile(
        r"(?i)(^|/)(ic_launcher|ic_launcher_round|icon|app_icon|ic_app)([_.-][^/]*)?\.(png|webp|jpg|jpeg)$")
    density_re = re.compile(r"(?i)(xxxhdpi|xxhdpi|xhdpi|hdpi|mdpi|ldpi)")
    density_rank = {"xxxhdpi": 5, "xxhdpi": 4, "xhdpi": 3, "hdpi": 2, "mdpi": 1, "ldpi": 0}
    cands = []
    for name in names:
        if name.startswith("META-INF/") or not pattern.search(name):
            continue
        m = density_re.search(name)
        cands.append((density_rank.get(m.group(1).lower(), 0) if m else 0, name))
    cands.sort(key=lambda it: (-it[0], len(it[1])))
    for _rank, name in cands[:8]:
        data = _read_entry(zf, name, MAX_ICON_BYTES)
        if data and _image_kind(data):
            return data
    return b""


# ------------------------------------------------------------------ firma

def _signature_schemes(path: Path, names: set[str]) -> list[str]:
    schemes: list[str] = []
    if (any(re.match(r"(?i)^META-INF/[^/]+\.(RSA|DSA|EC)$", n) for n in names)
            and any(re.match(r"(?i)^META-INF/[^/]+\.SF$", n) for n in names)):
        schemes.append("v1")
    # Bloque de firma APK v2/v3: EOCD -> offset del directorio central -> magia previa.
    try:
        size = path.stat().st_size
        with open(path, "rb") as fh:
            tail_len = min(size, 65557)
            fh.seek(size - tail_len)
            tail = fh.read(tail_len)
            eocd = tail.rfind(b"PK\x05\x06")
            if eocd < 0 or eocd + 22 > len(tail):
                return schemes
            cd_off = struct.unpack_from("<I", tail, eocd + 16)[0]
            if cd_off < 32 or cd_off > size:
                return schemes
            fh.seek(cd_off - 24)
            footer = fh.read(24)
            if len(footer) != 24 or footer[8:] != b"APK Sig Block 42":
                return schemes
            footer_size = struct.unpack_from("<Q", footer, 0)[0]
            block_start = cd_off - footer_size - 8
            if not (0 <= block_start < cd_off - 24):
                return schemes
            fh.seek(block_start + 8)
            pairs = fh.read(cd_off - 24 - (block_start + 8))
            pos = 0
            ids: set[int] = set()
            while pos + 12 <= len(pairs):
                pair_len = struct.unpack_from("<Q", pairs, pos)[0]
                if pair_len < 4 or pos + 8 + pair_len > len(pairs):
                    break
                ids.add(struct.unpack_from("<I", pairs, pos + 8)[0])
                pos += 8 + pair_len
            if 0x7109871A in ids:
                schemes.append("v2")
            if 0xF05368C0 in ids:
                schemes.append("v3")
    except (OSError, struct.error, ValueError):
        pass
    return schemes


def _zip_names_meta(path: Path) -> set[str]:
    try:
        with zipfile.ZipFile(path) as zf:
            return set(zf.namelist())
    except (OSError, zipfile.BadZipFile):
        return set()


# ------------------------------------------------------------------ API APK

def _attr_text(value: object, table: ResourceTable | None, depth: int = 0) -> str:
    if isinstance(value, ResourceRef):
        if table is None or depth > 6:
            return ""
        return table.string(value.id, depth)
    if value is None:
        return ""
    text = str(value)
    return "" if text.startswith("@") else text


def _attr_int(value: object, table: ResourceTable | None) -> int:
    if isinstance(value, bool):
        return int(value)
    if isinstance(value, int):
        return value
    if isinstance(value, str) and value.isdigit():
        return int(value)
    if isinstance(value, ResourceRef) and table is not None:
        for attempt in (value.id,):
            for e in table.values.get(attempt, []):
                if e.dtype in (0x10, 0x11, 0x1F):
                    return e.data
    return 0


def _permissions_from_dumpsys(text: str) -> list[str]:
    perms = re.findall(
        r"(android\.permission\.[A-Z0-9_]+|[a-z][\w]*(?:\.[\w]+)+\.permission\.[A-Z0-9_]+)", text)
    return sorted(set(perms))


def parse_apk(path: Path, icon_out: Path | None = None) -> dict:
    """Lee un .apk y devuelve sus metadatos; opcionalmente guarda su icono."""
    path = Path(path)
    info: dict = {
        "package": "", "name": "", "version": "", "version_name": "", "version_code": 0,
        "min_sdk": 0, "target_sdk": 0, "abis": [], "permissions": [], "signature": [],
        "size": 0, "split": "", "launchable": "", "icon": "", "kind": "apk",
        "source": str(path.resolve()), "format": "apk",
    }
    try:
        st = path.stat()
    except OSError as exc:
        raise ApkError(f"no se puede leer {path.name}: {exc}") from exc
    info["size"] = st.st_size
    try:
        with zipfile.ZipFile(path) as zf:
            names = zf.namelist()
            if len(names) > MAX_APK_ENTRIES:
                raise ApkError("el APK tiene demasiadas entradas")
            nameset = set(names)
            manifest = _read_entry(zf, "AndroidManifest.xml", MAX_MANIFEST_BYTES) if "AndroidManifest.xml" in nameset else None
            if manifest is None:
                raise ApkError("el APK no tiene AndroidManifest.xml (o es demasiado grande)")
            root = parse_axml(manifest)
            if root.get("tag") != "manifest":
                raise ApkError("AndroidManifest.xml inválido")
            table: ResourceTable | None = None
            if "resources.arsc" in nameset:
                res_data = _read_entry(zf, "resources.arsc", MAX_RESOURCES_BYTES)
                if res_data is not None:
                    table = ResourceTable(res_data)
            mattrs = root["attrs"]
            info["package"] = str(mattrs.get("package") or "")
            if info["package"] and not is_valid_package(info["package"]):
                raise ApkError("nombre de paquete inválido en el manifiesto")
            info["version_code"] = _attr_int(mattrs.get("versionCode"), table)
            info["version_name"] = _attr_text(mattrs.get("versionName"), table)
            info["version"] = info["version_name"] or (str(info["version_code"]) if info["version_code"] else "")
            info["split"] = _attr_text(mattrs.get("split"), table)
            app_el = next((c for c in root["children"] if c.get("tag") == "application"), None)
            for child in root["children"]:
                tag = child.get("tag")
                if tag == "uses-sdk":
                    info["min_sdk"] = _attr_int(child["attrs"].get("minSdkVersion"), table)
                    info["target_sdk"] = _attr_int(child["attrs"].get("targetSdkVersion"), table)
                elif tag in ("uses-permission", "uses-permission-sdk-23"):
                    perm = _attr_text(child["attrs"].get("name"), table)
                    if perm and perm not in info["permissions"]:
                        info["permissions"].append(perm)
            if app_el is not None and not info["launchable"]:
                for child in app_el["children"]:
                    if child.get("tag") not in ("activity", "activity-alias"):
                        continue
                    # activity principal (MAIN + LAUNCHER)
                    main = launcher = False
                    for flt in child["children"]:
                        if flt.get("tag") != "intent-filter":
                            continue
                        for x in flt["children"]:
                            nm = _attr_text(x["attrs"].get("name"), table)
                            if x.get("tag") == "action" and nm == "android.intent.action.MAIN":
                                main = True
                            elif x.get("tag") == "category" and nm == "android.intent.category.LAUNCHER":
                                launcher = True
                    if main and launcher:
                        info["launchable"] = _attr_text(child["attrs"].get("name"), table)
                        break
            label = ""
            if app_el is not None:
                label = _attr_text(app_el["attrs"].get("label"), table).strip()
            if not label:
                label = info["split"] or info["package"].rsplit(".", 1)[-1] or path.stem
            label = re.sub(r"[\x00-\x1f\x7f]+", " ", label)
            info["name"] = re.sub(r"\s+", " ", label).strip()[:100] or "Programa de Android"

            # ABIs nativas presentes en lib/<abi>/
            abis = sorted({m.group(1) for n in names
                           if (m := re.match(r"^lib/([^/]+)/[^/]+\.so$", n))})
            info["abis"] = abis

            # Icono: recurso android:icon (o roundIcon) y, si no, búsqueda por nombre.
            icon_data = b""
            if app_el is not None and table is not None:
                for attr in ("icon", "roundIcon"):
                    val = app_el["attrs"].get(attr)
                    if isinstance(val, ResourceRef):
                        got = _raster_icon(zf, nameset, table, val.id)
                        if got:
                            icon_data = got[1]
                            break
            if not icon_data:
                icon_data = _fallback_icon(zf, names)
            info["has_icon"] = bool(icon_data)
            if icon_out is not None and icon_data:
                icon_out = Path(icon_out)
                icon_out.parent.mkdir(parents=True, exist_ok=True)
                tmp = icon_out.with_suffix(icon_out.suffix + ".part")
                tmp.write_bytes(icon_data)
                tmp.replace(icon_out)
                info["icon"] = str(icon_out)
    except zipfile.BadZipFile as exc:
        raise ApkError("el archivo no es un APK/ZIP válido") from exc
    info["signature"] = _signature_schemes(path, _zip_names_meta(path))
    return info


# ------------------------------------------------------------------ lotes (.xapk/.apkm/.apks/.zip)

def file_sha256(path: Path, limit: int = 0) -> str:
    h = hashlib.sha256()
    remaining = limit or 0
    with open(path, "rb") as fh:
        while True:
            chunk = fh.read(1 << 20)
            if not chunk:
                break
            if remaining:
                chunk = chunk[:remaining]
                remaining -= len(chunk)
            h.update(chunk)
            if remaining == 0 and limit:
                break
    return h.hexdigest()


def _safe_member_path(raw: str) -> list[str]:
    raw = raw.replace("\\", "/")
    if raw.startswith("/") or re.match(r"^[A-Za-z]:", raw):
        raise BundleError("ruta absoluta dentro del lote")
    parts = [part for part in raw.split("/") if part not in ("", ".")]
    if not parts or any(part == ".." for part in parts):
        raise BundleError("ruta fuera del lote")
    return parts


def safe_extract_bundle(archive: Path, dest: Path) -> None:
    """Extrae un lote ZIP sin permitir zip-slip, symlinks ni descompresión abusiva."""
    dest = Path(dest)
    dest.mkdir(parents=True, exist_ok=True)
    root = dest.resolve()
    total = 0
    count = 0
    try:
        zf = zipfile.ZipFile(archive)
    except (OSError, zipfile.BadZipFile) as exc:
        raise BundleError("el archivo no es un ZIP/XAPK/APKS válido") from exc
    with zf:
        actual_total = 0
        for info in zf.infolist():
            if info.is_dir():
                continue
            parts = _safe_member_path(info.filename)
            if stat.S_ISLNK(info.external_attr >> 16):
                raise BundleError("enlace simbólico dentro del lote")
            count += 1
            total += info.file_size
            if count > MAX_BUNDLE_FILES or total > MAX_BUNDLE_UNPACK:
                raise BundleError("el lote es demasiado grande")
            target = (dest / Path(*parts)).resolve()
            try:
                target.relative_to(root)
            except ValueError as exc:
                raise BundleError("ruta fuera del lote") from exc
            target.parent.mkdir(parents=True, exist_ok=True)
            try:
                with zf.open(info) as src, open(target, "wb") as out:
                    while chunk := src.read(1 << 20):
                        # Tope sobre bytes reales escritos, no solo el declarado.
                        if actual_total + len(chunk) > MAX_BUNDLE_UNPACK:
                            raise BundleError("el lote es demasiado grande")
                        actual_total += len(chunk)
                        out.write(chunk)
            except BundleError:
                try:
                    target.unlink()
                except OSError:
                    pass
                raise
            except (OSError, zipfile.BadZipFile, RuntimeError, ValueError) as exc:
                try:
                    target.unlink()
                except OSError:
                    pass
                raise BundleError("el lote no es un ZIP/XAPK/APKS válido") from exc


def _load_json(path: Path) -> dict:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        return data if isinstance(data, dict) else {}
    except (OSError, ValueError):
        return {}


def _bundle_cache_dir(path: Path, cache_root: Path) -> Path:
    digest = file_sha256(path)
    return Path(cache_root) / "bundles" / digest[:20]


def _find_manifest_jsons(root: Path) -> list[dict]:
    out = []
    for name in ("manifest.json", "info.json", "meta.sai_v2.json"):
        for p in sorted(root.glob(name)):
            out.append(_load_json(p))
    return out


def _split_abi_from_name(name: str) -> str:
    m = ABI_RE.search(name)
    return ABI_ALIASES.get(m.group(1).lower(), "") if m else ""


def select_bundle_apks(apks: list[dict], device_abis: list[str]) -> list[dict]:
    """Elige APK base + splits no-ABI + splits ABI compatibles con el dispositivo.

    apks: [{"path": Path, "split": str, "package": str, ...}]. Si no se conocen
    las ABIs del dispositivo, se incluyen todos los splits.
    """
    if not apks:
        return []
    base = next((a for a in apks if not a.get("split")), None) or apks[0]
    splits = [a for a in apks if a is not base]
    want = {ABI_ALIASES.get(x.strip().lower(), x.strip().lower()) for x in device_abis if x.strip()}
    chosen: list[dict] = []
    abi_splits: list[tuple[dict, str]] = []
    for a in splits:
        abi = _split_abi_from_name(a.get("split") or Path(a["path"]).name)
        if abi:
            abi_splits.append((a, abi))
        else:
            chosen.append(a)
    selected_abi: list[dict] = []
    if abi_splits:
        if want:
            selected_abi = [a for a, abi in abi_splits if abi in want]
            if not selected_abi:
                selected_abi = [a for a, _abi in abi_splits]
        else:
            selected_abi = [a for a, _abi in abi_splits]
    return [base, *chosen, *selected_abi]


def _safe_obb_remote(preferred: str, package: str, filename: str) -> str:
    """Ruta OBB siempre dentro de /sdcard/Android/obb/<paquete>/ (normalizada)."""
    if preferred:
        norm = posixpath.normpath("/sdcard/" + preferred.lstrip("/"))
        if norm.startswith(f"/sdcard/Android/obb/{package}/") and norm.endswith(".obb"):
            return norm
    return f"/sdcard/Android/obb/{package}/{Path(filename).name}"


def prepare_bundle(path: Path, cache_root: Path, icon_out: Path | None = None,
                   force: bool = False) -> dict:
    """Extrae (o reutiliza) un lote y devuelve base, splits, OBB y metadatos."""
    path = Path(path)
    dest = _bundle_cache_dir(path, cache_root)
    ready_path = dest / ".ready.json"
    if not force and ready_path.is_file():
        cached = _load_json(ready_path)
        base = Path(cached.get("base", ""))
        dest_resolved = dest.resolve()

        def _inside(p: object) -> bool:
            try:
                return Path(str(p)).resolve().is_relative_to(dest_resolved)
            except (OSError, RuntimeError, ValueError):
                return False

        if base.is_file() and _inside(base) and cached.get("info", {}).get("package"):
            res = dict(cached)
            res["base"] = str(base)
            res["splits"] = [{"path": s["path"], "split": s.get("split", ""),
                              "package": s.get("package", ""), "size": s.get("size", 0)}
                             for s in res.get("splits", [])
                             if isinstance(s, dict) and Path(s.get("path", "")).is_file() and _inside(s.get("path", ""))]
            res["obb"] = [o for o in res.get("obb", [])
                          if isinstance(o, dict) and Path(o.get("local", "")).is_file() and _inside(o.get("local", ""))]
            res["cached"] = True
            if icon_out is not None and res["info"].get("has_icon") and not Path(res["info"].get("icon") or "").is_file():
                # El icono se guarda en la caché del lote; se vuelve a extraer si hace falta.
                try:
                    info2 = parse_apk(base, icon_out=icon_out)
                    res["info"]["icon"] = info2.get("icon", "")
                    res["info"]["has_icon"] = info2.get("has_icon", False)
                except ApkError:
                    pass
            elif icon_out is not None and res["info"].get("icon"):
                src_icon = Path(res["info"]["icon"])
                if src_icon.is_file() and _inside(src_icon) and src_icon.resolve() != Path(icon_out).resolve():
                    Path(icon_out).parent.mkdir(parents=True, exist_ok=True)
                    shutil.copy2(src_icon, icon_out)
                    res["info"]["icon"] = str(icon_out)
            return res
    if dest.exists():
        shutil.rmtree(dest, ignore_errors=True)
    dest.mkdir(parents=True, exist_ok=True)
    try:
        safe_extract_bundle(path, dest)
    except BundleError:
        shutil.rmtree(dest, ignore_errors=True)
        raise
    json_docs = _find_manifest_jsons(dest)
    meta = next((d for d in json_docs if d.get("package_name") or d.get("package")), {})

    # En .apks de bundletool hay standalone/ y splits/: se usan solo los splits.
    all_apks = sorted(dest.rglob("*.apk"))
    split_dir_apks = [p for p in all_apks if "splits" in p.relative_to(dest).parts]
    if split_dir_apks:
        all_apks = split_dir_apks

    parsed: list[dict] = []
    for apk_path in all_apks:
        try:
            info = parse_apk(apk_path)
        except ApkError:
            continue
        parsed.append({"path": str(apk_path), "split": info.get("split", ""),
                       "package": info.get("package", ""), "info": info, "size": apk_path.stat().st_size})
    if not parsed:
        shutil.rmtree(dest, ignore_errors=True)
        raise BundleError("el lote no contiene ningún APK válido")

    base_entry = next((a for a in parsed if not a.get("split")), None)
    if base_entry is None:
        # Algunos APKM no ponen split en el manifiesto del base: probar nombres.
        base_entry = next((a for a in parsed if Path(a["path"]).name.lower().startswith("base")), parsed[0])
    # El paquete válido manda el del APK base; el del JSON del lote solo vale si es válido.
    meta_pkg = str(meta.get("package_name") or meta.get("package") or "")
    package = base_entry.get("package") or ""
    if not is_valid_package(package) and is_valid_package(meta_pkg):
        package = meta_pkg
    if not package or not is_valid_package(package):
        shutil.rmtree(dest, ignore_errors=True)
        raise BundleError("no se pudo leer el paquete del APK base")
    if not base_entry.get("package"):
        base_entry["package"] = package

    icon_target = dest / "icon.png"
    base_info = parse_apk(Path(base_entry["path"]), icon_out=icon_target if icon_target else None)
    if icon_out is not None and Path(base_info.get("icon") or "").is_file():
        Path(icon_out).parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(base_info["icon"], icon_out)
        base_info["icon"] = str(icon_out)
    elif icon_out is None:
        base_info["icon"] = base_info.get("icon", "")

    # Si el manifiesto del lote trae metadatos mejores que el base, se usan de respaldo.
    info = dict(base_info)
    info["package"] = package
    for src_key, dst_key in (("name", "name"), ("version_name", "version_name"),
                             ("version_code", "version_code"), ("min_sdk_version", "min_sdk"),
                             ("target_sdk_version", "target_sdk")):
        val = meta.get(src_key)
        if val not in (None, "") and not info.get(dst_key):
            info[dst_key] = int(val) if dst_key in ("version_code", "min_sdk", "target_sdk") and str(val).isdigit() else val
    if meta.get("permissions") and not info.get("permissions"):
        info["permissions"] = [str(x) for x in meta["permissions"]]
    info["version"] = info.get("version_name") or (str(info["version_code"]) if info.get("version_code") else "")
    info["kind"] = "bundle"
    info["format"] = path.suffix.lower().lstrip(".")
    info["source"] = str(path.resolve())
    info["size"] = path.stat().st_size
    splits = [{"path": a["path"], "split": a.get("split", ""), "package": a.get("package", package),
               "size": a.get("size", 0)} for a in parsed if a["path"] != base_entry["path"]]

    # OBB: manifiesto XAPK (expansions) o rutas Android/obb/... dentro del ZIP.
    expansions = meta.get("expansions") if isinstance(meta.get("expansions"), list) else []
    obb: list[dict] = []
    for p in sorted(dest.rglob("*")):
        if not p.is_file() or p.suffix.lower() != ".obb":
            continue
        rel = p.relative_to(dest).as_posix()
        preferred = ""
        for exp in expansions:
            if not isinstance(exp, dict):
                continue
            cand = str(exp.get("file_name") or exp.get("file") or rel)
            install_path = str(exp.get("install_path") or "").strip()
            if cand == rel or Path(cand).name == p.name:
                if install_path:
                    preferred = install_path
                break
        if not preferred:
            marker = "Android/obb/"
            if marker in rel:
                preferred = rel[rel.index(marker):]
        remote = _safe_obb_remote(preferred, package, p.name)
        obb.append({"local": str(p), "remote": remote, "size": p.stat().st_size})
    info["abis"] = info.get("abis") or []
    result = {
        "kind": info["format"], "source": info["source"], "dir": str(dest),
        "base": base_entry["path"], "splits": splits, "obb": obb,
        "info": info, "cached": False,
    }
    try:
        ready_path.write_text(json.dumps(result, ensure_ascii=False), encoding="utf-8")
    except OSError:
        pass
    return result


def inspect_file(path: Path, cache_root: Path, icon_out: Path | None = None) -> dict:
    """Inspecciona .apk o lote; si es lote lo extrae en cache_root/bundles."""
    path = Path(path)
    ext = path.suffix.lower()
    if ext not in SUPPORTED_EXTENSIONS:
        raise ApkError("formato no soportado (usa .apk, .xapk, .apkm o .apks)")
    if ext == ".apk":
        info = parse_apk(path, icon_out=icon_out)
        info["format"] = "apk"
        info["kind"] = "apk"
    else:
        bundle = prepare_bundle(path, cache_root, icon_out=icon_out)
        info = bundle["info"]
        info["splits_count"] = len(bundle["splits"])
        info["has_obb"] = bool(bundle["obb"])
    return info
