"""Property-key normalization (design D-3). Pure and table-driven.

Two feed records describe the same property when their keys are equal:
``property_key = norm(address) + "|" + norm_city(city)``.
Zip code and coordinates are deliberately excluded (feeds disagree on zip, and units in one
building share coordinates).
"""

import re

UNIT_DESIGNATORS = frozenset({"apt", "apartment", "unit", "suite", "ste", "#"})

STREET_SUFFIXES = {
    "street": "st",
    "avenue": "ave",
    "road": "rd",
    "lane": "ln",
    "drive": "dr",
    "court": "ct",
    "boulevard": "blvd",
    "place": "pl",
    "terrace": "ter",
    "circle": "cir",
    "parkway": "pkwy",
    "highway": "hwy",
}

# Anything other than letters, digits, '#', '-' and whitespace counts as punctuation.
_PUNCTUATION = re.compile(r"[^\w\s#-]|_")


def norm_address(address: str) -> str:
    text = _PUNCTUATION.sub(" ", address.casefold()).replace("#", " # ")
    tokens = []
    for token in text.split():
        if token in UNIT_DESIGNATORS:
            tokens.append("unit")
        else:
            tokens.append(STREET_SUFFIXES.get(token, token))
    return " ".join(tokens)


def norm_city(city: str) -> str:
    return " ".join(city.casefold().split())


def property_key(address: str, city: str) -> str:
    return f"{norm_address(address)}|{norm_city(city)}"
