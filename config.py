"""Shared settings: which brands we track and the core question we're answering."""

MAIN_BRAND = "Cetaphil"

COMPETITORS = [
    "The Derma Co",
    "Minimalist",
    "Dot & Key",
    "Foxtale",
]

ALL_BRANDS = [MAIN_BRAND] + COMPETITORS

# What we type into Google Trends for each brand (Google allows at most 5 terms
# per comparison). Change a term here, then refresh the data.
TREND_TERMS = {
    "Cetaphil": "Cetaphil",
    "The Derma Co": "The Derma Co",
    "Minimalist": "Minimalist skincare",
    "Dot & Key": "Dot & Key skincare",
    "Foxtale": "Foxtale",
}

# Official India websites (homepage). The About page is found from the homepage's links.
WEBSITES = {
    "Cetaphil": "https://www.cetaphil.in/",
    "The Derma Co": "https://thedermaco.com/",
    "Minimalist": "https://beminimalist.co/",
    "Dot & Key": "https://www.dotandkey.com/",
    "Foxtale": "https://foxtale.in/",
}

# What we search Google News (India edition) for. Kept specific to avoid
# unrelated matches (e.g. "minimalist" home decor). Change here, then refresh.
NEWS_TERMS = {
    "Cetaphil": "Cetaphil",
    "The Derma Co": "The Derma Co",
    "Minimalist": "Minimalist skincare",
    "Dot & Key": "Dot & Key skincare",
    "Foxtale": "Foxtale skincare",
}

# ---- Sunscreen scope ----------------------------------------------------
# The app can show each analysis at two scopes: the whole brand, or just its
# flagship face sunscreen (the category the review files cover).
SCOPES = ["Brand", "Sunscreen"]

# Flagship face sunscreen per brand, and its official India product page.
SUNSCREENS = {
    "Cetaphil": {
        "name": "Cetaphil Sun SPF 50+ (light gel)",
        "url": "https://www.cetaphil.in/sunscreens/cetaphil-spf-50%2B-sunscreen/3499320013192.html",
    },
    "The Derma Co": {
        "name": "1% Hyaluronic Sunscreen Aqua Gel SPF 50 PA++++",
        "url": "https://thedermaco.com/products/1-hyaluronic-sunscreen-aqua-gel-with-spf-50-pa-80g",
    },
    "Minimalist": {
        "name": "Multi-Vitamin SPF 50 Sunscreen PA++++",
        "url": "https://beminimalist.co/products/multi-vitamin-spf-50",
    },
    "Dot & Key": {
        "name": "Vitamin C + E Sunscreen SPF 50+ PA++++",
        "url": "https://www.dotandkey.com/products/dot-key-vitamin-c-e-spf-50-pa-face-sunscreen-for-glowing-skin-uv-protection-for-dull-skin",
    },
    "Foxtale": {
        "name": "Glow Sunscreen SPF 50 PA++++",
        "url": "https://foxtale.in/products/glow-sunscreen",
    },
}

# Google Trends terms for the sunscreen scope.
SUNSCREEN_TREND_TERMS = {
    "Cetaphil": "Cetaphil sunscreen",
    "The Derma Co": "Derma Co sunscreen",
    "Minimalist": "Minimalist sunscreen",
    "Dot & Key": "Dot and Key sunscreen",
    "Foxtale": "Foxtale sunscreen",
}

CORE_QUESTION = (
    "Where is Cetaphil's dermatologist-trust positioning defensible, "
    "and where are Indian D2C brands taking ground?"
)
