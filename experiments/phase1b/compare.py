"""CPU-only exploratory and locked holdout evaluation. Run one model at a time."""

import argparse
from collections import Counter
import csv
import ctypes
from ctypes import wintypes
import hashlib
import json
from pathlib import Path
from time import perf_counter_ns

import numpy as np
import onnxruntime as ort
from PIL import Image, ImageFilter, ImageOps

ROOT = Path(__file__).resolve().parents[2]
RAW = ROOT / "data/raw"
OUT = ROOT / "data/processed/phase1b"
MODEL_ROOT = ROOT / "models/phase1b"
FILES = {
    "baseline": ROOT / "models/mobilenet/model.onnx",
    "mobile": MODEL_ROOT / "mobile/model.onnx",
    "efficient": MODEL_ROOT / "efficient/efficientnet_v2_s_best.onnx",
    "resnet": MODEL_ROOT / "resnet/cropguard.static-int8.onnx",
    "tiny": MODEL_ROOT / "tiny/model_xai.onnx",
    "crop": MODEL_ROOT / "crop/crop18_fp32_op12.onnx",
    "field": MODEL_ROOT / "field/cnn_tiny_int8_percentile.onnx",
}
FIELD_CONDITIONS = (
    "healthy green leaves", "leaf spots", "rust pustules", "blight lesions", "powdery or downy mildew",
    "mosaic or yellowing pattern", "wilting", "insect or pest damage", "rot or decay",
    "nutrient deficiency", "dry or dead plant", "fruit or pod damage",
)
TARGETS = {7: ("maize", "gray leaf spot"), 10: ("maize", "healthy"),
           29: ("tomato", "early blight"), 30: ("tomato", "late blight"), 37: ("tomato", "healthy")}
PILOT = {"pilot_diseased", "pilot_healthy", "full_frame"}
NEGATIVES = {"outside_pilot", "full_frame_outside", "unseen_crop", "unrelated"}
DECLARATIONS = ("maize", "tomato")


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def labels_for(model):
    parent = FILES[model].parent
    if model == "tiny":
        cfg = read(parent / "config.json")
        return cfg["classes"], ["maize" if crop == "corn" else crop for crop in cfg["crops"]]
    if model == "crop":
        names = read(parent / "meta.json")["crops"]
        return names, names
    if model == "field":
        return ["healthy", "diseased"], ["", ""]
    if model == "baseline":
        names = list(read(parent / "config.json")["id2label"].values())
    elif model == "mobile":
        names = read(parent / "class_names.json")
    else:
        names = read(parent / "classes.json")
        if isinstance(names, dict):
            names = names["classes"]
    crops = []
    for name in names:
        clean = name.lower().replace("_", " ")
        crop = clean.split()[0] if not clean.startswith("healthy ") else clean.split()[1]
        crops.append("maize" if crop.startswith("corn") else crop)
    return names, crops


def target_id(label, crop):
    clean = label.lower().replace("_", " ")
    for label_id, (target_crop, condition) in TARGETS.items():
        if crop == target_crop and condition in clean:
            return label_id
    return None


def softmax(logits):
    weights = np.exp(logits - np.max(logits))
    return weights / weights.sum()


def quality(image):
    gray = np.asarray(image.convert("L").resize((128, 128), Image.Resampling.BILINEAR), dtype=float)
    lap = gray[:-2, 1:-1] + gray[2:, 1:-1] + gray[1:-1, :-2] + gray[1:-1, 2:] - 4 * gray[1:-1, 1:-1]
    sharpness = float(lap.var())
    light = float(gray.mean())
    return min(image.size) >= 96 and sharpness >= 35 and 25 <= light <= 230, sharpness, light


def preprocess(image, model):
    if model in {"efficient", "field", "crop"}:
        image = image.resize((224, 224), Image.Resampling.BILINEAR)
    else:
        factor = 256 / min(image.size)
        size = tuple(round(d * factor) if model == "tiny" else int(d * factor) for d in image.size)
        image = image.resize(size, Image.Resampling.BILINEAR)
        x, y = (image.width - 224) // 2, (image.height - 224) // 2
        image = image.crop((x, y, x + 224, y + 224))
    values = np.asarray(image, dtype=np.float32) / 255
    if model == "baseline":
        values = values * 2 - 1
    elif model != "tiny":
        values = (values - np.float32([.485, .456, .406])) / np.float32([.229, .224, .225])
    return np.ascontiguousarray(values.transpose(2, 0, 1)[None])


def samples(split):
    folder = RAW / ("phase1" if split == "explore" else "phase1b/holdout")
    manifest = "images.json" if split == "explore" else "manifest.json"
    known = set()
    for row in read(folder / manifest):
        path = folder / row["file"]
        digest = hashlib.sha256(path.read_bytes()).hexdigest()
        if digest != row["sha256"]:
            raise ValueError(f"Checksum mismatch: {path}")
        if digest in known:
            continue
        known.add(digest)
        with Image.open(path) as source:
            image = ImageOps.exif_transpose(source).convert("RGB")
        yield row, "original", image
        if split == "explore" and row["group"] in PILOT:
            yield row, "low_resolution", image.resize((40, 40), Image.Resampling.BILINEAR)
            yield row, "blurred", image.filter(ImageFilter.GaussianBlur(min(image.size) / 20))
            yield row, "darkened", image.point(lambda value: value * 0.10)


def peak_working_mib():
    class Counters(ctypes.Structure):
        _fields_ = [("cb", wintypes.DWORD), ("faults", wintypes.DWORD)] + [
            (name, ctypes.c_size_t) for name in (
                "peak_working", "working", "peak_paged", "paged", "peak_nonpaged",
                "nonpaged", "pagefile", "peak_pagefile",
            )
        ]
    current = ctypes.windll.kernel32.GetCurrentProcess
    current.restype = wintypes.HANDLE
    memory_info = ctypes.windll.psapi.GetProcessMemoryInfo
    memory_info.argtypes = (wintypes.HANDLE, ctypes.POINTER(Counters), wintypes.DWORD)
    memory_info.restype = wintypes.BOOL
    counts = Counters()
    counts.cb = ctypes.sizeof(counts)
    if not memory_info(current(), ctypes.byref(counts), counts.cb):
        raise ctypes.WinError()
    return counts.peak_working / 2**20


def inference(model, split):
    names, crops = labels_for(model)
    path = FILES[model]
    opts = ort.SessionOptions()
    opts.intra_op_num_threads = 2
    opts.inter_op_num_threads = 1
    before = peak_working_mib()
    session = ort.InferenceSession(path, sess_options=opts, providers=["CPUExecutionProvider"])
    input_name = session.get_inputs()[0].name
    output_names = [item.name for item in session.get_outputs()][:2 if model == "field" else 1]
    results = []
    logits = []
    for row, variant, image in samples(split):
        tensor = preprocess(image, model)
        if not results:
            for _ in range(5):
                session.run(output_names, {input_name: tensor})
        start = perf_counter_ns()
        outputs = session.run(output_names, {input_name: tensor})
        elapsed = (perf_counter_ns() - start) / 1e6
        values = np.asarray(outputs[0][0], dtype=float)
        if len(values) != len(names) or not np.isfinite(values).all():
            raise ValueError(f"Unexpected output for {model}: {values.shape}")
        condition = ""
        if model == "field":
            if (values < 0).any() or not np.isclose(values.sum(), 1, atol=.008):
                raise ValueError("Field binary head should output scores summing to one")
            condition = FIELD_CONDITIONS[int(np.argmax(outputs[1][0]))]
            values = np.log(np.maximum(values, 1e-12))
        suitable, sharpness, light = quality(image)
        results.append(dict(row, variant=variant, runtime_ms=elapsed, quality=suitable,
                            sharpness=sharpness, light=light, width=image.width, height=image.height,
                            condition=condition))
        logits.append(values)
    times = [row["runtime_ms"] for row in results if row["variant"] == "original"]
    components = [path, path.with_suffix(".onnx.data")] if path.with_suffix(".onnx.data").exists() else [path]
    resources = {
        "bytes": sum(file.stat().st_size for file in components),
        "sha256": {file.name: hashlib.sha256(file.read_bytes()).hexdigest() for file in components},
        "p50_ms": float(np.median(times)), "p95_ms": float(np.percentile(times, 95)),
        "pre_session_peak_working_mib": before, "process_peak_working_mib": peak_working_mib(),
        "providers": session.get_providers(), "intra_op_threads": opts.intra_op_num_threads,
    }
    return names, crops, results, np.stack(logits), resources


def calibration(logits, truth, temperature):
    if not len(truth):
        return None
    probabilities = np.stack([softmax(row / temperature) for row in logits])
    top = probabilities.argmax(1)
    scores = probabilities.max(1)
    correct = top == truth
    bins = np.minimum((scores * 5).astype(int), 4)
    ece = sum(abs(float(scores[bins == b].mean() - correct[bins == b].mean())) *
              float((bins == b).mean()) for b in np.unique(bins))
    nll = float(-np.log(np.maximum(probabilities[np.arange(len(truth)), truth], 1e-15)).mean())
    return dict(n=len(truth), nll=nll, ece_5=ece)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("model", choices=FILES)
    parser.add_argument("split", choices=("explore", "holdout"))
    args = parser.parse_args()
    model, split = args.model, args.split
    OUT.mkdir(parents=True, exist_ok=True)
    key = f"{split}-{model}"
    temperature = 1.0
    if split == "holdout":
        if (OUT / f"{key}.json").exists():
            raise SystemExit(f"Holdout results already exist for {model}")
        lock = read(OUT / "evaluation_lock.json")
        for relative, digest in lock.items():
            if hashlib.sha256((ROOT / relative).read_bytes()).hexdigest() != digest:
                raise ValueError(f"Locked evaluation input changed: {relative}")
        temperature = read(OUT / f"explore-{model}.json")["temperature"]
    names, crops, rows, logits, resources = inference(model, split)
    ids = [target_id(name, crop) for name, crop in zip(names, crops)]
    indices = [i for i, row in enumerate(rows) if row["variant"] == "original"
               and row["group"] in PILOT and row["label_id"] in ids]
    truth = np.array([ids.index(rows[i]["label_id"]) for i in indices], dtype=int)
    eval_logits = logits[indices]
    if split == "explore" and len(truth):
        candidates = np.geomspace(.5, 8, 41)
        temperature = float(min(candidates, key=lambda t: calibration(eval_logits, truth, t)["nll"]))
    for row, values in zip(rows, logits):
        raw = softmax(values)
        scaled = softmax(values / temperature)
        first, second = np.argsort(raw)[-2:][::-1]
        row.update(top=names[first], top_crop=crops[first], top_id=ids[first], raw_score=float(raw[first]),
                   margin=float(raw[first] - raw[second]), scaled_score=float(scaled[first]))
        row["unconditioned_pass"] = bool(ids[first] is not None and row["quality"]
                                        and scaled[first] >= .80 and scaled[first] - scaled[second] >= .20)
        for crop in DECLARATIONS:
            mask = np.flatnonzero(np.array(crops) == crop)
            selected = mask[np.argmax(values[mask])] if len(mask) else None
            mass = float(scaled[mask].sum())
            conditional = float(scaled[selected] / mass) if selected is not None and mass > 0 else 0
            row[f"{crop}_id"] = ids[selected] if selected is not None else None
            row[f"{crop}_label"] = names[selected] if selected is not None else ""
            row[f"{crop}_mass"] = mass
            row[f"{crop}_conditional_score"] = conditional
            row[f"{crop}_forced_pass"] = bool(row[f"{crop}_id"] is not None and row["quality"]
                                              and conditional >= .80)
            row[f"{crop}_screened_pass"] = row[f"{crop}_forced_pass"] and mass >= .60
    with (OUT / f"{key}.csv").open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    summary = dict(
        model=model, split=split, temperature=temperature, resources=resources,
        groups=dict(Counter(row["group"] for row in rows if row["variant"] == "original")),
        unscaled=calibration(eval_logits, truth, 1.0), scaled=calibration(eval_logits, truth, temperature),
    )
    (OUT / f"{key}.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(summary), flush=True)


if __name__ == "__main__":
    main()
