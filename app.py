"""Cetaphil Competitive Intelligence Dashboard.

Run with:  streamlit run app.py
"""

import pandas as pd
import streamlit as st

from src import charts, messaging, news, positioning, say_do, trends
from src.config import ALL_BRANDS, CORE_QUESTION, MAIN_BRAND, SCOPES, SUNSCREENS

st.set_page_config(page_title="Cetaphil CI Dashboard", layout="wide")

st.title("Skincare Competitive Intelligence: India")
st.caption(f"Core question: {CORE_QUESTION}")

# Scope toggle: the whole brand, or just its flagship face sunscreen.
scope_label = st.segmented_control(
    "Scope", SCOPES, default="Brand", key="scope",
    help="Brand: homepage, About page, brand-name searches. Sunscreen: each brand's flagship face sunscreen "
         "(the category your review files cover).",
) or "Brand"
scope = scope_label.lower()
if scope == "sunscreen":
    st.caption("**Sunscreen scope.** Flagship face sunscreens: " + " · ".join(
        f"[{b}: {p['name']}]({p['url']})" for b, p in SUNSCREENS.items()))

# Sidebar: brand picker
st.sidebar.header("Filters")
brand = st.sidebar.selectbox("Brand", ALL_BRANDS, index=ALL_BRANDS.index(MAIN_BRAND))
st.sidebar.write(f"Viewing: **{brand}**")
st.sidebar.write(f"Scope: **{scope_label}**")

# Light or dark mode, so charts use matching colours.
mode = getattr(getattr(st.context, "theme", None), "type", None) or "light"

tab_search, tab_news, tab_web, tab_map, tab_saydo = st.tabs(
    ["Search Trends", "News", "Website Messaging", "Positioning Map", "Say-Do Gap"]
)


def trend_table(summary):
    st.dataframe(
        summary, hide_index=True, width="stretch",
        column_config={
            "12-month average": st.column_config.NumberColumn(format="%.1f"),
            "Last 3 months": st.column_config.NumberColumn(format="%.1f"),
            "Previous 3 months": st.column_config.NumberColumn(format="%.1f"),
            "Change (points)": st.column_config.NumberColumn(
                format="%+.1f",
                help="Average of the last 3 months minus the average of the 3 months before, in index points.",
            ),
        },
    )


with tab_search:
    what = "sunscreen searches" if scope == "sunscreen" else "brand-name searches"
    st.subheader(f"Search Trends: Google search interest in India, last 12 months ({what})")
    st.caption(
        "**How to read this:** numbers are *relative* search interest from Google Trends (0 to 100), "
        "not search volume. 100 is the busiest week for any of these five search terms over the period; "
        "everything else is scaled against it. So 50 means half as many searches as that peak week."
    )

    trends_df, updated = trends.load_cached(scope)

    col_info, col_btn = st.columns([3, 1])
    with col_btn:
        refresh = st.button("Refresh from Google", width="stretch")
    if refresh or trends_df is None:
        with st.spinner("Fetching from Google Trends…"):
            try:
                trends.fetch_and_save(scope)
                trends_df, updated = trends.load_cached(scope)
            except Exception as err:  # Google often rate-limits; keep any saved data.
                st.error(
                    "Couldn't reach Google Trends right now (it often limits repeated requests). "
                    "Wait a few minutes and try again. Any previously saved data is unchanged.\n\n"
                    f"Details: {err}"
                )
    with col_info:
        if updated:
            st.caption(f"Data saved on {updated:%d %b %Y, %H:%M}. Click refresh to pull the latest.")

    if trends_df is not None:
        st.altair_chart(charts.trend_chart(trends_df, MAIN_BRAND, brand, mode), width="stretch")
        summary = trends.summarise(trends_df, scope)
        st.markdown("**Average interest and 3-month change**")
        trend_table(summary)

        weak = summary.loc[summary["12-month average"] < 2, "Search term"].tolist()
        if weak:
            st.warning(
                "These search terms barely register on Google, so their lines will sit near zero: "
                + ", ".join(f"“{t}”" for t in weak)
                + ". People may search a different wording (e.g. “Dot and Key” rather than "
                "“Dot & Key skincare”). You can change the terms in `src/config.py`, then click refresh."
            )

        if scope == "sunscreen":
            brand_df, _ = trends.load_cached("brand")
            if brand_df is not None:
                st.markdown("**Compared with brand-name searches**")
                st.caption(
                    "Google scales each chart separately (each has its own 100), so index numbers can't be compared "
                    "across the two charts. Shares of each chart's five-brand total can. Note that two brand-level "
                    "terms are weak (“Dot & Key skincare”, “Minimalist skincare”), which understates those brands "
                    "in the brand chart."
                )
                comp = trends.compare_scopes(brand_df, trends_df)
                pct = {c: st.column_config.NumberColumn(format="percent") for c in comp.columns if "share" in c and "points" not in c}
                st.dataframe(comp, hide_index=True, width="stretch", column_config={
                    **pct,
                    "Sunscreen minus brand share (12 m, points)": st.column_config.NumberColumn(format="%+.1f"),
                })
                with st.expander("Brand-name search chart, for comparison"):
                    st.altair_chart(charts.trend_chart(brand_df, MAIN_BRAND, brand, mode), width="stretch")

with tab_news:
    st.subheader("News: recent headlines from Google News (India edition)")
    if scope == "sunscreen":
        st.info(
            "News is collected at brand level only (there's no sunscreen-specific news feed). In sunscreen scope "
            "the headline list below starts filtered to headlines that mention sunscreen, SPF or sun protection; "
            "the share-of-voice chart is still brand-level."
        )

    news_df, news_updated = news.load_cached()

    col_info, col_btn = st.columns([3, 1])
    with col_btn:
        refresh_news = st.button("Refresh from Google News", width="stretch")
    if refresh_news or news_df is None:
        with st.spinner("Fetching headlines from Google News…"):
            try:
                news.fetch_and_save()
                news_df, news_updated = news.load_cached()
            except Exception as err:
                st.error(
                    "Couldn't fetch news right now. Check your internet connection and try again "
                    "in a few minutes. Any previously saved headlines are unchanged.\n\n"
                    f"Details: {err}"
                )
    with col_info:
        if news_updated:
            st.caption(
                f"Headlines saved on {news_updated:%d %b %Y, %H:%M}: the {news.PER_BRAND} most recent "
                "per brand. Click refresh to pull the latest."
            )

    if news_df is not None:
        # (1) Share of voice
        st.markdown("**Share of voice: headlines in the last 30 days**")
        sov = news.share_of_voice(news_df, news_updated)
        st.altair_chart(charts.share_of_voice_chart(sov, MAIN_BRAND, brand, mode), width="stretch")
        st.caption(
            "A rough indicator only. It counts headlines Google News returns for each search term, "
            f"from at most {news.PER_BRAND} per brand, and a widely syndicated story counts once per outlet. "
            "It doesn't measure reach, sentiment, or paid media."
        )
        capped = sov.loc[sov["Capped"], "Brand"].tolist()
        if capped:
            st.warning(
                f"{', '.join(capped)}: all {news.PER_BRAND} saved headlines are from the last 30 days, "
                "so the true count is likely higher (shown as “20+”)."
            )

        # (2) Filterable headline list
        st.markdown("**Headlines**")
        f1, f2, f3 = st.columns([2, 1, 2])
        with f1:
            pick_brands = st.multiselect("Brands", list(news_df["brand"].unique()), default=list(news_df["brand"].unique()))
        with f2:
            period = st.selectbox("Period", ["Last 30 days", "Last 90 days", "All saved"], index=2)
        with f3:
            text = st.text_input("Search headlines or sources", placeholder="e.g. sunscreen, launch, ambassador")

        view = news_df[news_df["brand"].isin(pick_brands)]
        if scope == "sunscreen":
            sun_only = st.checkbox("Only headlines mentioning sunscreen / SPF / sun protection", value=True)
            if sun_only:
                view = view[view["headline"].str.contains(r"sunscreen|\bspf\b|sun protection|sunblock|\buv\b",
                                                          case=False, regex=True)]
        if period != "All saved":
            days = 30 if period == "Last 30 days" else 90
            view = view[view["date"] >= news_updated - pd.Timedelta(days=days)]
        if text:
            hit = view["headline"].str.contains(text, case=False, regex=False) | view["source"].str.contains(
                text, case=False, regex=False
            )
            view = view[hit]
        view = view.sort_values("date", ascending=False)

        st.caption(f"Showing {len(view)} of {len(news_df)} saved headlines. Click **Open** to read the article.")
        st.dataframe(
            view[["date", "brand", "source", "headline", "link", "data_type"]],
            hide_index=True,
            width="stretch",
            column_config={
                "date": st.column_config.DatetimeColumn("Date", format="D MMM YYYY"),
                "brand": "Brand",
                "source": "Source",
                "headline": st.column_config.TextColumn("Headline", width="large"),
                "link": st.column_config.LinkColumn("Link", display_text="Open"),
                "data_type": "Data type",
            },
        )

with tab_web:
    if scope == "sunscreen":
        st.subheader("Website Messaging: what each brand says about its flagship sunscreen")
    else:
        st.subheader("Website Messaging: what each brand says about itself")
    wm = messaging.load(scope)
    if wm is None:
        st.info(f"No analysis file yet ({messaging.CARDS_FILES[scope].name}).")
    else:
        where = ("each brand's flagship sunscreen product page (brand-written copy only; on-page customer "
                 "reviews excluded)") if scope == "sunscreen" else "each brand's official India homepage and About page"
        st.caption(
            f"**AI-extracted** by {wm['analyst']} on {wm['analysed_on']}, from {where}. Every quote is "
            "word-for-word from the site; claims, audience, tone and scores are interpretation. "
            "The selected brand's column is shaded."
        )
        st.markdown("**Clinical vs lifestyle positioning**")
        st.altair_chart(
            charts.score_strip_chart(messaging.scores(wm), MAIN_BRAND, brand, mode), width="stretch"
        )
        st.caption(wm["score_scale"])
        if scope == "sunscreen":
            other = messaging.load("brand")
            if other:
                both = messaging.scores(other).rename(columns={"Score": "Brand-level score"}).merge(
                    messaging.scores(wm).rename(columns={"Score": "Sunscreen score"}), on="Brand")
                both["Change"] = both["Sunscreen score"] - both["Brand-level score"]
                st.dataframe(both, hide_index=True, width="content",
                             column_config={"Change": st.column_config.NumberColumn(format="%+d")})

        st.markdown("**Side-by-side comparison**")
        st.html(messaging.comparison_html(wm, brand))
        with st.expander("How this was made"):
            st.write(wm["method"])
            folder = "data/raw/websites/sunscreen/" if scope == "sunscreen" else "data/raw/websites/"
            st.write(f"Raw page text is saved in `{folder}` so every quote can be checked.")

with tab_map:
    st.subheader("Positioning Map" + (": flagship sunscreens" if scope == "sunscreen" else ""))
    pm = positioning.load(scope)
    if pm is None:
        st.info(f"No scores file yet ({positioning.SCORES_FILES[scope].name}).")
    else:
        st.info(f"**{pm['note']}**")
        basis = ("the sunscreen product-page cards" if scope == "sunscreen"
                 else "the website-messaging and news evidence cards")
        st.caption(
            f"**AI-estimated** scores by {pm['analyst']} on {pm['analysed_on']}, based only on {basis}. "
            "Hover over a dot to see why it sits where it does."
        )
        st.altair_chart(
            charts.positioning_chart(positioning.points(pm), MAIN_BRAND, brand, mode), width="stretch"
        )
        other = positioning.load("sunscreen" if scope == "brand" else "brand")
        if other:
            a = positioning.points(pm)[["Brand", "X", "Y"]]
            b = positioning.points(other)[["Brand", "X", "Y"]]
            mine, theirs = ("Sunscreen", "Brand") if scope == "sunscreen" else ("Brand", "Sunscreen")
            comp = a.merge(b, on="Brand", suffixes=(f" ({mine})", f" ({theirs})"))
            st.markdown(f"**Brand vs sunscreen positions** (switch scope at the top to see the other map)")
            st.dataframe(comp, hide_index=True, width="content")
        st.markdown("**Scores and evidence**")
        st.html(positioning.evidence_table_html(pm, brand))
        with st.expander("How this was made"):
            st.write(pm["method"])
            if pm["axes"]["y"].get("rubric"):
                st.markdown(f"**Scoring rule, Ingredient-led ↔ Benefit-led:** {pm['axes']['y']['rubric']}")
            if pm["axes"]["y"].get("sunscreen_coding"):
                st.markdown(f"**How sunscreen pages were coded:** {pm['axes']['y']['sunscreen_coding']}")

with tab_saydo:
    st.subheader("Say-Do Gap: what brands claim vs what customers say"
                 + (" (flagship sunscreens)" if scope == "sunscreen" else ""))
    sd = say_do.load(scope)
    if sd is None:
        st.info("No analysis yet. Run `python -m src.say_do` (see README).")
    else:
        counts = say_do.counts_df(sd)
        n_all = int(counts["Total"].sum())
        per_src = {s: int(counts[s].sum()) for s in ("Marketplace", "Reddit", "X")}
        scope_line = (
            "**Every entry is about a sunscreen**, so brand-wide claims are being tested on one product category."
            if scope == "brand" else
            "Claims here come from each brand's flagship sunscreen page. " + sd.get("variant_note", "")
        )
        st.warning(
            f"**Read with care: a small, self-selected sample.** {n_all} review entries in total "
            f"({per_src['Marketplace']} marketplace, {per_src['Reddit']} Reddit, {per_src['X']} X). That's "
            f"{counts['Total'].min()}–{counts['Total'].max()} per brand, and "
            f"{counts[['Marketplace', 'Reddit']].min().min()}–{counts[['Marketplace', 'Reddit']].max().max()} "
            "per brand per source: enough to spot themes, not to measure them. People with strong experiences "
            "are more likely to post; marketplace reviews can be prompted or filtered by the seller; Reddit leans "
            "toward enthusiasts and complaint threads. The entries were collected by hand, not drawn at random. "
            + scope_line
        )
        st.caption(
            f"**Manual sample, AI-coded** by {sd['coded_by']} on {sd['built_on']}. Each quote is word-for-word "
            "from the review files; themes and verdicts are interpretation. Entry IDs (e.g. CET-R03 = Cetaphil, "
            "Reddit, entry 3) point back to the files."
        )

        st.markdown("**Entries found per brand and source**")
        st.dataframe(counts, hide_index=True, width="content")

        st.markdown("**Say-Do score: how many of each brand's top 5 website claims the reviews confirm**")
        scores = say_do.scores_df(sd)
        st.altair_chart(charts.say_do_chart(scores, MAIN_BRAND, brand, mode), width="stretch")
        st.dataframe(
            scores[["Brand", "Confirmed", "Contradicted", "Not mentioned", "Calculation", "Of claims reviews could test"]],
            hide_index=True, width="stretch",
        )
        other = say_do.load("brand" if scope == "sunscreen" else "sunscreen")
        if other:
            b = say_do.scores_df(other)[["Brand", "Score"]]
            comp = scores[["Brand", "Score"]].merge(b, on="Brand", suffixes=(f" ({scope_label})", " (other scope)"))
            comp.columns = ["Brand", f"{scope_label} claims", "Brand claims" if scope == "sunscreen" else "Sunscreen claims"]
            st.markdown("**Same reviews, other claims:** Say-Do score in both scopes")
            st.dataframe(comp, hide_index=True, width="content",
                         column_config={c: st.column_config.NumberColumn(format="percent") for c in comp.columns[1:]})
        st.caption(
            "A low score can mean customers talk about different things from what the brand claims; "
            "it doesn't by itself mean the claims are false. Check the Contradicted column for actual conflicts. "
            f"Rule: {sd['rule']}"
        )

        st.markdown(f"**Claims check: {brand}**")
        st.html(say_do.claims_html(sd, brand))
        for other_brand in [b for b in ALL_BRANDS if b != brand]:
            with st.expander(f"Claims check: {other_brand}"):
                st.html(say_do.claims_html(sd, other_brand))

        st.markdown(f"**What {brand} customers talk about: top 5 themes, each source kept separate**")
        st.html(say_do.themes_html(sd, brand))

        st.markdown(f"**Raised by {brand} customers, but not covered by any of its top 5 claims**")
        page = ("the brand-written copy of the sunscreen page" if scope == "sunscreen"
                else "the homepage and About page fetched for the Website Messaging tab")
        st.caption(
            f"Themes with 3 or more entries. The last column searches {page}. "
            "A word match is not always about the same thing (e.g. 'fragrance' in an ingredient list)."
        )
        st.html(say_do.unaddressed_html(sd, brand))

        with st.expander("How this was made"):
            st.write(sd["rule"])
            st.markdown("**How the review files were split into entries**")
            st.markdown("\n".join(f"- {n}" for n in sd["segment_notes"]))
            if sd.get("variant_note"):
                st.markdown(f"**Variants:** {sd['variant_note']}")
            st.write(
                "Coding is stored in `data/processed/review_coding.json`; results in `data/processed/say_do.json` "
                "(brand) and `data/processed/say_do_sunscreen.json` (sunscreen). If you add reviews, ask Claude to "
                "code them, then run `python -m src.say_do`."
            )
