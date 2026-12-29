"""One-hour forecasts using only the selected home's meter history."""
import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestRegressor


def read_meter(source):
    frame = pd.read_csv(source, usecols=["timestamp", "kwh"])
    index = pd.DatetimeIndex(pd.to_datetime(frame.timestamp))
    values = pd.to_numeric(frame.kwh).to_numpy(dtype=float)
    if index.empty or index.hasnans or index.tz is not None or index.has_duplicates or not index.equals(index.floor("h")):
        raise ValueError("Dates horaires invalides.")
    series = pd.Series(values, index=index).dropna().sort_index()
    if series.empty or not np.isfinite(series).all() or (series < 0).any():
        raise ValueError("Relevés invalides.")
    return series


def forecast_home(history):
    target = history.index[-1] + pd.Timedelta(hours=1)
    past = history.tail(24 * 365)
    dates = past.index.append(pd.DatetimeIndex([target]))
    features = pd.DataFrame({"hour": dates.hour, "weekday": dates.dayofweek}, index=dates)
    for lag in (1, 24, 168):
        offset = pd.Timedelta(hours=lag)
        if target - offset in past.index:
            features[str(lag)] = past.reindex(dates - offset).to_numpy()
    training = features.iloc[:-1].dropna()
    if len(training) < 48:
        return target, float(history.iloc[-1]), "Estimation fondée sur la dernière heure mesurée."
    model = RandomForestRegressor(n_estimators=32, max_depth=8, min_samples_leaf=3, random_state=42)
    model.fit(training, past.loc[training.index])
    return target, float(model.predict(features.iloc[[-1]])[0]), "Prévision calculée à partir des relevés de ce logement."
