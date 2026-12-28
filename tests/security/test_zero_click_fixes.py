#!/usr/bin/env python3
"""Regresiones de la auditoría zero-click (ronda 27).

Comprueba:
  - `offers._clean` y `Flathub.details` acotan la entrada antes del regex HTML
    (antes `<[^>]+>` era cuadrático: ReDoS al arrancar Fotón/Store).
  - `WebImageProvider` limita tamaño/tiempo, exige https público y Content-Type
    image/*, y no sigue redirecciones a hosts locales.
  - Los regex `<[^>]+>` de QML quedan acotados.
"""
from __future__ import annotations

import base64
import email.message
import io
import os
import socket
import sys
import tempfile
import time
import unittest
from pathlib import Path
from unittest import mock

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "packages/quantum-store/src"))
sys.path.insert(0, str(ROOT / "packages/quantum-foton/src"))

from foton import offers  # noqa: E402
from quantum_store import backends  # noqa: E402

PNG_1X1 = base64.b64decode(
    "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mNk+A8AAQUBAScY42YAAAAASUVORK5CYII="
)


class FakeHeaders:
    def __init__(self, ctype: str):
        self._ctype = ctype

    def get_content_type(self) -> str:
        return self._ctype


class FakeResp:
    def __init__(self, data: bytes, ctype: str, url: str):
        self._buf = io.BytesIO(data)
        self.headers = FakeHeaders(ctype)
        self._url = url

    def read(self, n: int = -1) -> bytes:
        return self._buf.read(n)

    def geturl(self) -> str:
        return self._url

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False


class FakeOpener:
    def __init__(self, resp: FakeResp):
        self._resp = resp
        self.urls = []

    def open(self, req, timeout=None):
        self.urls.append(req.full_url)
        return self._resp


class RedosTests(unittest.TestCase):
    def test_foton_clean_acotado(self):
        t0 = time.perf_counter()
        out = offers._clean("<" * 200_000, 120)
        dt = time.perf_counter() - t0
        self.assertLessEqual(len(out), 120)
        self.assertLess(dt, 0.5)
        self.assertEqual(offers._clean("<b>Oferta</b> &amp; m\u00e1s", 240), "Oferta & m\u00e1s")
        self.assertEqual(offers._clean("<p>  Hola   mundo  </p>", 240), "Hola mundo")

    def test_foton_parse_steam_nombre_malicioso_rapido(self):
        payload = {"specials": {"items": [
            {"id": 1, "name": "<" * 200_000, "discount_percent": 50,
             "header_image": "https://shared.steamstatic.com/x.jpg"}]}}
        t0 = time.perf_counter()
        res = offers.parse_steam(payload)
        self.assertLess(time.perf_counter() - t0, 0.5)
        self.assertTrue(all(len(it["name"]) <= 120 for it in res))

    def test_store_details_acotado_y_tolera_tipos(self):
        src = backends.Flathub()
        with mock.patch.object(backends, "http_json", return_value={
            "description": "<p>Hola</p> mundo " * 20, "screenshots": [],
            "releases": [{"version": "1"}], "name": "Demo", "summary": "s",
            "icon": "theme:demo",
        }):
            d = src.details("org.demo.App", {})
        self.assertEqual(d["description"][:10], "Hola mundo")
        self.assertEqual(backends.re.search(r"<[^>]", d["description"]), None)

        with mock.patch.object(backends, "http_json", return_value={"description": "<" * 200_000}):
            t0 = time.perf_counter()
            d = src.details("org.demo.App", {})
            self.assertLess(time.perf_counter() - t0, 0.5)
        self.assertLessEqual(len(d["description"]), 8000)

        with mock.patch.object(backends, "http_json", return_value=["no", "dict"]):
            d = src.details("org.demo.App", {})
            self.assertEqual(d["description"], "")

    def test_ai_clean_html_acotado(self):
        import importlib.machinery
        import importlib.util

        path = ROOT / "packages/quantum-shell/files/quantum-ai"
        loader = importlib.machinery.SourceFileLoader("qai_under_test", str(path))
        spec = importlib.util.spec_from_loader("qai_under_test", loader)
        mod = importlib.util.module_from_spec(spec)
        loader.exec_module(mod)
        t0 = time.perf_counter()
        out = mod._clean_html("<" * 200_000)
        self.assertLess(time.perf_counter() - t0, 0.5)
        self.assertLessEqual(len(out), 4096)
        self.assertEqual(mod._clean_html("<b>Hola</b> &amp; mundo"), "Hola & mundo")

    def test_widgets_curl_con_tope(self):
        root = ROOT / "packages/quantum-shell/files"
        w = (root / "quantum/services/Weather.qml").read_text(encoding="utf-8")
        self.assertIn("--max-filesize 300000", w)
        e = (root / "aurora/ExtraWidgets.qml").read_text(encoding="utf-8")
        self.assertIn("--max-filesize 500000", e)
        m = (root / "aurora/MacWidgets.qml").read_text(encoding="utf-8")
        self.assertIn("--max-filesize 1048576", m)
        self.assertIn("--max-filesize 300000", m)
        self.assertIn("text.length > 600_000", m)

    def test_texto_plano_notificaciones(self):
        q = ROOT / "packages/quantum-shell/files/quantum"
        txt = (q / "components/Txt.qml").read_text(encoding="utf-8")
        self.assertIn("textFormat: Text.PlainText", txt)
        notifs = (q / "services/Notifs.qml").read_text(encoding="utf-8")
        self.assertIn("bodyMarkupSupported: false", notifs)
        self.assertIn("bodyHyperlinksSupported: false", notifs)
        card = (q / "modules/notifications/NotifCard.qml").read_text(encoding="utf-8")
        self.assertIn('String(root.notif.body || "").slice(0, 4000)', card)
        self.assertIn("textFormat: Text.PlainText", card)
        self.assertNotIn("onLinkActivated", card)

    def test_genius_song_url_solo_genius(self):
        import importlib.machinery
        import importlib.util

        path = ROOT / "packages/quantum-shell/files/aurora/genius-lyrics.py"
        loader = importlib.machinery.SourceFileLoader("genius_test", str(path))
        spec = importlib.util.spec_from_loader("genius_test", loader)
        mod = importlib.util.module_from_spec(spec)
        loader.exec_module(mod)
        self.assertEqual(mod._song_url("/Lyrics"), "https://genius.com/Lyrics")
        for bad in ("@evil.com/x", "//evil.com/x", "https://evil.com/x", "/a\\b",
                    "/x\x00y", "relative", None, ""):
            self.assertEqual(mod._song_url(bad), "", repr(bad))

    def test_lyrics_y_apk_acotados(self):
        mac = (ROOT / "packages/quantum-shell/files/aurora/MacWidgets.qml").read_text(encoding="utf-8")
        self.assertIn("slice(0, 600000)", mac)
        self.assertIn("slice(0, 1000)", mac)
        self.assertIn("text.length > 600_000", mac)
        android = (ROOT / "packages/quantum-andromeda/src/andromeda/android.py").read_text(encoding="utf-8")
        self.assertIn("def download_apk(pkg, progress=None, max_bytes", android)
        self.assertIn("download_apk(pkg, max_bytes=384 * 1024 ** 2)", android)

    def test_qml_regex_acotados(self):
        qmls = [
            ROOT / "packages/quantum-shell/files/quantum/modules/island/Island.qml",
            ROOT / "packages/quantum-shell/files/quantum/modules/lock/cards/NotifsCard.qml",
        ]
        for p in qmls:
            txt = p.read_text(encoding="utf-8")
            self.assertNotIn(".replace(/<[^>]+>/g", txt, p)
            self.assertIn(".slice(0, 1000).replace(/<[^>]{0,200}>/g", txt, p)


class WebImageTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        try:
            from PyQt6.QtCore import QSize
            from PyQt6.QtGui import QGuiApplication
            from quantum_store import app as store_app
        except Exception as exc:  # noqa: BLE001
            raise unittest.SkipTest(f"PyQt6 no disponible: {exc}")
        cls.QSize = QSize
        cls.store_app = store_app
        cls.qapp = QGuiApplication.instance() or QGuiApplication([])

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(prefix="qweb-test-")
        self.cache = Path(self.tmp.name) / "quantum-store"
        self._patch = mock.patch.object(self.store_app, "CACHE", self.cache)
        self._patch.start()
        self.addCleanup(self._patch.stop)
        self.addCleanup(self.tmp.cleanup)

    def _request(self, url: str, fake: FakeResp | None, safe: bool = True):
        opener = FakeOpener(fake) if fake is not None else None
        with mock.patch.object(self.store_app, "_safe_image_url", return_value=safe), \
             mock.patch.object(self.store_app, "_IMAGE_OPENER", opener):
            prov = self.store_app.WebImageProvider()
            img, _size = prov.requestImage(url, self.QSize(128, 128))
        return img

    def test_urls_peligrosas_rechazadas(self):
        sa = self.store_app
        for bad in ("http://example.com/a.png", "file:///etc/passwd", "ftp://x/y.png",
                    "https://user:pass@example.com/a.png", "data:image/png;base64,AAAA"):
            self.assertFalse(sa._safe_image_url(bad, resolve=False), bad)
        self.assertFalse(sa._host_is_public("127.0.0.1"))
        self.assertFalse(sa._host_is_public("10.0.0.1"))
        self.assertFalse(sa._host_is_public("192.168.1.1"))
        self.assertFalse(sa._host_is_public("169.254.169.254"))
        self.assertFalse(sa._host_is_public("::1"))
        self.assertFalse(sa._host_is_public("localhost"))
        self.assertFalse(sa._host_is_public(""))

    def test_http_local_no_descarga(self):
        img = self._request("http://127.0.0.1:8080/x.png", None, safe=False)
        self.assertTrue(img.isNull())
        self.assertFalse((self.cache / "images").exists())

    def test_imagen_grande_rechazada(self):
        url = "https://example.test/big.png"
        big = b"\x89PNG\r\n\x1a\n" + b"x" * (self.store_app.MAX_IMAGE_BYTES + 10)
        img = self._request(url, FakeResp(big, "image/png", url))
        self.assertTrue(img.isNull())
        self.assertFalse((self.cache / "images").exists())

    def test_tipo_no_imagen_rechazado(self):
        url = "https://example.test/page.html"
        img = self._request(url, FakeResp(b"<html>hola</html>", "text/html", url))
        self.assertTrue(img.isNull())
        self.assertFalse((self.cache / "images").exists())

    def test_imagen_valida_se_cachea(self):
        url = "https://example.test/ok.png"
        img = self._request(url, FakeResp(PNG_1X1, "image/png", url))
        self.assertFalse(img.isNull())
        files = list((self.cache / "images").iterdir())
        self.assertEqual(len(files), 1)
        self.assertEqual(files[0].read_bytes(), PNG_1X1)

    def test_redireccion_a_local_bloqueada(self):
        handler = self.store_app._SafeRedirectHandler()
        with self.assertRaises(OSError):
            handler.redirect_request(None, None, 302, "Found", {},
                                     "http://127.0.0.1/secret")

    def test_webimage_dns_pinning_y_resolver_publico(self):
        sa = self.store_app
        public = [(socket.AF_INET, socket.SOCK_STREAM, 0, "", ("93.184.216.34", 443))]
        mixed = public + [(socket.AF_INET, socket.SOCK_STREAM, 0, "", ("127.0.0.1", 443))]
        with mock.patch.object(sa.socket, "getaddrinfo", return_value=public) as gi:
            self.assertEqual(sa._resolve_public("example.test", 443), public)
            gi.assert_called_once()
        with mock.patch.object(sa.socket, "getaddrinfo", return_value=mixed):
            self.assertEqual(sa._resolve_public("example.test", 443), [])
        with mock.patch.object(sa, "_resolve_public", return_value=public):
            conn = sa._PinnedHTTPSConnection("example.test", 443)
            conn._context = mock.Mock()
            wrapped = object()
            conn._context.wrap_socket.return_value = wrapped
            sock = mock.Mock()
            with mock.patch.object(sa.socket, "socket", return_value=sock):
                conn.connect()
            sock.connect.assert_called_once_with(("93.184.216.34", 443))
            conn._context.wrap_socket.assert_called_once_with(sock, server_hostname="example.test")
            self.assertIs(conn.sock, wrapped)
        with mock.patch.object(sa, "_resolve_public", return_value=[]):
            c2 = sa._PinnedHTTPSConnection("rebind.test", 443)
            c2._context = mock.Mock()
            with self.assertRaises(OSError):
                c2.connect()
            c2._context.wrap_socket.assert_not_called()


class PendientesTests(unittest.TestCase):
    def test_secureboot_sin_pw_en_log(self):
        setup = (ROOT / "packages/quantum-secureboot/files/setup").read_text(encoding="utf-8")
        self.assertNotIn("clave «$pw»", setup)
        self.assertIn("confirma el registro con la clave que elegiste", setup)
        patch = (ROOT / "fixes/patches/quantum-secureboot.patch").read_text(encoding="utf-8")
        self.assertIn('+            && log "llave pedida: al reiniciar, confirma el registro con la clave que elegiste"', patch)
        self.assertIn('-            && log "llave pedida: al reiniciar, confirma con la clave «$pw»"', patch)

    def test_aurora_simbolos_y_ruta_letras(self):
        e = (ROOT / "packages/quantum-shell/files/aurora/ExtraWidgets.qml").read_text(encoding="utf-8")
        self.assertIn("safeStockSymbols", e)
        self.assertIn("concat(root.safeStockSymbols)", e)
        self.assertNotIn("concat(root.stockSymbols)", e)
        self.assertIn("(?!.*\\.\\.)", e)
        self.assertIn("readonly property var syms: root.safeStockSymbols", e)
        m = (ROOT / "packages/quantum-shell/files/aurora/MacWidgets.qml").read_text(encoding="utf-8")
        self.assertNotIn("MacShell/genius-lyrics.py", m)
        self.assertIn('Qt.resolvedUrl("genius-lyrics.py")', m)
        self.assertIn('python3 \\"$5\\"', m)

    def test_aurora_texto_plano_notificaciones_mpris_y_lyrics(self):
        aurora = ROOT / "packages/quantum-shell/files/aurora"
        macbar = (aurora / "MacBar.qml").read_text(encoding="utf-8")
        self.assertIn("text: nb.summary\n                textFormat: Text.PlainText", macbar)
        self.assertIn("text: nb.body\n                textFormat: Text.PlainText", macbar)
        start = macbar.index("function iconSrc(")
        snippet = macbar[start:start + 600]
        self.assertNotIn("https?:", snippet)
        self.assertNotIn("http:", snippet)
        self.assertIn("textFormat: Text.PlainText", macbar)
        player = (aurora / "PlayerWidget.qml").read_text(encoding="utf-8")
        self.assertGreaterEqual(player.count("textFormat: Text.PlainText"), 2)
        marquee = (aurora / "MarqueeText.qml").read_text(encoding="utf-8")
        self.assertGreaterEqual(marquee.count("textFormat: Text.PlainText"), 3)
        self.assertIn("textFormat: Text.PlainText", (aurora / "WeatherWidget.qml").read_text(encoding="utf-8"))
        self.assertGreaterEqual((aurora / "ExtraWidgets.qml").read_text(encoding="utf-8").count("textFormat: Text.PlainText"), 2)

    def test_notificaciones_sin_imagen_remota_y_fetchers_acotados(self):
        q = ROOT / "packages/quantum-shell/files"
        card = (q / "quantum/modules/notifications/NotifCard.qml").read_text(encoding="utf-8")
        self.assertIn("function localImage", card)
        self.assertIn("imageSource: localImage(notif.image)", card)
        self.assertIn("source: root.imageSource", card)
        self.assertNotIn("source: root.notif.image", card)
        self.assertIn("String(root.notif.body || \"\").slice(0, 4000)", card)
        gallery = (q / "quantum/modules/personalize/Gallery.qml").read_text(encoding="utf-8")
        self.assertIn("--max-filesize 1048576", gallery)
        self.assertIn("--max-filesize 5242880", gallery)
        self.assertIn("function validStyle", gallery)
        self.assertIn('"--max-filesize", "1048576"', gallery)
        upd = (q / "aurora/assets/check-update.sh").read_text(encoding="utf-8")
        self.assertIn("--max-filesize 1048576", upd)

    def test_wine_rechaza_dtd_y_entidades(self):
        from quantum_store import wine
        with tempfile.TemporaryDirectory(prefix="wine-xml-") as td:
            p = Path(td) / "AppxManifest.xml"
            p.write_text('<?xml version="1.0"?><!DOCTYPE foo [<!ENTITY xxe "boom">]><Package><Identity Name="X.Y"/></Package>', encoding="utf-8")
            self.assertEqual(wine.parse_appx_manifest(p), {"display": "", "executable": ""})
            p.write_text('<?xml version="1.0"?><Package><Identity Name="X.Y"/><Properties><DisplayName>App</DisplayName></Properties><Applications><Application Executable="bin/x.exe"/></Applications></Package>', encoding="utf-8")
            got = wine.parse_appx_manifest(p)
            self.assertEqual(got["display"], "App")
            self.assertEqual(got["executable"], "bin/x.exe")
            p.write_bytes('<?xml version="1.0" encoding="utf-16"?><!DOCTYPE foo><Package/>'.encode("utf-16"))
            self.assertEqual(wine.parse_appx_manifest(p), {"display": "", "executable": ""})


if __name__ == "__main__":
    unittest.main(verbosity=2)
