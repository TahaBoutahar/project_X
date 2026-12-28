"""Convert the UCI archive to complete hourly energy readings."""
import argparse
from pathlib import Path
from zipfile import ZipFile
import pandas as pd


def prepare(source, destination):
    with ZipFile(source) as archive, archive.open("household_power_consumption.txt") as stream:
        data = pd.read_csv(stream, sep=";", usecols=["Date", "Time", "Global_active_power"], na_values="?")
    dates = pd.to_datetime(data.Date + " " + data.Time, format="%d/%m/%Y %H:%M:%S")
    power = pd.Series(data.Global_active_power.to_numpy(), index=dates)
    power = power[~power.index.duplicated(keep=False)].sort_index()
    hours = power.where(power.ge(0)).resample("h")
    energy = (hours.sum() / 60).where(hours.count().eq(60))
    Path(destination).parent.mkdir(parents=True, exist_ok=True)
    energy.rename("kwh").to_csv(destination, index_label="timestamp")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("archive")
    parser.add_argument("destination", nargs="?", default="data/hourly.csv")
    args = parser.parse_args()
    prepare(args.archive, args.destination)
