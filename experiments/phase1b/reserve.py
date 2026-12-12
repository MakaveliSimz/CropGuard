"""Reserve new photos without running a model or inspecting predictions."""

import hashlib
import json
from pathlib import Path
from urllib.request import urlopen

from PIL import Image, ImageOps
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "phase1"))
from fetch_images import PHOTOS, ROOT, github_url, index, sample_paths

DEST = ROOT.parent / "phase1b/holdout"


def fingerprint(image_path):
    with Image.open(image_path) as image:
        image = ImageOps.exif_transpose(image).convert("L").resize((9, 8), Image.Resampling.LANCZOS)
        pixels = list(image.get_flattened_data())
    return sum(
        (pixels[y * 9 + x] > pixels[y * 9 + x + 1]) << (y * 8 + x)
        for y in range(8) for x in range(8)
    )


def main():
    DEST.mkdir(parents=True, exist_ok=True)
    manifest = DEST / "manifest.json"
    if manifest.exists():
        raise SystemExit(f"Holdout already frozen at {manifest}")
    prior = json.loads((ROOT / "images.json").read_text(encoding="utf-8"))
    hashes = {row["sha256"] for row in prior}
    fingerprints = {fingerprint(ROOT / row["file"]) for row in prior}
    rows = []

    def add(url, group, label, source_label):
        name = hashlib.sha256(url.encode()).hexdigest()[:20] + ".image"
        path = DEST / name
        if not path.exists():
            with urlopen(url, timeout=30) as response:
                payload = response.read(5_000_001)
            if len(payload) > 5_000_000:
                raise ValueError(f"Image exceeds cap: {url}")
            path.write_bytes(payload)
        checksum = hashlib.sha256(path.read_bytes()).hexdigest()
        fp = fingerprint(path)
        if checksum in hashes or any((fp ^ other).bit_count() <= 4 for other in fingerprints):
            return False
        hashes.add(checksum)
        fingerprints.add(fp)
        rows.append(dict(file=name, sha256=checksum, url=url, group=group,
                         label_id=label, source_label=source_label))
        return True

    plantdoc = index("plantdoc-tree")
    for folder, (group, label, _) in PHOTOS.items():
        paths = sample_paths(plantdoc, f"train/{folder}", 5000)
        paths.sort(key=lambda path: hashlib.sha256(f"cropguard-1b:{path}".encode()).digest())
        count = 0
        for path in paths:
            url = github_url("pratikkayal/PlantDoc-Dataset", plantdoc, path)
            count += add(url, group, label, folder)
            if count == 5:
                break
        if count != 5:
            raise ValueError(f"Could not reserve five images for {folder}")
    rice = index("rice-tree")
    for folder in ("Bacterial leaf blight", "Brown spot", "Leaf smut"):
        paths = sample_paths(rice, f"DATASET/{folder}", 100)
        count = 0
        for path in paths[8:]:
            url = github_url("Tanwar-12/DETECTING-RICE-LEAF-DISEASES", rice, path)
            count += add(url, "unseen_crop", None, f"Rice / {folder}")
            if count == 2:
                break
        if count != 2:
            raise ValueError(f"Insufficient new rice controls for {folder}")
    photos = index("photo-tree")
    for name in ("brick.png", "grass.png", "gravel.png", "horse.png", "moon.png", "page.png"):
        url = github_url("scikit-image/scikit-image", photos, f"skimage/data/{name}")
        add(url, "unrelated", None, name)
    manifest.write_text(json.dumps(rows, indent=2) + "\n", encoding="utf-8")
    print(f"Reserved {len(rows)} photos. SHA-256 {hashlib.sha256(manifest.read_bytes()).hexdigest()}")


if __name__ == "__main__":
    main()
