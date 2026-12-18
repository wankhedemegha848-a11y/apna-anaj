from datetime import date

import numpy as np
import pandas as pd
import pytest

from app import forecast as fc
from app.sample_data import CROPS, generate_history

END = date(2026, 12, 19)


def make_series(slug: str) -> pd.Series:
    crop = next(c for c in CROPS if c["slug"] == slug)
    rows = generate_history(crop, END)
    return pd.Series([p for _, p in rows], index=pd.to_datetime([d for d, _ in rows]))


def test_sample_data_is_daily_deterministic_and_positive():
    a = make_series("wheat")
    b = make_series("wheat")
    assert len(a) == 3 * 365
    assert a.index[-1] == pd.Timestamp(END)
    assert (a == b).all()
    assert (a > 0).all()


@pytest.mark.parametrize("slug", [c["slug"] for c in CROPS])
def test_forecast_shape_and_interval_order(slug):
    s = make_series(slug)
    r = fc.forecast_prices(s, 30)
    assert len(r.dates) == len(r.predicted) == 30
    assert r.dates[0] == s.index[-1] + pd.Timedelta(days=1)
    assert np.all(r.lower < r.predicted) and np.all(r.predicted < r.upper)
    # range widens as we look further ahead
    assert (r.upper - r.lower)[-1] > (r.upper - r.lower)[0]


@pytest.mark.parametrize("slug", [c["slug"] for c in CROPS])
def test_backtest_error_is_reasonable(slug):
    mape = fc.backtest_mape(make_series(slug), 30)
    assert mape is not None
    # the volatile onion market is allowed a larger error
    assert mape < (25 if slug == "onion" else 12)


def test_forecast_rejects_bad_input():
    s = make_series("wheat")
    with pytest.raises(ValueError):
        fc.forecast_prices(s, 0)
    with pytest.raises(ValueError):
        fc.forecast_prices(s.iloc[:50], 10)
    with pytest.raises(ValueError):
        fc.forecast_prices(s * -1, 10)


def test_to_daily_fills_gaps():
    s = pd.Series([100.0, 110.0], index=pd.to_datetime(["2026-01-01", "2026-01-03"]))
    d = fc.to_daily(s)
    assert len(d) == 3 and d.iloc[1] == pytest.approx(105.0)


def test_advice_rules():
    idx = pd.date_range("2027-01-01", periods=30)
    rising = fc.ForecastResult(list(idx), np.linspace(105, 120, 30), np.zeros(30), np.zeros(30))
    falling = fc.ForecastResult(list(idx), np.linspace(99, 80, 30), np.zeros(30), np.zeros(30))
    flat = fc.ForecastResult(list(idx), np.full(30, 101.5), np.zeros(30), np.zeros(30))

    hold = fc.build_advice(100.0, rising)
    assert hold["action"] == "hold" and hold["days_to_wait"] == 30
    assert hold["best_price"] == pytest.approx(120.0)
    assert fc.build_advice(100.0, falling)["action"] == "sell_now"
    assert fc.build_advice(100.0, flat)["action"] == "neutral"


def test_seasonality_and_stats():
    s = make_series("onion")
    months = fc.seasonality_index(s)
    assert [m["month"] for m in months] == list(range(1, 13))
    assert max(m["index"] for m in months) > 105  # onion is strongly seasonal
    st = fc.price_stats(s)
    assert st["low_52w"] <= st["current_price"] <= st["high_52w"]
    assert st["latest_date"] == END.isoformat()


def test_confidence_label():
    assert fc.confidence_label(3) == "high"
    assert fc.confidence_label(7) == "medium"
    assert fc.confidence_label(15) == "low"
    assert fc.confidence_label(None) == "low"
