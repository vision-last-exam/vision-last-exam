#!/usr/bin/env python3
"""Exhaustive 60+ edge-case fuzz & regression test suite for tests/evaluate.py."""

from __future__ import annotations

import copy
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

TASK_DIR = Path(__file__).resolve().parent.parent
TEST_SH = TASK_DIR / "tests" / "test.sh"
GT_PATH = TASK_DIR / "tests" / "gt.json"


def run_case(payload: bytes | str | None, *, symlink: bool = False, directory: bool = False) -> tuple[int, float, dict]:
    with tempfile.TemporaryDirectory() as td:
        ws = Path(td) / "ws"
        lg = Path(td) / "log"
        ws.mkdir()
        lg.mkdir()
        ans = ws / "answer.json"
        if directory:
            ans.mkdir()
        elif symlink:
            target = Path(td) / "target.json"
            target.write_text(json.dumps({"cases": json.loads(GT_PATH.read_text())["cases"]}), encoding="utf-8")
            ans.symlink_to(target)
        elif payload is not None:
            if isinstance(payload, bytes):
                ans.write_bytes(payload)
            else:
                ans.write_text(payload, encoding="utf-8")
        env = dict(os.environ, VLE_WORKSPACE_DIR=str(ws), VLE_LOG_DIR=str(lg), VLE_PYTHON=sys.executable)
        proc = subprocess.run(["bash", str(TEST_SH)], check=False, env=env, capture_output=True, text=True, timeout=20)
        rew_txt = (lg / "reward.txt").read_text(encoding="utf-8").strip() if (lg / "reward.txt").is_file() else ""
        rep = json.loads((lg / "report.json").read_text(encoding="utf-8")) if (lg / "report.json").is_file() else {}
        return proc.returncode, (float(rew_txt) if rew_txt else -1.0), rep


def main() -> int:
    gt_cases = json.loads(GT_PATH.read_text(encoding="utf-8"))["cases"]
    valid_obj = {"cases": gt_cases}
    tests: list[tuple[str, bytes | str | None, float, dict]] = []

    # 1. Exact oracle must pass
    tests.append(("exact_oracle", json.dumps(valid_obj), 1.0, {}))
    tests.append(("exact_oracle_pretty_utf8", json.dumps(valid_obj, indent=2) + "\n", 1.0, {}))

    # 2. Missing / filesystem / oversized / binary / malformed JSON
    tests.append(("missing_file", None, 0.0, {}))
    tests.append(("empty_file", "", 0.0, {}))
    tests.append(("whitespace_only", "   \n\t  ", 0.0, {}))
    tests.append(("symlink_to_valid", None, 0.0, {"symlink": True}))
    tests.append(("directory_answer", None, 0.0, {"directory": True}))
    tests.append(("invalid_utf8", b"\xff\xfe\xfd", 0.0, {}))
    tests.append(("oversized_json", " " * 70000 + json.dumps(valid_obj), 0.0, {}))
    tests.append(("truncated_json", '{"cases": {"case_01": ["clip_a"', 0.0, {}))
    tests.append(("trailing_garbage", json.dumps(valid_obj) + " trailing", 0.0, {}))
    tests.append(("null_root", "null", 0.0, {}))
    tests.append(("list_root", "[]", 0.0, {}))
    tests.append(("int_root", "42", 0.0, {}))
    tests.append(("str_root", '"cases"', 0.0, {}))
    tests.append(("bool_root", "true", 0.0, {}))

    # 3. Non-standard constants, duplicate keys, whitespace-colliding keys, surrogates, huge ints
    tests.append(("nan_root_val", '{"cases": NaN}', 0.0, {}))
    tests.append(("inf_root_val", '{"cases": Infinity}', 0.0, {}))
    tests.append(("neg_inf_root_val", '{"cases": -Infinity}', 0.0, {}))
    tests.append(("nan_nested_val", '{"cases": {"case_01": [NaN]}}', 0.0, {}))
    tests.append(("dup_top_key", '{"cases": null, "cases": ' + json.dumps(gt_cases) + "}", 0.0, {}))
    tests.append(("dup_nested_key", '{"cases": {"case_01": null, ' + json.dumps(gt_cases)[1:] + "}", 0.0, {}))
    tests.append(("ws_colliding_top_key", '{"cases": ' + json.dumps(gt_cases) + ', " cases ": null}', 0.0, {}))
    tests.append(("ws_colliding_nested_key", '{"cases": {"case_01 ": [], ' + json.dumps(gt_cases)[1:] + "}", 0.0, {}))
    tests.append(("unpaired_surrogate_val", '{"cases": {"case_01": ["\\ud800","clip_b","clip_c","clip_d","clip_e","clip_f","clip_g"]}}', 0.0, {}))
    tests.append(("unpaired_surrogate_key", '{"cases": {"\\ud800": []}}', 0.0, {}))
    tests.append(("huge_integer_item", '{"cases": {"case_01": [' + "9" * 400 + "]}}", 0.0, {}))
    tests.append(("deeply_nested_json", "[" * 1500 + "]" * 1500, 0.0, {}))

    # 4. Root & cases schema violations
    tests.append(("empty_object", "{}", 0.0, {}))
    tests.append(("extra_root_key", json.dumps({"cases": gt_cases, "extra": 1}), 0.0, {}))
    tests.append(("cases_null", json.dumps({"cases": None}), 0.0, {}))
    tests.append(("cases_list", json.dumps({"cases": []}), 0.0, {}))
    tests.append(("cases_empty_dict", json.dumps({"cases": {}}), 0.0, {}))

    for drop_c in sorted(gt_cases):
        m = copy.deepcopy(gt_cases)
        del m[drop_c]
        tests.append((f"missing_{drop_c}", json.dumps({"cases": m}), 0.0, {}))

    extra_c = copy.deepcopy(gt_cases)
    extra_c["case_05"] = list(gt_cases["case_01"])
    tests.append(("extra_case_05", json.dumps({"cases": extra_c}), 0.0, {}))

    # 5. Per-case list type, length, bijection, whitespace, case-sensitivity violations
    for bad_name, bad_val in [
        ("case_null", None),
        ("case_dict", {"0": "clip_a"}),
        ("case_str", "clip_a,clip_b,clip_c,clip_d,clip_e,clip_f,clip_g"),
        ("case_int", 123),
        ("case_too_short", gt_cases["case_01"][:6]),
        ("case_too_long", gt_cases["case_01"] + ["clip_a"]),
        ("case_empty_list", []),
        ("case_dup_clip", [gt_cases["case_01"][0]] * 7),
        ("case_dup_replace_one", gt_cases["case_01"][:6] + [gt_cases["case_01"][0]]),
        ("case_unknown_clip", gt_cases["case_01"][:6] + ["clip_h"]),
        ("case_ws_padded", [" " + gt_cases["case_01"][0]] + gt_cases["case_01"][1:]),
        ("case_ws_trailing", [gt_cases["case_01"][0] + "\n"] + gt_cases["case_01"][1:]),
        ("case_uppercase", [gt_cases["case_01"][0].upper()] + gt_cases["case_01"][1:]),
        ("case_mp4_suffix", [x + ".mp4" for x in gt_cases["case_01"]]),
        ("case_int_elem", [1, 2, 3, 4, 5, 6, 7]),
        ("case_bool_elem", [True, "clip_b", "clip_c", "clip_d", "clip_e", "clip_f", "clip_g"]),
        ("case_null_elem", [None, "clip_b", "clip_c", "clip_d", "clip_e", "clip_f", "clip_g"]),
    ]:
        m = copy.deepcopy(gt_cases)
        m["case_01"] = bad_val
        tests.append((bad_name, json.dumps({"cases": m}), 0.0, {}))

    # 6. All single-swap near-miss permutations across all 4 cases (4 * 3 = 12 tests -> all must score 0!)
    for cid in sorted(gt_cases):
        for i, j in [(0, 1), (2, 3), (5, 6)]:
            m = copy.deepcopy(gt_cases)
            seq = list(m[cid])
            seq[i], seq[j] = seq[j], seq[i]
            m[cid] = seq
            tests.append((f"single_swap_{cid}_{i}_{j}", json.dumps({"cases": m}), 0.0, {}))

    # 7. Reversed & cyclic shifts
    rev_all = {c: list(reversed(v)) for c, v in gt_cases.items()}
    tests.append(("all_reversed", json.dumps({"cases": rev_all}), 0.0, {}))
    rot_one = copy.deepcopy(gt_cases)
    rot_one["case_04"] = rot_one["case_04"][1:] + rot_one["case_04"][:1]
    tests.append(("cyclic_shift_case_04", json.dumps({"cases": rot_one}), 0.0, {}))

    passed = 0
    failed = 0
    for name, payload, exp_rew, kw in tests:
        rc, rew, rep = run_case(payload, **kw)
        ok = (rc == 0) and (rew == exp_rew)
        if ok:
            passed += 1
        else:
            failed += 1
            print(f"[FAIL] {name}: expected rc=0 reward={exp_rew}, got rc={rc} reward={rew} err={rep.get('error')}")

    print(f"Verifier fuzz suite complete: {passed}/{len(tests)} passed, {failed} failed.")
    return 0 if failed == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
