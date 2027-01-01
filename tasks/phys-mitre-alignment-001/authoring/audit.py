"""Validate the frozen trial and reconstruct the sensor records in a fresh directory."""

import hashlib, json, shutil, sys, subprocess
from pathlib import Path
import numpy as np

if not __debug__:
    raise RuntimeError("Verification requires Python assertions")
for manifest in ["frozen.sha256", "submission.sha256"]:
    for row in Path(manifest).read_text().splitlines():
        digest, rel = row.split(None, 1)
        assert hashlib.sha256(Path(rel).read_bytes()).hexdigest() == digest, rel

work = Path("generation")
(work / "public").mkdir(parents=True)
shutil.copy("source.json", work)
subprocess.run([sys.executable, "../generate.py"], cwd=work, check=True)
for file in ["key.json", "public/survey.json"]:
    here = json.loads(Path(file).read_text())
    there = json.loads((work / file).read_text())
    assert here.keys() == there.keys()
    for k in here:
        if file == "key.json":
            np.testing.assert_allclose(here[k], there[k], rtol=0, atol=1e-12)
        else:
            for field in ("K", "T", "size"):
                np.testing.assert_allclose(
                    here[k][field], there[k][field], rtol=0, atol=1e-8
                )
print("Frozen files match. Source replay passed.")
