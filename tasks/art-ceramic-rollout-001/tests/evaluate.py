#!/usr/bin/env python3
"""Strict binary {0, 1} verifier for art-ceramic-rollout-001."""
from __future__ import annotations

import argparse
import json
import math
from pathlib import Path
from typing import Any


def _strict_pairs_hook(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    out: dict[str, Any] = {}
    seen_stripped: set[str] = set()
    for k, v in pairs:
        if not isinstance(k, str):
            raise ValueError("Non-string JSON object key")
        ks = k.strip()
        if k in out or ks in seen_stripped:
            raise ValueError(f"Duplicate or whitespace-colliding JSON key: {k!r}")
        out[k] = v
        seen_stripped.add(ks)
    return out


def _reject_constant(token: str) -> Any:
    raise ValueError(f"Disallowed non-standard JSON constant: {token}")


def load_strict_json(path: Path) -> Any:
    raw = path.read_text(encoding="utf-8")
    if not raw.strip():
        raise ValueError("Empty JSON file")
    return json.loads(
        raw,
        object_pairs_hook=_strict_pairs_hook,
        parse_constant=_reject_constant,
    )


def is_valid_number(val: Any) -> bool:
    if isinstance(val, bool) or not isinstance(val, (int, float)):
        return False
    return math.isfinite(float(val))


def circular_abs_diff_deg(a: float, b: float) -> float:
    d = (a - b) % 360.0
    if d > 180.0:
        d = 360.0 - d
    return abs(d)


def evaluate(answer_path: Path, gt_path: Path) -> tuple[int, dict[str, Any]]:
    gt_data = json.loads(gt_path.read_text(encoding="utf-8"))
    gt_matches: dict[str, dict[str, Any]] = gt_data["matches"]
    az_tol = float(gt_data["azimuth_tolerance_deg"])
    expected_vessels = set(gt_matches.keys())
    expected_rollouts = {v["rollout_id"] for v in gt_matches.values()}

    if not answer_path.exists() or not answer_path.is_file():
        return 0, {"error": "Missing answer.json"}
    try:
        if answer_path.stat().st_size > 1_000_000:
            return 0, {"error": "answer.json exceeds 1 MB limit"}
    except OSError as exc:
        return 0, {"error": f"Unable to stat answer.json: {exc}"}

    try:
        ans = load_strict_json(answer_path)
    except Exception as exc:
        return 0, {"error": f"Invalid JSON: {exc}"}

    if not isinstance(ans, dict) or set(ans.keys()) != {"matches"}:
        return 0, {"error": "Top-level JSON must be an object with exact key {'matches'}"}

    matches = ans["matches"]
    if not isinstance(matches, dict):
        return 0, {"error": "'matches' must be a JSON object"}

    if set(matches.keys()) != expected_vessels:
        missing = sorted(expected_vessels - set(matches.keys()))
        extra = sorted(set(matches.keys()) - expected_vessels)
        return 0, {"error": "Vessel key-set mismatch", "missing": missing, "extra": extra}

    used_rollouts: list[str] = []
    per_item: dict[str, dict[str, Any]] = {}
    id_correct = 0
    az_correct = 0
    joint_correct = 0
    ang_errors: list[float] = []

    for v_id in sorted(expected_vessels):
        entry = matches[v_id]
        if not isinstance(entry, dict):
            return 0, {"error": f"Entry for {v_id} must be a JSON object"}
        if set(entry.keys()) != {"rollout_id", "azimuth_deg"}:
            return 0, {"error": f"Entry for {v_id} must have exact keys 'rollout_id' and 'azimuth_deg'"}
        r_pred = entry["rollout_id"]
        az_pred_raw = entry["azimuth_deg"]
        if not isinstance(r_pred, str) or r_pred not in expected_rollouts:
            return 0, {"error": f"Invalid rollout_id for {v_id}: {r_pred!r}"}
        if not is_valid_number(az_pred_raw):
            return 0, {"error": f"Invalid azimuth_deg for {v_id}: {az_pred_raw!r}"}
        az_pred = float(az_pred_raw)
        if not (0.0 <= az_pred < 360.0):
            return 0, {"error": f"azimuth_deg out of [0, 360) for {v_id}: {az_pred}"}

        used_rollouts.append(r_pred)
        gt_item = gt_matches[v_id]
        gt_r = str(gt_item["rollout_id"])
        gt_az = float(gt_item["azimuth_deg"])

        id_ok = r_pred == gt_r
        err_deg = circular_abs_diff_deg(az_pred, gt_az)
        az_ok = err_deg <= az_tol
        joint_ok = id_ok and az_ok

        id_correct += int(id_ok)
        az_correct += int(az_ok)
        joint_correct += int(joint_ok)
        ang_errors.append(err_deg)
        per_item[v_id] = {
            "pred_rollout": r_pred,
            "id_ok": id_ok,
            "az_err_deg": round(err_deg, 4),
            "az_ok": az_ok,
            "joint_ok": joint_ok,
        }

    is_bijection = len(set(used_rollouts)) == len(expected_rollouts) and set(used_rollouts) == expected_rollouts
    passed = int(is_bijection and joint_correct == len(expected_vessels))

    details = {
        "reward": passed,
        "is_bijection": is_bijection,
        "num_vessels": len(expected_vessels),
        "id_correct": id_correct,
        "az_correct": az_correct,
        "joint_correct": joint_correct,
        "mean_az_err_deg": round(sum(ang_errors) / len(ang_errors), 4) if ang_errors else None,
        "max_az_err_deg": round(max(ang_errors), 4) if ang_errors else None,
        "azimuth_tolerance_deg": az_tol,
        "per_item": per_item,
    }
    return passed, details


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--answer", type=Path, required=True)
    ap.add_argument("--gt", type=Path, required=True)
    ap.add_argument("--reward", type=Path, required=True)
    ap.add_argument("--report", "--details", dest="report", type=Path, default=None)
    args = ap.parse_args()

    reward = 0
    details: dict[str, Any] = {}
    try:
        reward, details = evaluate(args.answer, args.gt)
    except Exception as exc:
        reward = 0
        details = {"error": f"Unhandled evaluator exception: {exc}"}

    args.reward.parent.mkdir(parents=True, exist_ok=True)
    args.reward.write_text(f"{1 if reward == 1 else 0}\n", encoding="utf-8")
    if args.report is not None:
        args.report.parent.mkdir(parents=True, exist_ok=True)
        args.report.write_text(json.dumps(details, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
