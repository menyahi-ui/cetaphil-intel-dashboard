"""Charts used by the dashboard."""

import altair as alt
import pandas as pd

from src.config import ALL_BRANDS

# Colour-blind-checked palette, used in a fixed order (one colour per brand,
# never reshuffled). Separate shades for light and dark mode.
SERIES = {
    "light": ["#257de0", "#f47230", "#00b894", "#f2a600", "#ee7fac"],
    "dark": ["#338ced", "#e76624", "#00a888", "#d28e05", "#e24d8b"],
}
INK = {"light": "#191919", "dark": "#efefef"}
SURFACE = {"light": "#ffffff", "dark": "#191919"}
CROSSHAIR = {"light": "#c2c2c2", "dark": "#474747"}


def brand_scale(mode: str) -> alt.Scale:
    """Each brand keeps the same colour in every chart."""
    return alt.Scale(domain=ALL_BRANDS, range=SERIES[mode][: len(ALL_BRANDS)])


def share_of_voice_chart(sov: pd.DataFrame, main_brand: str, selected: str, mode: str = "light"):
    """Horizontal bars: headline count per brand, labelled with count and share."""
    data = sov.copy()
    data["Label"] = data.apply(
        lambda r: f"{r['Headlines']}{'+' if r['Capped'] else ''}  ({r['Share']:.0%})", axis=1
    )
    emphasised = [main_brand] if selected == main_brand else [main_brand, selected]
    y = alt.Y("Brand:N", sort=ALL_BRANDS, title=None, axis=alt.Axis(labelFontWeight="normal"))
    x = alt.X("Headlines:Q", title="Headlines in the last 30 days", axis=alt.Axis(tickMinStep=1))
    base = alt.Chart(data).encode(y=y, x=x)
    bars = base.mark_bar(cornerRadiusEnd=4, height={"band": 0.7}).encode(
        color=alt.Color("Brand:N", scale=brand_scale(mode), legend=None),
        opacity=alt.condition(alt.FieldOneOfPredicate(field="Brand", oneOf=emphasised), alt.value(1), alt.value(0.5)),
        tooltip=[
            alt.Tooltip("Brand:N"),
            alt.Tooltip("Headlines:Q", title="Headlines (30 days)"),
            alt.Tooltip("Share:Q", title="Share of these headlines", format=".0%"),
        ],
    )
    labels = base.mark_text(align="left", dx=6, color=INK[mode]).encode(text="Label:N")
    return alt.layer(bars, labels).properties(height=230, padding={"right": 60})


MUTED = {"light": "#666666", "dark": "#9c9c9c"}


def say_do_chart(scores: pd.DataFrame, main_brand: str, selected: str, mode: str = "light"):
    """Horizontal bars: Say-Do score (confirmed / claims checked) per brand."""
    data = scores.copy()
    data["Label"] = data.apply(
        lambda r: f"{r['Score']:.0%}  ({r['Confirmed']} of {r['Checked']} confirmed · {r['Contradicted']} contradicted)",
        axis=1,
    )
    emphasised = [main_brand] if selected == main_brand else [main_brand, selected]
    y = alt.Y("Brand:N", sort=ALL_BRANDS, title=None)
    x = alt.X("Score:Q", scale=alt.Scale(domain=[0, 1]), title="Say-Do score (confirmed ÷ claims checked)",
              axis=alt.Axis(format="%", values=[0, 0.2, 0.4, 0.6, 0.8, 1.0]))
    base = alt.Chart(data).encode(y=y, x=x)
    tooltip = [
        alt.Tooltip("Brand:N"),
        alt.Tooltip("Score:Q", title="Say-Do score", format=".0%"),
        alt.Tooltip("Confirmed:Q"), alt.Tooltip("Contradicted:Q"), alt.Tooltip("Not mentioned:Q"),
        alt.Tooltip("Calculation:N"),
    ]
    bars = base.mark_bar(cornerRadiusEnd=4, height={"band": 0.7}).encode(
        color=alt.Color("Brand:N", scale=brand_scale(mode), legend=None),
        opacity=alt.condition(alt.FieldOneOfPredicate(field="Brand", oneOf=emphasised), alt.value(1), alt.value(0.5)),
        tooltip=tooltip,
    )
    labels = base.mark_text(align="left", dx=6, color=INK[mode]).encode(text="Label:N", tooltip=tooltip)
    return alt.layer(bars, labels).properties(height=230)


def positioning_chart(pts: pd.DataFrame, main_brand: str, selected: str, mode: str = "light"):
    """2x2 positioning scatter: X clinical(1)->lifestyle(10), Y ingredient(1)->benefit(10)."""
    data = pts.copy()
    data["is_main"] = data["Brand"] == main_brand
    emphasised = [main_brand] if selected == main_brand else [main_brand, selected]
    scale = alt.Scale(domain=[0.5, 10.5], nice=False)
    x = alt.X("X:Q", scale=scale, axis=alt.Axis(values=list(range(1, 11)), grid=False),
              title="← Clinical (1)          Lifestyle (10) →")
    y = alt.Y("Y:Q", scale=scale, axis=alt.Axis(values=list(range(1, 11)), grid=False),
              title="← Ingredient-led (1)          Benefit-led (10) →")

    # Quadrant dividers and corner names
    mid = pd.DataFrame({"v": [5.5]})
    vline = alt.Chart(mid).mark_rule(color=CROSSHAIR[mode], strokeDash=[4, 4]).encode(x=alt.X("v:Q", scale=scale))
    hline = alt.Chart(mid).mark_rule(color=CROSSHAIR[mode], strokeDash=[4, 4]).encode(y=alt.Y("v:Q", scale=scale))
    corners = pd.DataFrame([
        {"cx": 0.7, "cy": 10.3, "t": "Clinical + benefit-led", "a": "left"},
        {"cx": 10.3, "cy": 10.3, "t": "Lifestyle + benefit-led", "a": "right"},
        {"cx": 0.7, "cy": 0.7, "t": "Clinical + ingredient-led", "a": "left"},
        {"cx": 10.3, "cy": 0.7, "t": "Lifestyle + ingredient-led", "a": "right"},
    ])
    corner_text = []
    for align in ("left", "right"):
        corner_text.append(
            alt.Chart(corners[corners["a"] == align]).mark_text(align=align, color=MUTED[mode], fontStyle="italic", fontSize=11)
            .encode(x=alt.X("cx:Q", scale=scale), y=alt.Y("cy:Q", scale=scale), text="t:N")
        )

    tooltip = [
        alt.Tooltip("Brand:N"),
        alt.Tooltip("Clinical ↔ Lifestyle:N"),
        alt.Tooltip("Ingredient ↔ Benefit:N"),
    ]
    base = alt.Chart(data).encode(x=x, y=y)
    dots = base.mark_circle(stroke=SURFACE[mode], strokeWidth=2).encode(
        color=alt.Color("Brand:N", scale=brand_scale(mode), legend=None),
        size=alt.condition(alt.datum.is_main, alt.value(650), alt.value(260)),
        opacity=alt.condition(alt.FieldOneOfPredicate(field="Brand", oneOf=emphasised), alt.value(1), alt.value(0.6)),
        tooltip=tooltip,
    )
    labels = base.transform_filter(~alt.datum.is_main).mark_text(
        align="left", dx=14, dy=-2, fontSize=12, color=INK[mode]
    ).encode(text="Brand:N", tooltip=tooltip)
    main_label = base.transform_filter(alt.datum.is_main).mark_text(
        align="left", dx=20, dy=-2, fontSize=15, fontWeight="bold", color=INK[mode]
    ).encode(text="Brand:N", tooltip=tooltip)
    return alt.layer(vline, hline, *corner_text, dots, labels, main_label).properties(height=520)


def score_strip_chart(scores: pd.DataFrame, main_brand: str, selected: str, mode: str = "light"):
    """One row per brand, a dot at its clinical (1) to lifestyle (10) score."""
    emphasised = [main_brand] if selected == main_brand else [main_brand, selected]
    y = alt.Y("Brand:N", sort=ALL_BRANDS, title=None)
    x = alt.X(
        "Score:Q",
        scale=alt.Scale(domain=[1, 10]),
        axis=alt.Axis(values=list(range(1, 11)), grid=True),
        title="1 = clinical / medical   ←   →   10 = lifestyle / glow",
    )
    base = alt.Chart(scores).encode(y=y, x=x)
    dots = base.mark_circle(size=220, stroke=SURFACE[mode], strokeWidth=2).encode(
        color=alt.Color("Brand:N", scale=brand_scale(mode), legend=None),
        opacity=alt.condition(alt.FieldOneOfPredicate(field="Brand", oneOf=emphasised), alt.value(1), alt.value(0.55)),
        tooltip=[alt.Tooltip("Brand:N"), alt.Tooltip("Score:Q", title="Clinical ↔ lifestyle (1–10)")],
    )
    labels = base.mark_text(align="left", dx=12, color=INK[mode]).encode(text="Score:Q")
    return alt.layer(dots, labels).properties(height=200)


def trend_chart(df: pd.DataFrame, main_brand: str, selected: str, mode: str = "light"):
    """Line chart of weekly search interest, one line per brand.

    The main brand is drawn thickest and on top. The brand picked in the
    sidebar stays at full strength; the others fade slightly.
    """
    brands = list(df.columns)
    long = df.reset_index().melt(id_vars="week", var_name="Brand", value_name="Interest")
    emphasised = [main_brand] if selected == main_brand else [main_brand, selected]

    color = alt.Color("Brand:N", scale=brand_scale(mode), legend=alt.Legend(orient="top", title=None))
    x = alt.X("week:T", title=None, axis=alt.Axis(format="%b %Y", grid=False, tickCount=12))
    y = alt.Y("Interest:Q", title="Relative search interest (0–100)", scale=alt.Scale(domain=[0, 100]))
    base = alt.Chart(long).encode(x=x, y=y, color=color)

    others = base.transform_filter(alt.datum.Brand != main_brand).mark_line(strokeWidth=2).encode(
        opacity=alt.condition(alt.FieldOneOfPredicate(field="Brand", oneOf=emphasised), alt.value(1), alt.value(0.5))
    )
    main = base.transform_filter(alt.datum.Brand == main_brand).mark_line(strokeWidth=3.5)

    # Name label at the end of the main brand's line.
    label = (
        alt.Chart(long)
        .transform_filter(alt.datum.Brand == main_brand)
        .transform_window(rank="rank()", sort=[alt.SortField("week", order="descending")])
        .transform_filter(alt.datum.rank == 1)
        .mark_text(align="left", dx=8, fontWeight="bold", color=INK[mode])
        .encode(x="week:T", y="Interest:Q", text="Brand:N")
    )

    # Hover: a vertical guide line, dots on each line, and a tooltip listing all brands.
    nearest = alt.selection_point(nearest=True, on="pointerover", fields=["week"], empty=False, clear="pointerout")
    tooltip = [alt.Tooltip("week:T", title="Week of", format="%d %b %Y")] + [
        alt.Tooltip(field=b, type="quantitative", title=b) for b in brands
    ]
    guide = (
        alt.Chart(df.reset_index())
        .mark_rule(color=CROSSHAIR[mode], strokeWidth=1)
        .encode(x="week:T", opacity=alt.condition(nearest, alt.value(1), alt.value(0)), tooltip=tooltip)
        .add_params(nearest)
    )
    dots = (
        base.mark_circle(size=80, stroke=SURFACE[mode], strokeWidth=2)
        .encode(opacity=alt.condition(nearest, alt.value(1), alt.value(0)))
    )

    return (
        alt.layer(guide, others, main, dots, label)
        .properties(height=380, padding={"right": 70})
    )
