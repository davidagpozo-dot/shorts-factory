"""Paso 4: imágenes.

1. Pexels (si hay PEXELS_API_KEY): clips de vídeo verticales o fotos.
2. Wikimedia Commons (sin clave): fotos libres reales, animadas con efecto Ken Burns.
3. Último recurso: fondo degradado.
"""
from __future__ import annotations

import os
import html
import random
import re
import time
from pathlib import Path

import requests

PEXELS = "https://api.pexels.com"
COMMONS = "https://commons.wikimedia.org/w/api.php"
UA = {"User-Agent": "ShortsFactory/1.0 (open-source shorts generator; python-requests)"}
OK_LICENSES = ("public domain", "pd", "cc0", "cc by", "cc-by")
FILLER = {"cute", "adorable", "many", "group", "of", "close", "up", "closeup", "aerial", "view", "beautiful",
          "amazing", "floating", "swimming", "together", "a", "an", "the", "in", "on", "with", "and", "shot",
          "footage", "cinematic", "slow", "motion", "big", "small", "little", "huge", "giant", "funny", "scary"}
BAD_WORDS = ("map", "diagram", "logo", "chart", "graph", "flag", "coat of arms", "svg", "icon", "signature")


def _get(path: str, params: dict) -> dict:
    key = os.getenv("PEXELS_API_KEY")
    if not key:
        return {}
    r = requests.get(f"{PEXELS}{path}", params=params, headers={"Authorization": key}, timeout=30)
    return r.json() if r.ok else {}


def _best_video_file(video: dict) -> dict | None:
    files = [f for f in video.get("video_files", []) if f.get("height") and f.get("width")
             and f["height"] >= f["width"] and f.get("file_type") == "video/mp4"]
    if not files:
        return None
    # el más cercano a 1920 de alto sin pasarse demasiado (descargas más ligeras)
    return min(files, key=lambda f: abs(f["height"] - 1920))


def _download(url: str, dest: Path) -> Path:
    with requests.get(url, stream=True, timeout=120, headers=UA) as r:
        r.raise_for_status()
        with open(dest, "wb") as f:
            for chunk in r.iter_content(1 << 16):
                f.write(chunk)
    return dest


def _commons_photo(q: str, used: set) -> dict | None:
    """Busca una foto con licencia libre en Wikimedia Commons (no necesita clave)."""
    try:
        for _ in range(3):
            r = requests.get(COMMONS, headers=UA, timeout=30, params={
                "action": "query", "format": "json", "generator": "search", "gsrnamespace": 6,
                "gsrsearch": f"{q} filetype:bitmap", "gsrlimit": 20, "prop": "imageinfo",
                "iiprop": "url|size|mime|extmetadata", "iiurlwidth": 1600,
            })
            if r.status_code != 429:
                break
            time.sleep(min(int(r.headers.get("retry-after", "20")) + 1, 60))  # respeta el límite de Wikimedia
        pages = (r.json().get("query") or {}).get("pages", {}).values() if r.ok else []
    except Exception:  # noqa: BLE001
        return None
    good = []
    for pg in pages:
        info = (pg.get("imageinfo") or [{}])[0]
        meta = info.get("extmetadata", {})
        lic = meta.get("LicenseShortName", {}).get("value", "")
        title = pg.get("title", "")
        if (pg["pageid"] in used or info.get("mime") not in ("image/jpeg", "image/png")
                or info.get("width", 0) < 640 or info.get("height", 0) < 480
                or not lic.lower().startswith(OK_LICENSES)
                or any(b in title.lower() for b in BAD_WORDS)):
            continue
        artist = re.sub(r"<[^>]+>", "", html.unescape(meta.get("Artist", {}).get("value", "Unknown")))
        # sin emails ni webs de terceros en la descripción pública
        artist = re.sub(r"\(?\S+@\S+\)?|\(?(https?://|www\.)\S+\)?", "", artist)
        artist = re.sub(r"\s{2,}", " ", artist).strip(" .,-") or "Unknown"
        ratio = info["height"] / info["width"]  # preferimos imágenes más verticales
        good.append((pg.get("index", 99) - 8 * min(ratio, 1.5), pg, info, lic, artist))
    if not good:
        return None
    _, pg, info, lic, artist = min(good, key=lambda g: g[0])
    used.add(pg["pageid"])
    return {"url": info.get("thumburl") or info["url"],
            "credit": f"{artist[:80]} / Wikimedia Commons, {lic} {info.get('descriptionurl', '')}"}


def _variants(query: str, subject: str) -> list[str]:
    """De 'cute sea otters floating' saca ['cute sea otters floating', 'sea otters', 'sea otter', ...]."""
    out = []
    subj_words = {w.rstrip("s") for w in subject.lower().split()} - FILLER
    if subject and query and not any(w.rstrip("s") in subj_words for w in query.lower().split()):
        out += [f"{subject} {query}", subject]  # 'plant stem' -> 'banana plant stem', luego 'banana' (evita fotos fuera de tema)
    if query:
        out.append(query)
    core = [w for w in re.findall(r"[\w'-]+", query.lower()) if w not in FILLER]
    if core:
        out += [" ".join(core), " ".join(core[-2:])]
        sing = [w[:-1] if w.endswith("s") and not w.endswith("ss") and len(w) > 3 else w for w in core]
        out += [" ".join(sing), " ".join(sing[-2:])]
    if subject:
        out.append(subject)
    return [q for q in dict.fromkeys(out) if q.strip()]


def fetch_visual(query: str, min_seconds: float, dest_dir: Path, idx: int, used: set, subject: str = "",
                 exact: list[str] | None = None) -> dict:
    """Devuelve {"type": "video"|"photo"|"none", "path": Path|None, "credit": str}."""
    dest_dir.mkdir(parents=True, exist_ok=True)
    # exact: búsquedas literales elegidas a mano para la historia; si fallan, las variantes de siempre
    queries = list(exact or []) + _variants(query, subject)
    for q in dict.fromkeys(queries):
        data = _get("/videos/search", {"query": q, "orientation": "portrait", "per_page": 15, "size": "medium"})
        candidates = [v for v in data.get("videos", []) if v["id"] not in used and v.get("duration", 0) >= 3]
        # preferimos clips que cubran la escena entera
        candidates.sort(key=lambda v: (v["duration"] < min_seconds, random.random()))
        for v in candidates[:5]:
            f = _best_video_file(v)
            if f:
                used.add(v["id"])
                path = _download(f["link"], dest_dir / f"clip_{idx:02d}.mp4")
                return {"type": "video", "path": path, "credit": f"{v['user']['name']} (Pexels) {v['url']}"}
        data = _get("/v1/search", {"query": q, "orientation": "portrait", "per_page": 10})
        photos = [p for p in data.get("photos", []) if p["id"] not in used]
        if photos:
            p = random.choice(photos[:5])
            used.add(p["id"])
            path = _download(p["src"]["large2x"], dest_dir / f"img_{idx:02d}.jpg")
            return {"type": "photo", "path": path, "credit": f"{p['photographer']} (Pexels) {p['url']}"}
    for q in dict.fromkeys(queries):
        c = _commons_photo(q, used)
        if c:
            try:
                path = _download(c["url"], dest_dir / f"img_{idx:02d}.jpg")
                return {"type": "photo", "path": path, "credit": c["credit"]}
            except Exception:  # noqa: BLE001
                continue
    return {"type": "none", "path": None, "credit": ""}
