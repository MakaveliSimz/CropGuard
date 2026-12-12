"""Phase 2: add approximate town-centre anchors for the Zimbabwe and Zambia pilot contexts.

Reuses the Phase 1B NASA POWER retrieval/validation code unchanged (same parameters,
1991-2020 baseline, completeness and fill-value checks). Writes to data/processed/phase2 so
the Phase 1B outputs stay untouched. Add --fetch to retrieve missing raw responses.
"""

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "experiments/phase1b"))
import climate  # noqa: E402

climate.OUT = ROOT / "data/processed/phase2"
climate.POINTS = (
    ("Zimbabwe", "Harare", -17.83, 31.05),
    ("Zimbabwe", "Bulawayo", -20.15, 28.58),
    ("Zimbabwe", "Mutare", -18.97, 32.67),
    ("Zimbabwe", "Masvingo", -20.07, 30.83),
    ("Zambia", "Lusaka", -15.42, 28.28),
    ("Zambia", "Chipata", -13.64, 32.65),
    ("Zambia", "Kasama", -10.21, 31.18),
)

if __name__ == "__main__":
    climate.main()
