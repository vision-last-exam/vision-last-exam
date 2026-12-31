"""Frozen cross-view projection. No ground truth lookup and no access to model trials."""

import json, hashlib, importlib.util
from pathlib import Path
import numpy as np

here = Path(__file__).resolve().parent
script = here.parents[1] / "solution/recover.py"
assert (
    hashlib.sha256(script.read_bytes()).hexdigest()
    == "5ae4ae30946e621c77721688eed02d64f4661f0fdc6ab5b2870df395a17e8ddb"
)
assert (
    hashlib.sha256((here / "marks.json").read_bytes()).hexdigest()
    == "a44aaac73db9a8a3df298e8197ce3e70e011626e5e12fb7edde786990b0d5997"
)
spec = importlib.util.spec_from_file_location("recover", script)
r = importlib.util.module_from_spec(spec)
spec.loader.exec_module(r)


def fit(shadows, translation, verbose=False):
    # Translate all frozen B ground and lamp locations into the control's crop
    # coordinates. The centers of the shadows are marked in the control itself.
    delta = np.array(translation)
    v = r.solve(
        gb=r.groundB + delta,
        fb=r.feetB + delta,
        hb=r.headsB + delta,
        sb=np.asarray(shadows, float),
        verbose=verbose,
    )
    spring, late = r.dates(v[2:6])
    return dict(
        az_deg=round(float(v[0]), 3),
        el_deg=round(float(v[1]), 3),
        spring=spring,
        late_summer=late,
        choice=late,
    )


marks = json.loads((here / "marks.json").read_text())
results = {}
for stem, row in marks.items():
    print(stem)
    shift = row["translation_from_frozen"]
    cases = {
        "manual": fit(row["shadow_centers"], shift, True),
        "manual_no_registration": fit(row["shadow_centers"], [0, 0]),
    }
    for level, shadows in row["ellipse_probes"].items():
        cases["ellipse_" + level] = fit(shadows, shift)
    results[stem] = cases
(here / "predictions.json").write_text(json.dumps(results, indent=2) + "\n")
