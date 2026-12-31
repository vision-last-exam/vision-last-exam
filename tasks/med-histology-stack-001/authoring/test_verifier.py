#!/usr/bin/env python3
"""Comprehensive >= 65-case fuzz & exact-Decimal boundary test suite for
med-histology-stack-001 (3-section serial histopathology stack)."""

from __future__ import annotations

import copy
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

TASK_DIR = Path(__file__).resolve().parent.parent
EVAL_PY = TASK_DIR / "tests" / "evaluate.py"
TEST_SH = TASK_DIR / "tests" / "test.sh"
SOLVE_SH = TASK_DIR / "solution" / "solve.sh"
GT_PATH = TASK_DIR / "tests" / "gt.json"


def run_eval(raw_bytes: bytes | None, *, symlink: bool = False, is_dir: bool = False) -> tuple[int, int, dict]:
    with tempfile.TemporaryDirectory() as td:
        tp = Path(td)
        pred_p = tp / "answer.json"
        rew_p = tp / "reward.txt"
        rep_p = tp / "report.json"
        if is_dir:
            pred_p.mkdir()
        elif symlink:
            target = tp / "target.json"
            target.write_bytes(raw_bytes or b"{}")
            os.symlink(target, pred_p)
        elif raw_bytes is not None:
            pred_p.write_bytes(raw_bytes)
        proc = subprocess.run(
            [sys.executable, str(EVAL_PY), "--gt", str(GT_PATH), "--pred", str(pred_p), "--reward", str(rew_p), "--report", str(rep_p)],
            capture_output=True,
            text=True,
            check=False,
        )
        rew = int(rew_p.read_text(encoding="utf-8").strip()) if rew_p.is_file() else -1
        rep = json.loads(rep_p.read_text(encoding="utf-8")) if rep_p.is_file() else {}
        return proc.returncode, rew, rep


def main() -> int:
    gt = json.loads(GT_PATH.read_text(encoding="utf-8"))
    ref_ids: list[str] = list(gt["ref_ids"])
    gmap: dict[str, dict[str, str | float | int]] = gt["ground_truth"]
    tol = float(gt["angle_tolerance_deg"])
    assert tol == 25.0

    def valid_copy() -> dict[str, dict[str, object]]:
        return {k: dict(v) for k, v in gmap.items()}

    passed = 0
    failed: list[str] = []

    def check(name: str, expected_rew: int, raw: bytes | None, *, symlink: bool = False, is_dir: bool = False, expect_valid: bool | None = None) -> None:
        nonlocal passed
        rc, rew, rep = run_eval(raw, symlink=symlink, is_dir=is_dir)
        ok = (rc == 0) and (rew == expected_rew) and (expect_valid is None or rep.get("valid") is expect_valid)
        if ok:
            passed += 1
        else:
            failed.append(f"{name}: rc={rc} rew={rew} (exp {expected_rew}) valid={rep.get('valid')} err={rep.get('error')}")

    def jb(obj: object) -> bytes:
        return json.dumps(obj).encode("utf-8")

    # 1. Exact GT & solve.sh / test.sh integration
    check("exact_gt", 1, jb(valid_copy()), expect_valid=True)
    with tempfile.TemporaryDirectory() as td:
        ws = Path(td) / "ws"
        lg = Path(td) / "lg"
        env = dict(os.environ, VLE_WORKSPACE_DIR=str(ws), VLE_LOG_DIR=str(lg), VLE_PYTHON=sys.executable)
        subprocess.run(["bash", str(SOLVE_SH)], env=env, check=True)
        subprocess.run(["bash", str(TEST_SH)], env=env, check=True)
        assert (lg / "reward.txt").read_text(encoding="utf-8").strip() == "1"
        passed += 1

    # 2. Exact Decimal circular angle tolerance boundaries (+-25.0 inclusive!)
    r0 = ref_ids[0]
    m_gt0 = float(gmap[r0]["mid_ccw_deg"])
    i_gt0 = float(gmap[r0]["ihc_ccw_deg"])
    for label, field, val, exp in [
        ("mid_plus_25_0", "mid_ccw_deg", (m_gt0 + 25.0) % 360.0, 1),
        ("mid_minus_25_0", "mid_ccw_deg", (m_gt0 - 25.0) % 360.0, 1),
        ("mid_plus_25_01", "mid_ccw_deg", (m_gt0 + 25.01) % 360.0, 0),
        ("mid_minus_25_01", "mid_ccw_deg", (m_gt0 - 25.01) % 360.0, 0),
        ("mid_plus_25_tiny", "mid_ccw_deg", f"{m_gt0 + 25.0:.1f}000000000000001", 0),
        ("mid_minus_25_tiny", "mid_ccw_deg", f"{int(m_gt0 - 25.0)}.899999999999999", 0),
        ("ihc_wrap_plus_25", "ihc_ccw_deg", (i_gt0 + 25.0) % 360.0, 1),
        ("ihc_wrap_minus_25", "ihc_ccw_deg", (i_gt0 - 25.0) % 360.0, 1),  # 19.3 - 25 = 354.3!
        ("ihc_wrap_minus_25_01", "ihc_ccw_deg", (i_gt0 - 25.01) % 360.0, 0),
        ("ihc_wrap_0", "ihc_ccw_deg", 0.0, 1),  # 19.3 -> 0.0 is 19.3 <= 25!
        ("ihc_wrap_359_9", "ihc_ccw_deg", 359.9, 1),  # 19.3 -> 359.9 is 19.4 <= 25!
        ("ihc_wrap_354_29", "ihc_ccw_deg", 354.29, 0),  # 25.01 deg away!
        ("ihc_wrap_354_3", "ihc_ccw_deg", 354.3, 1),  # exact 25.0 deg away!
        ("ihc_int_zero", "ihc_ccw_deg", 0, 1),
    ]:
        d = valid_copy()
        if isinstance(val, str):
            d[r0][field] = "__SENTINEL__"
            raw = jb(d).replace(b'"__SENTINEL__"', val.encode("utf-8"))
        else:
            d[r0][field] = val
            raw = jb(d)
        check(label, exp, raw, expect_valid=True)

    # All 5 regions simultaneously at +-25.0 deg
    d_all_edge = valid_copy()
    for idx, rid in enumerate(ref_ids):
        sgn = 1.0 if idx % 2 == 0 else -1.0
        d_all_edge[rid]["mid_ccw_deg"] = round((float(gmap[rid]["mid_ccw_deg"]) + sgn * 25.0) % 360.0, 1)
        d_all_edge[rid]["ihc_ccw_deg"] = round((float(gmap[rid]["ihc_ccw_deg"]) - sgn * 25.0) % 360.0, 1)
    check("all_regions_exact_25_edge", 1, jb(d_all_edge), expect_valid=True)

    # 3. Single-error semantic failures (pair swap, chirality flip, angle miss) for BOTH mid and ihc
    for rid in ref_ids:
        d = valid_copy()
        d[rid]["mid_chirality"] = "unflipped" if gmap[rid]["mid_chirality"] == "flipped" else "flipped"
        check(f"wrong_mid_chir_{rid}", 0, jb(d), expect_valid=True)

        d = valid_copy()
        d[rid]["ihc_chirality"] = "unflipped" if gmap[rid]["ihc_chirality"] == "flipped" else "flipped"
        check(f"wrong_ihc_chir_{rid}", 0, jb(d), expect_valid=True)

        d = valid_copy()
        d[rid]["mid_ccw_deg"] = round((float(gmap[rid]["mid_ccw_deg"]) + 180.0) % 360.0, 1)
        check(f"wrong_mid_angle_{rid}", 0, jb(d), expect_valid=True)

        d = valid_copy()
        d[rid]["ihc_ccw_deg"] = round((float(gmap[rid]["ihc_ccw_deg"]) + 180.0) % 360.0, 1)
        check(f"wrong_ihc_angle_{rid}", 0, jb(d), expect_valid=True)

    # Swap 2 mid_ids and swap 2 ihc_ids
    d_sw_mid = valid_copy()
    d_sw_mid[ref_ids[0]]["mid_id"], d_sw_mid[ref_ids[1]]["mid_id"] = d_sw_mid[ref_ids[1]]["mid_id"], d_sw_mid[ref_ids[0]]["mid_id"]
    check("swap_two_mid_ids", 0, jb(d_sw_mid), expect_valid=True)

    d_sw_ihc = valid_copy()
    d_sw_ihc[ref_ids[2]]["ihc_id"], d_sw_ihc[ref_ids[4]]["ihc_id"] = d_sw_ihc[ref_ids[4]]["ihc_id"], d_sw_ihc[ref_ids[2]]["ihc_id"]
    check("swap_two_ihc_ids", 0, jb(d_sw_ihc), expect_valid=True)

    # Duplicate mid_id / duplicate ihc_id (non-bijective)
    d_dup_mid = valid_copy()
    d_dup_mid[ref_ids[1]]["mid_id"] = d_dup_mid[ref_ids[0]]["mid_id"]
    check("dup_mid_id", 0, jb(d_dup_mid), expect_valid=False)

    d_dup_ihc = valid_copy()
    d_dup_ihc[ref_ids[3]]["ihc_id"] = d_dup_ihc[ref_ids[0]]["ihc_id"]
    check("dup_ihc_id", 0, jb(d_dup_ihc), expect_valid=False)

    # 4. Out-of-range, bool, null, string, NaN, Infinity, huge int
    for label, field, val_any in [
        ("mid_ang_360", "mid_ccw_deg", 360.0),
        ("mid_ang_neg", "mid_ccw_deg", -0.1),
        ("ihc_ang_360", "ihc_ccw_deg", 360),
        ("ihc_ang_neg", "ihc_ccw_deg", -1),
        ("mid_ang_bool_true", "mid_ccw_deg", True),
        ("ihc_ang_bool_false", "ihc_ccw_deg", False),
        ("mid_ang_str", "mid_ccw_deg", "12.3"),
        ("ihc_ang_null", "ihc_ccw_deg", None),
        ("mid_id_upper", "mid_id", "MID_01"),
        ("ihc_id_unknown", "ihc_id", "ihc_19"),
        ("mid_id_old_hes", "mid_id", "hes_01"),
        ("mid_chir_bad", "mid_chirality", "mirrored"),
        ("ihc_chir_null", "ihc_chirality", None),
    ]:
        d_bad: dict[str, dict[str, object]] = {k: dict(v) for k, v in valid_copy().items()}
        d_bad[r0][field] = val_any
        check(label, 0, jb(d_bad), expect_valid=False)

    # Raw JSON non-standard constants & duplicate/whitespace keys
    base_txt = json.dumps(valid_copy())
    check("nan_constant", 0, base_txt.replace(str(gmap[r0]["mid_ccw_deg"]), "NaN", 1).encode("utf-8"), expect_valid=False)
    check("inf_constant", 0, base_txt.replace(str(gmap[r0]["ihc_ccw_deg"]), "Infinity", 1).encode("utf-8"), expect_valid=False)
    check("ninf_constant", 0, base_txt.replace(str(gmap[r0]["mid_ccw_deg"]), "-Infinity", 1).encode("utf-8"), expect_valid=False)
    check("huge_exponent_1e309", 0, base_txt.replace(str(gmap[r0]["mid_ccw_deg"]), "1e309", 1).encode("utf-8"), expect_valid=False)
    check("huge_int_10000_digits", 0, base_txt.replace(str(gmap[r0]["ihc_ccw_deg"]), "9" * 10000, 1).encode("utf-8"), expect_valid=False)

    dup_top = '{"ref_01": ' + json.dumps(gmap["ref_01"]) + ', ' + base_txt[1:]
    check("duplicate_top_key", 0, dup_top.encode("utf-8"), expect_valid=False)
    dup_nested = base_txt.replace('"mid_id":', '"mid_id": "mid_01", "mid_id":', 1)
    check("duplicate_nested_key", 0, dup_nested.encode("utf-8"), expect_valid=False)
    check("ws_padded_top_key", 0, base_txt.replace('"ref_01":', '"ref_01 ":', 1).encode("utf-8"), expect_valid=False)
    check("nbsp_padded_key", 0, base_txt.replace('"ref_02":', '"\u00a0ref_02":', 1).encode("utf-8"), expect_valid=False)

    # Extra/missing keys
    d_miss = valid_copy()
    del d_miss[ref_ids[-1]]
    check("missing_top_key", 0, jb(d_miss), expect_valid=False)
    d_extra = valid_copy()
    d_extra["ref_06"] = dict(gmap[r0])
    check("extra_top_key", 0, jb(d_extra), expect_valid=False)
    d_miss_in = valid_copy()
    del d_miss_in[r0]["ihc_ccw_deg"]
    check("missing_inner_key", 0, jb(d_miss_in), expect_valid=False)
    d_extra_in: dict[str, dict[str, object]] = {k: dict(v) for k, v in valid_copy().items()}
    d_extra_in[r0]["extra"] = 1
    check("extra_inner_key", 0, jb(d_extra_in), expect_valid=False)

    # Distractor-pool rejection: valid decoy IDs score reward=0, out-of-pool IDs invalid
    d_dec_m = valid_copy()
    decoy_m = next(x for x in gt["mid_ids"] if x not in {gmap[r]["mid_id"] for r in ref_ids})
    d_dec_m[r0]["mid_id"] = decoy_m
    check("decoy_mid_id_wrong", 0, jb(d_dec_m), expect_valid=True)
    d_dec_i = valid_copy()
    decoy_i = next(x for x in gt["ihc_ids"] if x not in {gmap[r]["ihc_id"] for r in ref_ids})
    d_dec_i[r0]["ihc_id"] = decoy_i
    check("decoy_ihc_id_wrong", 0, jb(d_dec_i), expect_valid=True)
    d_oob_m = valid_copy()
    d_oob_m[r0]["mid_id"] = "mid_19"
    check("out_of_pool_mid_19", 0, jb(d_oob_m), expect_valid=False)
    d_oob_i = valid_copy()
    d_oob_i[r0]["ihc_id"] = "ihc_19"
    check("out_of_pool_ihc_19", 0, jb(d_oob_i), expect_valid=False)

    # Wrong root/entry types & filesystem edge cases
    check("root_list", 0, b"[]", expect_valid=False)
    check("root_null", 0, b"null", expect_valid=False)
    check("entry_list", 0, jb({**valid_copy(), r0: []}), expect_valid=False)
    check("missing_file", 0, None, expect_valid=False)
    check("empty_file", 0, b"", expect_valid=False)
    check("invalid_json", 0, b"{not json", expect_valid=False)
    check("utf8_bom", 0, b"\xef\xbb\xbf" + jb(valid_copy()), expect_valid=False)
    check("non_utf8_bytes", 0, b"\xff\xfe\x00\x01", expect_valid=False)
    check("symlink_rejected", 0, jb(valid_copy()), symlink=True, expect_valid=False)
    check("directory_rejected", 0, None, is_dir=True, expect_valid=False)
    check("oversized_1mb", 0, b" " * (1024 * 1024 + 10) + b"{}", expect_valid=False)
    check("unpaired_surrogate_key", 0, b'{"\\ud800": {}}', expect_valid=False)

    print(f"test_verifier: {passed} passed, {len(failed)} failed (total {passed + len(failed)})")
    if failed:
        for line in failed:
            print("  FAIL:", line)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
