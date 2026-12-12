"""Historical climate (NASA POWER, 1991-2020) and transparent seasonal disease watch levels."""

import calendar
import csv
import json
import math
from statistics import mean, pstdev

from .settings import DATA_DIR

SADC = (
    "Angola", "Botswana", "Comoros", "Democratic Republic of Congo", "Eswatini", "Lesotho", "Madagascar",
    "Malawi", "Mauritius", "Mozambique", "Namibia", "Seychelles", "South Africa", "Tanzania", "Zambia",
    "Zimbabwe",
)


def _csv(name):
    with (DATA_DIR / name).open(encoding="utf-8") as stream:
        return list(csv.DictReader(stream))


LOCALITIES = json.loads((DATA_DIR / "localities.json").read_text(encoding="utf-8"))
KNOWLEDGE = json.loads((DATA_DIR / "diseases.json").read_text(encoding="utf-8"))
NORMALS, MONTHS = {}, {}
for row in _csv("climate_normals.csv"):
    NORMALS.setdefault((row["country"], row["locality"]), []).append(dict(
        month=int(row["month"]), rain_mm=float(row["rain_mm"]),
        temperature_c=float(row["temperature_c"]), humidity_pct=float(row["humidity_pct"])))
for row in _csv("climate_months.csv"):
    MONTHS.setdefault((row["country"], row["locality"]), []).append(dict(
        year=int(row["year"]), month=int(row["month"]), rain_mm=float(row["rain_mm"]),
        temperature_c=float(row["temperature_c"]), humidity_pct=float(row["humidity_pct"])))


class NotFound(LookupError):
    pass


def localities(country):
    if country not in SADC:
        raise NotFound(f"Unknown SADC country: {country}")
    return [p for p in LOCALITIES if p["country"] == country]


def locality(country, name):
    for place in localities(country):
        if place["locality"] == name:
            return place
    raise NotFound(f"No climate point named {name} in {country}")


def distance_km(lat1, lon1, lat2, lon2):
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp, dl = p2 - p1, math.radians(lon2 - lon1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 6371 * 2 * math.asin(math.sqrt(a))


def nearest(latitude, longitude, country=None):
    pool = [p for p in LOCALITIES if country is None or p["country"] == country]
    best = min(pool, key=lambda p: distance_km(latitude, longitude, p["latitude"], p["longitude"]))
    return dict(best, distance_km=round(distance_km(latitude, longitude, best["latitude"], best["longitude"]), 1))


def season_months(start_month, length):
    return [((start_month - 1 + i) % 12) + 1 for i in range(length)]


def _quantile(sorted_values, q):
    position = (len(sorted_values) - 1) * q
    low = int(position)
    high = min(low + 1, len(sorted_values) - 1)
    return sorted_values[low] + (sorted_values[high] - sorted_values[low]) * (position - low)


def summary(country, name):
    place = locality(country, name)
    normals = NORMALS[(country, name)]
    annual = {}
    for row in MONTHS[(country, name)]:
        annual[row["year"]] = annual.get(row["year"], 0) + row["rain_mm"]
    totals = list(annual.values())
    wettest = max(normals, key=lambda r: r["rain_mm"])
    spread = []
    for m in range(1, 13):
        rows = [r for r in MONTHS[(country, name)] if r["month"] == m]
        rain = sorted(r["rain_mm"] for r in rows)
        temps = [r["temperature_c"] for r in rows]
        hums = [r["humidity_pct"] for r in rows]
        spread.append(dict(month=m, month_name=calendar.month_abbr[m],
                           rain_p10=round(_quantile(rain, .1), 1), rain_p90=round(_quantile(rain, .9), 1),
                           temperature_min=round(min(temps), 2), temperature_max=round(max(temps), 2),
                           humidity_min=round(min(hums), 1), humidity_max=round(max(hums), 1)))
    return dict(
        place=place, normals=[dict(r, month_name=calendar.month_abbr[r["month"]]) for r in normals], spread=spread,
        annual_rain_mm=round(mean(totals), 1), annual_rain_sd_mm=round(pstdev(totals), 1),
        annual_rain_min_mm=round(min(totals), 1), annual_rain_max_mm=round(max(totals), 1),
        wettest_month=calendar.month_name[wettest["month"]],
        rainy_months=[calendar.month_abbr[r["month"]] for r in normals if r["rain_mm"] >= 50],
        source=dict(name="NASA POWER daily point data (MERRA-2 based), Agroclimatology community",
                    url="https://power.larc.nasa.gov/docs/services/api/temporal/daily/",
                    period="1991-2020", request_url=place["request_url"]),
    )


def season_by_year(country, name, start_month, length):
    locality(country, name)
    wanted = season_months(start_month, length)
    records = {(r["year"], r["month"]): r for r in MONTHS[(country, name)]}
    seasons = []
    for year in range(1991, 2021):
        keys, y = [], year
        for i, m in enumerate(wanted):
            if i and m < wanted[i - 1]:
                y += 1
            keys.append((y, m))
        if all(k in records for k in keys):
            rows = [records[k] for k in keys]
            seasons.append(dict(season_start=year, rain_mm=round(sum(r["rain_mm"] for r in rows), 1),
                                temperature_c=round(mean(r["temperature_c"] for r in rows), 2),
                                humidity_pct=round(mean(r["humidity_pct"] for r in rows), 1)))
    return dict(months=[calendar.month_abbr[m] for m in wanted], seasons=seasons,
                note="Seasons crossing the year end use the following January onward; only complete seasons within 1991-2020 are shown.")


def _temperature_score(value, band):
    low, high = band
    if low <= value <= high:
        return 2
    return 1 if low - 3 <= value <= high + 3 else 0


def _moisture_score(normal, irrigated):
    score = 2 if normal["humidity_pct"] >= 80 else 1 if normal["humidity_pct"] >= 70 else 0
    if not irrigated:
        score = max(score, 2 if normal["rain_mm"] >= 100 else 1 if normal["rain_mm"] >= 50 else 0)
    return score


def advisory(country, name, crop, start_month, length, system):
    if crop not in KNOWLEDGE["crops"]:
        raise NotFound(f"Crop not covered by climate advisories: {crop}")
    place = locality(country, name)
    irrigated = system == "irrigated"
    normals = {r["month"]: r for r in NORMALS[(country, name)]}
    months = season_months(start_month, length)
    diseases = []
    for key in KNOWLEDGE["crops"][crop]["climate_diseases"]:
        info = KNOWLEDGE["conditions"][key]
        band = info["climate_rule"]["temperature_c"]
        rows = []
        for m in months:
            n = normals[m]
            t, w = _temperature_score(n["temperature_c"], band), _moisture_score(n, irrigated)
            level = "higher" if t == 2 and w == 2 else "moderate" if t >= 1 and w >= 1 else "lower"
            reasons = []
            reasons.append(f"average {n['temperature_c']:.1f} °C is " + (
                "inside" if t == 2 else "close to" if t == 1 else "outside") + f" the {band[0]}–{band[1]} °C range")
            reasons.append(f"average humidity {n['humidity_pct']:.0f}%")
            if not irrigated:
                reasons.append(f"{n['rain_mm']:.0f} mm rain")
            rows.append(dict(month=m, month_name=calendar.month_abbr[m], level=level, temperature_score=t,
                             moisture_score=w, temperature_c=n["temperature_c"], humidity_pct=n["humidity_pct"],
                             rain_mm=n["rain_mm"], reasons=reasons))
        peak = [r["month_name"] for r in rows if r["level"] == "higher"]
        diseases.append(dict(
            key=key, name=info["name"], weather=info["weather"], monitoring=info["monitoring"],
            prevention=info["prevention"], months=rows, higher_watch_months=peak,
            rule=info["climate_rule"], sources=[KNOWLEDGE["sources"][s] for s in info["sources"]],
        ))
    notes = []
    if irrigated:
        notes.append("Irrigated crop: rainfall is not used. Overhead watering and heavy dew keep leaves wet, which favours these diseases. Water at the base of plants where possible.")
    if place.get("same_grid_cell_as"):
        notes.append(f"{name} falls in the same NASA POWER grid cell as {place['same_grid_cell_as']}, so their climate values are identical.")
    return dict(place=place, crop=crop, system=system, season=[calendar.month_abbr[m] for m in months],
                diseases=diseases, method=KNOWLEDGE["climate_screen"], notes=notes)
