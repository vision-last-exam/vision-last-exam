#!/usr/bin/env python3
"""Deterministic offline binary {0, 1} verifier for game-chessboard-woodgrain-001."""

from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path

EXPECTED_QUERIES = [f"query_{i:02d}" for i in range(1, 8)]
EXPECTED_SPECIMENS = [f"specimen_{c}" for c in ("A", "B", "C", "D", "E", "F", "G")]
EXPECTED_TOP_FIELDS = {"queries"}
EXPECTED_ENTRY_FIELDS = {"matched_specimen", "rotation_cw_deg"}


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


def circular_error_deg(pred_deg: float, gt_deg: float) -> float:
    diff = (pred_deg - gt_deg + 180.0) % 360.0 - 180.0
    return abs(diff)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--gt", required=True, type=Path)
    parser.add_argument("--pred", required=True, type=Path)
    parser.add_argument("--reward", required=True, type=Path)
    parser.add_argument("--report", required=True, type=Path)
    args = parser.parse_args()

    gt = json.loads(args.gt.read_text(encoding="utf-8"))
    gt_queries = gt["queries"]
    rot_tol = float(gt["tolerances"]["rotation_circ_abs_deg"])

    report = {
        "task": "vle/game-chessboard-woodgrain-001",
        "valid_format": False,
        "match_passes": 0,
        "rotation_passes": 0,
        "joint_passes": 0,
        "per_query": {},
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
            elif not isinstance(pred.get("queries"), dict) or set(pred["queries"].keys()) != set(EXPECTED_QUERIES):
                report["error"] = f"'queries' must be an object with exact keys {EXPECTED_QUERIES}"
            else:
                schema_ok = True
                seen_specimens = []
                for qid in EXPECTED_QUERIES:
                    entry = pred["queries"][qid]
                    if not isinstance(entry, dict) or set(entry.keys()) != EXPECTED_ENTRY_FIELDS:
                        report["error"] = f"{qid} must have exact keys {sorted(EXPECTED_ENTRY_FIELDS)}"
                        schema_ok = False
                        break
                    ms = entry["matched_specimen"]
                    if not isinstance(ms, str) or ms not in EXPECTED_SPECIMENS:
                        report["error"] = f"{qid} matched_specimen must be in {EXPECTED_SPECIMENS}"
                        schema_ok = False
                        break
                    seen_specimens.append(ms)
                    if not is_finite_number(entry["rotation_cw_deg"]):
                        report["error"] = f"{qid} rotation_cw_deg must be a finite number"
                        schema_ok = False
                        break

                if schema_ok and set(seen_specimens) != set(EXPECTED_SPECIMENS):
                    report["error"] = f"matched_specimen values must form a duplicate-free bijection over {EXPECTED_SPECIMENS}"
                    schema_ok = False

                if schema_ok:
                    report["valid_format"] = True
                    match_ok_cnt = 0
                    rot_ok_cnt = 0
                    joint_ok_cnt = 0

                    for qid in EXPECTED_QUERIES:
                        pe = pred["queries"][qid]
                        ge = gt_queries[qid]
                        m_ok = pe["matched_specimen"] == ge["matched_specimen"]
                        circ_err = circular_error_deg(float(pe["rotation_cw_deg"]), float(ge["rotation_cw_deg"]))
                        # Inclusive threshold applied BEFORE diagnostic rounding
                        r_ok = m_ok and (circ_err <= rot_tol)
                        j_ok = m_ok and r_ok

                        match_ok_cnt += int(m_ok)
                        rot_ok_cnt += int(r_ok)
                        joint_ok_cnt += int(j_ok)

                        report["per_query"][qid] = {
                            "match_ok": m_ok,
                            "rot_circ_err_deg": round(circ_err, 6) if m_ok else None,
                            "rotation_ok": r_ok,
                            "joint_ok": j_ok,
                        }

                    report["match_passes"] = match_ok_cnt
                    report["rotation_passes"] = rot_ok_cnt
                    report["joint_passes"] = joint_ok_cnt
                    report["continuous_score"] = round(joint_ok_cnt / len(EXPECTED_QUERIES), 6)
                    report["passed"] = joint_ok_cnt == len(EXPECTED_QUERIES)
                    report["reward"] = 1 if report["passed"] else 0

    args.reward.parent.mkdir(parents=True, exist_ok=True)
    args.report.parent.mkdir(parents=True, exist_ok=True)
    args.reward.write_text(f"{report['reward']}\n", encoding="utf-8")
    args.report.write_text(json.dumps(report, ensure_ascii=True, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report, ensure_ascii=True))
    return 0


if __name__ == "__main__":
    sys.exit(main())
