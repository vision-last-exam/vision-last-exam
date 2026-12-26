#!/usr/bin/env python3
"""End-to-end positive and negative control suite for phys-hologram-refocus-001.

Runs tests/test.sh against isolated temporary workspaces containing ONLY
environment/assets/ (never gt.json) and verifies all positive and negative
controls. Optionally writes validation/local_validation.json with
--write-validation.
"""

from __future__ import annotations

import argparse
import copy
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path
from typing import Any

import cv2
import numpy as np
from scipy import ndimage

TASK_DIR = Path(__file__).resolve().parent.parent
ASSETS_DIR = TASK_DIR / "environment" / "assets"
SOLUTION_SH = TASK_DIR / "solution" / "solve.sh"
SOLVER_PY = TASK_DIR / "solution" / "reference_solver.py"
TEST_SH = TASK_DIR / "tests" / "test.sh"
GT_JSON = TASK_DIR / "tests" / "gt.json"
VALIDATION_JSON = TASK_DIR / "validation" / "local_validation.json"


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def make_clean_workspace(base: Path, name: str) -> Path:
    ws = base / f"ws_{name}"
    shutil.copytree(ASSETS_DIR, ws)
    # Guarantee zero GT leakage into workspace
    assert not (ws / "gt.json").exists()
    return ws


def run_verifier(ws: Path, log_dir: Path, pred_file: Path | None = None) -> tuple[int, int, dict[str, Any]]:
    env = os.environ.copy()
    env["VLE_WORKSPACE_DIR"] = str(ws)
    env["VLE_LOG_DIR"] = str(log_dir)
    env["VLE_PYTHON"] = sys.executable
    if pred_file is not None:
        env["VLE_PRED_FILE"] = str(pred_file)
    else:
        env.pop("VLE_PRED_FILE", None)

    proc = subprocess.run(
        ["bash", str(TEST_SH)],
        env=env,
        capture_output=True,
        text=True,
        check=False,
    )
    reward_txt = log_dir / "reward.txt"
    report_json = log_dir / "report.json"
    assert proc.returncode == 0, f"test.sh failed (rc={proc.returncode}): stderr={proc.stderr}"
    assert reward_txt.exists(), "reward.txt was not produced"
    assert report_json.exists(), "report.json was not produced"
    raw_reward = reward_txt.read_text(encoding="utf-8")
    assert raw_reward in ("0\n", "1\n"), f"Unexpected reward.txt content: {raw_reward!r}"
    reward = int(raw_reward.strip())
    report = json.loads(report_json.read_text(encoding="utf-8"))
    return proc.returncode, reward, report


def gt_to_clean_prediction(gt_doc: dict[str, Any]) -> dict[str, Any]:
    cases: dict[str, Any] = {}
    for cid, c in gt_doc["cases"].items():
        cases[cid] = {
            "object_count": int(c["object_count"]),
            "total_object_area_px": int(c["total_object_area_px"]),
            "largest_area_centroid": list(c["largest_area_centroid"]),
            "highest_phase_centroid": list(c["highest_phase_centroid"]),
            "most_elongated_centroid": list(c["most_elongated_centroid"]),
            "most_elongated_orientation_deg": float(c["most_elongated_orientation_deg"]),
            "objects": [
                {
                    "centroid_x": float(o["centroid_x"]),
                    "centroid_y": float(o["centroid_y"]),
                    "area_px": int(o["area_px"]),
                    "major_axis_px": float(o["major_axis_px"]),
                    "minor_axis_px": float(o["minor_axis_px"]),
                }
                for o in c["objects"]
            ],
        }
    return {"cases": cases}


def _extract_from_field(map_2d: np.ndarray, smooth_sigma: float = 0.65) -> list[dict[str, Any]]:
    h, w = map_2d.shape
    sm = ndimage.gaussian_filter(map_2d, sigma=smooth_sigma)
    med = float(np.median(sm))
    mad = float(np.median(np.abs(sm - med)) * 1.4826)
    bg_halo = ndimage.gaussian_filter(sm, sigma=18.0)
    hp = sm - bg_halo
    hp_med = float(np.median(hp))
    hp_mad = float(np.median(np.abs(hp - hp_med)) * 1.4826)
    seed_mask = (hp > hp_med + max(0.030, 4.5 * hp_mad)) & (sm > med + max(0.022, 3.0 * mad))
    seed_mask = ndimage.binary_opening(seed_mask, iterations=1)
    lbl, n = ndimage.label(seed_mask)
    objs = []
    for cid in range(1, n + 1):
        m0 = lbl == cid
        if int(m0.sum()) < 25:
            continue
        ys0, xs0 = np.where(m0)
        y0, y1 = max(0, int(ys0.min()) - 12), min(h, int(ys0.max()) + 13)
        x0, x1 = max(0, int(xs0.min()) - 12), min(w, int(xs0.max()) + 13)
        patch = sm[y0:y1, x0:x1]
        sp = m0[y0:y1, x0:x1]
        ring = ndimage.binary_dilation(sp, iterations=8) & (~ndimage.binary_dilation(sp, iterations=3))
        lbg = float(np.median(patch[ring])) if int(ring.sum()) > 10 else med
        pk = float(np.percentile(patch[sp], 90))
        sub_lbl, _ = ndimage.label(patch > lbg + 0.50 * (pk - lbg))
        ov = sub_lbl[sp]
        ov = ov[ov > 0]
        if ov.size == 0:
            continue
        best = int(np.bincount(ov).argmax())
        m = np.zeros_like(m0)
        m[y0:y1, x0:x1] = sub_lbl == best
        m = ndimage.binary_fill_holes(m)
        if int(m.sum()) < 40:
            continue
        ys, xs = np.where(m)
        area = int(m.sum())
        cy, cx = float(ys.mean()), float(xs.mean())
        dy, dx_p = ys - cy, xs - cx
        cov = np.array([[np.mean(dx_p * dx_p), np.mean(dx_p * dy)], [np.mean(dx_p * dy), np.mean(dy * dy)]])
        evals, evecs = np.linalg.eigh(cov)
        maj = float(4.0 * np.sqrt(max(float(evals[1]), 1e-12)))
        mn = float(4.0 * np.sqrt(max(float(evals[0]), 1e-12)))
        v = evecs[:, 1]
        ang = float(np.degrees(np.arctan2(v[1], v[0])) % 180.0)
        objs.append(
            {
                "centroid_x": round(cx, 4),
                "centroid_y": round(cy, 4),
                "area_px": area,
                "major_axis_px": round(maj, 4),
                "minor_axis_px": round(mn, 4),
                "_ratio": maj / max(mn, 1e-12),
                "_ang": round(ang, 4),
                "_val": float(np.mean(map_2d[m]) - lbg),
            }
        )
    return objs


def _pack_case(objs: list[dict[str, Any]]) -> dict[str, Any]:
    if not objs:
        # Fallback dummy valid-schema entry when a broken physics baseline finds zero objects
        return {
            "object_count": 1,
            "total_object_area_px": 100,
            "largest_area_centroid": [112.0, 112.0],
            "highest_phase_centroid": [112.0, 112.0],
            "most_elongated_centroid": [112.0, 112.0],
            "most_elongated_orientation_deg": 0.0,
            "objects": [
                {
                    "centroid_x": 112.0,
                    "centroid_y": 112.0,
                    "area_px": 100,
                    "major_axis_px": 12.0,
                    "minor_axis_px": 10.0,
                }
            ],
        }
    objs.sort(key=lambda o: (o["centroid_x"], o["centroid_y"]))
    la = max(objs, key=lambda o: o["area_px"])
    hp = max(objs, key=lambda o: o["_val"])
    me = max(objs, key=lambda o: o["_ratio"])
    return {
        "object_count": len(objs),
        "total_object_area_px": int(sum(o["area_px"] for o in objs)),
        "largest_area_centroid": [la["centroid_x"], la["centroid_y"]],
        "highest_phase_centroid": [hp["centroid_x"], hp["centroid_y"]],
        "most_elongated_centroid": [me["centroid_x"], me["centroid_y"]],
        "most_elongated_orientation_deg": me["_ang"],
        "objects": [
            {
                "centroid_x": o["centroid_x"],
                "centroid_y": o["centroid_y"],
                "area_px": o["area_px"],
                "major_axis_px": o["major_axis_px"],
                "minor_axis_px": o["minor_axis_px"],
            }
            for o in objs
        ],
    }


def run_physics_variant(ws: Path, mode: str) -> dict[str, Any]:
    """Run controlled physics baselines: fresnel_single_shot, raw_no_prop, wrong_sign, wrong_z."""
    optics = json.loads((ws / "optics.json").read_text(encoding="utf-8"))
    lam = float(optics["wavelength_m"])
    dx = float(optics["pixel_pitch_m"])
    z = float(optics["propagation_distance_m"])

    cases: dict[str, Any] = {}
    for entry in optics["cases"]:
        cid = entry["case_id"]
        img = cv2.imread(str(ws / entry["filename"]), cv2.IMREAD_UNCHANGED).astype(np.float64)
        h, w = img.shape
        fx = np.fft.fftfreq(w, d=dx)
        fy = np.fft.fftfreq(h, d=dx)
        FX, FY = np.meshgrid(fx, fy)
        k0 = 2.0 * np.pi / lam
        rad = 1.0 - (lam * FX) ** 2 - (lam * FY) ** 2
        mask = rad >= 0.0
        kz = np.zeros_like(rad)
        kz[mask] = k0 * np.sqrt(rad[mask])
        amp = np.sqrt(np.maximum(img, 0.0) / float(np.mean(np.maximum(img, 0.0))))

        if mode == "fresnel_single_shot":
            h_tf = np.exp(+1j * np.pi * lam * z * (FX**2 + FY**2))
            u = np.fft.ifft2(np.fft.fft2(amp) * h_tf)
            signal_map = np.angle(u)
        elif mode == "raw_no_prop":
            # Direct raw hologram intensity analysis with ZERO wave backpropagation
            signal_map = (img - float(np.median(img))) / max(float(np.std(img)), 1e-6) * 0.1
        elif mode == "wrong_sign":
            u = np.fft.ifft2(np.fft.fft2(amp) * np.exp(+1j * kz * z) * mask)
            signal_map = np.angle(u)
        elif mode == "wrong_z":
            z_bad = 0.015  # 5 mm off true focus (20 mm)
            u = np.fft.ifft2(np.fft.fft2(amp) * np.exp(-1j * kz * z_bad) * mask)
            signal_map = np.angle(u)
        else:
            raise ValueError(f"Unknown mode: {mode}")

        objs = _extract_from_field(signal_map, smooth_sigma=0.65)
        cases[cid] = _pack_case(objs)
    return {"cases": cases}


def main() -> int:
    parser = argparse.ArgumentParser(description="Run positive and negative control tests for phys-hologram-refocus-001")
    parser.add_argument("--write-validation", action="store_true", help="Write validation/local_validation.json")
    args = parser.parse_args()

    gt_doc = json.loads(GT_JSON.read_text(encoding="utf-8"))
    gt_pred = gt_to_clean_prediction(gt_doc)
    tols = gt_doc["tolerances"]

    results: list[dict[str, Any]] = []
    solver_runtime_sec = 0.0
    solver_report: dict[str, Any] = {}
    fresnel_report: dict[str, Any] = {}

    with tempfile.TemporaryDirectory(prefix="vle_holo_ctrl_") as tmp:
        tmp_path = Path(tmp)

        def record(name: str, expected: int, actual: int, report: dict[str, Any], extra: dict[str, Any] | None = None) -> None:
            ok = actual == expected
            entry = {
                "name": name,
                "expected_reward": expected,
                "actual_reward": actual,
                "passed": ok,
                "passed_cases": report.get("passed_cases", 0),
                "total_cases": report.get("total_cases", 10),
                "failure_reason": report.get("failure_reason"),
            }
            if extra:
                entry.update(extra)
            results.append(entry)
            tag = "PASS" if ok else "FAIL"
            print(
                f"[{tag}] {name:34s} expected={expected} actual={actual} "
                f"cases={entry['passed_cases']}/{entry['total_cases']} reason={entry['failure_reason']}"
            )
            if not ok:
                raise AssertionError(f"Control {name} failed: expected {expected}, got {actual}")

        # 1. Positive control: exact GT
        ws = make_clean_workspace(tmp_path, "exact_gt")
        (ws / "answer.json").write_text(json.dumps(gt_pred, indent=2) + "\n", encoding="utf-8")
        _, r, rep = run_verifier(ws, tmp_path / "log_exact_gt")
        record("pos_exact_gt", 1, r, rep)

        # 2. Positive control: solution/solve.sh in isolated assets-only workspace
        ws = make_clean_workspace(tmp_path, "reference_solver")
        env = os.environ.copy()
        env["VLE_WORKSPACE_DIR"] = str(ws)
        env["VLE_PYTHON"] = sys.executable
        t0 = time.perf_counter()
        sproc = subprocess.run(["bash", str(SOLUTION_SH)], env=env, capture_output=True, text=True, check=False)
        solver_runtime_sec = time.perf_counter() - t0
        assert sproc.returncode == 0, f"solve.sh failed: {sproc.stderr}"
        assert solver_runtime_sec < 30.0, f"Reference solver too slow: {solver_runtime_sec:.2f}s"
        _, r, solver_report = run_verifier(ws, tmp_path / "log_reference_solver")
        sm = solver_report["summary_metrics"]
        # Verify comfortable margin (< 60% of every tolerance)
        assert sm["global_max_centroid_err_px"] < 0.60 * tols["centroid_px"]
        assert sm["global_max_area_rel_err"] < 0.60 * tols["area_rel"]
        assert sm["global_max_axis_err_px"] < 0.60 * tols["axis_px"]
        assert sm["global_max_total_area_rel_err"] < 0.60 * tols["total_area_rel"]
        assert sm["global_max_orientation_err_deg"] < 0.60 * tols["orientation_deg"]
        record(
            "pos_reference_solver",
            1,
            r,
            solver_report,
            {"runtime_sec": round(solver_runtime_sec, 4), "summary_metrics": sm},
        )

        # 3. Positive control: independent single-shot paraxial Fresnel solver (no iterations)
        ws = make_clean_workspace(tmp_path, "fresnel_single_shot")
        pred_fresnel = run_physics_variant(ws, "fresnel_single_shot")
        (ws / "answer.json").write_text(json.dumps(pred_fresnel, indent=2) + "\n", encoding="utf-8")
        _, r, fresnel_report = run_verifier(ws, tmp_path / "log_fresnel_single_shot")
        record(
            "pos_independent_fresnel_single_shot",
            1,
            r,
            fresnel_report,
            {"summary_metrics": fresnel_report.get("summary_metrics")},
        )

        # 4. Negative control: raw hologram without wave backpropagation
        ws = make_clean_workspace(tmp_path, "neg_raw_no_prop")
        (ws / "answer.json").write_text(json.dumps(run_physics_variant(ws, "raw_no_prop"), indent=2) + "\n", encoding="utf-8")
        _, r, rep = run_verifier(ws, tmp_path / "log_neg_raw_no_prop")
        assert rep["passed_cases"] == 0, f"Raw no-prop baseline unexpectedly passed {rep['passed_cases']} cases!"
        record("neg_raw_hologram_no_propagation", 0, r, rep)

        # 5. Negative control: wrong propagation sign (+z instead of -z)
        ws = make_clean_workspace(tmp_path, "neg_wrong_sign")
        (ws / "answer.json").write_text(json.dumps(run_physics_variant(ws, "wrong_sign"), indent=2) + "\n", encoding="utf-8")
        _, r, rep = run_verifier(ws, tmp_path / "log_neg_wrong_sign")
        assert rep["passed_cases"] == 0, f"Wrong-sign baseline unexpectedly passed {rep['passed_cases']} cases!"
        record("neg_wrong_propagation_sign", 0, r, rep)

        # 6. Negative control: wrong propagation depth (z = 15 mm instead of 20 mm)
        ws = make_clean_workspace(tmp_path, "neg_wrong_z")
        (ws / "answer.json").write_text(json.dumps(run_physics_variant(ws, "wrong_z"), indent=2) + "\n", encoding="utf-8")
        _, r, rep = run_verifier(ws, tmp_path / "log_neg_wrong_z")
        assert rep["passed_cases"] == 0, f"Wrong-z baseline unexpectedly passed {rep['passed_cases']} cases!"
        record("neg_wrong_propagation_depth_15mm", 0, r, rep)

        # 7. Negative control: permuted case IDs
        ws = make_clean_workspace(tmp_path, "neg_permuted")
        cids = sorted(gt_pred["cases"].keys())
        perm_cases = {cids[i]: copy.deepcopy(gt_pred["cases"][cids[(i + 1) % len(cids)]]) for i in range(len(cids))}
        (ws / "answer.json").write_text(json.dumps({"cases": perm_cases}, indent=2) + "\n", encoding="utf-8")
        _, r, rep = run_verifier(ws, tmp_path / "log_neg_permuted")
        record("neg_permuted_case_ids", 0, r, rep)

        # 8. Negative control: slightly out-of-tolerance centroid perturbation (+1.6 px > 1.5 px)
        ws = make_clean_workspace(tmp_path, "neg_tol_centroid")
        pert = copy.deepcopy(gt_pred)
        pert["cases"]["holo_01"]["objects"][0]["centroid_x"] += 1.6
        (ws / "answer.json").write_text(json.dumps(pert, indent=2) + "\n", encoding="utf-8")
        _, r, rep = run_verifier(ws, tmp_path / "log_neg_tol_centroid")
        record("neg_perturb_centroid_1p6px", 0, r, rep)

        # 9. Negative control: slightly out-of-tolerance orientation perturbation (+6.5 deg > 6.0 deg)
        ws = make_clean_workspace(tmp_path, "neg_tol_orient")
        pert_o = copy.deepcopy(gt_pred)
        pert_o["cases"]["holo_10"]["most_elongated_orientation_deg"] = (
            pert_o["cases"]["holo_10"]["most_elongated_orientation_deg"] + 6.5
        ) % 180.0
        (ws / "answer.json").write_text(json.dumps(pert_o, indent=2) + "\n", encoding="utf-8")
        _, r, rep = run_verifier(ws, tmp_path / "log_neg_tol_orient")
        record("neg_perturb_orientation_6p5deg", 0, r, rep)

        # 10. Negative control: duplicate JSON key
        ws = make_clean_workspace(tmp_path, "neg_dup_key")
        raw_gt_txt = json.dumps(gt_pred)
        dup_txt = '{"cases": ' + json.dumps(gt_pred["cases"]) + ', "cases": ' + json.dumps(gt_pred["cases"]) + "}"
        assert dup_txt != raw_gt_txt
        (ws / "answer.json").write_text(dup_txt + "\n", encoding="utf-8")
        _, r, rep = run_verifier(ws, tmp_path / "log_neg_dup_key")
        record("neg_duplicate_json_key", 0, r, rep)

        # 11. Negative control: NaN value in JSON
        ws = make_clean_workspace(tmp_path, "neg_nan")
        nan_txt = json.dumps(gt_pred).replace(
            str(gt_pred["cases"]["holo_01"]["most_elongated_orientation_deg"]), "NaN", 1
        )
        (ws / "answer.json").write_text(nan_txt + "\n", encoding="utf-8")
        _, r, rep = run_verifier(ws, tmp_path / "log_neg_nan")
        record("neg_nan_constant", 0, r, rep)

        # 12. Negative control: missing answer.json
        ws = make_clean_workspace(tmp_path, "neg_missing")
        _, r, rep = run_verifier(ws, tmp_path / "log_neg_missing")
        record("neg_missing_answer_json", 0, r, rep)

        # 13. Negative control: symlink answer.json
        ws = make_clean_workspace(tmp_path, "neg_symlink")
        target = tmp_path / "external_valid_gt.json"
        target.write_text(json.dumps(gt_pred) + "\n", encoding="utf-8")
        os.symlink(target, ws / "answer.json")
        _, r, rep = run_verifier(ws, tmp_path / "log_neg_symlink")
        record("neg_symlink_answer_json", 0, r, rep)

        # 14. Negative control: extra unexpected JSON key
        ws = make_clean_workspace(tmp_path, "neg_extra_key")
        extra_pred = copy.deepcopy(gt_pred)
        extra_pred["cases"]["holo_01"]["unexpected_extra"] = 123
        (ws / "answer.json").write_text(json.dumps(extra_pred, indent=2) + "\n", encoding="utf-8")
        _, r, rep = run_verifier(ws, tmp_path / "log_neg_extra_key")
        record("neg_extra_json_key", 0, r, rep)

    print(f"\nALL {len(results)} CONTROLS PASSED (3 positive, {len(results) - 3} negative)!")
    print(f"Reference solver runtime: {solver_runtime_sec:.3f}s")
    print(f"Reference solver summary metrics: {json.dumps(solver_report['summary_metrics'])}")
    print(f"Independent Fresnel summary metrics: {json.dumps(fresnel_report['summary_metrics'])}")

    if args.write_validation:
        asset_hashes = {
            p.name: {"bytes": p.stat().st_size, "sha256": sha256_file(p)}
            for p in sorted(ASSETS_DIR.iterdir())
            if p.is_file()
        }
        total_asset_bytes = sum(v["bytes"] for v in asset_hashes.values())
        sm = solver_report["summary_metrics"]
        margin_ratios = {
            "centroid_px_ratio_of_tol": round(sm["global_max_centroid_err_px"] / tols["centroid_px"], 4),
            "area_rel_ratio_of_tol": round(sm["global_max_area_rel_err"] / tols["area_rel"], 4),
            "axis_px_ratio_of_tol": round(sm["global_max_axis_err_px"] / tols["axis_px"], 4),
            "total_area_rel_ratio_of_tol": round(sm["global_max_total_area_rel_err"] / tols["total_area_rel"], 4),
            "orientation_deg_ratio_of_tol": round(sm["global_max_orientation_err_deg"] / tols["orientation_deg"], 4),
        }
        val_doc = {
            "task_id": "phys-hologram-refocus-001",
            "validated_at_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
            "python_version": sys.version.split()[0],
            "source_dataset": {
                "platform": gt_doc["provenance"]["source_platform"],
                "source_id": gt_doc["provenance"]["source_id"],
                "url": gt_doc["provenance"]["source_url"],
                "license": gt_doc["provenance"]["source_license"],
                "source_parquet_sha256": gt_doc["provenance"]["source_parquet_sha256"],
            },
            "assets": {
                "file_count": len(asset_hashes),
                "total_bytes": total_asset_bytes,
                "total_mb": round(total_asset_bytes / (1024 * 1024), 4),
                "files": asset_hashes,
            },
            "tolerances": tols,
            "reference_solver": {
                "script": "solution/reference_solver.py",
                "runtime_sec": round(solver_runtime_sec, 4),
                "reward": solver_report["reward"],
                "passed_cases": solver_report["passed_cases"],
                "total_cases": solver_report["total_cases"],
                "summary_metrics": sm,
                "tolerance_utilization_ratios": margin_ratios,
                "per_case": solver_report["per_case"],
            },
            "independent_fresnel_baseline": {
                "reward": fresnel_report["reward"],
                "passed_cases": fresnel_report["passed_cases"],
                "total_cases": fresnel_report["total_cases"],
                "summary_metrics": fresnel_report["summary_metrics"],
            },
            "controls": {
                "total_controls": len(results),
                "all_passed": all(r["passed"] for r in results),
                "results": results,
            },
        }
        VALIDATION_JSON.parent.mkdir(parents=True, exist_ok=True)
        VALIDATION_JSON.write_text(json.dumps(val_doc, indent=2) + "\n", encoding="utf-8")
        print(f"Wrote {VALIDATION_JSON}")

    return 0


if __name__ == "__main__":
    sys.exit(main())
