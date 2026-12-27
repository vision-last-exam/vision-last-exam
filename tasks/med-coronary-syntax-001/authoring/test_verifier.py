#!/usr/bin/env python3
"""Adversarial edge-case unit tests for tasks/med-coronary-syntax-001/tests/evaluate.py."""

from __future__ import annotations

import copy
import json
import subprocess
import sys
import tempfile
from pathlib import Path

TASK_DIR = Path(__file__).resolve().parent.parent
GT_PATH = TASK_DIR / "tests" / "gt.json"
EVAL_PATH = TASK_DIR / "tests" / "evaluate.py"
TEST_SH = TASK_DIR / "tests" / "test.sh"


def run_eval(raw_bytes: bytes | None) -> tuple[int, int, dict]:
    with tempfile.TemporaryDirectory() as td:
        td_p = Path(td)
        pred_p = td_p / "answer.json"
        if raw_bytes is not None:
            pred_p.write_bytes(raw_bytes)
        rew_p = td_p / "reward.txt"
        rep_p = td_p / "report.json"
        proc = subprocess.run(
            [
                sys.executable,
                str(EVAL_PATH),
                "--gt",
                str(GT_PATH),
                "--pred",
                str(pred_p),
                "--reward",
                str(rew_p),
                "--report",
                str(rep_p),
            ],
            capture_output=True,
            text=True,
        )
        assert proc.returncode == 0, f"evaluate.py crashed (rc={proc.returncode}): {proc.stderr}"
        assert rew_p.is_file() and rep_p.is_file(), "missing reward.txt or report.json"
        assert not (td_p / "reward.json").exists(), "reward.json must NEVER be written"
        rew_txt = rew_p.read_text(encoding="utf-8").strip()
        assert rew_txt in {"0", "1"}, f"non-binary reward: {rew_txt!r}"
        return proc.returncode, int(rew_txt), json.loads(rep_p.read_text(encoding="utf-8"))


def main() -> int:
    gt = json.loads(GT_PATH.read_text(encoding="utf-8"))
    tests_run = 0

    def check(name: str, raw: bytes | None, exp_reward: int, exp_valid: bool | None = None) -> None:
        nonlocal tests_run
        rc, rew, rep = run_eval(raw)
        assert rc == 0, f"{name}: non-zero exit {rc}"
        assert rew == exp_reward, f"{name}: expected reward={exp_reward}, got {rew} (report={rep})"
        if exp_valid is not None:
            assert rep["valid"] is exp_valid, f"{name}: expected valid={exp_valid}, got {rep['valid']}"
        tests_run += 1
        print(f"  [PASS] {name}")

    # 1. Exact oracle answer passes
    check("exact_oracle", json.dumps(gt).encode("utf-8"), 1, True)

    # 2. Reversed key order passes
    rev = {"clips": {c: dict(reversed(list(ps.items()))) for c, ps in reversed(list(gt["clips"].items()))}}
    check("reversed_key_order", json.dumps(rev).encode("utf-8"), 1, True)

    # 3. Single probe flip fails (49/50 -> reward=0)
    one_wrong = copy.deepcopy(gt)
    c0 = sorted(one_wrong["clips"])[0]
    p0 = sorted(one_wrong["clips"][c0])[0]
    one_wrong["clips"][c0][p0] = "OM" if one_wrong["clips"][c0][p0] != "OM" else "LAD"
    check("one_probe_wrong_49_of_50", json.dumps(one_wrong).encode("utf-8"), 0, True)

    # 4. Blind majority baseline
    all_lad = {"clips": {c: {p: "LAD" for p in ps} for c, ps in gt["clips"].items()}}
    check("blind_all_lad", json.dumps(all_lad).encode("utf-8"), 0, True)

    # 5-12. File/syntax/container malformed cases
    check("missing_file", None, 0, False)
    check("empty_file", b"", 0, False)
    check("whitespace_only", b"   \n\t  ", 0, False)
    check("invalid_utf8", b"\xff\xfe\x00\x01", 0, False)
    check("malformed_json", b'{"clips": {', 0, False)
    check("top_level_list", b"[]", 0, False)
    check("top_level_null", b"null", 0, False)
    check("deep_nested_brackets", b"[" * 2500 + b"]" * 2500, 0, False)

    # 13-17. Schema completeness checks
    extra_top = copy.deepcopy(gt); extra_top["extra"] = 1
    check("extra_top_level_key", json.dumps(extra_top).encode("utf-8"), 0, False)

    miss_clip = copy.deepcopy(gt); del miss_clip["clips"]["clip_10"]
    check("missing_clip_key", json.dumps(miss_clip).encode("utf-8"), 0, False)

    extra_clip = copy.deepcopy(gt); extra_clip["clips"]["clip_11"] = copy.deepcopy(gt["clips"]["clip_01"])
    check("extra_clip_key", json.dumps(extra_clip).encode("utf-8"), 0, False)

    miss_probe = copy.deepcopy(gt); del miss_probe["clips"]["clip_01"]["P05"]
    check("missing_probe_key", json.dumps(miss_probe).encode("utf-8"), 0, False)

    extra_probe = copy.deepcopy(gt); extra_probe["clips"]["clip_01"]["P06"] = "LAD"
    check("extra_probe_key", json.dumps(extra_probe).encode("utf-8"), 0, False)

    # 18-21. Duplicate & whitespace-colliding JSON keys
    gt_raw = json.dumps(gt)
    gt_c1p1 = gt["clips"]["clip_01"]["P01"]
    alt_lbl = "PLB" if gt_c1p1 != "PLB" else "LAD"
    dup_probe_raw = gt_raw.replace(f'"P01": "{gt_c1p1}"', f'"P01": "{alt_lbl}", "P01": "{gt_c1p1}"', 1)
    check("duplicate_probe_key", dup_probe_raw.encode("utf-8"), 0, False)

    ws_coll_raw = gt_raw.replace(f'"P01": "{gt_c1p1}"', f'" P01 ": "{alt_lbl}", "P01": "{gt_c1p1}"', 1)
    check("whitespace_colliding_key", ws_coll_raw.encode("utf-8"), 0, False)

    ws_pad_raw = gt_raw.replace('"P01":', '" P01 ":', 1)
    check("whitespace_padded_key", ws_pad_raw.encode("utf-8"), 0, False)

    dup_top_raw = '{"clips": {}, ' + gt_raw[1:]
    check("duplicate_top_key", dup_top_raw.encode("utf-8"), 0, False)

    # 22-23. Non-finite JSON tokens
    check("json_nan_rejected", gt_raw.replace(f'"{gt_c1p1}"', "NaN", 1).encode("utf-8"), 0, False)
    check("json_inf_rejected", gt_raw.replace(f'"{gt_c1p1}"', "-Infinity", 1).encode("utf-8"), 0, False)

    # 24-28. Wrong value types
    for bname, bval in [("val_null", None), ("val_bool", True), ("val_int", 6), ("val_list", ["LAD"]), ("val_dict", {"c": "LAD"})]:
        bad = copy.deepcopy(gt)
        bad["clips"]["clip_01"]["P01"] = bval
        check(bname, json.dumps(bad).encode("utf-8"), 0, False)

    # 29-31. Case mismatch, whitespace-padded value, unknown class
    for bname, bval in [("case_mismatch", "lad"), ("padded_label", " LAD "), ("unknown_label", "LM")]:
        bad = copy.deepcopy(gt)
        bad["clips"]["clip_01"]["P01"] = bval
        check(bname, json.dumps(bad).encode("utf-8"), 0, False)

    # 32. End-to-end test.sh smoke
    with tempfile.TemporaryDirectory() as td:
        ws = Path(td) / "ws"; lg = Path(td) / "logs"; ws.mkdir()
        (ws / "answer.json").write_text(json.dumps(gt), encoding="utf-8")
        proc = subprocess.run(
            ["bash", str(TEST_SH)],
            env={"PATH": "/usr/bin:/bin:/opt/homebrew/bin", "VLE_WORKSPACE_DIR": str(ws), "VLE_LOG_DIR": str(lg), "VLE_PYTHON": sys.executable},
            capture_output=True, text=True,
        )
        assert proc.returncode == 0, f"test.sh failed: {proc.stdout}\n{proc.stderr}"
        assert (lg / "reward.txt").read_text(encoding="utf-8").strip() == "1"
        assert (lg / "report.json").is_file() and not (lg / "reward.json").exists()
        tests_run += 1
        print("  [PASS] test_sh_end_to_end_oracle")

    print(f"\nALL {tests_run} VERIFIER EDGE-CASE TESTS PASSED.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
