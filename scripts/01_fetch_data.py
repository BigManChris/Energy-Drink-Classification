"""Re-download the Google Trends panels.

Trends has no supported public API. The series here were collected through
the same two endpoints the website itself uses:

    GET /trends/api/explore?req={...}              -> widget tokens
    GET /trends/api/widgetdata/multiline?req=...&token=...   -> the series

Both responses are prefixed with `)]}'` which has to be stripped before the
JSON parses. Three things matter for reproducing the panels:

1.  **One request per term.** Trends rescales every comparison group to 100 at
    the maximum of the group, so terms pulled together lose resolution against
    the largest one. Pulling each term alone gives every series the full 0-100
    range. The cost is that levels are not comparable across terms, which is
    fine for seasonality and rules out any statement about relative size.
2.  **Topics, not keywords, for brands.** `data/raw/trends_terms.csv` records
    the exact query string for each term. Celsius is `/g/1jcsn7cc3`, the drink,
    and not the temperature unit; Red Bull is `/m/0gl8r`, the drink, and not
    the racing team. `06_entity_check.py` measures how much that choice is
    worth.
3.  **It rate-limits hard.** Expect HTTP 429 on anything faster than roughly
    one request every two seconds, and expect to be blocked for a while after
    a burst. The panels are committed so that nothing here needs re-running.

Trends also returns a *sample* of searches, so a re-pull will not reproduce
the committed numbers exactly. Re-pulling replaces the panel rather than
extending it; treat the committed files as the frozen dataset for the results
in the report.

This script fetches with a polite delay and writes to a *_refresh.csv so it
cannot silently overwrite the committed panels.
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

BASE = "https://trends.google.com/trends/api"
UA = ("Mozilla/5.0 (compatible; beverage-calendar research script; "
      "contact your-email@example.com)")
PAUSE = 2.5


def _get(url: str) -> dict:
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=30) as r:
        text = r.read().decode("utf-8")
    return json.loads(text[text.index("{"):])


def fetch_term(query: str, start: str, end: str, geo: str = C.GEO) -> pd.Series:
    """Monthly interest for one term, pulled on its own."""
    time_range = f"{start}-01 {end}-31"
    req = {"comparisonItem": [{"keyword": query, "geo": geo, "time": time_range}],
           "category": 0, "property": ""}
    u1 = (f"{BASE}/explore?hl=en-US&tz=0&req="
          f"{urllib.parse.quote(json.dumps(req))}&tz=0")
    payload = _get(u1)
    widget = next(w for w in payload["widgets"] if w["id"] == "TIMESERIES")
    time.sleep(1.0)
    u2 = (f"{BASE}/widgetdata/multiline?hl=en-US&tz=0&req="
          f"{urllib.parse.quote(json.dumps(widget['request']))}"
          f"&token={urllib.parse.quote(widget['token'])}&tz=0")
    data = _get(u2)
    rows = data["default"]["timelineData"]
    idx = pd.PeriodIndex(
        [pd.Timestamp(int(r["time"]), unit="s") for r in rows], freq="M")
    return pd.Series([r["value"][0] for r in rows], index=idx, name=query)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--only", help="fetch a single term by its name in trends_terms.csv")
    args = ap.parse_args()

    meta = pd.read_csv(C.TERMS_META)
    if args.only:
        meta = meta[meta["term"] == args.only]
        if meta.empty:
            raise SystemExit(f"no such term: {args.only}")

    series = {}
    for _, row in meta.iterrows():
        try:
            s = fetch_term(row["query"], C.SAMPLE_START, C.SAMPLE_END)
            series[row["term"]] = s
            print(f"  {row['term']}: {len(s)} months")
        except urllib.error.HTTPError as e:
            print(f"  ! {row['term']}: HTTP {e.code}"
                  f"{' (rate limited; wait and retry)' if e.code == 429 else ''}")
        except Exception as e:  # noqa: BLE001
            print(f"  ! {row['term']}: {e}")
        time.sleep(PAUSE)

    if not series:
        raise SystemExit("nothing fetched")
    out = pd.DataFrame(series)
    out.index.name = "month"
    path = C.DATA_RAW / "google_trends_refresh.csv"
    out.to_csv(path)
    print(f"wrote {path} {out.shape}")


if __name__ == "__main__":
    main()
