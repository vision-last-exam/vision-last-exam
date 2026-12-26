#!/usr/bin/env python3
"""Offline deterministic grader for trans-drone-3dtrack-001."""
from __future__ import annotations

import argparse
import json
import math
from pathlib import Path

UAV_IDS = ["UAV_1", "UAV_2", "UAV_3", "UAV_4"]
DET_IDS = {"det_A", "det_B", "det_C", "det_D"}


def load_json_reject_duplicates(path: Path) -> object:
    def hook(pairs: list[tuple[str, object]]) -> dict[str, object]:
        out: dict[str, object] = {}
        for k, v in pairs:
            if k in out:
                raise ValueError(f"Duplicate JSON key: {k!r}")
            out[k] = v
        return out

    return json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=hook)


def write_result(reward_path: Path, report_path: Path, reward: int, report: dict) -> None:
    reward_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.parent.mkdir(parents=True, exist_ok=True)
    reward_path.write_text(f"{int(reward)}\n", encoding="utf-8")
    report_path.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--gt", type=Path, required=True)
    ap.add_argument("--pred", type=Path, required=True)
    ap.add_argument("--reward", type=Path, required=True)
    ap.add_argument("--report", type=Path, required=True)
    args = ap.parse_args()

    gt = json.loads(args.gt.read_text(encoding="utf-8"))
    pos_tol = float(gt["position_3d_tolerance_mm"])
    disp_tol = float(gt["displacement_tolerance_mm"])

    if not args.pred.is_file():
        write_result(args.reward, args.report, 0, {"reward": 0, "error": "Missing /workspace/answer.json"})
        return 0

    try:
        pred = load_json_reject_duplicates(args.pred)
    except Exception as exc:
        write_result(args.reward, args.report, 0, {"reward": 0, "error": f"Invalid JSON: {exc}"})
        return 0

    if not isinstance(pred, dict) or set(pred.keys()) != {"t0_cam_left_assignment", "checkpoints", "net_displacement_mm"}:
        write_result(args.reward, args.report, 0, {"reward": 0, "error": "Top-level keys must be t0_cam_left_assignment, checkpoints, net_displacement_mm"})
        return 0

    p_t0 = pred["t0_cam_left_assignment"]
    p_ck = pred["checkpoints"]
    p_dp = pred["net_displacement_mm"]

    if not isinstance(p_t0, dict) or set(p_t0.keys()) != set(UAV_IDS) or set(p_t0.values()) != DET_IDS:
        write_result(args.reward, args.report, 0, {"reward": 0, "error": "t0_cam_left_assignment must be a 1-to-1 bijection from UAV_1..UAV_4 to det_A..det_D"})
        return 0
    if not isinstance(p_ck, dict) or set(p_ck.keys()) != set(gt["checkpoints"].keys()):
        write_result(args.reward, args.report, 0, {"reward": 0, "error": f"checkpoints keys must be {sorted(gt['checkpoints'].keys())}"})
        return 0
    if not isinstance(p_dp, dict) or set(p_dp.keys()) != set(UAV_IDS):
        write_result(args.reward, args.report, 0, {"reward": 0, "error": "net_displacement_mm must contain UAV_1..UAV_4"})
        return 0

    t0_ok = sum(int(p_t0[u] == gt["t0_cam_left_assignment"][u]) for u in UAV_IDS)

    pos_ok = 0
    ord_ok = 0
    per_checkpoint = {}
    for qk, g_ck in gt["checkpoints"].items():
        item = p_ck[qk]
        if not isinstance(item, dict) or set(item.keys()) != {"positions_3d_mm", "altitude_order_high_to_low"}:
            write_result(args.reward, args.report, 0, {"reward": 0, "error": f"Malformed checkpoint entry for frame {qk}"})
            return 0
        p_pos = item["positions_3d_mm"]
        p_ord = item["altitude_order_high_to_low"]
        if not isinstance(p_pos, dict) or set(p_pos.keys()) != set(UAV_IDS):
            write_result(args.reward, args.report, 0, {"reward": 0, "error": f"positions_3d_mm at frame {qk} must contain UAV_1..UAV_4"})
            return 0
        if not isinstance(p_ord, list) or len(p_ord) != 4 or set(p_ord) != set(UAV_IDS):
            write_result(args.reward, args.report, 0, {"reward": 0, "error": f"altitude_order_high_to_low at frame {qk} must be a permutation of UAV_1..UAV_4"})
            return 0

        uav_errs = {}
        for u in UAV_IDS:
            vec = p_pos[u]
            if not isinstance(vec, list) or len(vec) != 3 or any(isinstance(x, bool) or not isinstance(x, (int, float)) or not math.isfinite(float(x)) for x in vec):
                write_result(args.reward, args.report, 0, {"reward": 0, "error": f"Invalid 3D vector for {u} at frame {qk}"})
                return 0
            gv = g_ck["positions_3d_mm"][u]
            err_mm = math.sqrt(sum((float(vec[c]) - float(gv[c])) ** 2 for c in range(3)))
            ok_u = err_mm <= pos_tol
            pos_ok += int(ok_u)
            uav_errs[u] = {"ok": ok_u, "err_3d_mm": round(err_mm, 2), "pred": [round(float(x), 2) for x in vec], "gt": gv}

        o_match = p_ord == g_ck["altitude_order_high_to_low"]
        ord_ok += int(o_match)
        per_checkpoint[qk] = {
            "altitude_order_ok": o_match,
            "pred_order": p_ord,
            "gt_order": g_ck["altitude_order_high_to_low"],
            "uav_3d_errors": uav_errs,
        }

    disp_ok = 0
    per_disp = {}
    for u in UAV_IDS:
        val = p_dp[u]
        if isinstance(val, bool) or not isinstance(val, (int, float)) or not math.isfinite(float(val)):
            write_result(args.reward, args.report, 0, {"reward": 0, "error": f"Invalid displacement value for {u}"})
            return 0
        err_d = abs(float(val) - float(gt["net_displacement_mm"][u]))
        ok_d = err_d <= disp_tol
        disp_ok += int(ok_d)
        per_disp[u] = {"ok": ok_d, "abs_err_mm": round(err_d, 2), "pred": round(float(val), 2), "gt": gt["net_displacement_mm"][u]}

    all_pass = (t0_ok == 4) and (pos_ok == 20) and (ord_ok == 5) and (disp_ok == 4)
    reward = 1 if all_pass else 0
    report = {
        "reward": reward,
        "summary": {
            "t0_stereo_bijection_exact": f"{t0_ok}/4",
            "positions_3d_within_tol": f"{pos_ok}/20",
            "altitude_orders_exact": f"{ord_ok}/5",
            "net_displacements_within_tol": f"{disp_ok}/4",
            "position_3d_tolerance_mm": pos_tol,
            "displacement_tolerance_mm": disp_tol,
        },
        "t0_assignment": {"pred": p_t0, "gt": gt["t0_cam_left_assignment"]},
        "per_checkpoint": per_checkpoint,
        "per_displacement": per_disp,
    }
    write_result(args.reward, args.report, reward, report)
    print(json.dumps(report["summary"], indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
