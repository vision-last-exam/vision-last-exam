#!/usr/bin/env python3
"""Offline deterministic binary {0, 1} verifier for art-lightfield-disparity-001."""
from __future__ import annotations

import argparse
import json
import math
from pathlib import Path


class DuplicateKeyError(ValueError):
    pass


def load_json_reject_duplicates(text: str) -> object:
    def hook(pairs: list[tuple[str, object]]) -> dict[str, object]:
        out: dict[str, object] = {}
        seen_trimmed: set[str] = set()
        for k, v in pairs:
            if not isinstance(k, str):
                raise DuplicateKeyError("non-string JSON key")
            tk = k.strip()
            if k in out or tk in seen_trimmed:
                raise DuplicateKeyError(f"duplicate or whitespace-colliding JSON key: {k!r}")
            out[k] = v
            seen_trimmed.add(tk)
        return out

    return json.loads(text, object_pairs_hook=hook)


def write_verdict(reward_path: Path, report_path: Path, reward: int, payload: dict) -> None:
    reward_path.write_text(f"{int(reward)}\n", encoding="utf-8")
    report = {"reward": int(reward), **payload}
    report_path.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--gt", required=True)
    ap.add_argument("--pred", required=True)
    ap.add_argument("--reward", required=True)
    ap.add_argument("--report", required=True)
    args = ap.parse_args()

    gt_data = json.loads(Path(args.gt).read_text(encoding="utf-8"))
    tol = float(gt_data["disparity_tolerance_px"])
    gt_scenes: dict = gt_data["scenes"]
    expected_views = {f"view_{i:02d}" for i in range(1, 26)}

    reward_p = Path(args.reward)
    report_p = Path(args.report)
    pred_p = Path(args.pred)

    if not pred_p.is_file():
        write_verdict(reward_p, report_p, 0, {"error": "missing /workspace/answer.json"})
        return

    try:
        pred = load_json_reject_duplicates(pred_p.read_text(encoding="utf-8"))
    except Exception as exc:
        write_verdict(reward_p, report_p, 0, {"error": f"invalid JSON: {exc}"})
        return

    if not isinstance(pred, dict) or not isinstance(pred.get("scenes"), dict):
        write_verdict(reward_p, report_p, 0, {"error": "top-level object must contain 'scenes' dict"})
        return

    pred_scenes: dict = pred["scenes"]
    if set(pred_scenes.keys()) != set(gt_scenes.keys()):
        write_verdict(
            reward_p,
            report_p,
            0,
            {"error": f"'scenes' keys must be exactly {sorted(gt_scenes.keys())}, got {sorted(pred_scenes.keys())}"},
        )
        return

    all_ok = True
    total_grid_correct = 0
    total_disp_correct = 0
    scene_reports: dict[str, dict] = {}

    for sname, sgt in gt_scenes.items():
        spred = pred_scenes.get(sname)
        if not isinstance(spred, dict):
            all_ok = False
            scene_reports[sname] = {"ok": False, "error": "scene entry must be an object"}
            continue

        # 1. Validate 5x5 camera_grid bijection & exact match
        gt_grid: list[list[str]] = sgt["camera_grid"]
        p_grid = spred.get("camera_grid")
        grid_valid_shape = (
            isinstance(p_grid, list)
            and len(p_grid) == 5
            and all(isinstance(row, list) and len(row) == 5 and all(isinstance(v, str) for v in row) for row in p_grid)
        )
        grid_cells_ok = 0
        grid_bijection = False
        grid_exact = False
        grid_err = None

        if not grid_valid_shape:
            grid_err = "camera_grid must be a 5x5 list of view ID strings"
            all_ok = False
        else:
            flat = [v.strip() for row in p_grid for v in row]
            raw_flat = [v for row in p_grid for v in row]
            if any(v != v.strip() for v in raw_flat) or set(flat) != expected_views or len(flat) != 25:
                grid_err = "camera_grid must form an exact bijection of view_01 .. view_25 without leading/trailing whitespace"
                all_ok = False
            else:
                grid_bijection = True
                for r in range(5):
                    for c in range(5):
                        if p_grid[r][c] == gt_grid[r][c]:
                            grid_cells_ok += 1
                total_grid_correct += grid_cells_ok
                grid_exact = (grid_cells_ok == 25)
                if not grid_exact:
                    all_ok = False

        # 2. Validate 8 query disparities within inclusive +-0.10 px/step
        gt_disp: dict[str, float] = sgt["disparities"]
        p_disp = spred.get("disparities")
        disp_details: dict[str, dict] = {}
        disp_ok_count = 0
        disp_err = None

        if not isinstance(p_disp, dict) or set(p_disp.keys()) != set(gt_disp.keys()):
            disp_err = f"disparities must contain exact keys {sorted(gt_disp.keys())}"
            all_ok = False
        else:
            for pid, exp_val in gt_disp.items():
                raw_v = p_disp[pid]
                if isinstance(raw_v, bool) or not isinstance(raw_v, (int, float)) or not math.isfinite(float(raw_v)):
                    all_ok = False
                    disp_details[pid] = {"expected": exp_val, "got": str(raw_v), "ok": False, "error": "non-finite or non-numeric"}
                    continue
                got_v = float(raw_v)
                abs_err = abs(got_v - float(exp_val))
                pt_ok = (abs_err <= tol)
                if pt_ok:
                    disp_ok_count += 1
                else:
                    all_ok = False
                disp_details[pid] = {
                    "expected": exp_val,
                    "got": round(got_v, 6),
                    "abs_error": round(abs_err, 6),
                    "ok": pt_ok,
                }
            total_disp_correct += disp_ok_count

        scene_reports[sname] = {
            "grid_bijection": grid_bijection,
            "grid_cells_correct": grid_cells_ok,
            "grid_exact": grid_exact,
            "grid_error": grid_err,
            "disparities_correct": disp_ok_count,
            "disparities_total": len(gt_disp),
            "disparities_error": disp_err,
            "disparity_details": disp_details,
        }

    reward = 1 if all_ok else 0
    write_verdict(
        reward_p,
        report_p,
        reward,
        {
            "disparity_tolerance_px": tol,
            "grid_cells_correct": total_grid_correct,
            "grid_cells_total": 50,
            "disparities_correct": total_disp_correct,
            "disparities_total": 16,
            "scenes": scene_reports,
        },
    )


if __name__ == "__main__":
    main()
