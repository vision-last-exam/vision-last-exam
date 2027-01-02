#!/usr/bin/env python3
"""55+ adversarial fuzz tests for tests/evaluate.py (§4.3 strict binary verification)."""

from __future__ import annotations

import copy
import json
import os
import subprocess
import sys
import tempfile
from itertools import combinations
from pathlib import Path

TASK_ROOT = Path(__file__).resolve().parent.parent
EVAL = TASK_ROOT / "tests" / "evaluate.py"
GT = json.loads((TASK_ROOT / "tests" / "gt.json").read_text())


def run_raw(content: bytes | None, label: str, expected: int) -> None:
    with tempfile.TemporaryDirectory() as td:
        ws = Path(td) / "ws"
        lg = Path(td) / "lg"
        ws.mkdir()
        lg.mkdir()
        if content is not None:
            (ws / "answer.json").write_bytes(content)
        env = dict(os.environ, VLE_WORKSPACE_DIR=str(ws), VLE_LOG_DIR=str(lg))
        cp = subprocess.run([sys.executable, str(EVAL)], env=env, capture_output=True, text=True)
        assert cp.returncode == 0, f"[{label}] non-zero exit {cp.returncode}: {cp.stderr}"
        reward_txt = (lg / "reward.txt").read_text().strip()
        assert reward_txt == str(expected), f"[{label}] expected {expected}, got {reward_txt} ({(lg/'report.json').read_text()})"
        assert not (lg / "reward.json").exists(), f"[{label}] must not write reward.json"


def run_obj(obj, label: str, expected: int) -> None:
    run_raw(json.dumps(obj).encode("utf-8"), label, expected)


def main() -> None:
    good = {"bundles": GT["bundles"]}
    cases = 0

    # Positive controls (5)
    run_obj(good, "exact_gt", 1)
    cases += 1
    rev_b = {"bundles": list(reversed(copy.deepcopy(GT["bundles"])))}
    run_obj(rev_b, "reversed_bundle_order", 1)
    cases += 1
    shuf_s = copy.deepcopy(good)
    shuf_s["bundles"][0]["slices"] = list(reversed(shuf_s["bundles"][0]["slices"]))
    run_obj(shuf_s, "reversed_slices_in_bundle", 1)
    cases += 1
    exact_plus_tol = copy.deepcopy(good)
    pk0 = next(iter(exact_plus_tol["bundles"][0]["dihedral_deg"]))
    exact_plus_tol["bundles"][0]["dihedral_deg"][pk0] += 5.0
    run_obj(exact_plus_tol, "exact_plus_5_0_inclusive", 1)
    cases += 1
    exact_minus_tol = copy.deepcopy(good)
    exact_minus_tol["bundles"][0]["dihedral_deg"][pk0] -= 5.0
    run_obj(exact_minus_tol, "exact_minus_5_0_inclusive", 1)
    cases += 1

    # Boundary violations (4)
    for delta, name in [(5.0001, "over_plus_5"), (-5.0001, "over_minus_5"), (5.01, "plus_5_01"), (10.0, "plus_10")]:
        bad = copy.deepcopy(good)
        bad["bundles"][0]["dihedral_deg"][pk0] += delta
        run_obj(bad, name, 0)
        cases += 1

    # Malformed / missing / encoding (12)
    for raw, name in [
        (None, "missing_file"),
        (b"", "empty_file"),
        (b"   \n\t  ", "whitespace_only"),
        (b"{bad json", "truncated_json"),
        (b"\xff\xfe\x00\x00", "invalid_utf8"),
        (b"[]", "list_root"),
        (b'"bundles"', "str_root"),
        (b"123", "int_root"),
        (b"null", "null_root"),
        (b"true", "bool_root"),
        (b'{"bundles": NaN}', "nan_value"),
        (b'{"bundles": Infinity}', "inf_value"),
    ]:
        run_raw(raw, name, 0)
        cases += 1

    # Duplicate keys, whitespace keys, non-finite constants inside dihedral_deg (10)
    raw_ok = json.dumps(good)
    run_raw(b'{"bundles": [], "bundles": ' + json.dumps(GT["bundles"]).encode() + b"}", "dup_root_key", 0)
    cases += 1
    run_raw(raw_ok.replace(f'"{pk0}"', f'" {pk0} "').encode(), "padded_pair_key", 0)
    cases += 1
    run_raw(raw_ok.replace('"bundles"', '"bundles "').encode(), "padded_root_key", 0)
    cases += 1
    run_raw(raw_ok.replace('"slices"', '" slices"').encode(), "padded_slices_key", 0)
    cases += 1
    run_raw(raw_ok.replace('"dihedral_deg"', '"dihedral_deg\t"').encode(), "tab_dihedral_key", 0)
    cases += 1
    val0 = GT["bundles"][0]["dihedral_deg"][pk0]
    run_raw(raw_ok.replace(f'"{pk0}": {val0}', f'"{pk0}": 0.0, "{pk0}": {val0}').encode(), "dup_pair_key", 0)
    cases += 1
    run_raw(raw_ok.replace(f'"{pk0}": {val0}', f'"{pk0}": NaN').encode(), "nan_angle", 0)
    cases += 1
    run_raw(raw_ok.replace(f'"{pk0}": {val0}', f'"{pk0}": Infinity').encode(), "inf_angle", 0)
    cases += 1
    run_raw(raw_ok.replace(f'"{pk0}": {val0}', f'"{pk0}": -Infinity').encode(), "neginf_angle", 0)
    cases += 1
    run_raw(raw_ok.replace(f'"{pk0}": {val0}', f'"{pk0}": 1e400').encode(), "overflow_angle", 0)
    cases += 1

    # Schema extras/missing/wrong types (15)
    ex1 = copy.deepcopy(good)
    ex1["extra"] = 1
    run_obj(ex1, "extra_root_key", 0)
    cases += 1
    ex2 = copy.deepcopy(good)
    ex2["bundles"][0]["extra"] = 1
    run_obj(ex2, "extra_bundle_key", 0)
    cases += 1
    ex3 = copy.deepcopy(good)
    ex3["bundles"][0]["dihedral_deg"]["x__y"] = 10.0
    run_obj(ex3, "extra_pair_key", 0)
    cases += 1
    m1 = copy.deepcopy(good)
    del m1["bundles"]
    run_obj(m1, "missing_bundles", 0)
    cases += 1
    m2 = copy.deepcopy(good)
    del m2["bundles"][0]["slices"]
    run_obj(m2, "missing_slices", 0)
    cases += 1
    m3 = copy.deepcopy(good)
    del m3["bundles"][0]["dihedral_deg"]
    run_obj(m3, "missing_dihedral", 0)
    cases += 1
    m4 = copy.deepcopy(good)
    del m4["bundles"][0]["dihedral_deg"][pk0]
    run_obj(m4, "missing_one_pair", 0)
    cases += 1
    t1 = copy.deepcopy(good)
    t1["bundles"] = {}
    run_obj(t1, "bundles_dict", 0)
    cases += 1
    t2 = copy.deepcopy(good)
    t2["bundles"].pop()
    run_obj(t2, "bundles_len_3", 0)
    cases += 1
    t3 = copy.deepcopy(good)
    t3["bundles"].append(t3["bundles"][0])
    run_obj(t3, "bundles_len_5", 0)
    cases += 1
    t4 = copy.deepcopy(good)
    t4["bundles"][0] = []
    run_obj(t4, "bundle_list", 0)
    cases += 1
    t5 = copy.deepcopy(good)
    t5["bundles"][0]["slices"] = "slice_01.png"
    run_obj(t5, "slices_str", 0)
    cases += 1
    t6 = copy.deepcopy(good)
    t6["bundles"][0]["dihedral_deg"][pk0] = str(val0)
    run_obj(t6, "angle_str", 0)
    cases += 1
    t7 = copy.deepcopy(good)
    t7["bundles"][0]["dihedral_deg"][pk0] = True
    run_obj(t7, "angle_bool", 0)
    cases += 1
    t8 = copy.deepcopy(good)
    t8["bundles"][0]["dihedral_deg"][pk0] = None
    run_obj(t8, "angle_null", 0)
    cases += 1

    # Range, key inversion, partition errors (12)
    r1 = copy.deepcopy(good)
    r1["bundles"][0]["dihedral_deg"][pk0] = -0.01
    run_obj(r1, "angle_neg", 0)
    cases += 1
    r2 = copy.deepcopy(good)
    r2["bundles"][0]["dihedral_deg"][pk0] = 180.01
    run_obj(r2, "angle_gt_180", 0)
    cases += 1
    a, b = pk0.split("__")
    r3 = copy.deepcopy(good)
    r3["bundles"][0]["dihedral_deg"][f"{b}__{a}"] = r3["bundles"][0]["dihedral_deg"].pop(pk0)
    run_obj(r3, "reversed_pair_key", 0)
    cases += 1
    r4 = copy.deepcopy(good)
    r4["bundles"][0]["slices"][0] = r4["bundles"][0]["slices"][1]
    run_obj(r4, "dup_slice_in_bundle", 0)
    cases += 1
    r5 = copy.deepcopy(good)
    r5["bundles"][0]["slices"][0] = "slice_99.png"
    run_obj(r5, "invalid_slice_name", 0)
    cases += 1
    r6 = copy.deepcopy(good)
    r6["bundles"][0]["slices"][0] = " slice_01.png "
    run_obj(r6, "padded_slice_name", 0)
    cases += 1
    r7 = copy.deepcopy(good)
    r7["bundles"][0]["slices"].pop()
    run_obj(r7, "slices_len_3", 0)
    cases += 1
    r8 = copy.deepcopy(good)
    r8["bundles"][0]["slices"].append("slice_05.png")
    run_obj(r8, "slices_len_5", 0)
    cases += 1
    # Swap one slice between bundle 0 and bundle 1 (valid partition, wrong grouping!)
    sw = copy.deepcopy(good)
    s0 = sw["bundles"][0]["slices"][0]
    s1 = sw["bundles"][1]["slices"][0]
    sw["bundles"][0]["slices"][0] = s1
    sw["bundles"][1]["slices"][0] = s0
    for idx in (0, 1):
        ss = sorted(sw["bundles"][idx]["slices"])
        sw["bundles"][idx]["dihedral_deg"] = {f"{x}__{y}": 90.0 for x, y in combinations(ss, 2)}
    run_obj(sw, "swapped_pair_partition", 0)
    cases += 1
    # Overlapping bundle copy
    ov = copy.deepcopy(good)
    ov["bundles"][1] = copy.deepcopy(ov["bundles"][0])
    run_obj(ov, "duplicate_bundle", 0)
    cases += 1
    # Folded angle (>90 folded to 180-ang)
    fold = copy.deepcopy(good)
    for b_obj in fold["bundles"]:
        for k, v in list(b_obj["dihedral_deg"].items()):
            if v > 90.0:
                b_obj["dihedral_deg"][k] = 180.0 - v
    run_obj(fold, "folded_acute_angles", 0)
    cases += 1
    # Exact 0.0 / 180.0 valid type test (wrong value -> 0)
    z0 = copy.deepcopy(good)
    for b_obj in z0["bundles"]:
        for k in list(b_obj["dihedral_deg"]):
            b_obj["dihedral_deg"][k] = 0.0
    run_obj(z0, "all_zeros", 0)
    cases += 1

    print(f"PASS: {cases}/{cases} verifier fuzz tests passed (exit 0, strict reward={{0,1}}, no reward.json).")


if __name__ == "__main__":
    main()
