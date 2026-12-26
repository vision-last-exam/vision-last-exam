#!/usr/bin/env python3
"""Strict deterministic offline verifier for phys-hologram-refocus-001.

Uses Python standard library ONLY so it runs reliably in any Harbor verifier
environment without external scientific package dependencies.
"""

from __future__ import annotations

import argparse
import itertools
import json
import math
import os
import sys
from pathlib import Path
from typing import Any

MAX_PRED_BYTES = 5 * 1024 * 1024  # 5 MB hard cap

REQUIRED_CASE_KEYS = frozenset(
    {
        "object_count",
        "total_object_area_px",
        "largest_area_centroid",
        "highest_phase_centroid",
        "most_elongated_centroid",
        "most_elongated_orientation_deg",
        "objects",
    }
)

REQUIRED_OBJECT_KEYS = frozenset(
    {
        "centroid_x",
        "centroid_y",
        "area_px",
        "major_axis_px",
        "minor_axis_px",
    }
)


class PredictionValidationError(Exception):
    """Raised when the submitted prediction fails format, security, or schema rules."""


def _reject_duplicate_keys(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    out: dict[str, Any] = {}
    for k, v in pairs:
        if k in out:
            raise PredictionValidationError(f"Duplicate JSON key detected: {k!r}")
        out[k] = v
    return out


def _reject_nonfinite_constant(token: str) -> Any:
    raise PredictionValidationError(f"Non-finite JSON constant not allowed: {token!r}")


def _is_real_number(val: Any) -> bool:
    return isinstance(val, (int, float)) and not isinstance(val, bool) and math.isfinite(float(val))


def _is_strict_int(val: Any) -> bool:
    return isinstance(val, int) and not isinstance(val, bool)


def _check_centroid_pair(val: Any, field: str, width: int, height: int) -> tuple[float, float]:
    if not isinstance(val, list) or len(val) != 2:
        raise PredictionValidationError(f"{field} must be a 2-element [x, y] list")
    x, y = val[0], val[1]
    if not (_is_real_number(x) and _is_real_number(y)):
        raise PredictionValidationError(f"{field} elements must be finite numbers")
    xf, yf = float(x), float(y)
    if not (0.0 <= xf <= width - 1 and 0.0 <= yf <= height - 1):
        raise PredictionValidationError(f"{field} ({xf}, {yf}) out of image bounds [0,{width-1}]x[0,{height-1}]")
    return xf, yf


def _circular_angle_diff_180(a: float, b: float) -> float:
    d = abs((a - b) % 180.0)
    return min(d, 180.0 - d)


def _optimal_assignment(cost_matrix: list[list[float]]) -> list[tuple[int, int]]:
    """Exact minimum-cost 1-to-1 assignment (pure stdlib).

    Uses exact enumeration for n <= 8 (fast: 5! = 120) and exact Kuhn-Munkres
    (Hungarian) algorithm for n > 8.
    """
    n = len(cost_matrix)
    if n == 0:
        return []
    if n <= 8:
        best_cost = float("inf")
        best_perm: tuple[int, ...] | None = None
        for perm in itertools.permutations(range(n)):
            c = sum(cost_matrix[i][perm[i]] for i in range(n))
            if c < best_cost:
                best_cost = c
                best_perm = perm
        assert best_perm is not None
        return [(i, best_perm[i]) for i in range(n)]

    # Standard O(n^3) 1-indexed Hungarian algorithm for arbitrary square matrix
    u = [0.0] * (n + 1)
    v = [0.0] * (n + 1)
    p = [0] * (n + 1)
    way = [0] * (n + 1)
    for i in range(1, n + 1):
        p[0] = i
        j0 = 0
        minv = [float("inf")] * (n + 1)
        used = [False] * (n + 1)
        while True:
            used[j0] = True
            i0 = p[j0]
            delta = float("inf")
            j1 = 0
            for j in range(1, n + 1):
                if not used[j]:
                    cur = cost_matrix[i0 - 1][j - 1] - u[i0] - v[j]
                    if cur < minv[j]:
                        minv[j] = cur
                        way[j] = j0
                    if minv[j] < delta:
                        delta = minv[j]
                        j1 = j
            for j in range(n + 1):
                if used[j]:
                    u[p[j]] += delta
                    v[j] -= delta
                else:
                    minv[j] -= delta
            j0 = j1
            if p[j0] == 0:
                break
        while True:
            j1 = way[j0]
            p[j0] = p[j1]
            j0 = j1
            if j0 == 0:
                break
    res = [0] * n
    for j in range(1, n + 1):
        res[p[j] - 1] = j - 1
    return [(i, res[i]) for i in range(n)]


def load_strict_prediction(pred_path: Path) -> dict[str, Any]:
    """Load prediction JSON while rejecting symlinks, oversize files, duplicate keys, and NaN/Inf."""
    if os.path.islink(pred_path):
        raise PredictionValidationError(f"Prediction path must not be a symlink: {pred_path}")
    if not pred_path.exists():
        raise PredictionValidationError(f"Prediction file does not exist: {pred_path}")
    if not pred_path.is_file():
        raise PredictionValidationError(f"Prediction path is not a regular file: {pred_path}")

    st = pred_path.lstat()
    if st.st_size == 0:
        raise PredictionValidationError("Prediction file is empty")
    if st.st_size > MAX_PRED_BYTES:
        raise PredictionValidationError(f"Prediction file exceeds {MAX_PRED_BYTES} bytes ({st.st_size} bytes)")

    try:
        raw_text = pred_path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as exc:
        raise PredictionValidationError(f"Could not read UTF-8 prediction file: {exc}") from exc

    try:
        parsed = json.loads(
            raw_text,
            object_pairs_hook=_reject_duplicate_keys,
            parse_constant=_reject_nonfinite_constant,
        )
    except PredictionValidationError:
        raise
    except json.JSONDecodeError as exc:
        raise PredictionValidationError(f"Malformed JSON: {exc}") from exc

    if not isinstance(parsed, dict):
        raise PredictionValidationError("Top-level JSON must be an object")
    if set(parsed.keys()) != {"cases"}:
        raise PredictionValidationError(
            f"Top-level JSON must contain exact key {{'cases'}}, got {sorted(parsed.keys())}"
        )
    if not isinstance(parsed["cases"], dict):
        raise PredictionValidationError("'cases' must be a JSON object")
    return parsed


def evaluate_prediction(gt_doc: dict[str, Any], pred_doc: dict[str, Any]) -> dict[str, Any]:
    opt = gt_doc["provenance"]["optical_parameters"]
    width = int(opt["image_width_px"])
    height = int(opt["image_height_px"])
    tols = gt_doc["tolerances"]
    tol_centroid = float(tols["centroid_px"])
    tol_area_rel = float(tols["area_rel"])
    tol_axis = float(tols["axis_px"])
    tol_total_area_rel = float(tols["total_area_rel"])
    tol_orient = float(tols["orientation_deg"])

    gt_cases = gt_doc["cases"]
    pred_cases = pred_doc["cases"]

    gt_keys = set(gt_cases.keys())
    pred_keys = set(pred_cases.keys())
    if pred_keys != gt_keys:
        missing = sorted(gt_keys - pred_keys)
        extra = sorted(pred_keys - gt_keys)
        raise PredictionValidationError(f"Case ID mismatch: missing={missing}, extra={extra}")

    per_case: dict[str, Any] = {}
    passed_cases = 0

    global_max_centroid = 0.0
    global_max_area_rel = 0.0
    global_max_axis = 0.0
    global_max_total_area_rel = 0.0
    global_max_orient = 0.0

    for cid in sorted(gt_keys):
        gt_c = gt_cases[cid]
        pr_c = pred_cases[cid]
        if not isinstance(pr_c, dict):
            raise PredictionValidationError(f"{cid}: case entry must be an object")
        pr_field_set = set(pr_c.keys())
        if pr_field_set != REQUIRED_CASE_KEYS:
            missing = sorted(REQUIRED_CASE_KEYS - pr_field_set)
            extra = sorted(pr_field_set - REQUIRED_CASE_KEYS)
            raise PredictionValidationError(f"{cid}: field mismatch missing={missing}, extra={extra}")

        if not _is_strict_int(pr_c["object_count"]) or pr_c["object_count"] < 0:
            raise PredictionValidationError(f"{cid}: object_count must be a non-negative integer")
        if not _is_real_number(pr_c["total_object_area_px"]) or float(pr_c["total_object_area_px"]) <= 0.0:
            raise PredictionValidationError(f"{cid}: total_object_area_px must be a positive finite number")
        if not _is_real_number(pr_c["most_elongated_orientation_deg"]):
            raise PredictionValidationError(f"{cid}: most_elongated_orientation_deg must be a finite number")
        pred_orient = float(pr_c["most_elongated_orientation_deg"])
        if not (0.0 <= pred_orient < 180.0):
            raise PredictionValidationError(f"{cid}: most_elongated_orientation_deg must be in [0, 180), got {pred_orient}")

        pred_la = _check_centroid_pair(pr_c["largest_area_centroid"], f"{cid}.largest_area_centroid", width, height)
        pred_hp = _check_centroid_pair(pr_c["highest_phase_centroid"], f"{cid}.highest_phase_centroid", width, height)
        pred_me = _check_centroid_pair(pr_c["most_elongated_centroid"], f"{cid}.most_elongated_centroid", width, height)

        pr_objs = pr_c["objects"]
        if not isinstance(pr_objs, list):
            raise PredictionValidationError(f"{cid}: objects must be a list")
        if len(pr_objs) != pr_c["object_count"]:
            raise PredictionValidationError(
                f"{cid}: len(objects)={len(pr_objs)} does not match object_count={pr_c['object_count']}"
            )

        parsed_objs: list[dict[str, float]] = []
        for idx, obj in enumerate(pr_objs):
            if not isinstance(obj, dict):
                raise PredictionValidationError(f"{cid}.objects[{idx}] must be an object")
            oset = set(obj.keys())
            if oset != REQUIRED_OBJECT_KEYS:
                missing = sorted(REQUIRED_OBJECT_KEYS - oset)
                extra = sorted(oset - REQUIRED_OBJECT_KEYS)
                raise PredictionValidationError(f"{cid}.objects[{idx}]: key mismatch missing={missing}, extra={extra}")
            for k in REQUIRED_OBJECT_KEYS:
                if not _is_real_number(obj[k]):
                    raise PredictionValidationError(f"{cid}.objects[{idx}].{k} must be a finite number")
            cx, cy = float(obj["centroid_x"]), float(obj["centroid_y"])
            area = float(obj["area_px"])
            maj = float(obj["major_axis_px"])
            mn = float(obj["minor_axis_px"])
            if not (0.0 <= cx <= width - 1 and 0.0 <= cy <= height - 1):
                raise PredictionValidationError(f"{cid}.objects[{idx}] centroid ({cx}, {cy}) out of bounds")
            if area <= 0.0 or mn <= 0.0 or maj < mn:
                raise PredictionValidationError(
                    f"{cid}.objects[{idx}] invalid geometry: area={area}, major={maj}, minor={mn}"
                )
            parsed_objs.append({"cx": cx, "cy": cy, "area": area, "maj": maj, "min": mn})

        # Quantitative evaluation against GT
        gt_objs = gt_c["objects"]
        reasons: list[str] = []

        if len(parsed_objs) != int(gt_c["object_count"]):
            reasons.append(f"object_count mismatch: pred={len(parsed_objs)}, gt={gt_c['object_count']}")
            per_case[cid] = {
                "passed": False,
                "reasons": reasons,
                "pred_object_count": len(parsed_objs),
                "gt_object_count": int(gt_c["object_count"]),
            }
            continue

        # Optimal 1-to-1 centroid matching
        cost = [
            [math.hypot(p["cx"] - g["centroid_x"], p["cy"] - g["centroid_y"]) for g in gt_objs]
            for p in parsed_objs
        ]
        pairs = _optimal_assignment(cost)

        max_c_err = 0.0
        max_a_rel = 0.0
        max_maj_err = 0.0
        max_min_err = 0.0
        for p_idx, g_idx in pairs:
            p = parsed_objs[p_idx]
            g = gt_objs[g_idx]
            c_err = cost[p_idx][g_idx]
            a_rel = abs(p["area"] - g["area_px"]) / float(g["area_px"])
            maj_err = abs(p["maj"] - g["major_axis_px"])
            min_err = abs(p["min"] - g["minor_axis_px"])
            max_c_err = max(max_c_err, c_err)
            max_a_rel = max(max_a_rel, a_rel)
            max_maj_err = max(max_maj_err, maj_err)
            max_min_err = max(max_min_err, min_err)

        tot_area_rel = abs(float(pr_c["total_object_area_px"]) - float(gt_c["total_object_area_px"])) / float(
            gt_c["total_object_area_px"]
        )
        la_err = math.hypot(pred_la[0] - gt_c["largest_area_centroid"][0], pred_la[1] - gt_c["largest_area_centroid"][1])
        hp_err = math.hypot(pred_hp[0] - gt_c["highest_phase_centroid"][0], pred_hp[1] - gt_c["highest_phase_centroid"][1])
        me_err = math.hypot(pred_me[0] - gt_c["most_elongated_centroid"][0], pred_me[1] - gt_c["most_elongated_centroid"][1])
        orient_err = _circular_angle_diff_180(pred_orient, float(gt_c["most_elongated_orientation_deg"]))

        if max_c_err > tol_centroid:
            reasons.append(f"max_centroid_err={max_c_err:.4f}px > {tol_centroid}")
        if max_a_rel > tol_area_rel:
            reasons.append(f"max_area_rel_err={max_a_rel:.4f} > {tol_area_rel}")
        if max_maj_err > tol_axis:
            reasons.append(f"max_major_axis_err={max_maj_err:.4f}px > {tol_axis}")
        if max_min_err > tol_axis:
            reasons.append(f"max_minor_axis_err={max_min_err:.4f}px > {tol_axis}")
        if tot_area_rel > tol_total_area_rel:
            reasons.append(f"total_area_rel_err={tot_area_rel:.4f} > {tol_total_area_rel}")
        if la_err > tol_centroid:
            reasons.append(f"largest_area_centroid_err={la_err:.4f}px > {tol_centroid}")
        if hp_err > tol_centroid:
            reasons.append(f"highest_phase_centroid_err={hp_err:.4f}px > {tol_centroid}")
        if me_err > tol_centroid:
            reasons.append(f"most_elongated_centroid_err={me_err:.4f}px > {tol_centroid}")
        if orient_err > tol_orient:
            reasons.append(f"orientation_err={orient_err:.4f}deg > {tol_orient}")

        case_passed = len(reasons) == 0
        if case_passed:
            passed_cases += 1

        global_max_centroid = max(global_max_centroid, max_c_err, la_err, hp_err, me_err)
        global_max_area_rel = max(global_max_area_rel, max_a_rel)
        global_max_axis = max(global_max_axis, max_maj_err, max_min_err)
        global_max_total_area_rel = max(global_max_total_area_rel, tot_area_rel)
        global_max_orient = max(global_max_orient, orient_err)

        per_case[cid] = {
            "passed": case_passed,
            "reasons": reasons,
            "max_centroid_err_px": round(max_c_err, 4),
            "max_area_rel_err": round(max_a_rel, 5),
            "max_major_axis_err_px": round(max_maj_err, 4),
            "max_minor_axis_err_px": round(max_min_err, 4),
            "total_area_rel_err": round(tot_area_rel, 5),
            "largest_area_centroid_err_px": round(la_err, 4),
            "highest_phase_centroid_err_px": round(hp_err, 4),
            "most_elongated_centroid_err_px": round(me_err, 4),
            "orientation_err_deg": round(orient_err, 4),
        }

    total_cases = len(gt_keys)
    reward = 1 if passed_cases == total_cases else 0
    return {
        "task_id": gt_doc.get("task_id", "phys-hologram-refocus-001"),
        "reward": reward,
        "passed_cases": passed_cases,
        "total_cases": total_cases,
        "failure_reason": None if reward == 1 else f"Only {passed_cases}/{total_cases} cases passed",
        "tolerances": tols,
        "summary_metrics": {
            "global_max_centroid_err_px": round(global_max_centroid, 4),
            "global_max_area_rel_err": round(global_max_area_rel, 5),
            "global_max_axis_err_px": round(global_max_axis, 4),
            "global_max_total_area_rel_err": round(global_max_total_area_rel, 5),
            "global_max_orientation_err_deg": round(global_max_orient, 4),
        },
        "per_case": per_case,
    }


def write_outputs(reward_path: Path, report_path: Path, reward: int, report: dict[str, Any]) -> None:
    reward_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.parent.mkdir(parents=True, exist_ok=True)
    reward_path.write_text(f"{reward}\n", encoding="utf-8")
    report_path.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser(description="Strict offline verifier for phys-hologram-refocus-001")
    parser.add_argument("--gt", type=Path, required=True, help="Path to tests/gt.json")
    parser.add_argument("--pred", type=Path, required=True, help="Path to submitted answer.json")
    parser.add_argument("--reward", type=Path, required=True, help="Output reward.txt path")
    parser.add_argument("--report", type=Path, required=True, help="Output report.json path")
    args = parser.parse_args()

    # Load ground truth (missing/corrupt GT is a verifier error -> exit 2)
    try:
        gt_doc = json.loads(args.gt.read_text(encoding="utf-8"))
    except Exception as exc:
        print(f"Verifier internal error loading GT {args.gt}: {exc}", file=sys.stderr)
        return 2

    try:
        pred_doc = load_strict_prediction(args.pred)
        report = evaluate_prediction(gt_doc, pred_doc)
        write_outputs(args.reward, args.report, int(report["reward"]), report)
        return 0
    except PredictionValidationError as exc:
        report = {
            "task_id": gt_doc.get("task_id", "phys-hologram-refocus-001"),
            "reward": 0,
            "passed_cases": 0,
            "total_cases": len(gt_doc.get("cases", {})),
            "failure_reason": str(exc),
            "tolerances": gt_doc.get("tolerances", {}),
            "summary_metrics": {},
            "per_case": {},
        }
        write_outputs(args.reward, args.report, 0, report)
        return 0
    except Exception as exc:
        print(f"Verifier unexpected internal error: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
