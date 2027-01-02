"""Inspect the flanks using the published pixels and the microscope operator's strokes."""
import json
import sys
from pathlib import Path

import cv2 as cv
import numpy as np

root = Path(__file__).resolve().parent
dest = Path(sys.argv[1])
dest.mkdir(exist_ok=True, parents=True)
records = json.loads((root / "source.json").read_text())["records"]
for name, info in records.items():
    folder = "examples" if name.startswith("R") else "specimens"
    im = cv.imread(str(root.parent / "environment/assets" / folder / (name + ".jpg")))
    overlay = im.copy()
    mask = cv.imread(str(root / "marks" / (name + ".png")), 0)
    overlay[mask > 0] = (10, 238, 12)
    line = f'{name}   {info["max_width_001mm"]/100:.2f} mm   {info["area_001mm2"]/100:.2f} mm^2'
    cv.putText(overlay, line, (18, 623), 0, .85, (0, 0, 0), 5, cv.LINE_AA)
    cv.putText(overlay, line, (18, 623), 0, .85, (255, 255, 255), 2, cv.LINE_AA)
    assert cv.imwrite(str(dest / (name + ".jpg")), np.hstack([im, overlay]))
