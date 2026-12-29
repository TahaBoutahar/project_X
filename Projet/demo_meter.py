"""Reproducible fictional meter readings for dashboard demonstrations."""
import csv
from datetime import datetime, timedelta
from io import StringIO
import math
from pathlib import Path
import random
import unicodedata

CITIES = ["Salé", "Casablanca", "Rabat", "Fès", "Tanger", "Marrakech", "Agadir",
          "Meknès", "Oujda", "Kénitra", "Tétouan", "Safi", "Mohammédia", "El Jadida",
          "Béni Mellal", "Nador", "Taza", "Khouribga", "Settat", "Ouarzazate",
          "Errachidia", "Laâyoune", "Dakhla"]


def sample_csv(city):
    rng = random.Random(city.casefold().strip())
    base = rng.uniform(.08, .18)
    evening = rng.uniform(.25, .65)
    output = StringIO()
    writer = csv.writer(output, lineterminator="\n")
    writer.writerow(["timestamp", "kwh"])
    for i in range(28 * 24):
        t = datetime(2026, 12, 1) + timedelta(hours=i)
        morning = 9 if t.weekday() >= 5 else 7
        load = base + .25 * math.exp(-((t.hour-morning)/2)**2)
        load += evening * math.exp(-((t.hour-20)/3)**2) + rng.uniform(0, .09)
        writer.writerow([t.isoformat(sep=" "), round(load, 3)])
    return output.getvalue()


def filename(city):
    name = unicodedata.normalize("NFKD", city).encode("ascii", "ignore").decode()
    return "simulation-" + name.lower().replace(" ", "-") + ".csv"


if __name__ == "__main__":
    folder = Path("data/demo")
    folder.mkdir(exist_ok=True)
    for city in CITIES:
        if city not in {"Salé", "Rabat", "Tétouan"}:
            (folder / filename(city)).write_text(sample_csv(city))
