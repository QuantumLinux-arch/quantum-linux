"""Traducciones de Quantum para las apps en Python (Centro, Store, Fotón, Archivos…).

    from quantum_i18n import _          # _("Texto en español") → traducido al idioma de Quantum
    quantum_i18n.qml(engine)            # en QML: tr.t("Texto")

Los textos se escriben en español; los catálogos están en /usr/share/quantum/i18n/<idioma>.json. El idioma es
el elegido en Centro Quantum → Ajustes (ui.language) o, si es automático, el del sistema. Sin catálogo para
ese idioma se usa inglés."""
import json
import os
from pathlib import Path

DIR = Path(os.environ.get("QUANTUM_I18N", "/usr/share/quantum/i18n"))
SETTINGS = Path(os.environ.get("XDG_CONFIG_HOME", Path.home() / ".config")) / "quantum" / "settings.json"


def wanted():
    try:
        chosen = json.loads(SETTINGS.read_text()).get("ui", {}).get("language", "")
    except (OSError, ValueError):
        chosen = ""
    if chosen:
        return chosen
    env = os.environ.get("LC_ALL") or os.environ.get("LC_MESSAGES") or os.environ.get("LANG") or "es"
    return env.lower().replace(".", "_").replace("@", "_").split("_")[0] or "es"


def _load():
    lang = wanted()
    if lang == "es":
        return "es", {}
    for code in (lang, "en"):
        try:
            return code, json.loads((DIR / f"{code}.json").read_text())
        except (OSError, ValueError):
            continue
    return "es", {}


LANG, CATALOG = _load()


def _(s):
    return CATALOG.get(s) or s


def qml(engine):
    """Expone `tr` a QML: tr.t("texto") y tr.lang."""
    from PyQt6.QtCore import QObject, pyqtProperty, pyqtSlot

    class Tr(QObject):
        @pyqtSlot(str, result=str)
        def t(self, s):
            return CATALOG.get(s) or s

        @pyqtProperty(str, constant=True)
        def lang(self):
            return LANG

    tr = Tr(engine)
    engine.rootContext().setContextProperty("tr", tr)
    return tr
