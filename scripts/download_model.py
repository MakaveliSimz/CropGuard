"""Fetch the pinned KrishiLoop TinyViT ONNX model (11.5 MB) into models/tinyvit and verify it.

Only data files are fetched (ONNX weights + JSON config); no remote code is executed.
If the Phase 1B copy already exists locally it is copied instead of downloaded.
Usage: python scripts/download_model.py [--target DIR]
"""

import argparse
import hashlib
import json
import shutil
from pathlib import Path
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[1]
REPO = "ABRUBAB/krishiloop-agritriage-tinyvit"
REVISION = "88a71638403dc3bc850a37778f7ed1708801a12a"
FILES = json.loads((ROOT / "backend/data/model_checksums.json").read_text(encoding="utf-8"))
LOCAL = ROOT / "models/phase1b/tiny"


def sha256(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--target", type=Path, default=ROOT / "models/tinyvit")
    target = parser.parse_args().target
    target.mkdir(parents=True, exist_ok=True)
    for name, digest in FILES.items():
        destination = target / name
        if destination.exists() and sha256(destination) == digest:
            print(f"{name}: already present and verified")
            continue
        if (LOCAL / name).exists() and sha256(LOCAL / name) == digest:
            shutil.copyfile(LOCAL / name, destination)
            print(f"{name}: copied from {LOCAL}")
        else:
            url = f"https://huggingface.co/{REPO}/resolve/{REVISION}/{name}"
            print(f"{name}: downloading {url}")
            temp = destination.with_suffix(".part")
            with urlopen(Request(url, headers={"User-Agent": "CropGuard-setup"}), timeout=120) as response, \
                    temp.open("wb") as stream:
                shutil.copyfileobj(response, stream)
            if sha256(temp) != digest:
                temp.unlink()
                raise SystemExit(f"Checksum mismatch for {name}; file discarded.")
            temp.replace(destination)
        print(f"{name}: verified sha256 {digest[:12]}...")


if __name__ == "__main__":
    main()
