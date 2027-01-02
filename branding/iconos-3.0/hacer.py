#!/usr/bin/env python3
# Íconos 3.0 de las apps de Quantum: objetos con volumen (estilo Fluent), sin placa común.
# Uso: python3 hacer.py   → svg/<nombre>.svg  (256x256)
import os
D = os.path.join(os.path.dirname(os.path.abspath(__file__)), "svg")
os.makedirs(D, exist_ok=True)

def lg(i, stops, x1=0, y1=0, x2=0, y2=1):
    s = "".join(f'<stop offset="{o}" stop-color="{c}"{f" stop-opacity=\"{a}\"" if a is not None else ""}/>' for o, c, *r in stops for a in [r[0] if r else None])
    return f'<linearGradient id="{i}" x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}">{s}</linearGradient>'
def rg(i, stops, cx=.5, cy=.5, r=.5, fx=None, fy=None):
    s = "".join(f'<stop offset="{o}" stop-color="{c}"{f" stop-opacity=\"{a}\"" if a is not None else ""}/>' for o, c, *r2 in stops for a in [r2[0] if r2 else None])
    return f'<radialGradient id="{i}" cx="{cx}" cy="{cy}" r="{r}" fx="{fx if fx is not None else cx}" fy="{fy if fy is not None else cy}">{s}</radialGradient>'

COMUN = (lg("sheen", [(0, "#fff", .55), (.45, "#fff", .08), (1, "#fff", 0)])
         + '<filter id="blur8" x="-50%" y="-50%" width="200%" height="200%"><feGaussianBlur stdDeviation="8"/></filter>'
         + '<filter id="blur4" x="-50%" y="-50%" width="200%" height="200%"><feGaussianBlur stdDeviation="4"/></filter>'
         + '<filter id="blur14" x="-80%" y="-80%" width="260%" height="260%"><feGaussianBlur stdDeviation="14"/></filter>')

def suelo(cx=128, cy=226, rx=72, ry=9, a=.38):
    return f'<ellipse cx="{cx}" cy="{cy}" rx="{rx}" ry="{ry}" fill="#000" opacity="{a}" filter="url(#blur8)"/>'
def sombra(d, dy=10, a=.35):
    # sombra suave de la forma, desplazada hacia abajo
    return f'<path d="{d}" transform="translate(0 {dy})" fill="#0a0620" opacity="{a}" filter="url(#blur8)"/>'
def brillo(d):
    return f'<path d="{d}" fill="url(#sheen)"/>'
def borde(d, a=.5, w=2):
    return f'<path d="{d}" fill="none" stroke="#fff" stroke-opacity="{a}" stroke-width="{w}"/>'

ICONOS = {}

# ---------------------------------------------------------------- Centro Quantum: el átomo
def centro():
    defs = (lg("c_orb", [(0, "#7fe6ff"), (.5, "#6A5CFF"), (1, "#B14DFF")], 0, 0, 1, 1)
            + rg("c_nuc", [(0, "#ffffff"), (.22, "#a8f0ff"), (.6, "#6A5CFF"), (1, "#2b1680")], .5, .5, .5, .36, .3)
            + rg("c_e", [(0, "#ffffff"), (.45, "#c9f6ff"), (1, "#4FD8FF")], .5, .5, .5, .38, .32)
            + rg("c_glow", [(0, "#6A5CFF", .55), (1, "#6A5CFF", 0)]))
    orb = ""
    for ang in (0, 60, -60):
        orb += (f'<g transform="rotate({ang} 128 128)">'
                f'<ellipse cx="128" cy="128" rx="102" ry="36" fill="none" stroke="#120a3a" stroke-opacity=".35" stroke-width="15" transform="translate(0 4)" filter="url(#blur4)"/>'
                f'<ellipse cx="128" cy="128" rx="102" ry="36" fill="none" stroke="url(#c_orb)" stroke-width="13"/>'
                f'<ellipse cx="128" cy="126" rx="102" ry="34" fill="none" stroke="#fff" stroke-opacity=".45" stroke-width="3"/></g>')
    e = ""
    import math
    for ang, t in ((0, 0), (60, 2.2), (-60, 4.1)):
        x, y = 128 + 102 * math.cos(t), 128 + 36 * math.sin(t)
        a = math.radians(ang); X = 128 + (x - 128) * math.cos(a) - (y - 128) * math.sin(a); Y = 128 + (x - 128) * math.sin(a) + (y - 128) * math.cos(a)
        e += f'<circle cx="{X:.1f}" cy="{Y:.1f}" r="20" fill="#4FD8FF" opacity=".5" filter="url(#blur4)"/><circle cx="{X:.1f}" cy="{Y:.1f}" r="11" fill="url(#c_e)"/>'
    body = (suelo(rx=80) + '<circle cx="128" cy="128" r="70" fill="url(#c_glow)"/>' + orb
            + '<circle cx="128" cy="134" r="36" fill="#0a0620" opacity=".4" filter="url(#blur4)"/>'
            + '<circle cx="128" cy="128" r="34" fill="url(#c_nuc)"/>'
            + '<ellipse cx="117" cy="113" rx="13" ry="8" fill="#fff" opacity=".7" transform="rotate(-30 117 113)"/>' + e)
    return defs, body
ICONOS["quantum-center"] = centro

# ---------------------------------------------------------------- Quantum Store: la bolsa
def store():
    defs = (lg("s_b", [(0, "#4FD8FF"), (.5, "#6A5CFF"), (1, "#B14DFF")], 0, 0, 1, 1)
            + lg("s_h", [(0, "#f2f4ff"), (1, "#a9b2ff")], 0, 0, 0, 1)
            + lg("s_top", [(0, "#000", .28), (1, "#000", 0)], 0, 0, 0, 1))
    bag = "M52 92 Q52 80 64 80 H192 Q204 80 204 92 L214 206 Q215 222 199 222 H57 Q41 222 42 206 Z"
    body = (suelo(rx=82) + sombra(bag)
            + '<path d="M92 104 V78 Q92 40 128 40 Q164 40 164 78 V104" fill="none" stroke="#1b1450" stroke-opacity=".35" stroke-width="16" stroke-linecap="round" transform="translate(0 3)" filter="url(#blur4)"/>'
            + '<path d="M92 104 V78 Q92 40 128 40 Q164 40 164 78 V104" fill="none" stroke="url(#s_h)" stroke-width="13" stroke-linecap="round"/>'
            + f'<path d="{bag}" fill="url(#s_b)"/>'
            + '<path d="M52 92 Q52 80 64 80 H192 Q204 80 204 92 L205.5 110 H50.5 Z" fill="url(#s_top)"/>'
            + '<circle cx="92" cy="104" r="7" fill="#1b1450" opacity=".55"/><circle cx="164" cy="104" r="7" fill="#1b1450" opacity=".55"/>'
            + brillo(bag) + borde(bag, .35)
            + '<g transform="translate(0 6)" opacity=".3" filter="url(#blur4)"><path d="M128 124 V176 M106 156 L128 178 L150 156 M100 194 H156" fill="none" stroke="#120a3a" stroke-width="14" stroke-linecap="round" stroke-linejoin="round"/></g>'
            + '<path d="M128 124 V176 M106 156 L128 178 L150 156 M100 194 H156" fill="none" stroke="#fff" stroke-width="13" stroke-linecap="round" stroke-linejoin="round"/>')
    return defs, body
ICONOS["quantum-store"] = store

# ---------------------------------------------------------------- Fotón: el control
def foton():
    defs = (lg("f_b", [(0, "#d27bff"), (.45, "#8a5cff"), (1, "#3d2aa8")], 0, 0, 0, 1)
            + rg("f_btn", [(0, "#fff"), (1, "#dfe4ff")], .5, .5, .5, .35, .3))
    pad = ("M74 84 C58 84 48 96 46 112 L32 178 C26 206 54 220 74 200 L94 178 H162 L182 200 C202 220 230 206 224 178 "
           "L210 112 C208 96 198 84 182 84 Z")
    btn = ""
    for (x, y, c) in ((176, 108, "#4FD8FF"), (196, 128, "#ff6fae"), (156, 128, "#ffd43b"), (176, 148, "#7dffb2")):
        btn += f'<circle cx="{x}" cy="{y+2}" r="10" fill="#1a0e4a" opacity=".45"/><circle cx="{x}" cy="{y}" r="9.5" fill="{c}"/><circle cx="{x-3}" cy="{y-3}" r="3.5" fill="#fff" opacity=".6"/>'
    body = (suelo(rx=92) + sombra(pad)
            + f'<path d="{pad}" fill="url(#f_b)"/>' + brillo(pad) + borde(pad, .35)
            + '<g fill="#1a0e4a" opacity=".45" transform="translate(0 2)"><rect x="66" y="120" width="44" height="16" rx="5"/><rect x="80" y="106" width="16" height="44" rx="5"/></g>'
            + '<g fill="url(#f_btn)"><rect x="66" y="118" width="44" height="16" rx="5"/><rect x="80" y="104" width="16" height="44" rx="5"/></g>'
            + btn
            + '<circle cx="104" cy="170" r="14" fill="#1a0e4a" opacity=".5"/><circle cx="152" cy="170" r="14" fill="#1a0e4a" opacity=".5"/>'
            + '<circle cx="104" cy="168" r="11" fill="#2a1a6e"/><circle cx="152" cy="168" r="11" fill="#2a1a6e"/>'
            + '<circle cx="128" cy="104" r="6" fill="#fff" opacity=".9"/><circle cx="128" cy="104" r="14" fill="#fff" opacity=".35" filter="url(#blur4)"/>')
    return defs, body
ICONOS["foton"] = foton

# ---------------------------------------------------------------- Shade: la estrella de cuatro puntas
def shade():
    defs = (lg("sh_b", [(0, "#ffffff"), (.35, "#d7d0ff"), (.75, "#8b6cff"), (1, "#5a37d6")], 0, 0, 1, 1)
            + rg("sh_g", [(0, "#8b6cff", .45), (.5, "#8b6cff", .12), (1, "#8b6cff", 0)]))
    st = "M128 26 Q141 115 230 128 Q141 141 128 230 Q115 141 26 128 Q115 115 128 26 Z"
    s2 = "M196 46 Q199 66 218 69 Q199 72 196 92 Q193 72 174 69 Q193 66 196 46 Z"
    body = ('<circle cx="128" cy="128" r="74" fill="url(#sh_g)"/>' + suelo(rx=60, a=.3) + sombra(st, 8, .4)
            + f'<path d="{st}" fill="url(#sh_b)"/>'
            + '<path d="M128 128 L128 26 Q141 115 230 128 Z" fill="#fff" opacity=".42"/>'
            + '<path d="M128 128 L128 230 Q115 141 26 128 Z" fill="#2a1270" opacity=".32"/>'
            + '<path d="M128 128 L230 128 Q141 141 128 230 Z" fill="#2a1270" opacity=".14"/>'
            + borde(st, .4, 1.5)
            + f'<path d="{s2}" fill="url(#sh_b)"/><path d="M196 69 L196 46 Q199 66 218 69 Z" fill="#fff" opacity=".5"/>')
    return defs, body
ICONOS["quantum-shade"] = shade

# ---------------------------------------------------------------- Archivos: la carpeta
def archivos():
    defs = (lg("a_back", [(0, "#f2b53a"), (1, "#c98410")], 0, 0, 0, 1)
            + lg("a_front", [(0, "#ffdc6e"), (.5, "#ffc42e"), (1, "#f0a20a")], 0, 0, 0, 1))
    back = "M38 72 Q38 56 54 56 H100 Q108 56 113 62 L124 74 H202 Q218 74 218 90 V196 H38 Z"
    front = "M30 112 Q30 98 44 98 H212 Q226 98 226 112 L218 198 Q216 212 202 212 H54 Q40 212 38 198 Z"
    body = (suelo(rx=96) + f'<path d="{back}" fill="url(#a_back)"/>'
            + '<rect x="56" y="80" width="144" height="80" rx="6" fill="#e9eef8" transform="rotate(-4 128 120)"/>'
            + '<rect x="62" y="86" width="140" height="80" rx="6" fill="#fff" transform="rotate(3 128 120)"/>'
            + sombra(front, 4, .3) + f'<path d="{front}" fill="url(#a_front)"/>' + brillo(front)
            + '<path d="M44 99 H212" stroke="#fff" stroke-opacity=".8" stroke-width="2.5" stroke-linecap="round"/>' + borde(front, .3))
    return defs, body
ICONOS["quantum-files"] = archivos

# ---------------------------------------------------------------- Ayuda y sugerencias: la burbuja
def ayuda():
    defs = lg("ay_b", [(0, "#62e4ff"), (.55, "#4b8dff"), (1, "#5b4dff")], 0, 0, 1, 1)
    bub = ("M80 40 H176 Q220 40 220 84 V136 Q220 180 176 180 H118 L72 216 Q64 222 66 212 L74 180 "
           "Q36 176 36 136 V84 Q36 40 80 40 Z")
    q = "M102 96 Q102 70 128 70 Q154 70 154 94 Q154 110 138 118 Q128 123 128 136"
    body = (suelo(rx=78) + sombra(bub) + f'<path d="{bub}" fill="url(#ay_b)"/>' + brillo(bub) + borde(bub, .4)
            + f'<path d="{q}" fill="none" stroke="#10206a" stroke-opacity=".3" stroke-width="17" stroke-linecap="round" transform="translate(0 4)" filter="url(#blur4)"/>'
            + f'<path d="{q}" fill="none" stroke="#fff" stroke-width="16" stroke-linecap="round"/>'
            + '<circle cx="128" cy="160" r="10.5" fill="#fff"/>')
    return defs, body
ICONOS["quantum-ayuda"] = ayuda

# ---------------------------------------------------------------- Cronos: reloj con flecha hacia atrás
def cronos():
    defs = (lg("cr_r", [(0, "#4FD8FF"), (.5, "#6A5CFF"), (1, "#B14DFF")], 0, 0, 1, 1)
            + rg("cr_f", [(0, "#ffffff"), (.8, "#eeeaff"), (1, "#cfc7ff")], .5, .5, .5, .4, .35))
    ticks = "".join(f'<rect x="125" y="{y}" width="6" height="14" rx="3" fill="#3b2f7a" transform="rotate({a} 128 128)"/>' for a, y in ((0, 72), (90, 72), (180, 72), (270, 72)))
    body = (suelo(rx=78)
            + '<circle cx="128" cy="138" r="90" fill="#0a0620" opacity=".35" filter="url(#blur8)"/>'
            + '<circle cx="128" cy="128" r="84" fill="none" stroke="url(#cr_r)" stroke-width="22" stroke-dasharray="470 58" transform="rotate(-150 128 128)" stroke-linecap="round"/>'
            + '<circle cx="128" cy="128" r="84" fill="none" stroke="#fff" stroke-opacity=".35" stroke-width="3" stroke-dasharray="470 58" transform="rotate(-150 128 128)"/>'
            + '<path d="M36 72 L74 92 L44 112 Z" fill="url(#cr_r)" stroke="url(#cr_r)" stroke-width="6" stroke-linejoin="round"/>'
            + '<circle cx="128" cy="128" r="64" fill="url(#cr_f)"/>' + ticks
            + '<path d="M128 128 V90 M128 128 L158 146" stroke="#2b2160" stroke-width="10" stroke-linecap="round"/>'
            + '<circle cx="128" cy="128" r="9" fill="#6A5CFF"/><circle cx="128" cy="128" r="4" fill="#fff"/>')
    return defs, body
ICONOS["quantum-cronos"] = cronos

# ---------------------------------------------------------------- Drivers: el chip
def drivers():
    defs = (lg("d_b", [(0, "#3a4763"), (1, "#141a2b")], 0, 0, 0, 1)
            + lg("d_die", [(0, "#4FD8FF"), (1, "#6A5CFF")], 0, 0, 1, 1)
            + lg("d_pin", [(0, "#ffe7a3"), (1, "#d9a03a")], 0, 0, 0, 1))
    pins = ""
    for k in range(4):
        o = 84 + k * 29
        pins += (f'<rect x="{o-6}" y="40" width="12" height="26" rx="4" fill="url(#d_pin)"/><rect x="{o-6}" y="190" width="12" height="26" rx="4" fill="url(#d_pin)"/>'
                 f'<rect x="40" y="{o-6}" width="26" height="12" rx="4" fill="url(#d_pin)"/><rect x="190" y="{o-6}" width="26" height="12" rx="4" fill="url(#d_pin)"/>')
    chip = "M78 56 H178 Q200 56 200 78 V178 Q200 200 178 200 H78 Q56 200 56 178 V78 Q56 56 78 56 Z"
    body = (suelo(rx=80) + pins + sombra(chip, 6) + f'<path d="{chip}" fill="url(#d_b)"/>' + brillo(chip) + borde(chip, .25)
            + '<rect x="82" y="82" width="92" height="92" rx="14" fill="url(#d_die)"/>'
            + '<rect x="82" y="82" width="92" height="92" rx="14" fill="url(#sheen)"/>'
            + '<path d="M136 92 L104 134 H126 L118 166 L152 120 H130 Z" fill="#fff" stroke="#fff" stroke-width="3" stroke-linejoin="round"/>')
    return defs, body
ICONOS["quantum-drivers"] = drivers

# ---------------------------------------------------------------- Andrómeda: planeta verde con anillo
def andromeda():
    defs = (rg("an_p", [(0, "#d4ffe8"), (.3, "#5ef0a8"), (.75, "#13a874"), (1, "#0a5a45")], .5, .5, .5, .36, .3)
            + lg("an_r", [(0, "#ffffff"), (.5, "#a6ffd6"), (1, "#3dd6c4")], 0, 0, 1, 0))
    ring = '<ellipse cx="128" cy="128" rx="108" ry="30" fill="none" stroke="url(#an_r)" stroke-width="11"/>'
    body = ('<defs><clipPath id="an_back"><rect x="0" y="0" width="256" height="128"/></clipPath>'
            '<clipPath id="an_front"><rect x="0" y="128" width="256" height="128"/></clipPath></defs>'
            + suelo(rx=70)
            + f'<g transform="rotate(-18 128 128)"><g clip-path="url(#an_back)" opacity=".85">{ring}</g></g>'
            + '<circle cx="128" cy="136" r="64" fill="#0a0620" opacity=".35" filter="url(#blur8)"/>'
            + '<circle cx="128" cy="128" r="62" fill="url(#an_p)"/>'
            + '<path d="M80 120 Q128 100 176 128" fill="none" stroke="#0a5a45" stroke-opacity=".25" stroke-width="10" stroke-linecap="round"/>'
            + f'<g transform="rotate(-18 128 128)"><g clip-path="url(#an_front)">{ring}</g></g>'
            + '<path d="M206 46 Q208 58 220 60 Q208 62 206 74 Q204 62 192 60 Q204 58 206 46 Z" fill="#fff"/>'
            + '<circle cx="52" cy="198" r="4" fill="#fff" opacity=".8"/>')
    return defs, body
ICONOS["andromeda"] = andromeda

# ---------------------------------------------------------------- Quantum Link: PC y celular
def link():
    defs = (lg("l_bz", [(0, "#39415a"), (1, "#141927")], 0, 0, 0, 1)
            + lg("l_s1", [(0, "#4FD8FF"), (1, "#6A5CFF")], 0, 0, 1, 1)
            + lg("l_s2", [(0, "#B14DFF"), (1, "#6A5CFF")], 0, 0, 1, 1))
    mon = "M48 50 H184 Q196 50 196 62 V152 Q196 164 184 164 H48 Q36 164 36 152 V62 Q36 50 48 50 Z"
    ph = "M160 92 H206 Q220 92 220 106 V206 Q220 220 206 220 H160 Q146 220 146 206 V106 Q146 92 160 92 Z"
    body = (suelo(rx=90)
            + '<path d="M100 164 L92 196 H140 L132 164 Z" fill="#2a3044"/><rect x="74" y="194" width="84" height="10" rx="5" fill="#39415a"/>'
            + sombra(mon, 6) + f'<path d="{mon}" fill="url(#l_bz)"/><rect x="46" y="60" width="140" height="94" rx="6" fill="url(#l_s1)"/>'
            + '<rect x="46" y="60" width="140" height="94" rx="6" fill="url(#sheen)"/>' + borde(mon, .2)
            + sombra(ph, 6, .45) + f'<path d="{ph}" fill="url(#l_bz)"/><rect x="154" y="102" width="58" height="108" rx="8" fill="url(#l_s2)"/>'
            + '<rect x="154" y="102" width="58" height="108" rx="8" fill="url(#sheen)"/><rect x="172" y="97" width="22" height="4" rx="2" fill="#0b0f1a"/>' + borde(ph, .25)
            + '<path d="M70 108 Q100 80 130 108" fill="none" stroke="#fff" stroke-opacity=".9" stroke-width="7" stroke-linecap="round"/>'
            + '<path d="M84 122 Q100 108 116 122" fill="none" stroke="#fff" stroke-opacity=".9" stroke-width="7" stroke-linecap="round"/>'
            + '<circle cx="100" cy="134" r="6" fill="#fff"/>')
    return defs, body
ICONOS["quantum-link"] = link

# ---------------------------------------------------------------- Pasar desde Windows: caja de mudanza
def migrate():
    defs = (lg("m_f", [(0, "#e8b27a"), (1, "#b8783c")], 0, 0, 0, 1)
            + lg("m_l", [(0, "#f6cf9b"), (1, "#d99a5a")], 0, 0, 0, 1)
            + lg("m_ar", [(0, "#4FD8FF"), (1, "#6A5CFF")], 0, 0, 0, 1))
    front = "M52 118 H204 V206 Q204 216 194 216 H62 Q52 216 52 206 Z"
    body = (suelo(rx=86)
            + '<path d="M52 118 L30 92 H104 L128 118 Z" fill="url(#m_l)"/><path d="M204 118 L226 92 H152 L128 118 Z" fill="url(#m_l)"/>'
            + '<path d="M52 118 H204 L196 108 H60 Z" fill="#7a4a1e" opacity=".5"/>'
            + sombra(front, 4, .3) + f'<path d="{front}" fill="url(#m_f)"/>' + brillo(front)
            + '<rect x="96" y="150" width="64" height="44" rx="8" fill="#fff" opacity=".92"/>'
            + '<g fill="#3d7bff"><rect x="114" y="158" width="13" height="13" rx="2"/><rect x="130" y="158" width="13" height="13" rx="2"/>'
            + '<rect x="114" y="174" width="13" height="13" rx="2"/><rect x="130" y="174" width="13" height="13" rx="2"/></g>'
            + '<g transform="translate(0 6)" opacity=".35" filter="url(#blur4)"><path d="M116 24 H140 V82 H160 L128 122 L96 82 H116 Z" fill="#120a3a"/></g>'
            + '<path d="M116 24 H140 V82 H160 L128 122 L96 82 H116 Z" fill="url(#m_ar)" stroke="#fff" stroke-opacity=".6" stroke-width="2" stroke-linejoin="round"/>'
            + '<path d="M116 24 H140 V82 H160 L128 122 L96 82 H116 Z" fill="url(#sheen)"/>')
    return defs, body
ICONOS["quantum-migrate"] = migrate

# ---------------------------------------------------------------- Personalizar: paleta y pincel
def personalizar():
    defs = (lg("p_b", [(0, "#ffffff"), (1, "#dcd6f5")], 0, 0, 1, 1)
            + lg("p_h", [(0, "#8a5cff"), (1, "#4b2bb8")], 0, 0, 1, 1)
            + lg("p_fe", [(0, "#f3f5fb"), (1, "#9aa3b8")], 0, 0, 1, 0))
    pal = ("M128 38 C192 38 230 82 226 132 C223 168 192 170 174 162 C156 154 144 172 154 192 C166 214 142 224 116 222 "
           "C62 218 30 180 30 130 C30 78 70 38 128 38 Z")
    dots = ""
    for x, y, c1, c2 in ((84, 98, "#8ff0ff", "#2bb7e0"), (128, 76, "#b9a8ff", "#6A5CFF"), (174, 96, "#ff9ccf", "#e0407e"), (72, 146, "#ffe58a", "#f0a20a")):
        dots += (f'<radialGradient id="p_{x}" cx=".38" cy=".34" r=".7"><stop offset="0" stop-color="{c1}"/><stop offset="1" stop-color="{c2}"/></radialGradient>'
                 f'<circle cx="{x}" cy="{y+2}" r="17" fill="#2a2060" opacity=".25"/><circle cx="{x}" cy="{y}" r="16" fill="url(#p_{x})"/>')
    body = (suelo(rx=92) + sombra(pal, 8) + f'<path d="{pal}" fill="url(#p_b)"/>' + borde(pal, .8, 1.5) + dots
            + '<g transform="rotate(40 170 170)"><rect x="160" y="70" width="20" height="96" rx="10" fill="#0a0620" opacity=".3" filter="url(#blur4)" transform="translate(6 6)"/>'
            + '<rect x="160" y="128" width="20" height="104" rx="10" fill="url(#p_h)"/><rect x="158" y="108" width="24" height="26" rx="4" fill="url(#p_fe)"/>'
            + '<path d="M160 110 Q160 76 170 60 Q180 76 180 110 Z" fill="#6A5CFF"/><path d="M164 106 Q164 80 170 66 Q172 82 172 106 Z" fill="#fff" opacity=".35"/></g>')
    return defs, body
ICONOS["quantum-personalize"] = personalizar

# ---------------------------------------------------------------- Quantum Salud: escudo con pulso
def salud():
    defs = lg("sa_b", [(0, "#5ef0a8"), (.5, "#14b8a6"), (1, "#0b7285")], 0, 0, 1, 1)
    sh = "M128 30 L206 58 Q212 60 212 67 V122 C212 172 178 206 131 225 Q128 226 125 225 C78 206 44 172 44 122 V67 Q44 60 50 58 Z"
    pulse = "M70 132 H102 L116 102 L136 164 L150 120 L160 132 H188"
    body = (suelo(rx=74) + sombra(sh) + f'<path d="{sh}" fill="url(#sa_b)"/>' + brillo(sh) + borde(sh, .4)
            + f'<path d="{pulse}" fill="none" stroke="#063b45" stroke-opacity=".35" stroke-width="14" stroke-linecap="round" stroke-linejoin="round" transform="translate(0 4)" filter="url(#blur4)"/>'
            + f'<path d="{pulse}" fill="none" stroke="#fff" stroke-width="12" stroke-linecap="round" stroke-linejoin="round"/>')
    return defs, body
ICONOS["quantum-salud"] = salud

# ---------------------------------------------------------------- Actualizaciones: esfera con flechas que giran
def actualizaciones():
    import math
    defs = (rg("ac_b", [(0, "#a8f0ff"), (.35, "#4FD8FF"), (.75, "#6A5CFF"), (1, "#3a1f9e")], .5, .5, .55, .38, .3)
            + rg("ac_glow", [(0, "#4FD8FF", .5), (1, "#4FD8FF", 0)]))
    R, r = 82, 44
    def flecha(a0, a1):
        # arco de a0 a a1 (grados, sentido horario) con punta de flecha al final
        p = lambda a, rr=r: (128 + rr * math.cos(math.radians(a)), 128 + rr * math.sin(math.radians(a)))
        x0, y0 = p(a0); x1, y1 = p(a1)
        arco = f'M{x0:.1f} {y0:.1f} A{r} {r} 0 0 1 {x1:.1f} {y1:.1f}'
        # punta: triángulo tangente al final del arco
        t = math.radians(a1 + 90); n = math.radians(a1)
        hx, hy = x1 + math.cos(t) * 16, y1 + math.sin(t) * 16
        ax, ay = x1 + math.cos(n) * 15, y1 + math.sin(n) * 15
        bx, by = x1 - math.cos(n) * 15, y1 - math.sin(n) * 15
        punta = f'M{ax:.1f} {ay:.1f} L{hx:.1f} {hy:.1f} L{bx:.1f} {by:.1f} Z'
        return arco, punta
    a1, p1 = flecha(200, 330)
    a2, p2 = flecha(20, 150)
    glifo = (f'<path d="{a1}" fill="none" stroke="WHITE" stroke-width="15" stroke-linecap="round"/><path d="{p1}" fill="WHITE" stroke="WHITE" stroke-width="5" stroke-linejoin="round"/>'
             f'<path d="{a2}" fill="none" stroke="WHITE" stroke-width="15" stroke-linecap="round"/><path d="{p2}" fill="WHITE" stroke="WHITE" stroke-width="5" stroke-linejoin="round"/>')
    esfera = f'M{128 - R} 128 A{R} {R} 0 1 1 {128 + R} 128 A{R} {R} 0 1 1 {128 - R} 128 Z'
    body = (suelo(rx=74) + '<circle cx="128" cy="128" r="112" fill="url(#ac_glow)"/>'
            + sombra(esfera) + f'<path d="{esfera}" fill="url(#ac_b)"/>' + brillo(esfera) + borde(esfera, .45)
            + f'<g transform="translate(0 4)" opacity=".35" filter="url(#blur4)">{glifo.replace("WHITE", "#1b0f5c")}</g>'
            + glifo.replace("WHITE", "#ffffff")
            + '<path d="M196 44 Q198 58 212 60 Q198 62 196 76 Q194 62 180 60 Q194 58 196 44 Z" fill="#5CE1B9"/>')
    return defs, body
ICONOS["quantum-actualizaciones"] = actualizaciones

for nombre, f in ICONOS.items():
    defs, body = f()
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" width="256" height="256" viewBox="0 0 256 256">'
           f'<defs>{COMUN}{defs}</defs>{body}</svg>')
    open(os.path.join(D, nombre + ".svg"), "w").write(svg)
print(len(ICONOS), "íconos en", D)
