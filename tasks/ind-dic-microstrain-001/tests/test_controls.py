#!/usr/bin/env python3
"""Isolated end-to-end and negative-control test suite for ind-dic-microstrain-001."""
from __future__ import annotations

import copy
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

import cv2
import numpy as np
from PIL import Image

TASK_DIR = Path(__file__).resolve().parent.parent
ASSETS_DIR = TASK_DIR / "environment" / "assets"
SOLVE_SH = TASK_DIR / "solution" / "solve.sh"
TEST_SH = TASK_DIR / "tests" / "test.sh"
GT_PATH = TASK_DIR / "tests" / "gt.json"


def run_verifier(answer_path: Path, tmp_dir: Path, name: str) -> tuple[int, dict]:
    reward_path = tmp_dir / f"{name}_reward.txt"
    report_path = tmp_dir / f"{name}_report.json"
    env = os.environ.copy()
    env["ANSWER_PATH"] = str(answer_path)
    env["GT_PATH"] = str(GT_PATH)
    env["REWARD_PATH"] = str(reward_path)
    env["REPORT_PATH"] = str(report_path)
    env["VLE_PYTHON"] = sys.executable
    proc = subprocess.run(
        ["bash", str(TEST_SH)],
        env=env,
        capture_output=True,
        text=True,
        check=True,
    )
    assert reward_path.is_file(), f"Missing reward.txt for {name}: {proc.stderr}"
    reward = int(reward_path.read_text(encoding="utf-8").strip())
    report = json.loads(report_path.read_text(encoding="utf-8"))
    return reward, report


def _zncc_match_point(
    ref: np.ndarray, def_img: np.ndarray, cx: int, cy: int, half: int = 17, search: int = 24
) -> tuple[tuple[float, float], tuple[float, float]]:
    """Return both integer-only ZNCC displacement and 2D parabolic sub-pixel displacement."""
    H, W = ref.shape
    tpl = ref[cy - half : cy + half + 1, cx - half : cx + half + 1].astype(np.float32)
    y0 = max(0, cy - half - search)
    y1 = min(H, cy + half + 1 + search)
    x0 = max(0, cx - half - search)
    x1 = min(W, cx + half + 1 + search)
    cc = cv2.matchTemplate(def_img[y0:y1, x0:x1].astype(np.float32), tpl, cv2.TM_CCOEFF_NORMED)
    _, _, _, (mx, my) = cv2.minMaxLoc(cc)
    du0 = float((x0 + mx) - (cx - half))
    dv0 = float((y0 + my) - (cy - half))

    sdx = 0.0
    sdy = 0.0
    if 0 < mx < cc.shape[1] - 1:
        cm, c0, cp = float(cc[my, mx - 1]), float(cc[my, mx]), float(cc[my, mx + 1])
        d = 2.0 * (cm - 2.0 * c0 + cp)
        if abs(d) > 1e-12:
            sdx = float(np.clip((cm - cp) / d, -0.5, 0.5))
    if 0 < my < cc.shape[0] - 1:
        cm, c0, cp = float(cc[my - 1, mx]), float(cc[my, mx]), float(cc[my + 1, mx])
        d = 2.0 * (cm - 2.0 * c0 + cp)
        if abs(d) > 1e-12:
            sdy = float(np.clip((cm - cp) / d, -0.5, 0.5))
    return (du0, dv0), (du0 + sdx, dv0 + sdy)


def _plane_fit_strain(pts_xy: np.ndarray, uv: np.ndarray) -> dict[str, float]:
    A = np.column_stack([np.ones(len(pts_xy)), pts_xy[:, 0], pts_xy[:, 1]])
    cu, _, _, _ = np.linalg.lstsq(A, uv[:, 0], rcond=None)
    cv, _, _, _ = np.linalg.lstsq(A, uv[:, 1], rcond=None)
    return {
        "eps_xx": round(float(cu[1]), 7),
        "eps_yy": round(float(cv[2]), 7),
        "gamma_xy": round(float(cu[2] + cv[1]), 7),
    }


def build_zncc_baselines(workspace: Path) -> tuple[dict, dict]:
    """Run integer-only ZNCC (negative control) and 2D parabolic sub-pixel ZNCC (independent
    alternative positive solver) on workspace assets ONLY."""
    qdoc = json.loads((workspace / "queries.json").read_text(encoding="utf-8"))
    ref = np.asarray(Image.open(workspace / qdoc["reference_image"]), dtype=np.float64)
    gr = qdoc["gauge_region"]
    xs_g = np.arange(gr["x_min"], gr["x_max"] + 1, 20)
    ys_g = np.arange(gr["y_min"], gr["y_max"] + 1, 20)
    pts_g = np.array([[x, y] for y in ys_g for x in xs_g], dtype=np.float64)

    q_by_case: dict[str, list[dict]] = {}
    for q in qdoc["displacement_queries"]:
        q_by_case.setdefault(q["case_id"], []).append(q)

    int_disp, para_disp = {}, {}
    int_strain, para_strain = {}, {}
    for centry in qdoc["cases"]:
        cid = centry["case_id"]
        def_img = np.asarray(Image.open(workspace / centry["deformed_image"]), dtype=np.float64)
        for q in q_by_case[cid]:
            u_i, u_p = _zncc_match_point(ref, def_img, int(q["x_px"]), int(q["y_px"]))
            int_disp[q["query_id"]] = {"u_px": u_i[0], "v_px": u_i[1]}
            para_disp[q["query_id"]] = {"u_px": round(u_p[0], 6), "v_px": round(u_p[1], 6)}

        gi_list, gp_list = [], []
        for x, y in pts_g:
            u_i, u_p = _zncc_match_point(ref, def_img, int(x), int(y))
            gi_list.append(u_i)
            gp_list.append(u_p)
        int_strain[cid] = _plane_fit_strain(pts_g, np.array(gi_list, dtype=np.float64))
        para_strain[cid] = _plane_fit_strain(pts_g, np.array(gp_list, dtype=np.float64))

    int_order = sorted(int_strain.keys(), key=lambda c: abs(int_strain[c]["gamma_xy"]))
    para_order = sorted(para_strain.keys(), key=lambda c: abs(para_strain[c]["gamma_xy"]))
    int_ans = {
        "displacements": int_disp,
        "gauge_strains": int_strain,
        "ascending_load_order": int_order,
    }
    para_ans = {
        "displacements": para_disp,
        "gauge_strains": para_strain,
        "ascending_load_order": para_order,
    }
    return int_ans, para_ans


def run_all_controls() -> dict:
    gt = json.loads(GT_PATH.read_text(encoding="utf-8"))
    exact_gt_answer = {
        "displacements": {
            qid: {"u_px": v["u_px"], "v_px": v["v_px"]} for qid, v in gt["displacements"].items()
        },
        "gauge_strains": copy.deepcopy(gt["gauge_strains"]),
        "ascending_load_order": list(gt["ascending_load_order"]),
    }

    results: dict[str, dict] = {}
    with tempfile.TemporaryDirectory(prefix="vle_dic_ctrl_") as tmp:
        tmp_dir = Path(tmp)
        # Isolated workspace containing ONLY assets (NO gt.json!)
        ws = tmp_dir / "workspace"
        shutil.copytree(ASSETS_DIR, ws)
        assert not (ws / "gt.json").exists()

        # 1. Exact GT -> 1
        p_gt = tmp_dir / "ans_gt.json"
        p_gt.write_text(json.dumps(exact_gt_answer, indent=2), encoding="utf-8")
        r, rep = run_verifier(p_gt, tmp_dir, "exact_gt")
        assert r == 1, f"Exact GT failed: {rep['failures']}"
        results["exact_gt"] = {"expected": 1, "reward": r, "disp_mae_px": rep["metrics"]["disp_mae_euclid_px"]}

        # 2. Independent solution/solve.sh in isolated workspace -> 1
        out_solve = ws / "answer.json"
        env = os.environ.copy()
        env["WORKSPACE"] = str(ws)
        env["OUTPUT"] = str(out_solve)
        env["VLE_PYTHON"] = sys.executable
        t0 = time.perf_counter()
        subprocess.run(["bash", str(SOLVE_SH)], env=env, check=True)
        solve_sec = time.perf_counter() - t0
        assert solve_sec < 30.0, f"Reference solver too slow: {solve_sec:.2f}s >= 30s"
        r, rep = run_verifier(out_solve, tmp_dir, "reference_solver")
        assert r == 1, f"Reference solver failed: {rep['failures']}"
        results["reference_solver"] = {
            "expected": 1,
            "reward": r,
            "runtime_sec": round(solve_sec, 3),
            "metrics": {
                k: rep["metrics"][k]
                for k in (
                    "disp_mae_euclid_px",
                    "disp_rmse_euclid_px",
                    "disp_max_euclid_px",
                    "disp_worst_query_id",
                    "strain_mae_abs",
                    "strain_rmse_abs",
                    "strain_comp_max_abs",
                    "strain_comp_mae_abs",
                    "load_order_exact",
                    "load_order_kendall_tau",
                )
            },
        }

        # 3. Independent alternative sub-pixel ZNCC+parabolic solver -> 1,
        #    AND integer-pixel-only ZNCC matching -> 0
        int_ans, para_ans = build_zncc_baselines(ws)
        p_para = tmp_dir / "ans_zncc_para.json"
        p_para.write_text(json.dumps(para_ans, indent=2), encoding="utf-8")
        r_para, rep_para = run_verifier(p_para, tmp_dir, "alt_zncc_parabolic")
        assert r_para == 1, f"Alternative sub-pixel ZNCC+parabolic solver failed: {rep_para['failures']}"
        results["alt_zncc_parabolic"] = {
            "expected": 1,
            "reward": r_para,
            "disp_mae_px": rep_para["metrics"]["disp_mae_euclid_px"],
            "disp_max_px": rep_para["metrics"]["disp_max_euclid_px"],
            "strain_mae_abs": rep_para["metrics"]["strain_mae_abs"],
        }

        p_int = tmp_dir / "ans_int_only.json"
        p_int.write_text(json.dumps(int_ans, indent=2), encoding="utf-8")
        r_int, rep_int = run_verifier(p_int, tmp_dir, "neg_integer_only")
        assert r_int == 0, f"Negative control integer-only unexpectedly passed!"
        results["neg_integer_only"] = {
            "expected": 0,
            "reward": r_int,
            "disp_mae_px": rep_int["metrics"]["disp_mae_euclid_px"],
            "disp_max_px": rep_int["metrics"]["disp_max_euclid_px"],
            "strain_mae_abs": rep_int["metrics"]["strain_mae_abs"],
            "failures": rep_int["failures"],
        }

        # 4. Negative control: Zero-displacement & zero-strain baseline -> 0
        zero_ans = {
            "displacements": {qid: {"u_px": 0.0, "v_px": 0.0} for qid in exact_gt_answer["displacements"]},
            "gauge_strains": {
                cid: {"eps_xx": 0.0, "eps_yy": 0.0, "gamma_xy": 0.0}
                for cid in exact_gt_answer["gauge_strains"]
            },
            "ascending_load_order": sorted(exact_gt_answer["gauge_strains"].keys()),
        }
        p_zero = tmp_dir / "ans_zero.json"
        p_zero.write_text(json.dumps(zero_ans, indent=2), encoding="utf-8")
        r, rep = run_verifier(p_zero, tmp_dir, "neg_zero_baseline")
        assert r == 0
        results["neg_zero_baseline"] = {"expected": 0, "reward": r, "failures": rep["failures"]}

        # 5. Negative control: Wrong displacement sign (-u, -v) -> 0
        sign_ans = copy.deepcopy(exact_gt_answer)
        for qid in sign_ans["displacements"]:
            sign_ans["displacements"][qid]["u_px"] *= -1.0
            sign_ans["displacements"][qid]["v_px"] *= -1.0
        p_sign = tmp_dir / "ans_wrong_sign.json"
        p_sign.write_text(json.dumps(sign_ans, indent=2), encoding="utf-8")
        r, rep = run_verifier(p_sign, tmp_dir, "neg_wrong_sign")
        assert r == 0
        results["neg_wrong_sign"] = {"expected": 0, "reward": r, "failures": rep["failures"]}

        # 6. Negative control: Tensor shear strain (0.5 * gamma_xy) instead of engineering shear -> 0
        tensor_ans = copy.deepcopy(exact_gt_answer)
        for cid in tensor_ans["gauge_strains"]:
            tensor_ans["gauge_strains"][cid]["gamma_xy"] *= 0.5
        p_tensor = tmp_dir / "ans_tensor_shear.json"
        p_tensor.write_text(json.dumps(tensor_ans, indent=2), encoding="utf-8")
        r, rep = run_verifier(p_tensor, tmp_dir, "neg_tensor_shear")
        assert r == 0
        results["neg_tensor_shear"] = {"expected": 0, "reward": r, "failures": rep["failures"]}

        # 7. Negative control: Slightly out-of-tolerance single-point displacement jitter (+0.25 px) -> 0
        jitter_ans = copy.deepcopy(exact_gt_answer)
        jitter_ans["displacements"]["q01"]["u_px"] += 0.25
        p_jitter = tmp_dir / "ans_disp_jitter.json"
        p_jitter.write_text(json.dumps(jitter_ans, indent=2), encoding="utf-8")
        r, rep = run_verifier(p_jitter, tmp_dir, "neg_disp_oot_jitter")
        assert r == 0
        results["neg_disp_oot_jitter"] = {"expected": 0, "reward": r, "failures": rep["failures"]}

        # 8. Negative control: Slightly out-of-tolerance strain perturbation (+0.0015 on gamma_xy) -> 0
        s_oot = copy.deepcopy(exact_gt_answer)
        s_oot["gauge_strains"]["case_03"]["gamma_xy"] += 0.0015
        p_soot = tmp_dir / "ans_strain_oot.json"
        p_soot.write_text(json.dumps(s_oot, indent=2), encoding="utf-8")
        r, rep = run_verifier(p_soot, tmp_dir, "neg_strain_oot")
        assert r == 0
        results["neg_strain_oot"] = {"expected": 0, "reward": r, "failures": rep["failures"]}

        # 9. Negative control: Swapped adjacent cases in ascending_load_order -> 0
        perm_ans = copy.deepcopy(exact_gt_answer)
        perm_ans["ascending_load_order"][0], perm_ans["ascending_load_order"][1] = (
            perm_ans["ascending_load_order"][1],
            perm_ans["ascending_load_order"][0],
        )
        p_perm = tmp_dir / "ans_permuted_order.json"
        p_perm.write_text(json.dumps(perm_ans, indent=2), encoding="utf-8")
        r, rep = run_verifier(p_perm, tmp_dir, "neg_permuted_order")
        assert r == 0
        results["neg_permuted_order"] = {"expected": 0, "reward": r, "failures": rep["failures"]}

        # 10. Negative control: Duplicate JSON keys -> 0
        raw_gt = json.dumps(exact_gt_answer)
        dup_raw = raw_gt.replace('"q01": {', '"q01": {"u_px": 0.0, "v_px": 0.0}, "q01": {', 1)
        p_dup = tmp_dir / "ans_duplicate_keys.json"
        p_dup.write_text(dup_raw, encoding="utf-8")
        r, rep = run_verifier(p_dup, tmp_dir, "neg_duplicate_keys")
        assert r == 0
        results["neg_duplicate_keys"] = {"expected": 0, "reward": r, "failures": rep["failures"]}

        # 11. Negative control: NaN value in JSON -> 0
        nan_raw = raw_gt.replace(
            f'"u_px": {exact_gt_answer["displacements"]["q01"]["u_px"]}',
            '"u_px": NaN',
            1,
        )
        p_nan = tmp_dir / "ans_nan.json"
        p_nan.write_text(nan_raw, encoding="utf-8")
        r, rep = run_verifier(p_nan, tmp_dir, "neg_nan_value")
        assert r == 0
        results["neg_nan_value"] = {"expected": 0, "reward": r, "failures": rep["failures"]}

        # 12. Negative control: Missing answer file -> 0
        p_missing = tmp_dir / "does_not_exist.json"
        r, rep = run_verifier(p_missing, tmp_dir, "neg_missing_file")
        assert r == 0
        results["neg_missing_file"] = {"expected": 0, "reward": r, "failures": rep["failures"]}

    return results


def main() -> None:
    results = run_all_controls()
    print(json.dumps(results, indent=2))
    print(f"\nALL {len(results)} CONTROL TESTS PASSED!")


if __name__ == "__main__":
    main()
