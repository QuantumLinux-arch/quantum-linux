# Memoria de Shade: lo que Shade sabe de la persona, guardado solo en este PC (un archivo JSON).
# Se llena sola (después de cada respuesta, el mismo modelo anota lo importante) o cuando la persona lo pide
# («recuerda que…», «olvida que…»). Se puede ver, corregir y borrar desde la vista «Memoria».
import json, re, threading, time, unicodedata, uuid
from pathlib import Path

TEMAS = [  # id, nombre en pantalla
    ("persona", "Sobre ti"),
    ("proyectos", "Proyectos"),
    ("gustos", "Gustos"),
    ("estudio", "Estudio y trabajo"),
    ("pc", "Tu PC"),
    ("estilo", "Cómo te respondo"),
    ("gente", "Personas"),
    ("otros", "Otros"),
]
NOMBRE_TEMA = dict(TEMAS)
MAX_PROMPT = 24                      # recuerdos que van en las instrucciones de cada chat

_cerrojo = threading.RLock()

# ---------------------------------------------------------------- texto
_VACIAS = set("""a al algo como con de del el ella ellas ello ellos en es esta este esto la las le les lo los me mi mis muy
no nos o para pero por que se si su sus te tu tus un una uno unos y ya yo the and""".split())

def _norm(t):
    t = unicodedata.normalize("NFD", str(t).lower())
    return "".join(ch for ch in t if unicodedata.category(ch) != "Mn")

def palabras(t):
    """Palabras con contenido (sin tildes, sin palabras vacías, singular aproximado)."""
    out = set()
    for w in re.findall(r"[a-z0-9ñ]+", _norm(t)):
        if len(w) < 3 or w in _VACIAS: continue
        w = w[:-1] if len(w) > 4 and w.endswith("s") else w
        out.add(w[:6])                    # raíz aproximada: «prefiero» y «prefiere» cuentan como la misma palabra
    return out

def parecido(a, b):
    pa, pb = palabras(a), palabras(b)
    if not pa or not pb: return 0.0
    return len(pa & pb) / len(pa | pb)

# Lo que nunca se guarda aunque la persona lo cuente: claves, tarjetas, documentos, direcciones exactas, salud
SENSIBLE = re.compile(r"contrase|password|clave|pin\b|tarjeta|cvv|cuenta (bancaria|corriente|rut)|\brut\b|dni|pasaporte|"
                      r"direcci[oó]n|vivo en (la )?calle|\d{6,}|diagn[oó]stic|enfermedad|medicamento|depresi|ansiedad", re.I)

def limpio(texto):
    t = re.sub(r"\s+", " ", str(texto or "")).strip(" .-·\"'«»")
    if not (4 <= len(t) <= 220) or SENSIBLE.search(t): return ""
    return t[:1].upper() + t[1:]

# ---------------------------------------------------------------- archivo
class Memoria:
    def __init__(self, archivo: Path):
        self.archivo = Path(archivo)
        try: d = json.loads(self.archivo.read_text())
        except Exception: d = {}
        self.recuerdos = d.get("recuerdos", [])
        self.activa = d.get("activa", True)

    def guardar(self):
        with _cerrojo:
            self.archivo.parent.mkdir(parents=True, exist_ok=True)
            tmp = self.archivo.with_suffix(".tmp")
            tmp.write_text(json.dumps({"activa": self.activa, "recuerdos": self.recuerdos}, ensure_ascii=False, indent=1))
            tmp.replace(self.archivo)

    def buscar(self, rid): return next((r for r in self.recuerdos if r["id"] == rid), None)

    def agregar(self, texto, tema="otros", chat="", origen="auto"):
        """Guarda un recuerdo. Si ya hay uno casi igual, lo actualiza. Devuelve (recuerdo, "nuevo"|"actualizado"|"igual") o (None, "")."""
        t = limpio(texto)
        if not t: return None, ""
        tema = tema if tema in NOMBRE_TEMA else "otros"
        with _cerrojo:
            mejor = max(self.recuerdos, key=lambda r: parecido(r["texto"], t), default=None)
            if mejor and parecido(mejor["texto"], t) >= .6:
                if _norm(mejor["texto"]) == _norm(t): return mejor, "igual"
                mejor.update(texto=t, usado=time.time(), usos=mejor.get("usos", 1) + 1)
                if tema != "otros": mejor["tema"] = tema
                self.guardar(); return mejor, "actualizado"
            r = {"id": uuid.uuid4().hex[:10], "texto": t, "tema": tema, "creado": time.time(), "usado": time.time(),
                 "usos": 1, "chat": chat, "origen": origen}
            self.recuerdos.append(r); self.guardar()
            return r, "nuevo"

    def olvidar(self, rid):
        with _cerrojo:
            r = self.buscar(rid)
            if r: self.recuerdos.remove(r); self.guardar()
            return r

    def restaurar(self, r):
        with _cerrojo:
            if r and r.get("id") and not self.buscar(r["id"]): self.recuerdos.append(r); self.guardar()

    def editar(self, rid, texto):
        t = limpio(texto)
        with _cerrojo:
            r = self.buscar(rid)
            if not (r and t): return False
            r["texto"] = t; r["usado"] = time.time(); self.guardar(); return True

    def borrar_todo(self):
        with _cerrojo: self.recuerdos = []; self.guardar()

    def mas_parecido(self, texto, chat=""):
        """Para «olvida que…»: el recuerdo que más se parece (o el último de este chat si dice «olvida eso»)."""
        if re.fullmatch(r"\s*(eso|esto|lo (ultimo|último)|lo que te dije)\s*[.!]?\s*", texto or "", re.I):
            del_chat = [r for r in self.recuerdos if r.get("chat") == chat] or self.recuerdos
            return max(del_chat, key=lambda r: r["creado"], default=None)
        mejor = max(self.recuerdos, key=lambda r: parecido(r["texto"], texto), default=None)
        return mejor if mejor and parecido(mejor["texto"], texto) >= .25 else None

    def usar(self, mensaje):
        """Los recuerdos relacionados con lo que la persona escribió suman un uso (en el mapa se ven más grandes)."""
        pm = palabras(mensaje); cambio = False
        with _cerrojo:
            for r in self.recuerdos:
                pr = palabras(r["texto"])
                if pr and (len(pm & pr) >= 2 or len(pm & pr) / len(pr) >= .5):
                    r["usos"] = r.get("usos", 1) + 1; r["usado"] = time.time(); cambio = True
            if cambio: self.guardar()

    def texto_prompt(self):
        """El bloque que se agrega al final de las instrucciones de cada chat. Vacío si no hay recuerdos o está apagada."""
        if not self.activa or not self.recuerdos: return ""
        elegidos = sorted(self.recuerdos, key=lambda r: (-r.get("usos", 1), -r["usado"]))[:MAX_PROMPT]
        lineas = "\n".join(f"- {r['texto']}" for r in sorted(elegidos, key=lambda r: r["tema"]))
        return ("\n\nMemoria (lo que sabes de la persona por conversaciones anteriores; úsalo con naturalidad cuando venga al caso, "
                "sin recitarlo ni decir «según mi memoria»):\n" + lineas)


# ---------------------------------------------------------------- pedidos directos
RECUERDA = re.compile(r"^\s*(?:shade[,:]?\s+)?(?:por favor[,]?\s+)?(?:recuerda|recuérdalo|acuérdate de|acuerdate de|no olvides|anota|guarda en tu memoria)"
                      r"(?:\s+que|\s+esto|:)?\s+(.{4,240}?)\s*[.!]?\s*$", re.I | re.S)
OLVIDA = re.compile(r"^\s*(?:shade[,:]?\s+)?(?:por favor[,]?\s+)?(?:olvida|olvídate de|olvidate de|borra de tu memoria)"
                    r"(?:\s+que|\s+lo de|\s+eso de)?\s+(.{2,200}?)\s*[.!]?\s*$", re.I | re.S)

# «recuerda que prefiero…» se guarda como «Prefiere…» (tercera persona, como los recuerdos que anota el modelo)
_PERSONA = [(r"no me gustan?", lambda m: "No le " + m.group(0).split()[-1]), (r"me gustan?", lambda m: "Le " + m.group(0).split()[-1]),
            (r"me encantan?", lambda m: "Le " + m.group(0).split()[-1]), (r"me llamo", "Se llama"), (r"me dicen", "Le dicen"),
            (r"soy", "Es"), (r"tengo", "Tiene"), (r"uso", "Usa"), (r"ocupo", "Usa"), (r"estoy", "Está"), (r"vivo", "Vive"), (r"trabajo", "Trabaja"),
            (r"estudio", "Estudia"), (r"prefiero", "Prefiere"), (r"odio", "Odia"), (r"quiero", "Quiere"), (r"necesito", "Necesita"),
            (r"juego", "Juega"), (r"programo", "Programa"), (r"hablo", "Habla"), (r"mi", "Su"), (r"mis", "Sus"), (r"yo", "")]
def tercera_persona(t):
    t = re.sub(r"^\s*(que\s+)", "", t.strip(), flags=re.I)
    for patron, cambio in _PERSONA:
        m = re.match(r"(?i)" + patron + r"\b", t)
        if m:
            nuevo = cambio(m) if callable(cambio) else cambio
            t = (nuevo + t[m.end():]).strip()
            break
    t = re.sub(r"(?i)\bmis\b", "sus", re.sub(r"(?i)\bmi\b", "su", t))
    t = re.sub(r"(?i)\bme\b", "le", t)
    return t[:1].upper() + t[1:]

_TEMA_DE = [("estilo", r"respuest|respond|explic|h[aá]bla|tono|corto|largo|formal|tutea"), ("gente", r"herman|mam[aá]|pap[aá]|amig|pareja|novi|hij|abuel|t[ií]a\b|t[ií]o\b"),
            ("pc", r"\bpc\b|computador|notebook|gr[aá]fica|\bram\b|teclado|monitor|pantalla|procesador|linux|windows"),
            ("gustos", r"gust|encant|odi|favorit|fan de"), ("estudio", r"estudi|trabaj|curso|universidad|liceo|colegio|aprend|carrera"),
            ("proyectos", r"proyecto|creando|haciendo|armando|desarroll|juego|app|p[aá]gina|bot\b|canal"), ("persona", r"llama|a[ñn]os|vive|naci|es de\b|cumplea")]
def tema_de(t):
    return next((tema for tema, rx in _TEMA_DE if re.search(rx, t, re.I)), "otros")

def pedido(mensaje):
    """("recordar", texto) / ("olvidar", texto) / (None, "")."""
    m = RECUERDA.match(mensaje or "")
    if m: return "recordar", m.group(1)
    m = OLVIDA.match(mensaje or "")
    if m: return "olvidar", m.group(1)
    return None, ""

# Solo se le pide al modelo que anote algo cuando la persona habla de sí misma (así no se gasta CPU en cada mensaje)
PERSONAL = re.compile(r"\b(soy|me llamo|mi nombre|tengo|trabajo|estudio|vivo|me gusta|me gustan|me encanta|me encantan|odio|no me gusta|prefiero|"
                      r"mi|mis|uso|ocupo|estoy (haciendo|creando|armando|aprendiendo|trabajando|programando)|mi proyecto|"
                      r"quiero que (siempre|nunca)|h[aá]blame|resp[oó]ndeme|recuerda|acu[eé]rdate)\b", re.I)
def vale_la_pena(mensaje): return bool(PERSONAL.search(mensaje or "")) and len(mensaje or "") >= 12

INSTRUCCION = ("[Tarea interna de memoria, no es un mensaje de la persona y no se le muestra.] Revisa lo que la persona contó en esta conversación "
               "y anota solo datos duraderos y útiles sobre ELLA para futuras conversaciones: quién es, sus proyectos, gustos, estudio o trabajo, su PC, "
               "cómo prefiere que le respondas y personas importantes para ella. No anotes lo que pidió en el momento, cosas pasajeras, ni nada sensible "
               "(claves, salud, dinero, direcciones). Escribe cada dato breve, en tercera persona y en español, con su tema, y solo con lo que la persona dijo. "
               "Estos ejemplos muestran solo el formato, NO son datos de esta persona: "
               "«Se llama Telmo» (persona), «Está creando una distro llamada Quantum Linux» (proyectos), «Le encantan los juegos de terror» (gustos), "
               "«Programa en Python» (estudio), «Su PC tiene una gráfica Radeon 780M» (pc), «Prefiere respuestas cortas» (estilo), "
               "«Su hermana se llama Ana» (gente). No repitas lo que ya está en tu memoria. Si no hay nada nuevo, devuelve la lista vacía.")

ESQUEMA = {"type": "object", "properties": {"recuerdos": {"type": "array", "maxItems": 4, "items": {"type": "object", "properties": {
    "texto": {"type": "string"}, "tema": {"type": "string", "enum": [t for t, _ in TEMAS]}}, "required": ["texto", "tema"]}}}, "required": ["recuerdos"]}

def leer_salida(salida):
    """Saca la lista de recuerdos del JSON que escribió el modelo (tolerante a basura alrededor)."""
    m = re.search(r"\{.*\}", salida or "", re.S)
    try: d = json.loads(m.group(0)) if m else {}
    except Exception: return []
    out = []
    for x in (d.get("recuerdos") or [])[:4]:
        if isinstance(x, dict) and limpio(x.get("texto")): out.append((x["texto"], x.get("tema", "otros")))
    return out


# Verbos y palabras que cualquier recuerdo usa: no cuentan para saber si el dato salió de lo que dijo la persona
_GENERICAS = palabras("""llama llamado llamada nombre esta estan creando crea creo hace hacer haciendo encanta encantan gusta gustan
prefiere prefieren programa programar tiene tienen usa usar utiliza trabaja trabajar estudia estudiar quiere querer
interesa interesado interesada persona ella ellos siempre nunca mucho muchos general tambien sobre suele cosas""")

def apoyado(texto, fuente):
    """True si el recuerdo sale de lo que escribió la persona: sus palabras clave aparecen en sus mensajes.
    Así no se guardan los ejemplos de la instrucción ni cosas sacadas de las instrucciones de Shade."""
    clave = palabras(texto) - _GENERICAS
    if not clave: return False
    suyas = palabras(fuente)
    return len(clave & suyas) / len(clave) >= .6

# ---------------------------------------------------------------- datos para el mapa
def datos_mapa(mem: Memoria, chats):
    titulos = {c["id"]: c.get("titulo", "") for c in chats}
    recs = [dict(r, chatTitulo=titulos.get(r.get("chat"), "")) for r in sorted(mem.recuerdos, key=lambda r: r["creado"])]
    # cada chat se ubica cerca del tema de lo que se aprendió en él; si no se aprendió nada, en «Conversaciones»
    por_chat = {}
    for r in recs: por_chat.setdefault(r.get("chat"), []).append(r["tema"])
    lista = []
    for c in chats:
        temas = por_chat.get(c["id"], [])
        lista.append({"id": c["id"], "titulo": c.get("titulo", ""), "fecha": c.get("fecha", 0),
                      "n": len([m for m in c.get("mensajes", []) if m["role"] in ("user", "assistant")]),
                      "tema": max(set(temas), key=temas.count) if temas else "conversaciones"})
    usados = {r["tema"] for r in recs} | {c["tema"] for c in lista}
    temas = [{"id": t, "nombre": n, "n": sum(r["tema"] == t for r in recs)} for t, n in TEMAS if t in usados]
    if "conversaciones" in usados: temas.append({"id": "conversaciones", "nombre": "Conversaciones", "n": 0})
    return {"activa": mem.activa, "temas": temas, "recuerdos": recs, "chats": lista,
            "nombres": dict(NOMBRE_TEMA, conversaciones="Conversaciones")}
