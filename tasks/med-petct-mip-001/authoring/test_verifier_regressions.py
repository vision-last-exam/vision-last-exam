#!/usr/bin/env python3
"""Unit & adversarial regression tests for `med-petct-mip-001/tests/evaluate.py`."""
from __future__ import annotations

import copy
import json
import os
import pathlib
import subprocess
import sys
import tempfile

TASK_DIR = pathlib.Path(__file__).resolve().parents[1]
EVAL_PY = TASK_DIR / "tests" / "evaluate.py"
GT = json.loads((TASK_DIR / "tests" / "ground_truth.json").read_text(encoding="utf-8"))
BASE_PREDS = GT["predictions"]


def run_eval(raw_bytes: bytes | None, *, symlink: bool = False) -> tuple[int, dict]:
    with tempfile.TemporaryDirectory(dir="/mnt/user-ssd/chenjunhao/tmp" if os.path.isdir("/mnt/user-ssd/chenjunhao/tmp") else None) as td:
        p_td = pathlib.Path(td)
        ans = p_td / "answer.json"
        rew = p_td / "reward.txt"
        rep = p_td / "report.json"
        if symlink:
            target = p_td / "real.json"
            target.write_text(json.dumps({"predictions": BASE_PREDS}), encoding="utf-8")
            os.symlink(target, ans)
        elif raw_bytes is not None:
            ans.write_bytes(raw_bytes)
        proc = subprocess.run([sys.executable, "-I", str(EVAL_PY), str(ans), str(rew), str(rep)], capture_output=True, text=True)
        assert proc.returncode == 0, f"Verifier exited {proc.returncode}: {proc.stderr}"
        reward = int(rew.read_text(encoding="utf-8").strip())
        report = json.loads(rep.read_text(encoding="utf-8"))
        assert report["reward"] == reward
        return reward, report


def main() -> int:
    # 1. Exact GT -> reward 1
    r, rep = run_eval(json.dumps({"predictions": BASE_PREDS}).encode())
    assert r == 1 and rep["valid"] is True and rep["joint_correct"] == 16

    # 2. Exact inclusive boundary +16.0 deg (with 360 wrap) -> reward 1
    tol = float(GT["azimuth_tolerance_deg"])
    assert tol == 16.0, f"Unexpected tolerance: {tol}"
    p_ok = copy.deepcopy(BASE_PREDS)
    p_ok["pet_01"]["azimuth_deg"] = (p_ok["pet_01"]["azimuth_deg"] + tol) % 360.0
    p_ok["pet_02"]["azimuth_deg"] = (p_ok["pet_02"]["azimuth_deg"] - tol) % 360.0
    r, rep = run_eval(json.dumps({"predictions": p_ok}).encode())
    assert r == 1 and rep["joint_correct"] == 16, f"Boundary +{tol} failed: {rep}"

    # 3. Just outside tolerance (+16.001 deg) -> reward 0, joint=15
    p_bad = copy.deepcopy(BASE_PREDS)
    p_bad["pet_01"]["azimuth_deg"] = (p_bad["pet_01"]["azimuth_deg"] + tol + 0.001) % 360.0
    r, rep = run_eval(json.dumps({"predictions": p_bad}).encode())
    assert r == 0 and rep["valid"] is True and rep["joint_correct"] == 15

    # 4. Swapped pair of CT IDs -> reward 0, valid=True, id_correct=14
    p_sw = copy.deepcopy(BASE_PREDS)
    p_sw["pet_01"]["ct_id"], p_sw["pet_02"]["ct_id"] = p_sw["pet_02"]["ct_id"], p_sw["pet_01"]["ct_id"]
    r, rep = run_eval(json.dumps({"predictions": p_sw}).encode())
    assert r == 0 and rep["valid"] is True and rep["id_correct"] == 14

    # 5. Duplicate CT ID -> invalid, reward 0
    p_dup = copy.deepcopy(BASE_PREDS)
    p_dup["pet_02"]["ct_id"] = p_dup["pet_01"]["ct_id"]
    r, rep = run_eval(json.dumps({"predictions": p_dup}).encode())
    assert r == 0 and rep["valid"] is False

    # 6. Out-of-range azimuth (360.0 and -0.1) -> invalid
    for bad_az in (360.0, -0.001, True, False, "45.0", None):
        p_x = copy.deepcopy(BASE_PREDS)
        p_x["pet_01"]["azimuth_deg"] = bad_az
        r, rep = run_eval(json.dumps({"predictions": p_x}).encode())
        assert r == 0 and rep["valid"] is False, f"Accepted bad azimuth {bad_az!r}"

    # 7. Missing file, empty, symlink, >1 MiB, NaN, duplicate key, whitespace-colliding key
    r, rep = run_eval(None)
    assert r == 0 and rep["valid"] is False
    r, rep = run_eval(b"")
    assert r == 0 and rep["valid"] is False
    r, rep = run_eval(None, symlink=True)
    assert r == 0 and rep["valid"] is False
    r, rep = run_eval(b" " * (1024 * 1024 + 10))
    assert r == 0 and rep["valid"] is False
    r, rep = run_eval(b'{"predictions": {"pet_01": {"ct_id": "ct_01", "azimuth_deg": NaN}}}')
    assert r == 0 and rep["valid"] is False
    r, rep = run_eval(b'{"predictions": {}, "predictions": {}}')
    assert r == 0 and rep["valid"] is False
    r, rep = run_eval(b'{"predictions": {}, " predictions ": {}}')
    assert r == 0 and rep["valid"] is False

    print("ALL 17 VERIFIER REGRESSION TESTS PASSED!")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
