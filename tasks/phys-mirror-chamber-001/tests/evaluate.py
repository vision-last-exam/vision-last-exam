#!/usr/bin/env python3
"""Offline deterministic binary verifier for phys-mirror-chamber-001."""
from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path


def _no_dup_pairs(pairs: list[tuple[str, object]]) -> dict[str, object]:
    obj: dict[str, object] = {}
    for k, v in pairs:
        if k in obj:
            raise ValueError(f"duplicate JSON key: {k!r}")
        obj[k] = v
    return obj


def _reject_constant(token: str) -> object:
    raise ValueError(f"non-finite JSON constant: {token}")


def _to_finite_float(val: object) -> float | None:
    if isinstance(val, bool) or not isinstance(val, (int, float)):
        return None
    try:
        f = float(val)
    except (OverflowError, ValueError):
        return None
    if not math.isfinite(f):
        return None
    return f


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--gt", required=True, type=Path)
    parser.add_argument("--pred", required=True, type=Path)
    parser.add_argument("--reward", required=True, type=Path)
    parser.add_argument("--report", required=True, type=Path)
    args = parser.parse_args()

    gt = json.loads(args.gt.read_text(encoding="utf-8"))
    gt_pucks: dict[str, dict[str, float]] = gt["pucks"]
    tol_cm = float(gt["tolerance_cm"])

    report: dict[str, object] = {
        "task": "vle/phys-mirror-chamber-001",
        "valid_format": False,
        "tolerance_cm": tol_cm,
        "matched_pucks": 0,
        "total_pucks": len(gt_pucks),
        "max_error_cm": None,
        "per_puck": {},
        "passed": False,
        "reward": 0,
        "error": None,
    }

    if not args.pred.is_file():
        report["error"] = f"prediction file not found: {args.pred}"
    else:
        try:
            raw = args.pred.read_text(encoding="utf-8")
            if not raw.strip():
                raise ValueError("empty prediction file")
            pred = json.loads(raw, object_pairs_hook=_no_dup_pairs, parse_constant=_reject_constant)
        except Exception as exc:
            pred = None
            report["error"] = f"invalid JSON: {type(exc).__name__}"

        if pred is not None:
            if not isinstance(pred, dict) or set(pred.keys()) != {"pucks"}:
                report["error"] = "top-level JSON must be an object with exact key 'pucks'"
            elif not isinstance(pred["pucks"], dict):
                report["error"] = "'pucks' must be a JSON object"
            else:
                pmap = pred["pucks"]
                if not all(isinstance(k, str) for k in pmap.keys()):
                    report["error"] = "puck keys must be strings"
                elif len({k.strip() for k in pmap.keys()}) != len(pmap):
                    report["error"] = "puck keys collide after whitespace stripping"
                elif set(pmap.keys()) != set(gt_pucks.keys()):
                    report["error"] = f"expected exact puck keys {sorted(gt_pucks.keys())}"
                else:
                    per_puck: dict[str, dict[str, object]] = {}
                    ok_fmt = True
                    matched = 0
                    max_err = 0.0
                    for pk in sorted(gt_pucks.keys()):
                        gval = gt_pucks[pk]
                        item = pmap[pk]
                        if not isinstance(item, dict):
                            ok_fmt = False
                            report["error"] = f"puck {pk}: expected JSON object"
                            break
                        if len({k.strip() for k in item.keys()}) != len(item):
                            ok_fmt = False
                            report["error"] = f"puck {pk}: coordinate keys collide after whitespace stripping"
                            break
                        if set(item.keys()) != {"x_cm", "y_cm"}:
                            ok_fmt = False
                            report["error"] = f"puck {pk}: expected exact keys 'x_cm' and 'y_cm'"
                            break
                        px = _to_finite_float(item["x_cm"])
                        py = _to_finite_float(item["y_cm"])
                        if px is None or py is None:
                            ok_fmt = False
                            report["error"] = f"puck {pk}: 'x_cm' and 'y_cm' must be finite numbers"
                            break
                        err = math.hypot(px - float(gval["x_cm"]), py - float(gval["y_cm"]))
                        is_ok = err <= tol_cm
                        if is_ok:
                            matched += 1
                        if err > max_err:
                            max_err = err
                        per_puck[pk] = {"error_cm": round(err, 4), "matched": is_ok}

                    if ok_fmt:
                        report["valid_format"] = True
                        report["per_puck"] = per_puck
                        report["matched_pucks"] = matched
                        report["max_error_cm"] = round(max_err, 4)
                        report["passed"] = (matched == len(gt_pucks))
                        report["reward"] = 1 if report["passed"] else 0

    args.reward.parent.mkdir(parents=True, exist_ok=True)
    args.report.parent.mkdir(parents=True, exist_ok=True)
    args.reward.write_text(f"{report['reward']}\n", encoding="utf-8")
    args.report.write_text(json.dumps(report, indent=2, ensure_ascii=True) + "\n", encoding="utf-8")
    print(json.dumps(report, ensure_ascii=True))
    return 0


if __name__ == "__main__":
    sys.exit(main())
