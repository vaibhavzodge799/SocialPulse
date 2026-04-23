from __future__ import annotations

import pandas as pd


def _safe_div(n: pd.Series, d: pd.Series) -> pd.Series:
    d2 = d.replace(0, pd.NA)
    out = (n / d2).fillna(0.0)
    return out


def compute_overview_kpis(df: pd.DataFrame) -> dict:
    posts = int(len(df))
    likes = int(df["likes"].sum())
    comments = int(df["comments"].sum())
    shares = int(df["shares"].sum())
    impressions = int(df["impressions"].sum())
    engagement = likes + comments + shares
    engagement_rate = float((engagement / impressions) if impressions else 0.0)
    return {
        "posts": posts,
        "likes": likes,
        "comments": comments,
        "shares": shares,
        "impressions": impressions,
        "engagement": engagement,
        "engagement_rate": engagement_rate,
    }


def compute_daily_kpis(df: pd.DataFrame) -> pd.DataFrame:
    d = df.copy()
    d["date"] = pd.to_datetime(d["posted_at"]).dt.date
    d["engagement"] = d["likes"] + d["comments"] + d["shares"]
    daily = (
        d.groupby(["platform", "date"], as_index=False)
        .agg(
            posts=("post_id", "count"),
            likes=("likes", "sum"),
            comments=("comments", "sum"),
            shares=("shares", "sum"),
            impressions=("impressions", "sum"),
            reach=("reach", "sum"),
            followers=("followers", "max"),
        )
        .sort_values(["platform", "date"])
    )
    daily["engagement"] = daily["likes"] + daily["comments"] + daily["shares"]
    daily["engagement_rate"] = _safe_div(daily["engagement"], daily["impressions"])

    # follower growth (best effort)
    daily["follower_growth"] = (
        daily.groupby("platform")["followers"].diff().fillna(0).astype(float)
    )
    return daily


def compute_post_kpis(df: pd.DataFrame) -> pd.DataFrame:
    p = df.copy()
    p["engagement"] = p["likes"] + p["comments"] + p["shares"]
    p["engagement_rate"] = _safe_div(p["engagement"], p["impressions"])
    return p.sort_values(["platform", "posted_at"], ascending=[True, False])

