"""
Century 21 listing scraper (educational project).

Parses each property card on a search-results page into one record, so a listing that is missing a field
(e.g. no square footage) cannot shift the other columns, which is the risk when beds / baths / prices are
collected into separate parallel lists.

Be a good citizen: check the site's robots.txt and terms of use before scraping, keep the request rate low,
and do not republish scraped data.

Usage
    python src/century21_scraper.py --url "https://www.century21.com/real-estate/chicago-il/LCILCHICAGO/?beds=1&baths=1&minsqft=200"
    python src/century21_scraper.py --html saved_page.html --out data/listings.csv      # parse a saved page offline
"""
import argparse, json, re, time
import pandas as pd
import requests
from bs4 import BeautifulSoup

HEADERS = {"User-Agent": "Mozilla/5.0 (portfolio-learning-project; contact: see GitHub profile)"}


def fetch_page(url: str, delay: float = 1.0, timeout: int = 20) -> str:
    """Download one page politely (fixed delay, timeout, descriptive User-Agent)."""
    time.sleep(delay)
    r = requests.get(url, headers=HEADERS, timeout=timeout)
    r.raise_for_status()
    return r.text


def _int(text):
    """'$1,695,000' -> 1695000 ; '1,200 Sq. Ft.' -> 1200 ; anything without digits -> None"""
    m = re.search(r"\d[\d,]*", text or "")
    return int(m.group().replace(",", "")) if m else None


def _text(node):
    return node.get_text(" ", strip=True) if node else None


def parse_listings(html: str) -> pd.DataFrame:
    soup = BeautifulSoup(html, "html.parser")
    rows = []
    for card in soup.select("article.property-card"):
        link = card.select_one("button[data-save-item-item-value]")
        meta = json.loads(link["data-save-item-item-value"]) if link else {}
        rows.append({
            "listing_id": card.get("id"),
            "address": (_text(card.select_one("p.property-address")) or card.get("aria-label", "").replace("Listing for ", "")).strip() or None,
            "price": _int(_text(card.select_one("div.property-price"))),
            "bedrooms": _int(_text(card.select_one("div.property-spec.beds"))),
            "bathrooms": _int(_text(card.select_one("span.specs-number.full-baths"))),
            "square_feet": _int(_text(card.select_one("div.property-spec.square-footage"))),
            "zip_code": meta.get("zipcode"),
            "url_path": meta.get("url"),
        })
    df = pd.DataFrame(rows)
    for col in ["price", "bedrooms", "bathrooms", "square_feet"]:
        if col in df: df[col] = pd.to_numeric(df[col], errors="coerce").astype("Int64")
    if {"price", "square_feet"} <= set(df.columns):
        df["price_per_sqft"] = (df["price"] / df["square_feet"]).round(0)
    return df


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--url"); g.add_argument("--html", help="parse a saved HTML file instead of downloading")
    ap.add_argument("--out", default="data/listings.csv")
    a = ap.parse_args()
    html = open(a.html, encoding="utf-8").read() if a.html else fetch_page(a.url)
    df = parse_listings(html); df.to_csv(a.out, index=False)
    print(f"{len(df)} listings -> {a.out}"); print(df.describe(include="all").T[["count"]].T)
