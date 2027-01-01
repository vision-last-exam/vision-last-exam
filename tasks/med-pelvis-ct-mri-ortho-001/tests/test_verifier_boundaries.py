#!/usr/bin/env python3
"""Boundary and strict-JSON unit tests for the med-pelvis-ct-mri-ortho-001 verifier."""

from decimal import Decimal
import json
import subprocess
import sys
import tempfile
from pathlib import Path

TESTS_DIR = Path(__file__).resolve().parent
EVAL_PY = TESTS_DIR / "evaluate.py"
GT_PATH = TESTS_DIR / "gt.json"


def run_eval(pred_text: str) -> tuple[int, dict]:
    with tempfile.TemporaryDirectory() as td:
        tmp = Path(td)
        pred_p = tmp / "answer.json"
        rew_p = tmp / "reward.txt"
        rep_p = tmp / "report.json"
        pred_p.write_text(pred_text, encoding="utf-8")
        res = subprocess.run(
            [sys.executable, str(EVAL_PY), "--gt", str(GT_PATH), "--pred", str(pred_p), "--reward", str(rew_p), "--report", str(rep_p)],
            capture_output=True,
            text=True,
            check=True,
        )
        assert res.returncode == 0
        reward = int(rew_p.read_text(encoding="utf-8").strip())
        report = json.loads(rep_p.read_text(encoding="utf-8"))
        return reward, report


def serialize_decimal_matches(matches: dict) -> str:
    # Emit exact decimal numeric literals (no float rounding drift).
    parts = []
    for k in sorted(matches):
        v = matches[k]
        parts.append(
            f'    "{k}": {{"mri": "{v["mri"]}", "ct_coronal_y": {v["ct_coronal_y"]}, "mri_axial_z": {v["mri_axial_z"]}}}'
        )
    return "{\n  \"matches\": {\n" + ",\n".join(parts) + "\n  }\n}\n"


def main() -> None:
    gt = json.loads(GT_PATH.read_text(encoding="utf-8"), parse_float=Decimal, parse_int=Decimal)
    base = {k: dict(v) for k, v in gt["matches"].items()}
    tol = gt["thresholds"]["max_row_err_px"]

    # 1. Exact oracle -> reward 1
    rew, rep = run_eval(serialize_decimal_matches(base))
    assert rew == 1 and rep["pass_count"] == 13

    # 2. Exact +10.00 px and -10.00 px on ct_10.png mri_axial_z -> reward 1
    for sign in (Decimal("1"), Decimal("-1")):
        m = {k: dict(v) for k, v in base.items()}
        m["ct_10.png"]["mri_axial_z"] = base["ct_10.png"]["mri_axial_z"] + sign * tol
        rew, rep = run_eval(serialize_decimal_matches(m))
        assert rew == 1 and rep["per_item"]["ct_10.png"]["pass"] is True, (sign, rep["per_item"]["ct_10.png"])

    # 3. Exact +10.00 px / -10.00 px on EVERY coordinate of ALL 13 patients simultaneously -> reward 1
    for sign in (Decimal("1"), Decimal("-1")):
        m = {k: dict(v) for k, v in base.items()}
        for k in m:
            m[k]["ct_coronal_y"] = base[k]["ct_coronal_y"] + sign * tol
            m[k]["mri_axial_z"] = base[k]["mri_axial_z"] - sign * tol
        rew, rep = run_eval(serialize_decimal_matches(m))
        assert rew == 1 and rep["pass_count"] == 13, (sign, rep)

    # 4. Just outside boundary (+10.0001 px and -10.01 px) on ct_10.png mri_axial_z -> reward 0
    for delta in (Decimal("10.0001"), Decimal("-10.01")):
        m = {k: dict(v) for k, v in base.items()}
        m["ct_10.png"]["mri_axial_z"] = base["ct_10.png"]["mri_axial_z"] + delta
        rew, rep = run_eval(serialize_decimal_matches(m))
        assert rew == 0 and rep["per_item"]["ct_10.png"]["pass"] is False, (delta, rep["per_item"]["ct_10.png"])

    # 5. Huge integer, huge float, non-finite constant, unpaired surrogate, duplicate key -> reward 0
    for bad in (
        r'{"matches": {"\ud800": {"mri": "\ud800"}}}',
        serialize_decimal_matches({k: {"mri": v["mri"], "ct_coronal_y": 10**500, "mri_axial_z": 10**500} for k, v in base.items()}),
        '{"matches": {"ct_01.png": {"mri": "mri_01.png", "ct_coronal_y": 1e500, "mri_axial_z": 100.0}}}',
        '{"matches": {"ct_01.png": {"mri": "mri_01.png", "ct_coronal_y": NaN, "mri_axial_z": 100.0}}}',
        '{"matches": {"ct_01.png": {"mri": "mri_01.png", "ct_coronal_y": 100.0, "ct_coronal_y": 100.0, "mri_axial_z": 100.0}}}',
    ):
        rew, _ = run_eval(bad)
        assert rew == 0

    print("ALL VERIFIER BOUNDARY & EDGE-CASE TESTS PASSED!")


if __name__ == "__main__":
    main()
