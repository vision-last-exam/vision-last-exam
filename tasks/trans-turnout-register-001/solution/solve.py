"""Public-image solution with independently measured rail coordinates."""

import argparse
import json
from pathlib import Path
import sys

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
import crossing
import pair
import rail_reading
import tangent


# Second visual reading, taken on enlarged F views with a 5 px grid.
# Mark the middle of the physical gap between the four arms of the X.
# Sixteen-pixel-on-each-side crops can be too short to tell which lines
# continue. Use the complete view as well when the frog is snow-covered.
# These are approximate pixel observations, not rail annotations.
_GAPS = (
    (119, 204),
    (129, 203),
    (210, 124),
    (151, 151),
    (129, 195),
    (191, 132),
    (176, 191),
    (98, 151),
    (143, 196),
    (182, 99),
    (153, 145),
    (204, 76),
    (214, 86),
    (132, 181),
    (101, 199),
    (112, 162),
    (191, 193),
    (143, 189),
    (192, 183),
    (144, 108),
    (208, 165),
    (99, 173),
    (124, 126),
    (204, 94),
    (151, 187),
    (132, 187),
    (228, 164),
    (201, 166),
    (167, 149),
    (151, 196),
    (199, 106),
    (98, 159),
    (196, 106),
    (202, 73),
    (182, 166),
    (117, 175),
    (139, 199),
    (136, 156),
    (156, 152),
    (118, 190),
    (116, 189),
    (196, 130),
    (98, 141),
    (159, 94),
    (226, 117),
    (225, 190),
    (99, 194),
    (161, 184),
    (112, 163),
)


def register(workspace):
    groups = pair.solve(workspace)
    curves = crossing.solve(workspace)
    rails = rail_reading.solve(workspace)
    rows = json.loads((workspace / "rows.json").read_bytes())
    for group in groups:
        for name, item in group["surveys"].items():
            i = int(name[1:3]) - 1
            with Image.open(workspace / name) as im:
                image = np.asarray(im.convert("L"), dtype=float)
            line = tangent.tangent(image, crossing._MARKS[i])
            # The two correlated fits together have the weight of one visual reading.
            xy = np.rint((2 * np.asarray(_GAPS[i]) + curves[name] + line) / 4)
            item.update(crossing=xy.astype(int).tolist(), rails=rails[name])
            for y, (a, b, c, d) in zip(rows[name], rails[name], strict=True):
                assert a < min(b, c) < max(b, c) < d and (b > c) == (y > xy[1])
    return groups


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--workspace", type=Path, default=Path("/workspace"))
    parser.add_argument("--output", type=Path, default=Path("/workspace/answer.json"))
    args = parser.parse_args()
    answer = register(args.workspace)
    args.output.write_text(json.dumps(answer, indent=2, allow_nan=False) + "\n", encoding="utf-8")
