#!/usr/bin/env python3
# Shade: la IA de Quantum. PyQt6 + QML, modelos locales con Ollama (Oxygen y Titanium) y Orion.
# Las acciones que cambian algo en el PC se aplican de verdad (shade/acciones.py), siempre después de «Hacerlo».
import json, os, re, sys, threading, time, uuid, urllib.request, subprocess, shutil, platform
from pathlib import Path

from PyQt6.QtCore import QObject, QThread, pyqtSignal, pyqtSlot, QUrl
from PyQt6.QtGui import QGuiApplication, QFontDatabase, QIcon
from PyQt6.QtQml import QQmlApplicationEngine
import jinja2
from jinja2.sandbox import ImmutableSandboxedEnvironment

AQUI = Path(__file__).resolve().parent
RAIZ = AQUI
sys.path.insert(0, str(RAIZ))
from shade.definicion import TOOLS, CATALOGO          # noqa: E402
from shade.ficha import buscar as buscar_ficha         # noqa: E402
from shade import orion                                # noqa: E402
from shade import memoria as mem                       # noqa: E402
from shade import acciones                             # noqa: E402


class NeuronShade:                                     # Neuron no viene con Quantum (era un experimento de la prueba)
    def __init__(self, *_): pass
    def arrancar(self): pass
    def parar(self): pass
    def historial(self): return []
    def carino(self): pass
    def hablar(self, _t): pass

OLLAMA = os.environ.get("OLLAMA_HOST", "http://127.0.0.1:11434")
DATOS = Path(os.environ.get("XDG_DATA_HOME", Path.home() / ".local/share")) / "shade"
_PRUEBA = DATOS.parent / "shade-prueba"
if _PRUEBA.is_dir() and not DATOS.exists():          # chats y memoria de la app de prueba
    try: _PRUEBA.rename(DATOS)
    except OSError: pass
SISTEMA = (RAIZ / "shade/sistema.txt").read_text().strip()
SISTEMA_ORION = (RAIZ / "shade/sistema-orion.txt").read_text().strip()

# Oxygen 2.1 = 2B · Titanium 3.7 = 4B (con «Pensar» opcional) · Orion 4.6 = 9B, programa y trabaja con archivos
# «respaldo»: si todavía no está el modelo entrenado, se usa la base sin entrenar.
MODELOS = {
    "oxygen":   {"ollama": "shade-oxygen",   "puede_pensar": False, "rondas": 5,  "ctx": 8192},
    "titanium": {"ollama": "shade-titanium", "puede_pensar": True,  "rondas": 5,  "ctx": 8192},
    "orion":    {"ollama": "shade-orion",    "puede_pensar": True,  "rondas": 30, "ctx": 16384, "respaldo": "qwen3.5:9b"},
}
# Modelos que se ofrecen. Orion queda oculto en la 3.0 (su código sigue aquí para la 3.1).
VISIBLES = ["oxygen", "titanium"]

def muestreo(modelo, pensar):
    """Valores recomendados por Qwen: con razonamiento top_p .95, sin razonamiento .8."""
    return {"temperature": .6, "top_p": .95 if pensar else .8, "top_k": 20}

_instalados = {"t": 0, "nombres": set()}
def nombre_ollama(modelo):
    cfg = MODELOS[modelo]
    if "respaldo" not in cfg: return cfg["ollama"]
    if time.time() - _instalados["t"] > 30:
        try:
            with urllib.request.urlopen(OLLAMA + "/api/tags", timeout=5) as r:
                _instalados["nombres"] = {m["name"].removesuffix(":latest") for m in json.load(r)["models"]}
            _instalados["t"] = time.time()
        except Exception: pass
    return cfg["ollama"] if cfg["ollama"] in _instalados["nombres"] else cfg["respaldo"]

# Los modelos se descargan la primera vez desde Hugging Face (no caben en el ISO).
HF = os.environ.get("SHADE_HF", "quantumlinux")
DESCARGA = {"oxygen": (f"hf.co/{HF}/shade-oxygen-GGUF:Q4_K_M", "1,3 GB"),
            "titanium": (f"hf.co/{HF}/shade-titanium-GGUF:Q4_K_M", "2,7 GB"),
            "orion": (f"hf.co/{HF}/shade-orion-GGUF:Q4_K_M", "5,6 GB")}

def _tags():
    try:
        with urllib.request.urlopen(OLLAMA + "/api/tags", timeout=5) as r:
            _instalados["nombres"] = {m["name"].removesuffix(":latest") for m in json.load(r)["models"]}
        _instalados["t"] = time.time()
        return True
    except Exception:
        return False

def falta(modelo):
    """True si el modelo todavía no está en Ollama (ni su respaldo)."""
    if not _tags(): return False                         # sin Ollama no se sabe: el error lo dirá al responder
    cfg = MODELOS[modelo]
    return cfg["ollama"] not in _instalados["nombres"] and cfg.get("respaldo") not in _instalados["nombres"]

def _ollama(ruta, cuerpo, timeout=30):
    return urllib.request.urlopen(urllib.request.Request(OLLAMA + ruta, data=json.dumps(cuerpo).encode(),
                                                         headers={"Content-Type": "application/json"}), timeout=timeout)

ANUNCIO = re.compile(r"\b(voy a (crear|hacer|escribir|armar|editar|cambiar|agregar|probar)|lo guardar[ée]|ahora (creo|hago|escribo))", re.I)
HERR_ORION = {"listar", "leer_archivo", "buscar_texto", "crear_archivo", "editar_archivo", "borrar", "mover", "ejecutar_comando", "preguntar"}
def modelo_adivinado(chat):
    """Para chats guardados antes de que se recordara el modelo: si usó herramientas de Orion o se presentó como Orion, era Orion."""
    for m in chat.get("mensajes", []):
        if any(ll["function"]["name"] in HERR_ORION for ll in m.get("tool_calls") or []): return "orion"
        if m["role"] == "assistant" and "Orion 4.6" in (m.get("content") or ""): return "orion"
    return ""

def sistema_de(modelo, carpeta):
    if modelo == "orion": return SISTEMA_ORION.replace("{carpeta}", orion.corta(carpeta)).replace("{inicio}", orion.corta(orion.INICIO)).replace("{skills}", orion.texto_skills())
    return SISTEMA

def herramientas_de(modelo): return orion.TOOLS if modelo == "orion" else TOOLS
# Herramientas que solo miran (se ejecutan sin preguntar) y las que cambian algo (tarjeta «Hacerlo» / «Ahora no»)
SOLO_MIRAN = {"leer_ajuste", "info_pc", "diagnosticar", "abrir", "buscar_web"}

from shade.formato import armar_prompt as _armar, separar, valor, PLANTILLA, borrador  # noqa: E402
def armar_prompt(mensajes, pensar, tools=TOOLS): return _armar(mensajes, pensar, tools)

# ---------- memoria: el mismo modelo anota lo importante ----------
def extraer_recuerdos(modelo, mensajes, tools):
    """Pide al modelo (ya cargado) los recuerdos nuevos, en JSON. Con los mismos mensajes del chat al principio el prompt
    reaprovecha la caché: solo se leen las instrucciones nuevas (~250 tokens) y la caché del chat queda intacta."""
    cfg = MODELOS[modelo]
    cuerpo = {"model": nombre_ollama(modelo), "prompt": armar_prompt(mensajes, False, tools), "raw": True, "stream": False, "keep_alive": "60m",
              "format": mem.ESQUEMA,
              "options": {"temperature": .2, "top_p": .8, "top_k": 20, "num_ctx": cfg["ctx"], "num_predict": 300, "num_thread": HILOS,
                          "stop": ["<|im_end|>", "<|im_start|>", "<|endoftext|>"]}}
    req = urllib.request.Request(OLLAMA + "/api/generate", data=json.dumps(cuerpo).encode(), headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=300) as r: return mem.leer_salida(json.load(r).get("response", ""))

# ---------- herramientas ----------
AJUSTES = {}
try:
    for a in json.loads((RAIZ / "fuentes/ajustes.json").read_text()):
        AJUSTES[a["clave"]] = valor(a["defecto"])
except Exception:
    pass

def _sh(cmd):
    try: return subprocess.run(cmd, shell=True, capture_output=True, text=True, timeout=4).stdout.strip()
    except Exception: return ""

def info_pc():
    mem = {l.split(":")[0]: int(l.split()[1]) for l in open("/proc/meminfo") if l.split(":")[0] in ("MemTotal", "MemAvailable")}
    cpu = next((l.split(":", 1)[1].strip() for l in open("/proc/cpuinfo") if l.startswith("model name")), platform.processor())
    graf = [re.sub(r"^.*?: ", "", l) for l in _sh("lspci | grep -iE 'vga|3d|display'").splitlines()]
    libre = shutil.disk_usage(Path.home()).free / 1e9
    return {"procesador": cpu, "grafica": graf or ["desconocida"], "ram_gb": round(mem["MemTotal"] / 1048576),
            "ram_usada_gb": round((mem["MemTotal"] - mem["MemAvailable"]) / 1048576, 1), "disco_libre_gb": round(libre), "quantum": "3.0"}

def diagnosticar(area):
    h = []
    if area == "wifi":
        est = _sh("nmcli -t -f TYPE,STATE device 2>/dev/null")
        h.append("Wi-Fi conectado" if "wifi:connected" in est else "El Wi-Fi no está conectado")
        h.append("Hay conexión a internet" if _sh("nmcli networking connectivity 2>/dev/null") == "full" else "Sin conexión a internet")
    elif area == "sonido":
        s = _sh("wpctl get-volume @DEFAULT_AUDIO_SINK@ 2>/dev/null")
        if not s: h.append("El servicio de sonido (PipeWire) no responde")
        else:
            h.append("Salida en silencio" if "MUTED" in s else f"Volumen de salida: {round(float(s.split()[1]) * 100)} %")
            nombre = _sh("wpctl inspect @DEFAULT_AUDIO_SINK@ 2>/dev/null | grep -m1 'node.description' | cut -d'\"' -f2")
            if nombre: h.append(f"Salida actual: {nombre}")
    elif area == "disco":
        h.append(f"Espacio libre: {round(shutil.disk_usage(Path.home()).free / 1e9, 1)} GB")
    else:
        h.append("No encontré problemas en esta revisión")
    return {"area": area, "hallazgos": h}

ICONOS = {"cambiar_ajuste": "tune", "instalar": "download", "desinstalar": "delete", "volumen": "volume_up", "brillo": "light_mode",
          "modo": "bolt", "sistema": "power_settings_new", "ejecutar": "terminal", "reportar": "bug_report", "abrir": "open_in_new",
          "buscar_web": "travel_explore", "info_pc": "memory", "diagnosticar": "troubleshoot", "leer_ajuste": "visibility"}

def nombre_valor(v):
    return {True: "encendido", False: "apagado"}.get(v, str(v)) if isinstance(v, bool) else str(v)

def describir(nombre, a):
    """Título y detalle de la tarjeta, y el texto de «Listo»."""
    if nombre == "cambiar_ajuste":
        k, v = a.get("clave", ""), a.get("valor")
        humano, valores = CATALOGO.get(k, (NOMBRES_EXTRA.get(k, k), {}))
        listo = valores.get(v, (None, None))[1] if isinstance(valores, dict) and not isinstance(v, (list, dict)) else None
        t = {True: "Encender ", False: "Apagar "}.get(v, "Cambiar ") if isinstance(v, bool) else "Cambiar "
        nv = Path(str(v)).stem.capitalize() if k == "appearance.wallpaper" else nombre_valor(v)
        return t + humano, f"{k} → {nv}", (listo or f"{humano[0].upper() + humano[1:]} quedó en {nv}")
    if nombre == "instalar": return f"Instalar {a.get('app', '')}", "Desde Quantum Store", f"{a.get('app', '')} quedó instalado"
    if nombre == "desinstalar": return f"Desinstalar {a.get('app', '')}", "Se puede volver a instalar cuando quieras", f"{a.get('app', '')} se desinstaló"
    if nombre == "volumen":
        d = "Silenciar" if a.get("silencio") else f"Volumen al {a['nivel']} %" if "nivel" in a else f"Volumen {a.get('cambio', '')}"
        return "Cambiar el volumen", d, "Volumen cambiado"
    if nombre == "brillo":
        return "Cambiar el brillo", f"Brillo al {a['nivel']} %" if "nivel" in a else f"Brillo {a.get('cambio', '')}", "Brillo cambiado"
    if nombre == "modo":
        on, m = a.get("activar", True), {"relajacion": "relajación", "concentracion": "concentración"}.get(a.get("nombre", ""), a.get("nombre", ""))
        return f"{'Encender' if on else 'Apagar'} el modo {m}", "", f"Modo {m} {'encendido' if on else 'apagado'}"
    if nombre == "sistema":
        acc = {"apagar": "Apagar el PC", "reiniciar": "Reiniciar el PC", "suspender": "Suspender el PC", "bloquear": "Bloquear la pantalla",
               "cerrar_sesion": "Cerrar sesión", "actualizar": "Actualizar Quantum", "captura": "Sacar una captura", "captura_region": "Capturar una zona"}
        t = acc.get(a.get("accion", ""), a.get("accion", ""))
        return t, "", t + ": listo"
    if nombre == "ejecutar": return "Ejecutar en la terminal", a.get("comando", ""), a.get("motivo", "") or "Comando ejecutado"
    if nombre == "reportar": return "Preparar un reporte", "Se abre Ayuda y sugerencias con el resumen", "Reporte listo para enviar"
    if nombre == "abrir": return f"Abrió {a.get('que', '')}", "", ""
    if nombre == "buscar_web": return f"Buscó «{a.get('consulta', a.get('texto', ''))}» en la web", "", ""
    if nombre == "info_pc": return "Revisó los datos de tu PC", "", ""
    if nombre == "diagnosticar": return f"Revisó {({'wifi': 'el Wi-Fi', 'sonido': 'el sonido'}).get(a.get('area'), a.get('area', ''))}", "", ""
    if nombre == "leer_ajuste": return f"Miró {CATALOGO.get(str(a.get('clave', '')), (str(a.get('clave', '')),))[0]}", "", ""
    return nombre, json.dumps(a, ensure_ascii=False), "Listo"

# El fondo no tiene valores fijos en el catálogo: Shade suele pedir un estilo («zen», «abstract», «tranquilo») que no es
# un archivo, y antes eso dejaba el escritorio sin fondo. Aquí se elige uno real de los fondos de Quantum.
FONDOS = Path(os.environ.get("QUANTUM_WALLPAPERS") or "/usr/share/backgrounds/quantum")
ANIMOS = [(r"tranquil|calm|zen|relaj|suave|seren|paz|abstract|minimal|simple|onda|agua|mar|azul", ["onda", "orbita", "nucleo"]),
          (r"clar|light|blanc|lumin", ["aurora"]),
          (r"oscur|dark|negr|noche", ["nucleo", "orbita", "quasar"]),
          (r"espacio|galax|agujero|estrell|universo|cosmo|rojo", ["quasar", "orbita", "pulsar"]),
          (r"libr|biblio|lectur|estudi", ["biblioteca"])]
def resolver_fondo(v, actual=None):
    try: disponibles = {f.stem.lower(): f for f in FONDOS.iterdir() if f.suffix.lower() in (".jpg", ".jpeg", ".png", ".webp")}
    except OSError: return v
    t = str(v or "").strip()
    if t.startswith("/") and Path(t).is_file(): return t
    tl = t.lower()
    if Path(tl).stem in disponibles: return str(disponibles[Path(tl).stem])
    actual = Path(str(actual or "")).stem.lower()
    prefer = next((l for r, l in ANIMOS if re.search(r, tl)), ["onda", "orbita", "nucleo", "aurora", "quasar", "pulsar"])
    for n in prefer + sorted(disponibles):
        if n in disponibles and n != actual: return str(disponibles[n])
    return v
NOMBRES_EXTRA = {"appearance.wallpaper": "el fondo de pantalla"}

def corregir_valor(a):
    """Si Shade pide un valor que no existe para ese ajuste (p. ej. «cálido» para la Luz nocturna, que es sí/no), usa el más cercano."""
    k, v = a.get("clave"), a.get("valor")
    # a veces el modelo manda una lista (["abstract"]) o un objeto: se usa el primer valor, y la clave siempre como texto
    # (antes una lista como clave o valor rompía todo con «cannot use 'list' as a dict key»)
    if isinstance(k, list): k = k[0] if k else ""
    if isinstance(v, list): v = v[0] if v else ""
    if isinstance(k, dict) or isinstance(v, dict) or isinstance(v, list) or isinstance(k, list):
        k, v = str(k), json.dumps(v, ensure_ascii=False) if isinstance(v, (dict, list)) else v
    k = k if isinstance(k, str) else str(k or "")
    if k == "appearance.wallpaper": v = resolver_fondo(v, acciones.leer_ajuste(k))
    a = {**a, "clave": k, "valor": v}
    validos = list(CATALOGO.get(k, (None, {}))[1])
    if not validos or v in validos: return a
    if set(validos) <= {True, False}:
        no = isinstance(v, str) and re.search(r"\b(no|off|apag|desactiv|quit|false)", v.lower())
        return {**a, "valor": not no}
    if isinstance(v, str):
        for x in validos:
            if str(x).lower() == v.lower(): return {**a, "valor": x}
    return a

def ejecutar_mirar(nombre, a):
    if nombre == "info_pc": return info_pc()
    if nombre == "diagnosticar": return diagnosticar(a.get("area", ""))
    if nombre == "leer_ajuste":
        k = str(a.get("clave", ""))
        v = acciones.leer_ajuste(k)
        return {"clave": k, "valor": AJUSTES.get(k) if v is None else v}
    if nombre == "buscar_web":
        q = a.get("consulta") or a.get("texto") or next(iter(a.values()), "")
        subprocess.Popen(["xdg-open", "https://duckduckgo.com/?q=" + urllib.parse.quote(str(q))], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        return {"ok": True}
    if nombre == "abrir": return acciones.abrir(a.get("que", ""))[0]
    return {"ok": True}

import urllib.parse  # noqa: E402

# ---------- conversación con el modelo ----------
# Hilos para el modelo: los núcleos físicos menos uno (menos dos desde 6 núcleos), mínimo 2. Así siempre queda un
# núcleo libre para la ventana y el escritorio: con todos ocupados, escribir y desplazarse se sentía pesado
# (en un PC de 4 núcleos se usaban los 4). Ollama además corre con prioridad baja (ollama.service.d/quantum-shade.conf).
def _nucleos_fisicos():
    try:
        pares, fis = set(), "0"
        for l in open("/proc/cpuinfo"):
            if l.startswith("physical id"): fis = l.split(":")[1].strip()
            elif l.startswith("core id"): pares.add((fis, l.split(":")[1].strip()))
        if pares: return len(pares)
    except OSError:
        pass
    n = os.cpu_count() or 8
    return n // 2 if n >= 8 else n
_fis = _nucleos_fisicos()
HILOS = int(os.environ.get("SHADE_HILOS") or max(2, _fis - (2 if _fis >= 6 else 1)))
class Turno(QThread):
    """Genera la respuesta de Shade, ejecuta herramientas y repite hasta que no haya más llamadas."""
    evento = pyqtSignal(str)

    def __init__(self, puente, chat, modelo, pensar):
        super().__init__()
        self.p, self.chat, self.modelo, self.pensar = puente, chat, modelo, pensar
        self.parar = threading.Event()
        self.respuesta = None
        self.decidido = threading.Event()

    def emitir(self, **d): self.evento.emit(json.dumps(d, ensure_ascii=False))

    def stream(self, prompt):
        cfg = MODELOS[self.modelo]
        largo = (14000 if self.pensar else 12000) if self.modelo == "orion" else (3000 if self.pensar else 1200)
        cuerpo = {"model": nombre_ollama(self.modelo), "prompt": prompt, "raw": True, "stream": True, "keep_alive": "60m",
                  "options": {**muestreo(self.modelo, self.pensar), "num_ctx": cfg["ctx"],
                              "num_predict": largo, "stop": ["<|im_end|>", "<|im_start|>", "<|endoftext|>"],
                              # deja núcleos libres para que el PC no se ponga pesado mientras piensa
                              "num_thread": HILOS}}
        req = urllib.request.Request(OLLAMA + "/api/generate", data=json.dumps(cuerpo).encode(), headers={"Content-Type": "application/json"})
        with urllib.request.urlopen(req, timeout=600) as r:
            for linea in r:
                if self.parar.is_set(): return
                d = json.loads(linea)
                if d.get("error"): raise RuntimeError(d["error"])
                if d.get("done") and self.p and d.get("prompt_eval_count", 0) > 200 and d.get("prompt_eval_duration"):
                    self.p.vel_lectura = d["prompt_eval_count"] / (d["prompt_eval_duration"] / 1e9)
                yield d.get("response", "")
                if d.get("done"): return

    def run(self):
        try: self._run()
        except Exception as e:
            msg = str(e)
            if "Connection refused" in msg or "urlopen error" in msg: msg = "No pude conectarme con Ollama. Revisa que esté funcionando (systemctl status ollama)."
            elif "not found" in msg.lower() or "404" in msg: msg = "Falta descargar este modelo de Shade: usa el botón «Descargar» de arriba."
            self.emitir(op="error", texto=msg)
        self.emitir(op="fin")

    def _run(self):
        msgs = self.chat["mensajes"]
        carpeta = self.chat.setdefault("carpeta", str(self.p.carpeta if self.p else orion.INICIO))
        sistema, tools = sistema_de(self.modelo, carpeta), herramientas_de(self.modelo)
        if self.p:
            sistema += self.chat.setdefault("memoria", self.p.memoria.texto_prompt())
            self.p.memoria_pedido(self.chat, msgs[-1]["content"])
        empujon = False
        for _ in range(MODELOS[self.modelo]["rondas"]):      # rondas de herramientas por mensaje
            ultimo = next(m for m in reversed(msgs) if m["role"] == "user")
            datos = buscar_ficha(ultimo["content"])
            envio = [{"role": "system", "content": sistema}] + [dict(m) for m in msgs]
            if datos:                                        # la ficha va pegada al mensaje (no al sistema) para no perder la caché
                for m in reversed(envio):
                    if m["role"] == "user":
                        m["content"] += "\n\n[Datos de Quantum para responder, no los menciones como «datos»: " + " ".join(datos) + "]"
                        break
            if empujon:                                      # no se guarda en el chat: solo va en esta ronda
                envio.append({"role": "user", "content": "[Sigue: haz ahora lo que anunciaste llamando a la herramienta. No repitas el anuncio.]"})
            prompt = armar_prompt([self._limpio(m) for m in envio], self.pensar, tools)
            nuevos = len(prompt) - len(os.path.commonprefix([prompt, self.p.ultimo_prompt])) if self.p else len(prompt)
            leer = max(1, round(nuevos / 3.6))                 # ~3,6 caracteres por token en español
            vel = self.p.vel_lectura if self.p else 35.0
            if self.p: self.p.ultimo_prompt = prompt
            self.emitir(op="ia", pensar=self.pensar, leer=leer, eta=round(leer / vel + 1.5, 1))
            salida, ini, t_razon, n_tok, t_vivo, t_primer, t_envio = "", time.time(), None, 0, 0.0, None, 0.0
            for trozo in self.stream(prompt):
                salida += trozo
                if self.pensar and t_razon is None and "</think>" in salida: t_razon = time.time() - ini
                n_tok += 1
                if t_primer is None: t_primer = time.time()
                # a la interfaz le llega el texto ~20 veces por segundo, no con cada token: rearmar el mensaje
                # entero por token hacía que escribir y desplazarse se sintiera pesado (cerrar_ia manda el final)
                if time.time() - t_envio < 0.05: continue
                t_envio = time.time()
                razon, texto, _, escribiendo = separar(salida, self.pensar)
                # la llamada que está escribiendo, en vivo (máx. ~10 veces por segundo para no saturar la interfaz)
                vivo = ""
                if escribiendo and time.time() - t_vivo > 0.1:
                    t_vivo = time.time()
                    b = borrador(salida)
                    if b: vivo = json.dumps(self._vivo(b, n_tok, time.time() - t_primer), ensure_ascii=False)
                elif escribiendo:
                    continue
                self.emitir(op="trozo", razon=razon, texto=texto, accion=escribiendo, segs=round(t_razon or (time.time() - ini)),
                            pensando=self.pensar and "</think>" not in salida, vivo=vivo)
            if self.parar.is_set():
                razon, texto, _, _ = separar(salida, self.pensar)
                msgs.append({"role": "assistant", "content": texto or "(detenido)"}); return
            razon, texto, llamadas, _ = separar(salida, self.pensar)
            m = {"role": "assistant", "content": texto}
            if razon: m["reasoning_content"] = razon
            if llamadas: m["tool_calls"] = llamadas
            msgs.append(m)
            self.emitir(op="cerrar_ia", texto=texto, razon=razon, segs=round(t_razon or 0))
            if not llamadas:
                if self.modelo == "orion" and not empujon and ANUNCIO.search(texto) and not texto.rstrip().endswith("?"):
                    empujon = True; continue
                if self.p: self.p.memoria_anotar(self.chat, self.modelo, [self._limpio(x) for x in envio] + [self._limpio(m)], tools)
                return
            empujon = False
            for ll in llamadas:
                n, a = ll["function"]["name"], ll["function"]["arguments"]
                if self.modelo == "orion":
                    res = self.herramienta_orion(n, a, carpeta)
                    if res is None: return                   # se detuvo
                    msgs.append({"role": "tool", "name": n, "content": json.dumps(res, ensure_ascii=False)})
                    continue
                if n == "cambiar_ajuste": a = ll["function"]["arguments"] = corregir_valor(a)
                titulo, detalle, listo = describir(n, a)
                if n in SOLO_MIRAN:
                    res = ejecutar_mirar(n, a)
                    self.emitir(op="chip", icono=ICONOS.get(n, "build"), texto=titulo)
                else:
                    self.respuesta = None; self.decidido.clear()
                    aid = uuid.uuid4().hex[:8]
                    self.emitir(op="tarjeta", icono=ICONOS.get(n, "build"), titulo=titulo, detalle=detalle, listo=listo, real=True, aid=aid)
                    while not self.decidido.wait(.2):
                        if self.parar.is_set(): return
                    if self.respuesta:
                        res, deshacer = acciones.hacer(n, a)
                        if deshacer and self.p: self.p.deshacer_de[aid] = deshacer
                        if res.get("ok") is False: listo = "No se pudo: " + res.get("motivo", "")
                        elif res.get("nota"): listo = res["nota"]
                        self.emitir(op="tarjeta_lista", listo=listo, salida=res.get("salida", ""), deshacer=bool(deshacer), error=res.get("ok") is False)
                    else:
                        res = {"ok": False, "motivo": "La persona eligió «Ahora no»"}
                        self.emitir(op="tarjeta_no")
                msgs.append({"role": "tool", "name": n, "content": json.dumps(res, ensure_ascii=False)})

    def _vivo(self, b, n_tok, segs):
        """Resumen de la acción que Orion está escribiendo, para la tarjeta en vivo."""
        a, h = b["args"], b["herr"]
        ruta = a.get("ruta") or a.get("origen") or a.get("destino") or ""
        if h == "crear_archivo":
            titulo, codigo = "Escribiendo " + (ruta or "un archivo"), a.get("contenido", "")
        elif h == "editar_archivo":
            titulo, codigo = "Editando " + (ruta or "un archivo"), a.get("reemplazar", a.get("nuevo", ""))
        elif h == "ejecutar_comando":
            titulo, codigo = "Preparando un comando", a.get("comando", "")
        elif h == "preguntar":
            titulo, codigo = "Preparando una pregunta", a.get("pregunta", "")
        elif h == "abrir":
            titulo, codigo = "Abriendo " + (ruta or "algo"), ""
        elif h in ("borrar", "mover"):
            titulo, codigo = ("Preparando borrar " if h == "borrar" else "Preparando mover ") + ruta, ""
        elif h:
            titulo, codigo = "Preparando " + h.replace("_", " "), ""
        else:
            titulo, codigo = "Preparando una acción", ""
        lineas = codigo.split("\n")
        ext = os.path.splitext(ruta)[1].lower().lstrip(".")
        lang = {"py": "py", "html": "html", "htm": "html", "css": "css", "js": "js", "mjs": "js", "ts": "ts", "json": "json", "sh": "sh",
                "bash": "sh", "md": "md", "c": "c", "h": "c", "cpp": "cpp", "rs": "rs", "qml": "qml", "java": "java", "go": "go"}.get(ext, "sh" if h == "ejecutar_comando" else "txt")
        accion, _, _ = titulo.partition(" ")
        return {"herr": h, "titulo": titulo, "ruta": ruta, "accion": accion, "archivo": os.path.basename(ruta) if ruta else titulo.partition(" ")[2],
                "carpeta": orion.corta(os.path.dirname(os.path.expanduser(ruta))) if "/" in ruta else "", "lang": lang, "codigo": "\n".join(lineas[-16:]), "lineas": len(lineas) if codigo else 0,
                "chars": len(codigo), "tps": round(n_tok / max(segs, 0.1), 1), "icono": orion.ICONOS.get(h, "build")}

    def esperar(self):
        """Espera la decisión de la persona (tarjeta o pregunta). Devuelve False si se detuvo."""
        while not self.decidido.wait(.2):
            if self.parar.is_set(): return False
        return not self.parar.is_set()

    def herramienta_orion(self, n, a, carpeta):
        if n in orion.SOLO_MIRAN:
            res = orion.ejecutar_mirar(n, a, carpeta)
            self.emitir(op="chip", icono=orion.ICONOS.get(n, "build"), texto=orion.describir_mirar(n, a) + (" (no se pudo)" if res.get("ok") is False else ""))
            return res
        if n == "preguntar":
            ops = a.get("opciones") or []
            if isinstance(ops, str): ops = [o.strip() for o in re.split(r"[\n,;]", ops) if o.strip()]
            self.respuesta = None; self.decidido.clear()
            self.emitir(op="pregunta", texto=str(a.get("pregunta", "")), opciones=[str(o) for o in ops][:4])
            if not self.esperar(): return None
            self.emitir(op="pregunta_lista", respuesta=str(self.respuesta))
            return {"respuesta": str(self.respuesta)}
        if n == "abrir":
            return self._abrir(a, carpeta)
        titulo, detalle, listo, diff, error = orion.preparar(n, a, carpeta)
        if error:
            self.emitir(op="chip", icono="error", texto="Orion se equivocó en un paso y lo va a corregir")
            return {"ok": False, "error": error}
        aid = uuid.uuid4().hex[:8]
        if n == "ejecutar_comando":
            return self._comando(a, carpeta, titulo, detalle, aid)
        self.respuesta = None; self.decidido.clear()
        self.emitir(op="tarjeta", icono=orion.ICONOS.get(n, "build"), titulo=titulo, detalle=detalle, listo=listo, diff=diff, real=True, aid=aid)
        if not self.esperar(): return None
        if not self.respuesta:
            self.emitir(op="tarjeta_no")
            return {"ok": False, "motivo": "La persona eligió «Ahora no»"}
        res, salida, deshacer = orion.hacer(n, a, carpeta)
        if deshacer and self.p: self.p.deshacer_de[aid] = deshacer
        if n == "ejecutar_comando":
            listo = ("Terminó bien" if res.get("ok") else f"Terminó con error (código {res.get('codigo')})") + f" · {res.get('segundos', 0)} s"
        elif res.get("ok") is False:
            listo = "No se pudo: " + res.get("error", "")
        self.emitir(op="tarjeta_lista", listo=listo, salida=salida, deshacer=bool(deshacer), error=res.get("ok") is False)
        return res

    def _comando(self, a, carpeta, titulo, detalle, aid):
        """Comandos al estilo de una terminal: se confirma (o no, si ya se permitió «Siempre» en este chat) y la salida se ve en vivo."""
        cmd = str(a.get("comando", ""))
        prog = orion.programa_de(cmd)
        permitidos = self.chat.setdefault("permitidos", [])
        auto = bool(prog) and prog in permitidos
        self.respuesta = None; self.decidido.clear()
        self.emitir(op="tarjeta", icono="terminal", titulo=titulo, detalle=detalle, listo="", diff="", real=True, aid=aid,
                    siempre=prog, auto=auto)
        if not auto:
            if not self.esperar(): return None
            if not self.respuesta:
                self.emitir(op="tarjeta_no")
                return {"ok": False, "motivo": "La persona eligió «Ahora no»"}
            if self.respuesta == "siempre" and prog and prog not in permitidos: permitidos.append(prog)
        try: dd = orion.resolver(a.get("carpeta"), carpeta)
        except orion.Prohibido as e:
            self.emitir(op="tarjeta_lista", listo="No se pudo: " + str(e), salida="", deshacer=False, error=True)
            return {"ok": False, "error": str(e)}
        fondo = str(a.get("segundo_plano", "")).lower() in ("true", "1", "sí", "si")
        res, salida = orion.lanzar(cmd, dd, lambda t, seg: self.emitir(op="salida_vivo", salida=t, segs=round(seg)), self.parar, fondo)
        if res.get("sigue_corriendo"): listo = "Se abrió y sigue corriendo"
        else: listo = ("Terminó bien" if res.get("ok") else f"Terminó con error (código {res.get('codigo')})") + f" · {res.get('segundos', 0)} s"
        self.emitir(op="tarjeta_lista", listo=listo, salida=salida, deshacer=False, error=not res.get("ok"))
        return res

    def _abrir(self, a, carpeta):
        """Abrir un archivo o carpeta de la persona no cambia nada: se hace directo. Una página de internet se confirma."""
        r = str(a.get("ruta", "")).strip()
        if re.match(r"https?://", r):
            self.respuesta = None; self.decidido.clear()
            self.emitir(op="tarjeta", icono="open_in_new", titulo="Abrir una página", detalle=r, listo="", diff="", real=True, aid=uuid.uuid4().hex[:8])
            if not self.esperar(): return None
            if not self.respuesta:
                self.emitir(op="tarjeta_no"); return {"ok": False, "motivo": "La persona eligió «Ahora no»"}
        try: res = orion.abrir(r, carpeta)
        except orion.Prohibido as e: res = {"ok": False, "error": str(e)}
        if re.match(r"https?://", r): self.emitir(op="tarjeta_lista", listo="Abrió la página" if res.get("ok") else "No se pudo abrir", salida="", deshacer=False, error=not res.get("ok"))
        else: self.emitir(op="chip", icono="open_in_new", texto=("Abrió " + os.path.basename(res["abierto"].rstrip("/"))) if res.get("ok") else "No pudo abrir " + r)
        return res

    @staticmethod
    def _limpio(m):
        m = {k: v for k, v in m.items() if k in ("role", "content", "tool_calls", "reasoning_content", "name")}
        return m

def items_de(mensajes):
    """Convierte un chat guardado en los elementos que dibuja la interfaz."""
    items, resultados = [], [m for m in mensajes if m["role"] == "tool"]
    r = iter(resultados)
    for m in mensajes:
        if m["role"] == "user": items.append({"tipo": "yo", "texto": m["content"]})
        elif m["role"] == "assistant":
            if m.get("content") or m.get("reasoning_content"):
                items.append({"tipo": "ia", "texto": m.get("content", ""), "razon": m.get("reasoning_content", ""), "listo": True, "segs": 0})
            for ll in m.get("tool_calls", []):
                n, a = ll["function"]["name"], ll["function"]["arguments"]
                res = json.loads(next(r, {"content": "{}"})["content"] or "{}")
                if n in orion.ICONOS:
                    if n in orion.SOLO_MIRAN: items.append({"tipo": "chip", "icono": orion.ICONOS[n], "texto": orion.describir_mirar(n, a)})
                    elif n == "abrir": items.append({"tipo": "chip", "icono": "open_in_new", "texto": "Abrió " + os.path.basename(str(a.get("ruta", "")).rstrip("/"))})
                    elif n == "ejecutar_comando" and "codigo" in res:
                        items.append({"tipo": "accion", "icono": "terminal", "titulo": "Ejecutar un comando", "detalle": str(a.get("comando", "")), "real": True,
                                      "listo": "Se abrió y sigue corriendo" if res.get("sigue_corriendo") else ("Terminó bien" if res.get("ok") else f"Terminó con error (código {res.get('codigo')})"),
                                      "salida": "\n".join(str(res.get("salida", "")).splitlines()[-14:]), "estado": "hecha" if res.get("ok") else "no"})
                    elif n == "preguntar": items.append({"tipo": "pregunta", "texto": a.get("pregunta", ""), "opciones": a.get("opciones", []), "elegida": res.get("respuesta", "")})
                    elif "error" in res and "codigo" not in res: pass
                    else:
                        t = {"crear_archivo": "Archivo: ", "editar_archivo": "Editó ", "borrar": "Papelera: ", "mover": "Movió ", "ejecutar_comando": "Comando: "}[n]
                        items.append({"tipo": "accion", "icono": orion.ICONOS[n], "titulo": t + str(a.get("ruta") or a.get("origen") or a.get("comando", "")),
                                      "detalle": "", "listo": "", "real": True, "estado": "hecha" if res.get("ok") or "codigo" in res else "no"})
                    continue
                titulo, detalle, listo = describir(n, a)
                if n in SOLO_MIRAN: items.append({"tipo": "chip", "icono": ICONOS.get(n, "build"), "texto": titulo})
                else: items.append({"tipo": "accion", "icono": ICONOS.get(n, "build"), "titulo": titulo, "detalle": detalle, "listo": listo,
                                    "estado": "hecha" if res.get("ok") else "no"})
    return items

# ---------- puente con la interfaz ----------
class Puente(QObject):
    evento = pyqtSignal(str)

    def __init__(self):
        super().__init__()
        DATOS.mkdir(parents=True, exist_ok=True)
        self.archivo = DATOS / "chats.json"
        try: self.chats = json.loads(self.archivo.read_text())
        except Exception: self.chats = []
        self.actual = None
        self.turno = None
        self.ajustes = DATOS / "ajustes.json"
        try: self.modelo = json.loads(self.ajustes.read_text()).get("modelo", "oxygen")
        except Exception: self.modelo = "oxygen"
        if self.modelo not in VISIBLES: self.modelo = "oxygen"
        self.ultimo_prompt, self.vel_lectura = "", 35.0
        self.carpeta = orion.INICIO
        self.deshacer_de = {}
        self.memoria = mem.Memoria(DATOS / "memoria.json")
        self.aprendiendo = threading.Event()
        self.neuron = NeuronShade(self.emitir)

    def guardar(self):
        tmp = self.archivo.with_suffix(".tmp"); tmp.write_text(json.dumps(self.chats, ensure_ascii=False)); tmp.replace(self.archivo)

    def emitir(self, **d): self.evento.emit(json.dumps(d, ensure_ascii=False))

    @pyqtSlot(result=str)
    def lista(self):
        return json.dumps([{"cid": c["id"], "titulo": c["titulo"], "fecha": c["fecha"]} for c in sorted(self.chats, key=lambda c: -c["fecha"])], ensure_ascii=False)

    @pyqtSlot(result=str)
    def nombreUsuario(self):
        n = _sh("getent passwd $USER | cut -d: -f5 | cut -d, -f1") or os.environ.get("USER", "")
        return n.split()[0] if n else ""

    @pyqtSlot(str)
    def elegirModelo(self, m):
        if m not in VISIBLES or m == self.modelo: return
        antes = nombre_ollama(self.modelo)
        self.modelo = m
        try: self.ajustes.write_text(json.dumps({"modelo": m}))
        except Exception: pass
        if m == "neuron":
            self.detener(); self.actual = None
        def cambiar():
            if m == "neuron":
                self.neuron.arrancar()
            else:
                self.neuron.parar()
            # saca de la memoria el modelo anterior: con 13-16 GB de RAM no caben dos a la vez (Orion solo ocupa ~7 GB)
            if antes != nombre_ollama(m):
                try: urllib.request.urlopen(urllib.request.Request(OLLAMA + "/api/generate", data=json.dumps({"model": antes, "keep_alive": 0}).encode(),
                                                                   headers={"Content-Type": "application/json"}), timeout=30).read()
                except Exception: pass
            self.precalentar()
        threading.Thread(target=cambiar, daemon=True).start()

    def precalentar(self):
        """Carga el modelo y deja en caché el mensaje de sistema (son ~2.300 tokens), para que la primera respuesta sea rápida."""
        cfg = MODELOS[self.modelo]
        if not self.revisar_modelo(): return
        carpeta = self.actual.get("carpeta", str(self.carpeta)) if self.actual else str(self.carpeta)
        prompt = armar_prompt([{"role": "system", "content": sistema_de(self.modelo, carpeta) + self.memoria.texto_prompt()}, {"role": "user", "content": "hola"}],
                              False, herramientas_de(self.modelo))
        cuerpo = {"model": nombre_ollama(self.modelo), "prompt": prompt, "raw": True, "stream": False, "keep_alive": "60m", "options": {"num_predict": 1, "num_ctx": cfg["ctx"], "num_thread": HILOS}}
        self.ultimo_prompt = prompt
        self.emitir(op="estado", texto="Preparando Shade…")
        try:
            urllib.request.urlopen(urllib.request.Request(OLLAMA + "/api/generate", data=json.dumps(cuerpo).encode(),
                                                          headers={"Content-Type": "application/json"}), timeout=600).read()
            self.emitir(op="estado", texto="")
        except Exception as e:
            self.emitir(op="estado", texto="Ollama no responde o falta el modelo" if "404" in str(e) or "refused" in str(e) else "")

    def revisar_modelo(self):
        """Si falta el modelo elegido, la interfaz muestra el botón para descargarlo. Devuelve True si está."""
        if falta(self.modelo):
            self.emitir(op="falta_modelo", modelo=self.modelo, tam=DESCARGA[self.modelo][1])
            self.emitir(op="estado", texto="")
            return False
        self.emitir(op="modelo_listo")
        return True

    @pyqtSlot(str)
    def descargarModelo(self, m):
        if m not in DESCARGA or getattr(self, "_bajando", False): return
        self._bajando = True
        def bajar():
            origen = DESCARGA[m][0]
            try:
                with _ollama("/api/pull", {"model": origen, "stream": True}, timeout=3600) as r:
                    ultimo = 0
                    for linea in r:
                        d = json.loads(linea)
                        if d.get("error"): raise RuntimeError(d["error"])
                        if d.get("total"):
                            p = d.get("completed", 0) / d["total"]
                            if p - ultimo > .005 or p >= 1:
                                ultimo = p; self.emitir(op="descarga", p=round(p, 3))
                _ollama("/api/copy", {"source": origen, "destination": MODELOS[m]["ollama"]}).read()
                try: urllib.request.urlopen(urllib.request.Request(OLLAMA + "/api/delete", data=json.dumps({"model": origen}).encode(),
                                                                   headers={"Content-Type": "application/json"}, method="DELETE"), timeout=30).read()
                except Exception: pass
                _instalados["t"] = 0
                self.emitir(op="descarga_lista")
                if self.modelo == m: self.precalentar()
            except Exception as e:
                msg = str(e)
                if "refused" in msg or "urlopen" in msg: msg = "Ollama no está funcionando. Reinicia el PC o abre una terminal y escribe: systemctl start ollama"
                elif "space" in msg.lower(): msg = "No hay espacio suficiente en el disco."
                else: msg = "No se pudo descargar. Revisa tu conexión a internet e inténtalo de nuevo."
                self.emitir(op="descarga_error", texto=msg)
            finally:
                self._bajando = False
        threading.Thread(target=bajar, daemon=True).start()

    @pyqtSlot()
    def nuevoChat(self):
        self.detener(); self.actual = None

    @pyqtSlot(str, result=str)
    def abrirChat(self, cid):
        self.detener()
        self.actual = next((c for c in self.chats if c["id"] == cid), None)
        if self.actual and self.modelo == "neuron":           # deja a Neuron para abrir un chat de Shade
            self.modelo = "oxygen"; self.neuron.parar()
        if self.actual:                                       # vuelve al modelo con que se hizo el chat
            mo = self.actual.get("modelo") or modelo_adivinado(self.actual)
            if mo: self.actual["modelo"] = mo; self.elegirModelo(mo)
        return json.dumps(items_de(self.actual["mensajes"]) if self.actual else [], ensure_ascii=False)

    @pyqtSlot(result=str)
    def modeloActual(self): return self.modelo

    @pyqtSlot()
    def arrancar(self):
        """Al abrir Shade, deja cargado el último modelo usado para que el primer mensaje no espere."""
        threading.Thread(target=self.precalentar, daemon=True).start()

    @pyqtSlot(str)
    def borrarChat(self, cid):
        if self.actual and self.actual["id"] == cid: self.nuevoChat()
        self.chats = [c for c in self.chats if c["id"] != cid]; self.guardar()

    @pyqtSlot(result=str)
    def neuronHistorial(self):
        return json.dumps(self.neuron.historial(), ensure_ascii=False)

    @pyqtSlot()
    def neuronCarino(self): self.neuron.carino()

    @pyqtSlot()
    def neuronDespertar(self):
        """Al abrir Shade con Neuron elegida (o al volver a ella), que despierte."""
        if self.modelo == "neuron": threading.Thread(target=self.neuron.arrancar, daemon=True).start()

    def cerrar(self): self.neuron.parar()

    @pyqtSlot(str, bool)
    def enviar(self, texto, pensar):
        texto = texto.strip()
        if self.modelo == "neuron":
            self.neuron.hablar(texto)
            return
        if not texto or (self.turno and self.turno.isRunning()): return
        if not self.actual:
            titulo = re.sub(r"\s+", " ", texto)[:48].rstrip(" ,.;:¿?¡!")
            self.actual = {"id": uuid.uuid4().hex[:10], "titulo": titulo[:1].upper() + titulo[1:], "fecha": time.time(), "mensajes": []}
            self.chats.append(self.actual)
            self.emitir(op="chats")
        self.actual["fecha"] = time.time()
        self.actual["modelo"] = self.modelo
        self.actual["mensajes"].append({"role": "user", "content": texto})
        self.aprendiendo.clear()                              # si estaba revisando chats antiguos, para: el chat tiene prioridad
        self.turno = Turno(self, self.actual, self.modelo, bool(pensar and MODELOS[self.modelo]["puede_pensar"]))
        self.turno.evento.connect(self.evento)
        self.turno.finished.connect(self.guardar)
        self.turno.start()

    @pyqtSlot()
    def detener(self):
        if self.turno and self.turno.isRunning():
            self.turno.parar.set(); self.turno.decidido.set(); self.turno.wait(3000)

    @pyqtSlot()
    def decidirSiempre(self):
        if self.turno: self.turno.respuesta = "siempre"; self.turno.decidido.set()

    @pyqtSlot(bool)
    def decidir(self, si):
        if self.turno: self.turno.respuesta = si; self.turno.decidido.set()

    @pyqtSlot(str)
    def responder(self, texto):
        """Respuesta a una pregunta de Orion (una opción o lo que escribió la persona)."""
        if self.turno: self.turno.respuesta = texto; self.turno.decidido.set()

    @pyqtSlot(str, result=bool)
    def deshacer(self, aid):
        f = self.deshacer_de.pop(aid, None)
        if not f: return False
        try: f(); return True
        except Exception: return False

    @pyqtSlot(result=str)
    def carpetaActual(self):
        c = self.actual.get("carpeta") if self.actual and self.actual.get("carpeta") else str(self.carpeta)
        return orion.corta(c)

    @pyqtSlot(str, result=str)
    def elegirCarpeta(self, url):
        p = Path(QUrl(url).toLocalFile() if url.startswith("file:") else os.path.expanduser(url)).resolve()
        if p != orion.INICIO and orion.INICIO not in p.parents: return "fuera"
        self.carpeta = p
        if self.actual: self.actual["carpeta"] = str(p); self.guardar()
        return orion.corta(p)

    @pyqtSlot(result=str)
    def carpetaUrl(self):
        return QUrl.fromLocalFile(str(self.carpeta)).toString()

    @pyqtSlot(str)
    def copiar(self, t):
        QGuiApplication.clipboard().setText(t)


    # ------------------------------------------------------------ memoria
    def _aviso_recuerdo(self, accion, r):
        self.emitir(op="recuerdo", accion=accion, id=r["id"], texto=r["texto"], dato=json.dumps(r, ensure_ascii=False))

    def memoria_pedido(self, chat, texto):
        """«Recuerda que…» / «olvida que…» se hacen al tiro, sin esperar al modelo. Además suma usos a lo relacionado."""
        if not self.memoria.activa: return
        tipo, cuerpo = mem.pedido(texto)
        if tipo == "recordar":
            texto = mem.tercera_persona(cuerpo)
            r, estado = self.memoria.agregar(texto, mem.tema_de(texto), chat["id"], "pedido")
            if r and estado != "igual": self._aviso_recuerdo(estado, r)
        elif tipo == "olvidar":
            r = self.memoria.mas_parecido(cuerpo, chat["id"])
            if r: self.memoria.olvidar(r["id"]); self._aviso_recuerdo("olvidado", r)
        self.memoria.usar(texto)

    def memoria_anotar(self, chat, modelo, mensajes, tools):
        """Después de responder, en segundo plano: si la persona habló de sí misma, el modelo anota lo nuevo."""
        ultimo = next((m["content"] for m in reversed(chat["mensajes"]) if m["role"] == "user"), "")
        if not self.memoria.activa or not mem.vale_la_pena(ultimo): return
        def trabajo():
            try: nuevos = extraer_recuerdos(modelo, mensajes + [{"role": "user", "content": mem.INSTRUCCION}], tools)
            except Exception: return
            suyo = "\n".join(m["content"] for m in chat["mensajes"] if m["role"] == "user" and isinstance(m.get("content"), str))
            for texto, tema in nuevos:
                if not mem.apoyado(texto, suyo): continue
                r, estado = self.memoria.agregar(texto, tema, chat["id"])
                if r and estado != "igual": self._aviso_recuerdo(estado, r)
        threading.Thread(target=trabajo, daemon=True).start()

    @pyqtSlot(result=str)
    def memoriaDatos(self): return json.dumps(mem.datos_mapa(self.memoria, self.chats), ensure_ascii=False)

    @pyqtSlot(str)
    def olvidarRecuerdo(self, rid):
        r = self.memoria.olvidar(rid)
        if r: self._aviso_recuerdo("olvidado", r)

    @pyqtSlot(str)
    def deshacerRecuerdo(self, rid):
        """Deshacer un «Recordó»: se olvida sin otro aviso."""
        if self.memoria.olvidar(rid): self.emitir(op="memoria")

    @pyqtSlot(str)
    def restaurarRecuerdo(self, dato):
        try: self.memoria.restaurar(json.loads(dato))
        except Exception: return
        self.emitir(op="memoria")

    @pyqtSlot(str, str, result=bool)
    def editarRecuerdo(self, rid, texto):
        ok = self.memoria.editar(rid, texto)
        if ok: self.emitir(op="memoria")
        return ok

    @pyqtSlot(bool)
    def activarMemoria(self, si):
        self.memoria.activa = bool(si); self.memoria.guardar(); self.emitir(op="memoria")

    @pyqtSlot()
    def borrarMemoria(self):
        self.memoria.borrar_todo(); self.emitir(op="memoria")

    @pyqtSlot()
    def aprenderDeChats(self):
        """Revisa los chats anteriores (los mensajes de la persona) y anota lo importante. Para si la persona escribe."""
        if self.aprendiendo.is_set(): return
        pendientes = [c for c in sorted(self.chats, key=lambda c: c["fecha"]) if not c.get("memoria_revisado")]
        self.aprendiendo.set()
        def trabajo():
            nuevos = 0
            for i, c in enumerate(pendientes):
                if not self.aprendiendo.is_set(): break
                self.emitir(op="memoria_progreso", hecho=i, total=len(pendientes), nuevos=nuevos, fin=False)
                suyos = [m["content"] for m in c["mensajes"] if m["role"] == "user" and isinstance(m.get("content"), str)]
                if any(mem.vale_la_pena(t) for t in suyos):
                    texto = "\n".join("- " + t[:600] for t in suyos)[:3500]
                    try:
                        for t, tema in extraer_recuerdos(self.modelo, [{"role": "user", "content": "Mensajes que la persona te escribió en una conversación:\n"
                                                                                                    + texto + "\n\n" + mem.INSTRUCCION}], None):
                            if not mem.apoyado(t, texto): continue
                            r, estado = self.memoria.agregar(t, tema, c["id"])
                            if r and estado == "nuevo": nuevos += 1; self.emitir(op="memoria")
                    except Exception: pass
                c["memoria_revisado"] = True
            self.guardar(); self.aprendiendo.clear()
            self.emitir(op="memoria_progreso", hecho=len(pendientes), total=len(pendientes), nuevos=nuevos, fin=True)
        threading.Thread(target=trabajo, daemon=True).start()

    @pyqtSlot()
    def detenerAprender(self): self.aprendiendo.clear()


def main():
    os.environ.setdefault("QT_QUICK_CONTROLS_STYLE", "Basic")
    # una sola ventana: si Shade ya está abierto, se trae al frente
    from PyQt6.QtNetwork import QLocalServer, QLocalSocket
    otra = QLocalSocket(); otra.connectToServer("quantum-shade")
    if otra.waitForConnected(300):
        otra.write(b"mostrar"); otra.flush(); otra.waitForBytesWritten(300); sys.exit(0)
    app = QGuiApplication(sys.argv)
    app.setApplicationName("Shade"); app.setDesktopFileName("quantum-shade")
    app.setWindowIcon(QIcon(str(AQUI / "shade-oscuro.svg")))
    for f in (AQUI / "fonts").glob("*.ttf"): QFontDatabase.addApplicationFont(str(f))
    puente = Puente()
    motor = QQmlApplicationEngine()
    motor.rootContext().setContextProperty("shade", puente)
    motor.load(QUrl.fromLocalFile(str(AQUI / "qml/Main.qml")))
    if not motor.rootObjects(): sys.exit(1)
    ventana = motor.rootObjects()[0]
    QLocalServer.removeServer("quantum-shade")
    servidor = QLocalServer(); servidor.listen("quantum-shade")
    def traer():
        c = servidor.nextPendingConnection()
        if c: c.readAll(); c.disconnectFromServer()
        ventana.show(); ventana.raise_(); ventana.requestActivate()
    servidor.newConnection.connect(traer)
    threading.Thread(target=puente.precalentar, daemon=True).start()
    app.aboutToQuit.connect(puente.cerrar)
    sys.exit(app.exec())

if __name__ == "__main__":
    main()
