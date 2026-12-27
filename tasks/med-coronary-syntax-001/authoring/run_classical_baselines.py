#!/usr/bin/env python3
"""Reproducible classical 2D cine CV, rule-based momentum/bolus, and LOPO ML anti-shortcut baselines.

Runs strictly on shipped environment/assets/ (decoded MP4 cine frames + queries.json)
and grades every baseline through tests/evaluate.py.
"""

from __future__ import annotations

import json
import subprocess
import sys
import tempfile
from pathlib import Path

import cv2
import numpy as np
import scipy.ndimage as ndi
from skimage.filters import frangi
from sklearn.ensemble import ExtraTreesClassifier, GradientBoostingClassifier, RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import LeaveOneGroupOut
from sklearn.neural_network import MLPClassifier
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

TASK_DIR = Path(__file__).resolve().parent.parent
ASSETS_DIR = TASK_DIR / "environment" / "assets"
GT_PATH = TASK_DIR / "tests" / "gt.json"
EVAL_PATH = TASK_DIR / "tests" / "evaluate.py"
OUT_JSON = TASK_DIR / "authoring" / "classical_baselines.json"

CLASSES = ["LAD", "DIAG", "LCX", "OM", "RCA_main", "PDA", "PLB"]
CLS_TO_ID = {c: i for i, c in enumerate(CLASSES)}


def decode_mp4(path: Path) -> np.ndarray:
    cap = cv2.VideoCapture(str(path))
    frs = []
    while True:
        ok, fr = cap.read()
        if not ok:
            break
        frs.append(cv2.cvtColor(fr, cv2.COLOR_BGR2GRAY))
    cap.release()
    return np.stack(frs, axis=0)


def grade_prediction(pred_dict: dict) -> dict:
    with tempfile.TemporaryDirectory() as td:
        td_p = Path(td)
        p_p, r_p, rep_p = td_p / "answer.json", td_p / "reward.txt", td_p / "report.json"
        p_p.write_text(json.dumps(pred_dict, indent=2), encoding="utf-8")
        subprocess.run(
            [sys.executable, str(EVAL_PATH), "--gt", str(GT_PATH), "--pred", str(p_p), "--reward", str(r_p), "--report", str(rep_p)],
            check=True,
            capture_output=True,
        )
        return json.loads(rep_p.read_text(encoding="utf-8"))


def main() -> int:
    queries = json.loads((ASSETS_DIR / "queries.json").read_text(encoding="utf-8"))
    gt = json.loads(GT_PATH.read_text(encoding="utf-8"))

    preds: dict[str, dict] = {
        "blind_majority_LAD": {"clips": {}},
        "rule_dsa_bolus_carm_geometry": {"clips": {}},
        "rule_2d_frangi_momentum_hierarchy": {"clips": {}},
        "rule_3d_carm_projection_blind": {"clips": {}},
        "rule_3d_carm_projection_oracle_side": {"clips": {}},
        "rule_oracle_side_geometry_caliber": {"clips": {}},
    }
    all_rows = []

    for cid, spec in sorted(queries["clips"].items()):
        frames = decode_mp4(ASSETS_DIR / spec["video_path"])
        T, H, W = frames.shape
        kf = int(spec["query_frame"])
        p_ang = float(spec["c_arm"]["primary_angle_deg"])
        s_ang = float(spec["c_arm"]["secondary_angle_deg"])
        px_mm = float(spec["c_arm"]["imager_pixel_spacing_mm"])

        bg_est = np.percentile(frames, 95, axis=0).astype(np.float32)
        dsa_t = np.clip(bg_est[None, :, :] - frames.astype(np.float32), 0, 255)
        dsa = dsa_t[kf]
        dsa_norm = dsa / max(float(np.percentile(dsa, 99.5)), 1.0)
        v2d = frangi(dsa_norm, sigmas=(1.0, 2.0, 3.5, 5.0), black_ridges=False)
        v_mask = (dsa >= 14.0) & (v2d >= np.percentile(v2d, 85))
        v_edt = ndi.distance_transform_edt(v_mask)

        # Estimate bolus origin (catheter ostium) purely from early wash-in frames
        energy = dsa_t.mean(axis=(1, 2))
        onset = int(np.argmax(energy > 0.15 * max(float(energy.max()), 1.0)))
        early = dsa_t[min(onset + 1, kf)]
        eb_pts = np.argwhere(early >= np.percentile(early, 99.2))
        orig_y, orig_x = (float(np.median(eb_pts[:, 0])), float(np.median(eb_pts[:, 1]))) if len(eb_pts) else (H / 4, W / 4)

        gy = ndi.gaussian_filter(dsa_norm, sigma=2.0, order=(1, 0))
        gx = ndi.gaussian_filter(dsa_norm, sigma=2.0, order=(0, 1))
        jyy = ndi.gaussian_filter(gy * gy, sigma=3.0)
        jxx = ndi.gaussian_filter(gx * gx, sigma=3.0)
        jyx = ndi.gaussian_filter(gy * gx, sigma=3.0)

        # Blind LCA vs RCA guess from spatial spread of vesselness (LCA fans wider in 2D)
        v_pts = np.argwhere(v_mask)
        spread = float(np.std(v_pts[:, 1]) * np.std(v_pts[:, 0])) if len(v_pts) > 50 else 0.0
        est_lca = (spread > 5500.0) or (s_ang < -12.0)
        true_lca = any(v in ("LAD", "DIAG", "LCX", "OM") for v in gt["clips"][cid].values())

        probes = [(p["probe_id"], int(p["y"]), int(p["x"])) for p in spec["probes"]]
        preds["blind_majority_LAD"]["clips"][cid] = {pid: "LAD" for pid, *_ in probes}

        clip_rows = []
        for pid, py, px in probes:
            t_prof = dsa_t[:, max(0, py - 2) : py + 3, max(0, px - 2) : px + 3].mean(axis=(1, 2))
            peak_val = float(t_prof.max())
            peak_t = float(np.argmax(t_prof)) / max(T - 1, 1)
            arr_idx = int(np.argmax(t_prof >= 0.45 * peak_val)) if peak_val > 5 else kf
            arr_rel = float(arr_idx - onset) / max(kf - onset, 1)
            theta = 0.5 * np.arctan2(2 * float(jyx[py, px]), float(jxx[py, px] - jyy[py, px])) + np.pi / 2.0
            dy_o, dx_o = (py - orig_y) / H, (px - orig_x) / W
            dist_o = float(np.hypot(dy_o, dx_o))
            ang_o = float(np.arctan2(dy_o, dx_o))
            win_t = frames[max(0, kf - 3) : min(T, kf + 4), max(0, py - 4) : py + 5, max(0, px - 4) : px + 5]
            motion_std = float(win_t.std(axis=0).mean())

            # 2D forward-momentum trace length toward bolus origin
            pos = np.array([float(py), float(px)])
            d = np.array([orig_y - py, orig_x - px], dtype=np.float64)
            d /= max(float(np.linalg.norm(d)), 1e-6)
            max_w_along = float(v_edt[py, px])
            turn_sum = 0.0
            for _ in range(45):
                nxt = pos + 4.0 * d
                ny, nx = int(round(nxt[0])), int(round(nxt[1]))
                if not (4 <= ny < H - 4 and 4 <= nx < W - 4):
                    break
                patch_v = dsa_norm[ny - 3 : ny + 4, nx - 3 : nx + 4]
                by, bx = np.unravel_index(np.argmax(patch_v), patch_v.shape)
                new_pos = np.array([float(ny - 3 + by), float(nx - 3 + bx)])
                step = new_pos - pos
                sn = float(np.linalg.norm(step))
                if sn < 0.5:
                    break
                u = step / sn
                turn_sum += 1.0 - max(min(float(np.dot(u, d)), 1.0), -1.0)
                d = 0.65 * d + 0.35 * u
                d /= max(float(np.linalg.norm(d)), 1e-6)
                pos = new_pos
                max_w_along = max(max_w_along, float(v_edt[int(pos[0]), int(pos[1])]))
                if np.hypot(pos[0] - orig_y, pos[1] - orig_x) < 20.0:
                    break

            clip_rows.append({
                "cid": cid, "pid": pid, "true_lca": true_lca,
                "y_lbl": CLS_TO_ID[gt["clips"][cid][pid]],
                "x_rel": px / W, "y_rel": py / H, "p_ang": p_ang, "s_ang": s_ang, "px_mm": px_mm,
                "dx_o": dx_o, "dy_o": dy_o, "dist_o": dist_o, "sin_o": float(np.sin(ang_o)), "cos_o": float(np.cos(ang_o)),
                "dsa_val": float(dsa[py, px]), "peak_val": peak_val, "peak_t": peak_t, "arr_rel": arr_rel,
                "v2d": float(v2d[py, px]), "v_width": float(v_edt[py, px]),
                "cos2t": float(np.cos(2 * theta)), "sin2t": float(np.sin(2 * theta)),
                "motion_std": motion_std, "max_w_along": max_w_along, "turn_sum": turn_sum,
            })

        for fk in ("x_rel", "y_rel", "dist_o", "dsa_val", "arr_rel", "v_width", "turn_sum"):
            vs = np.array([r[fk] for r in clip_rows])
            mu, sd = float(vs.mean()), max(float(vs.std()), 1e-6)
            for r in clip_rows:
                r[fk + "_z"] = float((r[fk] - mu) / sd)
        all_rows.extend(clip_rows)

        # Rule-based classical CV heuristics (strictly zero-GT):
        r_bolus, r_mom, r_3d_blind, r_3d_ora, r_ora_side = {}, {}, {}, {}, {}
        med_y = float(np.median([r["y_rel"] for r in clip_rows]))
        med_w = float(np.median([r["v_width"] for r in clip_rows]))
        med_d = float(np.median([r["dist_o"] for r in clip_rows]))

        # First-principles 3D DICOM C-arm projection of canonical epicardial groove axes:
        # Anterior (LAD) vs Posterior/Left-AV (LCX) projected onto (u_right, v_down) detector plane
        pr, sr = np.deg2rad(p_ang), np.deg2rad(s_ang)
        # Canonical 3D vectors in patient (L, P, S) frame: LAD ~(0.5, -0.8, -0.3), LCX ~(0.8, 0.5, -0.3)
        def proj_2d(v3):
            x_l, y_p, z_s = v3
            u = x_l * np.cos(pr) + y_p * np.sin(pr)
            v = -(-x_l * np.sin(pr) * np.sin(sr) + y_p * np.cos(pr) * np.sin(sr) + z_s * np.cos(sr))
            nrm = max(float(np.hypot(u, v)), 1e-6)
            return np.array([u / nrm, v / nrm])

        u_lad = proj_2d((0.45, -0.82, -0.35))
        u_lcx = proj_2d((0.78, 0.52, -0.35))
        # Blind side guess combining vesselness spread + caudal angle + ostium location
        est_lca_3d = (spread > 5200.0) or (s_ang < -10.0) or (p_ang < -15.0)

        def assign_by_rules(r, is_lca, use_mom=False):
            if is_lca:
                upper = r["y_rel"] <= med_y
                thick = (r["v_width"] >= med_w) if not use_mom else (r["v_width"] >= med_w and r["turn_sum_z"] <= 0.2)
                if upper:
                    return "LAD" if thick else "DIAG"
                return "LCX" if thick else "OM"
            else:
                if r["dist_o"] <= med_d or r["arr_rel_z"] < -0.2:
                    return "RCA_main"
                return "PDA" if r["y_rel"] >= med_y else "PLB"

        def assign_3d_carm(r, is_lca):
            vec = np.array([r["dx_o"], r["dy_o"]])
            vec /= max(float(np.linalg.norm(vec)), 1e-6)
            thick = r["v_width"] >= med_w or r["dsa_val_z"] >= 0.1
            if is_lca:
                if float(np.dot(vec, u_lad)) >= float(np.dot(vec, u_lcx)):
                    return "LAD" if thick else "DIAG"
                return "LCX" if thick else "OM"
            else:
                if r["dist_o"] <= med_d or r["arr_rel_z"] < -0.25:
                    return "RCA_main"
                return "PDA" if r["y_rel"] >= med_y else "PLB"

        for r in clip_rows:
            r_bolus[r["pid"]] = assign_by_rules(r, est_lca, use_mom=False)
            r_mom[r["pid"]] = assign_by_rules(r, est_lca, use_mom=True)
            r_3d_blind[r["pid"]] = assign_3d_carm(r, est_lca_3d)
            r_3d_ora[r["pid"]] = assign_3d_carm(r, true_lca)
            r_ora_side[r["pid"]] = assign_by_rules(r, true_lca, use_mom=True)

        preds["rule_dsa_bolus_carm_geometry"]["clips"][cid] = r_bolus
        preds["rule_2d_frangi_momentum_hierarchy"]["clips"][cid] = r_mom
        preds["rule_3d_carm_projection_blind"]["clips"][cid] = r_3d_blind
        preds["rule_3d_carm_projection_oracle_side"]["clips"][cid] = r_3d_ora
        preds["rule_oracle_side_geometry_caliber"]["clips"][cid] = r_ora_side

    # LOPO tabular ML classifiers across ALL 28 engineered cine CV features
    y = np.array([r["y_lbl"] for r in all_rows])
    groups = np.array([r["cid"] for r in all_rows])
    logo = LeaveOneGroupOut()

    feat_sets = {
        "lopo_xy_carm": ["x_rel", "y_rel", "x_rel_z", "y_rel_z", "p_ang", "s_ang"],
        "lopo_all_28d_cv": [
            "x_rel", "y_rel", "x_rel_z", "y_rel_z", "p_ang", "s_ang", "px_mm",
            "dx_o", "dy_o", "dist_o", "dist_o_z", "sin_o", "cos_o",
            "dsa_val", "dsa_val_z", "peak_val", "peak_t", "arr_rel", "arr_rel_z",
            "v2d", "v_width", "v_width_z", "cos2t", "sin2t", "motion_std",
            "max_w_along", "turn_sum", "turn_sum_z",
        ],
    }

    for ftag, cols in feat_sets.items():
        X = np.array([[r[c] for c in cols] for r in all_rows])
        for mtag, clf in [
            ("logreg", make_pipeline(StandardScaler(), LogisticRegression(max_iter=2000))),
            ("rf", RandomForestClassifier(n_estimators=300, max_depth=6, random_state=42)),
            ("extratrees", ExtraTreesClassifier(n_estimators=300, max_depth=6, random_state=42)),
            ("gbdt", GradientBoostingClassifier(max_depth=3, n_estimators=80, random_state=42)),
            ("mlp", make_pipeline(StandardScaler(), MLPClassifier(hidden_layer_sizes=(64, 32), max_iter=1500, random_state=42))),
        ]:
            yp = np.zeros_like(y)
            for tr, te in logo.split(X, y, groups):
                clf.fit(X[tr], y[tr])
                yp[te] = clf.predict(X[te])
            pred_ml = {"clips": {c: {} for c in sorted(queries["clips"])}}
            for r, pr in zip(all_rows, yp):
                pred_ml["clips"][r["cid"]][r["pid"]] = CLASSES[int(pr)]
            preds[f"{ftag}_{mtag}"] = pred_ml

    # Oracle LCA/RCA side-known LOPO RF & GBDT upper bound
    cols_all = feat_sets["lopo_all_28d_cv"]
    for mtag, clf in [
        ("oracle_side_lopo_rf", RandomForestClassifier(n_estimators=300, max_depth=6, random_state=42)),
        ("oracle_side_lopo_gbdt", GradientBoostingClassifier(max_depth=3, n_estimators=80, random_state=42)),
    ]:
        pred_ml = {"clips": {c: {} for c in sorted(queries["clips"])}}
        for sd_flag in (True, False):
            sub = [r for r in all_rows if r["true_lca"] is sd_flag]
            Xs = np.array([[r[c] for c in cols_all] for r in sub])
            ys = np.array([r["y_lbl"] for r in sub])
            gs = np.array([r["cid"] for r in sub])
            yps = np.zeros_like(ys)
            for tr, te in logo.split(Xs, ys, gs):
                clf.fit(Xs[tr], ys[tr])
                yps[te] = clf.predict(Xs[te])
            for r, pr in zip(sub, yps):
                pred_ml["clips"][r["cid"]][r["pid"]] = CLASSES[int(pr)]
        preds[mtag] = pred_ml

    results = {}
    print("=== OFFICIAL SHIPPED-MP4 CARDIAG CLASSICAL CV & ML BASELINE RESULTS ===")
    for mkey, pred_dict in preds.items():
        rep = grade_prediction(pred_dict)
        acc = round(100.0 * rep["correct_probes"] / rep["total_probes"], 1)
        results[mkey] = {
            "reward": rep["reward"],
            "correct_probes": rep["correct_probes"],
            "total_probes": rep["total_probes"],
            "accuracy_pct": acc,
            "perfect_clips": rep["perfect_clips"],
            "total_clips": rep["total_clips"],
            "per_clip": {c: f"{v['correct']}/{v['total']}" for c, v in sorted(rep["per_clip"].items())},
        }
        print(
            f"  {mkey:36s}: {rep['correct_probes']:2d}/{rep['total_probes']} "
            f"({acc:5.1f}%) | clips={rep['perfect_clips']:2d}/{rep['total_clips']} | reward={rep['reward']}"
        )

    OUT_JSON.write_text(json.dumps(results, indent=2) + "\n", encoding="utf-8")
    print(f"Wrote {OUT_JSON}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
