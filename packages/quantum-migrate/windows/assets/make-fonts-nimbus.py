#!/usr/bin/env python3
"""Fuentes del instalador con estilo Nimbus (se corre a mano, con fonttools + brotli):
Manrope 700/800 (títulos), JetBrains Mono 500 (números) e íconos de línea de Material Symbols Rounded
(sin relleno, como los íconos de línea de Nimbus). Inter ya viene de make-fonts.py.
Uso: python3 make-fonts-nimbus.py [carpeta-de-estilo-nimbus/fonts] [MaterialSymbolsRounded.ttf]"""
import sys
from fontTools.ttLib import TTFont
from fontTools.varLib import instancer
from fontTools import subset

FONTS = sys.argv[1] if len(sys.argv) > 1 else "/home/telmop/dev/GHE/estilo-nimbus/fonts"
SYM = sys.argv[2] if len(sys.argv) > 2 else "../../../quantum-shell/MaterialSymbolsRounded.ttf"
LATIN = list(range(0x20, 0x7F)) + list(range(0xA0, 0x180)) + [0x2013, 0x2014, 0x2018, 0x2019, 0x201C, 0x201D, 0x2022, 0x2026, 0x2192, 0x00B7]

ICONS = ["usb", "hard_drive", "check", "arrow_forward", "arrow_back", "lock", "shield", "memory", "download",
         "power_settings_new", "delete", "info", "warning", "desktop_windows", "close", "bolt", "schedule",
         "restart_alt", "verified_user", "storage", "folder", "computer", "wifi", "error", "progress_activity",
         "keyboard", "content_copy", "rocket_launch", "tune", "help"]

def sub(font, unicodes, out):
    o = subset.Options(); o.layout_features = ["*"]; o.name_IDs = ["*"]; o.notdef_outline = True; o.flavor = None
    s = subset.Subsetter(o); s.populate(unicodes=unicodes); s.subset(font); font.flavor = None; font.save(out); print(out)

for w, name in [(700, "Manrope-Bold.ttf"), (800, "Manrope-ExtraBold.ttf")]:
    sub(instancer.instantiateVariableFont(TTFont(f"{FONTS}/manrope.woff2"), {"wght": w}), LATIN, name)
sub(TTFont(f"{FONTS}/jbmono.woff2"), LATIN, "JBMono-Medium.ttf")

f = TTFont(SYM)
cmap = {g: cp for cp, g in f.getBestCmap().items()}
missing = [n for n in ICONS if n not in cmap]
if missing: print("faltan íconos:", missing)
cps = [cmap[n] for n in ICONS if n in cmap]
f = instancer.instantiateVariableFont(f, {"FILL": 0, "wght": 400, "GRAD": 0, "opsz": 24})
sub(f, cps, "IconsLine.ttf")
# códigos para nimbus.rs
print("\n".join(f'pub const {n.upper()}: &str = "\\u{{{cmap[n]:x}}}";' for n in ICONS if n in cmap))
