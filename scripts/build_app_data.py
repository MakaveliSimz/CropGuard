"""Copy measured research outputs into the small, committed app data files in backend/data.

Inputs (local, git-ignored): data/processed/phase1b and data/processed/phase2.
Outputs (committed so a fresh clone runs without re-fetching): backend/data/
  climate_normals.csv, climate_months.csv, localities.json, evaluation.json
Run: ./.venv/Scripts/python.exe scripts/build_app_data.py
"""

import csv
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
P1B, P2 = ROOT / "data/processed/phase1b", ROOT / "data/processed/phase2"
OUT = ROOT / "backend/data"
MODEL_NAMES = {
    "baseline": "MobileNetV2 (reference)", "mobile": "MobileNetV3-Small (ConCaPlant)",
    "efficient": "EfficientNetV2-S", "resnet": "ResNet50 INT8", "tiny": "TinyViT-11M INT8 (KrishiLoop)",
}
LABELS = {"7": "Maize gray leaf spot", "10": "Healthy maize", "29": "Tomato early blight",
          "30": "Tomato late blight", "37": "Healthy tomato"}


def rows(path):
    with path.open(encoding="utf-8") as stream:
        return list(csv.DictReader(stream))


def write(name, records):
    with (OUT / name).open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(records[0]))
        writer.writeheader()
        writer.writerows(records)


def climate():
    normals = rows(P1B / "climate_normals.csv") + rows(P2 / "climate_normals.csv")
    months = rows(P1B / "climate_months.csv") + rows(P2 / "climate_months.csv")
    for record in months:
        for key in ("temperature_c", "humidity_pct"):
            record[key] = f"{float(record[key]):.2f}"
    sources = json.loads((P1B / "climate_sources.json").read_text())["points"] + \
        json.loads((P2 / "climate_sources.json").read_text())["points"]
    signature = {}
    for record in months:
        key = (record["country"], record["locality"])
        signature.setdefault(key, []).append((record["rain_mm"], record["temperature_c"], record["humidity_pct"]))
    first_seen, localities = {}, []
    for point in sources:
        key = (point["country"], point["locality"])
        series = tuple(signature[key])
        twin = first_seen.setdefault(series, point["locality"])
        localities.append(dict(
            country=point["country"], locality=point["locality"], latitude=point["latitude"],
            longitude=point["longitude"], phase="1B" if point in sources[:16] else "2",
            same_grid_cell_as=None if twin == point["locality"] else twin,
            request_url=point["url"], sha256=point["sha256"], provider=point["header"]["title"],
            api_version=point["header"]["api"]["version"], data_sources=point["header"]["sources"],
            period="1991-2020", retrieved="2026-12-06" if point in sources[:16] else "2026-12-11",
        ))
    write("climate_normals.csv", normals)
    write("climate_months.csv", months)
    (OUT / "localities.json").write_text(json.dumps(localities, indent=1) + "\n", encoding="utf-8")
    return localities


def evaluation():
    comparison = json.loads((P1B / "comparison.json").read_text())
    models = []
    for entry in comparison:
        if entry["split"] != "holdout" or entry["model"] not in MODEL_NAMES:
            continue
        res = entry["resources"]
        models.append(dict(
            key=entry["model"], name=MODEL_NAMES[entry["model"]], pilot=entry["pilot"],
            top1=entry["raw_correct"], top1_with_crop=entry["forced_correct"],
            accepted=entry["screened_pass"], accepted_correct=entry["screened_correct"],
            negatives=22, negatives_passed=sum(entry["negative_screened"].values()),
            size_mb=round(res["bytes"] / 1e6, 2), p50_ms=round(res["p50_ms"], 2),
            p95_ms=round(res["p95_ms"], 2), peak_mib=round(res["process_peak_working_mib"]),
            ece_raw=round(entry["calibration_raw"]["ece_5"], 3),
            ece_scaled=round(entry["calibration_scaled"]["ece_5"], 3),
        ))
    tiny = next(e for e in comparison if e["split"] == "holdout" and e["model"] == "tiny")
    per_class = [dict(label=LABELS[k], correct=v[0], total=v[1]) for k, v in tiny["by_label"].items() if v[1]]
    energy = json.loads((P2 / "energy_gate.json").read_text())
    data = dict(
        generated_from=["data/processed/phase1b/comparison.json", "data/processed/phase2/energy_gate.json"],
        holdout_note=("42 photos frozen before inference (manifest checksum 806dc20a...): 20 in-scope PlantDoc "
                      "photos (5 per pilot label) and 22 negatives (potato, soybean, rice, unrelated). Web-sourced "
                      "images, not SADC field photos."),
        models=models, tinyvit_holdout_per_class=per_class,
        temperature=tiny["temperature"],
        energy_experiment=dict(threshold=energy["energy_threshold"],
                               explore=energy["splits"]["explore"], holdout=energy["splits"]["holdout"]),
    )
    (OUT / "evaluation.json").write_text(json.dumps(data, indent=1) + "\n", encoding="utf-8")


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    places = climate()
    evaluation()
    print(f"{len(places)} localities; twins:", [(p["locality"], p["same_grid_cell_as"]) for p in places if p["same_grid_cell_as"]])
