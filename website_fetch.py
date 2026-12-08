"""Download the visible text of each brand's homepage and About page.

Saves plain text (no code, no images) to data/raw/websites/, one file per page,
with the URL and date at the top. These files are the source material for the
Website Messaging analysis.

Run from PowerShell (in the project folder):
    .\\.venv\\Scripts\\python.exe -m src.website_fetch            (homepage + About)
    .\\.venv\\Scripts\\python.exe -m src.website_fetch sunscreen  (flagship sunscreen pages)
"""

import re
from datetime import datetime
from pathlib import Path
from urllib.parse import urljoin, urlparse

import lxml.html
import requests

from src.config import SUNSCREENS, WEBSITES

OUT_DIR = Path(__file__).resolve().parent.parent / "data" / "raw" / "websites"
HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                  "(KHTML, like Gecko) Chrome/131.0 Safari/537.36",
    "Accept-Language": "en-IN,en;q=0.9",
}


def slug(brand: str) -> str:
    return re.sub(r"[^a-z0-9]+", "_", brand.lower()).strip("_")


def get_page(url: str):
    resp = requests.get(url, headers=HEADERS, timeout=25, allow_redirects=True)
    resp.raise_for_status()
    return resp.url, lxml.html.fromstring(resp.content)


def visible_text(doc) -> str:
    for bad in doc.xpath("//script|//style|//noscript|//svg|//template|//iframe"):
        bad.drop_tree()
    body = doc.find("body")
    raw = (body if body is not None else doc).text_content()
    lines = [re.sub(r"\s+", " ", ln).strip() for ln in raw.splitlines()]
    out, seen = [], set()
    for ln in lines:
        if ln and ln not in seen:        # drop blanks and repeated menu items
            out.append(ln)
            seen.add(ln)
    return "\n".join(out)


def find_about(home_url: str, doc) -> str | None:
    host = urlparse(home_url).netloc
    candidates = []
    for a in doc.xpath("//a[@href]"):
        href = urljoin(home_url, a.get("href"))
        label = (a.text_content() or "").strip().lower()
        path = urlparse(href).path.lower()
        if urlparse(href).netloc != host:
            continue
        if "about" in path or label in {"about", "about us", "our story", "who we are"}:
            candidates.append((0 if "about" in path else 1, len(path), href))
    return sorted(candidates)[0][2] if candidates else None


def save(brand: str, page: str, url: str, text: str) -> Path:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    path = OUT_DIR / f"{slug(brand)}_{page}.txt"
    header = f"URL: {url}\nFETCHED: {datetime.now():%Y-%m-%d %H:%M}\n\n"
    path.write_text(header + text, encoding="utf-8")
    return path


def fetch_sunscreens():
    """Save the visible text of each flagship sunscreen page to data/raw/websites/sunscreen/."""
    out = OUT_DIR / "sunscreen"
    out.mkdir(parents=True, exist_ok=True)
    for brand, p in SUNSCREENS.items():
        try:
            final_url, doc = get_page(p["url"])
            text = visible_text(doc)
            path = out / f"{slug(brand)}.txt"
            path.write_text(f"URL: {final_url}\nFETCHED: {datetime.now():%Y-%m-%d %H:%M}\n\n{text}", encoding="utf-8")
            print(f"  {brand:12} {len(text.split()):5} words -> {path.relative_to(OUT_DIR.parent.parent.parent)}")
        except Exception as err:
            print(f"  {brand:12} FAILED: {err}  (paste the page text into data/raw/websites/sunscreen/{slug(brand)}.txt)")


def main():
    for brand, home in WEBSITES.items():
        print(f"\n== {brand}")
        try:
            final_url, doc = get_page(home)
            about = find_about(final_url, doc)
            text = visible_text(doc)
            print(f"  homepage {final_url}  ({len(text.split())} words) -> {save(brand, 'home', final_url, text).name}")
        except Exception as err:
            print(f"  homepage FAILED: {err}")
            continue
        if not about:
            print("  about page: no About link found on homepage")
            continue
        try:
            about_url, adoc = get_page(about)
            atext = visible_text(adoc)
            print(f"  about    {about_url}  ({len(atext.split())} words) -> {save(brand, 'about', about_url, atext).name}")
        except Exception as err:
            print(f"  about page FAILED ({about}): {err}")


if __name__ == "__main__":
    import sys

    if "sunscreen" in sys.argv[1:]:
        fetch_sunscreens()
    else:
        main()
