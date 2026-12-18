"""Price forecasting engine for Apna Anaj.

Pure numpy / pandas: no database or web code in here, so it is easy to test.

Model (explained simply):
  1. Take the log of daily prices.
  2. Fit   log(price) = base + trend * years + yearly seasonal waves
     using weighted least squares (recent data counts more).
  3. Model what is left over (the "residual") as an AR(1) process, so a recent
     price shock fades out gradually instead of vanishing instantly.
  4. Forecast = trend + season + fading shock. The 80% range widens as we look
     further ahead.
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd

Z80 = 1.2816  # z-score for an 80% prediction interval
PERIOD = 365.25  # days in a year
N_HARMONICS = 3  # number of seasonal waves
HALF_LIFE_DAYS = 730  # weight of data halves every ~2 years of age
HOLD_THRESHOLD_PCT = 3.0  # expected gain needed before we advise "hold"


@dataclass
class ForecastResult:
    dates: list[pd.Timestamp]
    predicted: np.ndarray
    lower: np.ndarray
    upper: np.ndarray


# ---------------------------------------------------------------- helpers ---
def to_daily(series: pd.Series) -> pd.Series:
    """Make a series with one value per day (fills gaps such as mandi holidays)."""
    s = series.sort_index()
    s = s[~s.index.duplicated(keep="last")]
    full = pd.date_range(s.index.min(), s.index.max(), freq="D")
    return s.reindex(full).interpolate(limit_direction="both")


def _day_numbers(index: pd.DatetimeIndex) -> np.ndarray:
    return (index.values.astype("datetime64[D]").astype("int64")).astype(float)


def _design_matrix(days: np.ndarray, t0: float) -> np.ndarray:
    cols = [np.ones_like(days), (days - t0) / PERIOD]
    for k in range(1, N_HARMONICS + 1):
        w = 2 * np.pi * k * days / PERIOD
        cols.append(np.sin(w))
        cols.append(np.cos(w))
    return np.column_stack(cols)


# ------------------------------------------------------------------ model ---
def forecast_prices(series: pd.Series, horizon: int = 30) -> ForecastResult:
    """Forecast `horizon` days beyond the last date in `series` (prices in Rs)."""
    if horizon < 1:
        raise ValueError("horizon must be at least 1 day")
    s = to_daily(series)
    if len(s) < 120:
        raise ValueError("need at least 120 days of price history")
    if (s <= 0).any():
        raise ValueError("prices must be positive")

    y = np.log(s.values.astype(float))
    days = _day_numbers(s.index)
    t0 = days[-1]
    X = _design_matrix(days, t0)

    age = days[-1] - days
    w = 0.5 ** (age / HALF_LIFE_DAYS)
    sw = np.sqrt(w)
    beta, *_ = np.linalg.lstsq(X * sw[:, None], y * sw, rcond=None)

    resid = y - X @ beta
    r0, r1 = resid[:-1], resid[1:]
    denom = float(np.dot(r0, r0))
    phi = float(np.dot(r0, r1) / denom) if denom > 0 else 0.0
    phi = min(max(phi, 0.0), 0.995)
    sigma = float(np.std(r1 - phi * r0))
    sigma = max(sigma, 1e-4)

    last_date = s.index[-1]
    future_idx = pd.date_range(last_date + pd.Timedelta(days=1), periods=horizon, freq="D")
    Xf = _design_matrix(_day_numbers(future_idx), t0)
    h = np.arange(1, horizon + 1, dtype=float)

    mean_log = Xf @ beta + (phi**h) * resid[-1]
    if phi < 0.9999:
        var_h = sigma**2 * (1 - phi ** (2 * h)) / (1 - phi**2)
    else:
        var_h = sigma**2 * h
    sd = np.sqrt(var_h)

    return ForecastResult(
        dates=list(future_idx),
        predicted=np.exp(mean_log),
        lower=np.exp(mean_log - Z80 * sd),
        upper=np.exp(mean_log + Z80 * sd),
    )


def backtest_mape(series: pd.Series, horizon: int = 30) -> float | None:
    """Honest accuracy check: hide the last `horizon` days, forecast them, compare.

    Returns mean absolute percentage error (lower is better), or None if there
    is not enough data.
    """
    s = to_daily(series)
    if len(s) < 120 + horizon:
        return None
    train, test = s.iloc[:-horizon], s.iloc[-horizon:]
    result = forecast_prices(train, horizon)
    actual = test.values.astype(float)
    mape = float(np.mean(np.abs(actual - result.predicted) / actual) * 100)
    return round(mape, 2)


def confidence_label(mape: float | None) -> str:
    if mape is None:
        return "low"
    if mape < 5:
        return "high"
    if mape < 10:
        return "medium"
    return "low"


# ----------------------------------------------------------------- advice ---
def build_advice(current_price: float, result: ForecastResult) -> dict:
    """Turn a forecast into a simple sell / hold recommendation."""
    pred = result.predicted
    best_idx = int(np.argmax(pred))
    best_price = float(pred[best_idx])
    gain_pct = (best_price - current_price) / current_price * 100
    end_change_pct = (float(pred[-1]) - current_price) / current_price * 100

    if gain_pct >= HOLD_THRESHOLD_PCT:
        action = "hold"
    elif best_price < current_price * 1.01:
        action = "sell_now"
    else:
        action = "neutral"

    return {
        "action": action,
        "current_price": round(current_price, 2),
        "best_price": round(best_price, 2),
        "best_date": result.dates[best_idx].date().isoformat(),
        "days_to_wait": best_idx + 1,
        "expected_gain_pct": round(gain_pct, 2),
        "end_of_period_change_pct": round(end_change_pct, 2),
    }


# ----------------------------------------------------------- insights -------
def seasonality_index(series: pd.Series) -> list[dict]:
    """Average price in each calendar month relative to the yearly average (100 = average)."""
    s = to_daily(series)
    monthly = s.groupby(s.index.month).mean()
    overall = float(s.mean())
    return [
        {"month": int(m), "index": round(float(v) / overall * 100, 1)}
        for m, v in monthly.items()
    ]


def price_stats(series: pd.Series) -> dict:
    s = to_daily(series)
    last = float(s.iloc[-1])
    current = float(s.iloc[-7:].mean())
    prev = float(s.iloc[-37:-30].mean()) if len(s) > 40 else current
    year = s.iloc[-365:]
    return {
        "latest_date": s.index[-1].date().isoformat(),
        "latest_price": round(last, 2),
        "current_price": round(current, 2),
        "change_30d_pct": round((current - prev) / prev * 100, 2),
        "high_52w": round(float(year.max()), 2),
        "low_52w": round(float(year.min()), 2),
        "avg_52w": round(float(year.mean()), 2),
    }
