import pytest

from home_search_api.ingest.normalize import norm_address, norm_city, property_key

# Duplicate pairs from sample_listings.json (copied as fixtures: tests never read data files
# for logic assertions).
SAMPLE_DUPLICATE_PAIRS = [
    ("A1/B7", ("123 Main St, Apt 4B", "Springfield"), ("123 Main Street, Unit 4B", "Springfield")),
    ("A2/B8", ("456 Oak Ave", "Springfield"), ("456 Oak Avenue", "Springfield")),
    ("A3/B9", ("789 Pine Rd", "Fairfax"), ("789 Pine Rd", "Fairfax")),
    ("A5/B11", ("55 Elm Ct", "Vienna"), ("55 Elm Court", "Vienna")),
]

SAMPLE_DISTINCT = [
    ("123 Main St, Apt 4B", "Springfield"),
    ("456 Oak Ave", "Springfield"),
    ("789 Pine Rd", "Fairfax"),
    ("22 Birch Ln", "Reston"),
    ("100 Maple Dr", "Reston"),
    ("55 Elm Ct", "Vienna"),
    ("300 Cedar Blvd", "Manassas"),
    ("42 Willow Way", "Chantilly"),
]


@pytest.mark.parametrize(("pair", "left", "right"), SAMPLE_DUPLICATE_PAIRS)
def test_sample_duplicate_pairs_share_a_key(
    pair: str, left: tuple[str, str], right: tuple[str, str]
) -> None:
    assert property_key(*left) == property_key(*right), pair


def test_sample_non_duplicates_have_distinct_keys() -> None:
    keys = {property_key(address, city) for address, city in SAMPLE_DISTINCT}
    assert len(keys) == len(SAMPLE_DISTINCT)


def test_key_shape() -> None:
    assert property_key("123 Main Street, Unit 4B", "Springfield") == (
        "123 main st unit 4b|springfield"
    )


def test_different_units_do_not_match() -> None:
    assert property_key("123 Main St, Apt 4B", "Springfield") != property_key(
        "123 Main St, Apt 5C", "Springfield"
    )


def test_same_address_in_different_cities_does_not_match() -> None:
    assert property_key("10 Park Ln", "Vienna") != property_key("10 Park Ln", "Reston")


@pytest.mark.parametrize(
    "variant",
    [
        "123 MAIN ST, APT 4B",
        "123 main st apt 4b",
        "123  Main   St ,  Apt  4B",
        "123 Main St. Apt. 4B",
        "123 Main St #4B",
        "123 Main St, # 4B",
        "123 Main St, Suite 4B",
        "123 Main St, Ste 4B",
        "123 Main St, Apartment 4B",
        " 123 Main Street,Unit 4B ",
    ],
)
def test_case_punctuation_whitespace_and_unit_variants_match(variant: str) -> None:
    expected = property_key("123 Main St, Apt 4B", "Springfield")
    assert property_key(variant, "Springfield") == expected


@pytest.mark.parametrize(
    ("long_form", "short_form"),
    [
        ("Street", "St"),
        ("Avenue", "Ave"),
        ("Road", "Rd"),
        ("Lane", "Ln"),
        ("Drive", "Dr"),
        ("Court", "Ct"),
        ("Boulevard", "Blvd"),
        ("Place", "Pl"),
        ("Terrace", "Ter"),
        ("Circle", "Cir"),
        ("Parkway", "Pkwy"),
        ("Highway", "Hwy"),
    ],
)
def test_street_suffix_spellings_match(long_form: str, short_form: str) -> None:
    assert norm_address(f"9 Example {long_form}") == norm_address(f"9 Example {short_form}")


def test_city_ignores_case_and_surrounding_whitespace() -> None:
    assert norm_city("  SPRINGFIELD ") == norm_city("Springfield") == "springfield"
    assert norm_city("Falls  Church") == "falls church"


def test_hyphenated_house_numbers_are_kept() -> None:
    assert norm_address("12-14 Main St") == "12-14 main st"
    assert norm_address("12-14 Main St") != norm_address("1214 Main St")
