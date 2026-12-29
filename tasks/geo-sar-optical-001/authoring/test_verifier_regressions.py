#!/usr/bin/env python3
"""Verifier regression tests for geo-sar-optical-001 (4-DoF similarity, TASK_DESIGN.md §4.3)."""
from __future__ import annotations

import copy
import json
import subprocess
import sys
import tempfile
from pathlib import Path

TASK = Path(__file__).resolve().parents[1]
EVAL = TASK / "tests" / "evaluate.py"
GT = json.loads((TASK / "tests" / "ground_truth.json").read_text(encoding="utf-8"))


def run_eval(payload: str | bytes | None, symlink: bool = False) -> tuple[int, int, dict]:
    with tempfile.TemporaryDirectory() as td:
        td_p = Path(td)
        ans = td_p / "answer.json"
        rew = td_p / "reward.txt"
        rep = td_p / "report.json"
        if symlink:
            target = td_p / "target.json"
            target.write_text("{}", encoding="utf-8")
            ans.symlink_to(target)
        elif payload is not None:
            if isinstance(payload, bytes):
                ans.write_bytes(payload)
            else:
                ans.write_text(payload, encoding="utf-8")
        p = subprocess.run([sys.executable, "-I", str(EVAL), str(ans), str(rew), str(rep)], check=False)
        return p.returncode, int(rew.read_text().strip()), json.loads(rep.read_text())


def exact_sub() -> dict:
    return {"queries": copy.deepcopy(GT["queries"])}


def main() -> None:
    # 1. Exact GT -> reward 1
    assert run_eval(json.dumps(exact_sub()))[:2] == (0, 1)

    # 2. Exact inclusive boundaries: +20.0 px, +8.0 deg, +0.06 scale -> reward 1
    s = exact_sub()
    s["queries"]["sar_01"]["center"][0] = round(s["queries"]["sar_01"]["center"][0] + 20.0, 2)
    s["queries"]["sar_01"]["angle_deg"] = round((s["queries"]["sar_01"]["angle_deg"] + 8.0) % 360.0, 1)
    s["queries"]["sar_01"]["scale"] = round(s["queries"]["sar_01"]["scale"] + 0.06, 2)
    assert run_eval(json.dumps(s))[:2] == (0, 1), "Exact inclusive boundary failed"

    # 3. Just beyond 8.0 deg -> reward 0
    s = exact_sub()
    s["queries"]["sar_01"]["angle_deg"] = round((s["queries"]["sar_01"]["angle_deg"] + 8.000001) % 360.0, 6)
    assert run_eval(json.dumps(s))[:2] == (0, 0)

    # 4. Just beyond 20.0 px -> reward 0
    s = exact_sub()
    s["queries"]["sar_01"]["center"][0] = round(s["queries"]["sar_01"]["center"][0] + 20.000001, 6)
    assert run_eval(json.dumps(s))[:2] == (0, 0)

    # 5. Just beyond 0.06 scale -> reward 0
    s = exact_sub()
    s["queries"]["sar_01"]["scale"] = round(s["queries"]["sar_01"]["scale"] + 0.060001, 6)
    assert run_eval(json.dumps(s))[:2] == (0, 0)

    # 6. Out-of-range scale (0.0, -1.0, 4.1) -> reward 0
    for bad_s in (0.0, -1.0, 4.1, True):
        s = exact_sub()
        s["queries"]["sar_01"]["scale"] = bad_s
        assert run_eval(json.dumps(s))[:2] == (0, 0)

    # 7. Swap optical_id & duplicate optical_id -> reward 0
    s = exact_sub()
    s["queries"]["sar_01"]["optical_id"], s["queries"]["sar_02"]["optical_id"] = (
        s["queries"]["sar_02"]["optical_id"], s["queries"]["sar_01"]["optical_id"]
    )
    assert run_eval(json.dumps(s))[:2] == (0, 0)
    s = exact_sub()
    s["queries"]["sar_02"]["optical_id"] = s["queries"]["sar_01"]["optical_id"]
    assert run_eval(json.dumps(s))[:2] == (0, 0)

    # 8. Out-of-range angle & center & bool -> reward 0
    for bad_a in (360.0, -0.1, True):
        s = exact_sub(); s["queries"]["sar_01"]["angle_deg"] = bad_a
        assert run_eval(json.dumps(s))[:2] == (0, 0)
    s = exact_sub(); s["queries"]["sar_01"]["center"] = [360.1, 180.0]
    assert run_eval(json.dumps(s))[:2] == (0, 0)
    s = exact_sub(); s["queries"]["sar_01"]["center"] = [True, 180.0]
    assert run_eval(json.dumps(s))[:2] == (0, 0)

    # 9. Huge integer 10^350 -> exit 0, reward 0
    raw = json.dumps(exact_sub())
    raw_huge = raw.replace(str(GT["queries"]["sar_01"]["center"][0]), "1" + "0" * 350, 1)
    assert run_eval(raw_huge)[:2] == (0, 0)

    # 10. Duplicate key, whitespace-colliding key, NaN/Inf, extra field, missing, symlink, >1MiB
    assert run_eval(raw[:-1] + ', "queries": {}}')[:2] == (0, 0)
    assert run_eval(raw[:-1] + ', " queries ": {}}')[:2] == (0, 0)
    for tok in ("NaN", "Infinity", "-Infinity"):
        assert run_eval(raw.replace(str(GT["queries"]["sar_01"]["scale"]), tok, 1))[:2] == (0, 0)
    s = exact_sub(); s["queries"]["sar_01"]["extra"] = 1
    assert run_eval(json.dumps(s))[:2] == (0, 0)
    assert run_eval(None)[:2] == (0, 0)
    assert run_eval(None, symlink=True)[:2] == (0, 0)
    assert run_eval(b" " * 1_048_577)[:2] == (0, 0)

    print("ALL 20 VERIFIER REGRESSION TESTS PASSED!")


if __name__ == "__main__":
    main()
