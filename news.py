"""News headlines for the News tab, from Google News RSS (India edition).

Each headline is stored as an "evidence card" in a local JSON file, so the
dashboard loads instantly and only contacts Google when you ask.

Refresh from PowerShell (in the project folder):
    .\\.venv\\Scripts\\python.exe -m src.news
"""

import hashlib
import json
import urllib.parse
import xml.etree.ElementTree as ET
from datetime import datetime, timedelta, timezone
from email.utils import parsedate_to_datetime
from pathlib import Path

import pandas as pd
import requests

from src.config import NEWS_TERMS

CACHE_FILE = Path(__file__).resolve().parent.parent / "data" / "processed" / "news_cards.json"
PER_BRAND = 20
IST = timezone(timedelta(hours=5, minutes=30))
FEED_URL = "https://news.google.com/rss/search?q={q}&hl=en-IN&gl=IN&ceid=IN:en"


def _fetch_brand(brand: str, query: str, fetched_at: str) -> list[dict]:
    url = FEED_URL.format(q=urllib.parse.quote(query))
    resp = requests.get(url, timeout=20, headers={"User-Agent": "Mozilla/5.0"})
    resp.raise_for_status()
    cards = []
    for item in ET.fromstring(resp.content).findall("./channel/item"):
        source = (item.findtext("source") or "").strip()
        headline = (item.findtext("title") or "").strip()
        # Google appends " - Publication" to every title (sometimes twice); drop it.
        while source and headline.endswith(f" - {source}"):
            headline = headline[: -len(source) - 3].strip()
        link = (item.findtext("link") or "").strip()
        published = parsedate_to_datetime(item.findtext("pubDate")).astimezone(IST)
        cards.append({
            "id": hashlib.sha1(f"{brand}|{link}".encode()).hexdigest()[:12],
            "brand": brand,
            "source": source,
            "date": published.isoformat(),
            "headline": headline,
            "link": link,
            "data_type": "observed",
            "scope": "brand",
            "search_term": query,
            "fetched_at": fetched_at,
        })
    # Google sorts by relevance, not date: keep the most recent ones.
    cards.sort(key=lambda c: c["date"], reverse=True)
    return cards[:PER_BRAND]


def fetch_and_save() -> dict:
    """Pull fresh headlines for every brand and overwrite the local file.

    All-or-nothing: if any brand fails, nothing is saved, so the file never
    ends up with some brands fresh and others missing.
    """
    fetched_at = datetime.now(IST).isoformat(timespec="seconds")
    cards = []
    for brand, query in NEWS_TERMS.items():
        cards.extend(_fetch_brand(brand, query, fetched_at))
    payload = {"fetched_at": fetched_at, "search_terms": NEWS_TERMS, "cards": cards}
    CACHE_FILE.parent.mkdir(parents=True, exist_ok=True)
    CACHE_FILE.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    return payload


def load_cached():
    """Return (cards as a table, fetched-at time), or (None, None).

    Returns None if the file was made with different search terms than those
    now in src/config.py, so old results never appear under new labels.
    """
    if not CACHE_FILE.exists():
        return None, None
    payload = json.loads(CACHE_FILE.read_text(encoding="utf-8"))
    if payload.get("search_terms") != NEWS_TERMS:
        return None, None
    df = pd.DataFrame(payload["cards"])
    df["date"] = pd.to_datetime(df["date"])
    return df, datetime.fromisoformat(payload["fetched_at"])


def share_of_voice(df: pd.DataFrame, as_of: datetime, days: int = 30) -> pd.DataFrame:
    """Headline count per brand in the last `days` days before `as_of`."""
    recent = df[df["date"] >= as_of - timedelta(days=days)]
    counts = recent.groupby("brand").size().reindex(list(NEWS_TERMS), fill_value=0)
    total = counts.sum()
    out = pd.DataFrame({"Brand": counts.index, "Headlines": counts.values})
    out["Share"] = out["Headlines"] / total if total else 0.0
    # If every one of a brand's saved headlines falls in the window, the real
    # number could be higher than we can see.
    out["Capped"] = out["Headlines"] >= PER_BRAND
    return out


if __name__ == "__main__":
    print("Fetching Google News (India) for: " + ", ".join(NEWS_TERMS.values()))
    saved = fetch_and_save()
    print(f"Saved {len(saved['cards'])} headlines to {CACHE_FILE}\n")
    df, as_of = load_cached()
    print("Last 30 days:")
    print(share_of_voice(df, as_of).to_string(index=False))
