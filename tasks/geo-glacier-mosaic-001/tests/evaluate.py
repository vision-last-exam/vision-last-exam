#!/usr/bin/env python3
"""Offline deterministic binary verifier for geo-glacier-mosaic-001."""

from __future__ import annotations

import argparse
import json
import os
import sys
from typing import Any

MAX_ANSWER_BYTES = 5 * 1024 * 1024  # 5 MiB guard against oversized submissions
GRID_N = 5
VALID_ROTS = frozenset({0, 90, 180, 270})
ANCHOR_TILE = "tile_01.png"


class StrictJSONError(ValueError):
    """Raised when JSON violates strict anti-cheat rules."""


def _reject_constant(token: str) -> None:
    raise StrictJSONError(f"Non-standard JSON constant not allowed: {token!r}")


def _reject_bad_int(token: str) -> int:
    # Reject huge integer literals (> 10^30) to guard against DoS/overflow
    if len(token.lstrip("+-")) > 30:
        raise StrictJSONError("Integer literal exceeds allowed magnitude")
    return int(token)


def _strict_object_pairs_hook(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    obj: dict[str, Any] = {}
    stripped_seen: dict[str, str] = {}
    for k, v in pairs:
        if k in obj:
            raise StrictJSONError(f"Duplicate JSON key: {k!r}")
        ks = k.strip()
        if ks != k:
            raise StrictJSONError(f"Key has leading/trailing whitespace: {k!r}")
        if ks in stripped_seen:
            raise StrictJSONError(f"Whitespace-colliding JSON key: {k!r}")
        stripped_seen[ks] = k
        obj[k] = v
    return obj


def _load_strict_json(path: str) -> Any:
    if not os.path.exists(path):
        raise StrictJSONError(f"Prediction file not found: {path}")
    if not os.path.isfile(path):
        raise StrictJSONError(f"Prediction path is not a regular file: {path}")
    size = os.path.getsize(path)
    if size == 0:
        raise StrictJSONError("Prediction file is empty")
    if size > MAX_ANSWER_BYTES:
        raise StrictJSONError(f"Prediction file exceeds {MAX_ANSWER_BYTES} bytes ({size})")
    try:
        with open(path, "rb") as f:
            raw_bytes = f.read()
        raw_text = raw_bytes.decode("utf-8")
    except UnicodeDecodeError as exc:
        raise StrictJSONError(f"Prediction file is not valid UTF-8: {exc}") from exc
    if "\x00" in raw_text:
        raise StrictJSONError("Prediction file contains NUL byte")
    try:
        return json.loads(
            raw_text,
            object_pairs_hook=_strict_object_pairs_hook,
            parse_constant=_reject_constant,
            parse_int=_reject_bad_int,
        )
    except StrictJSONError:
        raise
    except Exception as exc:
        raise StrictJSONError(f"Invalid JSON: {exc}") from exc


def _is_strict_int(val: Any) -> bool:
    return type(val) is int


def evaluate(gt_path: str, pred_path: str) -> tuple[int, dict[str, Any]]:
    with open(gt_path, "r", encoding="utf-8") as f:
        gt_doc = json.load(f)
    gt_placements: dict[str, dict[str, int]] = gt_doc["placements"]
    expected_tiles = set(gt_placements.keys())

    report: dict[str, Any] = {
        "valid_format": False,
        "error": None,
        "exact_tiles": 0,
        "position_only_tiles": 0,
        "total_tiles": len(expected_tiles),
        "reward": 0,
    }

    try:
        pred_doc = _load_strict_json(pred_path)
    except StrictJSONError as exc:
        report["error"] = str(exc)
        return 0, report

    if type(pred_doc) is not dict:
        report["error"] = "Top-level JSON value must be an object"
        return 0, report

    if set(pred_doc.keys()) != {"placements"}:
        extra = sorted(set(pred_doc.keys()) - {"placements"})
        missing = sorted({"placements"} - set(pred_doc.keys()))
        report["error"] = f"Top-level keys must be exactly ['placements'] (missing={missing}, extra={extra})"
        return 0, report

    placements = pred_doc["placements"]
    if type(placements) is not dict:
        report["error"] = "'placements' must be a JSON object"
        return 0, report

    pred_keys = set(placements.keys())
    if pred_keys != expected_tiles:
        missing = sorted(expected_tiles - pred_keys)
        extra = sorted(pred_keys - expected_tiles)
        report["error"] = f"Tile key mismatch (missing={missing[:5]}, extra={extra[:5]})"
        return 0, report

    seen_cells: set[tuple[int, int]] = set()
    parsed: dict[str, tuple[int, int, int]] = {}
    required_fields = {"row", "col", "rotate_ccw_deg"}

    for tile in sorted(expected_tiles):
        entry = placements[tile]
        if type(entry) is not dict:
            report["error"] = f"Placement for {tile} must be an object"
            return 0, report
        if set(entry.keys()) != required_fields:
            report["error"] = f"Placement for {tile} must have exact keys {sorted(required_fields)}"
            return 0, report
        row = entry["row"]
        col = entry["col"]
        rot = entry["rotate_ccw_deg"]
        if not (_is_strict_int(row) and _is_strict_int(col) and _is_strict_int(rot)):
            report["error"] = f"Placement values for {tile} must all be JSON integers (not bool/float/str)"
            return 0, report
        if not (0 <= row < GRID_N and 0 <= col < GRID_N):
            report["error"] = f"Grid coordinates out of bounds for {tile}: ({row}, {col})"
            return 0, report
        if rot not in VALID_ROTS:
            report["error"] = f"Invalid rotate_ccw_deg for {tile}: {rot} (must be in {{0, 90, 180, 270}})"
            return 0, report
        cell = (row, col)
        if cell in seen_cells:
            report["error"] = f"Duplicate grid position {cell} assigned to multiple tiles"
            return 0, report
        seen_cells.add(cell)
        parsed[tile] = (row, col, rot)

    if parsed[ANCHOR_TILE] != (0, 0, 0):
        report["error"] = f"Anchor {ANCHOR_TILE} must be at (0, 0, 0), got {parsed[ANCHOR_TILE]}"
        return 0, report

    report["valid_format"] = True

    exact = 0
    pos_only = 0
    per_tile: dict[str, dict[str, Any]] = {}
    for tile in sorted(expected_tiles):
        g = gt_placements[tile]
        pr, pc, prot = parsed[tile]
        pos_match = (pr == g["row"] and pc == g["col"])
        full_match = pos_match and (prot == g["rotate_ccw_deg"])
        if pos_match:
            pos_only += 1
        if full_match:
            exact += 1
        per_tile[tile] = {
            "pred": {"row": pr, "col": pc, "rotate_ccw_deg": prot},
            "gt": g,
            "pos_match": pos_match,
            "exact_match": full_match,
        }

    reward = 1 if exact == len(expected_tiles) else 0
    report["exact_tiles"] = exact
    report["position_only_tiles"] = pos_only
    report["reward"] = reward
    report["per_tile"] = per_tile
    return reward, report


def main() -> int:
    parser = argparse.ArgumentParser(description="Evaluate geo-glacier-mosaic-001 predictions.")
    parser.add_argument("--gt", required=True, help="Path to ground-truth gt.json")
    parser.add_argument("--pred", required=True, help="Path to predicted answer.json")
    parser.add_argument("--reward", required=True, help="Output path for reward.txt")
    parser.add_argument("--report", required=True, help="Output path for report.json")
    args = parser.parse_args()

    reward, report = evaluate(args.gt, args.pred)

    os.makedirs(os.path.dirname(os.path.abspath(args.reward)), exist_ok=True)
    with open(args.reward, "w", encoding="utf-8") as f:
        f.write(f"{reward}\n")

    os.makedirs(os.path.dirname(os.path.abspath(args.report)), exist_ok=True)
    with open(args.report, "w", encoding="utf-8") as f:
        json.dump(report, f, indent=2, sort_keys=True)
        f.write("\n")

    print(
        f"valid_format={report['valid_format']} exact_tiles={report['exact_tiles']}/{report['total_tiles']} "
        f"position_only={report['position_only_tiles']}/{report['total_tiles']} reward={reward} error={report['error']}"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
