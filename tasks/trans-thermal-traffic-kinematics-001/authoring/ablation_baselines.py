#!/usr/bin/env python3
"""Verify negative/shortcut baselines, exact Decimal inclusive/exclusive boundaries across all 4 speed tolerances,
exact integer vehicle_count checks, 1e1000000 exponent overflow guard, oversized-int safety, bulk shortcut failure,
and airgapped frontier model replay.

Portable zero-remap paths:
  Run directly from anywhere without editing paths, or pass --assets-dir / --workspace.
"""

from __future__ import annotations

import argparse
from decimal import Decimal
import json
import subprocess
import sys
import tempfile
from pathlib import Path

TASK_DIR = Path(__file__).resolve().parent.parent


def resolve_assets_dir(explicit: str | None) -> Path:
    candidates: list[Path] = []
    if explicit:
        candidates.append(Path(explicit))
    candidates.extend([
        TASK_DIR / "environment" / "assets",
        Path("/workspace"),
        Path.cwd(),
    ])
    for cand in candidates:
        if (cand / "roadway_calibration.json").is_file() and (cand / "clips").is_dir():
            return cand.resolve()
    searched = ", ".join(str(c) for c in candidates)
    raise FileNotFoundError(f"Could not locate roadway_calibration.json and clips/ in [{searched}].")


def run_eval(pred_bytes: bytes | None, gt_path: Path) -> tuple[int, dict]:
    with tempfile.TemporaryDirectory() as td:
        td_p = Path(td)
        pred_p = td_p / "answer.json"
        if pred_bytes is not None:
            pred_p.write_bytes(pred_bytes)
        rew_p = td_p / "reward.txt"
        rep_p = td_p / "report.json"
        res = subprocess.run(
            [
                sys.executable,
                str(TASK_DIR / "tests" / "evaluate.py"),
                "--gt",
                str(gt_path),
                "--pred",
                str(pred_p),
                "--reward",
                str(rew_p),
                "--report",
                str(rep_p),
            ],
            capture_output=True,
            text=True,
            check=True,
        )
        assert res.returncode == 0
        return int(rew_p.read_text().strip()), json.loads(rep_p.read_text())


def main() -> None:
    ap = argparse.ArgumentParser(description="Verifier robustness, boundary, and shortcut ablation checks.")
    ap.add_argument("--assets-dir", "--workspace", dest="assets_dir", default=None,
                    help="Optional path to assets/workspace dir (auto-detected if omitted).")
    ap.add_argument("--gt", default=str(TASK_DIR / "tests" / "gt.json"), help="Path to tests/gt.json")
    args = ap.parse_args()

    assets_dir = resolve_assets_dir(args.assets_dir)
    cal = json.loads((assets_dir / "roadway_calibration.json").read_text(encoding="utf-8"))
    gt_path = Path(args.gt)
    gt = json.loads(gt_path.read_text(encoding="utf-8"))
    assert sorted(cal["clips"].keys()) == sorted(gt["clips"].keys()), "Calibration and GT clip IDs must match"
    gt_clean = {"clips": gt["clips"], "fastest_clip": gt["fastest_clip"]}
    tols = gt["tolerances"]
    cids = sorted(gt["clips"].keys())

    # 0. Exact GT sanity check
    r0, rep0 = run_eval(json.dumps(gt_clean).encode(), gt_path)
    assert r0 == 1 and rep0["passed_checks"] == rep0["total_checks"] == 7 * len(cids) + 1, f"Exact GT failed: {rep0}"

    # 1. Missing / malformed / duplicate / whitespace-colliding JSON
    assert run_eval(None, gt_path)[0] == 0
    assert run_eval(b"{bad", gt_path)[0] == 0
    assert run_eval(b'{"clips": {}, "fastest_clip": "highway_04"}', gt_path)[0] == 0
    r_dup, rep_dup = run_eval(b'{"clips": {}, "clips": {}, "fastest_clip": "highway_04"}', gt_path)
    assert r_dup == 0 and "duplicate" in (rep_dup.get("error") or "")
    r_ws, rep_ws = run_eval(b'{"clips": {}, " clips ": {}, "fastest_clip": "highway_04"}', gt_path)
    assert r_ws == 0 and "whitespace" in (rep_ws.get("error") or "")

    # 2. Extreme exponent overflow (1e1000000) & NaN/Infinity & oversized 5000-digit int & surrogate
    first_spd = str(gt_clean["clips"]["highway_01"]["traffic_ground_speed_kmh"])
    for label, tok in [
        ("exp_1e1000000", "1e1000000"),
        ("exp_neg_1e9999999", "-1e9999999"),
        ("nan", "NaN"),
        ("inf", "Infinity"),
        ("int5000", "9" * 5000),
    ]:
        bad_raw = json.dumps(gt_clean).replace(first_spd, tok, 1)
        r_bad, rep_bad = run_eval(bad_raw.encode(), gt_path)
        assert r_bad == 0 and rep_bad.get("error"), f"{label} must fail cleanly with error, got {rep_bad}"

    sur_raw = json.dumps(gt_clean).replace('"highway_04"', '"highway_04\\ud800"', 1)
    assert run_eval(sur_raw.encode(), gt_path)[0] == 0

    # 3. Exact integer vehicle_count guards (off-by-one, float, bool, string, negative)
    for bad_vc in (gt_clean["clips"]["highway_01"]["vehicle_count"] + 1,
                   gt_clean["clips"]["highway_01"]["vehicle_count"] - 1,
                   float(gt_clean["clips"]["highway_01"]["vehicle_count"]),
                   True, "3", -1):
        vc_pred = json.loads(json.dumps(gt_clean))
        vc_pred["clips"]["highway_01"]["vehicle_count"] = bad_vc
        assert run_eval(json.dumps(vc_pred).encode(), gt_path)[0] == 0, f"Bad vehicle_count={bad_vc!r} must score 0"

    # 4. Boolean masquerading as speed number
    bool_c = json.loads(json.dumps(gt_clean))
    bool_c["clips"]["highway_01"]["drone_speed_kmh"] = True
    r_bool, rep_bool = run_eval(json.dumps(bool_c).encode(), gt_path)
    assert r_bool == 0 and "finite numbers" in (rep_bool.get("error") or "")

    # 5. Exact Decimal inclusive/exclusive boundaries across all 4 tolerances
    d_tol = Decimal(str(tols["drone_speed_abs_kmh"]))
    t_tol = Decimal(str(tols["traffic_speed_abs_kmh"]))
    f_tol = Decimal(str(tols["fastest_vehicle_speed_abs_kmh"]))
    s_tol = Decimal(str(tols["slowest_vehicle_speed_abs_kmh"]))

    for sgn_mult in (1, -1):
        exact_bnd = json.loads(json.dumps(gt_clean))
        for cid in cids:
            c0 = exact_bnd["clips"][cid]
            c0["drone_speed_kmh"] = float(Decimal(str(c0["drone_speed_kmh"])) + sgn_mult * d_tol)
            c0["traffic_ground_speed_kmh"] = float(Decimal(str(c0["traffic_ground_speed_kmh"])) + sgn_mult * t_tol)
            c0["fastest_vehicle_speed_kmh"] = float(Decimal(str(c0["fastest_vehicle_speed_kmh"])) + sgn_mult * f_tol)
            c0["slowest_vehicle_speed_kmh"] = float(Decimal(str(c0["slowest_vehicle_speed_kmh"])) + sgn_mult * s_tol)
        r_bnd, rep_bnd = run_eval(json.dumps(exact_bnd).encode(), gt_path)
        assert r_bnd == 1, f"Exact inclusive boundary ({sgn_mult:+d}*tol) must score 1, got {rep_bnd}"

    for field, tol_d in [
        ("drone_speed_kmh", d_tol),
        ("traffic_ground_speed_kmh", t_tol),
        ("fastest_vehicle_speed_kmh", f_tol),
        ("slowest_vehicle_speed_kmh", s_tol),
    ]:
        outside = json.loads(json.dumps(gt_clean))
        base_d = Decimal(str(outside["clips"]["highway_01"][field]))
        outside["clips"]["highway_01"][field] = float(base_d + tol_d + Decimal("0.0001"))
        assert run_eval(json.dumps(outside).encode(), gt_path)[0] == 0, f"Outside boundary on {field} must score 0"

    # 6. Bulk single-mode shortcut (ignoring intra-clip speed spread & cool-roofed fast cars) -> reward = 0
    bulk_pred = json.loads(json.dumps(gt_clean))
    for cid in cids:
        e = bulk_pred["clips"][cid]["traffic_ground_speed_kmh"]
        bulk_pred["clips"][cid]["fastest_vehicle_speed_kmh"] = e
        bulk_pred["clips"][cid]["slowest_vehicle_speed_kmh"] = e
    assert run_eval(json.dumps(bulk_pred).encode(), gt_path)[0] == 0

    # 7. Zero ego-motion compensation shortcut (ignoring +-13.5..17.3 km/h drone speed) -> reward = 0
    no_ego = json.loads(json.dumps(gt_clean))
    for cid in cids:
        no_ego["clips"][cid]["drone_speed_kmh"] = 0.0
    assert run_eval(json.dumps(no_ego).encode(), gt_path)[0] == 0

    # 8. Replay recorded airgapped frontier model self-evaluation prediction if updated to current schema
    fe_path = TASK_DIR / "authoring" / "frontier_self_eval.json"
    if fe_path.is_file():
        feval = json.loads(fe_path.read_text(encoding="utf-8"))
        pred_clips = feval.get("prediction", {}).get("clips", {})
        if "vehicle_count" in pred_clips.get("highway_01", {}):
            r_fe, rep_fe = run_eval(json.dumps(feval["prediction"]).encode(), gt_path)
            expected_r = int(feval["verifier_report"]["reward"])
            assert r_fe == expected_r == 0, f"Frontier self-eval replay must score 0, got {r_fe} ({rep_fe})"
            print(
                f"Frontier self-eval replay verified: reward={r_fe}, "
                f"clips_failed={rep_fe['clips_failed']}/{len(cids)}, "
                f"checks={rep_fe['passed_checks']}/{rep_fe['total_checks']} "
                f"(continuous_score={rep_fe['continuous_score']})"
            )

    assert (TASK_DIR / "authoring" / "per_vehicle_validation.py").is_file()
    print(
        f"All negative baselines, exact +-Decimal inclusive/exclusive boundaries ({d_tol}/{t_tol}/{f_tol}/{s_tol} km/h), "
        "exact integer vehicle_count checks, 1e1000000 exponent overflow guard, and shortcut ablations PASSED."
    )


if __name__ == "__main__":
    main()
