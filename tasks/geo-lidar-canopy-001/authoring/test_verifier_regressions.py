#!/usr/bin/env python3
"""Unit and boundary regression test suite for `geo-lidar-canopy-001` verifier (`tests/evaluate.py`)."""
from __future__ import annotations

import copy
import json
import os
import pathlib
import subprocess
import sys
import tempfile

TASK_ROOT = pathlib.Path(__file__).resolve().parent.parent
EVAL_PY = TASK_ROOT / "tests" / "evaluate.py"
GT_PATH = TASK_ROOT / "tests" / "ground_truth.json"


def run_eval(raw_bytes: bytes | None = None, make_symlink: bool = False) -> tuple[int, dict]:
    base_tmp = os.environ.get("TMPDIR", None)
    with tempfile.TemporaryDirectory(dir=base_tmp) as td:
        tdp = pathlib.Path(td)
        ans = tdp / "answer.json"
        rew = tdp / "reward.txt"
        rep = tdp / "report.json"
        if make_symlink:
            target = tdp / "real.json"
            target.write_bytes(raw_bytes or b"{}")
            ans.symlink_to(target)
        elif raw_bytes is not None:
            ans.write_bytes(raw_bytes)
        res = subprocess.run(
            [sys.executable, "-I", str(EVAL_PY), str(ans), str(rew), str(rep)],
            capture_output=True,
            text=True,
            check=False,
        )
        assert res.returncode == 0, f"Verifier crashed: {res.stderr}"
        r_val = int(rew.read_text(encoding="utf-8").strip())
        rep_js = json.loads(rep.read_text(encoding="utf-8"))
        return r_val, rep_js


def main() -> None:
    gt = json.loads(GT_PATH.read_text(encoding="utf-8"))
    base = {
        "alignments": {
            lid: {
                "optical_id": e["optical_id"],
                "center": list(e["center"]),
                "flip": bool(e["flip"]),
                "angle_deg": float(e["angle_deg"]),
            }
            for lid, e in gt["alignments"].items()
        }
    }
    first_lid = sorted(base["alignments"].keys())[0]
    second_lid = sorted(base["alignments"].keys())[1]

    # 1. Exact GT -> reward 1
    r, rep = run_eval(json.dumps(base).encode())
    assert r == 1 and rep["joint_correct"] == 16, f"T1 failed: {r} {rep}"

    # 2. Inclusive position tolerance boundary (exact +18.0 px) -> reward 1
    t2 = copy.deepcopy(base)
    cx0, cy0 = t2["alignments"][first_lid]["center"]
    t2["alignments"][first_lid]["center"] = [cx0 + 18.0, cy0]
    r, _ = run_eval(json.dumps(t2).encode())
    assert r == 1, "T2 exact +18.0 px boundary failed"

    # 3. Just over position tolerance (+18.001 px) -> reward 0
    t3 = copy.deepcopy(base)
    t3["alignments"][first_lid]["center"] = [cx0 + 18.001, cy0]
    r, rep = run_eval(json.dumps(t3).encode())
    assert r == 0 and rep["joint_correct"] == 15, f"T3 failed: {r} {rep}"

    # 4. Inclusive circular angle boundary (+15.0 deg wrap) -> reward 1
    t4 = copy.deepcopy(base)
    a0 = t4["alignments"][first_lid]["angle_deg"]
    t4["alignments"][first_lid]["angle_deg"] = (a0 + 15.0) % 360.0
    r, _ = run_eval(json.dumps(t4).encode())
    assert r == 1, "T4 exact +15.0 deg boundary failed"

    # 5. Just over angle tolerance (+15.01 deg) -> reward 0
    t5 = copy.deepcopy(base)
    t5["alignments"][first_lid]["angle_deg"] = (a0 + 15.01) % 360.0
    r, rep = run_eval(json.dumps(t5).encode())
    assert r == 0 and rep["joint_correct"] == 15, "T5 failed"

    # 6. Wrong flip on 1 item -> reward 0
    t6 = copy.deepcopy(base)
    t6["alignments"][first_lid]["flip"] = not t6["alignments"][first_lid]["flip"]
    r, rep = run_eval(json.dumps(t6).encode())
    assert r == 0 and rep["joint_correct"] == 15, "T6 failed"

    # 7. Swapped bijection (2 items wrong optical_id) -> reward 0
    t7 = copy.deepcopy(base)
    t7["alignments"][first_lid]["optical_id"], t7["alignments"][second_lid]["optical_id"] = (
        t7["alignments"][second_lid]["optical_id"],
        t7["alignments"][first_lid]["optical_id"],
    )
    r, rep = run_eval(json.dumps(t7).encode())
    assert r == 0 and rep["id_correct"] == 14, "T7 failed"

    # 8. Duplicate optical_id (non-bijection) -> invalid, reward 0
    t8 = copy.deepcopy(base)
    t8["alignments"][second_lid]["optical_id"] = t8["alignments"][first_lid]["optical_id"]
    r, rep = run_eval(json.dumps(t8).encode())
    assert r == 0 and rep["valid"] is False, "T8 failed"

    # 9. Boolean masquerading as number in center -> invalid, reward 0
    t9 = copy.deepcopy(base)
    t9["alignments"][first_lid]["center"] = [True, 120.0]
    r, rep = run_eval(json.dumps(t9).encode())
    assert r == 0 and rep["valid"] is False, "T9 failed"

    # 10. Integer masquerading as bool in flip -> invalid, reward 0
    t10 = copy.deepcopy(base)
    t10["alignments"][first_lid]["flip"] = 1
    r, rep = run_eval(json.dumps(t10).encode())
    assert r == 0 and rep["valid"] is False, "T10 failed"

    # 11. angle_deg == 360.0 (out of [0, 360)) -> invalid, reward 0
    t11 = copy.deepcopy(base)
    t11["alignments"][first_lid]["angle_deg"] = 360.0
    r, rep = run_eval(json.dumps(t11).encode())
    assert r == 0 and rep["valid"] is False, "T11 failed"

    # 12. Out-of-bounds center (241.0) -> invalid, reward 0
    t12 = copy.deepcopy(base)
    t12["alignments"][first_lid]["center"] = [241.0, 120.0]
    r, rep = run_eval(json.dumps(t12).encode())
    assert r == 0 and rep["valid"] is False, "T12 failed"

    # 13. Non-standard NaN constant -> invalid, reward 0
    raw13 = json.dumps(base).replace(str(a0), "NaN", 1)
    r, rep = run_eval(raw13.encode())
    assert r == 0 and rep["valid"] is False, "T13 failed"

    # 14. Duplicate JSON key -> invalid, reward 0
    raw14 = '{"alignments": {}, "alignments": ' + json.dumps(base["alignments"]) + "}"
    r, rep = run_eval(raw14.encode())
    assert r == 0 and rep["valid"] is False, "T14 failed"

    # 15. Symlink answer.json -> invalid, reward 0
    r, rep = run_eval(json.dumps(base).encode(), make_symlink=True)
    assert r == 0 and rep["valid"] is False, "T15 failed"

    # 16. Missing file -> invalid, reward 0
    r, rep = run_eval(None)
    assert r == 0 and rep["valid"] is False, "T16 failed"

    print("ALL 16/16 VERIFIER REGRESSION TESTS PASSED!")


if __name__ == "__main__":
    main()
