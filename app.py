import datetime as dt
from dataclasses import asdict

import pandas as pd
import plotly.express as px
import streamlit as st

from src.connectors.youtube import fetch_youtube_channel_videos
from src.insights import build_insights
from src.io import load_and_normalize_uploads, normalize_any_frame
from src.metrics import (
    compute_daily_kpis,
    compute_overview_kpis,
    compute_post_kpis,
)
from src.schema import NormalizedRow
from src.trends.google_trends import fetch_related_queries


st.set_page_config(page_title="SocialPulse", page_icon="📈", layout="wide")

@st.cache_data(ttl=60 * 30, show_spinner=False)
def _cached_trends(seed_terms: tuple[str, ...], geo: str, timeframe: str) -> pd.DataFrame:
    return fetch_related_queries(seed_terms=seed_terms, geo=geo, timeframe=timeframe)


def _download_template_buttons() -> None:
    st.subheader("CSV templates")
    st.caption("Use these as a starting point (or map your exports to this format).")

    templates = {
        "instagram_posts.csv": pd.DataFrame(
            [
                asdict(
                    NormalizedRow(
                        platform="instagram",
                        account="demo_brand",
                        post_id="ig_001",
                        posted_at=dt.datetime(2026, 4, 1, 10, 30),
                        content_type="reel",
                        caption="New drop this summer #fashion #summer",
                        likes=120,
                        comments=14,
                        shares=9,
                        saves=18,
                        clicks=6,
                        impressions=2400,
                        reach=1900,
                        followers=1020,
                    )
                )
            ]
        ),
        "facebook_posts.csv": pd.DataFrame(
            [
                asdict(
                    NormalizedRow(
                        platform="facebook",
                        account="demo_brand",
                        post_id="fb_001",
                        posted_at=dt.datetime(2026, 4, 2, 18, 5),
                        content_type="image",
                        caption="Weekend sale is live!",
                        likes=55,
                        comments=8,
                        shares=12,
                        saves=0,
                        clicks=20,
                        impressions=1800,
                        reach=1400,
                        followers=1018,
                    )
                )
            ]
        ),
        "x_posts.csv": pd.DataFrame(
            [
                asdict(
                    NormalizedRow(
                        platform="x",
                        account="demo_brand",
                        post_id="x_001",
                        posted_at=dt.datetime(2026, 4, 3, 9, 0),
                        content_type="text",
                        caption="We’re hiring interns! Apply now.",
                        likes=40,
                        comments=5,
                        shares=7,
                        saves=0,
                        clicks=30,
                        impressions=5200,
                        reach=None,
                        followers=1035,
                    )
                )
            ]
        ),
        "youtube_videos.csv": pd.DataFrame(
            [
                asdict(
                    NormalizedRow(
                        platform="youtube",
                        account="Demo Channel",
                        post_id="yt_demo_001",
                        posted_at=dt.datetime(2026, 4, 2, 19, 30),
                        content_type="video",
                        caption="5 Social Media Mistakes to Avoid in 2026",
                        likes=25,
                        comments=6,
                        shares=0,
                        saves=0,
                        clicks=0,
                        impressions=980,  # views (public)
                        reach=None,
                        followers=2510,  # subscribers (public)
                    )
                )
            ]
        ),
    }

    cols = st.columns(3)
    for (filename, df), col in zip(templates.items(), cols, strict=False):
        with col:
            st.download_button(
                label=f"Download {filename}",
                data=df.to_csv(index=False).encode("utf-8"),
                file_name=filename,
                mime="text/csv",
                use_container_width=True,
            )


st.title("SocialPulse")
st.caption("Unified social analytics dashboard (offline-first MVP + optional live connectors).")

with st.sidebar:
    st.header("Import")
    uploads = st.file_uploader(
        "Upload one or more CSV exports",
        type=["csv"],
        accept_multiple_files=True,
    )
    st.divider()
    st.header("Live (optional)")
    yt_enabled = st.checkbox("Fetch from YouTube (public stats)", value=False)
    yt_api_key = st.text_input("YouTube API key", type="password", disabled=not yt_enabled)
    yt_channel_id = st.text_input(
        "YouTube channel ID",
        help="Example: UCxxxxxxxxxxxxxxxxxxxxxx (not @handle).",
        disabled=not yt_enabled,
    )
    yt_max = st.slider("Videos to fetch", 5, 50, 20, disabled=not yt_enabled)

    st.divider()
    st.header("Filters")
    platform_filter = st.multiselect(
        "Platforms (after data loads)",
        options=["instagram", "facebook", "x", "youtube"],
        default=["instagram", "facebook", "x", "youtube"],
    )

live_frames: list[pd.DataFrame] = []
if yt_enabled:
    try:
        yt_df = fetch_youtube_channel_videos(
            api_key=yt_api_key, channel_id=yt_channel_id, max_results=int(yt_max)
        )
        if not yt_df.empty:
            live_frames.append(yt_df)
    except Exception as e:
        st.sidebar.warning(f"YouTube fetch failed: {e}")

if not uploads and not live_frames:
    st.info("Upload CSVs to begin. Or download templates below and re-upload them.")
    _download_template_buttons()
    st.stop()

df_parts: list[pd.DataFrame] = []
if uploads:
    df_parts.append(load_and_normalize_uploads(uploads))
if live_frames:
    df_parts.append(normalize_any_frame(pd.concat(live_frames, ignore_index=True)))

df = pd.concat(df_parts, ignore_index=True)
df = df[df["platform"].isin(platform_filter)].copy()

if df.empty:
    st.warning("No rows after filtering. Adjust filters or upload different files.")
    st.stop()

overview = compute_overview_kpis(df)
daily = compute_daily_kpis(df)
posts = compute_post_kpis(df)
insights = build_insights(df, daily=daily, posts=posts)

st.subheader("Overview")
oc1, oc2, oc3, oc4, oc5 = st.columns(5)
oc1.metric("Posts", f"{overview['posts']:,}")
oc2.metric("Total likes", f"{overview['likes']:,}")
oc3.metric("Total comments", f"{overview['comments']:,}")
oc4.metric("Total shares", f"{overview['shares']:,}")
oc5.metric("Engagement rate", f"{overview['engagement_rate']*100:.2f}%")

c1, c2 = st.columns(2)
with c1:
    fig = px.line(
        daily,
        x="date",
        y="engagement_rate",
        color="platform",
        markers=True,
        title="Engagement rate over time",
    )
    st.plotly_chart(fig, use_container_width=True)
with c2:
    fig = px.line(
        daily,
        x="date",
        y="impressions",
        color="platform",
        markers=True,
        title="Impressions over time",
    )
    st.plotly_chart(fig, use_container_width=True)

st.subheader("Top posts")
tp = posts.sort_values("engagement", ascending=False).head(10)
st.dataframe(
    tp[
        [
            "platform",
            "account",
            "post_id",
            "posted_at",
            "content_type",
            "caption",
            "likes",
            "comments",
            "shares",
            "impressions",
            "engagement",
            "engagement_rate",
        ]
    ],
    use_container_width=True,
    hide_index=True,
)

st.subheader("Insights")
ic1, ic2 = st.columns(2)
with ic1:
    st.markdown("**Best time to post (by engagement rate)**")
    st.dataframe(insights["best_hours"], use_container_width=True, hide_index=True)
    st.markdown("**Best day to post (by engagement rate)**")
    st.dataframe(insights["best_weekdays"], use_container_width=True, hide_index=True)
with ic2:
    st.markdown("**Topic hints (from top-performing captions)**")
    st.write(", ".join(insights["top_terms"]) if insights["top_terms"] else "—")
    st.markdown("**Trend ideas (Google Trends)**")
    seeds = tuple((insights["top_terms"][:5] if insights["top_terms"] else []))
    tcols = st.columns([2, 1, 1])
    with tcols[0]:
        trends_geo = st.selectbox("Geo", options=["IN", "US", "GB", "AU", "CA", "GLOBAL"], index=0)
    with tcols[1]:
        trends_window = st.selectbox("Window", options=["now 7-d", "today 1-m", "today 3-m"], index=0)
    with tcols[2]:
        fetch_trends = st.button("Fetch trends", use_container_width=True, disabled=not seeds)

    if not seeds:
        st.caption("Add captions (or upload data) to generate seed keywords for trends.")
    elif fetch_trends:
        try:
            geo = "" if trends_geo == "GLOBAL" else trends_geo
            trends = _cached_trends(seed_terms=seeds, geo=geo, timeframe=trends_window)
            if trends.empty:
                st.write("—")
            else:
                st.dataframe(trends.head(20), use_container_width=True, hide_index=True)
        except Exception as e:
            msg = str(e)
            if "429" in msg:
                st.warning(
                    "Google Trends rate-limited the request (429). Wait 10–30 minutes and try again, "
                    "or change Geo/Window. The rest of the app still works offline."
                )
            else:
                st.caption(f"Trends unavailable: {e}")
    st.markdown("**Anomalies (spikes)**")
    st.dataframe(insights["spikes"], use_container_width=True, hide_index=True)

st.subheader("Export")
export_cols = st.columns(3)
with export_cols[0]:
    st.download_button(
        "Download normalized posts CSV",
        data=df.to_csv(index=False).encode("utf-8"),
        file_name="socialpulse_normalized_posts.csv",
        mime="text/csv",
        use_container_width=True,
    )
with export_cols[1]:
    st.download_button(
        "Download daily KPIs CSV",
        data=daily.to_csv(index=False).encode("utf-8"),
        file_name="socialpulse_daily_kpis.csv",
        mime="text/csv",
        use_container_width=True,
    )
with export_cols[2]:
    st.download_button(
        "Download top posts CSV",
        data=tp.to_csv(index=False).encode("utf-8"),
        file_name="socialpulse_top_posts.csv",
        mime="text/csv",
        use_container_width=True,
    )

