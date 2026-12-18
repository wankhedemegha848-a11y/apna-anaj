import pytest
from fastapi.testclient import TestClient

from app.main import app


@pytest.fixture(scope="module")
def client():
    # the `with` block runs start-up code: create tables + seed sample data
    with TestClient(app) as c:
        yield c


def test_health(client):
    r = client.get("/api/health")
    assert r.status_code == 200 and r.json() == {"status": "ok"}


def test_crops_list(client):
    r = client.get("/api/crops")
    assert r.status_code == 200
    crops = r.json()
    assert {c["slug"] for c in crops} == {"wheat", "rice", "soybean", "cotton", "onion"}
    assert all(c["current_price"] > 0 for c in crops)
    assert all(c["name_hi"] for c in crops)


def test_prices(client):
    r = client.get("/api/prices/wheat?days=90")
    assert r.status_code == 200
    body = r.json()
    assert len(body["dates"]) == len(body["prices"]) == 90
    assert body["stats"]["high_52w"] >= body["stats"]["low_52w"]


def test_forecast(client):
    r = client.get("/api/forecast/rice?horizon=45")
    assert r.status_code == 200
    body = r.json()
    assert len(body["predicted"]) == 45
    assert all(lo < p < hi for lo, p, hi in zip(body["lower"], body["predicted"], body["upper"]))
    assert body["advice"]["action"] in {"hold", "sell_now", "neutral"}
    assert body["confidence"] in {"high", "medium", "low"}


def test_seasonality(client):
    r = client.get("/api/seasonality/soybean")
    assert r.status_code == 200 and len(r.json()["months"]) == 12


def test_unknown_crop_and_bad_params(client):
    assert client.get("/api/forecast/banana").status_code == 404
    assert client.get("/api/forecast/wheat?horizon=1000").status_code == 422
