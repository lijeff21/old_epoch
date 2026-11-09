from __future__ import annotations

from typing import Any

import httpx


def google_cse_search(
    api_key: str,
    cx: str,
    query: str,
    *,
    num: int = 5,
) -> list[dict[str, Any]]:
    """Google Programmable Search Engine (Custom Search JSON API)."""

    url = "https://www.googleapis.com/customsearch/v1"
    params = {"key": api_key, "cx": cx, "q": query, "num": max(1, min(num, 10))}
    with httpx.Client(timeout=15) as client:
        res = client.get(url, params=params)
        res.raise_for_status()
        data = res.json()

    items = []
    for item in (data.get("items") or [])[:num]:
        items.append(
            {
                "source": "google",
                "title": item.get("title") or "",
                "url": item.get("link") or "",
                "snippet": item.get("snippet") or "",
            }
        )
    return items


def youtube_search(
    api_key: str,
    query: str,
    *,
    max_results: int = 5,
) -> list[dict[str, Any]]:
    """YouTube Data API v3 search endpoint.

    Note: this returns metadata only (no audio download).
    """

    url = "https://www.googleapis.com/youtube/v3/search"
    params = {
        "key": api_key,
        "part": "snippet",
        "type": "video",
        "q": query,
        "maxResults": max(1, min(max_results, 25)),
    }
    with httpx.Client(timeout=15) as client:
        res = client.get(url, params=params)
        res.raise_for_status()
        data = res.json()

    items = []
    for item in (data.get("items") or [])[:max_results]:
        video_id = (item.get("id") or {}).get("videoId") or ""
        snippet = item.get("snippet") or {}
        title = snippet.get("title") or ""
        channel = snippet.get("channelTitle") or ""
        url = f"https://www.youtube.com/watch?v={video_id}" if video_id else ""
        items.append(
            {
                "source": "youtube",
                "title": title,
                "url": url,
                "channel": channel,
                "snippet": snippet.get("description") or "",
            }
        )
    return items

