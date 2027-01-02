#!/usr/bin/env python3
"""Junta todos los textos traducibles de Quantum y actualiza los catálogos.

  scripts/i18n/extract.py            → actualiza packages/quantum-settings/files/i18n/<idioma>.json
                                       (agrega las frases nuevas vacías, quita las que ya no existen)
                                       y genera el i18n.js del instalador
  scripts/i18n/extract.py --missing en   → lista las frases sin traducir de ese idioma

Para traducir a un idioma nuevo: copia en.json a <código>.json (por ejemplo pt.json) y traduce los valores."""
import ast, glob, json, os, re, sys
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
P = os.path.join(ROOT, "packages")
CAT = os.path.join(P, "quantum-settings/files/i18n")
QML_CALL = re.compile(r'\b(?:I18n|tr|T)\.t\(\s*"((?:[^"\\]|\\.)*)"\s*\)')


def qml_strings(path):
    out = []
    for m in QML_CALL.finditer(open(path).read()):
        try:
            out.append(json.loads('"' + m.group(1) + '"'))
        except ValueError:
            out.append(m.group(1))
    return out


def py_strings(path):
    out = []
    for n in ast.walk(ast.parse(open(path).read())):
        if isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and n.func.id == "_" and n.args \
                and isinstance(n.args[0], ast.Constant) and isinstance(n.args[0].value, str):
            out.append(n.args[0].value)
    return out


def collect():
    found, installer = {}, set()
    for f in glob.glob(P + "/**/*.qml", recursive=True):
        if "/aur/" in f: continue
        for s in qml_strings(f):
            found.setdefault(s, f)
            if "calamares" in f: installer.add(s)
    for f in glob.glob(P + "/**/*.py", recursive=True):
        if "/aur/" in f or "__pycache__" in f: continue
        try:
            for s in py_strings(f): found.setdefault(s, f)
        except SyntaxError:
            pass
    return found, installer


def main():
    found, installer = collect()
    os.makedirs(CAT, exist_ok=True)
    langs = [os.path.basename(f)[:-5] for f in glob.glob(CAT + "/*.json")] or ["en"]
    if "--missing" in sys.argv:
        lang = sys.argv[sys.argv.index("--missing") + 1]
        cat = json.load(open(f"{CAT}/{lang}.json"))
        for s in sorted(found):
            if not cat.get(s): print(json.dumps(s, ensure_ascii=False))
        return
    for lang in langs:
        path = f"{CAT}/{lang}.json"
        old = json.load(open(path)) if os.path.exists(path) else {}
        new = {s: old.get(s, "") for s in sorted(found)}
        json.dump(new, open(path, "w"), ensure_ascii=False, indent=1, sort_keys=True)
        done = sum(1 for v in new.values() if v)
        print(f"{lang}: {done}/{len(new)} traducidas")
    # instalador (Calamares no lee archivos: el diccionario va dentro del JS)
    js = os.path.join(P, "quantum-calamares-config/files/branding/quantum/i18n.js")
    cats = {l: {s: v for s, v in json.load(open(f"{CAT}/{l}.json")).items() if s in installer and v} for l in langs}
    with open(js, "w") as f:
        f.write(".pragma library\n// Generado por scripts/i18n/extract.py: no editar a mano.\n")
        f.write("var catalogs = " + json.dumps(cats, ensure_ascii=False) + ";\n")
        f.write("function lang() { var n = (Qt.uiLanguage || Qt.locale().name || \"es\"); return n.substring(0, 2); }\n")
        f.write("function t(s) { var l = lang(); if (l === \"es\") return s; var c = catalogs[l] || catalogs[\"en\"] || {}; return c[s] || s; }\n")


if __name__ == "__main__":
    main()
