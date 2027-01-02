#!/usr/bin/env python3
"""Boundary, wraparound, and extreme-exponent unit tests for med-mri-t1-t2-oblique-001 verifier."""

from decimal import Decimal
import json
import subprocess
import sys
import tempfile
from pathlib import Path

TESTS_DIR = Path(__file__).resolve().parent
EVAL_PY = TESTS_DIR / "evaluate.py"
GT_PATH = TESTS_DIR / "gt.json"

sys.path.insert(0, str(TESTS_DIR))
import evaluate as ev_mod


def run_eval(pred_text, gt_path=GT_PATH):
    with tempfile.TemporaryDirectory() as td:
        t = Path(td)
        p = t / "pred.json"
        if pred_text is not None:
            p.write_text(pred_text, encoding="utf-8")
        r = t / "reward.txt"
        rep = t / "report.json"
        proc = subprocess.run(
            [sys.executable, str(EVAL_PY), "--gt", str(gt_path), "--pred", str(p), "--reward", str(r), "--report", str(rep)],
            capture_output=True, text=True, check=False,
        )
        assert proc.returncode == 0, f"Verifier crashed: {proc.returncode} {proc.stderr}"
        return int(r.read_text().strip()), json.loads(rep.read_text())


def main():
    assert ev_mod.circular_error_decimal(Decimal("2"), Decimal("358")) == Decimal("4")
    assert ev_mod.circular_error_decimal(Decimal("358"), Decimal("2")) == Decimal("4")
    assert ev_mod.circular_error_decimal(Decimal("0"), Decimal("348")) == Decimal("12")
    assert ev_mod.circular_error_decimal(Decimal("348"), Decimal("0")) == Decimal("12")
    assert ev_mod.circular_error_decimal(Decimal("12"), Decimal("0")) == Decimal("12")
    assert ev_mod.circular_error_decimal(Decimal("359.9999"), Decimal("0.0001")) == Decimal("0.0002")

    gt = json.loads(GT_PATH.read_text())
    base = {"matches": {k: {"parent": v["parent"], "center_x": v["center_x"], "center_y": v["center_y"], "rotation_deg": v["rotation_deg"]} for k, v in gt["matches"].items()}}
    first_k = sorted(base["matches"])[0]

    assert run_eval(json.dumps(base))[0] == 1

    for sign in (-1, 1):
        b2 = json.loads(json.dumps(base))
        b2["matches"][first_k]["center_x"] = round(b2["matches"][first_k]["center_x"] + 18.0, 6)
        b2["matches"][first_k]["rotation_deg"] = round((b2["matches"][first_k]["rotation_deg"] + sign * 12.0) % 360.0, 6)
        assert run_eval(json.dumps(b2))[0] == 1

    with tempfile.TemporaryDirectory() as td:
        for gt_a, pred_a, expected in [(358.0, 2.0, 1), (2.0, 358.0, 1), (358.0, 10.0, 1), (358.0, 10.0001, 0), (2.0, 350.0, 1), (2.0, 349.9999, 0)]:
            g_mod = json.loads(json.dumps(gt))
            g_mod["matches"][first_k]["rotation_deg"] = gt_a
            gp = Path(td) / "gt_wrap.json"
            gp.write_text(json.dumps(g_mod))
            p_mod = json.loads(json.dumps(base))
            p_mod["matches"][first_k]["rotation_deg"] = pred_a
            rew, _ = run_eval(json.dumps(p_mod), gt_path=gp)
            assert rew == expected, f"Wraparound gt={gt_a} pred={pred_a}: got {rew}, want {expected}"

    b3 = json.loads(json.dumps(base))
    b3["matches"][first_k]["center_x"] = round(b3["matches"][first_k]["center_x"] + 18.0001, 6)
    assert run_eval(json.dumps(b3))[0] == 0
    b4 = json.loads(json.dumps(base))
    b4["matches"][first_k]["rotation_deg"] = round((b4["matches"][first_k]["rotation_deg"] + 12.0001) % 360.0, 6)
    assert run_eval(json.dumps(b4))[0] == 0

    for bad_rot in (-0.01, -5.0, 360.0, 365.0):
        br = json.loads(json.dumps(base))
        br["matches"][first_k]["rotation_deg"] = bad_rot
        assert run_eval(json.dumps(br))[0] == 0
    b5 = json.loads(json.dumps(base))
    ks = sorted(b5["matches"])
    b5["matches"][ks[1]]["parent"] = b5["matches"][ks[0]]["parent"]
    assert run_eval(json.dumps(b5))[0] == 0

    bad_cases = [
        None, "", "{bad json",
        '{"matches": {}, "matches": {}}',
        '{"matches": {}, " matches ": {}}',
        json.dumps(base).replace(str(base["matches"][first_k]["rotation_deg"]), "1e1000", 1),
        json.dumps(base).replace(str(base["matches"][first_k]["rotation_deg"]), "-1e1000", 1),
        json.dumps(base).replace(str(base["matches"][first_k]["center_x"]), "1e1000", 1),
        json.dumps(base).replace(str(base["matches"][first_k]["center_x"]), "NaN", 1),
        json.dumps(base).replace(str(base["matches"][first_k]["center_x"]), "Infinity", 1),
    ]
    for bc in bad_cases:
        assert run_eval(bc)[0] == 0, f"Bad case should be 0: {bc!r}"

    print("ALL HARDENED VERIFIER TESTS PASSED:", "med-mri-t1-t2-oblique-001")


if __name__ == "__main__":
    main()
