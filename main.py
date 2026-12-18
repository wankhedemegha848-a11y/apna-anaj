"""Apna Anaj API (Tier 2): serves prices, forecasts and sell/hold advice."""
import logging
import time
from contextlib import asynccontextmanager

import pandas as pd
from fastapi import Depends, FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import select, text
from sqlalchemy.orm import Session

from . import forecast as fc
from .db import Base, SessionLocal, engine, get_db
from .models import Crop, Price
from .seed import seed_if_empty

log = logging.getLogger("apna-anaj")


@asynccontextmanager
async def lifespan(app: FastAPI):
    # wait for the database (it may still be starting), then create tables + seed
    for attempt in range(1, 16):
        try:
            Base.metadata.create_all(engine)
            with SessionLocal() as s:
                if seed_if_empty(s):
                    log.info("Seeded database with sample data")
            break
        except Exception as exc:  # noqa: BLE001
            log.warning("Database not ready (attempt %s/15): %s", attempt, exc)
            time.sleep(2)
    else:
        raise RuntimeError("Could not connect to the database")
    yield


app = FastAPI(
    title="Apna Anaj API",
    description="Agricultural commodity price trends and forecasts for farmers.",
    version="1.0.0",
    lifespan=lifespan,
)
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["GET"], allow_headers=["*"])


# ---------------------------------------------------------------- helpers ---
def _get_crop(db: Session, slug: str) -> Crop:
    crop = db.get(Crop, slug)
    if crop is None:
        raise HTTPException(status_code=404, detail=f"Unknown crop '{slug}'")
    return crop


def _load_series(db: Session, slug: str) -> pd.Series:
    rows = db.execute(
        select(Price.date, Price.modal_price).where(Price.crop_slug == slug).order_by(Price.date)
    ).all()
    if not rows:
        raise HTTPException(status_code=404, detail=f"No price data for '{slug}'")
    return pd.Series([r[1] for r in rows], index=pd.to_datetime([r[0] for r in rows]), dtype=float)


# -------------------------------------------------------------- endpoints ---
@app.get("/api/health")
def health(db: Session = Depends(get_db)):
    """Used by Docker / load balancers to check the app AND the database are up."""
    db.execute(text("SELECT 1"))
    return {"status": "ok"}


@app.get("/api/crops")
def list_crops(db: Session = Depends(get_db)):
    out = []
    for crop in db.scalars(select(Crop).order_by(Crop.name_en)):
        stats = fc.price_stats(_load_series(db, crop.slug))
        out.append(
            {
                "slug": crop.slug,
                "name_en": crop.name_en,
                "name_hi": crop.name_hi,
                "unit": crop.unit,
                "current_price": stats["current_price"],
                "change_30d_pct": stats["change_30d_pct"],
            }
        )
    return out


@app.get("/api/prices/{slug}")
def prices(slug: str, days: int = Query(180, ge=7, le=1100), db: Session = Depends(get_db)):
    crop = _get_crop(db, slug)
    s = fc.to_daily(_load_series(db, slug)).iloc[-days:]
    return {
        "crop": crop.slug,
        "unit": crop.unit,
        "dates": [d.date().isoformat() for d in s.index],
        "prices": [round(float(v), 2) for v in s.values],
        "stats": fc.price_stats(_load_series(db, slug)),
    }


@app.get("/api/forecast/{slug}")
def forecast(slug: str, horizon: int = Query(30, ge=7, le=90), db: Session = Depends(get_db)):
    crop = _get_crop(db, slug)
    series = _load_series(db, slug)
    try:
        result = fc.forecast_prices(series, horizon)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    stats = fc.price_stats(series)
    mape = fc.backtest_mape(series, min(horizon, 30))
    return {
        "crop": crop.slug,
        "unit": crop.unit,
        "horizon_days": horizon,
        "dates": [d.date().isoformat() for d in result.dates],
        "predicted": [round(float(v), 2) for v in result.predicted],
        "lower": [round(float(v), 2) for v in result.lower],
        "upper": [round(float(v), 2) for v in result.upper],
        "advice": fc.build_advice(stats["current_price"], result),
        "backtest_mape_pct": mape,
        "confidence": fc.confidence_label(mape),
    }


@app.get("/api/seasonality/{slug}")
def seasonality(slug: str, db: Session = Depends(get_db)):
    _get_crop(db, slug)
    return {"crop": slug, "months": fc.seasonality_index(_load_series(db, slug))}
