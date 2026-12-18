"""OPTIONAL: load REAL mandi prices from the Government of India open-data API.

Source: data.gov.in "Current Daily Price of Various Commodities from Various Markets (Mandi)".
1. Get a free API key at https://data.gov.in (sign up -> My Account -> API key).
2. export DATA_GOV_API_KEY=your_key
3. python ingest_agmarknet.py --state Maharashtra

NOTE: this API returns the *current* day's prices only, so run it once a day
(cron / scheduled job) and your own history builds up over time. For a full
history, download a CSV from data.gov.in or Agmarknet and load it the same way.

This script was written without live access to the API. Check the field names
against the API response on your first run.
"""
import argparse
import json
import os
import urllib.parse
import urllib.request
from collections import defaultdict
from datetime import datetime

from sqlalchemy import delete

from app.db import Base, SessionLocal, engine
from app.models import Crop, Price

RESOURCE = "9ef84268-d588-465a-a308-a864a43d0070"
COMMODITIES = {  # our slug -> name used by the API
    "wheat": "Wheat",
    "rice": "Rice",
    "soybean": "Soyabean",
    "cotton": "Cotton",
    "onion": "Onion",
}


def fetch(commodity: str, state: str, key: str) -> list[dict]:
    params = {
        "api-key": key,
        "format": "json",
        "limit": "1000",
        "filters[commodity]": commodity,
        "filters[state]": state,
    }
    url = f"https://api.data.gov.in/resource/{RESOURCE}?{urllib.parse.urlencode(params)}"
    with urllib.request.urlopen(url, timeout=30) as resp:
        return json.load(resp).get("records", [])


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--state", default="Maharashtra")
    args = ap.parse_args()
    key = os.environ["DATA_GOV_API_KEY"]

    Base.metadata.create_all(engine)
    with SessionLocal() as db:
        for slug, name in COMMODITIES.items():
            if db.get(Crop, slug) is None:
                continue  # crop must already exist (run the app once to seed crops)
            by_date = defaultdict(list)
            for rec in fetch(name, args.state, key):
                try:
                    d = datetime.strptime(rec["arrival_date"], "%d/%m/%Y").date()
                    by_date[d].append(float(rec["modal_price"]))
                except (KeyError, ValueError):
                    continue
            for d, vals in by_date.items():
                db.execute(delete(Price).where(Price.crop_slug == slug, Price.date == d))
                db.add(Price(crop_slug=slug, date=d, modal_price=sum(vals) / len(vals)))
            print(f"{slug}: {len(by_date)} day(s) loaded")
        db.commit()


if __name__ == "__main__":
    main()
