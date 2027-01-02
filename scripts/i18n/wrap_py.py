#!/usr/bin/env python3
"""Envuelve los textos en español de archivos Python con _() (de quantum_i18n).

  wrap_py.py [--dry] archivos.py…

Usa el AST: solo cadenas «para personas» (ver wrap_qml.human), no docstrings, claves de diccionario,
comparaciones, índices ni argumentos de comandos/rutas/expresiones regulares. Los f-strings se vuelven
_("Texto {0} más").format(expr). Agrega el import si hace falta."""
import ast, re, sys
sys.path.insert(0, __file__.rsplit("/", 1)[0])
from wrap_qml import human

SKIP_CALLS = {"run", "Popen", "check_output", "check_call", "call", "startDetached", "start", "open", "Path", "get", "getenv",
              "compile", "search", "match", "fullmatch", "sub", "split", "findall", "endswith", "startswith", "replace",
              "setContextProperty", "setObjectName", "setProperty", "connect", "setStyleSheet", "fromTheme", "Request",
              "urlopen", "write", "print", "join", "exists", "glob", "rglob", "strip", "lstrip", "rstrip", "loads", "dumps",
              "setApplicationName", "setDesktopFileName", "setThemeName", "addImageProvider", "load", "info", "debug",
              "warning", "error", "exception", "add_argument", "ArgumentParser", "_", "setdefault", "index", "count",
              "encode", "decode", "format_map", "execDetached", "Process", "QProcess", "which", "communicate", "write_text",
              "read_text", "mkdir", "unlink", "expanduser", "makedirs", "remove", "rename", "chmod", "environ", "setenv",
              "insert", "QUrl", "fromLocalFile", "resolve", "with_suffix", "is_file", "is_dir", "stat", "lower", "upper",
              "pyqtProperty", "pyqtSlot", "pyqtSignal", "QIcon", "QPixmap", "QFont", "setFamily", "addApplicationFont",
              "setDefault", "isoformat", "strftime", "strptime", "fromisoformat", "setPlaceholderText_noop"}


def callname(f):
    return f.attr if isinstance(f, ast.Attribute) else f.id if isinstance(f, ast.Name) else ""


def parents(tree):
    for n in ast.walk(tree):
        for c in ast.iter_child_nodes(n):
            c._p = n


def skip(node):
    p = getattr(node, "_p", None)
    if isinstance(p, ast.Expr):                                    # docstring o cadena suelta
        return True
    if isinstance(p, ast.Dict) and node in p.keys:
        return True
    if isinstance(p, (ast.Compare, ast.Subscript)):
        return True
    if isinstance(p, ast.keyword) and p.arg in ("cwd", "env", "encoding", "errors", "key", "sep", "end", "file", "prog"):
        return True
    # subiendo: cualquier llamada «técnica» en la cadena de padres directa (lista/tupla/binop intermedios)
    n, q = node, p
    while q is not None and isinstance(q, (ast.List, ast.Tuple, ast.BinOp, ast.IfExp, ast.Starred, ast.JoinedStr, ast.FormattedValue)):
        n, q = q, getattr(q, "_p", None)
    if isinstance(q, ast.Call) and callname(q.func) in SKIP_CALLS:
        return True
    if isinstance(q, ast.Assign) and any(isinstance(t, ast.Name) and re.search(r"(CMD|PATH|DIR|URL|RE|PATTERN|REGEX|ENV|KEY)$|^_", t.id) for t in q.targets):
        return True
    return False


def process(src):
    tree = ast.parse(src)
    parents(tree)
    lines = src.split("\n")
    offs = [0]
    for l in lines: offs.append(offs[-1] + len(l) + 1)
    pos = lambda ln, col: offs[ln - 1] + len(lines[ln - 1].encode()[:col].decode(errors="ignore"))
    edits, found = [], []
    for node in ast.walk(tree):
        if isinstance(node, ast.Constant) and isinstance(node.value, str) and not isinstance(getattr(node, "_p", None), ast.JoinedStr):
            if human(node.value) and not skip(node):
                a, b = pos(node.lineno, node.col_offset), pos(node.end_lineno, node.end_col_offset)
                seg = src[a:b]
                if seg[:1] in "\"'" or seg[:2].lower() in ('r"', "r'"):
                    edits.append((a, b, f"_({seg})")); found.append(node.value)
        elif isinstance(node, ast.JoinedStr):
            text = "".join(v.value for v in node.values if isinstance(v, ast.Constant))
            if not human(text.strip() or "x y") or skip(node):
                continue
            if any(isinstance(v, ast.FormattedValue) and (v.conversion != -1 or v.format_spec) for v in node.values):
                continue
            tmpl, args, k = "", [], 0
            for v in node.values:
                if isinstance(v, ast.Constant):
                    tmpl += v.value.replace("{", "{{").replace("}", "}}")
                else:
                    tmpl += "{%d}" % k; k += 1
                    args.append(ast.get_source_segment(src, v.value))
            a, b = pos(node.lineno, node.col_offset), pos(node.end_lineno, node.end_col_offset)
            edits.append((a, b, "_(%s).format(%s)" % (repr(tmpl).replace("\\'", "'") if '"' in tmpl else '"' + tmpl.replace("\\", "\\\\").replace("\n", "\\n") + '"', ", ".join(args))))
            found.append(tmpl)
    # quitar ediciones anidadas (una f-string dentro de otra ya editada)
    edits.sort()
    keep = []
    for e in edits:
        if keep and e[0] < keep[-1][1]:
            continue
        keep.append(e)
    for a, b, r in reversed(keep):
        src = src[:a] + r + src[b:]
    if keep and "from quantum_i18n import" not in src:
        imp = ("try:\n    from quantum_i18n import _\nexcept ImportError:          # sin el módulo de idiomas: en español\n"
               "    def _(s):\n        return s\n")
        # después del último import de nivel superior
        t2 = ast.parse(src)
        last = max((n.end_lineno for n in t2.body if isinstance(n, (ast.Import, ast.ImportFrom))), default=0)
        ls = src.split("\n"); ls.insert(last, imp); src = "\n".join(ls)
    return src, found


if __name__ == "__main__":
    dry = "--dry" in sys.argv
    total = 0
    for p in [a for a in sys.argv[1:] if a != "--dry"]:
        s = open(p).read()
        new, f = process(s)
        ast.parse(new)                     # que siga siendo Python válido
        total += len(f)
        if dry:
            for x in f: print(f"{p}: {x}")
        elif new != s:
            open(p, "w").write(new)
    print(f"# {total} textos", file=sys.stderr)
