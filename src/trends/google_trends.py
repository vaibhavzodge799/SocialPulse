from __future__ import annotations

from typing import Iterable

import pandas as pd


def _require_pytrends():
    try:
        from pytrends.request import TrendReq  # type: ignore
    except Exception as e:  # pragma: no cover
        raise RuntimeError("Missing trends dependency. Install `pytrends`.") from e
    return TrendReq


def fetch_related_queries(
    *,
    seed_terms: Iterable[str],
    geo: str = "IN",
    timeframe: str = "now 7-d",
    hl: str = "en-US",
    tz: int = 330,
    top_n: int = 15,
) -> pd.DataFrame:
    """
    Return a table of related queries for up to 5 seed terms.

    Uses Google Trends via `pytrends` (unofficial). Network is required.
    """
    terms = [t.strip() for t in seed_terms if t and t.strip()]
    if not terms:
        return pd.DataFrame(columns=["seed_term", "query", "value", "type"])

    # pytrends supports up to 5 keywords per payload
    terms = terms[:5]

    TrendReq = _require_pytrends()
    pytrends = TrendReq(hl=hl, tz=tz)
    pytrends.build_payload(terms, timeframe=timeframe, geo=geo)
    related = pytrends.related_queries()

    rows: list[dict] = []
    for term, d in (related or {}).items():
        for kind in ["top", "rising"]:
            df = d.get(kind) if isinstance(d, dict) else None
            if df is None or df.empty:
                continue
            for _, r in df.head(top_n).iterrows():
                rows.append(
                    {
                        "seed_term": term,
                        "query": str(r.get("query", "")),
                        "value": r.get("value", None),
                        "type": kind,
                    }
                )
    if not rows:
        return pd.DataFrame(columns=["seed_term", "query", "value", "type"])

    out = pd.DataFrame(rows)
    return out.sort_values(["type", "value"], ascending=[True, False]).reset_index(
        drop=True
    )

