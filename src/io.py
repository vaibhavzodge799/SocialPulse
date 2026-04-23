from __future__ import annotations

import datetime as dt
from typing import Iterable

import pandas as pd


REQUIRED_COLUMNS = [
    "platform",
    "account",
    "post_id",
    "posted_at",
    "content_type",
    "caption",
    "likes",
    "comments",
    "shares",
    "saves",
    "clicks",
    "impressions",
    "reach",
    "followers",
]


def _coerce_int_series(s: pd.Series) -> pd.Series:
    if s.isna().all():
        return s
    return pd.to_numeric(s, errors="coerce").fillna(0).astype(int)


def _coerce_optional_int_series(s: pd.Series) -> pd.Series:
    # keep <NA> where values are missing
    v = pd.to_numeric(s, errors="coerce")
    return v.astype("Int64")


def _parse_datetime_series(s: pd.Series) -> pd.Series:
    """
    Parse datetimes and normalize timezone handling.

    - YouTube returns tz-aware timestamps (e.g. 2026-04-01T10:30:00Z).
    - CSV uploads are often tz-naive.
    We normalize everything to **tz-naive UTC** (timezone removed) so pandas ops
    don't fail when mixing aware and naive datetimes.
    """
    # Pandas can fail when a Series mixes tz-aware and tz-naive strings unless we
    # enable the mixed-format parser.
    v = pd.to_datetime(s, errors="coerce", utc=True, format="mixed")
    return v.dt.tz_convert(None)


def load_and_normalize_uploads(uploads: Iterable) -> pd.DataFrame:
    dfs: list[pd.DataFrame] = []
    for u in uploads:
        df = pd.read_csv(u)
        df["__source_file__"] = getattr(u, "name", "upload.csv")
        dfs.append(df)

    if not dfs:
        return pd.DataFrame(columns=REQUIRED_COLUMNS)

    df = pd.concat(dfs, ignore_index=True)

    # Ensure required columns exist
    for col in REQUIRED_COLUMNS:
        if col not in df.columns:
            df[col] = pd.NA

    df = df[REQUIRED_COLUMNS + ["__source_file__"]].copy()

    # Normalize strings
    for col in ["platform", "account", "post_id", "content_type", "caption"]:
        df[col] = df[col].astype(str).fillna("").str.strip()
    df["platform"] = df["platform"].str.lower()

    # posted_at
    df["posted_at"] = _parse_datetime_series(df["posted_at"])
    # if posted_at is missing, use "today" at midnight to avoid crashes
    fallback = dt.datetime.now().replace(hour=0, minute=0, second=0, microsecond=0)
    df["posted_at"] = df["posted_at"].fillna(fallback)

    # metrics
    for col in ["likes", "comments", "shares", "saves", "clicks", "impressions"]:
        df[col] = _coerce_int_series(df[col])

    df["reach"] = _coerce_optional_int_series(df["reach"])
    df["followers"] = _coerce_optional_int_series(df["followers"])

    return df


def normalize_any_frame(df: pd.DataFrame) -> pd.DataFrame:
    """
    Best-effort normalization for dataframes produced by live connectors.
    Ensures required columns exist and types are consistent with upload flow.
    """
    if df is None or df.empty:
        return pd.DataFrame(columns=REQUIRED_COLUMNS)
    for col in REQUIRED_COLUMNS:
        if col not in df.columns:
            df[col] = pd.NA
    df = df[REQUIRED_COLUMNS].copy()
    # Normalize strings
    for col in ["platform", "account", "post_id", "content_type", "caption"]:
        df[col] = df[col].astype(str).fillna("").str.strip()
    df["platform"] = df["platform"].str.lower()
    df["posted_at"] = _parse_datetime_series(df["posted_at"])
    fallback = dt.datetime.now().replace(hour=0, minute=0, second=0, microsecond=0)
    df["posted_at"] = df["posted_at"].fillna(fallback)
    for col in ["likes", "comments", "shares", "saves", "clicks", "impressions"]:
        df[col] = _coerce_int_series(df[col])
    df["reach"] = _coerce_optional_int_series(df["reach"])
    df["followers"] = _coerce_optional_int_series(df["followers"])
    return df

