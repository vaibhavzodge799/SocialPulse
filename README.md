## SocialPulse — Unified Social Media Analytics (MVP)

SocialPulse is a lightweight, offline-first dashboard that lets creators and businesses view **cross-platform social analytics in one place** by importing platform exports (CSV).

### What’s included (MVP)
- Import post-level analytics CSVs for multiple platforms (Instagram/Facebook/X templates included)
- Unified KPIs (engagement rate, reach/impressions, follower growth)
- Cross-platform comparisons
- Insights (best time/day, top content themes, growth anomalies)
- Exportable summary (CSV)

### Optional live features
- **YouTube (public stats)**: fetch latest video stats using a YouTube Data API key (no OAuth).
- **Trend ideas**: pull related/rising queries via Google Trends (network required).

### Run locally
1) Create a virtual environment and install dependencies:

```bash
python3 -m venv .venv
source .venv/bin/activate
cd socialpulse
pip install -r requirements.txt
```

2) Start the app:

```bash
streamlit run app.py
```

### Import format
Use the sample files in `sample_data/` as templates. You can upload multiple CSVs across platforms.

### Future scope (intentionally not in MVP)
- OAuth + official API connectors (Meta Graph API, X API, etc.)
- Scheduled ingestion (daily sync)
- Competitor benchmarking
- Content calendar + auto-post recommendations

