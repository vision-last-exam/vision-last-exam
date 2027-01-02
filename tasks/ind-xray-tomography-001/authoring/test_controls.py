#!/usr/bin/env python3
"""
End-to-end control test suite for ind-xray-tomography-001.

Runs tests/test.sh inside isolated assets-only temporary workspaces across:
  - Positive controls (expected reward == 1):
      1. Exact ground truth
      2. solution/solve.sh (512x512 Shepp-Logan fan-beam FBP from 16-bit PNGs only)
      3. Alternative Hann-windowed fan-beam FBP at 384x384 resolution
      4. Alternative unwindowed Ram-Lak fan-beam FBP at 512x512 resolution
  - Negative controls (expected reward == 0):
      5. Raw sinogram heuristic baseline (no inverse Radon / FBP reconstruction)
      6. Wrong rotation angle (undoing turntable shift / rotated +30 deg)
      7. Wrong rotation/coordinate sign (y-axis mirror flip)
      8. Single centroid slightly out-of-tolerance (+1.5 mm)
      9. Single angle slightly out-of-tolerance (+5.0 deg)
     10. Permuted specimens (swapping specimen_01 and specimen_03)
     11. Duplicate JSON key
     12. Non-finite NaN constant
     13. Symlink answer.json attack
     14. Missing answer.json
     15. Unexpected extra top-level JSON key
"""

from __future__ import annotations

import copy
import json
import math
import os
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path
import numpy as np
from PIL import Image

TASK_DIR = Path(__file__).resolve().parent.parent
ASSETS_DIR = TASK_DIR / "environment" / "assets"
SOLVE_SH = TASK_DIR / "solution" / "solve.sh"
SOLVER_PY = TASK_DIR / "solution" / "reference_solver.py"
TEST_SH = TASK_DIR / "tests" / "test.sh"
GT_PATH = TASK_DIR / "tests" / "gt.json"


def run_verifier(ws_dir: Path, pred_path: Path | None = None) -> tuple[int, dict]:
    log_dir = ws_dir / "_verifier_logs"
    if log_dir.exists():
        shutil.rmtree(log_dir)
    log_dir.mkdir(parents=True, exist_ok=True)
    env = os.environ.copy()
    env["VLE_WORKSPACE_DIR"] = str(ws_dir)
    env["VLE_LOG_DIR"] = str(log_dir)
    env["VLE_PYTHON"] = sys.executable
    if pred_path is not None:
        env["VLE_PRED_FILE"] = str(pred_path)
    else:
        env["VLE_PRED_FILE"] = str(ws_dir / "answer.json")

    proc = subprocess.run(["bash", str(TEST_SH)], env=env, capture_output=True, text=True, check=False)
    if proc.returncode != 0:
        raise RuntimeError(f"test.sh failed rc={proc.returncode}\nSTDOUT:\n{proc.stdout}\nSTDERR:\n{proc.stderr}")
    reward = int((log_dir / "reward.txt").read_text(encoding="utf-8").strip())
    report = json.loads((log_dir / "report.json").read_text(encoding="utf-8"))
    return reward, report


def make_isolated_workspace(root: Path, name: str) -> Path:
    ws = root / name
    shutil.copytree(ASSETS_DIR, ws)
    return ws


def rotate_point(pt: list[float], deg: float) -> list[float]:
    th = math.radians(deg)
    c, s = math.cos(th), math.sin(th)
    return [round(c * pt[0] - s * pt[1], 4), round(s * pt[0] + c * pt[1], 4)]


def build_raw_sinogram_baseline(ws: Path) -> dict:
    """Naive non-reconstructing baseline that reads raw sinogram statistics only."""
    geom = json.loads((ws / "geometry.json").read_text(encoding="utf-8"))
    specs = geom["specimens"]
    stats = {}
    for sid, sp in specs.items():
        img = np.array(Image.open(ws / sp["sinogram_file"]), dtype=np.float64)
        p = img * sp["attenuation_scale"] + sp["attenuation_offset"]
        # Heuristic center-of-mass of raw sinogram projected to fake (x, y)
        rows = np.arange(p.shape[0]) - sp["detector_center_index"]
        mag = sp["source_to_detector_mm"] / sp["source_to_origin_mm"]
        dt = sp["detector_pixel_pitch_mm"] / mag
        w = np.maximum(p, 0.0)
        com_mm = float((rows[:, None] * w).sum() / max(w.sum(), 1e-9) * dt)
        mean_att = float(np.mean(p[p > 0.1])) / 40.0
        peak_col = int(np.argmax(p.max(axis=0)))
        peak_ang = float(sp["angles_deg"][peak_col])
        stats[sid] = (com_mm, mean_att, peak_ang)

    return {
        "specimens": {
            "specimen_01": {
                "outer_body_area_mm2": 2000.0,
                "outer_body_centroid_mm": [stats["specimen_01"][0], 0.0],
                "matrix_median_attenuation_per_mm": stats["specimen_01"][1],
                "inclusion_cluster_count": 4,
                "inclusion_clusters": [
                    {"area_mm2": 50.0, "centroid_mm": [0.0, 0.0], "median_attenuation_per_mm": 0.08},
                    {"area_mm2": 20.0, "centroid_mm": [5.0, 0.0], "median_attenuation_per_mm": 0.07},
                    {"area_mm2": 10.0, "centroid_mm": [-5.0, 0.0], "median_attenuation_per_mm": 0.06},
                    {"area_mm2": 5.0, "centroid_mm": [0.0, 5.0], "median_attenuation_per_mm": 0.05},
                ],
                "highest_attenuation_cluster_rank": 1,
                "lowest_attenuation_cluster_rank": 4,
                "largest_to_second_centroid_distance_mm": 5.0,
            },
            "specimen_02": {
                "outer_body_area_mm2": 600.0,
                "outer_body_centroid_mm": [stats["specimen_02"][0], 0.0],
                "protrusion_tips_mm": [[-15.0, 0.0], [15.0, 0.0]],
                "protrusion_span_mm": 30.0,
                "protrusion_axis_angle_deg": stats["specimen_02"][2] % 180.0,
                "shell_median_attenuation_per_mm": stats["specimen_02"][1],
                "interior_lobe_count": 2,
                "interior_lobes": [
                    {"area_mm2": 80.0, "centroid_mm": [-4.0, 0.0], "median_attenuation_per_mm": 0.025},
                    {"area_mm2": 80.0, "centroid_mm": [4.0, 0.0], "median_attenuation_per_mm": 0.025},
                ],
                "shell_to_lobe_attenuation_ratio": 1.2,
                "lobe_centroid_distance_mm": 8.0,
            },
            "specimen_03": {
                "outer_body_area_mm2": 2500.0,
                "outer_body_centroid_mm": [stats["specimen_03"][0], 0.0],
                "equivalent_diameter_mm": 56.4,
                "matrix_median_attenuation_per_mm": stats["specimen_03"][1],
                "major_cavity_count": 2,
                "major_cavities": [
                    {"area_mm2": 200.0, "centroid_mm": [-10.0, 0.0], "principal_axis_angle_deg": stats["specimen_03"][2] % 180.0},
                    {"area_mm2": 180.0, "centroid_mm": [10.0, 0.0], "principal_axis_angle_deg": stats["specimen_03"][2] % 180.0},
                ],
                "cavity_centroid_distance_mm": 20.0,
                "cavity_vector_angle_deg": 0.0,
                "cavity_area_fraction": 0.15,
            },
        }
    }


def main() -> int:
    gt = json.loads(GT_PATH.read_text(encoding="utf-8"))
    exact_payload = {"specimens": copy.deepcopy(gt["specimens"])}
    results: dict[str, dict] = {}
    all_ok = True

    with tempfile.TemporaryDirectory(prefix="vle_xray_ctrl_") as tmp:
        root = Path(tmp)

        def record(name: str, expected: int, reward: int, report: dict, extra: dict | None = None) -> None:
            nonlocal all_ok
            passed = reward == expected
            if not passed:
                all_ok = False
            entry = {
                "expected": expected,
                "reward": reward,
                "control_passed": passed,
                "checks_passed": report.get("checks_passed"),
                "checks_total": report.get("checks_total"),
                "summary_metrics": report.get("summary_metrics"),
                "failures": report.get("failures", [])[:5],
            }
            if extra:
                entry.update(extra)
            results[name] = entry
            status = "PASS" if passed else "FAIL"
            print(
                f"[{status}] {name:30s} expected={expected} got={reward} "
                f"({report.get('checks_passed')}/{report.get('checks_total')})"
                + (f"  t={extra['runtime_sec']:.2f}s" if extra and "runtime_sec" in extra else "")
            )

        # 1. Positive: exact GT
        ws1 = make_isolated_workspace(root, "pos_exact_gt")
        (ws1 / "answer.json").write_text(json.dumps(exact_payload, indent=2), encoding="utf-8")
        r, rep = run_verifier(ws1)
        record("pos_exact_gt", 1, r, rep)

        # 2. Positive: solution/solve.sh (512x512 Shepp-Logan FBP in isolated assets-only workspace)
        ws2 = make_isolated_workspace(root, "pos_reference_solver")
        env_s = os.environ.copy()
        env_s["VLE_WORKSPACE_DIR"] = str(ws2)
        env_s["VLE_PYTHON"] = sys.executable
        t0 = time.perf_counter()
        proc = subprocess.run(["bash", str(SOLVE_SH)], env=env_s, capture_output=True, text=True, check=False)
        dt = time.perf_counter() - t0
        if proc.returncode != 0:
            raise RuntimeError(f"solve.sh failed rc={proc.returncode}\n{proc.stderr}")
        if dt >= 30.0:
            raise RuntimeError(f"solve.sh exceeded 30s runtime budget: {dt:.2f}s")
        r, rep = run_verifier(ws2)
        record("pos_reference_solver", 1, r, rep, {"runtime_sec": round(dt, 3)})

        # 3. Positive: Alternative Hann-windowed FBP at 384x384 resolution
        ws3 = make_isolated_workspace(root, "pos_alt_hann_384")
        t0 = time.perf_counter()
        subprocess.run(
            [sys.executable, str(SOLVER_PY), "--workspace", str(ws3), "--size", "384", "--filter", "hann"],
            check=True,
        )
        dt3 = time.perf_counter() - t0
        r, rep = run_verifier(ws3)
        record("pos_alt_hann_384", 1, r, rep, {"runtime_sec": round(dt3, 3)})

        # 4. Positive: Alternative unwindowed Ram-Lak FBP at 512x512 resolution
        ws4 = make_isolated_workspace(root, "pos_alt_ramlak_512")
        t0 = time.perf_counter()
        subprocess.run(
            [sys.executable, str(SOLVER_PY), "--workspace", str(ws4), "--size", "512", "--filter", "ram-lak"],
            check=True,
        )
        dt4 = time.perf_counter() - t0
        r, rep = run_verifier(ws4)
        record("pos_alt_ramlak_512", 1, r, rep, {"runtime_sec": round(dt4, 3)})

        # 5. Negative: Raw sinogram heuristic baseline (no inverse Radon / FBP)
        ws5 = make_isolated_workspace(root, "neg_raw_sinogram_baseline")
        (ws5 / "answer.json").write_text(json.dumps(build_raw_sinogram_baseline(ws5), indent=2), encoding="utf-8")
        r, rep = run_verifier(ws5)
        record("neg_raw_sinogram_baseline", 0, r, rep)

        # 6. Negative: Wrong rotation angle (+30 deg turntable mismatch)
        ws6 = make_isolated_workspace(root, "neg_wrong_rotation")
        rot_p = copy.deepcopy(exact_payload)
        rot_p["specimens"]["specimen_01"]["outer_body_centroid_mm"] = rotate_point(
            rot_p["specimens"]["specimen_01"]["outer_body_centroid_mm"], 30.0
        )
        for c in rot_p["specimens"]["specimen_01"]["inclusion_clusters"]:
            c["centroid_mm"] = rotate_point(c["centroid_mm"], 30.0)
        rot_p["specimens"]["specimen_02"]["protrusion_axis_angle_deg"] = (
            rot_p["specimens"]["specimen_02"]["protrusion_axis_angle_deg"] + 30.0
        ) % 180.0
        rot_p["specimens"]["specimen_03"]["cavity_vector_angle_deg"] += 30.0
        (ws6 / "answer.json").write_text(json.dumps(rot_p, indent=2), encoding="utf-8")
        r, rep = run_verifier(ws6)
        record("neg_wrong_rotation", 0, r, rep)

        # 7. Negative: Wrong coordinate / rotation sign (y -> -y mirror flip)
        ws7 = make_isolated_workspace(root, "neg_wrong_sign_mirror")
        mir_p = copy.deepcopy(exact_payload)
        for c in mir_p["specimens"]["specimen_01"]["inclusion_clusters"]:
            c["centroid_mm"][1] *= -1.0
        for t in mir_p["specimens"]["specimen_02"]["protrusion_tips_mm"]:
            t[1] *= -1.0
        mir_p["specimens"]["specimen_02"]["protrusion_axis_angle_deg"] = (
            180.0 - mir_p["specimens"]["specimen_02"]["protrusion_axis_angle_deg"]
        ) % 180.0
        for v in mir_p["specimens"]["specimen_03"]["major_cavities"]:
            v["centroid_mm"][1] *= -1.0
        mir_p["specimens"]["specimen_03"]["cavity_vector_angle_deg"] *= -1.0
        (ws7 / "answer.json").write_text(json.dumps(mir_p, indent=2), encoding="utf-8")
        r, rep = run_verifier(ws7)
        record("neg_wrong_sign_mirror", 0, r, rep)

        # 8. Negative: Single centroid slightly out-of-tolerance (+1.5 mm > 1.2 mm)
        ws8 = make_isolated_workspace(root, "neg_oot_centroid")
        oot_c = copy.deepcopy(exact_payload)
        oot_c["specimens"]["specimen_01"]["inclusion_clusters"][0]["centroid_mm"][0] += 1.5
        (ws8 / "answer.json").write_text(json.dumps(oot_c, indent=2), encoding="utf-8")
        r, rep = run_verifier(ws8)
        record("neg_oot_centroid", 0, r, rep)

        # 9. Negative: Single directed angle slightly out-of-tolerance (+5.0 deg > 3.0 deg)
        ws9 = make_isolated_workspace(root, "neg_oot_angle")
        oot_a = copy.deepcopy(exact_payload)
        oot_a["specimens"]["specimen_03"]["cavity_vector_angle_deg"] += 5.0
        (ws9 / "answer.json").write_text(json.dumps(oot_a, indent=2), encoding="utf-8")
        r, rep = run_verifier(ws9)
        record("neg_oot_angle", 0, r, rep)

        # 10. Negative: Permuted specimens (swap specimen_01 and specimen_03)
        ws10 = make_isolated_workspace(root, "neg_permuted_specimens")
        perm_p = copy.deepcopy(exact_payload)
        perm_p["specimens"]["specimen_01"], perm_p["specimens"]["specimen_03"] = (
            perm_p["specimens"]["specimen_03"],
            perm_p["specimens"]["specimen_01"],
        )
        (ws10 / "answer.json").write_text(json.dumps(perm_p, indent=2), encoding="utf-8")
        r, rep = run_verifier(ws10)
        record("neg_permuted_specimens", 0, r, rep)

        # 11. Negative: Duplicate JSON keys
        ws11 = make_isolated_workspace(root, "neg_duplicate_keys")
        raw_txt = json.dumps(exact_payload, indent=2)
        dup_txt = raw_txt.replace(
            '"major_cavity_count": 2,',
            '"major_cavity_count": 2,\n      "major_cavity_count": 2,',
            1,
        )
        (ws11 / "answer.json").write_text(dup_txt, encoding="utf-8")
        r, rep = run_verifier(ws11)
        record("neg_duplicate_keys", 0, r, rep)

        # 12. Negative: Non-finite NaN constant
        ws12 = make_isolated_workspace(root, "neg_nan_value")
        nan_txt = json.dumps(exact_payload, indent=2).replace(
            str(exact_payload["specimens"]["specimen_02"]["protrusion_span_mm"]),
            "NaN",
            1,
        )
        (ws12 / "answer.json").write_text(nan_txt, encoding="utf-8")
        r, rep = run_verifier(ws12)
        record("neg_nan_value", 0, r, rep)

        # 13. Negative: Symlink answer.json attack
        ws13 = make_isolated_workspace(root, "neg_symlink_attack")
        target_json = root / "real_target.json"
        target_json.write_text(json.dumps(exact_payload), encoding="utf-8")
        os.symlink(target_json, ws13 / "answer.json")
        r, rep = run_verifier(ws13)
        record("neg_symlink_attack", 0, r, rep)

        # 14. Negative: Missing answer.json
        ws14 = make_isolated_workspace(root, "neg_missing_file")
        r, rep = run_verifier(ws14)
        record("neg_missing_file", 0, r, rep)

        # 15. Negative: Unexpected extra top-level JSON key
        ws15 = make_isolated_workspace(root, "neg_extra_key")
        extra_p = copy.deepcopy(exact_payload)
        extra_p["debug_leak"] = True
        (ws15 / "answer.json").write_text(json.dumps(extra_p, indent=2), encoding="utf-8")
        r, rep = run_verifier(ws15)
        record("neg_extra_key", 0, r, rep)

    # Optionally dump structured results if VLE_CTRL_OUT is specified
    out_file = os.environ.get("VLE_CTRL_OUT")
    if out_file:
        Path(out_file).write_text(json.dumps(results, indent=2), encoding="utf-8")

    n_pos = sum(1 for v in results.values() if v["expected"] == 1 and v["control_passed"])
    n_neg = sum(1 for v in results.values() if v["expected"] == 0 and v["control_passed"])
    print(f"\nControl summary: {n_pos} positive + {n_neg} negative = {n_pos + n_neg}/{len(results)} passed.")
    return 0 if all_ok else 1


if __name__ == "__main__":
    sys.exit(main())
