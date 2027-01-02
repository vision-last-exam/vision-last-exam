#!/usr/bin/env python3
"""Verifier regression tests for `trans-rover-orbital-001`."""
from __future__ import annotations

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
    matches = gt["matches"]
    tol = float(gt["azimuth_tolerance_deg"])

    # 1. Exact GT -> reward 1
    r, rep = run_eval(json.dumps({"matches": matches}))
    assert r == 1 and rep["joint_correct"] == 12, f"Exact GT failed: {r} {rep}"

    # 2. Boundary inclusive (+14.999 deg circular wrap) -> reward 1
    m_in = {
        k: {"sat_id": v["sat_id"], "center_azimuth_deg": (float(v["center_azimuth_deg"]) + tol - 0.001) % 360.0}
        for k, v in matches.items()
    }
    r, _ = run_eval(json.dumps({"matches": m_in}))
    assert r == 1, "Inclusive boundary +14.999 failed"

    # 3. Boundary exclusive (+15.001 deg on 1 item) -> reward 0
    m_out = {k: dict(v) for k, v in matches.items()}
    m_out["pano_01"]["center_azimuth_deg"] = (float(m_out["pano_01"]["center_azimuth_deg"]) + tol + 0.001) % 360.0
    r, rep = run_eval(json.dumps({"matches": m_out}))
    assert r == 0 and rep["joint_correct"] == 11, f"Exclusive boundary failed: {r} {rep}"

    # 4. Duplicate sat_id (non-bijection) -> reward 0
    m_dup = {k: dict(v) for k, v in matches.items()}
    m_dup["pano_02"]["sat_id"] = m_dup["pano_01"]["sat_id"]
    r, _ = run_eval(json.dumps({"matches": m_dup}))
    assert r == 0, "Duplicate sat_id accepted"

    # 5. Out-of-range azimuth (360.0, -0.1, NaN, bool) -> reward 0
    for bad in (360.0, -0.1, True):
        m_bad = {k: dict(v) for k, v in matches.items()}
        m_bad["pano_01"]["center_azimuth_deg"] = bad
        r, _ = run_eval(json.dumps({"matches": m_bad}))
        assert r == 0, f"Bad azimuth {bad!r} accepted"

    # 6. Duplicate JSON key -> reward 0
    raw_dup = '{"matches": {"pano_01": {"sat_id": "sat_01", "center_azimuth_deg": 0.0}, "pano_01": {"sat_id": "sat_01", "center_azimuth_deg": 0.0}}}'
    r, _ = run_eval(raw_dup)
    assert r == 0, "Duplicate JSON key accepted"

    # 7. Missing file / empty / invalid JSON / extra top-level key -> reward 0
    assert run_eval(None)[0] == 0
    assert run_eval("")[0] == 0
    assert run_eval("{bad")[0] == 0
    assert run_eval(json.dumps({"matches": matches, "extra": 1}))[0] == 0

    print("ALL VERIFIER REGRESSION TESTS PASSED.")


if __name__ == "__main__":
    main()
