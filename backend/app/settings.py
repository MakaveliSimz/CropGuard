import os
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DATA_DIR = Path(__file__).resolve().parents[1] / "data"
MODEL_DIR = Path(os.environ.get("CROPGUARD_MODEL_DIR", ROOT / "models" / "tinyvit"))
OVERPASS_URL = os.environ.get("CROPGUARD_OVERPASS_URL", "https://overpass-api.de/api/interpreter")
SUPPLIER_LOOKUPS = os.environ.get("CROPGUARD_SUPPLIER_LOOKUPS", "1") == "1"
MAX_UPLOAD_BYTES = 10 * 1024 * 1024
