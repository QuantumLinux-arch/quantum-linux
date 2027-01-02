#!/usr/bin/env python3
"""Envuelve los textos en español de archivos QML con una función de traducción.

  wrap_qml.py --fn I18n.t  [--dry]  archivos.qml…

Un texto es «para personas» si tiene letras y (un espacio, una tilde/ñ/¿/¡, o empieza con mayúscula seguida de
minúsculas), y no parece un comando, ruta, color, ícono o identificador. Se salta según la propiedad o la línea."""
import re, sys
SKIP_PROPS = {"icon", "i", "color", "v", "id", "namespace", "WlrLayershell.namespace", "type", "target", "k", "key",
              "font.family", "role", "panel", "style", "when", "m", "s", "f", "pkg", "source", "path", "command", "config",
              "configDirectory", "objectName", "kind", "mood", "ref", "cmd", "sequence", "app", "fill", "c", "font", "family",
              "mode", "state", "name_id", "anchor", "wall", "img", "glyph", "symbol", "transition", "easing.type", "dir"}
SKIP_LINE = re.compile(r"execDetached|command\s*:|\[\s*\"(sh|bash|qs|quantum-|xdg-|pkexec|notify-send|gio|flatpak|systemctl|loginctl|wpctl|playerctl|nmcli|bluetoothctl|brightnessctl|grim|kitty)|"
                       r"Process\s*\{|console\.|import |pragma |Qt\.formatTime|Qt\.formatDate|toString\(|Qt\.locale\(\)|\.match\(|new RegExp|\.replace\(|"
                       r"\.startsWith\(|\.endsWith\(|\.includes\(|indexOf\(|Quickshell\.env\(|iconPath\(|shellDir|file://|IpcHandler|function \w+\(")
STR = re.compile(r'(?<![\w.])"((?:[^"\\]|\\.)*)"')
HUMAN_BAD = re.compile(r'[$/\\|`{}<>=]|--|&&|\.(desktop|json|svg|png|jpg|qml|py|sh|conf)\b|^#|^https?:|^[a-z0-9_.:-]+$|%\d')


def human(s: str) -> bool:
    if len(s) < 2 or not re.search(r"[A-Za-zÁÉÍÓÚáéíóúñÑ]", s):
        return False
    if HUMAN_BAD.search(s):
        return False
    return bool(" " in s.strip() or re.search(r"[áéíóúñÁÉÍÓÚÑ¿¡«»…]", s) or re.match(r"^[A-ZÁÉÍÓÚÑ][a-záéíóúñ]+", s))


def process(text: str, fn: str):
    out, found = [], []
    for line in text.split("\n"):
        st = line.strip()
        if st.startswith("//") or SKIP_LINE.search(line):
            out.append(line); continue
        m = re.match(r"\s*(?:readonly\s+)?(?:property\s+\w+\s+)?([\w.]+)\s*:", line)
        prop = m.group(1) if m else ""
        if prop in SKIP_PROPS:
            out.append(line); continue

        def rep(mo):
            s = mo.group(1)
            start = mo.start()
            before = line[:start]
            # ya envuelto, clave de objeto JS ({ clave: …}) o comparación
            if re.search(re.escape(fn) + r"\(\s*$", before) or re.search(r"(===|!==|==|!=)\s*$", before) or (re.match(r"\s*:", line[mo.end():]) and re.search(r"[{,]\s*$", before)):
                return mo.group(0)
            # propiedad de objeto saltable dentro de la línea:  { i: "…", t: "…" }
            k = re.search(r"([\w.]+)\s*:\s*$", before)
            if k and k.group(1) in SKIP_PROPS:
                return mo.group(0)
            after = line[mo.end():]
            if re.match(r"\s*(===|!==|==|!=)", after):
                return mo.group(0)
            if not human(s.replace('\\"', '"')):
                return mo.group(0)
            found.append(s)
            return f'{fn}("{s}")'
        out.append(STR.sub(rep, line))
    return "\n".join(out), found


if __name__ == "__main__":
    args = sys.argv[1:]
    fn = args[args.index("--fn") + 1]; args = [a for i, a in enumerate(args) if a != "--fn" and (i == 0 or args[i - 1] != "--fn")]
    dry = "--dry" in args; args = [a for a in args if a != "--dry"]
    total = 0
    for p in args:
        src = open(p).read()
        new, found = process(src, fn)
        total += len(found)
        if dry:
            for s in found: print(f"{p}: {s}")
        elif new != src:
            open(p, "w").write(new)
    print(f"# {total} textos", file=sys.stderr)
