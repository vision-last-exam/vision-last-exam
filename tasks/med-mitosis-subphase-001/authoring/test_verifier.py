#!/usr/bin/env python3
"""Adversarial unit and fuzz test suite for med-mitosis-subphase-001 verifier.

Runs 54 adversarial test cases covering valid oracle, single-bit flips,
duplicate/whitespace-colliding keys, NaN/Infinity, schema corruption, case/
whitespace mutations, oversized/binary/non-UTF-8 files, missing/extra keys,
and exit-code stability.
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile

TASK_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EVAL_PY = os.path.join(TASK_DIR, "tests", "evaluate.py")
GT_PATH = os.path.join(TASK_DIR, "tests", "gt.json")


def run_eval(pred_content: bytes | str | None, *, make_dir: bool = False) -> tuple[int, str, dict]:
    with tempfile.TemporaryDirectory() as tmp:
        pred_path = os.path.join(tmp, "answer.json")
        reward_path = os.path.join(tmp, "reward.txt")
        report_path = os.path.join(tmp, "report.json")
        if make_dir:
            os.makedirs(pred_path)
        elif pred_content is not None:
            mode = "wb" if isinstance(pred_content, bytes) else "w"
            kwargs = {} if isinstance(pred_content, bytes) else {"encoding": "utf-8"}
            with open(pred_path, mode, **kwargs) as f:
                f.write(pred_content)
        proc = subprocess.run(
            [sys.executable, EVAL_PY, "--gt", GT_PATH, "--pred", pred_path, "--reward", reward_path, "--report", report_path],
            capture_output=True,
            text=True,
            check=False,
        )
        reward_str = open(reward_path, encoding="utf-8").read().strip() if os.path.exists(reward_path) else ""
        report = json.load(open(report_path, encoding="utf-8")) if os.path.exists(report_path) else {}
        return proc.returncode, reward_str, report


def main() -> int:
    gt = json.load(open(GT_PATH, encoding="utf-8"))
    oracle: dict[str, str] = dict(gt["answers"])
    valid_classes: list[str] = list(gt["valid_classes"])
    qids = sorted(oracle.keys())
    assert len(qids) == 16

    cases: list[tuple[str, bytes | str | None, int, bool]] = []
    # (name, payload, expected_reward, make_dir)

    # 1. Exact oracle (must PASS = 1)
    cases.append(("exact_oracle", json.dumps(oracle), 1, False))
    # 2. Exact oracle reversed key order (must PASS = 1)
    cases.append(("oracle_reversed_keys", json.dumps({k: oracle[k] for k in reversed(qids)}), 1, False))
    # 3. Exact oracle compact JSON with trailing newline (must PASS = 1)
    cases.append(("oracle_compact_json", json.dumps(oracle, separators=(",", ":")) + "\n", 1, False))

    # 4-10. Missing/empty/dir/binary/non-UTF-8/corrupt/oversized files
    cases.append(("missing_file", None, 0, False))
    cases.append(("empty_file", "", 0, False))
    cases.append(("whitespace_only_file", "   \n\t  ", 0, False))
    cases.append(("directory_as_file", None, 0, True))
    cases.append(("binary_garbage", b"\x89PNG\r\n\x1a\n\x00\xff\xfe\xfd", 0, False))
    cases.append(("invalid_utf8", b'{"cell_01": "\xff\xfe"}', 0, False))
    cases.append(("truncated_json", json.dumps(oracle)[:-10], 0, False))
    cases.append(("oversized_payload_2mb", (" " * (2 * 1024 * 1024)) + json.dumps(oracle), 0, False))

    # 11-17. Non-dict top-level types
    cases.append(("top_level_list", json.dumps([oracle]), 0, False))
    cases.append(("top_level_null", "null", 0, False))
    cases.append(("top_level_int", "42", 0, False))
    cases.append(("top_level_bool", "true", 0, False))
    cases.append(("top_level_string", '"metaphase"', 0, False))
    cases.append(("empty_dict", "{}", 0, False))
    cases.append(("nested_wrapper_dict", json.dumps({"answers": oracle}), 0, False))

    # 18-23. Duplicate keys, whitespace-colliding keys, NaN/Infinity
    dup_valid = json.dumps(oracle)[:-1] + f', "cell_01": "{oracle["cell_01"]}"}}'
    cases.append(("duplicate_key_same_value", dup_valid, 0, False))
    dup_diff = json.dumps(oracle)[:-1] + ', "cell_01": "atypical"}'
    cases.append(("duplicate_key_diff_value", dup_diff, 0, False))
    ws_collide = json.dumps(oracle)[:-1] + f', " cell_01 ": "{oracle["cell_01"]}"}}'
    cases.append(("whitespace_colliding_key", ws_collide, 0, False))
    ws_padded_key = {(" " + k if k == "cell_01" else k): v for k, v in oracle.items()}
    cases.append(("whitespace_padded_single_key", json.dumps(ws_padded_key), 0, False))
    cases.append(("json_nan_constant", '{"cell_01": NaN}', 0, False))
    cases.append(("json_infinity_constant", '{"cell_01": Infinity}', 0, False))
    cases.append(("json_neg_infinity_constant", '{"cell_01": -Infinity}', 0, False))

    # 24-28. Missing/extra/renamed keys
    d_miss1 = dict(oracle); d_miss1.pop(qids[-1])
    cases.append(("missing_one_key", json.dumps(d_miss1), 0, False))
    d_miss5 = {k: v for k, v in oracle.items() if k not in qids[:5]}
    cases.append(("missing_five_keys", json.dumps(d_miss5), 0, False))
    d_extra = dict(oracle); d_extra["cell_99"] = "metaphase"
    cases.append(("extra_key", json.dumps(d_extra), 0, False))
    d_extra_meta = dict(oracle); d_extra_meta["notes"] = "done"
    cases.append(("extra_metadata_key", json.dumps(d_extra_meta), 0, False))
    d_wrong_key = {k.replace("cell_", "q_"): v for k, v in oracle.items()}
    cases.append(("wrong_key_prefix", json.dumps(d_wrong_key), 0, False))

    # 29-39. Value type & token normalization attacks
    for name, bad_val in [
        ("val_uppercase", oracle["cell_01"].upper()),
        ("val_titlecase", oracle["cell_01"].title()),
        ("val_leading_space", " " + oracle["cell_01"]),
        ("val_trailing_space", oracle["cell_01"] + " "),
        ("val_trailing_newline", oracle["cell_01"] + "\n"),
        ("val_synonym_telophase", "telophase"),
        ("val_synonym_anaphase", "anaphase"),
        ("val_synonym_negative", "negative"),
        ("val_null", None),
        ("val_int", 1),
        ("val_bool", True),
        ("val_list", [oracle["cell_01"]]),
        ("val_dict", {"label": oracle["cell_01"]}),
        ("val_empty_str", ""),
    ]:
        d = dict(oracle)
        d["cell_01"] = bad_val  # type: ignore[assignment]
        cases.append((name, json.dumps(d), 0, False))

    # 43-50. Single-cell semantic flips (15/16 = MUST be reward=0!) across all 4 classes & positions
    for idx in [0, 4, 8, 12, 15]:
        qid = qids[idx]
        d = dict(oracle)
        wrong = [c for c in valid_classes if c != oracle[qid]][0]
        d[qid] = wrong
        cases.append((f"single_flip_{qid}", json.dumps(d), 0, False))

    # 51-54. Constant class predictions & pairwise swap
    for cls in valid_classes:
        cases.append((f"all_constant_{cls}", json.dumps({k: cls for k in qids}), 0, False))
    d_swap = dict(oracle)
    # Find two keys with different labels and swap
    q_a = qids[0]
    q_b = next(q for q in qids if oracle[q] != oracle[q_a])
    d_swap[q_a], d_swap[q_b] = d_swap[q_b], d_swap[q_a]
    cases.append(("swap_two_diff_cells", json.dumps(d_swap), 0, False))

    passed = 0
    for name, payload, exp_rew, make_dir in cases:
        rc, rew_str, report = run_eval(payload, make_dir=make_dir)
        ok = (rc == 0) and (rew_str == str(exp_rew)) and (report.get("reward") == exp_rew)
        if not ok:
            print(f"FAIL [{name}]: rc={rc}, rew={rew_str!r}, expected={exp_rew}, report={report}")
            return 1
        passed += 1

    print(f"ALL {passed}/{len(cases)} adversarial verifier tests PASSED (0 crashes, strict binary {{0, 1}} verified).")
    return 0


if __name__ == "__main__":
    sys.exit(main())
