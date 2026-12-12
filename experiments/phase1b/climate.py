"""Download and summarize NASA POWER daily climatology at 16 locality anchors."""

import argparse
import calendar
import csv
from datetime import date, timedelta
import hashlib
import json
from pathlib import Path
from statistics import mean
from time import sleep
from urllib.error import URLError
from urllib.parse import urlencode
from urllib.request import urlopen

PROJECT = Path(__file__).resolve().parents[2]
RAW = PROJECT / "data/raw/phase1b/climate"
OUT = PROJECT / "data/processed/phase1b"
POINTS = (
    ("Angola", "Huambo", -12.78, 15.74),
    ("Botswana", "Pandamatenga", -18.53, 25.63),
    ("Comoros", "Fomboni", -12.28, 43.74),
    ("Democratic Republic of Congo", "Lubumbashi", -11.67, 27.48),
    ("Eswatini", "Malkerns", -26.57, 31.18),
    ("Lesotho", "Mafeteng", -29.82, 27.24),
    ("Madagascar", "Antsirabe", -19.87, 47.03),
    ("Malawi", "Lilongwe", -13.96, 33.78),
    ("Mauritius", "Centre de Flacq", -20.19, 57.71),
    ("Mozambique", "Chimoio", -19.12, 33.48),
    ("Namibia", "Grootfontein", -19.57, 18.12),
    ("Seychelles", "Anse Royale", -4.74, 55.52),
    ("South Africa", "Bethlehem", -28.23, 28.31),
    ("Tanzania", "Mbeya", -8.91, 33.46),
    ("Zambia", "Choma", -16.81, 26.99),
    ("Zimbabwe", "Marondera", -18.19, 31.55),
)
FIELDS = ("PRECTOTCORR", "T2M", "RH2M")
START, END = date(1991, 1, 1), date(2020, 12, 31)
DATE_KEYS = [(START + timedelta(days=i)).strftime("%Y%m%d") for i in range((END - START).days + 1)]


def request_url(latitude, longitude):
    query = urlencode(dict(
        parameters=",".join(FIELDS), community="AG", longitude=longitude, latitude=latitude,
        start=DATE_KEYS[0], end=DATE_KEYS[-1], format="JSON",
    ))
    return f"https://power.larc.nasa.gov/api/temporal/daily/point?{query}"


def get_point(path, url, fetch):
    if path.exists():
        return path.read_bytes()
    if not fetch:
        raise FileNotFoundError(path)
    for attempt in range(3):
        try:
            with urlopen(url, timeout=45) as response:
                payload = response.read(3_000_001)
            if len(payload) > 3_000_000:
                raise ValueError("Climate response exceeds size cap")
            json.loads(payload)
            temp = path.with_suffix(".tmp")
            temp.write_bytes(payload)
            temp.replace(path)
            sleep(1)
            return payload
        except URLError:
            if attempt == 2:
                raise
            sleep(2 ** (attempt + 1))


def summarize(response, country, locality, latitude, longitude):
    if response["geometry"]["coordinates"][:2] != [longitude, latitude]:
        raise ValueError("Returned coordinates differ from the requested point")
    data = response["properties"]["parameter"]
    fill = response["header"]["fill_value"]
    if any(set(data[field]) != set(DATE_KEYS) for field in FIELDS):
        raise ValueError("Unexpected date coverage")
    monthly_values = []
    for year in range(START.year, END.year + 1):
        for month in range(1, 13):
            dates = [f"{year}{month:02}{day:02}" for day in range(1, calendar.monthrange(year, month)[1] + 1)]
            rows = [[data[field][day] for day in dates if data[field][day] != fill] for field in FIELDS]
            if any(len(row) != len(dates) for row in rows):
                raise ValueError(f"Missing daily observations in {year}-{month:02}")
            rain, temp, humidity = rows
            monthly_values.append(dict(
                country=country, locality=locality, year=year, month=month,
                latitude=latitude, longitude=longitude, days=len(dates),
                rain_mm=round(sum(rain), 2), temperature_c=mean(temp), humidity_pct=mean(humidity),
            ))
    normals = []
    for month in range(1, 13):
        selected = [row for row in monthly_values if row["month"] == month]
        normals.append(dict(
            country=country, locality=locality, latitude=latitude, longitude=longitude,
            month=month, years=len(selected),
            rain_mm=round(mean(row["rain_mm"] for row in selected), 2),
            temperature_c=round(mean(row["temperature_c"] for row in selected), 2),
            humidity_pct=round(mean(row["humidity_pct"] for row in selected), 2),
        ))
    return monthly_values, normals


def write_csv(name, rows):
    with (OUT / name).open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--fetch", action="store_true", help="Retrieve missing raw API responses")
    args = parser.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)
    RAW.mkdir(parents=True, exist_ok=True)
    provenance, months, normals, seasonal = [], [], [], []
    failures = []
    for country, locality, latitude, longitude in POINTS:
        url = request_url(latitude, longitude)
        path = RAW / f"{locality.lower().replace(' ', '-')}.json"
        try:
            payload = get_point(path, url, args.fetch)
            response = json.loads(payload)
            values, averages = summarize(response, country, locality, latitude, longitude)
        except (URLError, FileNotFoundError, ValueError, KeyError) as error:
            failures.append(dict(country=country, locality=locality, url=url, error=str(error)))
            print(f"{country} / {locality}: {error}", flush=True)
            continue
        months.extend(values)
        normals.extend(averages)
        wettest = max(averages, key=lambda row: row["rain_mm"])
        driest = min(averages, key=lambda row: row["rain_mm"])
        seasonal.append(dict(
            country=country, locality=locality, latitude=latitude, longitude=longitude,
            annual_rain_mm=round(sum(row["rain_mm"] for row in values) / 30, 1),
            wettest_month=calendar.month_abbr[wettest["month"]], wettest_rain_mm=wettest["rain_mm"],
            driest_month=calendar.month_abbr[driest["month"]], driest_rain_mm=driest["rain_mm"],
            oct_mar_rain_pct=round(100 * sum(row["rain_mm"] for row in values if row["month"] in
                    {10, 11, 12, 1, 2, 3}) / sum(row["rain_mm"] for row in values), 1),
        ))
        provenance.append(dict(
            country=country, locality=locality, latitude=latitude, longitude=longitude,
            filename=path.name, url=url, sha256=hashlib.sha256(payload).hexdigest(),
            header=response["header"], parameters=response["parameters"], days=len(DATE_KEYS),
        ))
        print(f"{country} / {locality}: {len(DATE_KEYS):,} complete days", flush=True)
    if months:
        write_csv("climate_months.csv", months)
        write_csv("climate_normals.csv", normals)
        write_csv("climate_seasonality.csv", seasonal)
    (OUT / "climate_sources.json").write_text(
        json.dumps(dict(points=provenance, failures=failures), indent=2) + "\n", encoding="utf-8"
    )
    if failures:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
