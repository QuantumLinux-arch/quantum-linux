#!/usr/bin/env bash
# Construye los binarios y paquetes de prueba del benchmark Wine (sin red).
# Requiere: x86_64-w64-mingw32-gcc, wixl (msitools), python3.
set -euo pipefail
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
OUT="${1:-$HERE/build}"
FIX="$HERE"

for tool in x86_64-w64-mingw32-gcc wixl python3; do
  command -v "$tool" >/dev/null 2>&1 || { echo "ERROR: falta $tool" >&2; exit 2; }
done

# Nunca vaciar un directorio ajeno: solo se retiran las salidas conocidas.
case "$OUT" in /|.|..|"$HOME") echo "ERROR: directorio de salida no válido: $OUT" >&2; exit 2 ;; esac
mkdir -p "$OUT"
rm -f "$OUT/portable.exe" "$OUT/payload.exe" "$OUT/QuantumBenchSetup.exe" \
  "$OUT/QuantumBenchBadSetup.exe" "$OUT/QuantumBenchHangSetup.exe" \
  "$OUT/locale.exe" "$OUT/bench.msi" "$OUT/bench.msix" "$OUT/bench.wxs"
rm -rf "$OUT/msixsrc"
x86_64-w64-mingw32-gcc -O2 "$FIX/portable.c" -o "$OUT/portable.exe"
x86_64-w64-mingw32-gcc -O2 "$FIX/portable.c" -o "$OUT/payload.exe"
x86_64-w64-mingw32-gcc -O2 "$FIX/installer.c" -o "$OUT/QuantumBenchSetup.exe"
x86_64-w64-mingw32-gcc -O2 "$FIX/badinstaller.c" -o "$OUT/QuantumBenchBadSetup.exe"
x86_64-w64-mingw32-gcc -O2 "$FIX/hang.c" -o "$OUT/QuantumBenchHangSetup.exe"
x86_64-w64-mingw32-gcc -O2 "$FIX/locale.c" -o "$OUT/locale.exe"
(cd "$OUT" && cp "$FIX/bench.wxs" . && wixl -o bench.msi bench.wxs)
rm -f "$OUT/bench.wxs"

# MSIX de prueba: manifiesto + bin/app.exe (payload.exe) empaquetados en ZIP.
mkdir -p "$OUT/msixsrc/bin"
cp "$OUT/payload.exe" "$OUT/msixsrc/bin/app.exe"
cat > "$OUT/msixsrc/AppxManifest.xml" <<'XML'
<?xml version="1.0" encoding="utf-8"?>
<Package xmlns="http://schemas.microsoft.com/appx/manifest/foundation/windows10"
         xmlns:uap="http://schemas.microsoft.com/appx/manifest/uap/windows10">
  <Identity Name="Quantum.BenchMsix" Publisher="CN=Quantum" Version="1.0.0.0" />
  <Properties><DisplayName>Quantum Bench Msix</DisplayName></Properties>
  <Applications>
    <Application Id="App" Executable="bin\app.exe" EntryPoint="Windows.FullTrustApplication" />
  </Applications>
</Package>
XML
python3 - "$OUT/msixsrc" "$OUT/bench.msix" <<'PY'
import os, sys, zipfile
src, dst = sys.argv[1], sys.argv[2]
with zipfile.ZipFile(dst, "w", zipfile.ZIP_DEFLATED) as z:
    for root, _, files in os.walk(src):
        for name in sorted(files):
            full = os.path.join(root, name)
            z.write(full, os.path.relpath(full, src).replace(os.sep, "/"))
PY
rm -rf "$OUT/msixsrc"
echo "Fixtures listos en $OUT"
ls -lh "$OUT/portable.exe" "$OUT/payload.exe" "$OUT/QuantumBenchSetup.exe" \
  "$OUT/QuantumBenchBadSetup.exe" "$OUT/QuantumBenchHangSetup.exe" \
  "$OUT/locale.exe" "$OUT/bench.msi" "$OUT/bench.msix"
