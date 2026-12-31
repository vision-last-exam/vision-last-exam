#!/usr/bin/env python3
"""Comprehensive 59-case fuzz and robustness test suite for tests/evaluate.py."""

from __future__ import annotations

import json
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any

TASK_DIR = Path(__file__).resolve().parent.parent
EVAL_PY = TASK_DIR / "tests" / "evaluate.py"
GT_JSON = TASK_DIR / "tests" / "gt.json"


def _run_case(raw_bytes: bytes | None, is_dir: bool = False) -> tuple[int, str, dict[str, Any]]:
    with tempfile.TemporaryDirectory() as td:
        tmp = Path(td)
        ans = tmp / "answer.json"
        rew = tmp / "reward.txt"
        rep = tmp / "report.json"
        if is_dir:
            ans.mkdir()
        elif raw_bytes is not None:
            ans.write_bytes(raw_bytes)
        proc = subprocess.run(
            [
                sys.executable,
                str(EVAL_PY),
                "--answer",
                str(ans),
                "--gt",
                str(GT_JSON),
                "--reward",
                str(rew),
                "--report",
                str(rep),
            ],
            capture_output=True,
            text=True,
            check=False,
        )
        return proc.returncode, rew.read_text(encoding="utf-8").strip(), json.loads(rep.read_text(encoding="utf-8"))


def main() -> int:
    gt = json.loads(GT_JSON.read_text(encoding="utf-8"))
    gt_order: list[str] = gt["ordered_ids"]

    cases: list[tuple[str, bytes | None, bool, int, bool]] = [
        # (name, payload_bytes, is_dir, expected_reward, expected_valid)
        ("exact_gt", json.dumps({"ordered_ids": gt_order}).encode(), False, 1, True),
        ("exact_gt_compact", json.dumps({"ordered_ids": gt_order}, separators=(",", ":")).encode(), False, 1, True),
        ("exact_gt_pretty", (json.dumps({"ordered_ids": gt_order}, indent=4) + "\n\n").encode(), False, 1, True),
        ("reverse_order", json.dumps({"ordered_ids": list(reversed(gt_order))}).encode(), False, 0, True),
        ("lex_order", json.dumps({"ordered_ids": [f"obs_{i:02d}" for i in range(1, 13)]}).encode(), False, 0, True),
        ("missing_file", None, False, 0, False),
        ("answer_is_directory", None, True, 0, False),
        ("empty_file", b"", False, 0, False),
        ("whitespace_only", b"   \n\t  ", False, 0, False),
        ("invalid_utf8", b"\xff\xfe\x00\x01", False, 0, False),
        ("utf8_bom_exact", b"\xef\xbb\xbf" + json.dumps({"ordered_ids": gt_order}).encode(), False, 0, False),
        ("truncated_json", b'{"ordered_ids": ["obs_01"', False, 0, False),
        ("trailing_garbage", (json.dumps({"ordered_ids": gt_order}) + " extra").encode(), False, 0, False),
        ("top_level_list", json.dumps(gt_order).encode(), False, 0, False),
        ("top_level_null", b"null", False, 0, False),
        ("top_level_int", b"123", False, 0, False),
        ("top_level_bool", b"true", False, 0, False),
        ("top_level_string", b'"obs_01"', False, 0, False),
        ("empty_object", b"{}", False, 0, False),
        ("wrong_key_name", json.dumps({"order": gt_order}).encode(), False, 0, False),
        ("extra_key", json.dumps({"ordered_ids": gt_order, "extra": 1}).encode(), False, 0, False),
        ("extra_null_key", json.dumps({"ordered_ids": gt_order, "notes": None}).encode(), False, 0, False),
        (
            "duplicate_key_valid_second",
            (f'{{"ordered_ids": [], "ordered_ids": {json.dumps(gt_order)}}}').encode(),
            False,
            0,
            False,
        ),
        (
            "duplicate_key_valid_first",
            (f'{{"ordered_ids": {json.dumps(gt_order)}, "ordered_ids": []}}').encode(),
            False,
            0,
            False,
        ),
        (
            "whitespace_padded_key",
            json.dumps({" ordered_ids ": gt_order}).encode(),
            False,
            0,
            False,
        ),
        (
            "whitespace_colliding_keys",
            (f'{{"ordered_ids": {json.dumps(gt_order)}, " ordered_ids": {json.dumps(gt_order)}}}').encode(),
            False,
            0,
            False,
        ),
        ("nan_constant", b'{"ordered_ids": [NaN]}', False, 0, False),
        ("inf_constant", b'{"ordered_ids": [Infinity]}', False, 0, False),
        ("neg_inf_constant", b'{"ordered_ids": [-Infinity]}', False, 0, False),
        ("value_not_list_dict", json.dumps({"ordered_ids": {"a": 1}}).encode(), False, 0, False),
        ("value_not_list_str", json.dumps({"ordered_ids": "obs_01"}).encode(), False, 0, False),
        ("value_not_list_null", json.dumps({"ordered_ids": None}).encode(), False, 0, False),
        ("too_short_11", json.dumps({"ordered_ids": gt_order[:11]}).encode(), False, 0, False),
        ("too_long_13", json.dumps({"ordered_ids": gt_order + ["obs_01"]}).encode(), False, 0, False),
        ("empty_list", json.dumps({"ordered_ids": []}).encode(), False, 0, False),
        ("duplicate_id_in_list", json.dumps({"ordered_ids": gt_order[:11] + [gt_order[0]]}).encode(), False, 0, False),
        ("unknown_id_in_list", json.dumps({"ordered_ids": gt_order[:11] + ["obs_99"]}).encode(), False, 0, False),
        ("uppercase_id", json.dumps({"ordered_ids": [gt_order[0].upper()] + gt_order[1:]}).encode(), False, 0, False),
        ("padded_id", json.dumps({"ordered_ids": [f" {gt_order[0]} "] + gt_order[1:]}).encode(), False, 0, False),
        ("png_extension_id", json.dumps({"ordered_ids": [f"{gt_order[0]}.png"] + gt_order[1:]}).encode(), False, 0, False),
        ("int_in_list", json.dumps({"ordered_ids": [1] + gt_order[1:]}).encode(), False, 0, False),
        ("bool_in_list", json.dumps({"ordered_ids": [True] + gt_order[1:]}).encode(), False, 0, False),
        ("null_in_list", json.dumps({"ordered_ids": [None] + gt_order[1:]}).encode(), False, 0, False),
        ("nested_list_elem", json.dumps({"ordered_ids": [[gt_order[0]]] + gt_order[1:]}).encode(), False, 0, False),
        ("nested_dict_elem", json.dumps({"ordered_ids": [{"id": gt_order[0]}] + gt_order[1:]}).encode(), False, 0, False),
        ("oversized_payload", (b" " * (2 * 1024 * 1024)), False, 0, False),
        ("single_quotes_not_json", str({"ordered_ids": gt_order}).encode(), False, 0, False),
        ("trailing_comma_json", (f'{{"ordered_ids": {json.dumps(gt_order)},}}').encode(), False, 0, False),
    ]

    # Add all 11 adjacent-swap near-miss permutations (each must score reward=0, valid=True, exact=10, inversions=1!)
    for i in range(11):
        swapped = list(gt_order)
        swapped[i], swapped[i + 1] = swapped[i + 1], swapped[i]
        cases.append((f"adjacent_swap_{i}_{i + 1}", json.dumps({"ordered_ids": swapped}).encode(), False, 0, True))

    passed = 0
    for name, payload, is_dir, exp_rew, exp_valid in cases:
        rc, rew_str, rep = _run_case(payload, is_dir=is_dir)
        assert rc == 0, f"{name}: non-zero exit {rc}"
        assert rew_str == str(exp_rew), f"{name}: reward.txt={rew_str!r}, expected {exp_rew}"
        assert rep["reward"] == exp_rew, f"{name}: report reward={rep['reward']}, expected {exp_rew}"
        assert rep["valid_submission"] is exp_valid, f"{name}: valid={rep['valid_submission']}, expected {exp_valid}"
        if name.startswith("adjacent_swap_"):
            assert rep["exact_matches"] == 10, f"{name}: expected 10 exact matches, got {rep['exact_matches']}"
            assert rep["inversions"] == 1, f"{name}: expected 1 inversion, got {rep['inversions']}"
        passed += 1

    print(f"ALL {passed}/{len(cases)} verifier fuzz tests PASSED.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
