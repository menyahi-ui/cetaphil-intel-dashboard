"""Positioning Map: reads the scores in data/processed/positioning_scores.json.

Scores were set by Claude from the evidence cards already collected (website
messaging and news). Each score cites the card(s) it came from.
"""

import html
import json
from pathlib import Path

import pandas as pd

from src.config import ALL_BRANDS

PROCESSED = Path(__file__).resolve().parent.parent / "data" / "processed"
SCORES_FILES = {
    "brand": PROCESSED / "positioning_scores.json",
    "sunscreen": PROCESSED / "positioning_scores_sunscreen.json",
}
SCORES_FILE = SCORES_FILES["brand"]  # kept for older scripts


def load(scope: str = "brand"):
    path = SCORES_FILES[scope]
    if not path.exists():
        return None
    data = json.loads(path.read_text(encoding="utf-8"))
    order = {b: i for i, b in enumerate(ALL_BRANDS)}
    data["cards"].sort(key=lambda c: order.get(c["brand"], 99))
    return data


def _evidence_index() -> dict:
    """card id -> (label, url) for every website and news card, so citations can link out."""
    idx = {}
    for name, label in (("website_messaging.json", "Website card"),
                        ("website_messaging_sunscreen.json", "Sunscreen page card")):
        web = PROCESSED / name
        if web.exists():
            for c in json.loads(web.read_text(encoding="utf-8"))["cards"]:
                idx[c["id"]] = (label, c["source_url"][0])
    news = PROCESSED / "news_cards.json"
    if news.exists():
        for c in json.loads(news.read_text(encoding="utf-8"))["cards"]:
            idx[c["id"]] = (f"News card · {c['source']} · {c['date'][:10]}", c["link"])
    return idx


def _revised(axis: dict) -> str:
    audit = axis.get("audit")
    if not audit:
        return ""
    if audit["previous_score"] != axis["score"]:
        return f" (revised from {audit['previous_score']} after audit)"
    return " (confirmed by audit)"


def points(data) -> pd.DataFrame:
    """One row per brand, for the scatter plot (with hover text)."""
    rows = []
    for c in data["cards"]:
        x, y = c["content"]["x"], c["content"]["y"]
        rows.append({
            "Brand": c["brand"],
            "X": x["score"],
            "Y": y["score"],
            "Clinical ↔ Lifestyle": f"{x['score']}/10{_revised(x)}. {x['justification']}",
            "Ingredient ↔ Benefit": f"{y['score']}/10{_revised(y)}. {y['justification']}",
        })
    return pd.DataFrame(rows)


def evidence_table_html(data, selected: str) -> str:
    e = html.escape
    idx = _evidence_index()
    axis_names = {"x": data["axes"]["x"]["name"], "y": data["axes"]["y"]["name"]}
    body = ""
    for c in data["cards"]:
        sel = " class='sel'" if c["brand"] == selected else ""
        for i, axis in enumerate(("x", "y")):
            a = c["content"][axis]
            cites = ""
            for ev in a["evidence"]:
                label, url = idx.get(ev["card_id"], ("Card", ""))
                link = f"<a href='{e(url)}' target='_blank'>{e(label)}</a>" if url else e(label)
                cites += f"<div class='q'>“{e(ev['quote'])}”</div><div class='n'>{link} · id <code>{e(ev['card_id'])}</code></div>"
            product = f"<div class='n'>{e(c['product'])}</div>" if c.get("product") else ""
            brand_cell = f"<td rowspan='2'><b>{e(c['brand'])}</b>{product}</td>" if i == 0 else ""
            why = e(a["justification"])
            audit = a.get("audit")
            changed = audit and audit["previous_score"] != a["score"]
            if audit:
                c_ = audit["counts"]
                head = (f"Revised from {audit['previous_score']}" if changed else "Score confirmed") + \
                       f" after an audit on {e(audit['date'])}."
                names = audit.get("product_names")
                names_txt = (f"<br>Product names that name an ingredient, technology or strength: "
                             f"{names['with_ingredient_or_strength']} of {names['total']}.") if names else ""
                why += (
                    f"<div class='audit'><b>{head}</b> {e(audit['finding'])}<br>Claim count on the site: "
                    f"{c_['benefit']} benefit · {c_['ingredient_or_technology']} ingredient/technology · "
                    f"{c_['safety_gentleness_authority']} safety/gentleness/authority (not counted on this axis)."
                    f"{names_txt}</div>"
                )
            cc = a.get("claim_count")
            if cc:
                stmts = "".join(
                    f"<li><span class='n'>{e(s['category'].replace('_', ' ').replace('or technology', '/ technology'))}:</span> "
                    f"“{e(s['quote'])}”</li>" for s in cc["statements"]
                )
                why += (
                    f"<div class='audit'><b>Claim count on the product page:</b> {cc['benefit']} benefit · "
                    f"{cc['ingredient_or_technology']} ingredient/technology · {cc['safety_gentleness_authority']} "
                    f"safety/gentleness/authority (not counted). Benefit share {cc['benefit_share']:.0%} → "
                    f"{cc['mapped']:.1f}{' → −1 for an ingredient-named product' if cc['name_names_ingredient'] else ''}."
                    f"<details><summary>All {len(cc['statements'])} coded statements</summary><ul>{stmts}</ul></details></div>"
                )
            score = f"{a['score']}<div class='n'>was {audit['previous_score']}</div>" if changed else a["score"]
            body += (
                f"<tr{sel}>{brand_cell}<td>{e(axis_names[axis])}</td><td class='s'>{score}</td>"
                f"<td>{why}</td><td>{cites}</td></tr>"
            )
    style = """
    <style>
      .pm-wrap { overflow-x: auto; }
      .pm { border-collapse: collapse; width: 100%; min-width: 900px; font-size: 0.86rem; line-height: 1.4; }
      .pm th, .pm td { border: 1px solid rgba(128,128,128,0.25); padding: 7px 10px; vertical-align: top; text-align: left; }
      .pm .s { font-size: 1.15rem; font-weight: 600; text-align: center; width: 60px; }
      .pm tr.sel td { background: rgba(128,128,128,0.10); }
      .pm .q { font-style: italic; opacity: 0.8; margin-top: 2px; }
      .pm .n { opacity: 0.65; font-size: 0.78rem; margin-bottom: 4px; font-weight: normal; }
      .pm .audit { margin-top: 6px; padding: 6px 8px; border-left: 3px solid rgba(128,128,128,0.5); font-size: 0.8rem; }
    </style>"""
    head = "<tr><th>Brand</th><th>Axis</th><th>Score</th><th>Justification</th><th>Evidence (from cards)</th></tr>"
    return f"{style}<div class='pm-wrap'><table class='pm'><thead>{head}</thead><tbody>{body}</tbody></table></div>"
