"""Extract small tree previews from the MIT-licensed Voxstrata test fixtures.

Run with uv run --with pyarrow scripts/domain_previews.py ../voxstrata/testdata.
"""

import json
import sys
from pathlib import Path

from voxstrata_models.domain_library import CUBE, TREES, arrow_segments

if __name__ == "__main__":
    root = Path(sys.argv[1])
    target = (
        Path(__file__).resolve().parents[1]
        / "src/voxstrata_models/data/domain_previews.json"
    )
    path = root / "vessels" / CUBE
    previews = {
        CUBE: {
            tag: arrow_segments(path / "graphs" / f"{tag}.arrow").tolist()
            for tag in TREES
        }
    }
    target.write_text(json.dumps(previews, separators=(",", ":")) + "\n")
