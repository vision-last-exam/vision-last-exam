#!/usr/bin/env python3
"""Verifier regression suite for `art-origami-viewsync-001`."""
from __future__ import annotations

import copy
import json
import subprocess
import sys
import tempfile
from pathlib import Path

TASK_DIR = Path(__file__).resolve().parent.parent
EVAL_PY = TASK_DIR / "tests" / "evaluate.py"
GT_JSON = TASK_DIR / "tests" / "ground_truth.json"


def run_eval(raw: bytes | None, make_symlink: bool = False) -> tuple[int, int, dict]:
    with tempfile.TemporaryDirectory() as td:
        tdir = Path(td)
        ans = tdir / "answer.json"
        rew = tdir / "reward.txt"
        rep = tdir / "report.json"
        if make_symlink:
            target = tdir / "target.json"
            target.write_bytes(raw or b"{}")
            ans.symlink_to(target)
        elif raw is not None:
            ans.write_bytes(raw)
        proc = subprocess.run(
            [sys.executable, "-I", str(EVAL_PY), str(ans), str(rew), str(rep)],
            capture_output=True,
            text=True,
        )
        r = int(rew.read_text().strip()) if rew.exists() else -1
        j = json.loads(rep.read_text()) if rep.exists() else {}
        return proc.returncode, r, j


def main() -> None:
    gt = json.loads(GT_JSON.read_text(encoding="utf-8"))
    base = gt["alignments"]
    tol = int(gt["tolerance_frames"])
    max_sf = int(gt["max_start_frame"])

    def enc(obj: dict) -> bytes:
        return json.dumps(obj).encode("utf-8")

    # Boundary-pass case: exact +tol / -tol within [0, max_sf]
    edge_pass = copy.deepcopy(base)
    for idx, (wid, item) in enumerate(sorted(edge_pass.items())):
        sf = item["start_frame"]
        delta = tol if (idx % 2 == 0 and sf + tol <= max_sf) else (-tol if sf - tol >= 0 else tol)
        item["start_frame"] = sf + delta

    # Boundary-fail case: 1 clip off by tol + 1 (= 11 frames)
    edge_fail = copy.deepcopy(base)
    first_w = sorted(edge_fail)[0]
    sf0 = edge_fail[first_w]["start_frame"]
    edge_fail[first_w]["start_frame"] = sf0 + (tol + 1) if sf0 + tol + 1 <= max_sf else sf0 - (tol + 1)

    # Swap 2 heads (10/12 exact)
    swap2 = copy.deepcopy(base)
    lefts = [w for w, v in sorted(swap2.items()) if v["wrist"] == "left"]
    swap2[lefts[0]]["head"], swap2[lefts[1]]["head"] = swap2[lefts[1]]["head"], swap2[lefts[0]]["head"]

    # Duplicate slot (non-bijection)
    dup_slot = copy.deepcopy(base)
    dup_slot[lefts[1]]["head"] = dup_slot[lefts[0]]["head"]

    # Float start_frame
    flt = copy.deepcopy(base)
    flt[first_w]["start_frame"] = float(sf0)

    # Bool start_frame
    bl = copy.deepcopy(base)
    bl[first_w]["start_frame"] = True

    # Out of range negative / > max_sf / extreme 10^350
    neg = copy.deepcopy(base); neg[first_w]["start_frame"] = -1
    hi = copy.deepcopy(base); hi[first_w]["start_frame"] = max_sf + 1
    huge_raw = enc({"alignments": base}).replace(
        f'"start_frame": {sf0}'.encode(),
        (f'"start_frame": ' + "9" * 350).encode(),
        1,
    )

    # Extra key inside entry & root
    extra_root = {"alignments": base, "bonus": 1}
    extra_entry = copy.deepcopy(base); extra_entry[first_w]["extra"] = 0
    missing_w = copy.deepcopy(base); missing_w.pop("wrist_12")
    bad_side = copy.deepcopy(base); bad_side[first_w]["wrist"] = "LEFT"

    # Duplicate JSON key
    raw_good = json.dumps({"alignments": base})
    raw_dup_key = raw_good[:-2] + f', "wrist_01": {json.dumps(base["wrist_01"])}}}' + "}"

    cases: list[tuple[str, bytes | None, bool, int]] = [
        ("exact_oracle", enc({"alignments": base}), False, 1),
        ("boundary_pass_exact_tol", enc({"alignments": edge_pass}), False, 1),
        ("boundary_fail_tol_plus_1", enc({"alignments": edge_fail}), False, 0),
        ("swap_two_heads_10_of_12", enc({"alignments": swap2}), False, 0),
        ("duplicate_slot_non_bijection", enc({"alignments": dup_slot}), False, 0),
        ("missing_file", None, False, 0),
        ("empty_file", b"", False, 0),
        ("malformed_json", b'{"alignments": {', False, 0),
        ("root_list", b"[]", False, 0),
        ("extra_root_key", enc(extra_root), False, 0),
        ("extra_entry_key", enc({"alignments": extra_entry}), False, 0),
        ("missing_wrist_key", enc({"alignments": missing_w}), False, 0),
        ("bad_wrist_side_case", enc({"alignments": bad_side}), False, 0),
        ("float_start_frame", enc({"alignments": flt}), False, 0),
        ("bool_start_frame", enc({"alignments": bl}), False, 0),
        ("negative_start_frame", enc({"alignments": neg}), False, 0),
        ("over_max_start_frame", enc({"alignments": hi}), False, 0),
        ("extreme_1e350_int", huge_raw, False, 0),
        ("duplicate_json_key", raw_dup_key.encode("utf-8"), False, 0),
        ("nan_constant", b'{"alignments": NaN}', False, 0),
        ("symlink_rejected", enc({"alignments": base}), True, 0),
        ("invalid_utf8", b"\xff\xfe", False, 0),
    ]

    passed = 0
    for name, raw, is_sym, exp in cases:
        rc, r, rep = run_eval(raw, make_symlink=is_sym)
        ok = (rc == 0) and (r == exp)
        if ok:
            passed += 1
        status = "PASS" if ok else "FAIL"
        print(f"[{status}] {name:30s} rc={rc} reward={r} (exp={exp}) err={rep.get('error')}")
        assert ok, f"Regression failed: {name}"
    print(f"\nALL {passed}/{len(cases)} VERIFIER REGRESSIONS PASSED!")


if __name__ == "__main__":
    main()
