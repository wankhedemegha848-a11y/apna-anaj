"""Realistic SAMPLE price history generator (used until real mandi data is loaded).

The prices are illustrative, NOT real market prices. Each crop has a base price,
a yearly trend, a seasonal pattern and random day-to-day movement.
Prices are in Rupees per quintal (100 kg).
"""
from __future__ import annotations

import zlib
from datetime import date, timedelta

import numpy as np

CROPS = [
    {"slug": "wheat", "name_en": "Wheat", "name_hi": "गेहूं", "base": 2450, "trend": 0.05, "amp": 0.05, "peak_doy": 330, "vol": 0.006},
    {"slug": "rice", "name_en": "Rice", "name_hi": "चावल", "base": 3300, "trend": 0.04, "amp": 0.04, "peak_doy": 60, "vol": 0.005},
    {"slug": "soybean", "name_en": "Soybean", "name_hi": "सोयाबीन", "base": 4700, "trend": 0.03, "amp": 0.09, "peak_doy": 165, "vol": 0.008},
    {"slug": "cotton", "name_en": "Cotton", "name_hi": "कपास", "base": 7300, "trend": 0.02, "amp": 0.06, "peak_doy": 190, "vol": 0.007},
    {"slug": "onion", "name_en": "Onion", "name_hi": "प्याज़", "base": 1900, "trend": 0.0, "amp": 0.28, "peak_doy": 300, "vol": 0.02},
]

UNIT = "quintal"


def generate_history(crop: dict, end_date: date, years: int = 3) -> list[tuple[date, float]]:
    """Return a list of (date, price) with one row per day, ending on end_date."""
    days = years * 365
    rng = np.random.default_rng(zlib.crc32(crop["slug"].encode()))
    start = end_date - timedelta(days=days - 1)

    # day-to-day noise that drifts back to normal (AR(1))
    noise = np.zeros(days)
    for i in range(1, days):
        noise[i] = 0.96 * noise[i - 1] + rng.normal(0, crop["vol"])

    prices = []
    for i in range(days):
        d = start + timedelta(days=i)
        doy = d.timetuple().tm_yday
        years_from_start = i / 365.25
        trend = (1 + crop["trend"]) ** years_from_start
        w = 2 * np.pi * (doy - crop["peak_doy"]) / 365.25
        season = crop["amp"] * np.cos(w) + 0.3 * crop["amp"] * np.cos(2 * w)
        price = crop["base"] * trend * np.exp(season + noise[i])
        prices.append((d, round(float(price), 2)))
    return prices
