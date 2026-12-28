from datetime import date
from typing import Literal

import numpy as np
import pandas as pd
from fastapi import HTTPException

SERIES = {key: pd.read_csv(f"data/morocco_{key}.csv", dtype={"period": str}).set_index("period").twh
          for key in ("annual", "monthly")}


def demand(target: date, frequency: Literal["annual", "monthly"]):
    series = SERIES[frequency]
    key = target.strftime("%Y" if frequency == "annual" else "%Y-%m")
    if key < series.index.min():
        raise HTTPException(422, "La date précède les premières données disponibles.")
    sample = series[series.index < key]
    if frequency == "monthly":
        sample = sample[sample.index.str.endswith(key[4:])]
    sample = sample.tail(6)
    forecast = None
    if len(sample) >= 3:
        years = np.array([int(period[:4]) for period in sample.index])
        slope, intercept = np.polyfit(years - years[-1], sample.values, 1)
        forecast = max(0.0, float(intercept + slope * (target.year - years[-1])))
    return {"period": key, "unit": "TWh", "forecast": forecast, "actual": series.get(key),
            "first": series.index.min(), "last": series.index.max(), "training_periods": len(sample),
            "history": series.to_dict()}
