"""Ofertas y juegos gratis para Fotón.

Fuentes públicas y oficiales, sin cuentas ni claves:
- Steam: destacados con descuento (`featuredcategories`).
- Epic: juegos gratis de la semana y próximos (`freeGamesPromotions`).

`fetch_offers()` se llama desde un hilo de la interfaz; nunca lanza excepción por
falta de red: devuelve lo último guardado en caché si algún proveedor falla.
"""
from __future__ import annotations

import datetime as dt
import html
import json
import os
import re
import time
import urllib.parse
import urllib.request
from pathlib import Path

UA = "Foton/1.0 (Quantum Linux; ofertas)"
CACHE = Path(os.environ.get("XDG_CACHE_HOME", Path.home() / ".cache")) / "quantum" / "foton-offers.json"
STEAM_URL = "https://store.steampowered.com/api/featuredcategories/?l=spanish&cc=US"
EPIC_URL = ("https://store-site-backend-static.ak.epicgames.com/freeGamesPromotions"
            "?locale=es-ES&country=ES&allowCountries=ES")
MAX_AGE = 30 * 60          # 30 minutos de caché salvo que se pida actualizar
MAX_JSON_BYTES = 4 * 1024 * 1024


def _safe_int(value, default: int = 0) -> int:
    try:
        return int(value)
    except (TypeError, ValueError, OverflowError):
        return default


def _get_json(url: str, timeout: float = 12):
    """GET JSON con tope de tamaño y plazo total (no solo por recepción)."""
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    deadline = time.monotonic() + timeout
    parts: list[bytes] = []
    total = 0
    with urllib.request.urlopen(req, timeout=min(timeout, 10)) as resp:
        while True:
            if time.monotonic() > deadline:
                raise TimeoutError("tiempo agotado")
            chunk = resp.read(1 << 16)
            if not chunk:
                break
            total += len(chunk)
            if total > MAX_JSON_BYTES:
                raise ValueError("respuesta demasiado grande")
            parts.append(chunk)
    return json.loads(b"".join(parts).decode("utf-8"))


def _clean(text, limit: int = 240) -> str:
    # Texto remoto: se acota ANTES de cualquier regex. Con `<[^>]+>` y una
    # entrada larga de '<' sin '>' el motor de regex escala de forma cuadratica
    # (ReDoS); el tope previo y el cuantificador acotado lo hacen lineal.
    raw = str(text or "")[:2048]
    raw = re.sub(r"<[^>]{0,512}>", " ", html.unescape(raw))
    return re.sub(r"\s+", " ", raw).strip()[:limit]


def _money(cents, currency: str) -> str:
    try:
        value = int(cents) / 100.0
    except (TypeError, ValueError, OverflowError):
        return ""
    if value == 0:
        return "Gratis"
    currency = re.sub(r"[^A-Z]", "", (currency or "").upper())[:8] or "USD"
    if currency == "EUR":
        return f"{value:.2f}".replace(".", ",") + " €"
    if currency == "USD":
        return f"${value:.2f}"
    if currency == "GBP":
        return f"£{value:.2f}"
    return f"{value:.2f} {currency}".strip()


# --------------------------------------------------------------------- Steam

def parse_steam(data) -> list[dict]:
    if not isinstance(data, dict):
        return []
    specials = data.get("specials") if isinstance(data.get("specials"), dict) else {}
    items = specials.get("items") or []
    if not isinstance(items, list):
        return []
    out, seen = [], set()
    for it in items:
        if not isinstance(it, dict):
            continue
        appid = str(it.get("id") or "").strip()
        name = _clean(it.get("name"), 120)
        discount = _safe_int(it.get("discount_percent") or 0)
        # Los appid de Steam son numéricos: otra cosa es basura o inyección de URL.
        if not appid.isdigit() or not name or discount <= 0 or appid in seen:
            continue
        seen.add(appid)
        currency = re.sub(r"[^A-Z]", "", str(it.get("currency") or "USD").upper())[:8] or "USD"
        image = it.get("header_image") or it.get("large_capsule_image") or ""
        if not (isinstance(image, str) and image.startswith("https://")):
            image = ""
        out.append({
            "id": appid,
            "source": "steam",
            "kind": "deal",
            "name": name,
            "discount": discount,
            "price": _money(it.get("final_price"), currency),
            "original": _money(it.get("original_price"), currency),
            "currency": currency,
            "image": image,
            "url": f"https://store.steampowered.com/app/{appid}/",
            "expires": _safe_int(it.get("discount_expiration") or 0),
        })
        if len(out) >= 12:
            break
    return out


def fetch_steam_deals(url: str | None = None, timeout: float = 12) -> list[dict]:
    return parse_steam(_get_json(url or STEAM_URL, timeout))


# ---------------------------------------------------------------------- Epic

def _dt(text: str | None) -> dt.datetime | None:
    if not text:
        return None
    try:
        value = dt.datetime.fromisoformat(str(text).replace("Z", "+00:00"))
    except ValueError:
        return None
    return value if value.tzinfo else value.replace(tzinfo=dt.timezone.utc)


def _promo_windows(groups) -> list[tuple[dt.datetime, dt.datetime]]:
    out = []
    if not isinstance(groups, list):
        return out
    for group in groups:
        if not isinstance(group, dict):
            continue
        for offer in group.get("promotionalOffers") or []:
            if not isinstance(offer, dict):
                continue
            start, end = _dt(offer.get("startDate")), _dt(offer.get("endDate"))
            if start and end and end > start:
                out.append((start, end))
    return out


def _epic_slug(el: dict) -> str:
    for key in ("productSlug", "urlSlug"):
        val = el.get(key)
        if val:
            return str(val).split("/")[0]
    for mapping in ((el.get("catalogNs") or {}).get("mappings") or []) if isinstance(el.get("catalogNs"), dict) else []:
        if isinstance(mapping, dict) and mapping.get("pageSlug"):
            return str(mapping["pageSlug"]).split("/")[0]
    return ""


def _epic_image(el: dict) -> str:
    wanted = ("OfferImageWide", "DieselStoreFrontWide", "Thumbnail", "OfferImageTall")
    images = {str(i.get("type")): i.get("url") for i in (el.get("keyImages") or []) if isinstance(i, dict)}
    for kind in wanted:
        if images.get(kind):
            return images[kind]
    return next((u for u in images.values() if u), "")


def _epic_item(el: dict, kind: str, window: tuple[dt.datetime, dt.datetime]) -> dict:
    title = _clean(el.get("title"), 120)
    slug = _epic_slug(el)
    ident = slug or re.sub(r"[^a-z0-9]+", "-", title.lower()).strip("-") or "epic"
    url = (f"https://store.epicgames.com/es-ES/p/{urllib.parse.quote(slug)}" if slug
           else "https://store.epicgames.com/es-ES/free-games")
    image = _epic_image(el)
    if not (isinstance(image, str) and image.startswith("https://")):
        image = ""
    return {
        "id": ident,
        "source": "epic",
        "kind": kind,                    # "free" (ahora) o "upcoming" (próximamente)
        "name": title,
        "description": _clean(el.get("description"), 160),
        "image": image,
        "url": url,
        "start": window[0].strftime("%d/%m/%Y"),
        "end": window[1].strftime("%d/%m/%Y"),
        "startTs": int(window[0].timestamp()),
        "endTs": int(window[1].timestamp()),
    }


def parse_epic(data, now: dt.datetime | None = None) -> tuple[list[dict], list[dict]]:
    if not isinstance(data, dict):
        return [], []
    now = now or dt.datetime.now(dt.timezone.utc)
    if now.tzinfo is None:
        now = now.replace(tzinfo=dt.timezone.utc)
    elements = []
    node = data
    for key in ("data", "Catalog", "searchStore", "elements"):
        if not isinstance(node, dict):
            node = {}
            break
        node = node.get(key) or {}
    if isinstance(node, list):
        elements = node
    current, upcoming = [], []
    seen_c, seen_u = set(), set()
    for el in elements:
        if not isinstance(el, dict) or not _clean(el.get("title")):
            continue
        promos = el.get("promotions") or {}
        if not isinstance(promos, dict):
            promos = {}
        active = next((w for w in _promo_windows(promos.get("promotionalOffers")) if w[0] <= now <= w[1]), None)
        if active:
            item = _epic_item(el, "free", active)
            if item["name"].lower() not in seen_c:
                seen_c.add(item["name"].lower())
                current.append(item)
            continue
        nxt = next((w for w in sorted(_promo_windows(promos.get("upcomingPromotionalOffers"))) if w[0] > now), None)
        if nxt:
            item = _epic_item(el, "upcoming", nxt)
            if item["name"].lower() not in seen_u:
                seen_u.add(item["name"].lower())
                upcoming.append(item)
    return current[:8], upcoming[:8]


def fetch_epic_free(url: str | None = None, timeout: float = 12,
                    now: dt.datetime | None = None) -> tuple[list[dict], list[dict]]:
    return parse_epic(_get_json(url or EPIC_URL, timeout), now=now)


# -------------------------------------------------------------------- caché

def _sanitize_cached(items, default_url: str) -> list[dict]:
    """La caché en disco no manda: solo dicts con url/https de las tiendas oficiales."""
    out = []
    if not isinstance(items, list):
        return out
    for raw in items:
        if not isinstance(raw, dict):
            continue
        item = dict(raw)
        url = item.get("url") if isinstance(item.get("url"), str) else ""
        if not url.startswith(("https://store.steampowered.com/", "https://store.epicgames.com/")):
            item["url"] = default_url
        image = item.get("image") if isinstance(item.get("image"), str) else ""
        item["image"] = image if image.startswith("https://") else ""
        out.append(item)
    return out


def _read_cache() -> dict:
    try:
        data = json.loads(CACHE.read_text())
    except (OSError, ValueError):
        return {}
    if not isinstance(data, dict):
        return {}
    data["fetched"] = _safe_int(data.get("fetched"))
    data["steam"] = _sanitize_cached(data.get("steam"), "https://store.steampowered.com/")
    data["epic"] = _sanitize_cached(data.get("epic"), "https://store.epicgames.com/es-ES/free-games")
    data["upcoming"] = _sanitize_cached(data.get("upcoming"), "https://store.epicgames.com/es-ES/free-games")
    return data


def _write_cache(data: dict) -> None:
    try:
        CACHE.parent.mkdir(parents=True, exist_ok=True)
        tmp = CACHE.with_suffix(".tmp")
        tmp.write_text(json.dumps(data, ensure_ascii=False, indent=1))
        tmp.replace(CACHE)
    except OSError:
        pass


def fetch_offers(force: bool = False, max_age: int = MAX_AGE) -> dict:
    """Devuelve {steam, epic, upcoming, fetched, loading, cached, errors}."""
    cached = _read_cache()
    now = time.time()
    if (not force and cached and cached.get("fetched")
            and 0 <= now - cached["fetched"] < max_age):
        return {**cached, "loading": False, "cached": True, "errors": []}

    errors = []
    steam = epic = upcoming = None
    try:
        steam = fetch_steam_deals()
    except Exception:
        errors.append("Steam")
    try:
        epic, upcoming = fetch_epic_free()
    except Exception:
        errors.append("Epic")

    all_failed = len(errors) == 2
    result = {
        "steam": steam if steam is not None else cached.get("steam", []),
        "epic": epic if epic is not None else cached.get("epic", []),
        "upcoming": upcoming if upcoming is not None else cached.get("upcoming", []),
        "fetched": int(cached.get("fetched", 0)) if all_failed and cached else int(now),
        "loading": False,
        "cached": False,
        "errors": errors,
    }
    if not all_failed:
        save_offers(result)
    return result


def save_offers(result: dict) -> None:
    """Guarda en caché un resultado de fetch_offers (lo llama la app)."""
    data = {k: result.get(k, []) for k in ("steam", "epic", "upcoming")}
    data["fetched"] = _safe_int(result.get("fetched")) or int(time.time())
    _write_cache(data)
