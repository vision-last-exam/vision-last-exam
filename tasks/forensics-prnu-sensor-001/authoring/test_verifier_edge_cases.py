#!/usr/bin/env python3
"""Comprehensive edge-case unit test suite for tests/evaluate.py."""

from __future__ import annotations

import copy
import json
import math
import sys
import tempfile
from pathlib import Path

TASK_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(TASK_DIR / "tests"))
import evaluate as ev  # noqa: E402


def _make_answer(gt_data: dict) -> dict:
    return {
        "evidence": {
            eid: {
                "camera_id": row["camera_id"],
                "mirrored": row["mirrored"],
                "angle_deg": row["angle_deg"],
                "scale": row["scale"],
                "center_xy": list(row["center_xy"]),
            }
            for eid, row in gt_data["evidence"].items()
        }
    }


def _eval_raw(raw_text: str, gt_path: Path) -> dict:
    with tempfile.TemporaryDirectory() as td:
        ap = Path(td) / "answer.json"
        ap.write_text(raw_text, encoding="utf-8")
        return ev.evaluate(ap, gt_path)


def _eval_obj(obj: object, gt_path: Path) -> dict:
    return _eval_raw(json.dumps(obj), gt_path)


def main() -> int:
    gt_path = TASK_DIR / "tests" / "gt.json"
    gt_data = json.loads(gt_path.read_text(encoding="utf-8"))
    base = _make_answer(gt_data)
    tests: list[tuple[str, bool]] = []

    def check(name: str, cond: bool) -> None:
        tests.append((name, cond))
        if not cond:
            print(f"FAIL: {name}")

    # 1. Exact GT -> reward=1
    r = _eval_obj(base, gt_path)
    check("exact_gt_pass", r["reward"] == 1 and r["valid_format"] and r["passed"] == 12)

    # 2. Missing file -> reward=0, valid_format=False
    r = ev.evaluate(Path("/nonexistent/answer_prnu_xyz.json"), gt_path)
    check("missing_file", r["reward"] == 0 and not r["valid_format"])

    # 3. Malformed JSON -> reward=0
    r = _eval_raw("{bad json", gt_path)
    check("malformed_json", r["reward"] == 0 and not r["valid_format"])

    # 4. Duplicate top-level or evidence key -> reward=0
    dup_raw = '{"evidence": {}, "evidence": {}}'
    r = _eval_raw(dup_raw, gt_path)
    check("duplicate_key", r["reward"] == 0 and not r["valid_format"])

    # 5. Oversized file -> reward=0
    r = _eval_raw(" " * (ev.MAX_ANSWER_BYTES + 10), gt_path)
    check("oversized_file", r["reward"] == 0 and not r["valid_format"])

    # 6. Extra top-level key -> reward=0
    d = copy.deepcopy(base)
    d["extra"] = 1
    r = _eval_obj(d, gt_path)
    check("extra_top_key", r["reward"] == 0 and not r["valid_format"])

    # 7. Missing evidence key -> reward=0
    d = copy.deepcopy(base)
    del d["evidence"]["E12"]
    r = _eval_obj(d, gt_path)
    check("missing_evidence", r["reward"] == 0 and not r["valid_format"])

    # 8. Extra evidence entry field -> reward=0
    d = copy.deepcopy(base)
    d["evidence"]["E01"]["pce"] = 123.0
    r = _eval_obj(d, gt_path)
    check("extra_entry_field", r["reward"] == 0 and not r["valid_format"])

    # 9. Invalid camera_id -> reward=0
    d = copy.deepcopy(base)
    d["evidence"]["E01"]["camera_id"] = "CAM_05"
    r = _eval_obj(d, gt_path)
    check("invalid_camera_id", r["reward"] == 0 and not r["valid_format"])

    # 10. Non-bool mirrored (int 1 or str "true") -> reward=0, valid_format=False
    d = copy.deepcopy(base)
    d["evidence"]["E01"]["mirrored"] = 1
    r = _eval_obj(d, gt_path)
    check("int_mirrored_rejected", r["reward"] == 0 and not r["valid_format"])

    # 11. Bool in numeric field -> reward=0, valid_format=False
    d = copy.deepcopy(base)
    d["evidence"]["E01"]["scale"] = True
    r = _eval_obj(d, gt_path)
    check("bool_scale_rejected", r["reward"] == 0 and not r["valid_format"])

    # 12. NaN / Infinity rejected -> reward=0, valid_format=False
    nan_raw = json.dumps(base).replace(str(base["evidence"]["E01"]["scale"]), "NaN", 1)
    r = _eval_raw(nan_raw, gt_path)
    check("nan_rejected", r["reward"] == 0 and not r["valid_format"])
    inf_raw = json.dumps(base).replace(str(base["evidence"]["E01"]["scale"]), "Infinity", 1)
    r = _eval_raw(inf_raw, gt_path)
    check("inf_rejected", r["reward"] == 0 and not r["valid_format"])

    # 13. Huge integer 10**400 (OverflowError guard) -> reward=0, valid_format=False, no crash
    d = copy.deepcopy(base)
    d["evidence"]["E01"]["angle_deg"] = 10**400
    r = _eval_obj(d, gt_path)
    check("huge_int_overflow_safe", r["reward"] == 0 and not r["valid_format"])

    # 14. Out-of-range angle_deg (-0.1 or 360.0) -> valid_format=False
    d = copy.deepcopy(base)
    d["evidence"]["E01"]["angle_deg"] = 360.0
    r = _eval_obj(d, gt_path)
    check("angle_360_rejected", r["reward"] == 0 and not r["valid_format"])
    d["evidence"]["E01"]["angle_deg"] = -0.5
    r = _eval_obj(d, gt_path)
    check("angle_neg_rejected", r["reward"] == 0 and not r["valid_format"])

    # 15. Out-of-range center_xy -> valid_format=False
    d = copy.deepcopy(base)
    d["evidence"]["E01"]["center_xy"] = [640.0, 320.0]
    r = _eval_obj(d, gt_path)
    check("center_oob_rejected", r["reward"] == 0 and not r["valid_format"])

    # 16. Inclusive boundary: center exactly 2.5 px (oblique 3-4-5 triangle!) -> PASS
    d = copy.deepcopy(base)
    d["evidence"]["E01"]["center_xy"][0] += 1.5
    d["evidence"]["E01"]["center_xy"][1] += 2.0  # hypot(1.5, 2.0) == 2.5 exactly!
    r = _eval_obj(d, gt_path)
    check("center_exact_boundary_oblique_pass", r["reward"] == 1)

    # 17. Just outside center boundary (2.501 px) -> FAIL (reward=0, passed=11)
    d = copy.deepcopy(base)
    d["evidence"]["E01"]["center_xy"][0] += 2.501
    r = _eval_obj(d, gt_path)
    check("center_just_outside_fail", r["reward"] == 0 and r["valid_format"] and r["passed"] == 11)

    # 18. Circular angle wrap-around at 0 / 360 boundary (inclusive 0.6 deg)
    d = copy.deepcopy(base)
    gt_a = float(gt_data["evidence"]["E01"]["angle_deg"])
    d["evidence"]["E01"]["angle_deg"] = (gt_a + 0.6) % 360.0
    r = _eval_obj(d, gt_path)
    check("angle_exact_boundary_pass", r["reward"] == 1)
    d["evidence"]["E01"]["angle_deg"] = (gt_a - 0.601) % 360.0
    r = _eval_obj(d, gt_path)
    check("angle_just_outside_fail", r["reward"] == 0 and r["valid_format"] and r["passed"] == 11)

    # 19. Scale inclusive boundary (0.01) and tight just-outside boundaries (1.0840005 vs 1.074, 0.0101)
    d = copy.deepcopy(base)
    d["evidence"]["E01"]["scale"] = 1.084  # exact +0.01 above GT 1.074 -> PASS
    r = _eval_obj(d, gt_path)
    check("scale_exact_boundary_pass", r["reward"] == 1)
    d["evidence"]["E01"]["scale"] = 1.0840005  # 5e-7 outside tolerance -> MUST FAIL (no 1e-6 slack)
    r = _eval_obj(d, gt_path)
    check("scale_tight_outside_5e7_fail", r["reward"] == 0 and r["valid_format"] and r["passed"] == 11)
    d = copy.deepcopy(base)
    d["evidence"]["E02"]["scale"] = round(base["evidence"]["E02"]["scale"] - 0.0101, 6)
    r = _eval_obj(d, gt_path)
    check("scale_just_outside_fail", r["reward"] == 0 and r["valid_format"] and r["passed"] == 11)

    # 19b. Tight just-outside boundaries for center (2.5000005 px) and angle (0.6000005 deg)
    d = copy.deepcopy(base)
    d["evidence"]["E01"]["center_xy"][0] = base["evidence"]["E01"]["center_xy"][0] + 2.5000005
    r = _eval_obj(d, gt_path)
    check("center_tight_outside_5e7_fail", r["reward"] == 0 and r["valid_format"] and r["passed"] == 11)
    d = copy.deepcopy(base)
    d["evidence"]["E01"]["angle_deg"] = (float(gt_data["evidence"]["E01"]["angle_deg"]) + 0.6000005) % 360.0
    r = _eval_obj(d, gt_path)
    check("angle_tight_outside_5e7_fail", r["reward"] == 0 and r["valid_format"] and r["passed"] == 11)

    # 20. Wrong camera_id (valid enum) -> reward=0, passed=11
    d = copy.deepcopy(base)
    other_cam = "CAM_02" if base["evidence"]["E03"]["camera_id"] == "CAM_01" else "CAM_01"
    d["evidence"]["E03"]["camera_id"] = other_cam
    r = _eval_obj(d, gt_path)
    check("wrong_camera_fail", r["reward"] == 0 and r["valid_format"] and r["passed"] == 11)

    # 21. Flipped mirrored boolean -> reward=0, passed=11
    d = copy.deepcopy(base)
    d["evidence"]["E04"]["mirrored"] = not base["evidence"]["E04"]["mirrored"]
    r = _eval_obj(d, gt_path)
    check("wrong_mirrored_fail", r["reward"] == 0 and r["valid_format"] and r["passed"] == 11)

    ok_n = sum(1 for _, ok in tests if ok)
    print(f"Verifier edge-case suite: {ok_n}/{len(tests)} passed")
    return 0 if ok_n == len(tests) else 1


if __name__ == "__main__":
    sys.exit(main())
