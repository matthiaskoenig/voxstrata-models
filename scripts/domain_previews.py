"""Extract small tree previews from the MIT-licensed Voxstrata test fixtures.

Run with uv run --with pyarrow scripts/domain_previews.py ../voxstrata/testdata.
"""

import json
import sys
from pathlib import Path

from voxstrata_models.domain_library import arrow_segments

if __name__ == "__main__":
    root = Path(sys.argv[1])
    target = (
        Path(__file__).resolve().parents[1]
        / "src/voxstrata_models/data/domain_previews.json"
    )
    previews = {
        path.name: {
            tag: arrow_segments(path / "graphs" / f"{tag}.arrow").tolist()
            for tag in "APVB"
        }
        for path in (
            root / "vessels/Cube_quad_10",
            root / "studies/vessels/Rectangle_quad_10",
        )
    }
    target.write_text(json.dumps(previews, separators=(",", ":")) + "\n")
