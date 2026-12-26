#!/usr/bin/env python3
"""Offline deterministic binary {0, 1} verifier for forensics-sci-duplication-001."""
from __future__ import annotations

import argparse
import json
import math
from pathlib import Path

import numpy as np
from PIL import Image

VALID_TRANSFORMS = {"rot90_cw", "rot180", "rot90_ccw", "hflip"}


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


def transform_point_512(x: float, y: float, t_name: str) -> tuple[float, float]:
    if t_name == "rot90_cw":
        return 511.0 - y, x
    if t_name == "rot180":
        return 511.0 - x, 511.0 - y
    if t_name == "rot90_ccw":
        return y, 511.0 - x
    if t_name == "hflip":
        return 511.0 - x, y
    raise ValueError(t_name)


def valid_pt(val: object) -> tuple[float, float] | None:
    if not isinstance(val, list) or len(val) != 2:
        return None
    x, y = val
    if isinstance(x, bool) or isinstance(y, bool):
        return None
    if not isinstance(x, (int, float)) or not isinstance(y, (int, float)):
        return None
    fx, fy = float(x), float(y)
    if not (math.isfinite(fx) and math.isfinite(fy) and 0.0 <= fx < 512.0 and 0.0 <= fy < 512.0):
        return None
    return fx, fy


def point_hits_dilated_mask(mask_bool: np.ndarray, fx: float, fy: float, rad: int) -> bool:
    px, py = int(round(fx)), int(round(fy))
    H, W = mask_bool.shape
    y0, y1 = max(0, py - rad), min(H, py + rad + 1)
    x0, x1 = max(0, px - rad), min(W, px + rad + 1)
    yy, xx = np.ogrid[y0:y1, x0:x1]
    disk = ((xx - px) ** 2 + (yy - py) ** 2) <= rad * rad
    return bool(np.any(mask_bool[y0:y1, x0:x1] & disk))


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--gt", required=True)
    ap.add_argument("--pred", required=True)
    ap.add_argument("--reward", required=True)
    ap.add_argument("--report", required=True)
    args = ap.parse_args()

    gt_path = Path(args.gt)
    gt = json.loads(gt_path.read_text(encoding="utf-8"))
    masks_dir = gt_path.parent / "masks"
    dil_px = int(gt["mask_dilate_px"])
    corr_tol = float(gt["correspondence_tolerance_px"])
    gt_cases: dict[str, dict] = gt["cases"]
    expected_cases = set(gt_cases.keys())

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

    p_cases = pred.get("cases")
    if not isinstance(p_cases, dict) or set(p_cases.keys()) != expected_cases:
        write_verdict(
            reward_p,
            report_p,
            0,
            {"error": f"'cases' must contain exact keys {sorted(expected_cases)}"},
        )
        return

    req_fields = {"is_duplicated", "transform_A_to_B", "point_A", "point_B"}
    cls_ok_cnt = 0
    tfm_ok_cnt = 0
    loc_ok_cnt = 0
    case_ok_cnt = 0
    details: dict[str, dict] = {}

    for cid in sorted(expected_cases):
        g = gt_cases[cid]
        p = p_cases[cid]
        if not isinstance(p, dict) or set(p.keys()) != req_fields:
            details[cid] = {"ok": False, "error": f"case object must have exact keys {sorted(req_fields)}"}
            continue

        p_dup = p["is_duplicated"]
        if not isinstance(p_dup, bool):
            details[cid] = {"ok": False, "error": "'is_duplicated' must be a boolean"}
            continue

        if not g["is_duplicated"]:
            c_ok = (p_dup is False)
            t_ok = (p["transform_A_to_B"] is None)
            l_ok = (p["point_A"] is None and p["point_B"] is None)
            corr_err = None
        else:
            c_ok = (p_dup is True)
            t_ok = isinstance(p["transform_A_to_B"], str) and p["transform_A_to_B"] in VALID_TRANSFORMS and (
                p["transform_A_to_B"] == g["transform_A_to_B"]
            )
            pta = valid_pt(p["point_A"])
            ptb = valid_pt(p["point_B"])
            l_ok = False
            corr_err = None
            if pta is not None and ptb is not None:
                ma = np.array(Image.open(masks_dir / g["mask_A"]).convert("L")) > 127
                mb = np.array(Image.open(masks_dir / g["mask_B"]).convert("L")) > 127
                hit_a = point_hits_dilated_mask(ma, pta[0], pta[1], dil_px)
                hit_b = point_hits_dilated_mask(mb, ptb[0], ptb[1], dil_px)
                tx, ty = transform_point_512(pta[0], pta[1], g["transform_A_to_B"])
                dx, dy = g["shift_xy_after_transform"]
                corr_err = math.hypot(ptb[0] - (tx + float(dx)), ptb[1] - (ty + float(dy)))
                l_ok = hit_a and hit_b and (corr_err <= corr_tol)

        if c_ok:
            cls_ok_cnt += 1
        if t_ok:
            tfm_ok_cnt += 1
        if l_ok:
            loc_ok_cnt += 1
        all_ok = c_ok and t_ok and l_ok
        if all_ok:
            case_ok_cnt += 1

        details[cid] = {
            "class_ok": c_ok,
            "transform_ok": t_ok,
            "localization_ok": l_ok,
            "correspondence_error_px": round(corr_err, 3) if corr_err is not None else None,
            "ok": all_ok,
        }

    reward = 1 if case_ok_cnt == len(expected_cases) else 0
    write_verdict(
        reward_p,
        report_p,
        reward,
        {
            "cases_passed": case_ok_cnt,
            "cases_total": len(expected_cases),
            "classification_correct": cls_ok_cnt,
            "transform_correct": tfm_ok_cnt,
            "localization_correct": loc_ok_cnt,
            "details": details,
        },
    )


if __name__ == "__main__":
    main()
