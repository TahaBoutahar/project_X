import pandas as pd
from fastapi.testclient import TestClient
from api import app
from train import features

client = TestClient(app)


def test_api(monkeypatch):
    monkeypatch.setenv("API_KEY", "test")
    headers = {"X-API-Key": "test"}
    assert client.get("/health").status_code == 200
    hour = client.get("/hours", headers=headers).json()["hours"][-1]
    payload = {"timestamp": hour}
    assert client.post("/predict", json=payload).status_code == 401
    result = client.post("/predict", json=payload, headers=headers).json()
    assert result["unit"] == "kWh" and result["forecast"] >= 0
    assert all(pd.Timestamp(t) < pd.Timestamp(hour) for t in result["history"])
    for value in ["incorrect", "2000-01-01T00:00", hour+"Z"]:
        assert client.post("/predict", json={"timestamp": value}, headers=headers).status_code == 422


def test_no_future_leakage():
    series = pd.Series(range(200), index=pd.date_range("2020", periods=200, freq="h"))
    expected = features(series).iloc[180]
    series.iloc[180:] = 999
    pd.testing.assert_series_equal(expected, features(series).iloc[180])


def test_building_forecast_matches_replay():
    from api import sites
    stamp = sites["building"][3].index[-2]
    readings = sites["building"][2]
    payload = {"timestamp": stamp.isoformat()}
    for lag in (1, 2, 24, 168):
        payload[f"kwh_{lag}h"] = readings.loc[stamp - pd.Timedelta(hours=lag)]
    new = client.post("/building/next-hour", json=payload).json()
    replay = client.post("/predict?site=building", json={"timestamp": stamp.isoformat()}).json()
    assert new["forecast"] == replay["forecast"]
    payload["kwh_1h"] = -1
    assert client.post("/building/next-hour", json=payload).status_code == 422
