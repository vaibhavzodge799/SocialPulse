from __future__ import annotations

import datetime as dt
from dataclasses import dataclass
from typing import Optional


@dataclass(frozen=True)
class NormalizedRow:
    """
    A single post row normalized across platforms.

    This MVP intentionally keeps a compact schema that can be filled from:
    - platform exports (when available)
    - manual CSV templates (provided)
    """

    platform: str
    account: str
    post_id: str
    posted_at: dt.datetime
    content_type: str
    caption: str
    likes: int = 0
    comments: int = 0
    shares: int = 0
    saves: int = 0
    clicks: int = 0
    impressions: int = 0
    reach: Optional[int] = None
    followers: Optional[int] = None

