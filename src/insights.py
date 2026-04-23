from __future__ import annotations

import re

import pandas as pd


_STOP = {
    "the",
    "a",
    "an",
    "and",
    "or",
    "to",
    "of",
    "in",
    "on",
    "for",
    "with",
    "we",
    "you",
    "our",
    "is",
    "are",
    "be",
    "this",
    "that",
    "it",
    "now",
}


def _top_terms_from_captions(posts: pd.DataFrame, top_n: int = 12) -> list[str]:
    captions = posts["caption"].fillna("").astype(str).tolist()
    tokens: list[str] = []
    for c in captions:
        c = c.lower()
        # keep hashtags as tokens too
        raw = re.findall(r"(#[a-z0-9_]+)|([a-z0-9]{3,})", c)
        for a, b in raw:
            t = (a or b).strip("#")
            if not t or t in _STOP:
                continue
            tokens.append(t)
    if not tokens:
        return []
    s = pd.Series(tokens)
    top = s.value_counts().head(top_n).index.tolist()
    return top


def build_insights(df: pd.DataFrame, daily: pd.DataFrame, posts: pd.DataFrame) -> dict:
    d = df.copy()
    d["hour"] = pd.to_datetime(d["posted_at"]).dt.hour
    d["weekday"] = pd.to_datetime(d["posted_at"]).dt.day_name()
    d["engagement"] = d["likes"] + d["comments"] + d["shares"]
    d["engagement_rate"] = (d["engagement"] / d["impressions"].replace(0, pd.NA)).fillna(
        0.0
    )

    best_hours = (
        d.groupby(["platform", "hour"], as_index=False)
        .agg(posts=("post_id", "count"), engagement_rate=("engagement_rate", "mean"))
        .sort_values(["platform", "engagement_rate"], ascending=[True, False])
        .groupby("platform")
        .head(3)
        .reset_index(drop=True)
    )

    best_weekdays = (
        d.groupby(["platform", "weekday"], as_index=False)
        .agg(posts=("post_id", "count"), engagement_rate=("engagement_rate", "mean"))
        .sort_values(["platform", "engagement_rate"], ascending=[True, False])
        .groupby("platform")
        .head(3)
        .reset_index(drop=True)
    )

    # spikes: days where impressions are unusually high (simple z-score per platform)
    spikes_rows: list[pd.DataFrame] = []
    for platform, g in daily.groupby("platform"):
        if len(g) < 4:
            continue
        mu = g["impressions"].mean()
        sigma = g["impressions"].std() or 0.0
        if sigma == 0.0:
            continue
        z = (g["impressions"] - mu) / sigma
        s = g[z >= 2.0].copy()
        if not s.empty:
            s["z_score"] = z[z >= 2.0].round(2).values
            spikes_rows.append(s[["platform", "date", "impressions", "z_score"]])
    spikes = (
        pd.concat(spikes_rows, ignore_index=True)
        if spikes_rows
        else pd.DataFrame(columns=["platform", "date", "impressions", "z_score"])
    )

    # Top terms from top 25% posts by engagement rate
    p = posts.copy()
    cutoff = p["engagement_rate"].quantile(0.75)
    top_posts = p[p["engagement_rate"] >= cutoff] if len(p) else p
    top_terms = _top_terms_from_captions(top_posts)

    return {
        "best_hours": best_hours,
        "best_weekdays": best_weekdays,
        "spikes": spikes,
        "top_terms": top_terms,
    }

