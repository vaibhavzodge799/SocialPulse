from __future__ import annotations

import datetime as dt
from typing import Optional

import pandas as pd


def _require_google_client():
    try:
        from googleapiclient.discovery import build  # type: ignore
    except Exception as e:  # pragma: no cover
        raise RuntimeError(
            "Missing YouTube dependencies. Install `google-api-python-client`."
        ) from e
    return build


def fetch_youtube_channel_videos(
    *,
    api_key: str,
    channel_id: str,
    max_results: int = 25,
) -> pd.DataFrame:
    """
    Fetch latest videos for a channel and return a normalized posts dataframe.

    Notes:
    - Uses an API key (no OAuth) so it can be set up quickly.
    - Only public stats are available via this method.
    """
    api_key = (api_key or "").strip()
    channel_id = (channel_id or "").strip()
    if not api_key:
        raise ValueError("YouTube API key is required.")
    if not channel_id:
        raise ValueError("YouTube channel_id is required.")

    build = _require_google_client()
    yt = build("youtube", "v3", developerKey=api_key)

    # 1) Find the channel uploads playlist
    ch = (
        yt.channels()
        .list(part="contentDetails,snippet,statistics", id=channel_id)
        .execute()
    )
    items = ch.get("items", [])
    if not items:
        raise ValueError("Channel not found or not accessible with this key.")
    channel = items[0]
    uploads_pl = (
        channel.get("contentDetails", {})
        .get("relatedPlaylists", {})
        .get("uploads")
    )
    if not uploads_pl:
        raise ValueError("Could not resolve uploads playlist for this channel.")

    account = channel.get("snippet", {}).get("title", channel_id)
    followers = (
        channel.get("statistics", {}).get("subscriberCount")
        if channel.get("statistics", {}).get("hiddenSubscriberCount") is not True
        else None
    )

    # 2) Get latest playlist items
    pl = (
        yt.playlistItems()
        .list(
            part="contentDetails",
            playlistId=uploads_pl,
            maxResults=min(max_results, 50),
        )
        .execute()
    )
    vids = [i.get("contentDetails", {}).get("videoId") for i in pl.get("items", [])]
    vids = [v for v in vids if v]
    if not vids:
        return pd.DataFrame()

    # 3) Batch video details + stats
    vresp = (
        yt.videos()
        .list(part="snippet,statistics", id=",".join(vids[:50]))
        .execute()
    )
    rows: list[dict] = []
    for v in vresp.get("items", []):
        vid = v.get("id", "")
        snippet = v.get("snippet", {}) or {}
        stats = v.get("statistics", {}) or {}

        published_at = snippet.get("publishedAt")
        posted_at: Optional[dt.datetime]
        try:
            posted_at = (
                dt.datetime.fromisoformat(published_at.replace("Z", "+00:00"))
                if published_at
                else None
            )
        except Exception:
            posted_at = None

        rows.append(
            {
                "platform": "youtube",
                "account": account,
                "post_id": f"yt_{vid}",
                "posted_at": posted_at,
                "content_type": "video",
                "caption": snippet.get("title", "") or "",
                "likes": int(stats.get("likeCount", 0) or 0),
                "comments": int(stats.get("commentCount", 0) or 0),
                "shares": 0,
                "saves": 0,
                "clicks": 0,
                "impressions": int(stats.get("viewCount", 0) or 0),
                "reach": pd.NA,
                "followers": int(followers) if followers is not None else pd.NA,
            }
        )

    return pd.DataFrame(rows)

