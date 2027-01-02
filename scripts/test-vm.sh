#!/usr/bin/env bash
# Prueba el ISO más reciente en QEMU.
#
# Uso: scripts/test-vm.sh [--bios] [--disk-only] [--reset]
#   --bios       arranca en modo BIOS en lugar de UEFI
#   --disk-only  arranca el disco virtual sin el ISO (después de instalar)
#   --reset      borra el disco virtual y empieza de cero
#   --experimental  usa el ISO más reciente de out/experimental/ (la 3.0 de prueba) y su propio disco virtual
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
VM="$ROOT/build/vm"
DISK="$VM/disk.qcow2"
OVMF_CODE=/usr/share/edk2/x64/OVMF_CODE.4m.fd
OVMF_VARS_SRC=/usr/share/edk2/x64/OVMF_VARS.4m.fd

uefi=1; with_iso=1; reset=0; exp=0
for a in "$@"; do
    case "$a" in
        --bios) uefi=0 ;;
        --disk-only) with_iso=0 ;;
        --reset) reset=1 ;;
        --experimental) exp=1 ;;
        *) echo "Opción desconocida: $a" >&2; exit 1 ;;
    esac
done

# el experimental usa otro disco virtual, para no pisar la instalación de prueba de la versión normal
if (( exp )); then VM="$ROOT/build/vm-exp"; DISK="$VM/disk.qcow2"; fi
(( reset )) && rm -f "$DISK" "$VM/OVMF_VARS.fd"
mkdir -p "$VM"
[[ -f "$DISK" ]] || qemu-img create -f qcow2 "$DISK" 60G

args=(
    -enable-kvm -machine q35 -cpu host -smp 4 -m 6G
    -device virtio-vga-gl -display gtk,gl=on
    -device intel-hda -device hda-duplex
    -nic user,model=virtio-net-pci
    -drive file="$DISK",if=none,id=hd,format=qcow2 -device virtio-blk-pci,drive=hd,bootindex=1
    -usb -device usb-tablet
)
if (( uefi )); then
    [[ -f "$VM/OVMF_VARS.fd" ]] || cp "$OVMF_VARS_SRC" "$VM/OVMF_VARS.fd"
    args+=(-drive if=pflash,format=raw,readonly=on,file="$OVMF_CODE"
           -drive if=pflash,format=raw,file="$VM/OVMF_VARS.fd")
fi
if (( with_iso )); then
    if (( exp )); then iso="$(ls -t "$ROOT"/out/experimental/*.iso 2>/dev/null | head -1)"
    else iso="$(ls -t "$ROOT"/out/*.iso 2>/dev/null | head -1)"; fi
    [[ -n "$iso" ]] || { echo "No hay ISO en out/. Ejecuta scripts/build-iso.sh" >&2; exit 1; }
    # bootindex: en UEFI «-boot order=d» no basta y arrancaba el sistema ya instalado en el disco, no el ISO
    args+=(-drive file="$iso",if=none,id=cd,media=cdrom,readonly=on -device ide-cd,drive=cd,bootindex=0)
    echo "Arrancando: $(basename "$iso")"
fi

exec qemu-system-x86_64 "${args[@]}"
