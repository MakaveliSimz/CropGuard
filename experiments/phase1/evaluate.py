"""Run the local CPU and historical point-data feasibility experiments."""

import csv
from collections import defaultdict
from datetime import date, timedelta
import hashlib
import json
from pathlib import Path
from statistics import mean
from time import perf_counter_ns

import numpy as np
import onnxruntime as ort
from PIL import Image, ImageFilter, ImageOps

PROJECT = Path(__file__).resolve().parents[2]
RAW = PROJECT / "data/raw/phase1"
MODELS = PROJECT / "models/mobilenet"
RESULTS = PROJECT / "data/processed/phase1"
PILOT_LABELS = {7, 10, 29, 30, 37}
THRESHOLDS = ((0, 0), (0.50, 0.15), (0.70, 0.20), (0.90, 0.30), (0.95, 0.50))
POINTS = {
    "harare": (-17.83, 31.05),
    "bulawayo": (-20.15, 28.58),
    "lusaka": (-15.42, 28.28),
    "gaborone": (-24.65, 25.91),
}


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def write_csv(name, rows):
    with (RESULTS / name).open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def sha256(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def prepare_inputs():
    config = read_json(MODELS / "preprocessor_config.json")
    shortest_edge = config["size"]["shortest_edge"]
    crop_width = config["crop_size"]["width"]
    crop_height = config["crop_size"]["height"]
    samples = []
    fingerprints = set()
    for row in read_json(RAW / "images.json"):
        path = RAW / row["file"]
        fingerprint = sha256(path)
        if fingerprint != row["sha256"]:
            raise ValueError(f"Unexpected checksum: {path}")
        if fingerprint in fingerprints:
            if row["group"] == "full_frame":
                print(f"Skipping byte-identical full frame: {path.name}")
                continue
            raise ValueError(f"Exact duplicate: {path}")
        fingerprints.add(fingerprint)
        with Image.open(path) as source:
            image = ImageOps.exif_transpose(source).convert("RGB")
        variants = [("original", image)]
        if row["group"] in {"pilot_healthy", "pilot_diseased"}:
            variants.extend([
                ("low_resolution", image.resize((40, 40), Image.Resampling.BILINEAR)),
                ("blurred", image.filter(ImageFilter.GaussianBlur(min(image.size) / 20))),
            ])
        for variant, picture in variants:
            width, height = picture.size
            picture = picture.resize(
                (width * shortest_edge // min(width, height), height * shortest_edge // min(width, height)),
                Image.Resampling(config["resample"]),
            )
            left = (picture.width - crop_width) // 2
            top = (picture.height - crop_height) // 2
            picture = picture.crop((left, top, left + crop_width, top + crop_height))
            pixels = np.asarray(picture, dtype=np.float32) * config["rescale_factor"]
            pixels = (pixels - np.float32(config["image_mean"])) / np.float32(config["image_std"])
            tensor = np.ascontiguousarray(pixels.transpose(2, 0, 1)[None])
            samples.append((dict(row, variant=variant, width=width, height=height), tensor))
    return samples


def evaluate_model(path, samples, labels):
    options = ort.SessionOptions()
    options.intra_op_num_threads = 2
    options.inter_op_num_threads = 1
    session = ort.InferenceSession(path, sess_options=options, providers=["CPUExecutionProvider"])
    input_name = session.get_inputs()[0].name
    for _ in range(5):
        session.run(["logits"], {input_name: samples[0][1]})
    rows = []
    for row, tensor in samples:
        start = perf_counter_ns()
        logits = session.run(["logits"], {input_name: tensor})[0][0]
        elapsed = (perf_counter_ns() - start) / 1e6
        scores = np.exp(logits - logits.max())
        scores /= scores.sum()
        top, second = np.argsort(scores)[-2:][::-1]
        rows.append(dict(
            row, model=path.name, top_id=int(top), top_label=labels[str(top)],
            score=float(scores[top]), margin=float(scores[top] - scores[second]),
            runtime_ms=elapsed,
        ))
    originals = [row for row in rows if row["variant"] == "original"]
    latency = [row["runtime_ms"] for row in originals]
    metadata = dict(
        model=path.name, bytes=path.stat().st_size, sha256=sha256(path),
        providers=session.get_providers(), threads=options.intra_op_num_threads,
        warm_forward_p50_ms=float(np.median(latency)),
        warm_forward_p95_ms=float(np.percentile(latency, 95)),
    )
    return rows, metadata


def summarize_predictions(rows):
    groups = defaultdict(list)
    for row in rows:
        groups[row["model"], row["variant"], row["group"]].append(row)
    summaries = []
    for (model, variant, group), items in sorted(groups.items()):
        correct = [row for row in items if row["top_id"] == row["label_id"]]
        for score, margin in THRESHOLDS:
            for rule in ("score_margin", "pilot_labels_and_minimum_size"):
                accepted = [
                    row for row in items
                    if row["score"] >= score and row["margin"] >= margin
                    and (rule == "score_margin" or (
                        row["top_id"] in PILOT_LABELS and min(row["width"], row["height"]) >= 96
                    ))
                ]
                summaries.append(dict(
                    model=model, variant=variant, group=group, rule=rule,
                    minimum_score=score, minimum_margin=margin, samples=len(items),
                    top1_correct=len(correct) if items[0]["label_id"] is not None else None,
                    accepted=len(accepted),
                    accepted_correct=sum(row in correct for row in accepted)
                    if items[0]["label_id"] is not None else None,
                ))
    return summaries


def summarize_climate():
    first = date(2015, 1, 1)
    last = date(2024, 12, 31)
    dates = [(first + timedelta(days=offset)).strftime("%Y%m%d")
             for offset in range((last - first).days + 1)]
    monthly_rows = []
    provenance = []
    for city, (latitude, longitude) in POINTS.items():
        path = RAW / "climate" / f"{city}.json"
        response = read_json(path)
        parameters = response["properties"]["parameter"]
        rain = parameters["PRECTOTCORR"]
        temperature = parameters["T2M"]
        fill = response["header"]["fill_value"]
        if set(rain) != set(dates) or set(temperature) != set(dates):
            raise ValueError(f"Unexpected date coverage for {city}")
        if response["geometry"]["coordinates"][:2] != [longitude, latitude]:
            raise ValueError(f"Unexpected coordinates for {city}")
        by_month = defaultdict(list)
        for day in dates:
            by_month[day[:6]].append(day)
        for month, days in by_month.items():
            precipitation = [rain[day] for day in days if rain[day] != fill]
            temperatures = [temperature[day] for day in days if temperature[day] != fill]
            monthly_rows.append(dict(
                location=city, month=month, expected_days=len(days), rain_days=len(precipitation),
                temperature_days=len(temperatures),
                precipitation_mm=round(sum(precipitation), 2) if len(precipitation) == len(days) else None,
                temperature_c=round(mean(temperatures), 3) if len(temperatures) == len(days) else None,
            ))
        provenance.append(dict(
            location=city, sha256=sha256(path), latitude=latitude, longitude=longitude,
            header=response["header"], parameters=response["parameters"],
            url="https://power.larc.nasa.gov/api/temporal/daily/point"
            f"?parameters=T2M,PRECTOTCORR&community=AG&longitude={longitude}&latitude={latitude}"
            "&start=20150101&end=20241231&format=JSON",
        ))
    return monthly_rows, provenance


def main():
    RESULTS.mkdir(parents=True, exist_ok=True)
    monthly, provenance = summarize_climate()
    write_csv("monthly_climate.csv", monthly)
    (RESULTS / "climate_sources.json").write_text(json.dumps(provenance, indent=2), encoding="utf-8")
    labels = read_json(MODELS / "config.json")["id2label"]
    samples = prepare_inputs()
    predictions = []
    metadata = []
    for name in ("model.onnx", "model_quantized.onnx"):
        rows, model_metadata = evaluate_model(MODELS / name, samples, labels)
        predictions.extend(rows)
        metadata.append(model_metadata)
    write_csv("predictions.csv", predictions)
    write_csv("abstention.csv", summarize_predictions(predictions))
    (RESULTS / "benchmark.json").write_text(json.dumps(metadata, indent=2), encoding="utf-8")
    print(json.dumps(metadata, indent=2))
    print(f"{len(predictions)} predictions and {len(monthly)} point-month summaries")


if __name__ == "__main__":
    main()
