#!/usr/bin/env python3
"""Verifier regression tests for `geo-iss-nightday-001`."""
from __future__ import annotations

import copy
import json
import os
import pathlib
import subprocess
import tempfile

TASK_DIR = pathlib.Path(__file__).resolve().parent.parent
TEST_SH = TASK_DIR / "tests" / "test.sh"
GT_PATH = TASK_DIR / "tests" / "ground_truth.json"


def run_eval(raw_text: str | None) -> tuple[int, dict]:
    with tempfile.TemporaryDirectory() as td:
        ws = pathlib.Path(td) / "ws"
        logs = pathlib.Path(td) / "logs"
        ws.mkdir()
        logs.mkdir()
        if raw_text is not None:
            (ws / "answer.json").write_text(raw_text, encoding="utf-8")
        env = os.environ.copy()
        env["VLE_WORKSPACE_DIR"] = str(ws)
        env["VLE_LOG_DIR"] = str(logs)
        res = subprocess.run(["bash", str(TEST_SH)], env=env, capture_output=True, text=True)
        assert res.returncode == 0, f"test.sh crashed: rc={res.returncode} stderr={res.stderr}"
        reward = int((logs / "reward.txt").read_text(encoding="utf-8").strip())
        report = json.loads((logs / "report.json").read_text(encoding="utf-8"))
        return reward, report


def main() -> None:
    gt = json.loads(GT_PATH.read_text(encoding="utf-8"))
    lm = gt["landmarks"]

    # 1. Exact GT -> reward 1
    r, rep = run_eval(json.dumps({"landmarks": lm}))
    assert r == 1 and rep["within_tol"] == 9 and rep["scene_pass"] == 3, f"Exact GT failed: {rep}"

    # 2. Boundary inclusive: 1 point shifted +25.0 px, rest 0 -> mean=2.78 <= 15, max=25.0 <= 25 -> reward 1
    sub_in = copy.deepcopy(lm)
    sub_in["scene_01"]["P1"] = [lm["scene_01"]["P1"][0] + 25.0, lm["scene_01"]["P1"][1]]
    r, rep = run_eval(json.dumps({"landmarks": sub_in}))
    assert r == 1 and rep["within_tol"] == 9, f"Inclusive max=25.0 failed: {rep}"

    # 3. Boundary exclusive: 1 point shifted +25.001 px -> reward 0
    sub_out = copy.deepcopy(lm)
    sub_out["scene_01"]["P1"] = [lm["scene_01"]["P1"][0] + 25.001, lm["scene_01"]["P1"][1]]
    r, rep = run_eval(json.dumps({"landmarks": sub_out}))
    assert r == 0 and rep["within_tol"] == 8, f"Exclusive max=25.001 accepted: {rep}"

    # 4. Mean boundary inclusive: all 9 shifted +14.999 px -> reward 1
    sub_mean_in = {
        s: {p: [xy[0] + 14.999, xy[1]] for p, xy in pts.items()}
        for s, pts in lm.items()
    }
    r, _ = run_eval(json.dumps({"landmarks": sub_mean_in}))
    assert r == 1, "Inclusive mean=14.999 failed"

    # 5. Mean boundary exclusive: all 9 shifted +15.001 px (all <= 25.0, but mean > 15.0) -> reward 0
    sub_mean_out = {
        s: {p: [xy[0] + 15.001, xy[1]] for p, xy in pts.items()}
        for s, pts in lm.items()
    }
    r, rep = run_eval(json.dumps({"landmarks": sub_mean_out}))
    assert r == 0 and rep["within_tol"] == 9, f"Exclusive mean=15.001 accepted: {rep}"

    # 6. Out-of-bounds / bool / wrong length -> reward 0
    for bad_xy in ([-0.1, 100.0], [1400.1, 100.0], [True, 100.0], [100.0], [100.0, 200.0, 300.0]):
        sub_bad = copy.deepcopy(lm)
        sub_bad["scene_02"]["P2"] = bad_xy
        r, _ = run_eval(json.dumps({"landmarks": sub_bad}))
        assert r == 0, f"Invalid coord {bad_xy!r} accepted"

    # 7. Duplicate JSON key / NaN / extra key / missing / empty / malformed -> reward 0
    raw_dup = '{"landmarks": {"scene_01": {"P1": [1,2], "P1": [1,2], "P2": [1,2], "P3": [1,2]}}}'
    assert run_eval(raw_dup)[0] == 0
    raw_nan = json.dumps({"landmarks": lm}).replace(str(lm["scene_01"]["P1"][0]), "NaN", 1)
    assert run_eval(raw_nan)[0] == 0
    assert run_eval(json.dumps({"landmarks": lm, "extra": 1}))[0] == 0
    assert run_eval(None)[0] == 0
    assert run_eval("")[0] == 0
    assert run_eval("{bad json")[0] == 0

    print("ALL VERIFIER REGRESSION TESTS PASSED.")


if __name__ == "__main__":
    main()
