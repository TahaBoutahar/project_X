import json
import os
import secrets
from typing import Literal
from datetime import datetime
from pathlib import Path

import joblib
import pandas as pd
from fastapi import Depends, FastAPI, Header, HTTPException
from pydantic import BaseModel
from train import features

app = FastAPI(title="EnergyForecast", description="Prévisions horaires de bâtiments et demande électrique nationale.")
def load_site(directory, filename):
    model = joblib.load(directory / "model.joblib")
    report = json.loads((directory / "report.json").read_text())
    history = pd.read_csv(filename, index_col="timestamp", parse_dates=True).kwh.asfreq("h")
    next_hour = history.dropna().index[-1] + pd.Timedelta(hours=1)
    extended = history.reindex(history.index.union([next_hour]))
    inputs = features(extended).loc[report["test_debut"]:next_hour].dropna()
    return model, report, history, inputs


sites = {"uci": load_site(Path("artifacts"), "data/hourly.csv"),
         "building": load_site(Path("artifacts/building"), "data/building.csv")}
Site = Literal["uci", "building"]


class Request(BaseModel):
    timestamp: datetime


def authorize(x_api_key: str = Header(default="")):
    expected = os.getenv("API_KEY")
    if expected and not secrets.compare_digest(expected.encode(), x_api_key.encode()):
        raise HTTPException(401, "Clé API invalide")


@app.get("/health")
def health():
    return {"status": "ok"}


@app.get("/hours", dependencies=[Depends(authorize)])
def hours(site: Site = "uci"):
    _, report, _, inputs = sites[site]
    return {"evaluation": report, "hours": inputs.index.strftime("%Y-%m-%d %H:%M").tolist()}


@app.post("/predict", dependencies=[Depends(authorize)])
def predict(request: Request, site: Site = "uci"):
    model, _, history, inputs = sites[site]
    stamp = pd.Timestamp(request.timestamp)
    if stamp.tz is not None or stamp not in inputs.index:
        raise HTTPException(422, "Choisissez une heure disponible dans /hours, en heure locale du fichier.")
    past = history.loc[stamp-pd.Timedelta(hours=24):stamp-pd.Timedelta(hours=1)].dropna()
    actual = history.get(stamp)
    return {"timestamp": stamp.isoformat(), "horizon_hours": 1, "unit": "kWh",
            "forecast": float(model.predict(inputs.loc[[stamp]])[0]), "baseline": float(inputs.at[stamp,"retard_24h"]),
            "actual": float(actual) if pd.notna(actual) else None,
            "history": {t.isoformat(): float(v) for t,v in past.items()}}


@app.post("/calendar", dependencies=[Depends(authorize)])
def calendar(request: Request):
    stamp = request.timestamp
    if stamp.tzinfo or stamp.minute or stamp.second or stamp.microsecond or stamp.year < 2010:
        raise HTTPException(422, "Choisissez une heure entière en heure locale à partir de 2010.")
    history = sites["uci"][2]
    dates = history.index
    sample = history[(dates.year < stamp.year) & (dates.month == stamp.month)
                     & (dates.dayofweek == stamp.weekday()) & (dates.hour == stamp.hour)].dropna()
    if sample.empty:
        raise HTTPException(422, "Historique comparable insuffisant.")
    return {"timestamp": stamp.isoformat(), "unit": "kWh", "estimate": float(sample.median()),
            "count": len(sample), "first": sample.index.min().isoformat(), "last": sample.index.max().isoformat()}


from datetime import date
from typing import Literal
from morocco import demand


@app.get("/morocco/demand", dependencies=[Depends(authorize)])
def moroccan_demand(target: date, frequency: Literal["annual", "monthly"] = "monthly"):
    return demand(target, frequency)


@app.get("/morocco/months/{year}", dependencies=[Depends(authorize)])
def monthly_outlook(year: int):
    if not 2017 <= year <= 2100:
        raise HTTPException(422, "Choisissez une année entre 2017 et 2100.")
    months = []
    for month in range(1, 13):
        result = demand(date(year, month, 1), "monthly")
        months.append({"period": result["period"], "forecast": result["forecast"]})
    return {"year": year, "unit": "TWh", "months": months}



from pydantic import Field


class BuildingReadings(Request):
    kwh_1h: float = Field(ge=0, allow_inf_nan=False)
    kwh_2h: float = Field(ge=0, allow_inf_nan=False)
    kwh_24h: float = Field(ge=0, allow_inf_nan=False)
    kwh_168h: float = Field(ge=0, allow_inf_nan=False)


@app.post("/building/next-hour", dependencies=[Depends(authorize)])
def next_building_hour(request: BuildingReadings):
    stamp = pd.Timestamp(request.timestamp)
    if stamp.tz is not None or stamp != stamp.floor("h"):
        raise HTTPException(422, "Une heure locale entière est requise.")
    frame = pd.DataFrame([{"heure": stamp.hour, "jour": stamp.dayofweek, "mois": stamp.month,
                           **{f"retard_{lag}h": getattr(request, f"kwh_{lag}h") for lag in (1, 2, 24, 168)}}])
    return {"timestamp": stamp.isoformat(), "forecast": float(sites["building"][0].predict(frame)[0]),
            "unit": "kWh", "horizon_hours": 1}
