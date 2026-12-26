#!/usr/bin/env python3
"""Offline deterministic binary {0, 1} verifier for phys-bos-plume-001."""
from __future__ import annotations

import argparse
import json
import math
from pathlib import Path

VALID_DIRS = {"left", "right", "up", "down"}
VALID_RE = {5890, 11300}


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
    report_path.write_text(json.dumps({"reward": int(reward), **payload}, indent=2) + "\n", encoding="utf-8")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--gt", required=True)
    ap.add_argument("--pred", required=True)
    ap.add_argument("--reward", required=True)
    ap.add_argument("--report", required=True)
    args = ap.parse_args()

    gt = json.loads(Path(args.gt).read_text(encoding="utf-8"))
    tol_px = float(gt["axis_tolerance_px"])
    gt_bursts: dict[str, dict] = gt["bursts"]
    expected_keys = set(gt_bursts.keys())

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

    if not isinstance(pred, dict):
        write_verdict(reward_p, report_p, 0, {"error": "top-level JSON value must be an object"})
        return

    p_bursts = pred.get("bursts")
    if not isinstance(p_bursts, dict) or set(p_bursts.keys()) != expected_keys:
        write_verdict(
            reward_p,
            report_p,
            0,
            {"error": f"'bursts' must be an object with exact keys {sorted(expected_keys)}"},
        )
        return

    details: dict[str, dict] = {}
    dir_ok_count = 0
    re_ok_count = 0
    axis_ok_count = 0
    all_ok_count = 0

    for bid in sorted(expected_keys):
        g = gt_bursts[bid]
        p = p_bursts[bid]
        if not isinstance(p, dict) or set(p.keys()) != {"flow_direction", "reynolds_number", "plume_axis_px"}:
            details[bid] = {
                "ok": False,
                "error": "each burst entry must contain exact keys {'flow_direction', 'reynolds_number', 'plume_axis_px'}",
            }
            continue

        p_dir = p["flow_direction"]
        p_re = p["reynolds_number"]
        p_ax = p["plume_axis_px"]

        if g["flow_direction"] is None:
            d_ok = (p_dir is None)
            r_ok = (p_re is None)
            a_ok = (p_ax is None)
            ax_err = None
        else:
            d_ok = isinstance(p_dir, str) and p_dir in VALID_DIRS and (p_dir == g["flow_direction"])
            r_ok = (not isinstance(p_re, bool)) and isinstance(p_re, int) and p_re in VALID_RE and (p_re == g["reynolds_number"])
            if isinstance(p_ax, bool) or not isinstance(p_ax, (int, float)) or not math.isfinite(float(p_ax)):
                a_ok = False
                ax_err = None
            else:
                ax_err = abs(float(p_ax) - float(g["plume_axis_px"]))
                a_ok = (0.0 <= float(p_ax) < 208.0) and (ax_err <= tol_px)

        if d_ok:
            dir_ok_count += 1
        if r_ok:
            re_ok_count += 1
        if a_ok:
            axis_ok_count += 1
        b_ok = d_ok and r_ok and a_ok
        if b_ok:
            all_ok_count += 1

        details[bid] = {
            "expected": g,
            "got": p,
            "direction_ok": d_ok,
            "reynolds_ok": r_ok,
            "axis_ok": a_ok,
            "axis_abs_error_px": round(ax_err, 4) if ax_err is not None else None,
            "ok": b_ok,
        }

    reward = 1 if all_ok_count == len(expected_keys) else 0
    write_verdict(
        reward_p,
        report_p,
        reward,
        {
            "axis_tolerance_px": tol_px,
            "bursts_passed": all_ok_count,
            "bursts_total": len(expected_keys),
            "direction_correct": dir_ok_count,
            "reynolds_correct": re_ok_count,
            "axis_correct": axis_ok_count,
            "details": details,
        },
    )


if __name__ == "__main__":
    main()
