# Shade Orion: herramientas para programar y trabajar con archivos (definición + ejecución).
# Las que solo miran se ejecutan solas; las que cambian algo pasan por la tarjeta «Hacerlo» / «Ahora no» de la app.
import difflib, json, os, re, shutil, subprocess, time, urllib.parse
from datetime import datetime
from pathlib import Path

INICIO = Path(os.environ.get("ORION_INICIO") or Path.home()).resolve()   # en Kaggle se usa una carpeta personal falsa por tarea
# Carpetas y archivos que Orion nunca toca (claves, contraseñas, perfiles de navegador)
PRIVADO = [".ssh", ".gnupg", ".quantum-signing", ".kaggle", ".aws", ".netrc", ".git-credentials", ".password-store",
           ".local/share/keyrings", ".config/gh", ".mozilla", ".config/google-chrome", ".config/chromium",
           ".config/BraveSoftware", ".config/vivaldi", ".pki", ".docker/config.json", ".claude", ".claude.json", ".codex"]
IGNORAR = {".git", "node_modules", "__pycache__", ".venv", "venv", ".cache", "dist", "build", ".mypy_cache", ".next", "target"}

HERRAMIENTAS = [
    {"name": "listar", "description": "Muestra los archivos y carpetas de una carpeta (sin ocultos pesados como .git o node_modules).",
     "parameters": {"type": "object", "properties": {
         "ruta": {"type": "string", "description": "Carpeta; por defecto la carpeta de trabajo"},
         "profundidad": {"type": "integer", "description": "Niveles a mostrar, de 1 a 4 (por defecto 2)"}}}},
    {"name": "leer_archivo", "description": "Lee un archivo de texto con números de línea.",
     "parameters": {"type": "object", "properties": {
         "ruta": {"type": "string"},
         "desde": {"type": "integer", "description": "Primera línea (por defecto 1)"},
         "cuantas": {"type": "integer", "description": "Cuántas líneas (por defecto 400)"}}, "required": ["ruta"]}},
    {"name": "buscar_texto", "description": "Busca un texto o expresión regular dentro de los archivos de una carpeta y devuelve archivo, línea y contenido.",
     "parameters": {"type": "object", "properties": {
         "texto": {"type": "string"}, "ruta": {"type": "string", "description": "Carpeta o archivo; por defecto la carpeta de trabajo"}}, "required": ["texto"]}},
    {"name": "crear_archivo", "description": "Crea un archivo con este contenido, o lo reescribe completo si ya existe. Crea las carpetas que falten. La persona lo confirma antes.",
     "parameters": {"type": "object", "properties": {"ruta": {"type": "string"}, "contenido": {"type": "string"}}, "required": ["ruta", "contenido"]}},
    {"name": "editar_archivo", "description": "Reemplaza un trozo exacto de un archivo por otro. «buscar» tiene que aparecer tal cual (con sus espacios) y una sola vez, salvo que «todas» sea true. La persona lo confirma antes.",
     "parameters": {"type": "object", "properties": {
         "ruta": {"type": "string"}, "buscar": {"type": "string", "description": "Texto exacto que se reemplaza"},
         "reemplazar": {"type": "string", "description": "Texto nuevo"}, "todas": {"type": "boolean"}}, "required": ["ruta", "buscar", "reemplazar"]}},
    {"name": "borrar", "description": "Manda un archivo o carpeta a la papelera (se puede recuperar). La persona lo confirma antes.",
     "parameters": {"type": "object", "properties": {"ruta": {"type": "string"}}, "required": ["ruta"]}},
    {"name": "mover", "description": "Mueve o cambia el nombre de un archivo o carpeta. La persona lo confirma antes.",
     "parameters": {"type": "object", "properties": {"origen": {"type": "string"}, "destino": {"type": "string"}}, "required": ["origen", "destino"]}},
    {"name": "ejecutar_comando", "description": "Ejecuta un comando de terminal (bash) y devuelve su salida. Sirve para correr programas, pruebas, git o instalar dependencias del proyecto. Sin sudo. Máximo 2 minutos. La persona lo confirma antes.",
     "parameters": {"type": "object", "properties": {
         "comando": {"type": "string"}, "carpeta": {"type": "string", "description": "Dónde se ejecuta; por defecto la carpeta de trabajo"},
         "motivo": {"type": "string", "description": "Para qué sirve, en una frase"},
         "segundo_plano": {"type": "boolean", "description": "true para programas con ventana o que se quedan corriendo (juegos, apps, servidores): se lanzan y no se espera a que se cierren"}},
         "required": ["comando", "motivo"]}},
    {"name": "usar_skill", "description": "Carga una skill: una guía con instrucciones para hacer muy bien cierto tipo de trabajo (por ejemplo diseño de interfaces o juegos). Úsala antes de empezar un trabajo que calce con alguna de las skills disponibles.",
     "parameters": {"type": "object", "properties": {"nombre": {"type": "string", "description": "Nombre de la skill, tal como aparece en la lista"}}, "required": ["nombre"]}},
    {"name": "buscar_web", "description": "Busca en internet y devuelve los primeros resultados (título, enlace y resumen). Úsala para información actual, documentación, versiones, errores raros o cualquier cosa que no sepas con seguridad.",
     "parameters": {"type": "object", "properties": {"consulta": {"type": "string", "description": "Qué buscar, en pocas palabras"}}, "required": ["consulta"]}},
    {"name": "leer_pagina", "description": "Descarga una página web y devuelve su texto (sin el diseño). Úsala después de buscar_web para leer un resultado a fondo.",
     "parameters": {"type": "object", "properties": {"url": {"type": "string", "description": "Dirección https://"}}, "required": ["url"]}},
    {"name": "abrir", "description": "Abre un archivo, carpeta o página web con el programa que corresponde (navegador, visor de imágenes, editor), como si la persona le hiciera doble clic. Úsalo para mostrarle lo que hiciste, por ejemplo una página web.",
     "parameters": {"type": "object", "properties": {"ruta": {"type": "string", "description": "Archivo o carpeta, o una dirección https://"}}, "required": ["ruta"]}},
    {"name": "preguntar", "description": "Le hace una pregunta a la persona con opciones para elegir, cuando hay que decidir algo que no puedes averiguar tú. Devuelve lo que eligió o escribió.",
     "parameters": {"type": "object", "properties": {
         "pregunta": {"type": "string"},
         "opciones": {"type": "array", "items": {"type": "string"}, "description": "De 2 a 4 opciones cortas"}}, "required": ["pregunta", "opciones"]}},
]
TOOLS = [{"type": "function", "function": h} for h in HERRAMIENTAS]
SOLO_MIRAN = {"listar", "leer_archivo", "buscar_texto", "usar_skill", "buscar_web", "leer_pagina"}
ICONOS = {"listar": "folder_open", "leer_archivo": "description", "buscar_texto": "search", "crear_archivo": "note_add",
          "editar_archivo": "edit_document", "borrar": "delete", "mover": "drive_file_move", "ejecutar_comando": "terminal",
          "preguntar": "help", "abrir": "open_in_new", "usar_skill": "auto_awesome", "buscar_web": "travel_explore", "leer_pagina": "language"}
# Programas que se abren con ventana o quedan corriendo: se lanzan sin esperar a que terminen
VENTANA = re.compile(r"^\s*(xdg-open|gio\s+open|kde-open|firefox|chromium|google-chrome\S*|brave|zen-browser|code|kitty|nautilus|dolphin|thunar|mpv|vlc|eog|loupe|gimp|libreoffice|godot\S*)\b")
# Programas a los que no se les da «Siempre» (borran, cambian permisos, mandan cosas afuera o ejecutan otros scripts sin mirar)
SIN_SIEMPRE = {"rm", "mv", "dd", "chmod", "chown", "git", "curl", "wget", "sh", "bash", "zsh", "sudo", "kill", "pkill", "killall", "ssh", "scp", "rsync",
               "find", "xargs", "eval", "exec", "systemctl", "pacman", "yay", "paru", "shred", "truncate", "mkfs", "ln", "cp", "tee"}


def programa_de(comando):
    """El programa principal de un comando («python3 juego.py» → «python3»), para el permiso «Siempre» de un chat."""
    c = re.sub(r"^\s*(cd\s+\S+\s*&&\s*)+", "", str(comando or ""))
    p = (c.strip().split() or [""])[0]
    return "" if not re.fullmatch(r"[\w.+-]+", p) or p in SIN_SIEMPRE or re.search(r"[;&|`$><]", c) else p


def lanzar(comando, cwd, al_leer=None, parar=None, fondo=False, cerrar_al_final=False):
    """Ejecuta un comando mostrando su salida en vivo. Con «fondo», o si es un programa con ventana, no espera a que se cierre."""
    import threading
    fondo = fondo or bool(VENTANA.match(comando))
    ini, lineas = time.time(), []
    pr = subprocess.Popen(["bash", "-lc", comando], cwd=cwd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL,
                          text=True, errors="replace", bufsize=1, start_new_session=True, env={**os.environ, "TERM": "dumb", "NO_COLOR": "1"})
    def leer():
        for l in pr.stdout: lineas.append(re.sub(r"\x1b\[[0-9;?]*[a-zA-Z]", "", l.rstrip("\n")))
    threading.Thread(target=leer, daemon=True).start()
    limite, visto = (4 if fondo else 120), -1
    while pr.poll() is None and time.time() - ini < limite:
        if parar is not None and parar.is_set(): break
        if al_leer and len(lineas) != visto:
            visto = len(lineas); al_leer("\n".join(lineas[-14:]), time.time() - ini)
        time.sleep(.15)
    time.sleep(.1)
    sigue = pr.poll() is None
    if sigue and not fondo:                                   # pasó el límite (o se detuvo): se corta todo el grupo
        try: os.killpg(pr.pid, 15)
        except Exception: pass
        lineas.append("(se cortó: pasó 2 minutos)" if not (parar is not None and parar.is_set()) else "(detenido)")
    salida = "\n".join(lineas).strip()
    corto = salida if len(salida) <= 6000 else salida[:1500] + "\n…\n" + salida[-4000:]
    codigo = 0 if (sigue and fondo) else (pr.returncode if pr.returncode is not None else -1)
    res = {"ok": codigo == 0, "codigo": codigo, "segundos": round(time.time() - ini, 1), "salida": corto or "(sin salida)"}
    if sigue and fondo: res.update(sigue_corriendo=True, nota="Se abrió y sigue corriendo; la persona lo puede usar ahora")
    if sigue and fondo and cerrar_al_final:                   # (pruebas) no dejar ventanas abiertas
        try: os.killpg(pr.pid, 15)
        except Exception: pass
    return res, "\n".join(salida.splitlines()[-14:])


def abrir(ruta, carpeta):
    """Abre un archivo, carpeta o dirección con la app que corresponde, sin esperar a que se cierre."""
    r = str(ruta or "").strip()
    if re.match(r"https?://", r): destino, nombre = r, r
    else:
        p = resolver(r, carpeta)
        if not p.exists(): return {"ok": False, "error": f"No existe {corta(p)}"}
        destino, nombre = str(p), corta(p)
    prog = ["gio", "open", destino] if shutil.which("gio") else ["xdg-open", destino]
    subprocess.Popen(prog, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)
    return {"ok": True, "abierto": nombre}


# ---------------------------------------------------------------- internet (buscar y leer páginas; sin claves ni cuentas)
import html as _html, ipaddress, socket, urllib.request
NAVEGADOR = "Mozilla/5.0 (X11; Linux x86_64) Shade-Orion/4.6"

def _texto_html(h):
    h = re.sub(r"(?is)<(script|style|noscript|svg|nav|footer|header|form)[^>]*>.*?</\1>", " ", h)
    h = re.sub(r"(?i)<br\s*/?>|</(p|div|li|h[1-6]|tr|section|article)>", "\n", h)
    t = _html.unescape(re.sub(r"<[^>]+>", " ", h))
    t = re.sub(r"[ \t\r\f\v]+", " ", t)
    return re.sub(r"\n\s*\n+", "\n\n", t).strip()

def _ddg(q, url):
    req = urllib.request.Request(url, data=urllib.parse.urlencode({"q": q, "kl": "es-es"}).encode(), headers={"User-Agent": NAVEGADOR})
    r = urllib.request.urlopen(req, timeout=15)
    if r.status != 200: return []                                      # 202 = pide captcha
    h = r.read().decode("utf-8", "replace")
    out = []
    pares = re.findall(r'class="result__a" href="([^"]+)"[^>]*>(.*?)</a>.*?class="result__snippet"[^>]*>(.*?)</a>', h, re.S) or \
            re.findall(r"href=\"([^\"]+)\" class='result-link'>(.*?)</a>.*?class='result-snippet'>(.*?)</td>", h, re.S)
    for url_, tit, res in pares:
        u = _html.unescape(url_)
        if "duckduckgo.com/l/?" in u: u = urllib.parse.unquote(urllib.parse.parse_qs(urllib.parse.urlparse(u).query).get("uddg", [u])[0])
        if "duckduckgo.com/y.js" in u: continue                          # publicidad
        out.append({"titulo": _texto_html(tit), "url": u, "resumen": _texto_html(res)[:300]})
    return out[:6]

def _wikipedia(q):
    u = "https://es.wikipedia.org/w/api.php?" + urllib.parse.urlencode({"action": "query", "list": "search", "srsearch": q, "format": "json", "srlimit": 5})
    d = json.load(urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "Shade-Orion/4.6 (Quantum Linux)"}), timeout=15))
    return [{"titulo": x["title"], "url": "https://es.wikipedia.org/wiki/" + urllib.parse.quote(x["title"].replace(" ", "_")),
             "resumen": _texto_html(x.get("snippet", ""))[:300]} for x in d.get("query", {}).get("search", [])]

def buscar_web(consulta):
    """DuckDuckGo (sin claves); si pide captcha, su versión liviana; si tampoco, Wikipedia (siempre responde)."""
    q = str(consulta or "").strip()
    if not q: return {"ok": False, "error": "Falta qué buscar"}
    for nombre, f in (("DuckDuckGo", lambda: _ddg(q, "https://html.duckduckgo.com/html/")),
                      ("DuckDuckGo", lambda: _ddg(q, "https://lite.duckduckgo.com/lite/")), ("Wikipedia", lambda: _wikipedia(q))):
        try: out = f()
        except Exception: out = []
        if out: return {"ok": True, "consulta": q, "fuente": nombre, "resultados": out}
    return {"ok": False, "error": "No se pudo buscar (¿hay internet?) o no hubo resultados"}

def leer_pagina(url):
    u = str(url or "").strip()
    if not re.match(r"https?://", u): return {"ok": False, "error": "La dirección tiene que empezar con https://"}
    try:                                                                  # nada de direcciones locales (el PC o la red de la casa)
        ip = ipaddress.ip_address(socket.gethostbyname(urllib.parse.urlparse(u).hostname or ""))
        if ip.is_private or ip.is_loopback or ip.is_link_local: return {"ok": False, "error": "Orion no lee direcciones locales"}
        r = urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": NAVEGADOR}), timeout=20)
        if "html" not in r.headers.get("Content-Type", "html") and "text" not in r.headers.get("Content-Type", ""):
            return {"ok": False, "error": "No es una página de texto"}
        h = r.read(3_000_000).decode(r.headers.get_content_charset() or "utf-8", "replace")
    except Exception as e:
        return {"ok": False, "error": f"No se pudo leer la página: {type(e).__name__}"}
    titulo = re.search(r"(?is)<title[^>]*>(.*?)</title>", h)
    t = _texto_html(h)
    return {"ok": True, "url": u, "titulo": _texto_html(titulo.group(1)) if titulo else "", "texto": t[:9000] + ("\n…(recortado)" if len(t) > 9000 else "")}


# ---------------------------------------------------------------- skills (guías de cómo hacer bien un tipo de trabajo)
# Formato igual al de las skills de Claude: una carpeta con SKILL.md (encabezado con name y description) y archivos de apoyo.
def carpetas_skills():
    casa = Path.home()
    return [Path(__file__).resolve().parent.parent / "skills",               # las que vienen con Shade
            casa / ".local/share/shade/skills",                               # las que agregue la persona
            casa / ".claude/skills"]                                          # las de Claude, si las tiene

def _encabezado(texto):
    m = re.match(r"---\s*\n(.*?)\n---\s*\n?(.*)", texto, re.S)
    if not m: return {}, texto
    d, clave = {}, None
    for l in m.group(1).splitlines():
        if clave and (l.startswith(" ") or l.startswith("\t")):          # continuación de un valor de varias líneas (>- o |)
            d[clave] = (d.get(clave, "") + " " + l.strip()).strip(); continue
        k, _, v = l.partition(":"); k, v = k.strip(), v.strip()
        clave = k if k in ("name", "description") else None
        if clave: d[clave] = "" if v in (">", ">-", "|", "|-") else v.strip('"').strip("'")
    return d, m.group(2)

def listar_skills(solo_shade=False):
    vistas, out = set(), []
    for base in carpetas_skills()[:1] if solo_shade else carpetas_skills():
        try: dirs = sorted(base.iterdir())
        except Exception: continue
        for d in dirs:
            f = d / "SKILL.md"
            if not f.is_file(): continue
            try: meta, _ = _encabezado(f.read_text(errors="replace")[:4000])
            except Exception: continue
            n = meta.get("name") or d.name
            if n in vistas: continue
            desc = re.split(r"(?<=[.!?])\s", meta.get("description", ""))[0]          # la primera oración basta para elegir
            vistas.add(n); out.append({"nombre": n, "descripcion": desc[:140], "archivo": f})
    return out[:24]

def texto_skills(solo_shade=False):
    s = listar_skills(solo_shade)
    return "\n".join(f"- {x['nombre']}: {x['descripcion']}" for x in s) if s else "(no hay skills instaladas)"

def usar_skill(nombre):
    n = str(nombre or "").strip().strip("«»\"'")
    for x in listar_skills():
        if x["nombre"].lower() == n.lower():
            _, cuerpo = _encabezado(x["archivo"].read_text(errors="replace"))
            extra = sorted(p.name for p in x["archivo"].parent.iterdir() if p.name != "SKILL.md")[:20]
            return {"ok": True, "skill": x["nombre"], "instrucciones": cuerpo.strip()[:12000], "archivos_de_apoyo": extra}
    return {"ok": False, "error": f"No hay una skill llamada «{n}». Disponibles: " + ", ".join(x["nombre"] for x in listar_skills())}


class Prohibido(Exception):
    pass


def corta(p):
    """Ruta para mostrar: ~/… en vez de /home/usuario/…"""
    p = str(p)
    return "~" + p[len(str(INICIO)):] if p.startswith(str(INICIO)) else p


def resolver(ruta, carpeta):
    """Convierte la ruta que pide Orion en una absoluta y revisa que esté permitida."""
    r = str(ruta or ".").strip()
    p = Path(os.path.expanduser(r))
    if not p.is_absolute(): p = Path(carpeta) / p
    p = Path(os.path.realpath(p))
    if p != INICIO and INICIO not in p.parents:
        raise Prohibido(f"{corta(p)} está fuera de tu carpeta personal; Orion solo trabaja dentro de {corta(INICIO)}")
    rel = p.relative_to(INICIO).as_posix() if p != INICIO else ""
    for x in PRIVADO:
        if rel == x or rel.startswith(x + "/"):
            raise Prohibido(f"{corta(p)} es una carpeta privada (claves o contraseñas); Orion no la toca")
    return p


def es_texto(p):
    try:
        with open(p, "rb") as f: b = f.read(4096)
        return b"\0" not in b
    except OSError:
        return False


# ---------------------------------------------------------------- herramientas que solo miran
def listar(a, carpeta):
    base = resolver(a.get("ruta"), carpeta)
    if not base.is_dir(): return {"ok": False, "error": f"{corta(base)} no es una carpeta"}
    prof = max(1, min(int(a.get("profundidad") or 2), 4))
    lineas, n = [], 0

    def recorrer(d, nivel):
        nonlocal n
        try: hijos = sorted(d.iterdir(), key=lambda x: (not x.is_dir(), x.name.lower()))
        except OSError: return
        for h in hijos:
            if h.name in IGNORAR: continue
            if n >= 300: return
            n += 1
            if h.is_dir():
                lineas.append("  " * nivel + h.name + "/")
                if nivel + 1 < prof: recorrer(h, nivel + 1)
            else:
                try: t = h.stat().st_size
                except OSError: t = 0
                lineas.append("  " * nivel + f"{h.name}  ({str(t) + ' B' if t < 1024 else str(round(t / 1024)) + ' KB'})")
    recorrer(base, 0)
    return {"carpeta": corta(base), "contenido": "\n".join(lineas) or "(vacía)", "cortado": n >= 300}


def leer_archivo(a, carpeta):
    p = resolver(a.get("ruta"), carpeta)
    if not p.is_file(): return {"ok": False, "error": f"No existe el archivo {corta(p)}"}
    if not es_texto(p): return {"ok": False, "error": f"{corta(p)} no es un archivo de texto"}
    lineas = p.read_text(errors="replace").splitlines()
    desde = max(1, int(a.get("desde") or 1)); cuantas = max(1, min(int(a.get("cuantas") or 400), 800))
    trozo = lineas[desde - 1: desde - 1 + cuantas]
    texto = "\n".join(f"{i:>5}  {l[:400]}" for i, l in enumerate(trozo, desde))
    if len(texto) > 24000: texto = texto[:24000] + "\n… (cortado: pide menos líneas)"
    return {"archivo": corta(p), "lineas_totales": len(lineas), "desde": desde, "hasta": desde + len(trozo) - 1, "contenido": texto}


def buscar_texto(a, carpeta):
    p = resolver(a.get("ruta"), carpeta)
    patron = str(a.get("texto", ""))
    cmd = ["grep", "-rnIE", "--color=never", "-m", "20"] + [f"--exclude-dir={d}" for d in IGNORAR] + ["--", patron, str(p)]
    try: r = subprocess.run(cmd, capture_output=True, text=True, timeout=20)
    except subprocess.TimeoutExpired: return {"ok": False, "error": "La búsqueda tardó demasiado; busca en una carpeta más chica"}
    res = [corta(l) [:300] for l in r.stdout.splitlines()[:80]]
    return {"texto": patron, "resultados": res or ["(sin resultados)"], "cortado": len(r.stdout.splitlines()) > 80}


def ejecutar_mirar(nombre, a, carpeta):
    if nombre == "usar_skill": return usar_skill(a.get("nombre"))
    if nombre == "buscar_web": return buscar_web(a.get("consulta"))
    if nombre == "leer_pagina": return leer_pagina(a.get("url"))
    return _ejecutar_mirar(nombre, a, carpeta)

def _ejecutar_mirar(nombre, a, carpeta):
    try:
        return {"listar": listar, "leer_archivo": leer_archivo, "buscar_texto": buscar_texto}[nombre](a, carpeta)
    except Prohibido as e:
        return {"ok": False, "error": str(e)}
    except Exception as e:
        return {"ok": False, "error": f"{type(e).__name__}: {e}"}


# ---------------------------------------------------------------- herramientas que cambian algo
def _diff(antes, despues, nombre):
    d = list(difflib.unified_diff(antes.splitlines(), despues.splitlines(), lineterm="", n=2))[2:]
    if len(d) > 60: d = d[:60] + [f"… y {len(d) - 60} líneas más"]
    return "\n".join(l[:200] for l in d)


def preparar(nombre, a, carpeta):
    """Revisa la acción ANTES de mostrar la tarjeta. Devuelve (título, detalle, texto de listo, diff, error)."""
    try:
        if nombre == "crear_archivo":
            p = resolver(a.get("ruta"), carpeta)
            nuevo = str(a.get("contenido", ""))
            if p.is_dir(): return None, None, None, None, f"{corta(p)} es una carpeta"
            antes = p.read_text(errors="replace") if p.is_file() else ""
            verbo = "Reescribir" if p.exists() else "Crear"
            n = nuevo.count("\n") + (1 if nuevo and not nuevo.endswith("\n") else 0)
            return f"{verbo} {p.name}", f"{corta(p)} · {n} líneas", f"{p.name} quedó {'reescrito' if p.exists() else 'creado'}", _diff(antes, nuevo, p.name), None
        if nombre == "editar_archivo":
            p = resolver(a.get("ruta"), carpeta)
            if not p.is_file(): return None, None, None, None, f"No existe el archivo {corta(p)}"
            antes = p.read_text(errors="replace"); b = str(a.get("buscar", ""))
            veces = antes.count(b) if b else 0
            if veces == 0: return None, None, None, None, "El texto de «buscar» no aparece tal cual en el archivo. Léelo de nuevo y copia el trozo exacto."
            if veces > 1 and not a.get("todas"): return None, None, None, None, f"El texto de «buscar» aparece {veces} veces; agrega más contexto para que sea único o usa «todas»."
            despues = antes.replace(b, str(a.get("reemplazar", "")))
            return f"Editar {p.name}", corta(p), f"{p.name} quedó editado", _diff(antes, despues, p.name), None
        if nombre == "borrar":
            p = resolver(a.get("ruta"), carpeta)
            if not p.exists(): return None, None, None, None, f"No existe {corta(p)}"
            if p == INICIO: return None, None, None, None, "No se puede borrar la carpeta personal completa"
            que = "la carpeta" if p.is_dir() else "el archivo"
            return f"Mandar a la papelera {p.name}", f"{que} {corta(p)} · se puede recuperar", f"{p.name} está en la papelera", "", None
        if nombre == "mover":
            o, d = resolver(a.get("origen"), carpeta), resolver(a.get("destino"), carpeta)
            if not o.exists(): return None, None, None, None, f"No existe {corta(o)}"
            if d.is_dir(): d = d / o.name
            if d.exists(): return None, None, None, None, f"Ya existe {corta(d)}"
            return f"Mover {o.name}", f"{corta(o)} → {corta(d)}", f"{o.name} quedó en {corta(d.parent)}", "", None
        if nombre == "ejecutar_comando":
            c = str(a.get("comando", "")).strip()
            if re.search(r"(^|[;&|\s])(sudo|su|pkexec|doas)\s", c + " "):
                return None, None, None, None, "Orion no usa sudo. Dale a la persona el comando para que lo ejecute ella en la terminal."
            resolver(a.get("carpeta"), carpeta)
            return "Ejecutar un comando", c, a.get("motivo") or "Comando ejecutado", "", None
    except Prohibido as e:
        return None, None, None, None, str(e)
    return nombre, json.dumps(a, ensure_ascii=False), "Listo", "", None


def _a_papelera(p):
    """Papelera estándar de freedesktop (la misma de Archivos)."""
    pap = INICIO / ".local/share/Trash"
    (pap / "files").mkdir(parents=True, exist_ok=True); (pap / "info").mkdir(parents=True, exist_ok=True)
    nombre, i = p.name, 1
    while (pap / "files" / nombre).exists() or (pap / "info" / (nombre + ".trashinfo")).exists():
        i += 1; nombre = f"{p.stem}.{i}{p.suffix}"
    (pap / "info" / (nombre + ".trashinfo")).write_text(
        f"[Trash Info]\nPath={urllib.parse.quote(str(p))}\nDeletionDate={datetime.now().strftime('%Y-%m-%dT%H:%M:%S')}\n")
    shutil.move(str(p), str(pap / "files" / nombre))
    return pap / "files" / nombre, pap / "info" / (nombre + ".trashinfo")


def hacer(nombre, a, carpeta):
    """Hace la acción de verdad. Devuelve (resultado para el modelo, salida para mostrar, función para deshacer o None)."""
    try:
        if nombre == "crear_archivo":
            p = resolver(a.get("ruta"), carpeta); existia = p.is_file()
            antes = p.read_bytes() if existia else None
            p.parent.mkdir(parents=True, exist_ok=True); p.write_text(str(a.get("contenido", "")))
            def deshacer():
                if existia: p.write_bytes(antes)
                else: p.unlink(missing_ok=True)
            return {"ok": True, "archivo": corta(p)}, "", deshacer
        if nombre == "editar_archivo":
            p = resolver(a.get("ruta"), carpeta); antes = p.read_text(errors="replace")
            b, r = str(a.get("buscar", "")), str(a.get("reemplazar", ""))
            p.write_text(antes.replace(b, r) if a.get("todas") else antes.replace(b, r, 1))
            return {"ok": True, "archivo": corta(p)}, "", lambda: p.write_text(antes)
        if nombre == "borrar":
            p = resolver(a.get("ruta"), carpeta); f, info = _a_papelera(p)
            def deshacer(): shutil.move(str(f), str(p)); info.unlink(missing_ok=True)
            return {"ok": True, "en_papelera": True}, "", deshacer
        if nombre == "mover":
            o, d = resolver(a.get("origen"), carpeta), resolver(a.get("destino"), carpeta)
            if d.is_dir(): d = d / o.name
            d.parent.mkdir(parents=True, exist_ok=True); shutil.move(str(o), str(d))
            return {"ok": True, "nuevo": corta(d)}, "", lambda: shutil.move(str(d), str(o))
        if nombre == "ejecutar_comando":
            dd = resolver(a.get("carpeta"), carpeta)
            ini = time.time()
            try:
                r = subprocess.run(["bash", "-lc", str(a.get("comando", ""))], cwd=dd, capture_output=True, text=True,
                                   timeout=120, stdin=subprocess.DEVNULL, env={**os.environ, "TERM": "dumb", "NO_COLOR": "1"})
                salida, codigo = (r.stdout + ("\n" + r.stderr if r.stderr.strip() else "")).strip(), r.returncode
            except subprocess.TimeoutExpired as e:
                salida, codigo = ((e.stdout or b"").decode(errors="replace") if isinstance(e.stdout, bytes) else (e.stdout or "")) + "\n(se cortó: pasó 2 minutos)", -1
            salida = re.sub(r"\x1b\[[0-9;?]*[a-zA-Z]", "", salida)
            corto = salida if len(salida) <= 6000 else salida[:1500] + "\n…\n" + salida[-4000:]
            return {"ok": codigo == 0, "codigo": codigo, "segundos": round(time.time() - ini, 1), "salida": corto or "(sin salida)"}, \
                   "\n".join(salida.splitlines()[-12:]), None
    except Prohibido as e:
        return {"ok": False, "error": str(e)}, "", None
    except Exception as e:
        return {"ok": False, "error": f"{type(e).__name__}: {e}"}, "", None
    return {"ok": False, "error": "Herramienta desconocida"}, "", None


def describir_mirar(nombre, a):
    if nombre == "listar":
        r = str(a.get("ruta") or ".").strip()
        return "Miró la carpeta de trabajo" if r in (".", "./", "") else f"Miró la carpeta {r}"
    if nombre == "leer_archivo": return f"Leyó {a.get('ruta', '')}"
    if nombre == "buscar_texto": return f"Buscó «{a.get('texto', '')}»"
    if nombre == "usar_skill": return f"Usó la skill «{a.get('nombre', '')}»"
    if nombre == "buscar_web": return f"Buscó en internet «{a.get('consulta', '')}»"
    if nombre == "leer_pagina":
        h = urllib.parse.urlparse(str(a.get("url", ""))).hostname or str(a.get("url", ""))
        return f"Leyó {h.removeprefix('www.')}"
    return nombre
