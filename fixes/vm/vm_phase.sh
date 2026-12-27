#!/bin/bash
# Fase 4 (dentro de la VM real, ISO oficial Quantum Linux 2.7):
# descarga e instala los paquetes corregidos, ejecuta verify_fixes.py y pruebas de UI,
# mandos virtuales, decoración y consumo.
set -uo pipefail
export PATH="/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin"
PASS=0; FAIL=0; INFO=0
ok(){ PASS=$((PASS+1)); echo "PASS $*"; }
bad(){ FAIL=$((FAIL+1)); echo "FAIL $*"; }
info(){ INFO=$((INFO+1)); echo "INFO $*"; }
as_user(){ runuser -u liveuser -- env HOME=/home/liveuser USER=liveuser LOGNAME=liveuser \
  XDG_RUNTIME_DIR=/run/user/1000 WAYLAND_DISPLAY=wayland-1 DISPLAY=:1 \
  XDG_SESSION_TYPE=wayland XDG_SESSION_DESKTOP=quantum QT_QPA_PLATFORMTHEME=qt6ct "$@"; }
BASE="http://10.0.2.2:8000/qfix"

echo "== FASE 4 · VM real: $(grep '^PRETTY_NAME=' /etc/os-release) · $(uname -r) =="
mkdir -p /tmp/qfix/tests /tmp/qfix/pkgs
curl -fsS -m 15 "$BASE/phases.json" -o /tmp/qfix/phases.json || { echo "FAIL descargar phases.json"; exit 1; }
curl -fsS -m 15 "$BASE/verify_fixes.py" -o /tmp/qfix/tests/verify_fixes.py || { echo "FAIL descargar verify_fixes.py"; exit 1; }
curl -fsS -m 15 "$BASE/pkgs/SHA256SUMS" -o /tmp/qfix/pkgs/SHA256SUMS || true
chmod -R a+rX /tmp/qfix

# Función de medición (RSS total de todos los procesos qs)
qs_rss(){ ps -o rss= -p "$(pgrep -x qs | tr '\n' ',' | sed 's/,$//')" 2>/dev/null | awk '{s+=$1} END{print s+0}'; }
curl -fsS -m 15 "$BASE/base-shell.tar" -o /tmp/qfix/base-shell.tar || true

python3 - <<'PY' > /tmp/qfix/pkglist.txt
import json
m = json.load(open('/tmp/qfix/phases.json', encoding='utf-8'))
for p in m['packages']:
    print(f"{p['name']}|{p['target_version']}|{p['arch']}")
PY
NPKGS=$(wc -l < /tmp/qfix/pkglist.txt)
echo "-- paquetes a instalar ($NPKGS):"
cat /tmp/qfix/pkglist.txt | sed 's/^/    /'

DL_FAIL=0
while IFS='|' read -r name ver arch; do
  [ -z "$name" ] && continue
  f="$name-$ver-$arch.pkg.tar.zst"
  if ! curl -fsS -m 120 "$BASE/pkgs/$f" -o "/tmp/qfix/pkgs/$f"; then
    bad "descarga $f"; DL_FAIL=1
  fi
done < /tmp/qfix/pkglist.txt
if [ "$DL_FAIL" -eq 0 ]; then
  if (cd /tmp/qfix/pkgs && sha256sum -c SHA256SUMS > /tmp/qfix/sha.log 2>&1); then
    ok "SHA256 de los $NPKGS paquetes corregidos verificado"
  else
    bad "SHA256 incorrecto: $(tail -3 /tmp/qfix/sha.log | tr '\n' ' ')"
  fi
else
  echo "Sin paquetes completos; se aborta la instalación."
  echo "RESUMEN_VM PASS=$PASS FAIL=$FAIL INFO=$INFO"
  exit 1
fi

echo "-- pacman -Q antes (versiones oficiales del ISO):"
while IFS='|' read -r name ver arch; do
  [ -z "$name" ] && continue
  info "antes: $(pacman -Q "$name" 2>/dev/null || echo "$name no instalado")"
done < /tmp/qfix/pkglist.txt

# En el ISO live, pacman-init / quantum-pacman-db pueden tener la base bloqueada
# unos segundos tras arrancar el escritorio: esperar o limpiar un lock huérfano.
for _ in $(seq 1 30); do
  [ ! -e /var/lib/pacman/db.lck ] && break
  if ! pgrep -x pacman >/dev/null 2>&1 && ! pgrep -f '[p]acman-init' >/dev/null 2>&1; then
    rm -f /var/lib/pacman/db.lck
    break
  fi
  sleep 1
done
pacman -U --noconfirm --noprogressbar /tmp/qfix/pkgs/*.pkg.tar.zst > /tmp/qfix/pacman.log 2>&1
PRC=$?
tail -8 /tmp/qfix/pacman.log | sed 's/^/    pacman: /'
if [ "$PRC" -eq 0 ]; then ok "pacman -U de los $NPKGS paquetes corregidos rc=0"; else bad "pacman -U rc=$PRC"; fi

echo "== versiones instaladas =="
while IFS='|' read -r name ver arch; do
  [ -z "$name" ] && continue
  Q=$(pacman -Q "$name" 2>/dev/null)
  if [ "$Q" = "$name $ver" ]; then ok "instalado $Q"; else bad "versión instalada inesperada: '$Q' (esperado $name $ver)"; fi
done < /tmp/qfix/pkglist.txt

echo "== integridad pacman -Qkk =="
QKK_BAD=0
while IFS='|' read -r name ver arch; do
  [ -z "$name" ] && continue
  OUTQ=$(pacman -Qkk "$name" 2>&1)
  if echo "$OUTQ" | grep -q ' 0 altered files'; then :; else
    echo "    $OUTQ" | tail -3; QKK_BAD=$((QKK_BAD+1))
  fi
done < /tmp/qfix/pkglist.txt
[ "$QKK_BAD" -eq 0 ] && ok "pacman -Qkk: $NPKGS paquetes corregidos sin archivos alterados" || bad "pacman -Qkk con $QKK_BAD paquetes con incidencias"

echo "== verify_fixes.py dentro de la VM =="
# Como root: la prueba del motor del instalador lee /etc/NetworkManager/system-connections
# (0700 root) para simular configure(); las GUI se prueban aparte como liveuser.
python3 /tmp/qfix/tests/verify_fixes.py --mode fixed --root / > /tmp/qfix/verify.out 2>&1
VRC=$?
sed 's/^/    /' /tmp/qfix/verify.out
if [ "$VRC" -eq 0 ] && grep -q 'RESUMEN modo=fixed: 14/14 pruebas OK' /tmp/qfix/verify.out; then
  ok "verify_fixes.py en la VM: 14/14 pruebas (todos los fixes y funciones nuevas)"
else
  bad "verify_fixes.py en la VM rc=$VRC"
fi
curl -fsS -m 15 -X POST --data-binary @/tmp/qfix/verify.out "http://10.0.2.2:8000/upload?name=verify-vm.out" >/dev/null 2>&1 || true

echo "== about-info.sh real (Quantum Linux) =="
AINFO=$(runuser -u liveuser -- env HOME=/home/liveuser bash /etc/xdg/quickshell/aurora/assets/about-info.sh 2>/dev/null)
echo "$AINFO" | grep -E '^(osname|osver|home|kernel)=' | sed 's/^/    /'
if echo "$AINFO" | grep -q '^osname=Quantum$' && echo "$AINFO" | grep -q '^home=https://quantumlinux-arch.github.io/$'; then
  ok "about-info.sh ejecuta y reescribe HOME_URL de GitHub al sitio oficial"
else
  bad "about-info.sh no devolvió osname=Quantum/home oficial"
fi

echo "== Andrómeda local (Fase 1) en Wayland real =="
A=$(mktemp -d /tmp/qfix-andro.XXXXXX); chown liveuser:liveuser "$A"
timeout 25 runuser -u liveuser -- env HOME=/home/liveuser USER=liveuser LOGNAME=liveuser \
  XDG_RUNTIME_DIR=/run/user/1000 WAYLAND_DISPLAY=wayland-1 DISPLAY=:1 \
  XDG_SESSION_TYPE=wayland XDG_SESSION_DESKTOP=quantum QT_QPA_PLATFORMTHEME=qt6ct \
  ANDROMEDA_DEMO=1 ANDROMEDA_TAB=explore ANDROMEDA_SIZE=1240x820 \
  ANDROMEDA_SCREENSHOT="$A/andromeda.png" ANDROMEDA_WAIT=12000 \
  /usr/bin/andromeda >"$A/log" 2>&1
ARC=$?
ASZ=$(stat -c %s "$A/andromeda.png" 2>/dev/null || echo 0)
AERR=$(grep -iE 'Traceback|SyntaxError|ImportError|ModuleNotFoundError' "$A/log" | head -3)
if [ "$ARC" -eq 0 ] && [ "$ASZ" -gt 50000 ] && [ -z "$AERR" ]; then
  ok "Andrómeda local arranca en Wayland (rc=0, captura ${ASZ} bytes)"
  curl -fsS -m 15 -X POST --data-binary @"$A/andromeda.png" "http://10.0.2.2:8000/upload?name=andromeda-fixed.png" >/dev/null 2>&1 || true
else
  bad "Andrómeda local rc=$ARC png=$ASZ errores=${AERR:-ninguno}; log=$(tail -2 "$A/log" | tr '\n' ' ')"
fi
ICONS_OK=$(runuser -u liveuser -- python3 -c 'import json, pathlib; p=pathlib.Path("/home/liveuser/.cache/quantum-andromeda/icons.json"); d=json.loads(p.read_text()) if p.is_file() else {}; print(sum(1 for v in d.values() if isinstance(v, dict) and v.get("ok")))' 2>/dev/null || echo 0)
if [ "${ICONS_OK:-0}" -ge 4 ]; then
  ok "Andrómeda: $ICONS_OK iconos reales resueltos y cacheados desde F-Droid"
else
  info "Andrómeda: solo $ICONS_OK iconos resueltos en esta pasada (red lenta); la UI sigue sin errores"
fi
if as_user env PYTHONPATH=/usr/lib/quantum-andromeda:/usr/lib/quantum-store python3 -c 'import andromeda.apk, andromeda.android; print("ANDROMEDA_MODULES_OK")' 2>/tmp/qfix/andro-import.err | grep -q ANDROMEDA_MODULES_OK; then
  ok "Andrómeda: módulos apk.py/android.py importan en la VM"
else
  bad "Andrómeda: import de módulos falló: $(head -2 /tmp/qfix/andro-import.err | tr '\n' ' ')"
fi
rm -rf "$A"

echo "== Mandos virtuales (DualSense, Switch Pro y genérico) en el kernel real =="
cat > /tmp/qfix/padtest.py <<'PY'
import os, sys, time, subprocess, glob
from pathlib import Path
from evdev import UInput, AbsInfo, ecodes as e

script = "/usr/lib/quantum-andromeda/andromeda-gamepad-sync"
way = Path("/var/lib/waydroid")
(way / "lxc/waydroid").mkdir(parents=True, exist_ok=True)
cfg = way / "lxc/waydroid/config"
cfg.write_text("# config de prueba\nlxc.uts.name = waydroid\n")
ov = way / "overlay/system/usr/keylayout"

abs_defs = [
    (e.ABS_X, AbsInfo(0, -32768, 32767, 16, 128, 0)),
    (e.ABS_Y, AbsInfo(0, -32768, 32767, 16, 128, 0)),
    (e.ABS_RX, AbsInfo(0, -32768, 32767, 16, 128, 0)),
    (e.ABS_RY, AbsInfo(0, -32768, 32767, 16, 128, 0)),
    (e.ABS_HAT0X, AbsInfo(0, -1, 1, 0, 0, 0)),
    (e.ABS_HAT0Y, AbsInfo(0, -1, 1, 0, 0, 0)),
    (e.ABS_Z, AbsInfo(0, 0, 255, 0, 0, 0)),
    (e.ABS_RZ, AbsInfo(0, 0, 255, 0, 0, 0)),
]
def mk(name, vendor, product, keys, with_abs=True):
    caps = {e.EV_KEY: keys}
    if with_abs:
        caps[e.EV_ABS] = abs_defs
    return UInput(caps, name=name, bustype=3, vendor=vendor, product=product, version=0x100)

pads = []
try:
    pads.append(mk("Sony Interactive Entertainment DualSense Wireless Controller", 0x054c, 0x0ce6,
                   [e.BTN_SOUTH, e.BTN_EAST, e.BTN_NORTH, e.BTN_WEST, e.BTN_TL, e.BTN_TR, e.BTN_START, e.BTN_SELECT, e.BTN_MODE, e.BTN_THUMBL, e.BTN_THUMBR]))
    pads.append(mk("Pro Controller", 0x057e, 0x2009,
                   [e.BTN_SOUTH, e.BTN_EAST, e.BTN_NORTH, e.BTN_WEST, e.BTN_TL, e.BTN_TR, e.BTN_START, e.BTN_SELECT]))
    pads.append(mk("Mando Generico 8Bit", 0x1234, 0x5678, [e.BTN_TRIGGER]))
    time.sleep(1.5)
    events = [Path(ui.device.path).name for ui in pads]
    subprocess.run([script, "--quiet"], check=False, timeout=20)
    cfg_txt = cfg.read_text()
    missing = [ev for ev in events if f"/dev/input/{ev} " not in cfg_txt]
    kl_ok = all((ov / n).is_file() for n in ("Vendor_054c_Product_0ce6.kl", "Vendor_057e_Product_2009.kl", "Vendor_1234_Product_5678.kl"))
    kl_content = (ov / "Vendor_054c_Product_0ce6.kl").read_text() if (ov / "Vendor_054c_Product_0ce6.kl").is_file() else ""
    listed = subprocess.run([script, "--list"], capture_output=True, text=True, timeout=20).stdout
    ok_cfg = not missing and kl_ok and "BUTTON_A" in kl_content and "DualSense" in listed and "Pro Controller" in listed
    print("PADTEST_CFG", "OK" if ok_cfg else "FAIL", "events=", events, "missing=", missing, "kl=", kl_ok)
    print("PADTEST_LIST", listed.strip().replace("\n", " | ")[:400])
finally:
    for ui in pads:
        ui.close()
time.sleep(1.2)
# tras desconectar, la regla udev / sync deben dejar el config sin esos montajes
subprocess.run([script, "--quiet"], check=False, timeout=20)
cfg_after = cfg.read_text()
removed = all(f"/dev/input/{ev} " not in cfg_after for ev in events)
print("PADTEST_REMOVE", "OK" if removed else "FAIL")
sys.exit(0 if ok_cfg and removed else 1)
PY
python3 /tmp/qfix/padtest.py > /tmp/qfix/padtest.log 2>&1
PADRC=$?
cat /tmp/qfix/padtest.log | sed 's/^/    /'
if [ "$PADRC" -eq 0 ]; then
  ok "mandos virtuales: DualSense (054c:0ce6), Switch Pro (057e:2009) y genérico (1234:5678) detectados, montados, con .kl propio y limpiados al desconectar"
else
  bad "prueba de mandos virtuales rc=$PADRC"
fi
mkdir -p /var/lib/waydroid/overlay/system/usr/keylayout
rm -f /var/lib/waydroid/lxc/waydroid/config

echo "== quantum-wayfire-decor 0.11.0-6 (agarre de 8 px) =="
ABI_SYS=$(pkg-config --variable=pluginabi wayfire 2>/dev/null || echo "")
ABI_PKG=$(cat /usr/share/quantum/decor-abi 2>/dev/null || echo "")
if [ -n "$ABI_SYS" ] && [ "$ABI_SYS" = "$ABI_PKG" ]; then ok "decor ABI coincide con Wayfire ($ABI_SYS)"; else info "decor ABI sys='$ABI_SYS' paquete='$ABI_PKG'"; fi
if ldd -r /usr/lib/wayfire/libquantum-decor.so 2>&1 | grep -q "undefined symbol: \(cairo\|pango\)"; then
  bad "libquantum-decor.so tiene símbolos cairo/pango sin resolver"
else
  ok "libquantum-decor.so sin símbolos cairo/pango pendientes"
fi
grep -q 'name="resize_edge"' /usr/share/wayfire/metadata/quantum-decor.xml && grep -q '<default>8</default>' /usr/share/wayfire/metadata/quantum-decor.xml && ok "metadatos quantum-decor con resize_edge=8" || bad "faltan metadatos resize_edge"
# Prueba de carga real del plugin en un Wayfire anidado (no bloquea si el backend wayland no está disponible)
cat > /tmp/qfix/wf-test.ini <<'EOF'
[core]
plugins = quantum-decor
EOF
chown liveuser:liveuser /tmp/qfix/wf-test.ini
timeout 8 runuser -u liveuser -- env HOME=/home/liveuser XDG_RUNTIME_DIR=/run/user/1000 WAYLAND_DISPLAY=wayland-1 \
  WLR_BACKENDS=wayland WLR_RENDERER=pixman WLR_WL_OUTPUTS=1 wayfire -c /tmp/qfix/wf-test.ini > /tmp/qfix/wf-nested.log 2>&1
NRC=$?
if grep -qiE "quantum-decor" /tmp/qfix/wf-nested.log && ! grep -qiE "failed to load|undefined symbol|cannot open shared|dlopen" /tmp/qfix/wf-nested.log; then
  ok "quantum-decor carga en Wayfire anidado (rc=$NRC)"
else
  info "Wayfire anidado rc=$NRC sin confirmación de plugin: $(grep -iE 'quantum-decor|failed|error|wayland' /tmp/qfix/wf-nested.log | tail -2 | tr '\n' ' ' | cut -c1-180)"
fi

echo "== GUI de Store y Fotón con los paquetes corregidos =="
QMLERR='ReferenceError|TypeError|is not a type|Unable to assign|Cannot assign|SyntaxError|failed to load|QQmlApplicationEngine failed'
timeout 12 runuser -u liveuser -- env HOME=/home/liveuser USER=liveuser LOGNAME=liveuser \
  XDG_RUNTIME_DIR=/run/user/1000 WAYLAND_DISPLAY=wayland-1 DISPLAY=:1 \
  XDG_SESSION_TYPE=wayland XDG_SESSION_DESKTOP=quantum QT_QPA_PLATFORMTHEME=qt6ct \
  quantum-store >/tmp/qfix/store-gui.log 2>&1
SRC=$?
SERR=$(grep -iE "$QMLERR" /tmp/qfix/store-gui.log | head -3)
if [ "$SRC" -eq 124 ] && [ -z "$SERR" ]; then
  ok "quantum-store 1.0.0-17 arranca y permanece abierto 12 s en Wayland sin errores QML"
else
  bad "quantum-store GUI rc=$SRC errores=${SERR:-ninguno} log=$(tail -2 /tmp/qfix/store-gui.log | tr '\n' ' ')"
fi
timeout 12 runuser -u liveuser -- env HOME=/home/liveuser USER=liveuser LOGNAME=liveuser \
  XDG_RUNTIME_DIR=/run/user/1000 WAYLAND_DISPLAY=wayland-1 DISPLAY=:1 \
  XDG_SESSION_TYPE=wayland XDG_SESSION_DESKTOP=quantum QT_QPA_PLATFORMTHEME=qt6ct \
  foton >/tmp/qfix/foton-gui.log 2>&1
FRC=$?
FERR=$(grep -iE "$QMLERR" /tmp/qfix/foton-gui.log | head -3)
if [ "$FRC" -eq 124 ] && [ -z "$FERR" ]; then
  ok "quantum-foton 1.0.0-13 arranca y permanece abierto 12 s en Wayland sin errores QML"
else
  bad "quantum-foton GUI rc=$FRC errores=${FERR:-ninguno} log=$(tail -2 /tmp/qfix/foton-gui.log | tr '\n' ' ')"
fi

echo "== Archivos 1.0.0-15: QML nuevo carga en Wayland (pestañas arrastrables + resize) =="
timeout 8 runuser -u liveuser -- env HOME=/home/liveuser USER=liveuser LOGNAME=liveuser \
  XDG_RUNTIME_DIR=/run/user/1000 WAYLAND_DISPLAY=wayland-1 DISPLAY=:1 \
  XDG_SESSION_TYPE=wayland XDG_SESSION_DESKTOP=quantum QT_QPA_PLATFORMTHEME=qt6ct \
  quantum-files /tmp /home/liveuser > /tmp/qfix/files-gui.log 2>&1
FLRC=$?
FERR=$(grep -iE 'ReferenceError|TypeError|is not a type|Unable to assign|Cannot assign|SyntaxError|failed to load' /tmp/qfix/files-gui.log | head -3)
if [ "$FLRC" -eq 124 ] && [ -z "$FERR" ]; then
  ok "quantum-files 1.0.0-15 con 2 pestañas abre sin errores QML (8 s)"
else
  bad "quantum-files 1.0.0-15 rc=$FLRC errores=${FERR:-ninguno}"
fi

echo "== Quantum Shell 1.0.0-110: arranque limpio, carga perezosa y consumo =="
runuser -u liveuser -- env HOME=/home/liveuser XDG_RUNTIME_DIR=/run/user/1000 WAYLAND_DISPLAY=wayland-1 qs kill -c quantum >/dev/null 2>&1 || true
sleep 1
pkill -x qs 2>/dev/null || true
sleep 1
timeout 15 runuser -u liveuser -- env HOME=/home/liveuser USER=liveuser LOGNAME=liveuser \
  XDG_RUNTIME_DIR=/run/user/1000 WAYLAND_DISPLAY=wayland-1 DISPLAY=:1 \
  DBUS_SESSION_BUS_ADDRESS=unix:path=/run/user/1000/bus \
  XDG_SESSION_TYPE=wayland XDG_SESSION_DESKTOP=quantum QT_QPA_PLATFORMTHEME=qt6ct \
  QUANTUM_SOFTWARE_GL=1 QS_ICON_THEME=Papirus-Dark QSG_RENDER_LOOP=basic \
  qs -c quantum > /tmp/qfix/qs-new.log 2>&1
QRC=$?
pkill -x qs 2>/dev/null || true
sleep 1
QERR=$(grep -iE 'ReferenceError|TypeError|is not a type|Unable to assign|Cannot assign|failed to load component|QQmlApplicationEngine failed|No such file or directory' /tmp/qfix/qs-new.log | head -5)
if [ "$QRC" -eq 124 ] && [ -z "$QERR" ]; then
  ok "Quantum Shell 1.0.0-110 arranca 15 s sin errores QML graves"
else
  bad "Quantum Shell 1.0.0-110 rc=$QRC errores=${QERR:-ninguno}; log=$(grep -iE 'error|warning|failed' /tmp/qfix/qs-new.log | head -4 | tr '\n' ' ' | cut -c1-240)"
fi
curl -fsS -m 15 -X POST --data-binary @/tmp/qfix/qs-new.log "http://10.0.2.2:8000/upload?name=qs-new.log" >/dev/null 2>&1 || true
kill_qs_all(){
  runuser -u liveuser -- env HOME=/home/liveuser XDG_RUNTIME_DIR=/run/user/1000 WAYLAND_DISPLAY=wayland-1 \
    DBUS_SESSION_BUS_ADDRESS=unix:path=/run/user/1000/bus qs kill -c quantum >/dev/null 2>&1 || true
  sleep 1; pkill -x qs 2>/dev/null || true; sleep 1
}
start_shell_clean(){
  runuser -u liveuser -- env HOME=/home/liveuser USER=liveuser LOGNAME=liveuser \
    XDG_RUNTIME_DIR=/run/user/1000 WAYLAND_DISPLAY=wayland-1 DISPLAY=:1 \
    DBUS_SESSION_BUS_ADDRESS=unix:path=/run/user/1000/bus XDG_CURRENT_DESKTOP=Quantum \
    XDG_SESSION_DESKTOP=quantum XDG_SESSION_TYPE=wayland 'QT_QPA_PLATFORM=wayland;xcb' \
    QT_QPA_PLATFORMTHEME=qt6ct QT_WAYLAND_DISABLE_WINDOWDECORATION=1 \
    XCURSOR_THEME=default XCURSOR_SIZE=24 LANG=es_ES.UTF-8 \
    QUANTUM_SOFTWARE_GL=1 QS_ICON_THEME=Papirus-Dark QSG_RENDER_LOOP=basic \
    PATH=/usr/lib/quantum/bin:/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin \
    setsid -f /usr/bin/quantum-shell-start >/dev/null 2>&1
  for _ in $(seq 1 15); do pgrep -x qs >/dev/null && break; sleep 1; done
  sleep 12
}
# A/B controlado en las mismas condiciones: QML original 108 vs QML nuevo 110,
# ambos reiniciados con el mismo entorno de sesión (sin depender del arranque inicial).
kill_qs_all
tar -xf /tmp/qfix/base-shell.tar -C /
start_shell_clean
BASE_RSS=$(qs_rss); BASE_MEM=$(free -m | awk '/^Mem:/{print $3}'); BASE_N=$(pgrep -x qs | wc -l)
kill_qs_all
pacman -U --noconfirm /tmp/qfix/pkgs/quantum-shell-1.0.0-110-any.pkg.tar.zst > /tmp/qfix/pac-shell.log 2>&1
start_shell_clean
NEW_RSS=$(qs_rss); NEW_MEM=$(free -m | awk '/^Mem:/{print $3}'); NEW_N=$(pgrep -x qs | wc -l)
if [ "$BASE_N" -eq 1 ] && [ "$NEW_N" -eq 1 ] && pgrep -x wayfire >/dev/null; then
  ok "Quantum Shell 1.0.0-110 activo tras arranque limpio (1 proceso qs); Wayfire sigue activo"
else
  bad "tras arrancar el shell: qs base=$BASE_N nuevo=$NEW_N wayfire=$(pgrep -x wayfire | wc -l)"
fi
info "A/B en reposo (mismo reinicio): QML base 108 qs RSS=${BASE_RSS} kB (mem ${BASE_MEM} MB) -> QML nuevo 110 qs RSS=${NEW_RSS} kB (mem ${NEW_MEM} MB)"
if [ "$BASE_N" -eq 1 ] && [ "$NEW_N" -eq 1 ] && [ "$NEW_RSS" -gt 0 ] && [ "$BASE_RSS" -gt 0 ] && [ "$NEW_RSS" -lt "$BASE_RSS" ]; then
  ok "carga perezosa reduce el RSS en reposo de Quickshell: ${BASE_RSS} kB -> ${NEW_RSS} kB (-$((BASE_RSS - NEW_RSS)) kB)"
else
  bad "RSS en reposo no bajó en el A/B: base=${BASE_RSS} kB nuevo=${NEW_RSS} kB"
fi
# abrir/cerrar paneles perezosos vía IPC (deben cargarse y liberarse sin caer)
for act in launcher controlCenter dashboard wallpapers ai; do
  runuser -u liveuser -- env HOME=/home/liveuser XDG_RUNTIME_DIR=/run/user/1000 WAYLAND_DISPLAY=wayland-1 qs -c quantum ipc call shell "$act" >/dev/null 2>&1 || true
  sleep 1
  runuser -u liveuser -- env HOME=/home/liveuser XDG_RUNTIME_DIR=/run/user/1000 WAYLAND_DISPLAY=wayland-1 qs -c quantum ipc call shell "$act" >/dev/null 2>&1 || true
  sleep 1
done
if pgrep -x qs >/dev/null && pgrep -x wayfire >/dev/null; then
  ok "paneles perezosos (menú, centro de control, dashboard, fondos, Quarki) abren y cierran por IPC sin caer"
else
  bad "qs/wayfire cayeron tras abrir/cerrar paneles perezosos"
fi
sleep 1
QS_RSS_PANELS=$(qs_rss)
info "RSS de qs tras abrir/cerrar los paneles una vez: ${QS_RSS_PANELS} kB (no se exige que vuelva al nivel de reposo)"
printf 'qs_rss_base_restart_kb=%s\nqs_rss_new_restart_kb=%s\nqs_rss_after_panels_kb=%s\nmem_base_restart_mb=%s\nmem_new_restart_mb=%s\n' \
  "$BASE_RSS" "$NEW_RSS" "$QS_RSS_PANELS" "$BASE_MEM" "$NEW_MEM" > /tmp/qfix/metrics-vm.txt
curl -fsS -m 15 -X POST --data-binary @/tmp/qfix/metrics-vm.txt "http://10.0.2.2:8000/upload?name=metrics-vm.txt" >/dev/null 2>&1 || true
curl -fsS -m 15 -X POST --data-binary @/tmp/qfix/wf-nested.log "http://10.0.2.2:8000/upload?name=wayfire-nested.log" >/dev/null 2>&1 || true

echo "== Interacción real con ratón virtual (uinput): pestañas, resize y quantum-decor =="
# Wayfire no descarga los .so al recargar plugins (enable_so_unloading=false por defecto):
# reiniciar SDDM vuelve a lanzar la sesión con el plugin quantum-decor recién instalado.
OLD_WF=$(pgrep -x wayfire | head -1)
systemctl restart sddm
for _ in $(seq 1 60); do
  sleep 2
  NW=$(pgrep -x wayfire | head -1)
  if [ -n "$NW" ] && [ "$NW" != "$OLD_WF" ] && pgrep -x qs >/dev/null && [ -S /run/user/1000/wayfire-wayland-1-.socket ]; then break; fi
done
sleep 6
pkill -x quantum-files 2>/dev/null || true
curl -fsS -m 15 "$BASE/vm_interact_test.py" -o /tmp/qfix/vm_interact_test.py
runuser -u liveuser -- env HOME=/home/liveuser USER=liveuser LOGNAME=liveuser \
  XDG_RUNTIME_DIR=/run/user/1000 WAYLAND_DISPLAY=wayland-1 DISPLAY=:1 \
  DBUS_SESSION_BUS_ADDRESS=unix:path=/run/user/1000/bus \
  XDG_CURRENT_DESKTOP=Quantum XDG_SESSION_DESKTOP=quantum XDG_SESSION_TYPE=wayland \
  'QT_QPA_PLATFORM=wayland;xcb' QT_QPA_PLATFORMTHEME=qt6ct \
  WAYFIRE_SOCKET=/run/user/1000/wayfire-wayland-1-.socket \
  QUANTUM_SOFTWARE_GL=1 QS_ICON_THEME=Papirus-Dark \
  python3 /tmp/qfix/vm_interact_test.py > /tmp/qfix/interact.log 2>&1
IRC=$?
sed 's/^/    /' /tmp/qfix/interact.log
while IFS= read -r line; do
  case "$line" in
    "RESULT PASS "*) ok "${line#RESULT PASS }" ;;
    "RESULT FAIL "*) bad "${line#RESULT FAIL }" ;;
  esac
done < /tmp/qfix/interact.log
grep -q '^INTERACT_RESUMEN ' /tmp/qfix/interact.log || bad "prueba de interacción sin resumen (rc=$IRC)"

echo "INFO uptime: $(uptime | sed 's/^ *//')"
echo "RESUMEN_VM PASS=$PASS FAIL=$FAIL INFO=$INFO"
[ "$FAIL" -eq 0 ] && exit 0 || exit 1
