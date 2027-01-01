#!/usr/bin/env bash
set -euo pipefail
cd "${VLE_WORKSPACE_DIR:-/workspace}"
"${VLE_PYTHON:-python3}" - <<'PY'
from PIL import Image, ImageDraw

# The two lists for each recording contain the four fixes and nine measured samples.
records = {"walk_a": [[[745, 476], [687, 747], [372, 474], [751, 340]], [[722, 332], [716, 506], [698, 710], [546, 739], [393, 748], [375, 605], [366, 404], [348, 312], [597, 332]]], "walk_b": [[[549, 559], [196, 422], [637, 440], [601, 733]], [[400, 395], [284, 595], [212, 477], [234, 463], [444, 631], [662, 471], [531, 416], [464, 503], [466, 702]]]}
palette = [(254,146,39), (253,253,40), (145,253,37), (39,254,38), (39,253,147),
           (39,253,254), (38,145,253), (40,39,253), (147,38,253)]
for name, (fixes, points) in records.items():
    image = Image.new("RGB", (1024, 1024), "white")
    path = dict(zip([0,83,166,249], fixes))
    path.update(zip(range(25,250,25), points))
    draw = ImageDraw.Draw(image)
    draw.line([tuple(path[t]) for t in sorted(path)], fill=(65,65,65), width=2)
    for (x,y), color in zip(points, palette):
        draw.ellipse((x-7,y-7,x+7,y+7), fill=color)
    image.save(name + ".png")
PY
