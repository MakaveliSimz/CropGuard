"""Join exploratory / holdout outcomes with the separate crop-ID probe."""

import csv
import json
from collections import Counter

from compare import DECLARATIONS, FILES, NEGATIVES, OUT, PILOT, TARGETS, read


def load(split, model):
    with (OUT / f"{split}-{model}.csv").open(newline="", encoding="utf-8") as stream:
        return list(csv.DictReader(stream))


def identity(row):
    return row["file"], row["variant"]


def checked(row, column):
    return row[column] == "True"


def correct(row, column):
    return row[column] == row["label_id"]


def grouped_count(rows, predicate):
    return dict(Counter(row["group"] for row in rows if predicate(row)))


def main():
    summaries = []
    for split in ("explore", "holdout"):
        crop_rows = {identity(row): row for row in load(split, "crop")}
        for model in FILES:
            rows = load(split, model)
            original = [row for row in rows if row["variant"] == "original"]
            pilot = [row for row in original if row["group"] in PILOT]
            negatives = [row for row in original if row["group"] in NEGATIVES]
            for row in pilot:
                row["crop"] = TARGETS[int(row["label_id"])][0]
                row["wrong_crop"] = "tomato" if row["crop"] == "maize" else "maize"
            metadata = read(OUT / f"{split}-{model}.json")
            summary = dict(model=model, split=split, pilot=len(pilot),
                           originals=len(original), resources=metadata["resources"],
                           quality=dict(Counter((row["variant"], row["quality"]) for row in rows)))
            summary["quality"] = {f"{v}:{q}": n for (v, q), n in summary["quality"].items()}
            if model == "crop":
                summary["maize_agreed"] = sum(match_maize(row, crop_rows) for row in pilot if row["crop"] == "maize")
                summary["negatives_called_maize"] = grouped_count(
                    negatives, lambda row: match_maize(row, crop_rows)
                )
            elif model == "field":
                status = Counter()
                for row in pilot:
                    expected = "healthy" if row["group"] == "pilot_healthy" else "diseased"
                    status[f"{expected}_total"] += 1
                    status[f"{expected}_correct"] += row["top"] == expected
                summary["binary"] = dict(status)
                summary["negative_high_score"] = grouped_count(
                    negatives, lambda row: float(row["raw_score"]) >= .80
                )
            else:
                summary.update(
                    label_support=metadata["unscaled"]["n"], temperature=metadata["temperature"],
                    calibration_raw=metadata["unscaled"], calibration_scaled=metadata["scaled"],
                    by_label={label_id: [
                        sum(row["label_id"] == str(label_id) and correct(row, "top_id") for row in pilot),
                        sum(row["label_id"] == str(label_id) for row in pilot),
                    ] for label_id in TARGETS},
                    raw_correct=sum(correct(row, "top_id") for row in pilot),
                    raw_wrong_crop=sum(row["top_crop"] != row["crop"] for row in pilot),
                    forced_correct=sum(correct(row, f'{row["crop"]}_id') for row in pilot),
                    forced_pass=sum(checked(row, f'{row["crop"]}_forced_pass') for row in pilot),
                    unconditioned_pass=sum(checked(row, "unconditioned_pass") for row in pilot),
                    unconditioned_correct=sum(checked(row, "unconditioned_pass") and correct(row, "top_id")
                                              for row in pilot),
                    screened_pass=sum(checked(row, f'{row["crop"]}_screened_pass') for row in pilot),
                    screened_correct=sum(checked(row, f'{row["crop"]}_screened_pass')
                                         and correct(row, f'{row["crop"]}_id') for row in pilot),
                    wrong_declaration_pass=sum(checked(row, f'{row["wrong_crop"]}_screened_pass') for row in pilot),
                    negative_unconditioned=grouped_count(negatives, lambda row: checked(row, "unconditioned_pass")),
                    negative_forced=grouped_count(negatives, lambda row: any(
                        checked(row, f"{crop}_forced_pass") for crop in DECLARATIONS)),
                    negative_screened=grouped_count(negatives, lambda row: any(
                        checked(row, f"{crop}_screened_pass") for crop in DECLARATIONS)),
                    maize_with_separate_gate=sum(checked(row, "maize_screened_pass")
                                                 and match_maize(row, crop_rows)
                                                 for row in pilot if row["crop"] == "maize"),
                    negatives_with_maize_gate=grouped_count(negatives, lambda row:
                        checked(row, "maize_screened_pass") and match_maize(row, crop_rows)),
                    lab_control_correct=sum(row["group"] == "lab_control" and correct(row, "top_id")
                                            for row in original),
                )
            summaries.append(summary)
    (OUT / "comparison.json").write_text(json.dumps(summaries, indent=2) + "\n", encoding="utf-8")


def match_maize(row, crop_rows):
    result = crop_rows[identity(row)]
    return result["top"] == "maize" and float(result["raw_score"]) >= .60


if __name__ == "__main__":
    main()
