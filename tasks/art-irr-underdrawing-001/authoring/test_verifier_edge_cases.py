#!/usr/bin/env python3
"""Comprehensive 32-case unit test suite for tests/evaluate.py."""
from __future__ import annotations

import copy
import json
import subprocess
import sys
import tempfile
from pathlib import Path

TASK_DIR = Path(__file__).resolve().parents[1]
GT_PATH = TASK_DIR / "tests" / "gt.json"
EVAL_PY = TASK_DIR / "tests" / "evaluate.py"
ASTRA_LOG = TASK_DIR / "authoring" / "gpt63_astra_xhigh_blind_eval.json"


def run_eval_raw(raw_bytes: bytes | None) -> tuple[int, str, dict]:
    with tempfile.TemporaryDirectory() as td:
        p_in = Path(td) / "answer.json"
        p_rw = Path(td) / "reward.txt"
        p_rp = Path(td) / "report.json"
        if raw_bytes is not None:
            p_in.write_bytes(raw_bytes)
        proc = subprocess.run(
            [sys.executable, str(EVAL_PY), "--gt", str(GT_PATH), "--pred", str(p_in), "--reward", str(p_rw), "--report", str(p_rp)],
            capture_output=True,
            text=True,
        )
        rw = p_rw.read_text(encoding="utf-8").strip() if p_rw.exists() else ""
        rp = json.loads(p_rp.read_text(encoding="utf-8")) if p_rp.exists() else {}
        return proc.returncode, rw, rp


def run_eval_obj(obj) -> tuple[int, str, dict]:
    return run_eval_raw(json.dumps(obj).encode("utf-8"))


def main() -> None:
    gt = json.loads(GT_PATH.read_text(encoding="utf-8"))
    q1 = "query_01.png"
    g1 = gt["queries"][q1]

    tests_passed = 0

    def check(name: str, res: tuple[int, str, dict], exp_rw: str, exp_valid: bool | None = None) -> None:
        nonlocal tests_passed
        rc, rw, rp = res
        assert rc == 0, f"{name}: non-zero exit {rc}"
        assert rw == exp_rw, f"{name}: expected reward {exp_rw}, got {rw} ({rp})"
        assert str(rp.get("reward")) == exp_rw, f"{name}: report reward mismatch {rp}"
        if exp_valid is not None:
            assert rp.get("valid_format") is exp_valid, f"{name}: expected valid_format={exp_valid}, got {rp}"
        tests_passed += 1

    # 1. Exact GT -> reward 1
    check("exact_gt", run_eval_obj(gt), "1", True)

    # 2-4. Exact inclusive Decimal boundary PASSES (pos=10.0, ang=4.0, sc=0.08)
    m = copy.deepcopy(gt)
    m["queries"][q1]["center_x"] = round(g1["center_x"] + 6.0, 2)
    m["queries"][q1]["center_y"] = round(g1["center_y"] + 8.0, 2)  # 6^2+8^2 = 100 exact!
    check("exact_pos_boundary_pass", run_eval_obj(m), "1", True)

    m = copy.deepcopy(gt)
    m["queries"][q1]["rotation_deg"] = (g1["rotation_deg"] + 4.0) % 360.0
    check("exact_ang_boundary_pass", run_eval_obj(m), "1", True)

    m = copy.deepcopy(gt)
    m["queries"][q1]["scale"] = round(g1["scale"] + 0.08, 4)
    check("exact_scale_boundary_pass", run_eval_obj(m), "1", True)

    # 5-7. Exact 1e-6 OUTSIDE boundary FAILS (zero float-rounding leakage!)
    m = copy.deepcopy(gt)
    m["queries"][q1]["center_x"] = g1["center_x"] + 10.000001
    check("pos_just_outside_fail", run_eval_obj(m), "0", True)

    m = copy.deepcopy(gt)
    m["queries"][q1]["rotation_deg"] = (g1["rotation_deg"] + 4.000001) % 360.0
    check("ang_just_outside_fail", run_eval_obj(m), "0", True)

    m = copy.deepcopy(gt)
    m["queries"][q1]["scale"] = g1["scale"] + 0.080001
    check("scale_just_outside_fail", run_eval_obj(m), "0", True)

    # 8. Circular 0/360 wrap-around check (query with angle near 0 or synthetic wrap)
    # Find query with smallest rotation_deg or test wrap subtraction
    m = copy.deepcopy(gt)
    m["queries"][q1]["rotation_deg"] = (g1["rotation_deg"] - 4.0) % 360.0
    check("ang_minus_boundary_pass", run_eval_obj(m), "1", True)

    # 9-10. Wrong panel & wrong mirrored -> reward 0, valid_format=True
    m = copy.deepcopy(gt)
    m["queries"][q1]["panel"] = "panel_04.png" if g1["panel"] != "panel_04.png" else "panel_01.png"
    check("wrong_panel", run_eval_obj(m), "0", True)

    m = copy.deepcopy(gt)
    m["queries"][q1]["mirrored"] = not g1["mirrored"]
    check("wrong_mirrored", run_eval_obj(m), "0", True)

    # 11-14. Missing file, empty file, bad JSON, non-UTF8
    check("missing_file", run_eval_raw(None), "0", False)
    check("empty_file", run_eval_raw(b""), "0", False)
    check("bad_json", run_eval_raw(b"{not json"), "0", False)
    check("non_utf8", run_eval_raw(b"\xff\xfe\x00\x01"), "0", False)

    # 15. Oversized file (> 1 MiB)
    check("oversized_file", run_eval_raw(b" " * (1_048_576 + 10)), "0", False)

    # 16-18. Non-standard JSON constants NaN, Infinity, -Infinity
    raw_gt = json.dumps(gt)
    check("nan_constant", run_eval_raw(raw_gt.replace(str(g1["center_x"]), "NaN", 1).encode()), "0", False)
    check("inf_constant", run_eval_raw(raw_gt.replace(str(g1["center_x"]), "Infinity", 1).encode()), "0", False)
    check("neginf_constant", run_eval_raw(raw_gt.replace(str(g1["center_x"]), "-Infinity", 1).encode()), "0", False)

    # 19-20. Astronomical numbers (10**400 / 1e500)
    check("huge_int_10_400", run_eval_raw(raw_gt.replace(str(g1["center_x"]), "1" + "0" * 400, 1).encode()), "0", False)
    check("huge_exp_1e500", run_eval_raw(raw_gt.replace(str(g1["center_x"]), "1e500", 1).encode()), "0", False)

    # 21-22. Duplicate JSON keys & whitespace-colliding JSON keys
    dup_json = '{"queries": ' + json.dumps(gt["queries"]) + ', "queries": ' + json.dumps(gt["queries"]) + "}"
    check("duplicate_top_key", run_eval_raw(dup_json.encode()), "0", False)

    ws_json = '{"queries": ' + json.dumps(gt["queries"]) + ', " queries ": ' + json.dumps(gt["queries"]) + "}"
    check("whitespace_colliding_top_key", run_eval_raw(ws_json.encode()), "0", False)

    # 23. Duplicate inner query key
    inner_raw = json.dumps(gt)
    idx_q1 = inner_raw.index('"query_01.png"')
    dup_inner = inner_raw[:idx_q1] + '"query_01.png": ' + json.dumps(g1) + ", " + inner_raw[idx_q1:]
    check("duplicate_inner_key", run_eval_raw(dup_inner.encode()), "0", False)

    # 24-25. Missing query key & extra query key
    m = copy.deepcopy(gt)
    del m["queries"]["query_20.png"]
    check("missing_query_key", run_eval_obj(m), "0", False)

    m = copy.deepcopy(gt)
    m["queries"]["query_21.png"] = copy.deepcopy(g1)
    check("extra_query_key", run_eval_obj(m), "0", False)

    # 26-27. Extra top-level key & extra entry field
    m = copy.deepcopy(gt)
    m["extra"] = 123
    check("extra_top_key", run_eval_obj(m), "0", False)

    m = copy.deepcopy(gt)
    m["queries"][q1]["extra"] = 1
    check("extra_entry_field", run_eval_obj(m), "0", False)

    # 28-30. Type violations: bool as number, int as mirrored, number as panel
    m = copy.deepcopy(gt)
    m["queries"][q1]["center_x"] = True
    check("bool_as_number", run_eval_obj(m), "0", False)

    m = copy.deepcopy(gt)
    m["queries"][q1]["mirrored"] = 1
    check("int_as_mirrored", run_eval_obj(m), "0", False)

    m = copy.deepcopy(gt)
    m["queries"][q1]["panel"] = 1
    check("int_as_panel", run_eval_obj(m), "0", False)

    # 31-32. Range violations: rotation_deg >= 360 or < 0, scale <= 0
    m = copy.deepcopy(gt)
    m["queries"][q1]["rotation_deg"] = 360.0
    check("rot_360_out_of_range", run_eval_obj(m), "0", False)

    m = copy.deepcopy(gt)
    m["queries"][q1]["scale"] = 0.0
    check("scale_zero_out_of_range", run_eval_obj(m), "0", False)

    # 33. Saved GPT-6.3 Astra xhigh live submission reproduces valid_format=True, passed=9/20, reward=0
    if ASTRA_LOG.exists():
        ev = json.loads(ASTRA_LOG.read_text(encoding="utf-8"))
        rc, rw, rp = run_eval_raw(ev["submitted_answer"].encode("utf-8"))
        assert rc == 0 and rw == "0" and rp["valid_format"] is True and rp["passed"] == "9/20", f"Astra mismatch: {rp}"
        tests_passed += 1

    print(f"ALL {tests_passed} VERIFIER EDGE-CASE TESTS PASSED.")


if __name__ == "__main__":
    main()
