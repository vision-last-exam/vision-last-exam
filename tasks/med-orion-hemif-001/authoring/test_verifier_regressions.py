#!/usr/bin/env python3
"""Verifier boundary and schema regression tests for `med-orion-hemif-001`."""
from __future__ import annotations

import copy
import json
import math
import pathlib
import subprocess
import sys
import tempfile

TASK_ROOT = pathlib.Path(__file__).resolve().parent.parent
EVAL_PY = TASK_ROOT / "tests" / "evaluate.py"
GT = json.loads((TASK_ROOT / "tests" / "ground_truth.json").read_text(encoding="utf-8"))


def run_eval(raw_text: str | None, tmp: pathlib.Path, symlink: bool = False) -> tuple[int, dict]:
    ans = tmp / "answer.json"
    rew = tmp / "reward.txt"
    rep = tmp / "report.json"
    if ans.exists() or ans.is_symlink():
        ans.unlink()
    if symlink:
        target = tmp / "real.json"
        target.write_text(raw_text or "{}", encoding="utf-8")
        ans.symlink_to(target)
    elif raw_text is not None:
        ans.write_text(raw_text, encoding="utf-8")
    p = subprocess.run([sys.executable, "-I", str(EVAL_PY), str(ans), str(rew), str(rep)], check=True)
    assert p.returncode == 0
    return int(rew.read_text(encoding="utf-8").strip()), json.loads(rep.read_text(encoding="utf-8"))


def exact_payload() -> dict:
    return {
        "alignments": {
            mid: {
                "he_id": e["he_id"],
                "center": list(e["center"]),
                "flip": bool(e["flip"]),
                "angle_deg": float(e["angle_deg"]),
            }
            for mid, e in GT["alignments"].items()
        }
    }


def main() -> None:
    with tempfile.TemporaryDirectory() as td:
        tmp = pathlib.Path(td)

        # 1. Exact GT -> reward 1
        r, rep = run_eval(json.dumps(exact_payload()), tmp)
        assert r == 1 and rep["joint_correct"] == 16

        # 2. Boundary inclusive: exactly +18.0 px and +15.0 deg -> reward 1
        p = exact_payload()
        e0 = p["alignments"]["mif_01"]
        e0["center"] = [e0["center"][0] + 18.0, e0["center"][1]]
        e0["angle_deg"] = (e0["angle_deg"] + 15.0) % 360.0
        r, _ = run_eval(json.dumps(p), tmp)
        assert r == 1

        # 3. Circular wrap boundary: 0.0 vs 359.5 deg
        p = exact_payload()
        e0 = p["alignments"]["mif_01"]
        e0["angle_deg"] = (e0["angle_deg"] - 14.99) % 360.0
        r, _ = run_eval(json.dumps(p), tmp)
        assert r == 1

        # 4. Just outside position tol (18.01 px) -> reward 0
        p = exact_payload()
        p["alignments"]["mif_01"]["center"][0] += 18.01
        r, rep = run_eval(json.dumps(p), tmp)
        assert r == 0 and rep["valid"] is True and rep["joint_correct"] == 15

        # 5. Just outside angle tol (15.01 deg) -> reward 0
        p = exact_payload()
        p["alignments"]["mif_01"]["angle_deg"] = (p["alignments"]["mif_01"]["angle_deg"] + 15.01) % 360.0
        r, rep = run_eval(json.dumps(p), tmp)
        assert r == 0 and rep["valid"] is True and rep["joint_correct"] == 15

        # 6. Wrong flip on 1 item -> reward 0
        p = exact_payload()
        p["alignments"]["mif_02"]["flip"] = not p["alignments"]["mif_02"]["flip"]
        r, rep = run_eval(json.dumps(p), tmp)
        assert r == 0 and rep["joint_correct"] == 15

        # 7. Duplicate he_id -> invalid, reward 0
        p = exact_payload()
        p["alignments"]["mif_02"]["he_id"] = p["alignments"]["mif_01"]["he_id"]
        r, rep = run_eval(json.dumps(p), tmp)
        assert r == 0 and rep["valid"] is False

        # 8. Missing key -> invalid
        p = exact_payload()
        del p["alignments"]["mif_16"]
        r, rep = run_eval(json.dumps(p), tmp)
        assert r == 0 and rep["valid"] is False

        # 9. Extra root key -> invalid
        p = exact_payload()
        p["extra"] = 1
        r, rep = run_eval(json.dumps(p), tmp)
        assert r == 0 and rep["valid"] is False

        # 10. Bool as number in center -> invalid
        p = exact_payload()
        p["alignments"]["mif_01"]["center"] = [True, 100.0]
        r, rep = run_eval(json.dumps(p), tmp)
        assert r == 0 and rep["valid"] is False

        # 11. Int as bool in flip -> invalid
        p = exact_payload()
        p["alignments"]["mif_01"]["flip"] = 1
        r, rep = run_eval(json.dumps(p), tmp)
        assert r == 0 and rep["valid"] is False

        # 12. angle_deg == 360.0 -> invalid ([0, 360))
        p = exact_payload()
        p["alignments"]["mif_01"]["angle_deg"] = 360.0
        r, rep = run_eval(json.dumps(p), tmp)
        assert r == 0 and rep["valid"] is False

        # 13. NaN constant -> invalid
        raw_nan = json.dumps(exact_payload()).replace("120", "NaN", 1)
        if "NaN" not in raw_nan:
            raw_nan = '{"alignments": {"mif_01": {"he_id": "he_01", "center": [NaN, 10], "flip": false, "angle_deg": 0}}}'
        r, rep = run_eval(raw_nan, tmp)
        assert r == 0 and rep["valid"] is False

        # 14. Duplicate JSON key -> invalid
        raw_dup = '{"alignments": {}, "alignments": {}}'
        r, rep = run_eval(raw_dup, tmp)
        assert r == 0 and rep["valid"] is False

        # 15. Symlink submission -> invalid
        r, rep = run_eval(json.dumps(exact_payload()), tmp, symlink=True)
        assert r == 0 and rep["valid"] is False

        # 16. Missing file -> invalid, exit 0
        r, rep = run_eval(None, tmp)
        assert r == 0 and rep["valid"] is False

    print("ALL 16/16 VERIFIER REGRESSION TESTS PASSED!")


if __name__ == "__main__":
    main()
