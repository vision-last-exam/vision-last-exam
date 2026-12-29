#!/usr/bin/env python3
"""Exercise verifier edge cases for phys-thinfilm-code-001.

Checks duplicate keys, whitespace key collisions, extra keys, booleans,
non-finite values, inclusive tolerance boundaries, and malformed inputs.
"""
import json
import math
import subprocess
import sys
import tempfile
from pathlib import Path

TASK = Path(__file__).resolve().parent.parent
EVAL = TASK / "tests" / "evaluate.py"
GT = TASK / "tests" / "gt.json"


def run_case(raw_text, label):
    with tempfile.TemporaryDirectory() as td:
        td = Path(td)
        pred = td / "answer.json"
        pred.write_text(raw_text, encoding="utf-8")
        reward = td / "reward.txt"
        report = td / "report.json"
        r = subprocess.run(
            [sys.executable, str(EVAL), "--gt", str(GT), "--pred", str(pred),
             "--reward", str(reward), "--report", str(report)],
            capture_output=True, text=True,
        )
        assert r.returncode == 0, (label, r.returncode, r.stderr)
        got = int(reward.read_text(encoding="utf-8").strip())
        return got


def main():
    gt = json.loads(GT.read_text(encoding="utf-8"))
    ref = gt["thickness_nm"]
    tol = gt["tolerance_nm"]
    cases = []
    cases.append((json.dumps({"thickness_nm": ref}), 1, "exact GT accepted"))
    cases.append((json.dumps({"thickness_nm": [v + tol for v in ref]}), 1, "inclusive +tol boundary accepted"))
    cases.append((json.dumps({"thickness_nm": [v - tol for v in ref]}), 1, "inclusive -tol boundary accepted"))
    cases.append((json.dumps({"thickness_nm": [v + tol + 1e-6 for v in ref]}), 0, "just over tolerance rejected (no pre-round)"))
    cases.append((json.dumps({"thickness_nm": ref, "extra": 1}), 0, "extra top-level key rejected"))
    cases.append((json.dumps({"thickness_nm": ref, "thickness_nm ": ref}), 0, "whitespace key collision rejected"))
    cases.append((json.dumps({"thickness_nm ": ref}), 0, "whitespace-different key rejected"))
    cases.append((json.dumps({"thickness_nm": [True, 273, 359]}), 0, "boolean entry rejected"))
    cases.append((json.dumps({"thickness_nm": [math.nan, 273, 359]}), 0, "NaN rejected"))
    cases.append((json.dumps({"thickness_nm": [math.inf, 273, 359]}), 0, "Inf rejected"))
    cases.append((json.dumps({"thickness_nm": [182, 273]}), 0, "wrong list length rejected"))
    cases.append(('{"thickness_nm": [182, 273, 359], "thickness_nm": [182, 273, 359]}', 0, "duplicate key rejected"))
    cases.append(("not json", 0, "invalid JSON rejected"))
    for raw, want, label in cases:
        got = run_case(raw, label)
        assert got == want, (label, "expected", want, "got", got)
        print(f"PASS {label}: reward={got}")
    print(f"OK: {len(cases)} verifier edge cases passed")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
