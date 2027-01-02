#!/usr/bin/env python3
"""Pruebas reales de interacción en la VM: arrastrar pestañas en Archivos,
redimensionar por borde/esquina con el ratón virtual (uinput) y comprobar el
agarre invisible de quantum-decor en una ventana X11 (XWayland)."""
from __future__ import annotations

import glob
import json
import os
import socket
import struct
import subprocess
import sys
import time
from pathlib import Path

from evdev import UInput, ecodes as e

SOCK = os.environ.get("WAYFIRE_SOCKET") or (sorted(glob.glob("/run/user/1000/wayfire-*.socket")) or [""])[0]
RESULTS = []


def report(ok: bool, name: str, detail: str = "") -> None:
    RESULTS.append(ok)
    print(("RESULT PASS " if ok else "RESULT FAIL ") + name + ((" — " + detail) if detail else ""), flush=True)


def wf(method: str, data=None):
    body = json.dumps({"method": method, "data": data or {}}).encode()
    with socket.socket(socket.AF_UNIX) as s:
        s.settimeout(4)
        s.connect(SOCK)
        s.sendall(struct.pack("<I", len(body)) + body)
        hdr = b""
        while len(hdr) < 4:
            chunk = s.recv(4 - len(hdr))
            if not chunk:
                raise ConnectionError("WF IPC cerrado")
            hdr += chunk
        (n,) = struct.unpack("<I", hdr)
        buf = b""
        while len(buf) < n:
            buf += s.recv(n - len(buf))
        return json.loads(buf)


def views():
    try:
        return [v for v in wf("window-rules/list-views") if v.get("role") == "toplevel" and v.get("mapped") and not v.get("minimized") and v.get("layer") == "workspace"]
    except Exception:
        return []


def wait_view(title_part: str, app_part: str = "", timeout: float = 15.0):
    end = time.time() + timeout
    while time.time() < end:
        for v in views():
            title = str(v.get("title") or "")
            app = str(v.get("app-id") or "")
            if title_part.lower() in title.lower() and (not app_part or app_part.lower() in app.lower()):
                return v
        time.sleep(0.25)
    return None


def configure(v, x: int, y: int, w: int, h: int):
    try:
        wf("window-rules/configure-view", {"id": v["id"], "geometry": {"x": x, "y": y, "width": w, "height": h}})
        wf("window-rules/focus-view", {"id": v["id"]})
    except Exception as exc:
        print("configure falló:", exc, flush=True)
    time.sleep(0.5)
    for nv in views():
        if nv.get("id") == v["id"]:
            return nv
    time.sleep(0.4)
    for nv in views():
        if nv.get("id") == v["id"]:
            return nv
    return v


def geo(v):
    g = v.get("geometry") or {}
    return int(g.get("x", 0)), int(g.get("y", 0)), int(g.get("width", 0)), int(g.get("height", 0))


class Mouse:
    def __init__(self):
        self.ui = UInput({e.EV_REL: [e.REL_X, e.REL_Y], e.EV_KEY: [e.BTN_LEFT, e.BTN_MIDDLE]},
                         name="Quantum Test Mouse", bustype=3, vendor=0x1234, product=0x5678)
        time.sleep(1.2)

    def cursor(self):
        try:
            p = wf("window-rules/get_cursor_position").get("pos", {})
            return int(round(p.get("x", 0))), int(round(p.get("y", 0)))
        except Exception:
            return (0, 0)

    def rel(self, dx: int, dy: int):
        if dx:
            self.ui.write(e.EV_REL, e.REL_X, int(dx))
        if dy:
            self.ui.write(e.EV_REL, e.REL_Y, int(dy))
        self.ui.syn()

    def move_to(self, tx: int, ty: int, tol: int = 2, tries: int = 24) -> bool:
        prev = None
        for _ in range(tries):
            cx, cy = self.cursor()
            dx, dy = tx - cx, ty - cy
            if abs(dx) <= tol and abs(dy) <= tol:
                return True
            # Si nos pasamos (aceleración del puntero), reducir el paso
            stepx, stepy = dx, dy
            if prev is not None and (dx * prev[0] < 0 or dy * prev[1] < 0):
                stepx, stepy = int(dx * 0.5), int(dy * 0.5)
                if stepx == 0 and abs(dx) <= tol * 2:
                    stepx = 1 if dx > 0 else -1
                if stepy == 0 and abs(dy) <= tol * 2:
                    stepy = 1 if dy > 0 else -1
            self.rel(stepx, stepy)
            time.sleep(0.05)
            prev = (dx, dy)
        return False

    def press(self, btn=e.BTN_LEFT):
        self.ui.write(e.EV_KEY, btn, 1)
        self.ui.syn()
        time.sleep(0.12)

    def release(self, btn=e.BTN_LEFT):
        self.ui.write(e.EV_KEY, btn, 0)
        self.ui.syn()
        time.sleep(0.18)

    def click(self, x: int, y: int, btn=e.BTN_LEFT):
        self.move_to(x, y)
        self.press(btn)
        self.release(btn)
        time.sleep(0.25)

    def drag(self, x1: int, y1: int, x2: int, y2: int, steps: int = 6, hold: float = 0.25):
        self.move_to(x1, y1)
        self.press()
        time.sleep(hold)
        for i in range(1, steps + 1):
            tx = x1 + (x2 - x1) * i // steps
            ty = y1 + (y2 - y1) * i // steps
            self.move_to(tx, ty, tol=3, tries=8)
            time.sleep(0.045)
        time.sleep(0.15)
        self.release()
        time.sleep(0.35)

    def close(self):
        try:
            self.ui.close()
        except Exception:
            pass


def title_of(vid):
    for v in views():
        if v.get("id") == vid:
            return str(v.get("title") or "")
    return ""


def main() -> int:
    if not SOCK or not os.path.exists(SOCK):
        report(False, "wayfire_ipc", f"socket no encontrado: {SOCK}")
        return 1
    print("Wayfire IPC:", SOCK, flush=True)
    mouse = Mouse()
    files = None
    x11 = None
    try:
        # ---------------------------------------------------------- Archivos: pestañas
        # Cerrar cualquier Archivos que haya quedado de pruebas anteriores (timeout no siempre
        # mata a los nietos de runuser) y quedarnos con la ventana nueva por id.
        subprocess.run(["pkill", "-x", "quantum-files"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        time.sleep(0.8)
        prior_ids = {v.get("id") for v in views()}
        files = subprocess.Popen(["quantum-files", "/tmp", "/home/liveuser", "/etc"],
                                 stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        fv = None
        end = time.time() + 15
        while time.time() < end and not fv:
            for v in views():
                if v.get("id") not in prior_ids and "Archivos" in str(v.get("title") or ""):
                    fv = v
                    break
            if not fv:
                time.sleep(0.25)
        if not fv:
            fv = wait_view("Archivos", timeout=2)
        if not fv:
            report(False, "files_abre", "no apareció la ventana de Archivos")
        else:
            fv = configure(fv, 70, 70, 1000, 620)
            gx, gy, gw, gh = geo(fv)
            print("files view:", {k: fv.get(k) for k in ("id", "title", "app-id", "geometry", "base-geometry")}, flush=True)
            # pestañas compactas (Bloque 2): 36 px de barra, pestaña de 32 px, centro y=20
            tab_w = min(200, max(40, (gw - 240) / 3.0))
            step = tab_w + 4
            def tab_xy(i):
                return int(gx + 10 + step * i + tab_w / 2), int(gy + 20)
            # leer títulos de cada pestaña haciendo clic en cada una
            titles = []
            for i in range(3):
                x, y = tab_xy(i)
                mouse.click(x, y)
                time.sleep(0.35)
                titles.append(title_of(fv["id"]))
            print("títulos por pestaña antes:", titles, "tab_w=", tab_w, "geom=", (gx, gy, gw, gh), flush=True)
            titles_ok = len(set(titles)) == 3 and all(titles)
            # volver a la pestaña 0 y arrastrarla a la posición 2
            x0, y0 = tab_xy(0)
            x2, y2 = tab_xy(2)
            mouse.click(x0, y0)
            time.sleep(0.3)
            mouse.drag(x0, y0, x2, y2, steps=8, hold=0.35)
            time.sleep(0.5)
            after_drag_title = title_of(fv["id"])
            # clic en la posición 0: ahora debe contener la antigua pestaña 1
            mouse.click(x0, y0)
            time.sleep(0.35)
            t_new0 = title_of(fv["id"])
            # clic en la posición 2: debe contener la antigua pestaña 0
            mouse.click(x2, y2)
            time.sleep(0.35)
            t_new2 = title_of(fv["id"])
            reorder_ok = bool(titles_ok and after_drag_title == titles[0] and t_new0 == titles[1] and t_new2 == titles[0])
            report(reorder_ok, "files_arrastrar_pestanas",
                   f"antes={titles} tras_arrastrar={after_drag_title!r} clic0={t_new0!r} clic2={t_new2!r}")

            # ------------------------------------------------------ Archivos: resize por esquina y borde
            fv = next((v for v in views() if v.get("id") == fv["id"]), fv)
            gx, gy, gw, gh = geo(fv)
            mouse.drag(gx + gw - 4, gy + gh - 4, gx + gw + 110, gy + gh + 70, steps=6)
            fv = next((v for v in views() if v.get("id") == fv["id"]), fv)
            nx, ny, nw, nh = geo(fv)
            corner_ok = nw >= gw + 70 and nh >= gh + 40
            report(corner_ok, "files_resize_esquina", f"{gw}x{gh} -> {nw}x{nh}")
            gx, gy, gw, gh = nx, ny, nw, nh
            mouse.drag(gx + 3, gy + gh // 2, gx + 63, gy + gh // 2, steps=5)
            fv = next((v for v in views() if v.get("id") == fv["id"]), fv)
            lx, ly, lw, lh = geo(fv)
            edge_ok = lx >= gx + 25 and lw <= gw - 25
            report(edge_ok, "files_resize_borde_izquierdo", f"x={gx} w={gw} -> x={lx} w={lw}")
        try:
            wf("window-rules/close-view", {"id": fv["id"]})
        except Exception:
            pass
        if files:
            try:
                files.terminate()
            except Exception:
                pass

        # ---------------------------------------------------------- ventana X11 (XWayland) con decoración del servidor
        x11_code = Path("/tmp/qfix_x11win.py")
        x11_code.write_text(
            "import sys\n"
            "from PyQt6.QtWidgets import QApplication, QWidget\n"
            "app = QApplication(sys.argv)\n"
            "w = QWidget(); w.setWindowTitle('DecorTest'); w.resize(420, 300); w.show()\n"
            "sys.exit(app.exec())\n", encoding="utf-8")
        env = dict(os.environ)
        env["QT_QPA_PLATFORM"] = "xcb"
        env.setdefault("DISPLAY", ":1")
        x11 = subprocess.Popen([sys.executable, str(x11_code)], env=env,
                               stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        dv = wait_view("DecorTest", timeout=15)
        if not dv:
            report(False, "decor_ventana_x11", "no apareció DecorTest")
        else:
            dv = configure(dv, 90, 90, 520, 340)
            dx, dy, dw, dh = geo(dv)
            print("decor view:", {k: dv.get(k) for k in ("id", "title", "app-id", "geometry", "base-geometry")}, flush=True)
            # arrastrar la esquina inferior derecha desde 4 px dentro del borde exterior:
            # con border_size=1 el nodo de agarre antiguo no llegaba ahí; con resize_edge=8 sí.
            mouse.drag(dx + dw - 4, dy + dh - 4, dx + dw + 90, dy + dh + 65, steps=6)
            dv2 = next((v for v in views() if v.get("id") == dv["id"]), dv)
            ex, ey, ew, eh = geo(dv2)
            decor_corner = ew >= dw + 55 and eh >= dh + 35
            report(decor_corner, "decor_resize_esquina_x11", f"{dw}x{dh} -> {ew}x{eh}")
            # borde inferior (parte central, 4 px dentro del borde exterior)
            mouse.drag(ex + ew // 2, ey + eh - 4, ex + ew // 2, ey + eh + 55, steps=5)
            dv3 = next((v for v in views() if v.get("id") == dv["id"]), dv2)
            fx, fy, fw, fh = geo(dv3)
            decor_edge = fh >= eh + 30
            report(decor_edge, "decor_resize_borde_inferior_x11", f"{ew}x{eh} -> {fw}x{fh}")
        if x11:
            try:
                x11.terminate()
            except Exception:
                pass
    finally:
        mouse.close()
        if files:
            try:
                files.kill()
            except Exception:
                pass
        if x11:
            try:
                x11.kill()
            except Exception:
                pass
    passed = sum(1 for r in RESULTS if r)
    print(f"INTERACT_RESUMEN {passed}/{len(RESULTS)} OK", flush=True)
    return 0 if RESULTS and all(RESULTS) else 1


if __name__ == "__main__":
    sys.exit(main())
