#!/usr/bin/env python3
"""Comprehensive isolated-workspace positive and negative control tests for phys-piv-vortex-001."""

from __future__ import annotations

import copy
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
try:
    import tomllib
except ImportError:
    tomllib = None

import cv2
import numpy as np
from PIL import Image
from scipy.interpolate import RectBivariateSpline
from scipy.ndimage import gaussian_filter

TASK_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ASSETS_DIR = os.path.join(TASK_DIR, "environment", "assets")
GT_PATH = os.path.join(TASK_DIR, "tests", "gt.json")
EVAL_SCRIPT = os.path.join(TASK_DIR, "tests", "evaluate.py")
SOLVE_SH = os.path.join(TASK_DIR, "solution", "solve.sh")
TOML_PATH = os.path.join(TASK_DIR, "task.toml")
VAL_PATH = os.path.join(TASK_DIR, "validation", "local_validation.json")


def run_evaluator(pred_path: str, work_dir: str) -> tuple[int, dict]:
    reward_path = os.path.join(work_dir, "reward.txt")
    report_path = os.path.join(work_dir, "report.json")
    proc = subprocess.run(
        [
            sys.executable,
            EVAL_SCRIPT,
            "--pred",
            pred_path,
            "--gt",
            GT_PATH,
            "--reward",
            reward_path,
            "--report",
            report_path,
        ],
        capture_output=True,
        text=True,
        check=True,
    )
    with open(reward_path, "r", encoding="utf-8") as f:
        reward = int(f.read().strip())
    with open(report_path, "r", encoding="utf-8") as f:
        report = json.load(f)
    return reward, report


def build_exact_gt_answer(gt: dict) -> dict:
    flows = []
    for gf in gt["flows"]:
        flows.append(
            {
                "flow_id": gf["flow_id"],
                "vectors": copy.deepcopy(gf["vectors"]),
                "dominant_vortex": {
                    "x_core": gf["dominant_vortex"]["x_core"],
                    "y_core": gf["dominant_vortex"]["y_core"],
                    "circulation_sign": gf["dominant_vortex"]["circulation_sign"],
                },
                "roi_mean_speed": gf["roi_mean_speed"],
            }
        )
    return {
        "flows": flows,
        "fastest_flow_id": gt["fastest_flow_id"],
        "cw_flow_ids": list(gt["cw_flow_ids"]),
    }


def run_single_pass_int_baseline(workspace: str) -> dict:
    """Naive single-pass integer FFT PIV baseline (no multi-pass, no sub-pixel fit)."""
    with open(os.path.join(workspace, "queries.json"), "r", encoding="utf-8") as f:
        q = json.load(f)
    win, step = 32, 16
    half = win // 2
    cy = cx = win // 2
    ms = win // 2 - 2
    out_flows = []
    for fc in q["flows"]:
        i0 = np.array(Image.open(os.path.join(workspace, fc["frame_t0"])).convert("L"), dtype=np.float64)
        i1 = np.array(Image.open(os.path.join(workspace, fc["frame_t1"])).convert("L"), dtype=np.float64)
        h, w = i0.shape
        p0, p1 = np.pad(i0, half, mode="reflect"), np.pad(i1, half, mode="reflect")
        ys = np.arange(half, h - half + 1, step)
        xs = np.arange(half, w - half + 1, step)
        ug, vg = np.zeros((len(ys), len(xs))), np.zeros((len(ys), len(xs)))
        for iy, yc in enumerate(ys):
            for ix, xc in enumerate(xs):
                a = p0[yc : yc + win, xc : xc + win]
                b = p1[yc : yc + win, xc : xc + win]
                a = a - a.mean()
                b = b - b.mean()
                cc = np.fft.fftshift(np.fft.irfft2(np.conj(np.fft.rfft2(a)) * np.fft.rfft2(b), s=(win, win)))
                sub = cc[cy - ms : cy + ms + 1, cx - ms : cx + ms + 1]
                sy, sx = divmod(int(np.argmax(sub)), sub.shape[1])
                vg[iy, ix] = (cy - ms + sy) - cy
                ug[iy, ix] = (cx - ms + sx) - cx
        u_d = RectBivariateSpline(ys, xs, ug, kx=1, ky=1)(np.arange(h), np.arange(w))
        v_d = RectBivariateSpline(ys, xs, vg, kx=1, ky=1)(np.arange(h), np.arange(w))
        vecs = [
            {"point_id": p["point_id"], "x": p["x"], "y": p["y"], "u": float(u_d[p["y"], p["x"]]), "v": float(v_d[p["y"], p["x"]])}
            for p in fc["query_points"]
        ]
        roi = fc["vortex_roi"]
        us, vs = gaussian_filter(u_d, 5.0), gaussian_filter(v_d, 5.0)
        du_dy, _ = np.gradient(us)
        _, dv_dx = np.gradient(vs)
        om = dv_dx - du_dy
        sub = om[roi["y_min"] : roi["y_max"] + 1, roi["x_min"] : roi["x_max"] + 1]
        dy, dx = divmod(int(np.argmax(np.abs(sub))), sub.shape[1])
        val = float(sub[dy, dx])
        roi_spd = float(np.hypot(u_d[roi["y_min"] : roi["y_max"] + 1, roi["x_min"] : roi["x_max"] + 1], v_d[roi["y_min"] : roi["y_max"] + 1, roi["x_min"] : roi["x_max"] + 1]).mean())
        out_flows.append({
            "flow_id": fc["flow_id"],
            "vectors": vecs,
            "dominant_vortex": {"x_core": float(roi["x_min"] + dx), "y_core": float(roi["y_min"] + dy), "circulation_sign": "cw" if val > 0 else "ccw"},
            "roi_mean_speed": roi_spd,
        })
    return {
        "flows": out_flows,
        "fastest_flow_id": max(out_flows, key=lambda x: x["roi_mean_speed"])["flow_id"],
        "cw_flow_ids": sorted(x["flow_id"] for x in out_flows if x["dominant_vortex"]["circulation_sign"] == "cw"),
    }


def run_dis_alternative_solver(workspace: str) -> dict:
    """Independent OpenCV DIS optical-flow solver to confirm solver-agnostic tolerances."""
    with open(os.path.join(workspace, "queries.json"), "r", encoding="utf-8") as f:
        q = json.load(f)
    dis = cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_MEDIUM)
    dis.setFinestScale(0)
    dis.setPatchSize(12)
    dis.setPatchStride(4)
    out_flows = []
    for fc in q["flows"]:
        i0 = np.array(Image.open(os.path.join(workspace, fc["frame_t0"])).convert("L"), dtype=np.uint8)
        i1 = np.array(Image.open(os.path.join(workspace, fc["frame_t1"])).convert("L"), dtype=np.uint8)
        flow = dis.calc(i0, i1, None)
        u_d = flow[:, :, 0].astype(np.float64)
        v_d = flow[:, :, 1].astype(np.float64)
        vecs = [
            {"point_id": p["point_id"], "x": p["x"], "y": p["y"], "u": float(u_d[p["y"], p["x"]]), "v": float(v_d[p["y"], p["x"]])}
            for p in fc["query_points"]
        ]
        roi = fc["vortex_roi"]
        us, vs = gaussian_filter(u_d, 5.0), gaussian_filter(v_d, 5.0)
        du_dy, _ = np.gradient(us)
        _, dv_dx = np.gradient(vs)
        om = dv_dx - du_dy
        sub = om[roi["y_min"] : roi["y_max"] + 1, roi["x_min"] : roi["x_max"] + 1]
        dy, dx = divmod(int(np.argmax(np.abs(sub))), sub.shape[1])
        val = float(sub[dy, dx])
        roi_spd = float(np.hypot(u_d[roi["y_min"] : roi["y_max"] + 1, roi["x_min"] : roi["x_max"] + 1], v_d[roi["y_min"] : roi["y_max"] + 1, roi["x_min"] : roi["x_max"] + 1]).mean())
        out_flows.append({
            "flow_id": fc["flow_id"],
            "vectors": vecs,
            "dominant_vortex": {"x_core": float(roi["x_min"] + dx), "y_core": float(roi["y_min"] + dy), "circulation_sign": "cw" if val > 0 else "ccw"},
            "roi_mean_speed": roi_spd,
        })
    return {
        "flows": out_flows,
        "fastest_flow_id": max(out_flows, key=lambda x: x["roi_mean_speed"])["flow_id"],
        "cw_flow_ids": sorted(x["flow_id"] for x in out_flows if x["dominant_vortex"]["circulation_sign"] == "cw"),
    }


def main() -> None:
    # 1. Validate task.toml via tomllib (when available on Python 3.11+) and asset size limit
    if tomllib is not None:
        with open(TOML_PATH, "rb") as f:
            toml_cfg = tomllib.load(f)
        assert toml_cfg["schema_version"] == "1.4"
        assert toml_cfg["task"]["name"] == "vle/phys-piv-vortex-001"
        assert toml_cfg["metadata"]["domain"] == "D01 Physical Sciences"
        assert toml_cfg["metadata"]["capability"] == "II. Hyper-Capacity"
        assert toml_cfg["metadata"]["modality"] == "multi_image"
        assert toml_cfg["metadata"]["source_license"] == "CC-BY-4.0"
        assert toml_cfg["metadata"]["face_policy"] == "strict_zero_face"
        assert toml_cfg["metadata"]["audio_removed"] is True
    else:
        raw_toml = open(TOML_PATH, "r", encoding="utf-8").read()
        for expected in ['schema_version = "1.4"', 'name = "vle/phys-piv-vortex-001"', 'source_license = "CC-BY-4.0"']:
            assert expected in raw_toml
        toml_cfg = {
            "schema_version": "1.4",
            "metadata": {
                "domain": "D01 Physical Sciences",
                "capability": "II. Hyper-Capacity",
                "modality": "multi_image",
                "source_license": "CC-BY-4.0",
            },
        }

    asset_bytes = sum(
        os.path.getsize(os.path.join(ASSETS_DIR, fn)) for fn in os.listdir(ASSETS_DIR)
    )
    assert asset_bytes < 20 * 1024 * 1024, f"Assets exceed 20MB: {asset_bytes}"

    with open(GT_PATH, "r", encoding="utf-8") as f:
        gt = json.load(f)
    with open(os.path.join(ASSETS_DIR, "queries.json"), "r", encoding="utf-8") as f:
        queries = json.load(f)
    rois_by_fid = {fc["flow_id"]: fc["vortex_roi"] for fc in queries["flows"]}

    results = []

    def record(name: str, expected: int, reward: int, report: dict, extra: dict | None = None):
        passed = reward == expected
        entry = {
            "control": name,
            "expected_reward": expected,
            "actual_reward": reward,
            "passed": passed,
            "global_mean_epe_px": report.get("metrics", {}).get("global_mean_epe_px"),
            "global_max_epe_px": report.get("metrics", {}).get("global_max_epe_px"),
            "max_vortex_core_error_px": report.get("metrics", {}).get("max_vortex_core_error_px"),
            "num_failures": len(report.get("failures", [])),
            "first_failure": (report.get("failures") or [None])[0],
        }
        if extra:
            entry.update(extra)
        results.append(entry)
        status = "PASS" if passed else "FAIL"
        print(
            f"[{status}] {name:34s} | exp={expected} got={reward} | "
            f"mean_epe={str(entry['global_mean_epe_px']):>8s} "
            f"max_epe={str(entry['global_max_epe_px']):>8s} "
            f"v_err={str(entry['max_vortex_core_error_px']):>6s} | "
            f"fail0={entry['first_failure']}"
        )
        assert passed, f"Control {name} failed: expected {expected}, got {reward} ({report})"

    with tempfile.TemporaryDirectory(prefix="piv_ctrl_") as tmp:
        # Isolated workspace containing ONLY assets/ (no tests/ or gt.json!)
        ws = os.path.join(tmp, "workspace")
        shutil.copytree(ASSETS_DIR, ws)

        # Positive 1: Exact GT -> 1
        exact_ans = build_exact_gt_answer(gt)
        p_exact = os.path.join(tmp, "exact_gt.json")
        with open(p_exact, "w", encoding="utf-8") as f:
            json.dump(exact_ans, f)
        r, rep = run_evaluator(p_exact, tmp)
        record("positive_exact_gt", 1, r, rep)

        # Positive 2: solve.sh in isolated workspace -> 1
        env = os.environ.copy()
        env["PYTHON_BIN"] = sys.executable
        t0 = time.time()
        subprocess.run([SOLVE_SH, ws], env=env, check=True)
        solve_sec = round(time.time() - t0, 3)
        assert solve_sec < 180.0, f"solve.sh too slow: {solve_sec}s"
        r_solve, rep_solve = run_evaluator(os.path.join(ws, "answer.json"), tmp)
        record("positive_reference_solve_sh", 1, r_solve, rep_solve, {"runtime_sec": solve_sec})

        # Positive 3: Independent OpenCV DIS optical flow solver -> 1
        dis_ans = run_dis_alternative_solver(ws)
        p_dis = os.path.join(tmp, "dis_ans.json")
        with open(p_dis, "w", encoding="utf-8") as f:
            json.dump(dis_ans, f)
        r_dis, rep_dis = run_evaluator(p_dis, tmp)
        record("positive_independent_opencv_dis", 1, r_dis, rep_dis)

        # Negative 1: Zero-velocity guess + ROI center vortex -> 0
        zero_ans = build_exact_gt_answer(gt)
        for fl in zero_ans["flows"]:
            for v in fl["vectors"]:
                v["u"] = 0.0
                v["v"] = 0.0
            roi = rois_by_fid[fl["flow_id"]]
            fl["dominant_vortex"]["x_core"] = 0.5 * (roi["x_min"] + roi["x_max"])
            fl["dominant_vortex"]["y_core"] = 0.5 * (roi["y_min"] + roi["y_max"])
            fl["roi_mean_speed"] = 0.0
        p_zero = os.path.join(tmp, "neg_zero.json")
        with open(p_zero, "w", encoding="utf-8") as f:
            json.dump(zero_ans, f)
        r, rep = run_evaluator(p_zero, tmp)
        record("negative_zero_velocity_guess", 0, r, rep)

        # Negative 2: Global-translation-only baseline (per-flow GT mean u, v) + ROI center -> 0
        mean_ans = build_exact_gt_answer(gt)
        for fl in mean_ans["flows"]:
            mu = float(np.mean([v["u"] for v in fl["vectors"]]))
            mv = float(np.mean([v["v"] for v in fl["vectors"]]))
            for v in fl["vectors"]:
                v["u"] = mu
                v["v"] = mv
            roi = rois_by_fid[fl["flow_id"]]
            fl["dominant_vortex"]["x_core"] = 0.5 * (roi["x_min"] + roi["x_max"])
            fl["dominant_vortex"]["y_core"] = 0.5 * (roi["y_min"] + roi["y_max"])
            fl["roi_mean_speed"] = float(np.hypot(mu, mv))
        p_mean = os.path.join(tmp, "neg_mean.json")
        with open(p_mean, "w", encoding="utf-8") as f:
            json.dump(mean_ans, f)
        r, rep = run_evaluator(p_mean, tmp)
        record("negative_global_translation_only", 0, r, rep)

        # Negative 3: Single-pass coarse integer FFT baseline (no sub-pixel, no multi-pass) -> 0
        si_ans = run_single_pass_int_baseline(ws)
        p_si = os.path.join(tmp, "neg_single_int.json")
        with open(p_si, "w", encoding="utf-8") as f:
            json.dump(si_ans, f)
        r, rep = run_evaluator(p_si, tmp)
        record("negative_single_pass_int_fft", 0, r, rep)

        # Negative 4: Sign-flipped (u, -v) baseline -> 0
        flip_ans = build_exact_gt_answer(gt)
        for fl in flip_ans["flows"]:
            for v in fl["vectors"]:
                v["v"] = -v["v"]
        p_flip = os.path.join(tmp, "neg_flip_v.json")
        with open(p_flip, "w", encoding="utf-8") as f:
            json.dump(flip_ans, f)
        r, rep = run_evaluator(p_flip, tmp)
        record("negative_sign_flipped_u_neg_v", 0, r, rep)

        # Negative 5: Out-of-tolerance velocity jitter (+0.30 px shift -> mean EPE=0.30 > 0.22) -> 0
        jit_ans = build_exact_gt_answer(gt)
        for fl in jit_ans["flows"]:
            for v in fl["vectors"]:
                v["u"] += 0.30
        p_jit = os.path.join(tmp, "neg_jitter.json")
        with open(p_jit, "w", encoding="utf-8") as f:
            json.dump(jit_ans, f)
        r, rep = run_evaluator(p_jit, tmp)
        record("negative_out_of_tolerance_jitter", 0, r, rep)

        # Negative 6: Out-of-tolerance vortex core shift (+12 px on flow_01) -> 0
        vshift_ans = build_exact_gt_answer(gt)
        vshift_ans["flows"][0]["dominant_vortex"]["x_core"] += 12.0
        p_vshift = os.path.join(tmp, "neg_vshift.json")
        with open(p_vshift, "w", encoding="utf-8") as f:
            json.dump(vshift_ans, f)
        r, rep = run_evaluator(p_vshift, tmp)
        record("negative_vortex_core_shift_12px", 0, r, rep)

        # Negative 7: Flipped vorticity circulation sign on one flow -> 0
        sflip_ans = build_exact_gt_answer(gt)
        sflip_ans["flows"][0]["dominant_vortex"]["circulation_sign"] = "ccw"
        p_sflip = os.path.join(tmp, "neg_sign_only.json")
        with open(p_sflip, "w", encoding="utf-8") as f:
            json.dump(sflip_ans, f)
        r, rep = run_evaluator(p_sflip, tmp)
        record("negative_vorticity_sign_mismatch", 0, r, rep)

        # Negative 8: Permuted flow IDs (swap flow_01 and flow_04) -> 0
        perm_ans = build_exact_gt_answer(gt)
        perm_ans["flows"][0]["flow_id"], perm_ans["flows"][3]["flow_id"] = (
            perm_ans["flows"][3]["flow_id"],
            perm_ans["flows"][0]["flow_id"],
        )
        p_perm = os.path.join(tmp, "neg_permuted.json")
        with open(p_perm, "w", encoding="utf-8") as f:
            json.dump(perm_ans, f)
        r, rep = run_evaluator(p_perm, tmp)
        record("negative_permuted_flow_ids", 0, r, rep)

        # Negative 9: Duplicate JSON keys -> 0
        raw_exact = json.dumps(exact_ans)
        raw_dup = raw_exact[:-1] + ', "fastest_flow_id": "flow_02"}'
        p_dup = os.path.join(tmp, "neg_dup_keys.json")
        with open(p_dup, "w", encoding="utf-8") as f:
            f.write(raw_dup)
        r, rep = run_evaluator(p_dup, tmp)
        record("negative_duplicate_json_keys", 0, r, rep)

        # Negative 10: NaN value in JSON -> 0
        nan_ans = build_exact_gt_answer(gt)
        nan_ans["flows"][0]["vectors"][0]["u"] = float("nan")
        p_nan = os.path.join(tmp, "neg_nan.json")
        with open(p_nan, "w", encoding="utf-8") as f:
            json.dump(nan_ans, f, allow_nan=True)
        r, rep = run_evaluator(p_nan, tmp)
        record("negative_nan_velocity", 0, r, rep)

        # Negative 11: Missing answer.json file -> 0
        r, rep = run_evaluator(os.path.join(tmp, "nonexistent_answer.json"), tmp)
        record("negative_missing_file", 0, r, rep)

    # Save local validation summary artifact
    source_checksums = []
    for gf in gt["flows"]:
        prov = gf["provenance"]
        source_checksums.append(
            {
                "flow_id": gf["flow_id"],
                "scenario": prov["scenario"],
                "stem": prov["stem"],
                "warp_correlation_i1_to_i2": prov["warp_correlation_i1_to_i2"],
                "frame_t0_sha256": prov["frame_t0_sha256"],
                "frame_t1_sha256": prov["frame_t1_sha256"],
                "flow_sha256": prov["flow_sha256"],
            }
        )

    validation_doc = {
        "task_id": "phys-piv-vortex-001",
        "harbor_version": toml_cfg["schema_version"],
        "domain": toml_cfg["metadata"]["domain"],
        "capability": toml_cfg["metadata"]["capability"],
        "modality": toml_cfg["metadata"]["modality"],
        "license": toml_cfg["metadata"]["source_license"],
        "source_doi": "10.5281/zenodo.24900479",
        "source_archive": "FFS-S-PIV-test.tar",
        "source_archive_md5": "1e1db2a4199b5b32cbd555ff8d13e665",
        "assets_total_bytes": asset_bytes,
        "assets_total_mb": round(asset_bytes / (1024 * 1024), 4),
        "reference_solver": {
            "runtime_sec": solve_sec,
            "reward": r_solve,
            "metrics": rep_solve["metrics"],
        },
        "independent_opencv_dis_solver": {
            "reward": r_dis,
            "metrics": rep_dis["metrics"],
        },
        "source_checksums": source_checksums,
        "controls": results,
        "all_controls_passed": all(c["passed"] for c in results),
    }
    os.makedirs(os.path.dirname(VAL_PATH), exist_ok=True)
    with open(VAL_PATH, "w", encoding="utf-8") as f:
        json.dump(validation_doc, f, indent=2)

    print(
        f"\nALL {len(results)}/{len(results)} CONTROLS PASSED! "
        f"(solve.sh runtime={solve_sec}s, assets={asset_bytes/1024:.1f} KB)"
    )


if __name__ == "__main__":
    main()
