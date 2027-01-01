"""Exercise the real JSON parser and the exact inclusive matching boundaries."""
import importlib.util
import json
import tempfile
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("evaluate", ROOT / "tests/evaluate.py")
ev = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ev)
gt = json.loads((ROOT / "tests/gt.json").read_text())
counts = ev.read_mask("counts", gt["cells"])
truth = ev.read_mask("trees", gt["returns"])
assert counts.sum() == len(truth) and counts.min() == 1
pred = truth[np.cumsum(counts, dtype="i8") - counts]
key = pred.tobytes().hex()
n = gt["trees"]


def check(actual, want):
    (ev.wd / "answer.json").write_bytes(actual)
    ev.main()
    data = json.loads((ev.logs / "report.json").read_text())
    assert data["reward"] == want, data
    return data["metrics"]


def encode(s):
    return json.dumps({"labels": s}).encode()


with tempfile.TemporaryDirectory() as work:
    ev.wd = ev.logs = Path(work)
    first = check(encode(key), 1)
    assert first["matched_trees"] == 115
    assert first == check(encode(key.upper()), 1)
    assert first == check(encode((116 - pred).tobytes().hex()), 1)
    for invalid in [
        encode(s + key[2:]) for s in ["00", "74", "ff", "x1", "  ", "0", "010"]
    ] + [
        encode(key.replace("0", "g", 1)),
        encode(np.where(pred == 1, 2, pred).tobytes().hex()),
        encode(key)[:-1] + b',"labels": "01"}',
        encode(key)[:-1] + b',"extra": 0}',
        encode(key)[:-1] + b',"extra": NaN}',
        encode(key) + b" " * (8388609 - len(encode(key))),
        b'{"labels":"\xff"}',
    ]:
        assert "error" in check(invalid, 0)

# Identical support per tree. Switch one third of each affected label with
# the next affected label, then switch an extra point for a strict miss.
def synthetic(affected, swapped):
    r = np.repeat(np.arange(1, n + 1, dtype="u1"), 6)
    ev.read_mask = lambda key, length: r if key == "trees" else np.ones_like(r)
    p = r.copy().reshape(n, 6)
    p[:affected, :swapped] = np.roll(p[:affected, :swapped], 1, axis=0)
    ok, info = ev.score({"labels": p.tobytes().hex()}, dict(gt, cells=len(r), returns=len(r)))
    return ok, info["matched_trees"]


assert synthetic(115, 2) == (True, 115)
assert synthetic(5, 3) == (True, 110)
assert synthetic(6, 3) == (False, 109)
assert synthetic(115, 3) == (False, 0)
print("Boundary tests passed")
