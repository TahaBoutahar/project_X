"""Build hourly kWh from MORED v2.0 WP premises 6 (APT6)."""
import argparse
from zipfile import ZipFile
import pandas as pd


def prepare(archive):
    with ZipFile(archive) as source, source.open("MORED-v2.0-core/WP/Premises 6/APT6.csv") as meter:
        data = pd.read_csv(meter, parse_dates=["timestamp"]).set_index("timestamp").sort_index()
    power = data.real_power.where(data.quality_flag.eq(0) & data.real_power.ge(0))
    power = power[~power.index.duplicated(keep=False)]
    # Each five-second bin represents 5/3600 h. Retain only fully observed hours.
    slots = power.resample("5s").mean()
    energy = slots.resample("h").sum(min_count=720) / 720 / 1000
    energy.rename("kwh").to_csv("data/building.csv", index_label="timestamp")
    print(energy.dropna().agg(["count", "min", "max"]), energy.first_valid_index(), energy.last_valid_index())


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("archive")
    prepare(parser.parse_args().archive)
