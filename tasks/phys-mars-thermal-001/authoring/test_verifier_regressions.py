#!/usr/bin/env python3
"""Verifier boundary and schema regression tests for `phys-mars-thermal-001`."""
from __future__ import annotations

import json
import pathlib
import subprocess
import sys
import tempfile

TASK_ROOT = pathlib.Path(__file__).resolve().parent.parent
EVAL_PY = TASK_ROOT / "tests" / "evaluate.py"
GT = json.loads((TASK_ROOT / "tests" / "ground_truth.json").read_text(encoding="utf-8"))


def run_eval(raw_text: str | None, tmp: pathlib.Path, symlink: bool = False) -> tuple[int, dict]:
    ans = tmp / "answer.json"
    rew = tmp / "reward.txt"
    rep = tmp / "report.json"
    if ans.exists() or ans.is_symlink():
        ans.unlink()
    if symlink:
        target = tmp / "real.json"
        target.write_text(raw_text or "{}", encoding="utf-8")
        ans.symlink_to(target)
    elif raw_text is not None:
        ans.write_text(raw_text, encoding="utf-8")
    p = subprocess.run([sys.executable, "-I", str(EVAL_PY), str(ans), str(rew), str(rep)], check=True)
    assert p.returncode == 0
    return int(rew.read_text(encoding="utf-8").strip()), json.loads(rep.read_text(encoding="utf-8"))


def exact_payload() -> dict:
    return {
        "alignments": {
            nid: {
                "ctx_id": e["ctx_id"],
                "center": list(e["center"]),
                "flip": bool(e["flip"]),
                "angle_deg": float(e["angle_deg"]),
            }
            for nid, e in GT["alignments"].items()
        }
    }


def main() -> None:
    with tempfile.TemporaryDirectory() as td:
        tmp = pathlib.Path(td)

        r, rep = run_eval(json.dumps(exact_payload()), tmp)
        assert r == 1 and rep["joint_correct"] == 16

        p = exact_payload()
        e0 = p["alignments"]["nir_01"]
        e0["center"] = [e0["center"][0] + 18.0, e0["center"][1]]
        e0["angle_deg"] = (e0["angle_deg"] + 15.0) % 360.0
        r, _ = run_eval(json.dumps(p), tmp)
        assert r == 1

        p = exact_payload()
        e0 = p["alignments"]["nir_01"]
        e0["angle_deg"] = (e0["angle_deg"] - 14.99) % 360.0
        r, _ = run_eval(json.dumps(p), tmp)
        assert r == 1

        p = exact_payload()
        p["alignments"]["nir_01"]["center"][0] += 18.01
        r, rep = run_eval(json.dumps(p), tmp)
        assert r == 0 and rep["valid"] is True and rep["joint_correct"] == 15

        p = exact_payload()
        p["alignments"]["nir_01"]["angle_deg"] = (p["alignments"]["nir_01"]["angle_deg"] + 15.01) % 360.0
        r, rep = run_eval(json.dumps(p), tmp)
        assert r == 0 and rep["valid"] is True and rep["joint_correct"] == 15

        p = exact_payload()
        p["alignments"]["nir_02"]["flip"] = not p["alignments"]["nir_02"]["flip"]
        r, rep = run_eval(json.dumps(p), tmp)
        assert r == 0 and rep["joint_correct"] == 15

        p = exact_payload()
        p["alignments"]["nir_02"]["ctx_id"] = p["alignments"]["nir_01"]["ctx_id"]
        r, rep = run_eval(json.dumps(p), tmp)
        assert r == 0 and rep["valid"] is False

        p = exact_payload()
        del p["alignments"]["nir_16"]
        r, rep = run_eval(json.dumps(p), tmp)
        assert r == 0 and rep["valid"] is False

        p = exact_payload()
        p["extra"] = 1
        r, rep = run_eval(json.dumps(p), tmp)
        assert r == 0 and rep["valid"] is False

        p = exact_payload()
        p["alignments"]["nir_01"]["center"] = [True, 100.0]
        r, rep = run_eval(json.dumps(p), tmp)
        assert r == 0 and rep["valid"] is False

        p = exact_payload()
        p["alignments"]["nir_01"]["flip"] = 1
        r, rep = run_eval(json.dumps(p), tmp)
        assert r == 0 and rep["valid"] is False

        p = exact_payload()
        p["alignments"]["nir_01"]["angle_deg"] = 360.0
        r, rep = run_eval(json.dumps(p), tmp)
        assert r == 0 and rep["valid"] is False

        raw_nan = '{"alignments": {"nir_01": {"ctx_id": "ctx_01", "center": [NaN, 10], "flip": false, "angle_deg": 0}}}'
        r, rep = run_eval(raw_nan, tmp)
        assert r == 0 and rep["valid"] is False

        r, rep = run_eval('{"alignments": {}, "alignments": {}}', tmp)
        assert r == 0 and rep["valid"] is False

        r, rep = run_eval(json.dumps(exact_payload()), tmp, symlink=True)
        assert r == 0 and rep["valid"] is False

        r, rep = run_eval(None, tmp)
        assert r == 0 and rep["valid"] is False

    print("ALL 16/16 VERIFIER REGRESSION TESTS PASSED!")


if __name__ == "__main__":
    main()
