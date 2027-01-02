# Capa del ISO experimental (3.0 «Quásar» con kernel CachyOS)

No es un perfil completo: `sudo scripts/build-iso.sh --experimental` copia `archiso/` y pone esto encima.
El ISO experimental **no se publica** (ni repo, ni SourceForge, ni web): es para el dueño y los testers.

- `packages.add` / `packages.remove`: paquetes que se agregan o quitan de `archiso/packages.x86_64`.
- `pacman.add`: bloque `[cachyos]` que se agrega al final de `pacman.conf` (solo para armar el ISO).
- `efiboot/`, `syslinux/`, `airootfs/`: reemplazan a los de `archiso/` (el ISO arranca con linux-cachyos;
  linux-zen queda como opción de respaldo en el menú y en el sistema instalado).
- El repo de paquetes es `build/exp30/repo/x86_64` (copia de `repo/x86_64` + lo experimental), así
  `repo/x86_64` sigue listo para publicar sin arrastrar nada de la 3.0.
