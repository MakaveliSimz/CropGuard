"""Phase 2: add the publisher's fixed energy out-of-distribution threshold to the Phase 1B
screened TinyViT rule and measure it on the existing exploratory and locked holdout photos.

Nothing is fitted here. The crop-conditioned rule, its 0.80/0.60 thresholds and the 0.933
temperature were frozen in Phase 1B; the energy threshold comes unchanged from the
publisher's config.json. Energy is computed as E = -T * logsumexp(logits / T) with the
publisher temperature; that formula is CropGuard's assumption because the publisher's gate
code was not retrieved. Lower energy means more in-distribution; E > threshold => reject.

Run one process: ./.venv/Scripts/python.exe experiments/phase2/energy_gate.py
"""

import csv
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np
import onnxruntime as ort

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "experiments/phase1b"))
import compare  # noqa: E402  (project-local Phase 1B helpers; no remote code)

OUT = ROOT / "data/processed/phase2"
CFG = json.loads((ROOT / "models/phase1b/tiny/config.json").read_text(encoding="utf-8"))
TEMPERATURE = json.loads((ROOT / "data/processed/phase1b/explore-tiny.json").read_text())["temperature"]


def logsumexp(values):
    peak = values.max()
    return float(peak + np.log(np.exp(values - peak).sum()))


def run(split, session, names, crops, ids):
    rows = []
    for row, variant, image in compare.samples(split):
        logits = session.run(["logits"], {"image": compare.preprocess(image, "tiny")})[0][0].astype(float)
        scaled = compare.softmax(logits / TEMPERATURE)
        energy = -CFG["temperature"] * logsumexp(logits / CFG["temperature"])
        suitable, _, _ = compare.quality(image)
        record = dict(file=row["file"], group=row["group"], label_id=row["label_id"], variant=variant,
                      quality=suitable, energy=energy)
        for crop in compare.DECLARATIONS:
            mask = np.flatnonzero(np.array(crops) == crop)
            selected = mask[np.argmax(logits[mask])]
            mass = float(scaled[mask].sum())
            conditional = float(scaled[selected] / mass)
            screened = bool(ids[selected] is not None and suitable and conditional >= .80 and mass >= .60)
            record[f"{crop}_pred"] = ids[selected]
            record[f"{crop}_screened"] = screened
            record[f"{crop}_screened_energy"] = screened and energy <= CFG["energy_threshold"]
        rows.append(record)
    return rows


def summarize(rows):
    summary = {}
    originals = [r for r in rows if r["variant"] == "original"]
    pilot = [r for r in originals if r["group"] in compare.PILOT and r["label_id"] is not None]
    negatives = [r for r in originals if r["group"] in compare.NEGATIVES]
    for rule in ("screened", "screened_energy"):
        accepted = correct = 0
        for r in pilot:
            crop = compare.TARGETS[int(r["label_id"])][0]
            if r[f"{crop}_{rule}"]:
                accepted += 1
                correct += int(r[f"{crop}_pred"] == int(r["label_id"]))
        passed = Counter(r["group"] for r in negatives
                         if any(r[f"{c}_{rule}"] for c in compare.DECLARATIONS))
        stress = Counter(r["variant"] for r in rows if r["variant"] != "original"
                         and any(r[f"{c}_{rule}"] for c in compare.DECLARATIONS))
        summary[rule] = dict(pilot=len(pilot), accepted=accepted, correct=correct,
                             negatives=len(negatives), negatives_passed=sum(passed.values()),
                             negatives_passed_by_group=dict(passed), stress_passed=dict(stress))
    by_group = defaultdict(list)
    for r in originals:
        by_group[r["group"]].append(r["energy"])
    summary["energy_by_group"] = {g: dict(n=len(v), median=float(np.median(v)), min=float(min(v)),
                                          max=float(max(v)), below_threshold=int(sum(e <= CFG["energy_threshold"] for e in v)))
                                  for g, v in sorted(by_group.items())}
    return summary


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    names, crops = compare.labels_for("tiny")
    ids = [compare.target_id(n, c) for n, c in zip(names, crops)]
    opts = ort.SessionOptions()
    opts.intra_op_num_threads, opts.inter_op_num_threads = 2, 1
    session = ort.InferenceSession(compare.FILES["tiny"], sess_options=opts, providers=["CPUExecutionProvider"])
    result = dict(temperature_rule=TEMPERATURE, publisher_temperature=CFG["temperature"],
                  energy_threshold=CFG["energy_threshold"], splits={})
    for split in ("explore", "holdout"):
        rows = run(split, session, names, crops, ids)
        with (OUT / f"energy-{split}.csv").open("w", newline="", encoding="utf-8") as stream:
            writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
            writer.writeheader()
            writer.writerows(rows)
        result["splits"][split] = summarize(rows)
    (OUT / "energy_gate.json").write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
