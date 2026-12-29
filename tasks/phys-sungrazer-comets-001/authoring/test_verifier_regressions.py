#!/usr/bin/env python3
"""Regression tests for `phys-sungrazer-comets-001` deterministic pure-stdlib verifier."""
from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

TASK_DIR = Path(__file__).resolve().parent.parent
EVAL_PY = TASK_DIR / "tests" / "evaluate.py"
GT_PATH = TASK_DIR / "tests" / "ground_truth.json"


def run_eval(payload_raw: str | bytes, as_symlink: bool = False) -> tuple[int, dict]:
    with tempfile.TemporaryDirectory() as td:
        td_p = Path(td)
        ans = td_p / "answer.json"
        if as_symlink:
            target = td_p / "real.json"
            target.write_bytes(payload_raw if isinstance(payload_raw, bytes) else payload_raw.encode("utf-8"))
            ans.symlink_to(target)
        else:
            ans.write_bytes(payload_raw if isinstance(payload_raw, bytes) else payload_raw.encode("utf-8"))
        rew = td_p / "reward.txt"
        rep = td_p / "report.json"
        p = subprocess.run([sys.executable, "-I", str(EVAL_PY), str(ans), str(rew), str(rep)], capture_output=True, text=True)
        assert p.returncode == 0, f"evaluate.py crashed: {p.stderr}"
        r_val = int(rew.read_text().strip())
        j_val = json.loads(rep.read_text())
        assert r_val == j_val["reward"]
        return r_val, j_val


def make_perfect_payload(gt: dict) -> dict:
    return {
        "clips": {
            cid: [{"start": list(c["start"]), "mid": list(c["mid"]), "end": list(c["end"])} for c in cl]
            for cid, cl in gt["clips"].items()
        }
    }


def main() -> int:
    gt = json.loads(GT_PATH.read_text(encoding="utf-8"))
    tol = float(gt["pos_tol_px"])
    pos_cid = next(cid for cid, cl in sorted(gt["clips"].items()) if len(cl) >= 1)
    neg_cid = next(cid for cid, cl in sorted(gt["clips"].items()) if len(cl) == 0)
    multi_cid = next((cid for cid, cl in sorted(gt["clips"].items()) if len(cl) >= 2), None)

    tests = []

    def check(name: str, cond: bool, detail: str = ""):
        tests.append((name, cond, detail))
        status = "PASS" if cond else "FAIL"
        print(f"  [{status}] {name}" + (f" ({detail})" if detail else ""))

    # 1. Exact GT passes
    r, rep = run_eval(json.dumps(make_perfect_payload(gt)))
    check("exact_gt_pass", r == 1 and rep["valid"] is True and rep["worst_anchor_err_px"] == 0.0)

    # 2. Exact boundary (+tol on x) passes (inclusive <=)
    p = make_perfect_payload(gt)
    p["clips"][pos_cid][0]["start"][0] += tol
    r, _ = run_eval(json.dumps(p))
    check("exact_boundary_inclusive_pass", r == 1)

    # 3. Just outside boundary (+tol + 0.0001) fails
    p = make_perfect_payload(gt)
    p["clips"][pos_cid][0]["start"][0] += tol + 0.0001
    r, _ = run_eval(json.dumps(p))
    check("outside_boundary_fail", r == 0)

    # 4. Exact 3-4-5 diagonal at tol (0.6*tol, 0.8*tol) passes via Decimal exact arithmetic
    p = make_perfect_payload(gt)
    p["clips"][pos_cid][0]["mid"][0] += 0.6 * tol
    p["clips"][pos_cid][0]["mid"][1] += 0.8 * tol
    r, _ = run_eval(json.dumps(p))
    check("exact_diagonal_boundary_pass", r == 1)

    # 5. Reversed multi-comet track order still passes (permutation invariant)
    if multi_cid:
        p = make_perfect_payload(gt)
        p["clips"][multi_cid] = list(reversed(p["clips"][multi_cid]))
        r, _ = run_eval(json.dumps(p))
        check("multi_comet_order_invariant", r == 1)

    # 6. False positive on negative clip fails
    p = make_perfect_payload(gt)
    p["clips"][neg_cid] = [{"start": [200.0, 200.0], "mid": [250.0, 250.0], "end": [300.0, 300.0]}]
    r, _ = run_eval(json.dumps(p))
    check("false_positive_on_neg_fail", r == 0)

    # 7. False negative on positive clip fails
    p = make_perfect_payload(gt)
    p["clips"][pos_cid] = []
    r, _ = run_eval(json.dumps(p))
    check("false_negative_on_pos_fail", r == 0)

    # 8. Extra duplicate track on positive clip fails
    p = make_perfect_payload(gt)
    p["clips"][pos_cid].append(dict(p["clips"][pos_cid][0]))
    r, _ = run_eval(json.dumps(p))
    check("extra_track_cardinality_fail", r == 0)

    # 9. Missing clip key fails
    p = make_perfect_payload(gt)
    del p["clips"][neg_cid]
    r, rep = run_eval(json.dumps(p))
    check("missing_clip_key_fail", r == 0 and rep["valid"] is False)

    # 10. Extra top-level key fails
    p = make_perfect_payload(gt)
    p["extra"] = 1
    r, rep = run_eval(json.dumps(p))
    check("extra_top_key_fail", r == 0 and rep["valid"] is False)

    # 11. Duplicate JSON keys fail
    raw = json.dumps(make_perfect_payload(gt))
    raw_dup = raw.replace(f'"{neg_cid}": []', f'"{neg_cid}": [], "{neg_cid}": []', 1)
    r, rep = run_eval(raw_dup)
    check("duplicate_json_key_fail", r == 0 and rep["valid"] is False)

    # 12. NaN rejected
    raw_nan = json.dumps(make_perfect_payload(gt)).replace(str(gt["clips"][pos_cid][0]["start"][0]), "NaN", 1)
    r, rep = run_eval(raw_nan)
    check("nan_rejected", r == 0 and rep["valid"] is False)

    # 13. Infinity rejected
    raw_inf = json.dumps(make_perfect_payload(gt)).replace(str(gt["clips"][pos_cid][0]["start"][0]), "Infinity", 1)
    r, rep = run_eval(raw_inf)
    check("infinity_rejected", r == 0 and rep["valid"] is False)

    # 14. Boolean coordinate rejected
    p = make_perfect_payload(gt)
    p["clips"][pos_cid][0]["start"][0] = True
    r, rep = run_eval(json.dumps(p))
    check("boolean_coord_rejected", r == 0 and rep["valid"] is False)

    # 15. Out-of-bounds coordinate rejected
    p = make_perfect_payload(gt)
    p["clips"][pos_cid][0]["end"][0] = float(gt["width"])
    r, rep = run_eval(json.dumps(p))
    check("oob_coord_rejected", r == 0 and rep["valid"] is False)

    # 16. Symlink submission rejected
    r, rep = run_eval(json.dumps(make_perfect_payload(gt)), as_symlink=True)
    check("symlink_rejected", r == 0 and rep["valid"] is False)

    # 17. Empty file rejected
    r, rep = run_eval("")
    check("empty_file_rejected", r == 0 and rep["valid"] is False)

    # 18. Extreme exponent rejected
    raw_exp = json.dumps(make_perfect_payload(gt)).replace(str(gt["clips"][pos_cid][0]["start"][0]), "1e350", 1)
    r, rep = run_eval(raw_exp)
    check("extreme_exponent_rejected", r == 0 and rep["valid"] is False)

    n_ok = sum(1 for _, ok, _ in tests if ok)
    print(f"\nRegression suite: {n_ok}/{len(tests)} PASSED")
    return 0 if n_ok == len(tests) else 1


if __name__ == "__main__":
    raise SystemExit(main())
