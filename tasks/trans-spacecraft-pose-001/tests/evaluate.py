#!/usr/bin/env python3
"""Deterministic offline binary {0, 1} verifier for trans-spacecraft-pose-001."""

from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path

EXPECTED_REFS = [f"ref_{i:02d}" for i in range(1, 7)]
EXPECTED_TARGETS = [f"target_{c}" for c in ("A", "B", "C", "D", "E", "F")]
VALID_MOTIONS = {"approaching", "receding"}
EXPECTED_TOP_FIELDS = {"maneuvers"}
EXPECTED_ENTRY_FIELDS = {
    "matched_target",
    "relative_rotation_deg",
    "target_range_m",
    "radial_motion",
}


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
    gt_maneuvers = gt["maneuvers"]
    tol = gt["tolerances"]
    rot_tol = float(tol["rotation_abs_deg"])
    range_tol = float(tol["range_abs_m"])

    report = {
        "task": "vle/trans-spacecraft-pose-001",
        "valid_format": False,
        "match_passes": 0,
        "motion_passes": 0,
        "rotation_passes": 0,
        "range_passes": 0,
        "per_reference": {},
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
            elif not isinstance(pred.get("maneuvers"), dict) or set(pred["maneuvers"].keys()) != set(EXPECTED_REFS):
                report["error"] = f"'maneuvers' must be an object with exact keys {EXPECTED_REFS}"
            else:
                schema_ok = True
                seen_targets = []
                for rid in EXPECTED_REFS:
                    entry = pred["maneuvers"][rid]
                    if not isinstance(entry, dict) or set(entry.keys()) != EXPECTED_ENTRY_FIELDS:
                        report["error"] = f"{rid} must have exact keys {sorted(EXPECTED_ENTRY_FIELDS)}"
                        schema_ok = False
                        break
                    mt = entry["matched_target"]
                    if not isinstance(mt, str) or mt not in EXPECTED_TARGETS:
                        report["error"] = f"{rid} matched_target must be in {EXPECTED_TARGETS}"
                        schema_ok = False
                        break
                    seen_targets.append(mt)
                    if not isinstance(entry["radial_motion"], str) or entry["radial_motion"] not in VALID_MOTIONS:
                        report["error"] = f"{rid} radial_motion must be in {sorted(VALID_MOTIONS)}"
                        schema_ok = False
                        break
                    if not (
                        is_finite_number(entry["relative_rotation_deg"])
                        and is_finite_number(entry["target_range_m"])
                    ):
                        report["error"] = f"{rid} relative_rotation_deg and target_range_m must be finite numbers"
                        schema_ok = False
                        break

                if schema_ok and set(seen_targets) != set(EXPECTED_TARGETS):
                    report["error"] = f"matched_target values must form a duplicate-free bijection over {EXPECTED_TARGETS}"
                    schema_ok = False

                if schema_ok:
                    report["valid_format"] = True
                    match_ok_cnt = 0
                    mot_ok_cnt = 0
                    rot_ok_cnt = 0
                    rng_ok_cnt = 0

                    for rid in EXPECTED_REFS:
                        pe = pred["maneuvers"][rid]
                        ge = gt_maneuvers[rid]
                        m_ok = pe["matched_target"] == ge["matched_target"]
                        mot_ok = pe["radial_motion"] == ge["radial_motion"]
                        rot_err = abs(float(pe["relative_rotation_deg"]) - float(ge["relative_rotation_deg"]))
                        rng_err = abs(float(pe["target_range_m"]) - float(ge["target_range_m"]))

                        # Inclusive thresholds applied BEFORE diagnostic rounding
                        r_ok = rot_err <= rot_tol
                        d_ok = rng_err <= range_tol

                        match_ok_cnt += int(m_ok)
                        mot_ok_cnt += int(mot_ok)
                        rot_ok_cnt += int(r_ok)
                        rng_ok_cnt += int(d_ok)

                        report["per_reference"][rid] = {
                            "match_ok": m_ok,
                            "motion_ok": mot_ok,
                            "rot_abs_err_deg": round(rot_err, 6),
                            "rotation_ok": r_ok,
                            "range_abs_err_m": round(rng_err, 6),
                            "range_ok": d_ok,
                        }

                    report["match_passes"] = match_ok_cnt
                    report["motion_passes"] = mot_ok_cnt
                    report["rotation_passes"] = rot_ok_cnt
                    report["range_passes"] = rng_ok_cnt

                    total_checks = 4 * len(EXPECTED_REFS)
                    passed_checks = match_ok_cnt + mot_ok_cnt + rot_ok_cnt + rng_ok_cnt
                    report["continuous_score"] = round(passed_checks / total_checks, 6)
                    report["passed"] = passed_checks == total_checks
                    report["reward"] = 1 if report["passed"] else 0

    args.reward.parent.mkdir(parents=True, exist_ok=True)
    args.report.parent.mkdir(parents=True, exist_ok=True)
    args.reward.write_text(f"{report['reward']}\n", encoding="utf-8")
    args.report.write_text(json.dumps(report, ensure_ascii=True, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report, ensure_ascii=True))
    return 0


if __name__ == "__main__":
    sys.exit(main())
