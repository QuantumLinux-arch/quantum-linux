#!/usr/bin/env bash
# Construye el ISO de Quantum Linux. Necesita root (mkarchiso).
#
# Uso: sudo scripts/build-iso.sh [--experimental]
#   El ISO queda en out/. Ejecuta antes scripts/build-packages.sh como
#   usuario normal.
#   --experimental: ISO de prueba de la 3.0 (kernel CachyOS, Shade…) con la capa archiso-exp/ y el repo
#   build/exp30/repo/x86_64. Queda en out/experimental/ (upload-sourceforge.sh no lo ve). No se publica.
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
REPO="$ROOT/repo/x86_64"
WORK="$ROOT/build/iso-work"
PROFILE="$ROOT/build/profile"
OUT="$ROOT/out"
EXP=0
[[ "${1:-}" == "--experimental" ]] && EXP=1
if (( EXP )); then
    REPO="$ROOT/build/exp30/repo/x86_64"
    OUT="$ROOT/out/experimental"
fi

msg() { printf '\e[1;38;2;255;106;61m==>\e[0m \e[1m%s\e[0m\n' "$*"; }

if (( EUID != 0 )); then
    echo "Ejecuta este script con sudo: sudo $0" >&2
    exit 1
fi
if [[ ! -f "$REPO/quantum.db.tar.gz" ]]; then
    echo "Falta el repositorio local. Ejecuta primero scripts/build-packages.sh" >&2
    exit 1
fi

msg "Preparando el perfil"
rm -rf "$PROFILE"
cp -a "$ROOT/archiso" "$PROFILE"
if (( EXP )); then
    msg "Aplicando la capa experimental (archiso-exp)"
    E="$ROOT/archiso-exp"
    for d in efiboot syslinux airootfs; do [[ -d "$E/$d" ]] && cp -a "$E/$d/." "$PROFILE/$d/"; done
    while read -r p; do [[ -n "$p" ]] && sed -i "/^${p}\$/d" "$PROFILE/packages.x86_64"; done < "$E/packages.remove"
    cat "$E/packages.add" >> "$PROFILE/packages.x86_64"
    cat "$E/pacman.add" >> "$PROFILE/pacman.conf"
    sed -i 's|^iso_name=.*|iso_name="quantumlinux-experimental"|; s|^iso_version="[^-]*-|iso_version="3.0-|; s|^iso_application=.*|iso_application="Quantum Linux 3.0 experimental"|' "$PROFILE/profiledef.sh"
fi
sed -i "s|@QUANTUM_REPO@|$REPO|" "$PROFILE/pacman.conf"
latest() { ls "$REPO"/"$1"-[0-9]*.pkg.tar.zst | sort -V | tail -1; }
bsdtar -xOf "$(latest quantum-branding)" usr/share/quantum/iso/splash.png > "$PROFILE/syslinux/splash.png"

# El usuario en vivo no pasa por /etc/skel: se le copian los archivos
# iniciales (Hyprland, kitty) desde el paquete quantum-desktop.
live_home="$PROFILE/airootfs/home/liveuser"
mkdir -p "$live_home"
bsdtar -xf "$(latest quantum-desktop)" -C "$live_home" --strip-components 2 etc/skel

# Calamares se enlaza con kpmcore: si Arch cambió kpmcore desde que se compiló, el instalador no abre
# (pasó el 13-dic-2026: libkpmcore.so.13 desapareció). Se detiene aquí en vez de sacar un ISO roto.
mkdir -p "$WORK.db"
pacman -Sy --config "$PROFILE/pacman.conf" --dbpath "$WORK.db" --noconfirm >/dev/null 2>&1 || true
kpm_iso=$(pacman -Si --config "$PROFILE/pacman.conf" --dbpath "$WORK.db" kpmcore 2>/dev/null | awk -F': ' '/^(Versión|Version)/{print $2; exit}')
kpm_cal=$(bsdtar -xOf "$(latest calamares)" .BUILDINFO | sed -n 's/^installed = kpmcore-\([^-]*-[^-]*\)-.*/\1/p')
# Quickshell usa APIs privadas de Qt: compilado con otra versión de Qt (aunque sea 6.12.0 → 6.12.1) el escritorio
# se puede caer o quedar negro (pasó el 13-dic-2026). Se compara la versión de Qt con la que se compiló.
qt_iso=$(pacman -Si --config "$PROFILE/pacman.conf" --dbpath "$WORK.db" qt6-base 2>/dev/null | awk -F': ' '/^(Versión|Version)/{print $2; exit}')
qt_qs=$(bsdtar -xOf "$(latest quickshell)" .BUILDINFO | sed -n 's/^installed = qt6-base-\([^-]*-[^-]*\)-.*/\1/p')
rm -rf "$WORK.db"
if [[ -n "$qt_iso" && -n "$qt_qs" && "${qt_iso%%-*}" != "${qt_qs%%-*}" ]]; then
    echo "Quickshell se compiló con Qt $qt_qs, pero el ISO traería Qt $qt_iso: el escritorio se podría caer." >&2
    echo "Recompila packages/aur/quickshell (sube pkgrel) contra el Qt nuevo y vuelve a intentarlo." >&2
    exit 1
fi
if [[ -n "$kpm_iso" && -n "$kpm_cal" && "${kpm_iso%%-*}" != "${kpm_cal%%-*}" ]]; then
    echo "Calamares se compiló con kpmcore $kpm_cal, pero el ISO traería kpmcore $kpm_iso: el instalador no abriría." >&2
    echo "Recompila packages/aur/calamares (sube pkgrel) contra el kpmcore nuevo y vuelve a intentarlo." >&2
    exit 1
fi

# Un armado anterior que se cortó puede dejar montados el /dev, /proc y /sys DEL PC dentro de $WORK.
# Borrar encima de eso borra los dispositivos reales del PC (pasó el 13-dic-2026: desapareció /dev/null
# y quedaron expuestas las variables EFI). Por eso: desmontar todo lo de $WORK y, si algo sigue montado, parar.
montajes_work() { awk -v w="$WORK" 'index($2, w "/") == 1 || $2 == w {print $2}' /proc/self/mounts | sort -r; }
soltar_work() {
    local m
    for m in $(montajes_work); do umount -R "$m" 2>/dev/null || umount -l "$m" 2>/dev/null || true; done
}
soltar_work
if [[ -n "$(montajes_work)" ]]; then
    echo "Sigue montado algo dentro de $WORK; no se borra nada para no tocar el PC:" >&2
    montajes_work >&2
    exit 1
fi
trap soltar_work EXIT     # si mkarchiso se corta, no dejar montado el /dev del PC

msg "Construyendo el ISO (tarda un rato)"
rm -rf --one-file-system "$WORK"
mkdir -p "$OUT"
mkarchiso -v -r -w "$WORK" -o "$OUT" "$PROFILE"

# Arranque seguro: shim + systemd-boot y kernel firmados con la llave de Quantum
# (está en la carpeta personal del dueño, no en el repo). Si no está, el ISO queda sin firmar.
ISO="$(ls -t "$OUT"/*.iso | head -1)"
OWNER_HOME="$(getent passwd "${SUDO_USER:-$USER}" | cut -d: -f6)"
if [[ -f "$OWNER_HOME/.quantum-secureboot/quantum-sb.key" && -f "$ROOT/build/tools/sb/shim/boot/efi/EFI/BOOT/BOOTX64.EFI" ]]; then
    msg "Firmando para Secure Boot"
    QUANTUM_SB_KEYDIR="$OWNER_HOME/.quantum-secureboot" "$ROOT/scripts/sign-iso-secureboot.sh" "$ISO" "$ISO.firmado"
    mv -f "$ISO.firmado" "$ISO"
else
    msg "Aviso: sin llave de Secure Boot, el ISO no arranca con Secure Boot activado"
fi

if [[ -n "${SUDO_UID:-}" ]]; then
    chown "$SUDO_UID:$SUDO_GID" "$ROOT/out" "$OUT" "$OUT"/*.iso
fi
msg "Listo: $(ls -t "$OUT"/*.iso | head -1)"
