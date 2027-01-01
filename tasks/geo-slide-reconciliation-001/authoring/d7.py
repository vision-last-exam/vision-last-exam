"""Compare both same-design velocity traces for film 10, with free time and gain."""

import sys
from pathlib import Path
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "solution"))
from infer import read, measure, motion
from build import readxlsx

t = dict(readxlsx(Path(sys.argv[1]) / "Dataset S1.xlsx"))[
    "Velocity magnitude at t=0.2 s"
]
assert t[1]["M"] == "D7-1" and t[1]["N"] == "D7-2"
q, g, x = read(Path(__file__).resolve().parents[1] / "environment/assets")
g[0] = [float(row.get("M", np.nan)) for row in t[2:]]
g[1] = [float(row.get("N", np.nan)) for row in t[2:]]
for w in (15, 19, 23, 27):
    v = motion(x, w)
    for band in (3, 8, 13, 22):
        a = measure(q, g, v, band, 4, "none", True)[9, :, :2]
        print(w, band, a.min(0), 158 + 4 * a.argmin(0))
