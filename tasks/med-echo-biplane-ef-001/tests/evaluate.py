#!/usr/bin/env python3
"""Deterministic offline binary {0, 1} verifier for med-echo-biplane-ef-001."""

from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path

EXPECTED_CASES = [f"case_{i:02d}" for i in range(1, 7)]
VALID_PHASES = {"systolic", "diastolic"}
VALID_CATEGORIES = {"reduced", "mildly_reduced", "preserved"}
EXPECTED_CASE_FIELDS = {"phase_4ch", "phase_2ch", "edv_ml", "esv_ml", "lvef_pct", "ef_category"}
EXPECTED_TOP_FIELDS = {"cases", "ascending_lvef_order"}


def unique_object_fields(pairs):
    result = {}
    trimmed = set()
    for key, value in pairs:
        if not isinstance(key, str):
            raise ValueError("non-string JSON key")
        tk = key.strip()
        if key in result or tk in trimmed:
            raise ValueError(f"duplicate or whitespace-colliding JSON key: {key!r}")
        result[key] = value
        trimmed.add(tk)
    return result


def is_finite_number(val) -> bool:
    return isinstance(val, (int, float)) and not isinstance(val, bool) and math.isfinite(float(val))


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--gt", required=True, type=Path)
    parser.add_argument("--pred", required=True, type=Path)
    parser.add_argument("--reward", required=True, type=Path)
    parser.add_argument("--report", required=True, type=Path)
    args = parser.parse_args()

    gt = json.loads(args.gt.read_text(encoding="utf-8"))
    gt_cases = gt["cases"]
    gt_order = gt["ascending_lvef_order"]
    tol = gt["tolerances"]
    lvef_tol = float(tol["lvef_abs_pct_points"])
    edv_rtol = float(tol["edv_rel_tol"])
    esv_rtol = float(tol["esv_rel_tol"])

    report = {
        "task": "vle/med-echo-biplane-ef-001",
        "valid_format": False,
        "phase_matches": 0,
        "category_matches": 0,
        "edv_passes": 0,
        "esv_passes": 0,
        "lvef_passes": 0,
        "order_exact_match": False,
        "per_case": {},
        "continuous_score": 0.0,
        "passed": False,
        "reward": 0,
        "error": None,
    }

    if not args.pred.is_file():
        report["error"] = f"prediction file not found: {args.pred}"
    else:
        try:
            raw_bytes = args.pred.read_bytes()
            if len(raw_bytes) > 256 * 1024:
                raise ValueError("prediction file exceeds 256 KiB limit")
            pred = json.loads(raw_bytes.decode("utf-8"), object_pairs_hook=unique_object_fields)
        except Exception as exc:
            pred = None
            report["error"] = f"invalid JSON: {exc}"

        if report["error"] is None:
            if not isinstance(pred, dict) or set(pred.keys()) != EXPECTED_TOP_FIELDS:
                report["error"] = f"top-level JSON object must contain exact keys {sorted(EXPECTED_TOP_FIELDS)}"
            elif not isinstance(pred.get("cases"), dict) or set(pred["cases"].keys()) != set(EXPECTED_CASES):
                report["error"] = f"'cases' must be an object with exact keys {EXPECTED_CASES}"
            elif not isinstance(pred.get("ascending_lvef_order"), list) or len(pred["ascending_lvef_order"]) != len(EXPECTED_CASES):
                report["error"] = f"'ascending_lvef_order' must be a list of {len(EXPECTED_CASES)} case IDs"
            elif any(not isinstance(x, str) for x in pred["ascending_lvef_order"]) or set(pred["ascending_lvef_order"]) != set(EXPECTED_CASES):
                report["error"] = f"'ascending_lvef_order' must be a duplicate-free permutation of {EXPECTED_CASES}"
            else:
                schema_ok = True
                for cid in EXPECTED_CASES:
                    entry = pred["cases"][cid]
                    if not isinstance(entry, dict) or set(entry.keys()) != EXPECTED_CASE_FIELDS:
                        report["error"] = f"{cid} must have exact keys {sorted(EXPECTED_CASE_FIELDS)}"
                        schema_ok = False
                        break
                    if entry["phase_4ch"] not in VALID_PHASES or entry["phase_2ch"] not in VALID_PHASES:
                        report["error"] = f"{cid} phase_4ch/phase_2ch must be in {sorted(VALID_PHASES)}"
                        schema_ok = False
                        break
                    if entry["ef_category"] not in VALID_CATEGORIES:
                        report["error"] = f"{cid} ef_category must be in {sorted(VALID_CATEGORIES)}"
                        schema_ok = False
                        break
                    if not (is_finite_number(entry["edv_ml"]) and is_finite_number(entry["esv_ml"]) and is_finite_number(entry["lvef_pct"])):
                        report["error"] = f"{cid} edv_ml, esv_ml, and lvef_pct must be finite numbers"
                        schema_ok = False
                        break

                if schema_ok:
                    report["valid_format"] = True
                    phase_ok_cnt = 0
                    cat_ok_cnt = 0
                    edv_ok_cnt = 0
                    esv_ok_cnt = 0
                    lvef_ok_cnt = 0

                    for cid in EXPECTED_CASES:
                        pe = pred["cases"][cid]
                        ge = gt_cases[cid]
                        ph4_ok = (pe["phase_4ch"] == ge["phase_4ch"])
                        ph2_ok = (pe["phase_2ch"] == ge["phase_2ch"])
                        cat_ok = (pe["ef_category"] == ge["ef_category"])

                        edv_rel_err = abs(float(pe["edv_ml"]) - float(ge["edv_ml"])) / float(ge["edv_ml"])
                        esv_rel_err = abs(float(pe["esv_ml"]) - float(ge["esv_ml"])) / float(ge["esv_ml"])
                        lvef_abs_err = abs(float(pe["lvef_pct"]) - float(ge["lvef_pct"]))

                        # Apply inclusive thresholds BEFORE any diagnostic rounding
                        edv_ok = (edv_rel_err <= edv_rtol)
                        esv_ok = (esv_rel_err <= esv_rtol)
                        lvef_ok = (lvef_abs_err <= lvef_tol)

                        phase_ok_cnt += int(ph4_ok) + int(ph2_ok)
                        cat_ok_cnt += int(cat_ok)
                        edv_ok_cnt += int(edv_ok)
                        esv_ok_cnt += int(esv_ok)
                        lvef_ok_cnt += int(lvef_ok)

                        report["per_case"][cid] = {
                            "phase_4ch_ok": ph4_ok,
                            "phase_2ch_ok": ph2_ok,
                            "ef_category_ok": cat_ok,
                            "edv_rel_err": round(edv_rel_err, 6),
                            "edv_ok": edv_ok,
                            "esv_rel_err": round(esv_rel_err, 6),
                            "esv_ok": esv_ok,
                            "lvef_abs_err": round(lvef_abs_err, 6),
                            "lvef_ok": lvef_ok,
                        }

                    order_ok = (pred["ascending_lvef_order"] == gt_order)
                    report["phase_matches"] = phase_ok_cnt
                    report["category_matches"] = cat_ok_cnt
                    report["edv_passes"] = edv_ok_cnt
                    report["esv_passes"] = esv_ok_cnt
                    report["lvef_passes"] = lvef_ok_cnt
                    report["order_exact_match"] = order_ok

                    total_checks = 12 + 6 + 6 + 6 + 6 + 1
                    passed_checks = phase_ok_cnt + cat_ok_cnt + edv_ok_cnt + esv_ok_cnt + lvef_ok_cnt + int(order_ok)
                    report["continuous_score"] = round(passed_checks / total_checks, 6)
                    report["passed"] = (passed_checks == total_checks)
                    report["reward"] = 1 if report["passed"] else 0

    args.reward.parent.mkdir(parents=True, exist_ok=True)
    args.report.parent.mkdir(parents=True, exist_ok=True)
    args.reward.write_text(f"{report['reward']}\n", encoding="utf-8")
    args.report.write_text(json.dumps(report, ensure_ascii=True, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report, ensure_ascii=True))
    return 0


if __name__ == "__main__":
    sys.exit(main())
