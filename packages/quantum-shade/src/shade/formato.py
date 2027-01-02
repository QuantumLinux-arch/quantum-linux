# Formato de Qwen3.5 que usa Shade: armar el prompt (la misma plantilla del entrenamiento) y leer lo que escribe el modelo.
# Lo usan la app y los cuadernos de Kaggle, para que entrenar y usar sea idéntico.
import json, re, time
from pathlib import Path
import jinja2
from jinja2.sandbox import ImmutableSandboxedEnvironment

RAIZ = Path(__file__).resolve().parent.parent
_RUTA = next((p for p in [RAIZ / "kaggle/plantilla-qwen3.5.jinja", Path(__file__).with_name("plantilla-qwen3.5.jinja")] if p.exists()), None)

# ---------- plantilla de chat: la misma de Qwen3.5 que se usó para entrenar ----------
def _plantilla():
    env = ImmutableSandboxedEnvironment(trim_blocks=True, lstrip_blocks=True, extensions=["jinja2.ext.loopcontrols"])
    env.filters["tojson"] = lambda x, ensure_ascii=False, indent=None, separators=None, sort_keys=False: \
        json.dumps(x, ensure_ascii=ensure_ascii, indent=indent, separators=separators, sort_keys=sort_keys)
    env.globals["raise_exception"] = lambda m: (_ for _ in ()).throw(jinja2.exceptions.TemplateError(m))
    env.globals["strftime_now"] = lambda f: time.strftime(f)
    return env.from_string(_RUTA.read_text())
PLANTILLA = _plantilla()

def armar_prompt(mensajes, pensar, tools):
    return PLANTILLA.render(messages=mensajes, tools=tools, add_generation_prompt=True, enable_thinking=pensar,
                            bos_token="", eos_token="<|im_end|>")

# ---------- lectura de lo que escribe el modelo ----------
def valor(v):
    v = v.strip()
    if v in ("True", "true"): return True
    if v in ("False", "false"): return False
    try: return json.loads(v)
    except Exception: return v

def separar(salida, pensar):
    """Devuelve (razonamiento, texto visible, llamadas completas, ¿está escribiendo una llamada?)."""
    razon = ""
    if pensar:
        if "</think>" in salida: razon, salida = salida.split("</think>", 1)
        else: return salida.replace("<think>", "").strip(), "", [], False
        razon = razon.replace("<think>", "").strip()
    else:
        salida = re.sub(r"^\s*<think>\s*</think>\s*", "", salida)
    i = salida.find("<tool_call>")
    texto = (salida if i < 0 else salida[:i]).strip()
    llamadas = []
    for bloque in re.findall(r"<tool_call>(.*?)</tool_call>", salida, re.S):
        f = re.search(r"<function=([\w\-]+)>", bloque)
        if not f: continue
        args = {k: valor(v) for k, v in re.findall(r"<parameter=([\w\-]+)>\n?(.*?)\n?</parameter>", bloque, re.S)}
        llamadas.append({"type": "function", "function": {"name": f.group(1), "arguments": args}})
    escribiendo = i >= 0 and salida.count("<tool_call>") > salida.count("</tool_call>")
    return razon, texto, llamadas, escribiendo



def borrador(salida):
    """Lo que el modelo lleva escrito de la llamada que está escribiendo (para mostrarlo en vivo):
    {"herr": nombre, "args": {parámetro: texto hasta ahora}, "actual": parámetro que está escribiendo}."""
    i = salida.rfind("<tool_call>")
    if i < 0 or "</tool_call>" in salida[i:]:
        return None
    bloque = salida[i + len("<tool_call>"):]
    f = re.search(r"<function=([\w\-]+)>", bloque)
    args, actual = {}, ""
    for m in re.finditer(r"<parameter=([\w\-]+)>\n?(.*?)(\n?</parameter>|$)", bloque, re.S):
        args[m.group(1)] = m.group(2)
        if not m.group(3): actual = m.group(1)
    return {"herr": f.group(1) if f else "", "args": args, "actual": actual}
