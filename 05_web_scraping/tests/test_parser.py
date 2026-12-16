"""Parser tests on a tiny synthetic page (no third-party content): one complete card, one without square footage,
one without a price. Missing fields must become <NA> and must NOT shift other listings' values."""
import sys, pathlib
ROOT = pathlib.Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT / "src"))
import century21_scraper as cs

def card(i, price, beds, baths, sqft, addr):
    return f'''<article class="property-card" id="C{i}" aria-label="Listing for {addr}">
      <button data-save-item-item-value='{{"zipcode":"6060{i}","url":"/property/x-{i}"}}'></button>
      {f'<div class="font-family-taglines property-price"> ${price:,} </div>' if price else ''}
      <div class="property-spec beds">{beds} Beds</div>
      <span class="specs-number full-baths">{baths}</span>
      {f'<div class="property-spec square-footage">{sqft:,} Sq. Ft.</div>' if sqft else ''}
      <p class="property-address">{addr}</p></article>'''

HTML = "<html><body><div class='main-listings'>" + card(1, 1695000, 3, 3, 3300, "1 A St") + card(2, 370000, 2, 1, None, "2 B St") + card(3, None, 4, 2, 1200, "3 C St") + "</div></body></html>"

def test_all_cards_parsed():
    assert len(cs.parse_listings(HTML)) == 3

def test_missing_fields_do_not_shift_columns():
    df = cs.parse_listings(HTML)
    assert df.loc[0, ["price", "bedrooms", "square_feet"]].tolist() == [1695000, 3, 3300]
    assert df.loc[1, "bedrooms"] == 2 and df.loc[1, "bathrooms"] == 1 and df["square_feet"].isna()[1]
    assert df.loc[2, "bedrooms"] == 4 and df["price"].isna()[2] and df.loc[2, "square_feet"] == 1200

def test_price_per_sqft_and_numeric_types():
    df = cs.parse_listings(HTML)
    assert df.loc[0, "price_per_sqft"] == round(1695000 / 3300) and str(df["price"].dtype) == "Int64"

def test_int_helper():
    assert cs._int("$1,695,000") == 1695000 and cs._int("1,200 Sq. Ft.") == 1200 and cs._int("n/a") is None
