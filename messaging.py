"""Website Messaging: reads the evidence cards in data/processed/website_messaging.json.

The cards were written by Claude reading each brand's homepage and About page
(raw text saved in data/raw/websites/). This module only loads and formats them.
"""

import html
import json
from pathlib import Path

import pandas as pd

from src.config import ALL_BRANDS

PROCESSED = Path(__file__).resolve().parent.parent / "data" / "processed"
CARDS_FILES = {
    "brand": PROCESSED / "website_messaging.json",                # homepage + About page
    "sunscreen": PROCESSED / "website_messaging_sunscreen.json",  # flagship sunscreen page
}
CARDS_FILE = CARDS_FILES["brand"]  # kept for older scripts


def load(scope: str = "brand"):
    """Return the whole file (dict) for this scope, or None if it doesn't exist yet."""
    path = CARDS_FILES[scope]
    if not path.exists():
        return None
    data = json.loads(path.read_text(encoding="utf-8"))
    order = {b: i for i, b in enumerate(ALL_BRANDS)}
    data["cards"].sort(key=lambda c: order.get(c["brand"], 99))
    return data


def scores(data) -> pd.DataFrame:
    return pd.DataFrame(
        {"Brand": c["brand"], "Score": c["content"]["clinical_lifestyle_score"]} for c in data["cards"]
    )


def comparison_html(data, selected: str) -> str:
    """Side-by-side table: one column per brand, one row per question."""
    e = html.escape
    cards = data["cards"]

    def claims(c):
        items = "".join(
            f"<li>{e(x['claim'])}<div class='q'>“{e(x['quote'])}”</div></li>" for x in c["content"]["top_claims"]
        )
        return f"<ol>{items}</ol>"

    def terms(c):
        return "<br>".join(f"{e(t['term'])} <span class='n'>({t['count']})</span>" for t in c["content"]["repeated_terms"])

    def sources(c):
        links = "<br>".join(f"<a href='{e(u)}' target='_blank'>{e(u)}</a>" for u in c["source_url"])
        return f"{links}<div class='n'>Read on {e(c['date'])}</div>"

    rows = [
        ("Clinical ↔ lifestyle score", lambda c: f"<b class='big'>{c['content']['clinical_lifestyle_score']}</b> / 10"),
        ("Evidence for score", lambda c: f"<div class='q'>“{e(c['content']['score_evidence_quote'])}”</div>"
                                         f"<div>{e(c['content']['score_rationale'])}</div>"),
        ("Top 5 explicit claims", claims),
        ("Target audience", lambda c: e(c["content"]["target_audience"])),
        ("Tone", lambda c: " · ".join(e(t) for t in c["content"]["tone"])),
        ("Repeated words (times on page)", terms),
        ("Sources", sources),
        ("Caveats", lambda c: e(c["content"].get("caveats", ""))),
    ]

    head = "".join(
        f"<th class='{'sel' if c['brand'] == selected else ''}'>{e(c['brand'])}"
        + (f"<div class='n' style='font-weight:normal'>{e(c['product'])}</div>" if c.get("product") else "")
        + "</th>"
        for c in cards
    )
    body = ""
    for label, fn in rows:
        cells = "".join(f"<td class='{'sel' if c['brand'] == selected else ''}'>{fn(c)}</td>" for c in cards)
        body += f"<tr><th class='rowh'>{e(label)}</th>{cells}</tr>"

    style = """
    <style>
      .wm-wrap { overflow-x: auto; }
      .wm { border-collapse: collapse; width: 100%; min-width: 1100px; font-size: 0.86rem; line-height: 1.4; }
      .wm th, .wm td { border: 1px solid rgba(128,128,128,0.25); padding: 8px 10px; vertical-align: top; text-align: left; }
      .wm thead th { font-size: 0.95rem; }
      .wm th.rowh { width: 140px; font-weight: 600; }
      .wm td, .wm thead th:not(:first-child) { width: 18%; }
      .wm .sel { background: rgba(128,128,128,0.10); }
      .wm ol { margin: 0; padding-left: 1.1rem; }
      .wm li { margin-bottom: 6px; }
      .wm .q { font-style: italic; opacity: 0.75; margin: 2px 0 4px; }
      .wm .n { opacity: 0.65; font-size: 0.8rem; }
      .wm .big { font-size: 1.3rem; }
      .wm a { word-break: break-all; }
    </style>"""
    return f"{style}<div class='wm-wrap'><table class='wm'><thead><tr><th></th>{head}</tr></thead><tbody>{body}</tbody></table></div>"
