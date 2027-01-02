#!/usr/bin/env python3
"""Verifier regression tests for art-ceramic-rollout-001."""
from __future__ import annotations

import copy
import json
import sys
import tempfile
from pathlib import Path

TASK_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(TASK_DIR / "tests"))
import evaluate as ev  # noqa: E402


def run_case(gt_path: Path, raw_text: str | None) -> int:
    with tempfile.TemporaryDirectory() as td:
        ans = Path(td) / "answer.json"
        if raw_text is not None:
            ans.write_text(raw_text, encoding="utf-8")
        reward, _ = ev.evaluate(ans, gt_path)
        return reward


def main() -> None:
    gt_path = TASK_DIR / "tests" / "gt.json"
    gt = json.loads(gt_path.read_text(encoding="utf-8"))
    tol = float(gt["azimuth_tolerance_deg"])
    base = {"matches": copy.deepcopy(gt["matches"])}
    keys = sorted(gt["matches"].keys())
    k0, k1 = keys[0], keys[1]

    # 1. Exact GT -> 1
    assert run_case(gt_path, json.dumps(base)) == 1, "Exact GT must pass"

    # 2. Inclusive boundary (+tol exact) -> 1
    b_inc = copy.deepcopy(base)
    b_inc["matches"][k0]["azimuth_deg"] = (gt["matches"][k0]["azimuth_deg"] + tol) % 360.0
    assert run_case(gt_path, json.dumps(b_inc)) == 1, "Exact +tol must pass"

    # 3. Inclusive boundary (-tol exact) -> 1
    b_inc_m = copy.deepcopy(base)
    b_inc_m["matches"][k0]["azimuth_deg"] = (gt["matches"][k0]["azimuth_deg"] - tol) % 360.0
    assert run_case(gt_path, json.dumps(b_inc_m)) == 1, "Exact -tol must pass"

    # 4. Just outside boundary (+tol + 0.001) -> 0 (no pre-threshold round drift!)
    b_out = copy.deepcopy(base)
    b_out["matches"][k0]["azimuth_deg"] = (gt["matches"][k0]["azimuth_deg"] + tol + 0.001) % 360.0
    assert run_case(gt_path, json.dumps(b_out)) == 0, "+tol+0.001 must fail"

    # 5. Just outside boundary (-tol - 0.001) -> 0
    b_out_m = copy.deepcopy(base)
    b_out_m["matches"][k0]["azimuth_deg"] = (gt["matches"][k0]["azimuth_deg"] - tol - 0.001) % 360.0
    assert run_case(gt_path, json.dumps(b_out_m)) == 0, "-tol-0.001 must fail"

    # 6. Wrap-around across 0/360 boundary test using temporary gt
    with tempfile.TemporaryDirectory() as td:
        t_gt = copy.deepcopy(gt)
        t_gt["matches"][k0]["azimuth_deg"] = 5.0
        t_gt_p = Path(td) / "gt.json"
        t_gt_p.write_text(json.dumps(t_gt), encoding="utf-8")
        b_wrap = {"matches": copy.deepcopy(t_gt["matches"])}
        b_wrap["matches"][k0]["azimuth_deg"] = 350.0  # exactly 15.0 deg wrap
        assert run_case(t_gt_p, json.dumps(b_wrap)) == 1, "Wrap-around 350 vs 5 (15 deg) must pass"
        b_wrap["matches"][k0]["azimuth_deg"] = 349.999
        assert run_case(t_gt_p, json.dumps(b_wrap)) == 0, "Wrap-around 349.999 vs 5 must fail"

    # 7. Swapped two rollouts -> 0
    b_swap = copy.deepcopy(base)
    b_swap["matches"][k0]["rollout_id"], b_swap["matches"][k1]["rollout_id"] = (
        b_swap["matches"][k1]["rollout_id"],
        b_swap["matches"][k0]["rollout_id"],
    )
    assert run_case(gt_path, json.dumps(b_swap)) == 0, "Swapped rollouts must fail"

    # 8. Non-bijection duplicate rollout_id -> 0
    b_dup_r = copy.deepcopy(base)
    b_dup_r["matches"][k1]["rollout_id"] = b_dup_r["matches"][k0]["rollout_id"]
    assert run_case(gt_path, json.dumps(b_dup_r)) == 0, "Non-bijection must fail"

    # 9. Out-of-range azimuth (360.0 and -1.0) -> 0
    for bad_az in (360.0, -0.001, 400.0):
        b_bad = copy.deepcopy(base)
        b_bad["matches"][k0]["azimuth_deg"] = bad_az
        assert run_case(gt_path, json.dumps(b_bad)) == 0, f"Out-of-range {bad_az} must fail"

    # 10. Bool / None / string azimuth -> 0
    for bad_val in (True, False, None, "12.5"):
        b_t = copy.deepcopy(base)
        b_t["matches"][k0]["azimuth_deg"] = bad_val
        assert run_case(gt_path, json.dumps(b_t)) == 0, f"Wrong type {bad_val!r} must fail"

    # 11. NaN / Infinity -> 0
    raw_nan = json.dumps(base).replace(str(base["matches"][k0]["azimuth_deg"]), "NaN", 1)
    assert run_case(gt_path, raw_nan) == 0, "NaN must fail"
    raw_inf = json.dumps(base).replace(str(base["matches"][k0]["azimuth_deg"]), "Infinity", 1)
    assert run_case(gt_path, raw_inf) == 0, "Infinity must fail"

    # 12. Duplicate JSON keys & whitespace-colliding keys -> 0
    raw_ok = json.dumps(base)
    dup_json = raw_ok[:-1] + ', "matches": ' + json.dumps(base["matches"]) + "}"
    assert run_case(gt_path, dup_json) == 0, "Duplicate top-level key must fail"
    ws_json = raw_ok[:-1] + ', " matches ": ' + json.dumps(base["matches"]) + "}"
    assert run_case(gt_path, ws_json) == 0, "Whitespace-colliding key must fail"

    # 13. Missing file, empty file, malformed JSON, missing vessel key -> 0
    assert run_case(gt_path, None) == 0, "Missing file must fail"
    assert run_case(gt_path, "") == 0, "Empty file must fail"
    assert run_case(gt_path, "{bad json") == 0, "Malformed JSON must fail"
    b_miss = copy.deepcopy(base)
    del b_miss["matches"][k0]
    assert run_case(gt_path, json.dumps(b_miss)) == 0, "Missing vessel key must fail"

    print("ALL 18 VERIFIER REGRESSION TESTS PASSED!")


if __name__ == "__main__":
    main()
