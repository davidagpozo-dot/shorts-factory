"""Paso 4: imágenes. Clips de vídeo verticales gratis de Pexels (PEXELS_API_KEY gratuita).

Si no hay clip de vídeo se usa una foto (con efecto Ken Burns en el montaje) y,
como último recurso, un fondo degradado.
"""
from __future__ import annotations

import os
import random
from pathlib import Path

import requests

PEXELS = "https://api.pexels.com"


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
    with requests.get(url, stream=True, timeout=120) as r:
        r.raise_for_status()
        with open(dest, "wb") as f:
            for chunk in r.iter_content(1 << 16):
                f.write(chunk)
    return dest


def fetch_visual(query: str, min_seconds: float, dest_dir: Path, idx: int, used: set) -> dict:
    """Devuelve {"type": "video"|"photo"|"none", "path": Path|None, "credit": str}."""
    dest_dir.mkdir(parents=True, exist_ok=True)
    queries = [query, " ".join(query.split()[:2]), query.split()[0]] if query else []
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
    return {"type": "none", "path": None, "credit": ""}
