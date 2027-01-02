#!/usr/bin/env python3
"""Offline deterministic binary {0, 1} verifier for med-thorax-plane-bundle-001.

Strict §4.3 validation:
- Rejects missing/empty/malformed JSON, duplicate keys, whitespace-colliding keys,
  non-standard numeric constants (NaN/Infinity/-Infinity), non-object roots,
  unexpected extra keys, wrong types, non-bijective partitions, invalid pair keys,
  or out-of-range dihedral angles.
- Always exits 0 and writes integer 0 or 1 to <log_dir>/reward.txt plus structured
  per-bundle and per-angle diagnostics to <log_dir>/report.json.
"""

from __future__ import annotations

import json
import math
import os
import sys
from itertools import combinations
from pathlib import Path
from typing import Any

REQUIRED_SLICES = {f"slice_{k:02d}.png" for k in range(1, 17)}


def _reject_duplicate_and_ws_keys(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    obj: dict[str, Any] = {}
    seen_stripped: set[str] = set()
    for k, v in pairs:
        if not isinstance(k, str):
            raise ValueError("non-string key")
        ks = k.strip()
        if k in obj or ks in seen_stripped or k != ks:
            raise ValueError(f"duplicate, padded, or whitespace-colliding key: {k!r}")
        seen_stripped.add(ks)
        obj[k] = v
    return obj


def _reject_constant(token: str) -> Any:
    raise ValueError(f"disallowed JSON constant: {token}")


def _is_finite_real(val: Any) -> bool:
    if isinstance(val, bool) or not isinstance(val, (int, float)):
        return False
    try:
        return math.isfinite(float(val))
    except OverflowError:
        return False


def load_strict_json(path: Path) -> Any:
    if not path.is_file():
        raise ValueError(f"missing file: {path}")
    raw = path.read_text(encoding="utf-8")
    if not raw.strip():
        raise ValueError("empty file")
    return json.loads(
        raw,
        object_pairs_hook=_reject_duplicate_and_ws_keys,
        parse_constant=_reject_constant,
    )


def evaluate(pred_path: Path, gt_path: Path) -> tuple[int, dict[str, Any]]:
    gt = load_strict_json(gt_path)
    tol = float(gt["tolerance_deg"])
    gt_bundles = gt["bundles"]

    gt_group_map: dict[frozenset[str], dict[str, float]] = {}
    for b in gt_bundles:
        s_set = frozenset(b["slices"])
        gt_group_map[s_set] = {k: float(v) for k, v in b["dihedral_deg"].items()}

    report: dict[str, Any] = {
        "reward": 0,
        "tolerance_deg": tol,
        "bundles_exact": 0,
        "bundles_total": len(gt_group_map),
        "pairs_within_tol": 0,
        "pairs_total": len(gt_group_map) * 6,
        "max_angle_err_deg": None,
        "mean_angle_err_deg": None,
        "error": None,
    }

    try:
        pred = load_strict_json(pred_path)
    except Exception as exc:
        report["error"] = f"invalid_submission: {exc}"
        return 0, report

    if not isinstance(pred, dict):
        report["error"] = "root must be a JSON object"
        return 0, report
    if set(pred.keys()) != {"bundles"}:
        report["error"] = f"root keys must be exactly ['bundles'], got {sorted(pred.keys())}"
        return 0, report

    bundles = pred["bundles"]
    if not isinstance(bundles, list) or len(bundles) != len(gt_group_map):
        report["error"] = f"'bundles' must be a list of length {len(gt_group_map)}"
        return 0, report

    seen_slices: set[str] = set()
    pred_map: dict[frozenset[str], dict[str, float]] = {}
    for idx, b in enumerate(bundles):
        if not isinstance(b, dict):
            report["error"] = f"bundle[{idx}] must be an object"
            return 0, report
        if set(b.keys()) != {"slices", "dihedral_deg"}:
            report["error"] = f"bundle[{idx}] keys must be ['dihedral_deg', 'slices']"
            return 0, report

        s_list = b["slices"]
        if not isinstance(s_list, list) or len(s_list) != 4:
            report["error"] = f"bundle[{idx}].slices must be a list of 4 filenames"
            return 0, report
        if any(not isinstance(s, str) or s != s.strip() or s not in REQUIRED_SLICES for s in s_list):
            report["error"] = f"bundle[{idx}].slices contains invalid slice identifier"
            return 0, report
        if len(set(s_list)) != 4:
            report["error"] = f"bundle[{idx}].slices contains duplicates"
            return 0, report
        if seen_slices & set(s_list):
            report["error"] = f"bundle[{idx}].slices overlaps another bundle"
            return 0, report
        seen_slices.update(s_list)

        d_obj = b["dihedral_deg"]
        if not isinstance(d_obj, dict):
            report["error"] = f"bundle[{idx}].dihedral_deg must be an object"
            return 0, report
        sorted_s = sorted(s_list)
        expected_pairs = {f"{a}__{c}" for a, c in combinations(sorted_s, 2)}
        if set(d_obj.keys()) != expected_pairs:
            report["error"] = f"bundle[{idx}].dihedral_deg keys must match sorted pairs exactly"
            return 0, report

        parsed_d: dict[str, float] = {}
        for pk, pv in d_obj.items():
            if not _is_finite_real(pv):
                report["error"] = f"bundle[{idx}].dihedral_deg[{pk!r}] must be a finite number"
                return 0, report
            ang = float(pv)
            if ang < 0.0 or ang > 180.0:
                report["error"] = f"bundle[{idx}].dihedral_deg[{pk!r}]={ang} out of [0, 180]"
                return 0, report
            parsed_d[pk] = ang

        pred_map[frozenset(s_list)] = parsed_d

    if seen_slices != REQUIRED_SLICES:
        report["error"] = "bundles do not form an exact partition of slice_01.png..slice_16.png"
        return 0, report

    # Score exact partition + per-pair dihedral tolerances (strict inclusive <=)
    bundles_exact = 0
    pairs_ok = 0
    errs: list[float] = []
    # Also track partial pairwise co-bundle accuracy for diagnostics
    gt_co_pairs: set[frozenset[str]] = set()
    for s_set in gt_group_map:
        for a, c in combinations(s_set, 2):
            gt_co_pairs.add(frozenset((a, c)))
    pred_co_pairs: set[frozenset[str]] = set()
    for s_set in pred_map:
        for a, c in combinations(s_set, 2):
            pred_co_pairs.add(frozenset((a, c)))
    report["co_bundle_pairs_correct"] = len(gt_co_pairs & pred_co_pairs)

    for s_set, gt_d in gt_group_map.items():
        if s_set in pred_map:
            bundles_exact += 1
            pd = pred_map[s_set]
            for pk, gv in gt_d.items():
                e = abs(pd[pk] - gv)
                errs.append(e)
                if e <= tol + 1e-12:
                    pairs_ok += 1

    report["bundles_exact"] = bundles_exact
    report["pairs_within_tol"] = pairs_ok
    if errs:
        report["max_angle_err_deg"] = round(max(errs), 4)
        report["mean_angle_err_deg"] = round(sum(errs) / len(errs), 4)

    reward = 1 if (bundles_exact == len(gt_group_map) and pairs_ok == len(gt_group_map) * 6) else 0
    report["reward"] = reward
    return reward, report


def main() -> int:
    ws_dir = Path(os.environ.get("VLE_WORKSPACE_DIR", "/workspace"))
    log_dir = Path(os.environ.get("VLE_LOG_DIR", "/logs/verifier"))
    tests_dir = Path(__file__).resolve().parent
    pred_path = ws_dir / "answer.json"
    gt_path = tests_dir / "gt.json"

    log_dir.mkdir(parents=True, exist_ok=True)
    try:
        reward, report = evaluate(pred_path, gt_path)
    except Exception as exc:
        reward = 0
        report = {"reward": 0, "error": f"verifier_exception: {exc}"}

    (log_dir / "reward.txt").write_text(f"{reward}\n", encoding="utf-8")
    (log_dir / "report.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
