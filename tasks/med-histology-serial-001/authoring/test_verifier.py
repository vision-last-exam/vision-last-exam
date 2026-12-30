#!/usr/bin/env python3
"""Comprehensive 83-case fuzz, exact Decimal boundary, and bijection/schema regression suite for tests/evaluate.py."""

from __future__ import annotations

import copy
import json
import os
import subprocess
import sys
import tempfile
from collections.abc import Callable
from pathlib import Path

TASK_DIR = Path(__file__).resolve().parent.parent
GT_PATH = TASK_DIR / "tests" / "gt.json"
TEST_SH = TASK_DIR / "tests" / "test.sh"


def run_eval(pred_setup: Callable[[Path], object], expect_reward: int, expect_valid: bool | None = None) -> tuple[bool, str]:
    with tempfile.TemporaryDirectory() as td:
        ws = Path(td) / "ws"
        lg = Path(td) / "lg"
        ws.mkdir()
        lg.mkdir()
        pred_path = ws / "answer.json"
        pred_setup(pred_path)
        env = dict(os.environ)
        env["VLE_WORKSPACE_DIR"] = str(ws)
        env["VLE_LOG_DIR"] = str(lg)
        env["VLE_PYTHON"] = sys.executable
        proc = subprocess.run(["bash", str(TEST_SH)], env=env, capture_output=True, text=True, timeout=30)
        if proc.returncode != 0:
            return False, f"test.sh exited {proc.returncode}: {proc.stderr}"
        rew_p = lg / "reward.txt"
        rep_p = lg / "report.json"
        if not rew_p.is_file() or not rep_p.is_file():
            return False, "missing reward.txt or report.json"
        if (lg / "reward.json").exists():
            return False, "must not create reward.json"
        rew_txt = rew_p.read_text(encoding="utf-8").strip()
        if rew_txt not in {"0", "1"}:
            return False, f"non-binary reward.txt: {rew_txt!r}"
        rew = int(rew_txt)
        rep = json.loads(rep_p.read_text(encoding="utf-8"))
        if rew != expect_reward:
            return False, f"expected reward={expect_reward}, got {rew} (err={rep.get('error')})"
        if expect_valid is not None and rep.get("valid") != expect_valid:
            return False, f"expected valid={expect_valid}, got {rep.get('valid')}"
        return True, "ok"


def main() -> int:
    gt = json.loads(GT_PATH.read_text(encoding="utf-8"))
    oracle = copy.deepcopy(gt["ground_truth"])
    hes_ids: list[str] = list(gt["hes_ids"])

    cases: list[tuple[str, Callable[[Path], object], int, bool | None]] = []

    def add(name: str, fn: Callable[[Path], object], rew: int, valid: bool | None = None) -> None:
        cases.append((name, fn, rew, valid))

    def write_obj(obj: object) -> Callable[[Path], object]:
        return lambda p: p.write_text(json.dumps(obj), encoding="utf-8")

    def write_raw(txt: str) -> Callable[[Path], object]:
        return lambda p: p.write_text(txt, encoding="utf-8")

    ora_raw = json.dumps(oracle)

    # 1. Exact oracle, key reordering, scientific notation, and exact Decimal +-30.0 deg circular boundary checks
    add("oracle_exact", write_obj(oracle), 1, True)

    rev_oracle = {k: oracle[k] for k in reversed(hes_ids)}
    add("oracle_reversed_key_order", write_obj(rev_oracle), 1, True)
    add("angle_scientific_notation_pass", write_raw(ora_raw.replace("133.9", "1.339e2", 1)), 1, True)

    # Exact inclusive +30.0 and -30.0 boundaries pass (no float drift!)
    o_plus30 = copy.deepcopy(oracle)
    o_plus30["hes_01"]["ccw_deg"] = round((oracle["hes_01"]["ccw_deg"] + 30.0) % 360.0, 1)
    add("angle_exact_plus_30_pass", write_obj(o_plus30), 1, True)

    o_minus30 = copy.deepcopy(oracle)
    o_minus30["hes_04"]["ccw_deg"] = round((oracle["hes_04"]["ccw_deg"] - 30.0) % 360.0, 1)
    add("angle_exact_minus_30_pass", write_obj(o_minus30), 1, True)

    o_wrap_pass = copy.deepcopy(oracle)
    o_wrap_pass["hes_02"]["ccw_deg"] = 344.6
    add("angle_wrap_pass", write_obj(o_wrap_pass), 1, True)

    # Sub-1e-16 exact Decimal precision checks (no float64 rounding pass/fail leaks!)
    add("angle_over_30_plus_1e17_fail", write_raw(ora_raw.replace("133.9", "163.90000000000000001", 1)), 0, True)
    add("angle_below_360_1e17_valid_fail", write_raw(ora_raw.replace("133.9", "359.99999999999999999", 1)), 0, True)

    o_over = copy.deepcopy(oracle)
    o_over["hes_01"]["ccw_deg"] = round((oracle["hes_01"]["ccw_deg"] + 30.01) % 360.0, 2)
    add("angle_over_30_01_fail", write_obj(o_over), 0, True)

    o_under = copy.deepcopy(oracle)
    o_under["hes_04"]["ccw_deg"] = round((oracle["hes_04"]["ccw_deg"] - 30.01) % 360.0, 2)
    add("angle_under_30_01_fail", write_obj(o_under), 0, True)

    o_opp = copy.deepcopy(oracle)
    o_opp["hes_03"]["ccw_deg"] = round((oracle["hes_03"]["ccw_deg"] + 180.0) % 360.0, 1)
    add("angle_opposite_180_fail", write_obj(o_opp), 0, True)

    o_int_ang = copy.deepcopy(oracle)
    for hid in hes_ids:
        o_int_ang[hid]["ccw_deg"] = int(round(oracle[hid]["ccw_deg"])) % 360
    add("angle_int_values_pass", write_obj(o_int_ang), 1, True)

    # Flip 1 chirality on each item -> valid=True, reward=0
    for hid in hes_ids:
        o = copy.deepcopy(oracle)
        o[hid]["chirality"] = "flipped" if o[hid]["chirality"] == "unflipped" else "unflipped"
        add(f"one_wrong_chirality_{hid}", write_obj(o), 0, True)

    # Swap 2 ihc_ids (still valid bijection!) -> valid=True, reward=0
    for a, b in [("hes_01", "hes_02"), ("hes_03", "hes_04"), ("hes_04", "hes_05")]:
        o = copy.deepcopy(oracle)
        o[a]["ihc_id"], o[b]["ihc_id"] = o[b]["ihc_id"], o[a]["ihc_id"]
        add(f"swap_pair_{a}_{b}", write_obj(o), 0, True)

    # All chiralities flipped -> valid=True, reward=0
    o_all_inv = copy.deepcopy(oracle)
    for hid in hes_ids:
        o_all_inv[hid]["chirality"] = "flipped" if o_all_inv[hid]["chirality"] == "unflipped" else "unflipped"
    add("all_chiralities_inverted", write_obj(o_all_inv), 0, True)

    # Non-bijective duplicate ihc_id -> invalid, reward=0
    o_dup_ihc = copy.deepcopy(oracle)
    o_dup_ihc["hes_02"]["ihc_id"] = o_dup_ihc["hes_01"]["ihc_id"]
    add("non_bijective_dup_ihc_id", write_obj(o_dup_ihc), 0, False)

    o_all_same = copy.deepcopy(oracle)
    for hid in hes_ids:
        o_all_same[hid]["ihc_id"] = "ihc_01"
    add("non_bijective_all_ihc_01", write_obj(o_all_same), 0, False)

    # 2. File & encoding edge cases
    add("missing_file", lambda p: None, 0, False)
    add("dir_instead_of_file", lambda p: p.mkdir(), 0, False)
    add("empty_file", write_raw(""), 0, False)
    add("whitespace_only", write_raw("   \n\t "), 0, False)
    add("utf8_bom", lambda p: p.write_bytes(b"\xef\xbb\xbf" + ora_raw.encode("utf-8")), 0, False)
    add("symlink_to_gt", lambda p: p.symlink_to(GT_PATH), 0, False)
    add("non_utf8_bytes", lambda p: p.write_bytes(b"\xff\xfe\x00\x80"), 0, False)
    add("oversized_file", lambda p: p.write_bytes(b" " * (1024 * 1024 + 10)), 0, False)
    add("malformed_json_open", write_raw("{bad"), 0, False)
    add("trailing_garbage", write_raw(ora_raw + " extra"), 0, False)

    # 3. Wrong root types
    for rname, rtxt in [
        ("root_null", "null"),
        ("root_list", "[]"),
        ("root_int", "42"),
        ("root_str", '"hello"'),
        ("root_bool", "true"),
        ("root_empty_obj", "{}"),
    ]:
        add(rname, write_raw(rtxt), 0, False)

    # 4. Non-standard JSON constants & overflow
    for cname, const in [("nan", "NaN"), ("inf", "Infinity"), ("neg_inf", "-Infinity"), ("overflow_1e309", "1e309")]:
        add(f"const_{cname}", write_raw(ora_raw.replace("133.9", const, 1)), 0, False)

    # 5. Duplicate & whitespace-colliding keys
    add("dup_top_key", write_raw(ora_raw.replace('"hes_01":', '"hes_01": null, "hes_01":', 1)), 0, False)
    add("dup_inner_key", write_raw(ora_raw.replace('"ihc_id":', '"ihc_id": "ihc_01", "ihc_id":', 1)), 0, False)
    add("ws_colliding_top_key", write_raw(ora_raw.replace('"hes_01":', '"hes_01 ": null, "hes_01":', 1)), 0, False)
    add("ws_padded_top_key", write_raw(ora_raw.replace('"hes_01":', '" hes_01":', 1)), 0, False)
    add("ws_nbsp_top_key", write_raw(ora_raw.replace('"hes_01":', '"hes_01\\u00a0":', 1)), 0, False)
    add("ws_padded_inner_key", write_raw(ora_raw.replace('"ccw_deg":', '" ccw_deg":', 1)), 0, False)

    # 6. Missing / extra keys
    o_m = copy.deepcopy(oracle)
    del o_m["hes_05"]
    add("missing_hes_05", write_obj(o_m), 0, False)

    o_x = copy.deepcopy(oracle)
    o_x["hes_06"] = {"ihc_id": "ihc_01", "chirality": "flipped", "ccw_deg": 10.0}
    add("extra_hes_06", write_obj(o_x), 0, False)

    o_mi = copy.deepcopy(oracle)
    del o_mi["hes_01"]["ccw_deg"]
    add("missing_ccw_deg_key", write_obj(o_mi), 0, False)

    o_xi = copy.deepcopy(oracle)
    o_xi["hes_01"]["shift_px"] = 5
    add("extra_shift_key", write_obj(o_xi), 0, False)

    # 7. Invalid labels, angle bounds, & value types
    for lname, bad_m in [
        ("bad_ihc_upper", "IHC_03"),
        ("bad_ihc_ws", "ihc_03 "),
        ("bad_ihc_00", "ihc_00"),
        ("bad_ihc_06", "ihc_06"),
        ("bad_ihc_int", 3),
        ("bad_ihc_null", None),
        ("bad_ihc_bool", True),
        ("bad_ihc_list", ["ihc_03"]),
    ]:
        o = copy.deepcopy(oracle)
        o["hes_01"]["ihc_id"] = bad_m
        add(lname, write_obj(o), 0, False)

    for cname, bad_c in [
        ("bad_chir_upper", "UNFLIPPED"),
        ("bad_chir_ws", " flipped"),
        ("bad_chir_mirror", "mirrored"),
        ("bad_chir_bool", True),
        ("bad_chir_int", 1),
        ("bad_chir_null", None),
    ]:
        o = copy.deepcopy(oracle)
        o["hes_01"]["chirality"] = bad_c
        add(cname, write_obj(o), 0, False)

    for aname, bad_a in [
        ("bad_ang_neg", -0.1),
        ("bad_ang_360", 360.0),
        ("bad_ang_720", 720.0),
        ("bad_ang_str", "133.9"),
        ("bad_ang_bool_true", True),
        ("bad_ang_bool_false", False),
        ("bad_ang_null", None),
        ("bad_ang_list", [133.9]),
    ]:
        o = copy.deepcopy(oracle)
        o["hes_01"]["ccw_deg"] = bad_a
        add(aname, write_obj(o), 0, False)

    for ename, bad_e in [
        ("entry_list", ["ihc_03", "unflipped", 133.9]),
        ("entry_str", "ihc_03"),
        ("entry_null", None),
        ("entry_int", 1),
    ]:
        o = copy.deepcopy(oracle)
        o["hes_01"] = bad_e
        add(ename, write_obj(o), 0, False)

    # 8. Extreme values (400-digit & 10,000-digit int, unpaired UTF-16 surrogates)
    add("extreme_huge_int_400", write_raw(ora_raw.replace("133.9", "9" * 400, 1)), 0, False)
    add("extreme_huge_int_10000", write_raw(ora_raw.replace("133.9", "9" * 10000, 1)), 0, False)
    add("extreme_surrogate_key", write_raw(ora_raw.replace('"hes_01"', '"\\ud800"', 1)), 0, False)
    add("extreme_surrogate_val", write_raw(ora_raw.replace('"ihc_03"', '"\\ud800"', 1)), 0, False)

    passed = 0
    failed = []
    for name, fn, exp_rew, exp_val in cases:
        ok, msg = run_eval(fn, exp_rew, exp_val)
        if ok:
            passed += 1
        else:
            failed.append((name, msg))
            print(f"FAIL [{name}]: {msg}")

    print(f"Verifier fuzz suite: {passed}/{len(cases)} PASSED")
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
