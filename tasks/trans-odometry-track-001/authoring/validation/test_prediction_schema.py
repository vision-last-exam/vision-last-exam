#!/usr/bin/env python3
"""
Unit tests for tests/evaluate.py (vle/trans-odometry-track-001).

Each case runs the evaluator CLI in a subprocess, checks exit code 0,
reward.txt and report.json.

Run locally:
  python -X utf8 authoring/validation/test_prediction_schema.py
"""

import json
import subprocess
import sys
import tempfile
from pathlib import Path

TASK_DIR = Path(__file__).resolve().parent.parent.parent
EVALUATE = TASK_DIR / "tests" / "evaluate.py"

GT_SAMPLE = {
    "task_id": "trans-odometry-track-001",
    "matches": {
        "drive_01": {"map_id": "map_07"},
        "drive_02": {"map_id": "map_08"},
        "drive_03": {"map_id": "map_04"},
    },
}


def run_case(name, pred_obj, expected, raw_text=None, gt_text=None):
    with tempfile.TemporaryDirectory() as td:
        tdir = Path(td)
        gt_p = tdir / "gt.json"
        gt_p.write_text(gt_text if gt_text is not None else json.dumps(GT_SAMPLE), encoding="utf-8")
        pred_p = tdir / "answer.json"
        if raw_text is not None:
            pred_p.write_text(raw_text, encoding="utf-8")
        elif pred_obj is not None:
            pred_p.write_text(json.dumps(pred_obj), encoding="utf-8")
        reward_p = tdir / "out" / "reward.txt"
        report_p = tdir / "out" / "report.json"
        proc = subprocess.run(
            [sys.executable, str(EVALUATE), "--gt", str(gt_p), "--pred", str(pred_p),
             "--reward", str(reward_p), "--report", str(report_p)],
            capture_output=True, text=True,
        )
        assert proc.returncode == 0, f"[{name}] exit {proc.returncode}: {proc.stderr}"
        assert int(reward_p.read_text().strip()) == expected, f"[{name}] expected {expected}"
        rep = json.loads(report_p.read_text(encoding="utf-8"))
        assert rep["reward"] == expected
        assert not (tdir / "out" / "reward.json").exists()
        print(f"PASS: {name}")


def base_pred():
    return json.loads(json.dumps({"matches": GT_SAMPLE["matches"]}))


def main():
    cases = 0

    def case(*a, **k):
        nonlocal cases
        run_case(*a, **k)
        cases += 1

    case("exact_oracle", base_pred(), 1)

    p = base_pred()
    p["matches"]["drive_01"]["start_xy"] = [0.5, 0.5]
    case("extra_entry_field_ignored", p, 1)

    case("missing_file", None, 0)
    case("empty_file", None, 0, raw_text="   ")
    case("malformed_json", None, 0, raw_text="{bad json")
    case("top_level_list", [], 0)
    case("missing_matches_key", {"answers": {}}, 0)
    p = base_pred()
    p["note"] = "x"
    case("extra_top_level_key", p, 0)
    case("matches_not_object", {"matches": []}, 0)
    case("duplicate_json_key", None, 0, raw_text=(
        '{"matches": {"drive_01": {"map_id": "map_01"}, "drive_01": {"map_id": "map_07"},'
        ' "drive_02": {"map_id": "map_08"}, "drive_03": {"map_id": "map_04"}}}'))

    p = base_pred()
    del p["matches"]["drive_03"]
    case("missing_drive_03", p, 0)
    p = base_pred()
    p["matches"]["drive_04"] = {"map_id": "map_01"}
    case("extra_drive_04", p, 0)

    p = base_pred()
    p["matches"]["drive_01"]["map_id"] = "map_06"
    case("wrong_map_distractor", p, 0)
    p = base_pred()
    p["matches"]["drive_02"]["map_id"] = "map_07"
    case("duplicate_map_id", p, 0)
    p = base_pred()
    p["matches"]["drive_01"]["map_id"] = "map_09"
    case("invalid_map_09", p, 0)
    p = base_pred()
    p["matches"]["drive_01"]["map_id"] = 10
    case("int_map_id", p, 0)
    p = base_pred()
    p["matches"]["drive_01"]["map_id"] = None
    case("null_map_id", p, 0)
    p = base_pred()
    del p["matches"]["drive_03"]["map_id"]
    case("missing_map_id", p, 0)
    p = base_pred()
    p["matches"]["drive_03"] = "map_04"
    case("entry_not_object", p, 0)

    p = base_pred()
    p["matches"]["drive_01"], p["matches"]["drive_02"] = p["matches"]["drive_02"], p["matches"]["drive_01"]
    case("swapped_two_drives", p, 0)

    case("malformed_gt", base_pred(), 0, gt_text="{not json")

    print(f"ALL {cases} SCHEMA & SCORING TESTS PASSED!")


if __name__ == "__main__":
    main()
