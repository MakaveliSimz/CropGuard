"""Fetch the small Phase 1 sample using the saved source indexes."""

import hashlib
import json
from pathlib import Path
from urllib.parse import quote, unquote
from urllib.request import urlopen

ROOT = Path(__file__).resolve().parents[2] / "data/raw/phase1"
PHOTOS = {
    "Corn Gray leaf spot": ("pilot_diseased", 7, 4),
    "Tomato Early blight leaf": ("pilot_diseased", 29, 8),
    "Tomato leaf late blight": ("pilot_diseased", 30, 8),
    "Tomato leaf": ("pilot_healthy", 37, 8),
    "Potato leaf early blight": ("outside_pilot", 20, 4),
    "Soyabean leaf": ("outside_pilot", 24, 4),
}


def index(name):
    return json.loads((ROOT / f"{name}.json").read_text(encoding="utf-8"))


def sample_paths(tree, folder, limit):
    paths = sorted(
        item["path"]
        for item in tree["tree"]
        if item["type"] == "blob"
        and item["path"].startswith(folder + "/")
        and Path(item["path"]).suffix.lower() in {".jpg", ".jpeg", ".png"}
    )
    return paths[:limit]


def github_url(repo, tree, path):
    return f"https://raw.githubusercontent.com/{repo}/{tree['sha']}/{quote(path)}"


def selections():
    plantdoc = index("plantdoc-tree")
    for folder, (group, label, limit) in PHOTOS.items():
        for path in sample_paths(plantdoc, f"test/{folder}", limit):
            yield group, label, folder, github_url("pratikkayal/PlantDoc-Dataset", plantdoc, path)
    # Distinct filename stems reduce the chance of selecting copies of one leaf.
    stems = set()
    for item in index("maize-index"):
        stem = item["name"].split("___")[-1].split(" copy")[0]
        if stem not in stems:
            stems.add(stem)
            yield "lab_control", 10, "PlantVillage healthy maize", item["download_url"]
        if len(stems) == 6:
            break
    rice = index("rice-tree")
    for folder in ("Bacterial leaf blight", "Brown spot", "Leaf smut"):
        for path in sample_paths(rice, f"DATASET/{folder}", 2):
            yield "unseen_crop", None, f"Rice / {folder}", github_url(
                "Tanwar-12/DETECTING-RICE-LEAF-DISEASES", rice, path
            )
    photos = index("photo-tree")
    for name in ("astronaut.png", "camera.png", "coffee.png", "chelsea.png", "rocket.jpg", "coins.png"):
        yield "unrelated", None, name, github_url(
            "scikit-image/scikit-image", photos, f"skimage/data/{name}"
        )
    # Match full frames to externally supplied crops by file name. Keep this
    # paired sample separate so it cannot inflate the cropped sample size.
    frames = index("full-tree")
    by_stem = {
        Path(path).stem.casefold(): path
        for path in sample_paths(frames, "TEST", 1000)
    }
    for folder, (group, label, limit) in PHOTOS.items():
        if group == "outside_pilot":
            continue
        for path in sample_paths(plantdoc, f"test/{folder}", limit):
            stem = Path(path).stem.removesuffix(".JPG").casefold()
            if stem in by_stem:
                frame = by_stem[stem]
                yield "full_frame", label, folder, github_url(
                    "pratikkayal/PlantDoc-Object-Detection-Dataset", frames, frame
                )
    # Labels checked against the matching Pascal VOC XML annotations.
    for filename, label, source_label, group in (
        ("late_blight_tomato_leaf_spore1x1200.jpg", 30, "Tomato leaf late blight", "full_frame"),
        ("20090710-lateblight.jpg", 21, "Potato leaf late blight", "full_frame_outside"),
        ("LateBlight04.jpg", 21, "Potato leaf late blight", "full_frame_outside"),
        ("early-blight-septoria-ls-fig-3.jpg", 32, "Tomato Septoria leaf spot", "full_frame_outside"),
    ):
        yield group, label, source_label, github_url(
            "pratikkayal/PlantDoc-Object-Detection-Dataset", frames, f"TEST/{filename}"
        )


def main():
    (ROOT / "images").mkdir(exist_ok=True)
    manifest = []
    for number, (group, label, source_label, url) in enumerate(selections(), 1):
        relative = f"images/{number:03d}{Path(unquote(url)).suffix.lower()}"
        destination = ROOT / relative
        if not destination.exists():
            with urlopen(url, timeout=30) as response:
                data = response.read(5_000_001)
            if len(data) > 5_000_000:
                raise ValueError(f"Sample exceeds size cap: {url}")
            destination.write_bytes(data)
        manifest.append(dict(
            file=relative, group=group, label_id=label, source_label=source_label, url=url,
            sha256=hashlib.sha256(destination.read_bytes()).hexdigest(),
        ))
    (ROOT / "images.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    print(f"Saved {len(manifest)} sample records")


if __name__ == "__main__":
    main()
