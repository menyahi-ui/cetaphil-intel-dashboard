"""Google Trends data for the Search Trends tab.

Pulls 12 months of weekly search interest in India and saves it to a local
file, so the dashboard loads instantly and only contacts Google when you ask.
Two scopes: brand names (TREND_TERMS) and sunscreen searches (SUNSCREEN_TREND_TERMS).

Refresh from PowerShell (in the project folder):
    .\\.venv\\Scripts\\python.exe -m src.trends             (brand terms)
    .\\.venv\\Scripts\\python.exe -m src.trends sunscreen   (sunscreen terms)
"""

from datetime import datetime
from pathlib import Path

import pandas as pd

from src.config import SUNSCREEN_TREND_TERMS, TREND_TERMS

PROCESSED = Path(__file__).resolve().parent.parent / "data" / "processed"
CACHE_FILES = {"brand": PROCESSED / "search_trends.csv", "sunscreen": PROCESSED / "search_trends_sunscreen.csv"}
TERMS = {"brand": TREND_TERMS, "sunscreen": SUNSCREEN_TREND_TERMS}
CACHE_FILE = CACHE_FILES["brand"]  # kept for older scripts
GEO = "IN"                 # India
TIMEFRAME = "today 12-m"   # last 12 months, weekly points
WEEKS_3M = 13              # roughly 3 months of weekly data


def fetch_and_save(scope: str = "brand") -> pd.DataFrame:
    """Ask Google Trends for fresh data and overwrite the local file for this scope."""
    from pytrends.request import TrendReq  # loaded only when refreshing

    terms = list(TERMS[scope].values())
    client = TrendReq(hl="en-IN", tz=-330, timeout=(10, 30))
    client.build_payload(terms, timeframe=TIMEFRAME, geo=GEO)
    df = client.interest_over_time()
    if df.empty:
        raise RuntimeError("Google Trends returned no data for these terms.")

    # The latest week is usually still in progress, which makes it look
    # artificially low. Leave it out.
    if "isPartial" in df.columns:
        df = df[df["isPartial"] != True].drop(columns="isPartial")  # noqa: E712

    df.index.name = "week"
    CACHE_FILES[scope].parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(CACHE_FILES[scope])
    return df


def load_cached(scope: str = "brand"):
    """Return (data with one column per brand, last-updated time), or (None, None).

    Also returns None if the saved file was made with different search terms
    than the ones currently in src/config.py, so stale data is never shown
    under the wrong label.
    """
    path, terms = CACHE_FILES[scope], TERMS[scope]
    if not path.exists():
        return None, None
    df = pd.read_csv(path, index_col="week", parse_dates=["week"])
    if list(df.columns) != list(terms.values()):
        return None, None
    df = df.rename(columns={term: brand for brand, term in terms.items()})
    return df, datetime.fromtimestamp(path.stat().st_mtime)


def summarise(df: pd.DataFrame, scope: str = "brand") -> pd.DataFrame:
    """Average interest per brand, and how the last 3 months compare with the 3 before."""
    last = df.tail(WEEKS_3M).mean()
    prev = df.iloc[-2 * WEEKS_3M:-WEEKS_3M].mean()
    return pd.DataFrame({
        "Brand": df.columns,
        "Search term": [TERMS[scope][b] for b in df.columns],
        "12-month average": df.mean().values,
        "Last 3 months": last.values,
        "Previous 3 months": prev.values,
        "Change (points)": (last - prev).values,
    })


def compare_scopes(brand_df: pd.DataFrame, sun_df: pd.DataFrame) -> pd.DataFrame:
    """Each brand's share of the five-brand total, brand searches vs sunscreen searches.

    The two charts are scaled separately by Google (each has its own 100), so raw
    index numbers can't be compared across them; shares of each chart's total can.
    """
    def shares(df):
        avg, last = df.mean(), df.tail(WEEKS_3M).mean()
        return avg / avg.sum(), last / last.sum()

    b_all, b_3m = shares(brand_df)
    s_all, s_3m = shares(sun_df)
    out = pd.DataFrame({
        "Brand": brand_df.columns,
        "Brand searches: share (12 m)": b_all.values,
        "Sunscreen searches: share (12 m)": s_all[brand_df.columns].values,
        "Brand searches: share (last 3 m)": b_3m.values,
        "Sunscreen searches: share (last 3 m)": s_3m[brand_df.columns].values,
    })
    out["Sunscreen minus brand share (12 m, points)"] = (
        out["Sunscreen searches: share (12 m)"] - out["Brand searches: share (12 m)"]
    ) * 100
    return out


if __name__ == "__main__":
    import sys

    scope = "sunscreen" if "sunscreen" in sys.argv[1:] else "brand"
    print(f"Fetching Google Trends ({GEO}, {TIMEFRAME}) for: {', '.join(TERMS[scope].values())}")
    data = fetch_and_save(scope)
    print(f"Saved {len(data)} weeks to {CACHE_FILES[scope]}\n")
    print(summarise(load_cached(scope)[0], scope).round(1).to_string(index=False))
