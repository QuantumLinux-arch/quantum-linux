"""beer [ARCHIVO.exe|.msi]            abre (o instala) un programa de Windows; sin archivo, la lista de tus programas
beer --botella N --abrir EXE [-- args]   abre un programa ya instalado (lo usan los accesos del menú Inicio)
beer --analizar ARCHIVO               muestra lo que Beer ve dentro del programa (JSON)
beer --lista                          botellas y programas
beer --eliminar N                     borra una botella y sus accesos
beer --precargar                      descarga el motor para juegos (Proton-GE) sin ventana
"""
import json
import sys
from pathlib import Path


def main(argv):
    if argv[:1] in (["-h"], ["--help"]):
        print(__doc__)
        return 0
    if argv[:1] == ["--analizar"] and len(argv) > 1:
        from . import nucleo as N
        info = N.analizar(argv[1])
        info["receta"] = N.receta_para(info).get("id")
        print(json.dumps(info, ensure_ascii=False, indent=1))
        return 0
    if argv[:1] == ["--lista"]:
        from . import nucleo as N
        for b in N.Botella.todas():
            print(f"{b.nombre}  [{b.motor}]  {b.cfg.get('titulo', '')}")
            for a in b.cfg.get("atajos", []):
                print(f"    {a['nombre']}  →  {a['exe']}")
        return 0
    if argv[:1] == ["--eliminar"] and len(argv) > 1:
        from . import nucleo as N
        N.Botella(argv[1]).eliminar()
        return 0
    if argv[:1] == ["--precargar"]:
        from . import nucleo as N
        return 0 if N.precargar_proton() else 1
    from . import app
    if "--botella" in argv and "--abrir" in argv:
        extra = argv[argv.index("--") + 1:] if "--" in argv else []
        return app.correr("instalado", argv[argv.index("--botella") + 1], argv[argv.index("--abrir") + 1], extra)
    if argv:
        ruta = argv[0][7:] if argv[0].startswith("file://") else argv[0]
        from urllib.parse import unquote
        ruta = unquote(ruta) if argv[0].startswith("file://") else ruta
        if not Path(ruta).is_file():
            print(f"No existe: {ruta}", file=sys.stderr)
            return 1
        return app.correr("archivo", ruta)
    return app.correr("gestor")


sys.exit(main(sys.argv[1:]))
