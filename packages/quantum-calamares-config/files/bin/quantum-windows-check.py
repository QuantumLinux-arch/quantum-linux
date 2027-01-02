#!/usr/bin/env python3
"""Antes del instalador: revisa si Windows se puede achicar para instalar Quantum a su lado (arranque dual).
Calamares no puede achicar Windows si quedó en hibernación (o con «Inicio rápido»), si el disco está cifrado con
BitLocker o si no queda espacio libre. Aquí se avisa en simple y, cuando se puede, se arregla con un botón.
Sin Windows o si todo está bien, no muestra nada. Se ejecuta como root en el sistema en vivo.
Salida: 0 = abrir el instalador · 1 = la persona canceló."""
import json
import os
import re
import subprocess
import sys

try:
    from quantum_i18n import _
except ImportError:
    def _(s):
        return s

NEED_GB = 30            # lo mínimo para Quantum (lo mismo que pide el instalador)


def sh(cmd, **kw):
    return subprocess.run(cmd, capture_output=True, text=True, **kw)


def windows_parts():
    """particiones NTFS grandes o BitLocker (las chicas son de recuperación del sistema)."""
    out = sh(["lsblk", "-J", "-b", "-o", "NAME,PATH,FSTYPE,SIZE,LABEL,TYPE"]).stdout
    found = []

    def walk(n):
        for c in n.get("children", []) or []:
            walk(c)
        if n.get("type") == "part" and n.get("fstype") in ("ntfs", "BitLocker") and int(n.get("size") or 0) > 20 * 2 ** 30:
            found.append(n)
    for d in json.loads(out or "{}").get("blockdevices", []):
        walk(d)
    return found


def check(p):
    """devuelve (estado, GB que se pueden liberar). estado: ok | bitlocker | hibernado | sucio | poco"""
    if p["fstype"] == "BitLocker":
        return "bitlocker", 0
    probe = sh(["ntfs-3g.probe", "--readwrite", p["path"]]).returncode
    if probe == 14:
        return "hibernado", 0
    if probe == 15:
        return "sucio", 0
    info = sh(["ntfsresize", "--info", "--force", "--no-action", p["path"]]).stdout
    m = re.search(r"You might resize at (\d+) bytes", info)
    if not m:
        return "sucio", 0
    free_gb = (int(p["size"]) - int(m.group(1))) / 2 ** 30
    return ("ok" if free_gb >= NEED_GB else "poco"), free_gb


def main():
    demo = os.environ.get("QUANTUM_WINCHECK_DEMO")          # para probar el aviso sin Windows: hibernado | bitlocker | poco
    parts = [] if demo else windows_parts()
    if demo:
        return dialog([({"path": "/dev/demo"}, demo, 12.0)])
    if not parts:
        return 0                                      # sin Windows: directo al instalador
    results = [(p, *check(p)) for p in parts]
    bad = [(p, st, gb) for p, st, gb in results if st != "ok"]
    if not bad:
        return 0
    return dialog(bad)


def dialog(bad):

    from PyQt6.QtCore import Qt
    from PyQt6.QtGui import QFont
    from PyQt6.QtWidgets import QApplication, QDialog, QHBoxLayout, QLabel, QPushButton, QVBoxLayout

    app = QApplication(sys.argv)
    app.setFont(QFont("Inter", 10))
    dlg = QDialog()
    dlg.setWindowTitle(_("Antes de instalar junto a Windows"))
    dlg.setMinimumWidth(620)
    dlg.setStyleSheet("""
        QDialog { background: #12101c; }
        QLabel { color: #e8e6f2; font-size: 14px; }
        QLabel#title { font-size: 22px; font-weight: 800; }
        QLabel#muted { color: #a9a5c0; }
        QPushButton { background: #2a2738; color: #e8e6f2; border: none; border-radius: 18px; padding: 10px 20px; font-size: 14px; }
        QPushButton:hover { background: #35314a; }
        QPushButton#primary { background: #4F8BFF; color: white; font-weight: 700; }
        QPushButton#primary:hover { background: #6A9CFF; }
    """)
    lay = QVBoxLayout(dlg)
    lay.setContentsMargins(30, 26, 30, 24)
    lay.setSpacing(14)
    t = QLabel(_("Antes de instalar junto a Windows"))
    t.setObjectName("title")
    lay.addWidget(t)

    st = bad[0][1]
    gb = bad[0][2]
    texts = {
        "hibernado": _("Windows no se apagó del todo (quedó en hibernación o tiene activado «Inicio rápido»). Así no se puede "
                       "achicar para hacerle espacio a Quantum.\n\nLo más seguro: vuelve a Windows, mantén presionada la "
                       "tecla Shift y elige Inicio → Apagar. Después arranca de nuevo desde el USB.\n\nTambién puedo quitar "
                       "la hibernación desde aquí: es seguro si en Windows no dejaste nada abierto sin guardar."),
        "sucio": _("Windows no se cerró bien la última vez y su disco necesita una revisión. Vuelve a Windows, apágalo "
                   "normalmente (Inicio → Apagar) y arranca de nuevo desde el USB."),
        "bitlocker": _("El disco de Windows está cifrado con BitLocker, así que desde aquí no se puede achicar.\n\nEn Windows: "
                       "busca «Administrar BitLocker» y elige «Desactivar BitLocker» (tarda un rato), o achica el disco desde "
                       "«Administración de discos» y deja el espacio sin asignar: Quantum se instala en él."),
        "poco": _("A Windows le quedan solo {0} GB libres y Quantum necesita al menos {1} GB. Libera espacio en Windows "
                  "(borra o mueve archivos grandes) y vuelve a intentarlo.").format(max(0, round(gb)), NEED_GB),
    }
    body = QLabel(texts.get(st, ""))
    body.setWordWrap(True)
    lay.addWidget(body)
    note = QLabel(_("Si vas a borrar todo el disco (sin Windows), puedes seguir igual."))
    note.setObjectName("muted")
    note.setWordWrap(True)
    lay.addWidget(note)

    row = QHBoxLayout()
    row.addStretch()
    cancel = QPushButton(_("Cancelar"))
    cancel.clicked.connect(lambda: dlg.done(10))      # 10 = «Cancelar» (cualquier otro código: se abre el instalador)
    row.addWidget(cancel)
    anyway = QPushButton(_("Abrir el instalador igual"))
    if st != "hibernado":
        anyway.setObjectName("primary")             # sin arreglo automático: este es el botón principal
    anyway.clicked.connect(lambda: dlg.done(0))
    row.addWidget(anyway)
    if st == "hibernado":
        fix = QPushButton(_("Quitar la hibernación y continuar"))
        fix.setObjectName("primary")

        def do_fix():
            # al montar con remove_hiberfile, ntfs-3g borra la hibernación (lo que quedó abierto en Windows se pierde)
            ok = True
            for p, s, _gb in bad:
                if s != "hibernado":
                    continue
                d = "/tmp/quantum-win"
                os.makedirs(d, exist_ok=True)
                r = sh(["mount", "-t", "ntfs-3g", "-o", "remove_hiberfile", p["path"], d])
                sh(["umount", d])
                ok = ok and r.returncode == 0
            if ok:
                dlg.done(0)
            else:
                body.setText(_("No se pudo quitar la hibernación. Vuelve a Windows y apágalo con Shift + Apagar."))
        fix.clicked.connect(do_fix)
        row.addWidget(fix)
    lay.addLayout(row)
    return dlg.exec()


if __name__ == "__main__":
    sys.exit(main())
