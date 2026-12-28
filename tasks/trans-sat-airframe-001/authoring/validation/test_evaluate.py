#!/usr/bin/env python3
"""Regression controls for trans-sat-airframe-001 evaluator and build script."""

from __future__ import annotations

import argparse
import ast
import copy
from decimal import Decimal, localcontext
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import unittest

TASK_DIR = Path(__file__).resolve().parents[2]
TEST_SH = TASK_DIR / "tests" / "test.sh"
EVAL_PY = TASK_DIR / "tests" / "evaluate.py"
GT_JSON = TASK_DIR / "tests" / "gt.json"
SOLVE_SH = TASK_DIR / "solution" / "solve.sh"
BUILD_PY = TASK_DIR / "authoring" / "reproduction" / "build_task.py"
SCALES_JSON = TASK_DIR / "environment" / "assets" / "tile_scales.json"
CONTROLS_JSON = Path(__file__).resolve().parent / "adversarial_controls.json"


def _to_decimal(val) -> Decimal:
    return val if isinstance(val, Decimal) else Decimal(val)


class _DecimalEncoder(json.JSONEncoder):
    """Serialize Decimal values as exact JSON number literals without float loss."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._placeholders: dict[str, str] = {}

    def default(self, obj):
        if isinstance(obj, Decimal):
            token = f"__DEC_{len(self._placeholders)}__"
            raw = format(obj, "f")
            if "." in raw:
                raw = raw.rstrip("0").rstrip(".")
            self._placeholders[token] = raw or "0"
            return token
        return super().default(obj)

    def encode(self, o):
        encoded = super().encode(o)
        for token, literal in self._placeholders.items():
            encoded = encoded.replace(f'"{token}"', literal)
        return encoded


def _dumps_exact(obj) -> str:
    return json.dumps(obj, cls=_DecimalEncoder)


def _load_oracle() -> dict:
    source = SOLVE_SH.read_text(encoding="utf-8")
    match = re.search(r"^\{", source, re.M)
    if match is None:
        raise ValueError("Could not locate JSON heredoc in solution/solve.sh")
    oracle, _ = json.JSONDecoder(parse_float=Decimal).raw_decode(source[match.start():])
    return oracle


def _load_gt() -> dict:
    return json.loads(GT_JSON.read_text(encoding="utf-8"), parse_float=Decimal)


def _run_evaluator(raw_answer: str | None) -> tuple[int, int, dict]:
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        log = root / "log"
        log.mkdir()
        if raw_answer is not None:
            (root / "answer.json").write_text(raw_answer, encoding="utf-8")
        env = dict(
            os.environ,
            VLE_WORKSPACE_DIR=str(root),
            VLE_LOG_DIR=str(log),
            VLE_PYTHON=sys.executable,
        )
        proc = subprocess.run(
            ["bash", str(TEST_SH)],
            env=env,
            capture_output=True,
            text=True,
        )
        reward_text = (log / "reward.txt").read_text(encoding="utf-8").strip()
        report = json.loads((log / "report.json").read_text(encoding="utf-8"))
        return proc.returncode, int(reward_text), report


def _with_tile(oracle: dict, tid: str, **updates) -> dict:
    obj = copy.deepcopy(oracle)
    obj["tiles"][tid].update(updates)
    return obj


def _ratio_bounds(gt: dict, tid: str) -> tuple[Decimal, Decimal, Decimal]:
    abs_tol = _to_decimal(gt["wingspan_ratio_abs_tol"])
    rel_tol = _to_decimal(gt["wingspan_ratio_rel_tol"])
    gt_r = _to_decimal(gt["tiles"][tid]["wingspan_ratio"])
    lim = max(abs_tol, rel_tol * gt_r)
    return gt_r - lim, gt_r + lim, lim


def _sub_eps(val: Decimal, eps: Decimal) -> Decimal:
    with localcontext() as ctx:
        ctx.prec = max(64, len(val.as_tuple().digits) + abs(eps.as_tuple().exponent) + 16)
        return val - eps


def _add_eps(val: Decimal, eps: Decimal) -> Decimal:
    with localcontext() as ctx:
        ctx.prec = max(64, len(val.as_tuple().digits) + abs(eps.as_tuple().exponent) + 16)
        return val + eps


def _build_cases(oracle: dict, gt: dict) -> list[tuple[str, str | None, int]]:
    first_tid = sorted(gt["tiles"].keys())[0]
    first_box = [_to_decimal(c) for c in gt["tiles"][first_tid]["smallest_aircraft_boxes"][0]]
    margin = _to_decimal(gt["smallest_point_margin_px"])
    first_lo, first_hi, _ = _ratio_bounds(gt, first_tid)
    first_edge_x = first_box[0] - margin
    first_edge_y = first_box[1] + first_box[3] / Decimal(2)

    t8_box = [_to_decimal(c) for c in gt["tiles"]["tile_08"]["smallest_aircraft_boxes"][0]]
    t8_lo, t8_hi, _ = _ratio_bounds(gt, "tile_08")
    t8_right_15 = t8_box[0] + t8_box[2] + margin
    t8_mid_y = t8_box[1] + t8_box[3] / Decimal(2)
    t8_pyth_pt = [t8_box[0] - Decimal(9), t8_box[1] - Decimal(12)]

    huge_int_literal = "1" + ("0" * 400)
    oracle_json = _dumps_exact(oracle)

    dup_top = '{"tiles": ' + _dumps_exact(oracle["tiles"]) + ', "tiles": ' + _dumps_exact(oracle["tiles"]) + "}"
    t1_obj = _dumps_exact(oracle["tiles"][first_tid])
    dup_tile = oracle_json.replace(
        f'"{first_tid}": {t1_obj}',
        f'"{first_tid}": {t1_obj}, "{first_tid}": {t1_obj}',
        1,
    )
    ws_collision = oracle_json.replace(
        f'"{first_tid}": {t1_obj}',
        f'"{first_tid}": {t1_obj}, " {first_tid}": {t1_obj}',
        1,
    )

    extra = copy.deepcopy(oracle)
    extra["tiles"]["tile_99"] = copy.deepcopy(oracle["tiles"][first_tid])
    missing = copy.deepcopy(oracle)
    del missing["tiles"][first_tid]

    # Inject raw huge integers and oversized float exponent without going through float().
    def _replace_t8_field(field: str, raw_literal: str) -> str:
        sentinel = f"__RAW_{field}__"
        text = _dumps_exact(_with_tile(oracle, "tile_08", **{field: sentinel}))
        return text.replace(f'"{sentinel}"', raw_literal, 1)

    t1_exact_ratio = first_hi if first_lo < Decimal(1) else first_lo
    t1_outside_ratio = first_hi + Decimal("0.001")

    return [
        ("oracle_valid", oracle_json, 1),
        ("missing_file", None, 0),
        ("empty_file", "", 0),
        ("invalid_json", "{not valid json", 0),
        ("duplicate_top_key", dup_top, 0),
        ("duplicate_tile_key", dup_tile, 0),
        ("whitespace_key_collision", ws_collision, 0),
        ("extra_tile_key", _dumps_exact(extra), 0),
        ("missing_tile_key", _dumps_exact(missing), 0),
        ("bool_as_int_count", _dumps_exact(_with_tile(oracle, first_tid, aircraft_count=True)), 0),
        ("float_as_int_count", _dumps_exact(_with_tile(oracle, first_tid, aircraft_count=float(oracle["tiles"][first_tid]["aircraft_count"]))), 0),
        ("int_as_bool_4eng", _dumps_exact(_with_tile(oracle, first_tid, has_four_engine=1)), 0),
        ("nan_wingspan_ratio", _dumps_exact(_with_tile(oracle, first_tid, wingspan_ratio="__NAN__")).replace('"__NAN__"', "NaN", 1), 0),
        ("oob_point_negative", _dumps_exact(_with_tile(oracle, first_tid, smallest_aircraft_point=[-1.0, 100.0])), 0),
        ("point_exact_15px_inclusive_pass", _dumps_exact(_with_tile(oracle, first_tid, smallest_aircraft_point=[first_edge_x, first_edge_y])), 1),
        ("point_15_01px_fail", _dumps_exact(_with_tile(oracle, first_tid, smallest_aircraft_point=[first_edge_x - Decimal("0.01"), first_edge_y])), 0),
        ("ratio_exact_boundary_pass", _dumps_exact(_with_tile(oracle, first_tid, wingspan_ratio=t1_exact_ratio)), 1),
        ("ratio_just_outside_fail", _dumps_exact(_with_tile(oracle, first_tid, wingspan_ratio=t1_outside_ratio)), 0),
        # Reviewer regression cases (TASK_DESIGN §4.3)
        ("tile_08_exact_85pct_pass", _dumps_exact(_with_tile(oracle, "tile_08", wingspan_ratio=t8_lo)), 1),
        ("tile_08_exact_115pct_pass", _dumps_exact(_with_tile(oracle, "tile_08", wingspan_ratio=t8_hi)), 1),
        ("tile_08_just_below_85pct_fail", _dumps_exact(_with_tile(oracle, "tile_08", wingspan_ratio=_sub_eps(t8_lo, Decimal("1e-30")))), 0),
        ("tile_08_just_above_115pct_fail", _dumps_exact(_with_tile(oracle, "tile_08", wingspan_ratio=_add_eps(t8_hi, Decimal("1e-6")))), 0),
        ("tile_08_point_right_edge_exact_15px_pass", _dumps_exact(_with_tile(oracle, "tile_08", smallest_aircraft_point=[t8_right_15, t8_mid_y])), 1),
        ("tile_08_point_right_edge_outside_fail", _dumps_exact(_with_tile(oracle, "tile_08", smallest_aircraft_point=[_add_eps(t8_right_15, Decimal("0.000001")), t8_mid_y])), 0),
        ("tile_08_point_pythagorean_exact_15px_pass", _dumps_exact(_with_tile(oracle, "tile_08", smallest_aircraft_point=t8_pyth_pt)), 1),
        ("oversized_int_wingspan_ratio", _replace_t8_field("wingspan_ratio", huge_int_literal), 0),
        ("oversized_int_point_coord", _replace_t8_field("smallest_aircraft_point", f"[{huge_int_literal}, 100]"), 0),
        ("oversized_int_aircraft_count", _replace_t8_field("aircraft_count", huge_int_literal), 0),
        ("oversized_float_exponent_wingspan_ratio", _replace_t8_field("wingspan_ratio", "1e9999999"), 0),
    ]


class EvaluateRegressionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.oracle = _load_oracle()
        cls.gt = _load_gt()

    def test_controls(self):
        cases = _build_cases(self.oracle, self.gt)
        for name, raw, expected in cases:
            with self.subTest(case=name):
                rc, reward, report = _run_evaluator(raw)
                self.assertEqual(rc, 0, f"{name}: non-zero exit code {rc}")
                self.assertEqual(reward, expected, f"{name}: expected {expected}, got {reward} ({report.get('error')})")
                self.assertEqual(report.get("reward"), expected)

    def test_all_tiles_exact_wingspan_ratio_bounds(self):
        eps_hi = Decimal("1e-6")
        eps_lo = Decimal("1e-30")
        for tid in sorted(self.gt["tiles"].keys()):
            lo, hi, _ = _ratio_bounds(self.gt, tid)
            expected_lo = 1 if lo >= Decimal(1) else 0
            checks = [
                ("lo_exact", lo, expected_lo),
                ("hi_exact", hi, 1),
                ("lo_outside", _sub_eps(lo, eps_lo), 0),
                ("hi_outside", _add_eps(hi, eps_hi), 0),
            ]
            for label, val, expected in checks:
                with self.subTest(tile=tid, bound=label, value=format(val, "f")):
                    raw = _dumps_exact(_with_tile(self.oracle, tid, wingspan_ratio=val))
                    rc, reward, report = _run_evaluator(raw)
                    self.assertEqual(rc, 0)
                    self.assertEqual(reward, expected, f"{tid} {label}={val}: {report.get('tiles', {}).get(tid)}")

    def test_build_task_py_syntax_valid(self):
        source = BUILD_PY.read_text(encoding="utf-8")
        ast.parse(source, filename=str(BUILD_PY))

    def test_tile_scales_json_valid(self):
        scales = json.loads(SCALES_JSON.read_text(encoding="utf-8"))
        self.assertIn("tiles", scales)
        expected = sorted(self.gt["tiles"].keys())
        self.assertEqual(sorted(scales["tiles"].keys()), expected)
        for tid in expected:
            entry = scales["tiles"][tid]
            self.assertEqual(set(entry.keys()), {"m_per_px_x", "m_per_px_y"})
            sx, sy = entry["m_per_px_x"], entry["m_per_px_y"]
            self.assertIsInstance(sx, (int, float))
            self.assertIsInstance(sy, (int, float))
            self.assertTrue(0.05 < sx < 2.0 and 0.05 < sy < 2.0)


def _write_controls_json() -> int:
    oracle = _load_oracle()
    gt = _load_gt()
    records = []
    for name, raw, expected in _build_cases(oracle, gt):
        rc, reward, _ = _run_evaluator(raw)
        records.append({
            "case": name,
            "expected_reward": expected,
            "actual_reward": reward,
            "exit_code": rc,
            "passed": rc == 0 and reward == expected,
        })
    passed = sum(1 for r in records if r["passed"])
    payload = {"passed": passed, "total": len(records), "cases": records}
    CONTROLS_JSON.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    print(f"Wrote {passed}/{len(records)} passing controls to {CONTROLS_JSON}")
    return 0 if passed == len(records) else 1


if __name__ == "__main__":
    ap = argparse.ArgumentParser(add_help=False)
    ap.add_argument("--write-json", action="store_true")
    known, rest = ap.parse_known_args()
    if known.write_json:
        raise SystemExit(_write_controls_json())
    unittest.main(argv=[sys.argv[0], *rest])
