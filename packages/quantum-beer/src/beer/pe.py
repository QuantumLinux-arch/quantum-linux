"""Lector mínimo del formato de los programas de Windows (PE), sin dependencias: arquitectura, qué DLL pide
(importaciones normales y diferidas), si es .NET y los datos de versión (ProductName, CompanyName, FileDescription)."""
import struct

RT_VERSION = 16


class PE:
    def __init__(self, ruta):
        with open(ruta, "rb") as f:
            self.d = f.read(64 * 1024 * 1024)          # suficiente para las cabeceras y tablas de cualquier programa
        d = self.d
        if d[:2] != b"MZ":
            raise ValueError("no es un programa de Windows")
        pe = struct.unpack_from("<I", d, 0x3C)[0]
        if d[pe:pe + 4] != b"PE\0\0":
            raise ValueError("sin cabecera PE")
        self.maquina, nsec = struct.unpack_from("<HH", d, pe + 4)
        optsize = struct.unpack_from("<H", d, pe + 20)[0]
        opt = pe + 24
        magic = struct.unpack_from("<H", d, opt)[0]
        self.pe32plus = magic == 0x20B
        dd = opt + (112 if self.pe32plus else 96)
        ndirs = struct.unpack_from("<I", d, dd - 4)[0]
        self.dirs = [struct.unpack_from("<II", d, dd + 8 * i) for i in range(min(ndirs, 16))]
        self.base = struct.unpack_from("<Q", d, opt + 24)[0] if self.pe32plus else struct.unpack_from("<I", d, opt + 28)[0]
        s = opt + optsize
        self.secciones = []
        for i in range(nsec):
            o = s + 40 * i
            vsize, va, raw_size, raw_ptr = struct.unpack_from("<IIII", d, o + 8)
            self.secciones.append((va, max(vsize, raw_size), raw_ptr))

    @property
    def bits(self):
        return 64 if self.maquina in (0x8664, 0xAA64) else 32

    def off(self, rva):
        for va, tam, raw in self.secciones:
            if va <= rva < va + tam:
                return rva - va + raw
        return rva if rva < len(self.d) else None

    def cadena(self, rva, maximo=256):
        o = self.off(rva)
        if o is None:
            return ""
        fin = self.d.find(b"\0", o, o + maximo)
        return self.d[o:fin if fin >= 0 else o + maximo].decode("latin-1", errors="ignore")

    def directorio(self, i):
        return self.dirs[i] if i < len(self.dirs) else (0, 0)

    def dlls(self):
        out = []
        rva, tam = self.directorio(1)                   # importaciones
        o = self.off(rva) if rva else None
        while o is not None and o + 20 <= len(self.d):
            nombre_rva = struct.unpack_from("<I", self.d, o + 12)[0]
            if not nombre_rva:
                break
            out.append(self.cadena(nombre_rva).lower())
            o += 20
        rva, tam = self.directorio(13)                  # importaciones diferidas
        o = self.off(rva) if rva else None
        while o is not None and o + 32 <= len(self.d):
            attrs, nombre = struct.unpack_from("<II", self.d, o)
            if not nombre:
                break
            if not attrs & 1:                           # formato viejo: VA en vez de RVA
                nombre -= self.base
            out.append(self.cadena(nombre).lower())
            o += 32
        return sorted({x for x in out if x})

    def es_dotnet(self):
        rva, tam = self.directorio(14)
        return bool(rva and tam)

    def version(self):
        """Datos de versión del recurso RT_VERSION: {ProductName: …, CompanyName: …, FileDescription: …}."""
        rva, tam = self.directorio(2)
        base = self.off(rva) if rva else None
        if base is None:
            return {}

        def entradas(o):
            n1, n2 = struct.unpack_from("<HH", self.d, o + 12)
            for i in range(n1 + n2):
                ide, dato = struct.unpack_from("<II", self.d, o + 16 + 8 * i)
                yield ide, dato
        try:
            for ide, dato in entradas(base):
                if ide != RT_VERSION or not dato & 0x80000000:
                    continue
                o2 = base + (dato & 0x7FFFFFFF)
                for _, d2 in entradas(o2):
                    o3 = base + (d2 & 0x7FFFFFFF) if d2 & 0x80000000 else None
                    hojas = list(entradas(o3)) if o3 is not None else [(0, d2)]
                    for _, d3 in hojas:
                        if d3 & 0x80000000:
                            continue
                        drva, dtam = struct.unpack_from("<II", self.d, base + d3)
                        o = self.off(drva)
                        if o is not None:
                            return _version_info(self.d[o:o + dtam])
        except (struct.error, IndexError):
            pass
        return {}


def _version_info(b):
    """Recorre VS_VERSIONINFO buscando las cadenas de StringFileInfo."""
    out = {}

    def bloque(o, fin, prof):
        while o + 6 <= fin:
            largo, vlen, tipo = struct.unpack_from("<HHH", b, o)
            if largo == 0:
                break
            k = o + 6
            e = b.find(b"\0\0", k)
            while e >= 0 and (e - k) % 2:
                e = b.find(b"\0\0", e + 1)
            if e < 0:
                break
            clave = b[k:e].decode("utf-16-le", errors="ignore")
            v = (e + 2 + 3) & ~3
            hijo_fin = min(o + largo, fin)
            if prof == 3 and tipo == 1 and vlen:
                val = b[v:v + vlen * 2].decode("utf-16-le", errors="ignore").rstrip("\0").strip()
                out[clave] = val
            else:
                inicio = (v + (vlen if tipo == 0 else vlen * 2) + 3) & ~3
                if prof == 0:
                    bloque(inicio, hijo_fin, 1)
                elif prof == 1 and clave == "StringFileInfo":
                    bloque(v, hijo_fin, 2)
                elif prof == 2:
                    bloque(v, hijo_fin, 3)
            o = (o + largo + 3) & ~3
    try:
        bloque(0, len(b), 0)
    except struct.error:
        pass
    return out
