# Cetaphil Competitive Intelligence Dashboard

**Core question:** Where is Cetaphil's dermatologist-trust positioning defensible, and where are Indian D2C brands (The Derma Co, Minimalist, Dot & Key, Foxtale) taking ground?

## How to run
Open PowerShell in this folder, then:

```
.\.venv\Scripts\streamlit.exe run app.py
```

The dashboard opens in your browser at http://localhost:8501. Press `Ctrl+C` in PowerShell to stop it.

## Two scopes: Brand and Sunscreen
The **Scope** switch at the top of the app changes every tab between the whole brand and each brand's
flagship face sunscreen (listed, with product-page links, in `src/config.py` under `SUNSCREENS`).
Every evidence card carries a `scope` field: `"brand"` or `"sunscreen"`. Brand-level files are kept unchanged.

## Refreshing the data
| Tab | Brand scope | Sunscreen scope | How to refresh |
|---|---|---|---|
| Search Trends | `data/processed/search_trends.csv` | `data/processed/search_trends_sunscreen.csv` | Button in the tab (refreshes the scope you're viewing), or `.\.venv\Scripts\python.exe -m src.trends` / `... -m src.trends sunscreen` |
| News | `data/processed/news_cards.json` | same file (news is brand-level only) | Button in the tab, or `.\.venv\Scripts\python.exe -m src.news` |
| Website Messaging | `data/processed/website_messaging.json` (raw text in `data/raw/websites/`) | `data/processed/website_messaging_sunscreen.json` (raw text in `data/raw/websites/sunscreen/`) | Re-download with `.\.venv\Scripts\python.exe -m src.website_fetch` (or `... sunscreen`), then ask Claude to re-read and update the analysis |
| Positioning Map | `data/processed/positioning_scores.json` | `data/processed/positioning_scores_sunscreen.json` | Ask Claude to re-score after the evidence is updated |
| Say-Do Gap | `data/processed/say_do.json` | `data/processed/say_do_sunscreen.json` | Reviews live in `data/reviews/`, coding in `data/processed/review_coding.json`. After adding reviews, ask Claude to code them, then run `.\.venv\Scripts\python.exe -m src.say_do` (rebuilds both scopes) |

Search terms, website addresses and sunscreen product pages live in `src/config.py`.

## Rebuilding the setup (only if `.venv` is ever deleted)
```
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install --no-cache-dir -r requirements.txt
```
`--no-cache-dir` stops pip filling up the C: drive with download copies.

## Folders
- `app.py`: the dashboard itself
- `src/config.py`: brand list and core question (edit here to add or rename brands)
- `data/raw/`: original downloaded data (search exports, scraped pages)
- `data/processed/`: cleaned data the dashboard reads
- `notes/`: your own research notes
- `.venv/`: the private Python setup for this project (don't edit)
