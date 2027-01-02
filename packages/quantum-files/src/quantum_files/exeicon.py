"""Ícono de un programa de Windows (.exe, .dll, .scr…): lee sus recursos (formato PE) sin herramientas externas.

Uso como biblioteca: exe_icon(ruta, tamaño) → QImage (nula si no tiene ícono) y cached(ruta) → ruta del PNG en la caché
de miniaturas (~/.cache/thumbnails/large, el estándar de freedesktop, así otras apps también lo aprovechan).
Uso como programa (generador de miniaturas del sistema y para el escritorio):
  quantum-exe-thumbnailer -s 256 entrada.exe salida.png
  quantum-exe-thumbnailer --cache entrada.exe        → imprime la ruta del PNG (o nada si no tiene ícono)
"""
import hashlib, os, struct, sys, urllib.parse
from pathlib import Path

RT_ICON, RT_GROUP_ICON = 3, 14
MAX_RES = 8 * 1024 * 1024          # ningún ícono razonable pesa más que esto


class _PE:
    def __init__(self, f):
        self.f = f
        f.seek(0)
        if f.read(2) != b"MZ":
            raise ValueError("no es un programa de Windows")
        f.seek(0x3C)
        pe = struct.unpack("<I", f.read(4))[0]
        f.seek(pe)
        if f.read(4) != b"PE\0\0":
            raise ValueError("sin cabecera PE")
        _machine, nsec, _t, _s, _n, optsize, _ch = struct.unpack("<HHIIIHH", f.read(20))
        opt = f.tell()
        magic = struct.unpack("<H", f.read(2))[0]
        dd = opt + (96 if magic == 0x10B else 112)          # PE32 / PE32+
        f.seek(dd - 4)
        ndirs = struct.unpack("<I", f.read(4))[0]
        if ndirs < 3:
            raise ValueError("sin recursos")
        f.seek(dd + 2 * 8)                                   # directorio 2 = recursos
        self.rsrc_rva, self.rsrc_size = struct.unpack("<II", f.read(8))
        if not self.rsrc_rva:
            raise ValueError("sin recursos")
        f.seek(opt + optsize)
        self.secs = []
        for _ in range(min(nsec, 96)):
            s = f.read(40)
            vsize, va, rawsize, rawptr = struct.unpack("<IIII", s[8:24])
            self.secs.append((va, max(vsize, rawsize), rawptr))
        self.base = self.off(self.rsrc_rva)

    def off(self, rva):
        for va, size, raw in self.secs:
            if va <= rva < va + size:
                return rva - va + raw
        raise ValueError("dirección fuera de las secciones")

    def read(self, off, n):
        self.f.seek(off)
        return self.f.read(n)

    def entries(self, dir_off):
        """(id_o_nombre, es_subdirectorio, desplazamiento relativo) de un directorio de recursos."""
        hdr = self.read(self.base + dir_off, 16)
        named, ids = struct.unpack("<HH", hdr[12:16])
        out = []
        for i in range(min(named + ids, 4096)):
            name, data = struct.unpack("<II", self.read(self.base + dir_off + 16 + 8 * i, 8))
            out.append((name, bool(data & 0x80000000), data & 0x7FFFFFFF))
        return out

    def leaf(self, dir_off):
        """Baja hasta el primer dato (cualquier idioma) y devuelve sus bytes."""
        for _ in range(4):
            ents = self.entries(dir_off)
            if not ents:
                return None
            _n, sub, o = ents[0]
            if not sub:
                rva, size = struct.unpack("<II", self.read(self.base + o, 8))
                if size > MAX_RES:
                    return None
                return self.read(self.off(rva), size)
            dir_off = o
        return None

    def resources(self, rtype):
        """{id: bytes} de un tipo de recurso."""
        for name, sub, o in self.entries(0):
            if name == rtype and sub:
                res = {}
                for rid, sub2, o2 in self.entries(o):
                    data = self.leaf(o2) if sub2 else None
                    if data:
                        res[rid] = data
                return res
        return {}


def best_icon_bytes(path):
    """Los bytes del ícono más grande y con más colores del primer grupo, como archivo .ico (o PNG)."""
    with open(path, "rb") as f:
        pe = _PE(f)
        groups = pe.resources(RT_GROUP_ICON)
        if not groups:
            return None
        icons = pe.resources(RT_ICON)
        grp = groups[sorted(groups)[0]]
        _r, _t, count = struct.unpack("<HHH", grp[:6])
        best, key = None, (-1, -1)
        for i in range(min(count, 64)):
            e = grp[6 + 14 * i: 20 + 14 * i]
            if len(e) < 14:
                break
            w, h, colors, _res, planes, bits, size, nid = struct.unpack("<BBBBHHIH", e)
            w = w or 256
            data = icons.get(nid)
            if not data:
                continue
            k = (w, bits)
            if k > key:
                key, best = k, (w, h or 256, colors, planes, bits, data)
        if not best:
            return None
        w, h, colors, planes, bits, data = best
        if data[:8] == b"\x89PNG\r\n\x1a\n":
            return data
        # un .ico de una sola imagen alrededor de los datos (Qt lo sabe leer)
        hdr = struct.pack("<HHH", 0, 1, 1) + struct.pack("<BBBBHHII", w % 256, h % 256, colors, 0, planes, bits, len(data), 22)
        return hdr + data


def exe_icon(path, size=256):
    from PyQt6.QtGui import QImage
    from PyQt6.QtCore import Qt
    try:
        raw = best_icon_bytes(path)
    except (OSError, ValueError, struct.error):
        raw = None
    if not raw:
        return QImage()
    img = QImage.fromData(raw)
    if img.isNull():
        return QImage()
    if img.width() > size or img.height() > size:
        img = img.scaled(size, size, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation)
    return img


def _uri(path):
    return "file://" + urllib.parse.quote(os.path.abspath(path), safe="/!$&'()*+,;=:@~-._")


def cache_path(path):
    md5 = hashlib.md5(_uri(path).encode()).hexdigest()
    return Path.home() / ".cache" / "thumbnails" / "large" / (md5 + ".png")


def save(img, out, src):
    img.setText("Thumb::URI", _uri(src))
    try:
        img.setText("Thumb::MTime", str(int(os.stat(src).st_mtime)))
    except OSError:
        pass
    Path(out).parent.mkdir(parents=True, exist_ok=True)
    tmp = str(out) + ".tmp%d" % os.getpid()
    if img.save(tmp, "PNG"):
        os.replace(tmp, out)
        return True
    return False


def cached(path):
    """Ruta del PNG en la caché (lo genera si falta o si el .exe cambió). "" si el programa no trae ícono."""
    out = cache_path(path)
    try:
        if out.exists() and out.stat().st_mtime >= os.stat(path).st_mtime:
            return str(out)
    except OSError:
        return ""
    img = exe_icon(path, 256)
    if img.isNull():
        return ""
    return str(out) if save(img, out, path) else ""


def main(argv):
    if len(argv) == 2 and argv[0] == "--cache":
        print(cached(argv[1]))
        return 0
    size = 256
    if len(argv) >= 2 and argv[0] == "-s":
        size = int(argv[1]); argv = argv[2:]
    if len(argv) != 2:
        print(__doc__.strip(), file=sys.stderr)
        return 2
    src = urllib.parse.unquote(argv[0][7:]) if argv[0].startswith("file://") else argv[0]
    img = exe_icon(src, size)
    if img.isNull():
        return 1
    return 0 if save(img, argv[1], src) else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
