"""Apply the same thickness gauge only to off-grid exposures."""
import sys
from pathlib import Path

import numpy as np

root = Path(sys.argv[1])
sys.path.insert(0, str(root/'solution'))
from weave import stream, section, fell

for file in sorted(Path(sys.argv[2]).glob('?.h264')):
    rows = []
    for i, image in enumerate(stream(file)):
        if i in (0, 29):
            continue
        shape = fell(image)
        pair = section(image, shape) if shape else None
        if pair is not None:
            rows.append(pair[0])
    print(file.stem, len(rows), *(np.round(np.quantile(rows, [.25,.5,.75]),4) if rows else ['covered']))
