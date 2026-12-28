"""Fit on past observations and compare one-hour-ahead forecasts."""
import argparse
import json
from pathlib import Path
import joblib
import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestRegressor


def features(history):
    dates = history.index
    frame = pd.DataFrame({"heure": dates.hour, "jour": dates.dayofweek, "mois": dates.month}, index=dates)
    for lag in (1, 2, 24, 168):
        frame[f"retard_{lag}h"] = history.shift(lag)
    return frame


def scores(actual, predicted):
    error = actual - predicted
    return {"MAE": float(abs(error).mean()), "RMSE": float(np.sqrt((error**2).mean()))}


def train(track=False, building=False):
    data_file = "data/building.csv" if building else "data/hourly.csv"
    directory = Path("artifacts/building" if building else "artifacts")
    history = pd.read_csv(data_file, index_col="timestamp", parse_dates=True).kwh.asfreq("h")
    rows = features(history).assign(cible=history).dropna()
    x, y = rows.drop(columns="cible"), rows.cible
    a, b = int(len(y)*0.7), int(len(y)*0.85)
    candidates = []
    for depth in (8, 14):
        model = RandomForestRegressor(n_estimators=48, max_depth=depth, min_samples_leaf=4, random_state=42, n_jobs=1)
        model.fit(x.iloc[:a], y.iloc[:a])
        mae = scores(y.iloc[a:b], model.predict(x.iloc[a:b]))["MAE"]
        candidates.append((mae, depth, model))
    _, depth, model = min(candidates, key=lambda item: item[0])
    model.fit(x.iloc[:b], y.iloc[:b])
    report = {"profondeur": depth, "validation_MAE": {d: v for v,d,_ in candidates},
              "test_debut": str(y.index[b]), "test_fin": str(y.index[-1]), "heures_test": len(y)-b,
              "modele": scores(y.iloc[b:], model.predict(x.iloc[b:])),
              "veille": scores(y.iloc[b:], x.retard_24h.iloc[b:]),
              "importance": dict(zip(x.columns, model.feature_importances_))}
    directory.mkdir(exist_ok=True, parents=True)
    joblib.dump(model, directory / "model.joblib", compress=3)
    (directory / "report.json").write_text(json.dumps(report, indent=2))
    if track:
        import mlflow
        import os
        os.environ.setdefault("MLFLOW_ALLOW_FILE_STORE", "true")
        mlflow.set_tracking_uri(os.getenv("MLFLOW_TRACKING_URI", "file:" + str(Path("mlruns").resolve())))
        mlflow.set_experiment("EnergyForecast")
        with mlflow.start_run():
            mlflow.log_param("dataset", data_file)
            mlflow.log_param("max_depth", depth)
            for group in ("modele", "veille"):
                mlflow.log_metrics({group+"_"+k:v for k,v in report[group].items()})
            mlflow.log_artifact(str(directory / "report.json"))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--mlflow", action="store_true")
    parser.add_argument("--building", action="store_true")
    args = parser.parse_args()
    train(args.mlflow, args.building)
