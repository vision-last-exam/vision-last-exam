"""Recheck the recorded submission and alternative, without editing either."""

import hashlib
import json
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
TASK = HERE.parents[1]
sys.path.insert(0, str(TASK / "tests"))
from evaluate import grade, parse


def main():
    ref = parse((TASK / "tests/gt.json").read_text())
    trace = json.loads((HERE / "trial.json").read_text())
    text = (HERE / "answer.json").read_text()
    assert (
        hashlib.sha256(text.encode()).hexdigest()
        == trace["submission/answer.json"]
        == trace["replay/answer.json"]
    )
    score = grade(text, ref)
    assert score == trace["score"] == trace["replayed_score"]
    actual = json.loads(text)
    metrics = {}
    for k, series in actual.items():
        delta = np.asarray(series) - np.asarray(ref[k], dtype=float)
        mm = score["metrics"][k]
        for j, label in enumerate(["clear", "black"]):
            if mm[label]["pass"]:
                continue
            err = delta[:, j]
            one_out = (abs(err).sum() - abs(err)) / (len(err) - 1)
            metrics[k + "-" + label] = {
                "count": len(err),
                "mae": mm[label]["mae_deg"],
                "signed_mean": float(err.mean()),
                "negative": int((err < 0).sum()),
                "leave_one_out_mae": [float(one_out.min()), float(one_out.max())],
            }
    print(
        json.dumps({"reward": score["reward"], "failing_channels": metrics}, indent=2)
    )
    if len(sys.argv) > 1:
        alt = Path(sys.argv[1])
        assert not alt.exists(), "Use a new file path"
        body = (HERE / "solve.py").read_text()
        target = "    blend = .53*P[:,0]+.20*regular[:,0]+.17*alternative[:,0]+.10*rigid[:,0]"
        assert body.count(target) == 1
        alt.write_text(body.replace(target, "    blend = alternative[:,0].copy()"))


if __name__ == "__main__":
    main()
