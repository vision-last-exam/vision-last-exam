#!/usr/bin/env python3
"""Isolated end-to-end & adversarial control verification suite for ind-photometric-normals-001."""

from __future__ import annotations

import json
import math
import os
import shutil
import subprocess
import sys
import tempfile
import time
import cv2
import numpy as np
from scipy.optimize import least_squares

TESTS_DIR = os.path.dirname(os.path.abspath(__file__))
TASK_DIR = os.path.dirname(TESTS_DIR)
ASSETS_DIR = os.path.join(TASK_DIR, "environment", "assets")
SOLVE_SH = os.path.join(TASK_DIR, "solution", "solve.sh")
TEST_SH = os.path.join(TESTS_DIR, "test.sh")
GT_PATH = os.path.join(TESTS_DIR, "gt.json")


def _dihedral(v1: list[float], v2: list[float]) -> float:
    n1 = np.array(v1, dtype=np.float64)
    n2 = np.array(v2, dtype=np.float64)
    n1 /= np.linalg.norm(n1)
    n2 /= np.linalg.norm(n2)
    return round(float(np.degrees(np.arccos(np.clip(float(np.dot(n1, n2)), -1.0, 1.0)))), 4)


def _build_answer_from_normals(normals: dict[str, list[float]], queries: dict) -> dict:
    dihedrals = {}
    for dq in queries["dihedral_queries"]:
        dihedrals[dq["pair_id"]] = _dihedral(normals[dq["query_a"]], normals[dq["query_b"]])
    return {"normals": normals, "dihedral_angles_deg": dihedrals}


def _run_verifier(answer_path: str, tmpdir: str, tag: str) -> tuple[int, dict]:
    reward_path = os.path.join(tmpdir, f"{tag}_reward.txt")
    report_path = os.path.join(tmpdir, f"{tag}_report.json")
    env = os.environ.copy()
    env.update({
        "ANSWER_PATH": answer_path,
        "GT_PATH": GT_PATH,
        "REWARD_PATH": reward_path,
        "REPORT_PATH": report_path,
    })
    res = subprocess.run(["bash", TEST_SH], env=env, capture_output=True, text=True)
    if res.returncode != 0:
        raise RuntimeError(f"test.sh failed ({tag}): stdout={res.stdout} stderr={res.stderr}")
    with open(reward_path, "r", encoding="utf-8") as f:
        reward = int(f.read().strip())
    with open(report_path, "r", encoding="utf-8") as f:
        report = json.load(f)
    return reward, report


def _load_workspace_obs(workspace: str, calibrate: bool = True) -> tuple[dict, dict]:
    """Load query pixel linear RGB arrays and light vectors from an isolated workspace."""
    with open(os.path.join(workspace, "queries.json"), "r", encoding="utf-8") as f:
        queries = json.load(f)
    by_obj: dict[str, list[dict]] = {}
    for q in queries["normal_queries"]:
        by_obj.setdefault(q["object_id"], []).append(q)

    obs: dict[str, tuple[np.ndarray, np.ndarray]] = {}
    for oid, oq in by_obj.items():
        obj_dir = os.path.join(workspace, "objects", oid)
        with open(os.path.join(obj_dir, "lights.json"), "r", encoding="utf-8") as f:
            meta = json.load(f)
        lights = meta["lights"]
        L = np.array([l["direction"] for l in lights], dtype=np.float64)
        L /= np.linalg.norm(L, axis=1, keepdims=True)
        xs = np.array([q["x"] for q in oq], dtype=np.int64)
        ys = np.array([q["y"] for q in oq], dtype=np.int64)
        rgb_mat = np.zeros((len(oq), len(lights), 3), dtype=np.float64)
        for k, linfo in enumerate(lights):
            bgr = cv2.imread(os.path.join(obj_dir, linfo["image"]), cv2.IMREAD_UNCHANGED)
            rgb = bgr[ys, xs, ::-1].astype(np.float64) / 65535.0
            if calibrate:
                rgb = rgb / np.array(linfo["intensity_rgb"], dtype=np.float64)[None, :]
            rgb_mat[:, k, :] = rgb
        for idx, q in enumerate(oq):
            obs[q["query_id"]] = (rgb_mat[idx], L)
    return queries, obs


def _solve_lambertian_l2(obs: dict) -> dict[str, list[float]]:
    out = {}
    for qid, (rgb, L) in obs.items():
        gray = 0.2989 * rgb[:, 0] + 0.5870 * rgb[:, 1] + 0.1140 * rgb[:, 2]
        g = np.linalg.pinv(L) @ gray
        n = g / max(float(np.linalg.norm(g)), 1e-12)
        out[qid] = [round(float(c), 6) for c in n]
    return out


def _solve_trimmed_l2(obs: dict, lo: float = 0.20, hi: float = 0.35) -> dict[str, list[float]]:
    out = {}
    for qid, (rgb, L) in obs.items():
        gray = 0.2989 * rgb[:, 0] + 0.5870 * rgb[:, 1] + 0.1140 * rgb[:, 2]
        k = len(gray)
        idx = np.argsort(gray)[int(round(k * lo)):int(round(k * (1.0 - hi)))]
        g, _, _, _ = np.linalg.lstsq(L[idx], gray[idx], rcond=None)
        n = g / max(float(np.linalg.norm(g)), 1e-12)
        out[qid] = [round(float(c), 6) for c in n]
    return out


def _solve_alt_blinn_phong(obs: dict) -> dict[str, list[float]]:
    """Alternative independent physical BRDF solver (RGB Blinn-Phong + Cauchy) to verify non-overfitting."""
    v = np.array([0.0, 0.0, 1.0], dtype=np.float64)
    out = {}
    for qid, (rgb, L) in obs.items():
        H = L + v[None, :]
        H /= np.linalg.norm(H, axis=1, keepdims=True)
        gray = 0.2989 * rgb[:, 0] + 0.5870 * rgb[:, 1] + 0.1140 * rgb[:, 2]
        yn = rgb / (float(np.median(gray)) + 1e-8)
        k = len(gray)
        idx = np.argsort(gray)[int(round(k * 0.20)):int(round(k * 0.65))]
        g_tr, _, _, _ = np.linalg.lstsq(L[idx], gray[idx], rcond=None)
        n_tr = g_tr / max(float(np.linalg.norm(g_tr)), 1e-12)
        g_l2 = np.linalg.pinv(L) @ gray
        n_l2 = g_l2 / max(float(np.linalg.norm(g_l2)), 1e-12)

        def res_fn(p: np.ndarray) -> np.ndarray:
            th, ph = p[0], p[1]
            rd, rs, exp_s = p[2:5], p[5:8], p[8]
            st = np.sin(th)
            n = np.array([st * np.cos(ph), st * np.sin(ph), np.cos(th)])
            nl = np.maximum(0.0, L @ n)
            nh = np.maximum(0.0, H @ n)
            d = np.power(np.maximum(nh, 1e-6), exp_s)
            pred = nl[:, None] * (rd[None, :] + d[:, None] * rs[None, :])
            return np.concatenate([(pred - yn).ravel(), 0.03 * rs])

        lb = np.array([0.0, -2 * np.pi, 0, 0, 0, 0, 0, 0, 4.0], dtype=float)
        ub = np.array([1.52, 2 * np.pi, 30, 30, 30, 50, 50, 50, 400.0], dtype=float)
        best_cost, best_n = np.inf, n_tr
        for n0 in (n_tr, n_l2):
            th0 = float(np.clip(np.arccos(np.clip(n0[2], -0.999, 0.999)), 0.01, 1.48))
            ph0 = float(np.arctan2(n0[1], n0[0]))
            for rs0, e0 in ((0.05, 60.0), (0.8, 15.0)):
                p0 = np.array([th0, ph0, 1.0, 1.0, 1.0, rs0, rs0, rs0, e0])
                sol = least_squares(res_fn, p0, bounds=(lb, ub), loss="cauchy", f_scale=0.06, max_nfev=200)
                if sol.cost < best_cost:
                    best_cost = float(sol.cost)
                    th, ph = float(sol.x[0]), float(sol.x[1])
                    best_n = np.array([np.sin(th) * np.cos(ph), np.sin(th) * np.sin(ph), np.cos(th)])
        best_n /= np.linalg.norm(best_n)
        out[qid] = [round(float(c), 6) for c in best_n]
    return out


def run_all_controls() -> dict:
    with open(GT_PATH, "r", encoding="utf-8") as f:
        gt = json.load(f)

    summary = {}
    failures = []

    with tempfile.TemporaryDirectory(prefix="vle_ps_ctrl_") as tmp:
        # Isolated workspace containing ONLY environment/assets/
        ws = os.path.join(tmp, "workspace")
        shutil.copytree(ASSETS_DIR, ws)
        assert not os.path.exists(os.path.join(ws, "gt.json"))

        queries, obs_cal = _load_workspace_obs(ws, calibrate=True)
        _, obs_uncal = _load_workspace_obs(ws, calibrate=False)

        def record(name: str, expected: int, got: int, report: dict, extra: dict | None = None) -> None:
            ok = (got == expected)
            entry = {
                "expected_reward": expected,
                "actual_reward": got,
                "passed": ok,
                "metrics": report.get("metrics"),
                "errors": report.get("errors", []),
            }
            if extra:
                entry.update(extra)
            summary[name] = entry
            status = "PASS" if ok else "FAIL"
            m = report.get("metrics") or {}
            m_str = (
                f"mean={m.get('mean_angular_error_deg')}° max={m.get('max_angular_error_deg')}° "
                f"dih_mean={m.get('mean_dihedral_error_deg')}° dih_max={m.get('max_dihedral_error_deg')}°"
                if m else f"errors={report.get('errors', [])[:1]}"
            )
            print(f"[{status}] {name:32s} expected={expected} got={got} | {m_str}")
            if not ok:
                failures.append(name)

        # 1. Exact GT -> 1
        gt_ans_path = os.path.join(tmp, "gt_answer.json")
        with open(gt_ans_path, "w", encoding="utf-8") as f:
            json.dump({"normals": gt["normals"], "dihedral_angles_deg": gt["dihedral_angles_deg"]}, f)
        r, rep = _run_verifier(gt_ans_path, tmp, "exact_gt")
        record("positive_exact_gt", 1, r, rep)

        # 2. Reference solution (solve.sh) in isolated workspace -> 1
        t0 = time.perf_counter()
        env = os.environ.copy()
        env["WORKSPACE"] = ws
        env["OUTPUT"] = os.path.join(ws, "answer.json")
        proc = subprocess.run(["bash", SOLVE_SH], env=env, capture_output=True, text=True)
        solve_sec = round(time.perf_counter() - t0, 3)
        if proc.returncode != 0:
            raise RuntimeError(f"solve.sh failed: stdout={proc.stdout} stderr={proc.stderr}")
        r, rep = _run_verifier(os.path.join(ws, "answer.json"), tmp, "reference_solve_sh")
        record("positive_reference_solve_sh", 1, r, rep, {"runtime_sec": solve_sec, "per_object": rep.get("per_object")})

        # 3. Independent alternative BRDF solver (RGB Blinn-Phong + Cauchy) -> 1
        bp_path = os.path.join(tmp, "alt_blinn_phong.json")
        with open(bp_path, "w", encoding="utf-8") as f:
            json.dump(_build_answer_from_normals(_solve_alt_blinn_phong(obs_cal), queries), f)
        r, rep = _run_verifier(bp_path, tmp, "alt_blinn_phong")
        record("positive_alt_blinn_phong", 1, r, rep)

        # 4. Negative control: Constant front-facing normal [0, 0, 1] -> 0
        const_n = {qid: [0.0, 0.0, 1.0] for qid in gt["normals"]}
        p = os.path.join(tmp, "neg_constant.json")
        with open(p, "w", encoding="utf-8") as f:
            json.dump(_build_answer_from_normals(const_n, queries), f)
        r, rep = _run_verifier(p, tmp, "neg_constant")
        record("neg_constant_front_normal", 0, r, rep)

        # 5. Negative control: Sign-flipped Y normal (wrong +y-down convention) -> 0
        flip_y = {qid: [v[0], -v[1], v[2]] for qid, v in gt["normals"].items()}
        p = os.path.join(tmp, "neg_sign_flip_y.json")
        with open(p, "w", encoding="utf-8") as f:
            json.dump(_build_answer_from_normals(flip_y, queries), f)
        r, rep = _run_verifier(p, tmp, "neg_sign_flip_y")
        record("neg_sign_flipped_y_convention", 0, r, rep)

        # 6. Negative control: Naive Lambertian L2 least-squares (calibrated!) -> 0
        p = os.path.join(tmp, "neg_naive_l2.json")
        with open(p, "w", encoding="utf-8") as f:
            json.dump(_build_answer_from_normals(_solve_lambertian_l2(obs_cal), queries), f)
        r, rep = _run_verifier(p, tmp, "neg_naive_l2")
        record("neg_naive_lambertian_l2", 0, r, rep)

        # 7. Negative control: Uncalibrated Lambertian L2 (ignoring intensity_rgb) -> 0
        p = os.path.join(tmp, "neg_uncal_l2.json")
        with open(p, "w", encoding="utf-8") as f:
            json.dump(_build_answer_from_normals(_solve_lambertian_l2(obs_uncal), queries), f)
        r, rep = _run_verifier(p, tmp, "neg_uncal_l2")
        record("neg_uncalibrated_l2", 0, r, rep)

        # 8. Negative control: Simple Trimmed L2 (20%/35% trim, no specular BRDF) -> 0
        p = os.path.join(tmp, "neg_trimmed_l2.json")
        with open(p, "w", encoding="utf-8") as f:
            json.dump(_build_answer_from_normals(_solve_trimmed_l2(obs_cal), queries), f)
        r, rep = _run_verifier(p, tmp, "neg_trimmed_l2")
        record("neg_trimmed_lambertian_l2", 0, r, rep)

        # 9. Negative control: Permuted query IDs -> 0
        qids_sorted = sorted(gt["normals"].keys())
        rotated_vals = [gt["normals"][k] for k in qids_sorted[1:] + qids_sorted[:1]]
        perm_n = dict(zip(qids_sorted, rotated_vals))
        p = os.path.join(tmp, "neg_permuted.json")
        with open(p, "w", encoding="utf-8") as f:
            json.dump(_build_answer_from_normals(perm_n, queries), f)
        r, rep = _run_verifier(p, tmp, "neg_permuted")
        record("neg_permuted_query_ids", 0, r, rep)

        # 10. Negative control: Non-unit normal vectors (scaled by 2.0) -> 0
        non_unit = {qid: [2.0 * c for c in v] for qid, v in gt["normals"].items()}
        p = os.path.join(tmp, "neg_non_unit.json")
        with open(p, "w", encoding="utf-8") as f:
            json.dump({"normals": non_unit, "dihedral_angles_deg": gt["dihedral_angles_deg"]}, f)
        r, rep = _run_verifier(p, tmp, "neg_non_unit")
        record("neg_non_unit_vectors", 0, r, rep)

        # 11. Negative control: NaN vector entry -> 0
        nan_n = dict(gt["normals"])
        nan_n[qids_sorted[0]] = [float("nan"), 0.0, 1.0]
        p = os.path.join(tmp, "neg_nan.json")
        with open(p, "w", encoding="utf-8") as f:
            json.dump({"normals": nan_n, "dihedral_angles_deg": gt["dihedral_angles_deg"]}, f)
        r, rep = _run_verifier(p, tmp, "neg_nan")
        record("neg_nan_vector", 0, r, rep)

        # 12. Negative control: Duplicate JSON keys -> 0
        p = os.path.join(tmp, "neg_dup_keys.json")
        base_str = json.dumps({"normals": gt["normals"], "dihedral_angles_deg": gt["dihedral_angles_deg"]})
        # Inject duplicate key inside normals object
        first_k = qids_sorted[0]
        dup_str = base_str.replace(
            f'"{first_k}": {json.dumps(gt["normals"][first_k])}',
            f'"{first_k}": [0.0, 0.0, 1.0], "{first_k}": {json.dumps(gt["normals"][first_k])}',
            1,
        )
        with open(p, "w", encoding="utf-8") as f:
            f.write(dup_str)
        r, rep = _run_verifier(p, tmp, "neg_dup_keys")
        record("neg_duplicate_json_keys", 0, r, rep)

        # 13. Negative control: Inconsistent dihedral angle (GT normals + tampered dihedral) -> 0
        bad_dih = dict(gt["dihedral_angles_deg"])
        first_d = sorted(bad_dih.keys())[0]
        bad_dih[first_d] = round((bad_dih[first_d] + 5.0) % 180.0, 4)
        p = os.path.join(tmp, "neg_inconsistent_dihedral.json")
        with open(p, "w", encoding="utf-8") as f:
            json.dump({"normals": gt["normals"], "dihedral_angles_deg": bad_dih}, f)
        r, rep = _run_verifier(p, tmp, "neg_inconsistent_dihedral")
        record("neg_inconsistent_dihedral", 0, r, rep)

        # 14. Negative control: Missing answer file -> 0
        r, rep = _run_verifier(os.path.join(tmp, "does_not_exist.json"), tmp, "neg_missing")
        record("neg_missing_answer_file", 0, r, rep)

    print(f"\nControl Suite Summary: {len(summary) - len(failures)}/{len(summary)} passed.")
    if failures:
        print(f"FAILED CONTROLS: {failures}")
        sys.exit(1)
    return summary


if __name__ == "__main__":
    run_all_controls()
