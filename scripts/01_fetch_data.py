"""Download the raw inputs.

Source 1 (required): Wikimedia REST pageviews, monthly, per article.
    https://wikimedia.org/api/rest_v1/metrics/pageviews/per-article/...
    No key, no quota worth worrying about, 'user' agent filter so that
    self-identified bots are excluded.

Source 2 (optional, --fundamentals): SEC XBRL company concepts, used by
    08_fundamentals_optional.py to cross-check the attention result against
    reported quarterly revenue.  Needs a descriptive User-Agent per SEC policy.

The repository already contains the two raw pageview panels, so the rest of the
pipeline runs straight after cloning.  Use this script to extend the sample or
to change the article list in data/raw/articles.csv.
"""
from __future__ import annotations

import argparse
import json
import time
import urllib.error
import urllib.parse
import urllib.request

import _setup  # noqa: F401
import pandas as pd

from bev_seasonality import config as C

UA = "bev-seasonality research script (contact: your-email@example.com)"
WIKI_BASE = "https://wikimedia.org/api/rest_v1/metrics/pageviews/per-article"

SEC_TICKERS = {
    "CELH": "0001341766",   # Celsius Holdings
    "MNST": "0000865752",   # Monster Beverage
    "SBUX": "0000829224",   # Starbucks
    "KDP": "0001418135",    # Keurig Dr Pepper
    "KO": "0000021344",     # Coca-Cola
}
SEC_CONCEPTS = [
    "RevenueFromContractWithCustomerExcludingAssessedTax",
    "Revenues",
]


def _get(url: str, tries: int = 4, pause: float = 1.0) -> dict:
    for attempt in range(tries):
        req = urllib.request.Request(url, headers={"User-Agent": UA,
                                                   "Accept": "application/json"})
        try:
            with urllib.request.urlopen(req, timeout=30) as r:
                return json.loads(r.read().decode("utf-8"))
        except urllib.error.HTTPError as e:
            if e.code in (404,):
                raise
            time.sleep(pause * (attempt + 1))
        except Exception:
            time.sleep(pause * (attempt + 1))
    raise RuntimeError(f"failed after {tries} tries: {url}")


def fetch_pageviews(articles: list[str], start: str, end: str) -> pd.DataFrame:
    """Monthly pageviews for each article, as a wide frame indexed by YYYYMM."""
    s = start.replace("-", "") + "0100"
    e = end.replace("-", "") + "0100"
    out = {}
    for article in articles:
        title = urllib.parse.quote(article.replace(" ", "_"), safe="")
        url = (f"{WIKI_BASE}/{C.WIKI_PROJECT}/{C.WIKI_ACCESS}/{C.WIKI_AGENT}/"
               f"{title}/monthly/{s}/{e}")
        try:
            payload = _get(url)
        except urllib.error.HTTPError:
            print(f"  ! no data for {article}")
            continue
        series = {it["timestamp"][:6]: it["views"] for it in payload.get("items", [])}
        out[article] = series
        print(f"  {article}: {len(series)} months")
        time.sleep(0.15)
    wide = pd.DataFrame(out)
    wide.index.name = "month"
    return wide.sort_index()


def fetch_sec_revenue() -> pd.DataFrame:
    rows = []
    for ticker, cik in SEC_TICKERS.items():
        for concept in SEC_CONCEPTS:
            url = (f"https://data.sec.gov/api/xbrl/companyconcept/"
                   f"CIK{cik}/us-gaap/{concept}.json")
            try:
                payload = _get(url)
            except Exception:
                continue
            for unit in payload.get("units", {}).get("USD", []):
                if unit.get("form") not in ("10-Q", "10-K"):
                    continue
                start, end = unit.get("start"), unit.get("end")
                if not start or not end:
                    continue
                days = (pd.Timestamp(end) - pd.Timestamp(start)).days
                if not (80 <= days <= 100):       # quarterly periods only
                    continue
                rows.append({"ticker": ticker, "concept": concept,
                             "start": start, "end": end,
                             "revenue_usd": unit["val"],
                             "fy": unit.get("fy"), "fp": unit.get("fp")})
            time.sleep(0.2)
    df = pd.DataFrame(rows).drop_duplicates(subset=["ticker", "start", "end"])
    return df.sort_values(["ticker", "end"])


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--force", action="store_true",
                    help="overwrite the committed raw pageview panels")
    ap.add_argument("--fundamentals", action="store_true",
                    help="also download quarterly revenue from SEC XBRL")
    args = ap.parse_args()

    meta = pd.read_csv(C.ARTICLES_META)
    articles = meta["article"].tolist()

    target = C.DATA_RAW / "wiki_pageviews_monthly_refresh.csv"
    if args.force:
        target = C.RAW_PANELS[0]
        print(f"--force: overwriting {target.name}")
    print(f"Fetching {len(articles)} articles "
          f"({C.SAMPLE_START} to {C.SAMPLE_END}) ...")
    wide = fetch_pageviews(articles, C.SAMPLE_START, C.SAMPLE_END)
    wide.to_csv(target)
    print(f"wrote {target} {wide.shape}")

    if args.fundamentals:
        print("Fetching SEC quarterly revenue ...")
        rev = fetch_sec_revenue()
        path = C.DATA_RAW / "sec_quarterly_revenue.csv"
        rev.to_csv(path, index=False)
        print(f"wrote {path} {rev.shape}")


if __name__ == "__main__":
    main()
