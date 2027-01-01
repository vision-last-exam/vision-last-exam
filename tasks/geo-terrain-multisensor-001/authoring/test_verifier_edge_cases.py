#!/usr/bin/env python3
"""Verifier edge-case unit tests for geo-terrain-multisensor-001 (v4: 6-DOF 3D oblique TRN)."""
from __future__ import annotations

import copy
import json
import subprocess
import sys
import tempfile
from pathlib import Path

TASK_DIR = Path(__file__).resolve().parent.parent
GT_PATH = TASK_DIR / "tests" / "gt.json"
EVAL_PY = TASK_DIR / "tests" / "evaluate.py"


def run_eval(payload: str | dict | None) -> tuple[int, dict]:
    with tempfile.TemporaryDirectory() as tmp:
        tdir = Path(tmp)
        pfile = tdir / "answer.json"
        rfile = tdir / "reward.txt"
        repfile = tdir / "report.json"
        if isinstance(payload, str):
            pfile.write_text(payload, encoding="utf-8")
        elif payload is not None:
            pfile.write_text(json.dumps(payload), encoding="utf-8")
        subprocess.run(
            [sys.executable, str(EVAL_PY), "--gt", str(GT_PATH), "--pred", str(pfile), "--reward", str(rfile), "--report", str(repfile)],
            check=True,
        )
        return int(rfile.read_text().strip()), json.loads(repfile.read_text())


def main() -> None:
    gt = json.loads(GT_PATH.read_text(encoding="utf-8"))
    oracle = {"terrains": copy.deepcopy(gt["terrains"])}

    # 1. Exact oracle -> reward=1
    r, rep = run_eval(oracle)
    assert r == 1 and rep["valid_format"] and rep["matched_terrains"] == 10, rep

    # 2. Missing file -> reward=0
    r, rep = run_eval(None)
    assert r == 0 and not rep["valid_format"]

    # 3. Malformed JSON -> reward=0
    r, rep = run_eval("{bad json")
    assert r == 0 and not rep["valid_format"]

    # 4. Duplicate JSON key -> reward=0
    raw_dup = json.dumps(oracle).replace('"D01":', '"D01": {}, "D01":', 1)
    r, rep = run_eval(raw_dup)
    assert r == 0 and not rep["valid_format"]

    # 5. NaN / Infinity -> reward=0
    for tok in ("NaN", "Infinity", "-Infinity"):
        raw = json.dumps(oracle).replace(str(oracle["terrains"]["D01"]["tir_cx"]), tok, 1)
        r, rep = run_eval(raw)
        assert r == 0 and not rep["valid_format"]

    # 6. Extra top-level key -> reward=0
    bad = copy.deepcopy(oracle); bad["extra"] = 1
    r, rep = run_eval(bad)
    assert r == 0 and not rep["valid_format"]

    # 7. Missing terrain -> reward=0
    bad = copy.deepcopy(oracle); del bad["terrains"]["D10"]
    r, rep = run_eval(bad)
    assert r == 0 and not rep["valid_format"]

    # 8. Duplicate tir_id bijection violation -> reward=0
    bad = copy.deepcopy(oracle)
    bad["terrains"]["D02"]["tir_id"] = bad["terrains"]["D01"]["tir_id"]
    r, rep = run_eval(bad)
    assert r == 0 and not rep["valid_format"]

    # 9. Swapped tir_id (valid format, wrong pairing) -> reward=0
    bad = copy.deepcopy(oracle)
    bad["terrains"]["D01"]["tir_id"], bad["terrains"]["D02"]["tir_id"] = bad["terrains"]["D02"]["tir_id"], bad["terrains"]["D01"]["tir_id"]
    r, rep = run_eval(bad)
    assert r == 0 and rep["valid_format"] and rep["matched_terrains"] == 8

    # 10. Boolean masquerading as float -> reward=0
    bad = copy.deepcopy(oracle); bad["terrains"]["D01"]["tir_cx"] = True
    r, rep = run_eval(bad)
    assert r == 0 and not rep["valid_format"]

    # 11. Huge int 10**400 (OverflowError) -> reward=0
    bad = copy.deepcopy(oracle); bad["terrains"]["D01"]["tir_slant_range_m"] = 10 ** 400
    r, rep = run_eval(bad)
    assert r == 0 and not rep["valid_format"]

    # 12. Non-positive slant_range_m / invalid off_nadir_deg -> reward=0
    bad = copy.deepcopy(oracle); bad["terrains"]["D01"]["tir_slant_range_m"] = -10.0
    r, rep = run_eval(bad)
    assert r == 0 and not rep["valid_format"]
    bad = copy.deepcopy(oracle); bad["terrains"]["D01"]["swir_off_nadir_deg"] = 90.0
    r, rep = run_eval(bad)
    assert r == 0 and not rep["valid_format"]

    # 13. Exact boundary pass (pos=6.0, az=4.0, tilt=3.5, roll=3.5, slant=250.0) -> reward=1
    ok_b = copy.deepcopy(oracle)
    ok_b["terrains"]["D01"]["tir_cx"] += 6.0
    ok_b["terrains"]["D01"]["tir_azimuth_deg"] = (ok_b["terrains"]["D01"]["tir_azimuth_deg"] - 4.0) % 360.0
    ok_b["terrains"]["D01"]["tir_off_nadir_deg"] += 3.5
    ok_b["terrains"]["D01"]["tir_roll_deg"] -= 3.5
    ok_b["terrains"]["D01"]["tir_slant_range_m"] += 250.0
    r, rep = run_eval(ok_b)
    assert r == 1 and rep["valid_format"], rep

    # 14. Circular wraparound pass (+360/-360) -> reward=1
    ok_w = copy.deepcopy(oracle)
    ok_w["terrains"]["D01"]["swir_azimuth_deg"] -= 360.0
    ok_w["terrains"]["D01"]["swir_roll_deg"] += 360.0
    r, rep = run_eval(ok_w)
    assert r == 1 and rep["valid_format"], rep

    # 15-19. Just outside each tolerance -> reward=0
    for field, delta in [
        ("tir_cx", 6.01),
        ("tir_azimuth_deg", 4.01),
        ("tir_off_nadir_deg", 3.51),
        ("tir_roll_deg", 3.51),
        ("swir_slant_range_m", 250.1),
    ]:
        bad = copy.deepcopy(oracle)
        bad["terrains"]["D01"][field] += delta
        r, rep = run_eval(bad)
        assert r == 0 and rep["valid_format"] and rep["matched_terrains"] == 9, (field, rep)

    print("ALL 21/21 verifier edge-case tests PASSED.")


if __name__ == "__main__":
    main()
