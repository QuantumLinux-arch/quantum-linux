"""Controles de juego para Fotón: cuáles hay, su batería, prueba de botones y palancas, y vibración.

Usa python-evdev (los controles conectados tienen permiso para la persona que está frente al PC).
Modo demostración para capturas: FOTON_DEMO_PADS=1."""
import os
import threading
import time
from pathlib import Path

try:
    import evdev
    from evdev import ecodes as E, ff
except ImportError:              # sin python-evdev: no se ven controles
    evdev = None

DEMO = os.environ.get("FOTON_DEMO_PADS") == "1"

# nombres de botones que se muestran en el dibujo del control
BUTTONS = {
    "BTN_SOUTH": "a", "BTN_EAST": "b", "BTN_NORTH": "y", "BTN_WEST": "x",
    "BTN_TL": "lb", "BTN_TR": "rb", "BTN_TL2": "lt_btn", "BTN_TR2": "rt_btn",
    "BTN_SELECT": "select", "BTN_START": "start", "BTN_MODE": "home",
    "BTN_THUMBL": "ls", "BTN_THUMBR": "rs",
    "BTN_DPAD_UP": "up", "BTN_DPAD_DOWN": "down", "BTN_DPAD_LEFT": "left", "BTN_DPAD_RIGHT": "right",
}
AXES = {"ABS_X": "lx", "ABS_Y": "ly", "ABS_RX": "rx", "ABS_RY": "ry", "ABS_Z": "lt", "ABS_RZ": "rt",
        "ABS_BRAKE": "lt", "ABS_GAS": "rt", "ABS_HAT0X": "hatx", "ABS_HAT0Y": "haty"}


def _kind(name):
    n = name.lower()
    if any(k in n for k in ("dualsense", "wireless controller", "dualshock", "playstation", "sony")):
        return "playstation"
    if "nintendo" in n or "pro controller" in n or "joy-con" in n:
        return "nintendo"
    return "xbox"


def batteries():
    """Baterías de dispositivos (controles, mouse…): [{name, percent, charging}]"""
    out = []
    for p in Path("/sys/class/power_supply").glob("*"):
        try:
            if (p / "scope").read_text().strip() != "Device":
                continue
            pct = int((p / "capacity").read_text()) if (p / "capacity").exists() else \
                {"Full": 100, "High": 80, "Normal": 55, "Low": 20, "Critical": 5}.get((p / "capacity_level").read_text().strip(), -1)
            status = (p / "status").read_text().strip() if (p / "status").exists() else ""
            model = (p / "model_name").read_text().strip() if (p / "model_name").exists() else p.name
            out.append({"name": model, "sys": p.name, "percent": pct, "charging": status == "Charging"})
        except (OSError, ValueError):
            continue
    return out


def _battery_for(name, uniq, bats):
    """La batería del control: por su dirección (uniq, la MAC en Bluetooth) o, si no, la de un driver de controles."""
    mac = (uniq or "").lower().replace(":", "")
    for b in bats:
        if mac and mac in (b["sys"] + b["name"]).lower().replace(":", ""):
            return b
    for b in bats:
        if any(k in (b["sys"] + " " + b["name"]).lower() for k in ("controller", "sony", "xpadneo", "gip", "nintendo", "joycon", "xbox")):
            return b
    return None


def pads():
    """Controles conectados: [{path, name, kind, rumble, battery, charging}]"""
    if DEMO:
        return [{"path": "demo", "name": "Xbox Wireless Controller", "kind": "xbox", "rumble": True, "battery": 72, "charging": False}]
    if evdev is None:
        return []
    bats, out = batteries(), []
    for path in evdev.list_devices():
        try:
            d = evdev.InputDevice(path)
            caps = d.capabilities()
            keys = caps.get(E.EV_KEY, [])
            if E.BTN_SOUTH not in keys and E.BTN_GAMEPAD not in keys:
                continue
            if any(k in d.name.lower() for k in ("motion sensors", "touchpad")):
                continue
            b = _battery_for(d.name, d.uniq, bats)
            out.append({"path": path, "name": d.name, "kind": _kind(d.name), "rumble": E.FF_RUMBLE in caps.get(E.EV_FF, []),
                        "battery": b["percent"] if b else -1, "charging": bool(b and b["charging"])})
            d.close()
        except OSError:
            continue
    return out


def rumble(path, ms=700):
    """Hace vibrar el control (fuerte y suave a la vez)."""
    if DEMO or evdev is None:
        return
    d = evdev.InputDevice(path)
    try:
        effect = ff.Effect(E.FF_RUMBLE, -1, 0, ff.Trigger(0, 0), ff.Replay(ms, 0),
                           ff.EffectType(ff_rumble_effect=ff.Rumble(strong_magnitude=0xC000, weak_magnitude=0xC000)))
        eid = d.upload_effect(effect)
        d.write(E.EV_FF, eid, 1)
        time.sleep(ms / 1000 + 0.1)
        d.erase_effect(eid)
    finally:
        d.close()


class Tester:
    """Lee los botones y palancas de un control en un hilo. on_change(estado) con
    {"buttons": [nombres apretados], "axes": {lx, ly, rx, ry: -1..1, lt, rt: 0..1, hatx, haty: -1/0/1}}."""

    def __init__(self, path, on_change):
        self.path, self._cb, self._stop = path, on_change, threading.Event()
        threading.Thread(target=self._loop, daemon=True).start()

    def stop(self):
        self._stop.set()

    def on_change(self, state):
        if not self._stop.is_set():
            self._cb(state)

    def _loop(self):
        state = {"buttons": [], "axes": {}}
        if DEMO:
            import math
            t = 0.0
            while not self._stop.is_set():
                t += 0.05
                state = {"buttons": ["a", "rb"] if int(t) % 2 else ["y"],
                         "axes": {"lx": math.sin(t) * 0.8, "ly": math.cos(t) * 0.8, "rx": 0.3, "ry": -0.5, "lt": 0.0, "rt": (math.sin(t) + 1) / 2, "hatx": 0, "haty": -1}}
                self.on_change(state)
                time.sleep(0.05)
            return
        try:
            d = evdev.InputDevice(self.path)
        except OSError:
            return
        # rango de cada palanca/gatillo: capabilities(absinfo=True) da pares (código, AbsInfo)
        info = {c: a for c, a in d.capabilities(absinfo=True).get(E.EV_ABS, [])}
        pressed = set()
        try:
            while not self._stop.is_set():
                r = d.read_one()
                if r is None:
                    time.sleep(0.008)
                    continue
                if r.type == E.EV_KEY:
                    names = E.BTN.get(r.code) or E.KEY.get(r.code) or ""
                    names = names if isinstance(names, list) else [names]
                    key = next((BUTTONS[n] for n in names if n in BUTTONS), None)
                    if key:
                        (pressed.add if r.value else pressed.discard)(key)
                        state["buttons"] = sorted(pressed)
                        self.on_change(dict(state))
                elif r.type == E.EV_ABS:
                    name = E.ABS.get(r.code, "")
                    name = name[0] if isinstance(name, list) else name
                    key = AXES.get(name)
                    a = info.get(r.code)
                    if key and a:
                        if key.startswith("hat"):
                            v = float(r.value)
                        elif key in ("lt", "rt"):
                            v = (r.value - a.min) / max(1, a.max - a.min)
                        else:
                            v = ((r.value - a.min) / max(1, a.max - a.min)) * 2 - 1
                        state["axes"] = {**state["axes"], key: round(v, 3)}
                        self.on_change(dict(state))
        except OSError:
            pass                       # se desconectó
        finally:
            d.close()
