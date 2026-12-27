import argparse
import json
import math
import os
import sys
from decimal import Decimal, localcontext
from pathlib import Path


def _no_dup_pairs_hook(pairs):
    out = {}
    for k, v in pairs:
        if k in out:
            raise ValueError(f"Duplicate JSON key: {k!r}")
        out[k] = v
    return out


def _is_strict_int(v):
    return isinstance(v, int) and not isinstance(v, bool)


def _is_finite_number(v):
    if isinstance(v, bool) or not isinstance(v, (int, float, Decimal)):
        return False
    if isinstance(v, Decimal) and not v.is_finite():
        return False
    try:
        return math.isfinite(float(v))
    except (OverflowError, ValueError):
        return False


def _to_decimal(v) -> Decimal:
    return v if isinstance(v, Decimal) else Decimal(v)


def _dist_sq_to_box_decimal(x: Decimal, y: Decimal, box: list) -> tuple[Decimal, float]:
    bx, by, bw, bh = (_to_decimal(c) for c in box)
    prec = max(64, 2 * (max(len(x.as_tuple().digits), len(y.as_tuple().digits)) + 16))
    with localcontext() as ctx:
        ctx.prec = prec
        dx = max(bx - x, Decimal(0), x - (bx + bw))
        dy = max(by - y, Decimal(0), y - (by + bh))
        dist_sq = dx * dx + dy * dy
    return dist_sq, math.hypot(float(dx), float(dy))


def write_outputs(reward_path: Path, report_path: Path, reward: int, report: dict):
    reward_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.parent.mkdir(parents=True, exist_ok=True)
    reward_path.write_text(f"{reward}\n", encoding="utf-8")
    report_path.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")


def main():
    workspace_dir = Path(os.environ.get("VLE_WORKSPACE_DIR", "/workspace"))
    log_dir = Path(os.environ.get("VLE_LOG_DIR", "/logs/verifier"))

    ap = argparse.ArgumentParser()
    ap.add_argument("--pred", "--answer", dest="pred_opt", type=Path, default=None)
    ap.add_argument("--gt", dest="gt_opt", type=Path, default=None)
    ap.add_argument("--reward", dest="reward_opt", type=Path, default=None)
    ap.add_argument("--report", dest="report_opt", type=Path, default=None)
    ap.add_argument("pos", nargs="*")
    args = ap.parse_args()

    pred_path = args.pred_opt or (Path(args.pos[0]) if len(args.pos) >= 1 else (workspace_dir / "answer.json"))
    gt_path = args.gt_opt or (Path(args.pos[1]) if len(args.pos) >= 2 else (Path(__file__).resolve().parent / "gt.json"))
    reward_path = args.reward_opt or (log_dir / "reward.txt")
    report_path = args.report_opt or (log_dir / "report.json")

    gt = json.loads(gt_path.read_text(encoding="utf-8"), parse_float=Decimal)
    width, height = gt["image_size"]
    width_d, height_d = _to_decimal(width), _to_decimal(height)
    pt_margin_d = _to_decimal(gt["smallest_point_margin_px"])
    abs_tol_d = _to_decimal(gt["wingspan_ratio_abs_tol"])
    rel_tol_d = _to_decimal(gt["wingspan_ratio_rel_tol"])
    gt_tiles = gt["tiles"]
    expected_keys = sorted(gt_tiles.keys())
    total_checks = len(expected_keys) * 5

    if not pred_path.is_file():
        write_outputs(reward_path, report_path, 0, {
            "reward": 0,
            "error": f"Prediction file not found: {pred_path}",
            "summary": {"checks_passed": 0, "checks_total": total_checks, "tiles_exact": 0, "tiles_total": len(expected_keys)},
        })
        return

    try:
        pred = json.loads(
            pred_path.read_text(encoding="utf-8"),
            object_pairs_hook=_no_dup_pairs_hook,
            parse_float=Decimal,
        )
    except Exception as e:
        write_outputs(reward_path, report_path, 0, {
            "reward": 0,
            "error": f"Invalid JSON: {e}",
            "summary": {"checks_passed": 0, "checks_total": total_checks, "tiles_exact": 0, "tiles_total": len(expected_keys)},
        })
        return

    if not isinstance(pred, dict) or set(pred.keys()) != {"tiles"}:
        write_outputs(reward_path, report_path, 0, {
            "reward": 0,
            "error": "Top-level JSON must be an object with exact key 'tiles'.",
            "summary": {"checks_passed": 0, "checks_total": total_checks, "tiles_exact": 0, "tiles_total": len(expected_keys)},
        })
        return

    pred_tiles = pred["tiles"]
    if not isinstance(pred_tiles, dict):
        write_outputs(reward_path, report_path, 0, {
            "reward": 0,
            "error": "'tiles' must be a JSON object.",
            "summary": {"checks_passed": 0, "checks_total": total_checks, "tiles_exact": 0, "tiles_total": len(expected_keys)},
        })
        return

    stripped = [k.strip() if isinstance(k, str) else "" for k in pred_tiles.keys()]
    if len(set(stripped)) != len(pred_tiles) or sorted(pred_tiles.keys()) != expected_keys:
        write_outputs(reward_path, report_path, 0, {
            "reward": 0,
            "error": "Key mismatch in 'tiles': must contain exact keys tile_01..tile_15.",
            "summary": {"checks_passed": 0, "checks_total": total_checks, "tiles_exact": 0, "tiles_total": len(expected_keys)},
        })
        return

    req_fields = {"aircraft_count", "swept_wing_count", "has_four_engine", "smallest_aircraft_point", "wingspan_ratio"}
    details = {}
    checks_passed = 0
    tiles_exact = 0
    c_cnt = c_sw = c_4e = c_pt = c_rat = 0

    for tid in expected_keys:
        g = gt_tiles[tid]
        p = pred_tiles[tid]
        if not isinstance(p, dict) or set(p.keys()) != req_fields:
            details[tid] = {"passed": False, "reason": "tile entry must contain exact 5 required keys"}
            continue

        ok_cnt = _is_strict_int(p["aircraft_count"]) and p["aircraft_count"] == g["aircraft_count"]
        ok_sw = _is_strict_int(p["swept_wing_count"]) and p["swept_wing_count"] == g["swept_wing_count"]
        ok_4e = isinstance(p["has_four_engine"], bool) and p["has_four_engine"] is g["has_four_engine"]

        pt = p["smallest_aircraft_point"]
        ok_pt = False
        pt_dist = None
        if isinstance(pt, list) and len(pt) == 2 and _is_finite_number(pt[0]) and _is_finite_number(pt[1]):
            px_d, py_d = _to_decimal(pt[0]), _to_decimal(pt[1])
            if Decimal(0) <= px_d < width_d and Decimal(0) <= py_d < height_d:
                margin_sq = pt_margin_d * pt_margin_d
                box_dists = [_dist_sq_to_box_decimal(px_d, py_d, b) for b in g["smallest_aircraft_boxes"]]
                min_dist_sq, pt_dist = min(box_dists, key=lambda item: item[0])
                ok_pt = min_dist_sq <= margin_sq

        rv = p["wingspan_ratio"]
        ok_rat = False
        rat_err = None
        gt_r_d = _to_decimal(g["wingspan_ratio"])
        lim_d = max(abs_tol_d, rel_tol_d * gt_r_d)
        lo_d = gt_r_d - lim_d
        hi_d = gt_r_d + lim_d
        if _is_finite_number(rv):
            rv_d = _to_decimal(rv)
            if rv_d >= Decimal(1):
                rat_err = abs(float(rv_d) - float(gt_r_d))
                ok_rat = lo_d <= rv_d <= hi_d

        c_cnt += int(ok_cnt)
        c_sw += int(ok_sw)
        c_4e += int(ok_4e)
        c_pt += int(ok_pt)
        c_rat += int(ok_rat)
        tile_checks = int(ok_cnt) + int(ok_sw) + int(ok_4e) + int(ok_pt) + int(ok_rat)
        checks_passed += tile_checks
        tile_ok = tile_checks == 5
        if tile_ok:
            tiles_exact += 1
        details[tid] = {
            "passed": tile_ok,
            "aircraft_count_ok": ok_cnt,
            "swept_wing_count_ok": ok_sw,
            "has_four_engine_ok": ok_4e,
            "smallest_point_ok": ok_pt,
            "smallest_point_dist_px": None if pt_dist is None else round(pt_dist, 2),
            "wingspan_ratio_ok": ok_rat,
            "wingspan_ratio_abs_err": None if rat_err is None else round(rat_err, 3),
        }

    all_passed = checks_passed == total_checks
    reward = 1 if all_passed else 0
    write_outputs(reward_path, report_path, reward, {
        "reward": reward,
        "error": None,
        "summary": {
            "checks_passed": checks_passed,
            "checks_total": total_checks,
            "tiles_exact": tiles_exact,
            "tiles_total": len(expected_keys),
            "aircraft_count_exact": c_cnt,
            "swept_wing_count_exact": c_sw,
            "has_four_engine_exact": c_4e,
            "smallest_point_hits": c_pt,
            "wingspan_ratio_hits": c_rat,
            "all_passed": all_passed,
        },
        "tiles": details,
    })


if __name__ == "__main__":
    main()
