"""Say-Do Gap: website claims vs what customers say in reviews.

Inputs
  data/reviews/{marketplace,reddit,x}/*.txt      reviews pasted by hand
  data/processed/review_coding.json               Claude's manual coding of those reviews
  data/processed/website_messaging.json           each brand's top 5 website claims
Output
  data/processed/say_do.json                      evidence cards + claim verdicts + scores

Rebuild after changing the coding:  python -m src.say_do
The build stops with an error if a quote isn't found word-for-word in its review,
or if a review file has lines that the coding doesn't cover.
"""

import html
import json
import re
from datetime import date
from pathlib import Path

import pandas as pd

from src.config import ALL_BRANDS

ROOT = Path(__file__).resolve().parent.parent
REVIEWS = ROOT / "data" / "reviews"
PROCESSED = ROOT / "data" / "processed"
RAW_SITES = ROOT / "data" / "raw" / "websites"
CODING_FILE = PROCESSED / "review_coding.json"
OUT_FILES = {"brand": PROCESSED / "say_do.json", "sunscreen": PROCESSED / "say_do_sunscreen.json"}
WEB_FILES = {"brand": PROCESSED / "website_messaging.json", "sunscreen": PROCESSED / "website_messaging_sunscreen.json"}
CLAIM_KEYS = {"brand": "claims", "sunscreen": "claims_sunscreen"}
OUT_FILE = OUT_FILES["brand"]  # kept for older scripts

SOURCES = ["marketplace", "reddit", "x"]
SOURCE_NAME = {"marketplace": "Marketplace", "reddit": "Reddit", "x": "X"}
SOURCE_LETTER = {"marketplace": "M", "reddit": "R", "x": "X"}
FILE_SLUG = {"Cetaphil": "cetaphil", "The Derma Co": "derma_co", "Minimalist": "minimalist",
             "Dot & Key": "dot_and_key", "Foxtale": "foxtale"}
PREFIX = {"Cetaphil": "CET", "The Derma Co": "TDC", "Minimalist": "MIN", "Dot & Key": "DNK", "Foxtale": "FOX"}
MIN_ENTRIES = 2  # fewer entries than this on a claim -> "Not mentioned"

# Words searched for on the fetched homepage + About page, to see whether a brand
# talks about a customer theme anywhere (not just in its top 5 claims).
SITE_WORDS = {
    "cast": ["white cast"],
    "feel": ["lightweight", "light-weight", "greasy", "non-sticky"],
    "glow": ["glow", "dewy"],
    "protect": ["sun protection", "tanning", "de-tan", "broad spectrum", "uva"],
    "sweat": ["sweat", "water resistan"],
    "eyes": ["sting"],
    "acne": ["acne", "breakout", "comedogenic"],
    "pill": ["pilling"],
    "smell": ["fragrance"],
    "season": ["summer", "humid"],
}

_QUOTES = str.maketrans({"’": "'", "‘": "'", "“": '"', "”": '"'})


def _norm(s: str) -> str:
    return s.translate(_QUOTES).lower()


def _find(snippet: str, text: str, where: str) -> str:
    """Return the snippet exactly as written in the review (quote marks and case)."""
    i = _norm(text).find(_norm(snippet))
    if i < 0:
        raise ValueError(f"Quote not found in {where}: {snippet!r}")
    return text[i:i + len(snippet)]


def _read_entries(brand: str, source: str, coding: dict) -> list:
    key = f"{FILE_SLUG[brand]}/{source}"
    path = REVIEWS / source / f"{FILE_SLUG[brand]}.txt"
    lines = path.read_text(encoding="utf-8-sig").splitlines()
    if not lines or not lines[0].startswith("SOURCE:"):
        raise ValueError(f"{path} should start with a 'SOURCE: ..., BRAND: ...' line")
    content = {n for n, l in enumerate(lines, start=1) if n > 1 and l.strip()}
    segments = coding["segments"].get(key, [])
    covered = {n for a, b in segments for n in range(a, b + 1)}
    if content - covered:
        raise ValueError(f"{path}: lines {sorted(content - covered)} have text but aren't coded yet. "
                         "Ask Claude to code the new reviews.")
    entries = []
    for i, ((a, b), codes) in enumerate(zip(segments, coding["codes"].get(key, [])), start=1):
        text = " ".join(lines[n - 1].strip() for n in range(a, b + 1) if lines[n - 1].strip())
        eid = f"{PREFIX[brand]}-{SOURCE_LETTER[source]}{i:02d}"
        themes_seen = [c[0] for c in codes]
        if len(themes_seen) != len(set(themes_seen)):
            raise ValueError(f"{eid}: a theme is coded twice")
        entries.append({
            "id": eid, "brand": brand, "source": source,
            "other_variant": coding.get("other_variant", {}).get(eid),
            "file": f"data/reviews/{source}/{FILE_SLUG[brand]}.txt",
            "lines": f"{a}" if a == b else f"{a}-{b}",
            "text": text,
            "codes": [{"theme": t, "polarity": p, "quote": _find(q, text, eid)} for t, p, q in codes],
        })
    return entries


def _top_themes(entries: list, themes: dict, n: int = 5) -> list:
    order = list(themes)
    tally = {}
    for e in entries:
        for c in e["codes"]:
            t = tally.setdefault(c["theme"], {"pos": [], "neg": []})
            t["pos" if c["polarity"] == "+" else "neg"].append((e["id"], c["quote"]))
    ranked = sorted(tally.items(), key=lambda kv: (-(len(kv[1]["pos"]) + len(kv[1]["neg"])), order.index(kv[0])))
    out = []
    for theme, t in ranked[:n]:
        if t["pos"] and t["neg"]:
            picks = [("+",) + t["pos"][0], ("-",) + t["neg"][0]]
        else:
            pol = "+" if t["pos"] else "-"
            picks = [(pol,) + q for q in (t["pos"] or t["neg"])[:2]]
        out.append({
            "theme": theme, "label": themes[theme]["label"],
            "entries": len(t["pos"]) + len(t["neg"]),
            "positive": len(t["pos"]), "negative": len(t["neg"]),
            "positive_means": themes[theme]["pos"], "negative_means": themes[theme]["neg"],
            "quotes": [{"entry_id": i, "polarity": p, "quote": q} for p, i, q in picks],
        })
    return out


def _source_gap(split: dict) -> str:
    m, r = split["marketplace"], split["reddit"]
    nm, nr = m["for"] + m["against"], r["for"] + r["against"]
    fmt = lambda s: f"{s['for']} for, {s['against']} against"
    if nm == 0 and nr == 0:
        return "Neither source mentions it."
    if nm == 0 or nr == 0:
        talk, quiet = ("Reddit", "Marketplace") if nm == 0 else ("Marketplace", "Reddit")
        return f"Only {talk} speaks to this ({fmt(r if nm == 0 else m)}); {quiet} reviews are silent."
    lean = lambda s: (s["for"] > s["against"]) - (s["for"] < s["against"])
    words = {1: "leans for", 0: "is split", -1: "leans against"}
    if lean(m) == lean(r):
        return f"Agree: both {words[lean(m)].replace('leans', 'lean').replace('is split', 'are split')} (Marketplace {fmt(m)}; Reddit {fmt(r)})."
    return f"Disagree: Marketplace {words[lean(m)]} ({fmt(m)}); Reddit {words[lean(r)]} ({fmt(r)})."


def _check_claim(claim: dict, spec: dict, entries: list) -> dict:
    by_id = {e["id"]: e for e in entries}
    stances = []  # (entry, stance, quote)
    if "themes" in spec:
        for e in entries:
            if e["id"] in spec.get("exclude", []):
                continue
            hits = [c for c in e["codes"] if c["theme"] in spec["themes"]]
            if hits:
                neg = [c for c in hits if c["polarity"] == "-"]
                pick = neg[0] if neg else hits[0]
                stances.append((e, "-" if neg else "+", pick["quote"]))
    else:
        for eid, stance in spec["entries"].items():
            e = by_id[eid]
            stances.append((e, stance, e["text"] if len(e["text"]) < 160 else e["text"][:157] + "…"))
    sup = [s for s in stances if s[1] == "+"]
    con = [s for s in stances if s[1] == "-"]
    if len(stances) < MIN_ENTRIES:
        verdict = "Not mentioned"
    elif len(sup) > len(con):
        verdict = "Confirmed"
    else:
        verdict = "Contradicted"
    split = {src: {"for": sum(1 for s in sup if s[0]["source"] == src),
                   "against": sum(1 for s in con if s[0]["source"] == src)} for src in SOURCES}
    ev = lambda lst: [{"entry_id": e["id"], "source": e["source"], "quote": q, "other_variant": e["other_variant"]}
                      for e, _, q in lst]
    return {
        "claim": claim["claim"], "website_quote": claim["quote"],
        "verdict": verdict, "supporting": len(sup), "contradicting": len(con),
        "by_source": split, "source_gap": _source_gap(split),
        "themes_checked": spec.get("themes", []),
        "evidence_for": ev(sup), "evidence_against": ev(con), "note": spec["note"],
    }


def _site_text(brand: str, web_card: dict) -> str:
    """Brand scope: homepage + About page. Sunscreen scope: the brand-written copy of the
    product page only (the card lists its sections), so on-page customer reviews don't count."""
    if web_card.get("scope") != "sunscreen":
        slug = re.sub(r"[^a-z0-9]+", "_", brand.lower()).strip("_")
        return "\n".join(f.read_text(encoding="utf-8") for f in RAW_SITES.glob(f"{slug}_*.txt")).lower()
    text = (ROOT / web_card["raw_file"]).read_text(encoding="utf-8")
    parts, pos = [], 0
    for s in web_card["copy_sections"]:
        i = text.find(s["from"], pos)
        j = text.find(s["to"], i)
        parts.append(text[i:j + len(s["to"])])
        pos = j + len(s["to"])
    return re.sub(r"\s+", " ", "\n".join(parts)).lower()


def build(scope: str = "brand") -> dict:
    coding = json.loads(CODING_FILE.read_text(encoding="utf-8"))
    web = json.loads(WEB_FILES[scope].read_text(encoding="utf-8"))
    claims_by_brand = {c["brand"]: c for c in web["cards"]}
    themes = coding["themes"]
    today = date.today().isoformat()

    entries, theme_cards, claim_cards, counts = [], [], [], []
    for brand in ALL_BRANDS:
        b_entries = []
        row = {"Brand": brand}
        for src in SOURCES:
            es = _read_entries(brand, src, coding)
            b_entries += es
            row[SOURCE_NAME[src]] = len(es)
            if es:
                theme_cards.append({
                    "id": f"rev-{FILE_SLUG[brand]}-{src}", "brand": brand, "source": src,
                    "source_file": f"data/reviews/{src}/{FILE_SLUG[brand]}.txt",
                    "date": today, "data_type": "manual sample, AI-coded",
                    "scope": "sunscreen",  # every review entry is about a sunscreen
                    "content": {"entries": len(es), "top_themes": _top_themes(es, themes)},
                })
        row["Total"] = len(b_entries)
        counts.append(row)
        entries += b_entries

        web_card = claims_by_brand[brand]
        specs = coding[CLAIM_KEYS[scope]][brand]
        checks = [_check_claim(c, s, b_entries) for c, s in zip(web_card["content"]["top_claims"], specs)]
        confirmed = sum(c["verdict"] == "Confirmed" for c in checks)
        contradicted = sum(c["verdict"] == "Contradicted" for c in checks)

        # What customers raise that none of the top claims are checked against.
        covered = {t for s in specs for t in s.get("themes", []) + s.get("covers", [])}
        site = _site_text(brand, web_card)
        unaddressed = []
        for t in _top_themes(b_entries, themes, n=len(themes)):
            if t["theme"] in covered or t["entries"] < 3:
                continue
            # \b: match whole words from their start, so "sting" doesn't match "testing".
            words = {w: len(re.findall(r"\b" + re.escape(w), site)) for w in SITE_WORDS.get(t["theme"], [])}
            words = {w: n for w, n in words.items() if n}
            by_src = {SOURCE_NAME[s]: sum(1 for e in b_entries if e["source"] == s and
                                          any(c["theme"] == t["theme"] for c in e["codes"])) for s in SOURCES}
            unaddressed.append({**{k: t[k] for k in ("theme", "label", "entries", "positive", "negative",
                                                     "positive_means", "negative_means")},
                                "by_source": by_src, "site_words": words,
                                "site_checked": t["theme"] in SITE_WORDS})
        claim_cards.append({
            "id": f"saydo-{'sun-' if scope == 'sunscreen' else ''}{FILE_SLUG[brand]}", "brand": brand,
            "product": web_card.get("product"), "date": today,
            "data_type": "manual sample, AI-coded", "scope": scope, "website_card": web_card["id"],
            "content": {
                "claims": checks,
                "score": {"confirmed": confirmed, "contradicted": contradicted,
                          "not_mentioned": len(checks) - confirmed - contradicted,
                          "checked": len(checks), "value": confirmed / len(checks)},
                "customer_themes_not_in_claims": unaddressed,
            },
        })

    out = {
        "built_on": today, "coded_by": coding["coded_by"], "scope": scope,
        "variant_note": coding.get("variant_note", ""),
        "rule": (f"Each top website claim is compared with the review entries coded to the themes it promises. "
                 f"Confirmed = at least {MIN_ENTRIES} entries speak to it and more support it than contradict it. "
                 f"Contradicted = at least {MIN_ENTRIES} entries speak to it and contradictions equal or outnumber support. "
                 f"Not mentioned = fewer than {MIN_ENTRIES} entries speak to it, or the claim is about a product "
                 "the reviews don't cover. Say-Do score = Confirmed ÷ claims checked (all 5)."),
        "counts": counts, "segment_notes": coding["segment_notes"],
        "themes": themes, "theme_cards": theme_cards, "claim_cards": claim_cards, "entries": entries,
    }
    OUT_FILES[scope].write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    return out


def load(scope: str = "brand"):
    path = OUT_FILES[scope]
    if not path.exists():
        return None
    return json.loads(path.read_text(encoding="utf-8"))


# ---------- tables for the tab ----------

def counts_df(data) -> pd.DataFrame:
    return pd.DataFrame(data["counts"])


def scores_df(data) -> pd.DataFrame:
    rows = []
    for c in data["claim_cards"]:
        s = c["content"]["score"]
        rows.append({
            "Brand": c["brand"], "Score": s["value"], "Confirmed": s["confirmed"],
            "Contradicted": s["contradicted"], "Not mentioned": s["not_mentioned"], "Checked": s["checked"],
            "Calculation": f"{s['confirmed']} confirmed ÷ {s['checked']} checked = {s['value']:.0%}",
            "Of claims reviews could test": (
                f"{s['confirmed']} of {s['confirmed'] + s['contradicted']}"
                if s["confirmed"] + s["contradicted"] else "none testable"
            ),
        })
    return pd.DataFrame(rows)


_STYLE = """
<style>
  .sd-wrap { overflow-x: auto; }
  .sd { border-collapse: collapse; width: 100%; font-size: 0.86rem; line-height: 1.4; }
  .sd th, .sd td { border: 1px solid rgba(128,128,128,0.25); padding: 7px 10px; vertical-align: top; text-align: left; }
  .sd th { font-weight: 600; }
  .sd .q { font-style: italic; opacity: 0.85; }
  .sd .n { opacity: 0.65; font-size: 0.78rem; }
  .sd .v { font-weight: 600; white-space: nowrap; padding: 2px 8px; border-radius: 4px; display: inline-block; }
  .sd .v-Confirmed { background: rgba(0,170,120,0.16); }
  .sd .v-Contradicted { background: rgba(220,70,50,0.16); }
  .sd .v-Not { background: rgba(128,128,128,0.14); }
  .sd ul { margin: 2px 0 0 0; padding-left: 16px; }
  .sd li { margin-bottom: 2px; }
  .sd .hd { font-weight: 600; margin-top: 4px; }
</style>"""

_ICON = {"Confirmed": "✔ Confirmed", "Contradicted": "✖ Contradicted", "Not mentioned": "– Not mentioned"}


def claims_html(data, brand: str) -> str:
    e = html.escape
    card = next(c for c in data["claim_cards"] if c["brand"] == brand)
    body = ""
    for i, c in enumerate(card["content"]["claims"], start=1):
        def quotes(lst, max_n=3):
            if not lst:
                return ""
            li = "".join(f"<li><span class='q'>“{e(q['quote'])}”</span> <span class='n'>{e(q['entry_id'])}"
                         + (f" † {e(q['other_variant'])}" if q.get("other_variant") else "") + "</span></li>"
                         for q in lst[:max_n])
            more = f"<li class='n'>+ {len(lst) - max_n} more</li>" if len(lst) > max_n else ""
            return f"<ul>{li}{more}</ul>"
        ev = ""
        if c["supporting"] or c["contradicting"]:
            ev += f"<div class='hd'>{c['supporting']} for · {c['contradicting']} against</div>"
            if c["evidence_for"]:
                ev += "<div class='n'>For:</div>" + quotes(c["evidence_for"])
            if c["evidence_against"]:
                ev += "<div class='n'>Against:</div>" + quotes(c["evidence_against"])
        ev += f"<div class='n' style='margin-top:4px'>{e(c['note'])}</div>"
        cls = c["verdict"].split()[0]
        body += (f"<tr><td>{i}</td><td><b>{e(c['claim'])}</b><div class='q n'>Site: “{e(c['website_quote'])}”</div></td>"
                 f"<td><span class='v v-{cls}'>{_ICON[c['verdict']]}</span></td><td>{ev}</td>"
                 f"<td>{e(c['source_gap'])}</td></tr>")
    head = "<tr><th>#</th><th>Website claim</th><th>Verdict</th><th>Evidence from reviews</th><th>Source gap</th></tr>"
    return f"{_STYLE}<div class='sd-wrap'><table class='sd' style='min-width:900px'><thead>{head}</thead><tbody>{body}</tbody></table></div>"


def themes_html(data, brand: str) -> str:
    e = html.escape
    count = {r["Brand"]: r for r in data["counts"]}[brand]
    cells = ""
    for src in SOURCES:
        card = next((c for c in data["theme_cards"] if c["brand"] == brand and c["source"] == src), None)
        if card is None:
            cells += (f"<td><b>{SOURCE_NAME[src]}</b> <span class='n'>(0 entries)</span>"
                      "<div class='n' style='margin-top:6px'>No reviews in this file yet.</div></td>")
            continue
        items = ""
        for t in card["content"]["top_themes"]:
            qs = "".join(f"<li><span class='q'>“{e(q['quote'])}”</span> <span class='n'>{e(q['entry_id'])}</span></li>"
                         for q in t["quotes"])
            split = []
            if t["positive"]:
                split.append(f"{t['positive']} {e(t['positive_means'])}")
            if t["negative"]:
                split.append(f"{t['negative']} {e(t['negative_means'])}")
            items += (f"<li style='margin-bottom:8px'><b>{e(t['label'])}</b>: {t['entries']} entries"
                      f"<div class='n'>{' · '.join(split)}</div><ul>{qs}</ul></li>")
        cells += (f"<td style='width:33%'><b>{SOURCE_NAME[src]}</b> <span class='n'>({count[SOURCE_NAME[src]]} entries)</span>"
                  f"<ol style='padding-left:18px;margin-top:6px'>{items}</ol></td>")
    return f"{_STYLE}<div class='sd-wrap'><table class='sd' style='min-width:820px'><tr>{cells}</tr></table></div>"


def unaddressed_html(data, brand: str) -> str:
    e = html.escape
    card = next(c for c in data["claim_cards"] if c["brand"] == brand)
    rows = ""
    for t in card["content"]["customer_themes_not_in_claims"]:
        bs = t["by_source"]
        if not t["site_checked"]:
            site = "<span class='n'>not searched</span>"
        elif t["site_words"]:
            site = ", ".join(f"“{e(w)}” ×{n}" for w, n in t["site_words"].items())
        else:
            site = "<b>Never</b>"
        rows += (f"<tr><td><b>{e(t['label'])}</b></td><td>{t['entries']}</td>"
                 f"<td>{bs['Marketplace']} / {bs['Reddit']}</td>"
                 f"<td>{t['positive']} {e(t['positive_means'])} · {t['negative']} {e(t['negative_means'])}</td>"
                 f"<td>{site}</td></tr>")
    head = ("<tr><th>Customer theme</th><th>Entries</th><th>Marketplace / Reddit</th><th>Split</th>"
            "<th>Words on the brand's own page(s)</th></tr>")
    return f"{_STYLE}<div class='sd-wrap'><table class='sd' style='min-width:760px'><thead>{head}</thead><tbody>{rows}</tbody></table></div>"


if __name__ == "__main__":
    for sc in ("brand", "sunscreen"):
        d = build(sc)
        print(f"== {sc} scope")
        print(scores_df(d)[["Brand", "Confirmed", "Contradicted", "Not mentioned", "Calculation"]].to_string(index=False))
        print(f"Saved {OUT_FILES[sc]}\n")
    print(counts_df(d).to_string(index=False))
