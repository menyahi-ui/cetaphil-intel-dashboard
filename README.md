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
# Cetaphil Intel Dashboard
**Where is the incumbent exposed? A competitive teardown of Indian sunscreens.**

Cetaphil owns dermatologist trust. Four Indian D2C brands are borrowing the same science language, at lower prices and with louder marketing. This dashboard asks: where is Cetaphil's position defensible, and where are challengers taking ground?

**Brands:** Cetaphil (main), The Derma Co, Minimalist, Dot & Key, Foxtale
**Category:** Face sunscreens, India

## Positioning map
![positioning map](docs/map.png)

How each brand positions its sunscreen in its own messaging: clinical vs lifestyle, ingredient-led vs benefit-led. It shows what brands say about themselves, not how consumers perceive them. Scores are AI-estimated from product-page text, each linked to a quote.

## Say-Do gap
![Say-Do gap](docs/saydogap.png)

Do customers confirm what the brand promises? Each website claim is checked against reviews and forum posts and marked Confirmed, Contradicted, or Not mentioned.

## Key findings
1. **[Cetaphil's position]:** [e.g. Cetaphil is the only brand that is clinical and benefit-led, but ...]
2. **[Biggest gap]:** [e.g. Brand X promises "no white cast"; N of 30 reviews mention white cast]
3. **[Unclaimed ground]:** [e.g. customers keep raising ___, and no brand claims it]

## How it works
Everything is stored as evidence cards: brand, source, date, content, link, and a data type (observed, manual sample, AI-estimated). Insights link back to their evidence. Analysis was done with Claude. I reviewed outputs by hand and checked [N] of them against the sources, agreeing on [X]%.

Sources: Google Trends (India), Google News, brand product pages, a manual sample of [N] marketplace reviews, [N] Reddit posts and [N] X posts per brand.

## Limits
- Small manual samples. These show themes, not market share.
- Search interest is relative (0 to 100), not volume.
- Public data only, so this shows association, not causation.
- AI-estimated scores are hypotheses. I audited and corrected [N] of them.
- Forum users are not typical consumers.

## Run it
pip install -r requirements.txt
streamlit run app.py

## What I learned
I learned to design the system and direct AI to build it, and then to check its work. The most useful step was auditing the AI's scores, [one line on a score you changed and why].
