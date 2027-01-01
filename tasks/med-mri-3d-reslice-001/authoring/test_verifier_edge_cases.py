#!/usr/bin/env python3
"""Edge-case unit tests for tests/evaluate.py (§4.3 verifier hardening)."""

from __future__ import annotations

import copy
import json
import math
import subprocess
import sys
import tempfile
from pathlib import Path

TASK_DIR = Path(__file__).resolve().parent.parent
EVAL_PY = TASK_DIR / "tests" / "evaluate.py"
GT_JSON = TASK_DIR / "tests" / "gt.json"


def run_eval(pred_text: str | None) -> tuple[int, dict]:
    with tempfile.TemporaryDirectory(prefix="mri3d_edge_") as tmp:
        tdir = Path(tmp)
        pred_p = tdir / "answer.json"
        if pred_text is not None:
            pred_p.write_text(pred_text, encoding="utf-8")
        rew_p = tdir / "reward.txt"
        rep_p = tdir / "report.json"
        subprocess.run(
            [sys.executable, str(EVAL_PY), "--gt", str(GT_JSON), "--pred", str(pred_p), "--reward", str(rew_p), "--report", str(rep_p)],
            check=True,
        )
        return int(rew_p.read_text().strip()), json.loads(rep_p.read_text())


def gt_valid_pred(gt: dict) -> dict:
    return {
        "slices": {
            qid: {
                "patient_id": v["patient_id"],
                "center": list(v["center"]),
                "u": list(v["u"]),
                "v": list(v["v"]),
                "scale_mm_per_px": float(v["scale_mm_per_px"]),
            }
            for qid, v in gt["slices"].items()
        }
    }


def main() -> None:
    gt = json.loads(GT_JSON.read_text(encoding="utf-8"))
    base = gt_valid_pred(gt)
    passed = 0

    def check(name: str, text: str | None, exp_reward: int, exp_valid: bool | None = None) -> None:
        nonlocal passed
        r, rep = run_eval(text)
        assert r == exp_reward, f"[{name}] expected reward={exp_reward}, got {r}: {rep}"
        if exp_valid is not None:
            assert rep["valid_format"] is exp_valid, f"[{name}] expected valid_format={exp_valid}, got {rep['valid_format']}"
        passed += 1

    check("exact_gt", json.dumps(base), 1, True)
    check("missing_file", None, 0, False)
    check("corrupt_json", "{bad json", 0, False)
    check("extra_top_key", json.dumps({**base, "extra": 1}), 0, False)

    p5 = copy.deepcopy(base)
    del p5["slices"]["Q12"]
    check("missing_slice", json.dumps(p5), 0, False)

    p6 = copy.deepcopy(base)
    p6["slices"]["Q13"] = copy.deepcopy(p6["slices"]["Q01"])
    check("extra_slice", json.dumps(p6), 0, False)

    dup_txt = json.dumps(base).replace('"Q01":', '"Q01": {"patient_id":"P01","center":[0,0,0],"u":[1,0,0],"v":[0,1,0],"scale_mm_per_px":1.0}, "Q01":', 1)
    check("duplicate_key", dup_txt, 0, False)

    p8 = copy.deepcopy(base)
    p8["slices"]["Q01"]["center"][0] = True
    check("bool_as_number", json.dumps(p8), 0, False)

    check("nan_constant", json.dumps(base).replace(str(base["slices"]["Q01"]["center"][0]), "NaN", 1), 0, False)
    check("inf_constant", json.dumps(base).replace(str(base["slices"]["Q01"]["center"][0]), "Infinity", 1), 0, False)

    huge_txt = json.dumps(base).replace(str(base["slices"]["Q01"]["center"][0]), "1" + "0" * 400, 1)
    check("huge_int_overflow", huge_txt, 0, False)

    p11 = copy.deepcopy(base)
    p11["slices"]["Q01"]["patient_id"] = "P99"
    check("invalid_patient_id", json.dumps(p11), 0, False)

    p12 = copy.deepcopy(base)
    p12["slices"]["Q01"]["patient_id"] = "P02" if base["slices"]["Q01"]["patient_id"] == "P01" else "P01"
    check("wrong_patient_id", json.dumps(p12), 0, True)

    p13 = copy.deepcopy(base)
    p13["slices"]["Q01"]["u"] = [x * 2.0 for x in p13["slices"]["Q01"]["u"]]
    check("non_unit_u", json.dumps(p13), 0, False)

    p14 = copy.deepcopy(base)
    p14["slices"]["Q01"]["v"] = list(p14["slices"]["Q01"]["u"])
    check("non_orthogonal_uv", json.dumps(p14), 0, False)

    p15 = copy.deepcopy(base)
    p15["slices"]["Q01"]["u"] = [-x for x in p15["slices"]["Q01"]["u"]]
    check("wrong_chirality_mirror", json.dumps(p15), 0, True)

    p16 = copy.deepcopy(base)
    p16["slices"]["Q01"]["scale_mm_per_px"] = -1.0
    check("negative_scale", json.dumps(p16), 0, False)

    p17 = copy.deepcopy(base)
    p17["slices"]["Q01"]["scale_mm_per_px"] += 0.035
    check("scale_just_inside", json.dumps(p17), 1, True)

    p18 = copy.deepcopy(base)
    p18["slices"]["Q01"]["scale_mm_per_px"] += 0.045
    check("scale_just_outside", json.dumps(p18), 0, True)

    p19 = copy.deepcopy(base)
    p19["slices"]["Q01"]["center"][0] += 3.0
    check("center_exact_boundary", json.dumps(p19), 1, True)

    p20 = copy.deepcopy(base)
    p20["slices"]["Q01"]["center"][0] += 3.01
    check("center_just_outside", json.dumps(p20), 0, True)

    # Exact 4.0 deg boundary hit (floating-point inclusive tolerance)
    p21 = copy.deepcopy(base)
    th = math.radians(4.0)
    u0, v0 = p21["slices"]["Q01"]["u"], p21["slices"]["Q01"]["v"]
    p21["slices"]["Q01"]["u"] = [math.cos(th) * u0[k] + math.sin(th) * v0[k] for k in range(3)]
    p21["slices"]["Q01"]["v"] = [-math.sin(th) * u0[k] + math.cos(th) * v0[k] for k in range(3)]
    check("angle_exact_4deg_boundary", json.dumps(p21), 1, True)

    p22 = copy.deepcopy(base)
    th2 = math.radians(4.05)
    p22["slices"]["Q01"]["u"] = [math.cos(th2) * u0[k] + math.sin(th2) * v0[k] for k in range(3)]
    p22["slices"]["Q01"]["v"] = [-math.sin(th2) * u0[k] + math.cos(th2) * v0[k] for k in range(3)]
    check("angle_just_outside", json.dumps(p22), 0, True)

    p23 = copy.deepcopy(base)
    p23["slices"]["Q01"]["scale_mm_per_px"] += 0.04
    check("scale_exact_boundary", json.dumps(p23), 1, True)

    # Non-unit vectors within [0.95, 1.05] whose raw dot <= 0.05 (0.04992) but normalized cosine > 0.05 (0.0541) -> rejected
    p24 = copy.deepcopy(base)
    p24["slices"]["Q01"]["u"] = [0.96, 0.0, 0.0]
    p24["slices"]["Q01"]["v"] = [0.052, 0.96, 0.0]
    check("non_unit_norm_dot_rejected", json.dumps(p24), 0, False)

    print(f"ALL {passed}/25 verifier edge-case tests PASSED.")


if __name__ == "__main__":
    main()
