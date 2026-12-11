"""Paso 1: encontrar qué Shorts están funcionando ahora mismo en el nicho.

Usa la YouTube Data API v3 si hay YT_API_KEY (gratis, 10.000 unidades/día),
y si no, yt-dlp como alternativa sin clave.
"""
from __future__ import annotations

import os
import re
from datetime import datetime, timedelta, timezone

import requests

API = "https://www.googleapis.com/youtube/v3"


def _iso_duration_seconds(d: str) -> int:
    m = re.fullmatch(r"P(?:\d+D)?T?(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?", d or "")
    if not m:
        return 0
    h, mi, s = (int(x or 0) for x in m.groups())
    return h * 3600 + mi * 60 + s


def _score(views: int, likes: int, comments: int, age_hours: float) -> float:
    """Velocidad de visualizaciones con un extra por engagement."""
    vph = views / max(age_hours, 6.0)
    engagement = (likes + 3 * comments) / max(views, 1)
    return vph * (1 + 10 * engagement)


def _via_api(cfg: dict, key: str) -> list[dict]:
    r = cfg["research"]
    after = (datetime.now(timezone.utc) - timedelta(days=r["days_back"])).strftime("%Y-%m-%dT%H:%M:%SZ")
    ids: list[str] = []
    for q in r["queries"]:
        resp = requests.get(f"{API}/search", params={
            "key": key, "part": "id", "q": q, "type": "video", "videoDuration": "short",
            "order": "viewCount", "publishedAfter": after, "maxResults": r["max_per_query"],
            "relevanceLanguage": cfg["channel"]["language"],
        }, timeout=30)
        resp.raise_for_status()
        ids += [it["id"]["videoId"] for it in resp.json().get("items", [])]
    ids = list(dict.fromkeys(ids))

    videos = []
    now = datetime.now(timezone.utc)
    for i in range(0, len(ids), 50):
        resp = requests.get(f"{API}/videos", params={
            "key": key, "part": "snippet,statistics,contentDetails", "id": ",".join(ids[i:i + 50]),
        }, timeout=30)
        resp.raise_for_status()
        for v in resp.json().get("items", []):
            dur = _iso_duration_seconds(v["contentDetails"]["duration"])
            if dur == 0 or dur > 180:
                continue
            st = v.get("statistics", {})
            views, likes, comments = (int(st.get(k, 0)) for k in ("viewCount", "likeCount", "commentCount"))
            published = datetime.fromisoformat(v["snippet"]["publishedAt"].replace("Z", "+00:00"))
            age_h = (now - published).total_seconds() / 3600
            videos.append({
                "id": v["id"], "url": f"https://youtube.com/shorts/{v['id']}",
                "title": v["snippet"]["title"], "channel": v["snippet"]["channelTitle"],
                "description": v["snippet"].get("description", "")[:300],
                "tags": v["snippet"].get("tags", [])[:10],
                "duration": dur, "views": views, "likes": likes, "comments": comments,
                "age_hours": round(age_h, 1), "views_per_hour": round(views / max(age_h, 6), 1),
                "score": round(_score(views, likes, comments, age_h), 1),
            })
    return videos


def _via_ytdlp(cfg: dict) -> list[dict]:
    import yt_dlp

    r = cfg["research"]
    videos = []
    opts = {"quiet": True, "extract_flat": True, "skip_download": True, "ignoreerrors": True}
    with yt_dlp.YoutubeDL(opts) as ydl:
        for q in r["queries"]:
            res = ydl.extract_info(f"ytsearch{r['max_per_query']}:{q}", download=False) or {}
            for e in res.get("entries") or []:
                if not e or (e.get("duration") or 0) > 180:
                    continue
                views = e.get("view_count") or 0
                videos.append({
                    "id": e["id"], "url": f"https://youtube.com/shorts/{e['id']}",
                    "title": e.get("title", ""), "channel": e.get("channel") or e.get("uploader", ""),
                    "description": (e.get("description") or "")[:300], "tags": [],
                    "duration": e.get("duration"), "views": views, "likes": 0, "comments": 0,
                    "age_hours": None, "views_per_hour": None, "score": float(views),
                })
    return videos


def find_winners(cfg: dict) -> dict:
    key = os.getenv("YT_API_KEY")
    source = "youtube_api" if key else "yt_dlp"
    try:
        videos = _via_api(cfg, key) if key else _via_ytdlp(cfg)
    except Exception as exc:  # noqa: BLE001
        print(f"[research] {source} falló ({exc}); probando yt-dlp")
        source, videos = "yt_dlp", _via_ytdlp(cfg)
    uniq = {v["id"]: v for v in videos}
    ranked = sorted(uniq.values(), key=lambda v: v["score"], reverse=True)
    print(f"[research] {len(ranked)} vídeos analizados vía {source}")
    return {"source": source, "analyzed": len(ranked), "top": ranked[: cfg["research"]["top_n"]]}
