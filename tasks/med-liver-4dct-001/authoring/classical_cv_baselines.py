#!/usr/bin/env python3
"""Adversarial 0-image, classical CV, entropy-hybrid, 3D registration, and LOPO-ML audit.

Runs 27 independent attacks directly on the finalized 16 lossless PNG bi-level
3D axial strips in `environment/assets/cases/` and grades every prediction
through the official `tests/evaluate.py` verifier:
  - 5 zero-image / prior / PNG-filesize / Monte Carlo (10,000 draws) baselines
  - 9 global intensity, contrast, Shannon-entropy, sharpness (Laplacian/Sobel), & FFT attacks
  - 4 domain-specific CV attacks (spine-annular aorta, bone-excluded p99.5,
    hybrid Shannon-entropy + bone-excluded p99.5, blind aorta + 3D registration diff)
  - 4 oracle-phase ablations isolating SO(2) anatomical lobe bottlenecks
    (upright DoG, 3D reg diff, constant right, constant left)
  - 5 leave-one-patient-out (LOPO) supervised tabular ML attacks over all 22 features
    including Shannon entropy & bone-excluded p99.5 (RF, LogReg, RBF SVM, KNN, GBDT)

Every attack must achieve `reward = 0`.
"""

from __future__ import annotations

import json
import sys
import tempfile
from pathlib import Path
from typing import Any

import cv2
import numpy as np
from scipy.optimize import linear_sum_assignment
from scipy.stats import kurtosis, skew
from sklearn.calibration import CalibratedClassifierCV
from sklearn.ensemble import GradientBoostingClassifier, RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.neighbors import KNeighborsClassifier
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.svm import SVC

TASK_DIR = Path(__file__).resolve().parents[1]
ASSETS_DIR = TASK_DIR / "environment" / "assets" / "cases"
GT_PATH = TASK_DIR / "tests" / "gt.json"
sys.path.insert(0, str(TASK_DIR / "tests"))

from evaluate import REQUIRED_PHASES, evaluate

VIEWS: list[str] = ["A", "B", "C", "D"]


def load_view_stack(png_path: Path) -> np.ndarray:
    """Split a 768x384 bi-level strip into a (2, 384, 384) uint8 stack."""
    im = cv2.imread(str(png_path), cv2.IMREAD_GRAYSCALE)
    if im is None or im.shape != (384, 768):
        raise RuntimeError(f"Unexpected PNG shape for {png_path}: {None if im is None else im.shape}")
    return np.stack([im[:, 0:384], im[:, 384:768]], axis=0)


def extract_view_features(vol: np.ndarray) -> dict[str, float]:
    """Extract 22 intensity, entropy, texture, spectral, and spine-aorta features."""
    nf, h, w = vol.shape
    bp = vol[vol > 5].astype(np.float32)
    qs = np.percentile(bp, [10, 25, 50, 75, 90, 95, 98, 99, 99.5])

    hist = np.bincount(vol[vol > 5], minlength=256).astype(np.float64)
    probs = hist[hist > 0] / max(1.0, float(hist.sum()))
    shannon_ent = float(-(probs * np.log2(probs)).sum())

    lap_vals: list[float] = []
    sob_vals: list[float] = []
    hf_vals: list[float] = []
    aorta_vals: list[float] = []
    bright_cc_vals: list[float] = []
    nb_p995_vals: list[float] = []

    yy, xx = np.ogrid[:h, :w]
    rad = np.hypot(xx - w // 2, yy - h // 2)

    for k in range(nf):
        sl = vol[k]
        slf = sl.astype(np.float32)
        m = sl > 10
        if int(m.sum()) < 300:
            continue
        lap_vals.append(float(cv2.Laplacian(slf, cv2.CV_32F)[m].var()))
        gx = cv2.Sobel(slf, cv2.CV_32F, 1, 0, ksize=3)
        gy = cv2.Sobel(slf, cv2.CV_32F, 0, 1, ksize=3)
        sob_vals.append(float(np.mean(np.hypot(gx[m], gy[m]))))
        fft_p = np.abs(np.fft.fftshift(np.fft.fft2(slf))) ** 2
        hf_vals.append(float(fft_p[rad > 60.0].sum() / (fft_p.sum() + 1e-9)))

        bpk = sl[m]
        thr_bone = float(np.percentile(bpk, 97.5))
        bone = cv2.morphologyEx(
            (sl >= thr_bone).astype(np.uint8), cv2.MORPH_CLOSE, np.ones((7, 7), np.uint8)
        )
        nlab, _, stats, cents = cv2.connectedComponentsWithStats(bone)
        best_area, best_c = 0, None
        for lab in range(1, nlab):
            area = int(stats[lab, cv2.CC_STAT_AREA])
            cx, cy = float(cents[lab][0]), float(cents[lab][1])
            if area > best_area and np.hypot(cx - w / 2.0, cy - h / 2.0) < 130.0:
                best_area, best_c = area, (cx, cy)
        if best_c is not None:
            sm = cv2.GaussianBlur(slf, (11, 11), 3.0)
            dist = np.hypot(xx - best_c[0], yy - best_c[1])
            ann = (dist >= 24.0) & (dist <= 60.0) & m & (bone == 0)
            if int(ann.sum()) > 50:
                aorta_vals.append(float(np.percentile(sm[ann], 96) - np.median(bpk)))

        non_bone = m & (bone == 0)
        if int(non_bone.sum()) > 200:
            vnb = slf[non_bone]
            bright_cc_vals.append(float(np.percentile(vnb, 99) - np.median(vnb)))
            nb_p995_vals.append(float(np.percentile(vnb, 99.5) - np.percentile(vnb, 50)))

    return {
        "mean": float(bp.mean()),
        "std": float(bp.std()),
        "skew": float(skew(bp)),
        "kurtosis": float(kurtosis(bp)),
        "shannon_ent": shannon_ent,
        "p10": float(qs[0]),
        "p25": float(qs[1]),
        "p50": float(qs[2]),
        "p75": float(qs[3]),
        "p90": float(qs[4]),
        "p95": float(qs[5]),
        "p98": float(qs[6]),
        "p99": float(qs[7]),
        "p995": float(qs[8]),
        "hi_frac": float((bp > 180.0).mean()),
        "body_frac": float((vol > 10).mean()),
        "lap_var": float(np.mean(lap_vals)) if lap_vals else 0.0,
        "sobel": float(np.mean(sob_vals)) if sob_vals else 0.0,
        "fft_hf": float(np.mean(hf_vals)) if hf_vals else 0.0,
        "aorta_score": float(np.mean(aorta_vals)) if aorta_vals else 0.0,
        "bright_nonbone": float(np.mean(bright_cc_vals)) if bright_cc_vals else 0.0,
        "nb_p995_p50": float(np.mean(nb_p995_vals)) if nb_p995_vals else 0.0,
    }


def _estimate_upright_angle(vol: np.ndarray) -> float:
    """Classical spine-to-body-centroid angle detector to rotate spine to bottom (y > cy)."""
    angles: list[float] = []
    for k in range(vol.shape[0]):
        sl = vol[k]
        m = (sl > 10).astype(np.uint8)
        if int(m.sum()) < 2000:
            continue
        ys, xs = np.where(m > 0)
        bx, by = float(xs.mean()), float(ys.mean())
        thr = float(np.percentile(sl[m > 0], 98.0))
        bone = cv2.morphologyEx(
            (sl >= thr).astype(np.uint8), cv2.MORPH_CLOSE, np.ones((7, 7), np.uint8)
        )
        nlab, _, stats, cents = cv2.connectedComponentsWithStats(bone)
        best_a, best_c = 0, None
        for lab in range(1, nlab):
            area = int(stats[lab, cv2.CC_STAT_AREA])
            cx, cy = float(cents[lab][0]), float(cents[lab][1])
            if area > best_a and np.hypot(cx - bx, cy - by) < 120.0:
                best_a, best_c = area, (cx, cy)
        if best_c is not None:
            dx, dy = best_c[0] - bx, best_c[1] - by
            angles.append(float(np.degrees(np.arctan2(dy, dx)) - 90.0))
    if not angles:
        return 0.0
    rad = np.radians(angles)
    return float(np.degrees(np.arctan2(np.mean(np.sin(rad)), np.mean(np.cos(rad)))))


def _rotate_img(img: np.ndarray, angle_deg: float) -> np.ndarray:
    h, w = img.shape
    mat = cv2.getRotationMatrix2D((w / 2.0, h / 2.0), angle_deg, 1.0)
    return cv2.warpAffine(img, mat, (w, h), flags=cv2.INTER_LINEAR)


def _classical_dog_lobe(vol: np.ndarray) -> str:
    """Classical spine-upright + Difference-of-Gaussians focal hypoattenuation detector on panel 0."""
    ang = _estimate_upright_angle(vol)
    sl = _rotate_img(vol[0], ang).astype(np.float32)
    m = (sl > 35.0) & (sl < 210.0)
    m_er = cv2.erode(m.astype(np.uint8), np.ones((19, 19), np.uint8)) > 0
    roi = np.zeros_like(m_er)
    roi[45:235, 45:305] = True
    mask_use = m_er & roi
    if int(mask_use.sum()) < 50:
        return "right"
    dog = cv2.GaussianBlur(sl, (0, 0), 14.0) - cv2.GaussianBlur(sl, (0, 0), 4.0)
    dog[~mask_use] = -1e9
    _, ix = divmod(int(np.argmax(dog)), 384)
    return "right" if ix < 192 else "left"


def _classical_3d_reg_diff_lobe(vol_art: np.ndarray, vol_pv: np.ndarray) -> str:
    """Coarse-to-fine SO(2) registration (arterial -> portal_venous) + washout difference peak on panel 0."""
    ang_pv = _estimate_upright_angle(vol_pv)
    up_pv = _rotate_img(vol_pv[0], ang_pv).astype(np.float32)
    h, w = up_pv.shape

    ref_ds = cv2.resize(up_pv, (96, 96))
    src_ds = cv2.resize(vol_art[0].astype(np.float32), (96, 96))
    best_a, best_c = 0.0, -1e9
    for deg in range(0, 360, 4):
        mat = cv2.getRotationMatrix2D((48.0, 48.0), float(deg), 1.0)
        rot = cv2.warpAffine(src_ds, mat, (96, 96))
        c = float(np.corrcoef(ref_ds.ravel(), rot.ravel())[0, 1])
        if c > best_c:
            best_c, best_a = c, float(deg)
    for deg_f in np.linspace(best_a - 4.0, best_a + 4.0, 17):
        mat = cv2.getRotationMatrix2D((48.0, 48.0), float(deg_f), 1.0)
        rot = cv2.warpAffine(src_ds, mat, (96, 96))
        c = float(np.corrcoef(ref_ds.ravel(), rot.ravel())[0, 1])
        if c > best_c:
            best_c, best_a = c, float(deg_f)

    a_sl = _rotate_img(vol_art[0], best_a).astype(np.float32)
    valid = (a_sl > 35.0) & (up_pv > 35.0) & (a_sl < 220.0) & (up_pv < 220.0)
    valid = cv2.erode(valid.astype(np.uint8), np.ones((15, 15), np.uint8)) > 0
    roi = np.zeros((h, w), dtype=bool)
    roi[45:235, 45:305] = True
    mask_use = valid & roi
    if int(mask_use.sum()) < 50:
        return "right"
    a_n = (a_sl - float(np.median(a_sl[mask_use]))) / (float(np.std(a_sl[mask_use])) + 1e-6)
    p_n = (up_pv - float(np.median(up_pv[mask_use]))) / (float(np.std(up_pv[mask_use])) + 1e-6)
    diff = cv2.GaussianBlur(a_n - p_n, (0, 0), 7.0)
    diff[~mask_use] = -1e9
    _, ix = divmod(int(np.argmax(diff)), w)
    return "right" if ix < 192 else "left"


def _hybrid_entropy_phase_order(case_feats: dict[str, dict[str, float]]) -> dict[str, str]:
    """Adversarial hybrid: arterial = argmax(nb_p995_p50); rest ranked by shannon_ent -> [nc, del, pv]."""
    art = max(VIEWS, key=lambda v: case_feats[v]["nb_p995_p50"])
    rem = [v for v in VIEWS if v != art]
    rem_sorted = sorted(rem, key=lambda v: case_feats[v]["shannon_ent"])
    return {
        "non_contrast": rem_sorted[0],
        "arterial": art,
        "portal_venous": rem_sorted[2],
        "delayed": rem_sorted[1],
    }


def grade_prediction(pred: dict[str, Any]) -> dict[str, Any]:
    with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False) as tf:
        json.dump(pred, tf)
        tpath = Path(tf.name)
    try:
        return evaluate(tpath, GT_PATH)
    finally:
        tpath.unlink(missing_ok=True)


def rank_to_order(scores: dict[str, float], phase_rank_order: list[str]) -> dict[str, str]:
    sorted_views = [v for v, _ in sorted(scores.items(), key=lambda kv: kv[1])]
    return {ph: sorted_views[i] for i, ph in enumerate(phase_rank_order)}


def main() -> int:
    gt = json.loads(GT_PATH.read_text(encoding="utf-8"))["cases"]
    case_ids = sorted(gt.keys())

    stacks: dict[str, dict[str, np.ndarray]] = {}
    feats: dict[str, dict[str, dict[str, float]]] = {}
    sizes: dict[str, dict[str, int]] = {}
    for cid in case_ids:
        stacks[cid], feats[cid], sizes[cid] = {}, {}, {}
        for v in VIEWS:
            p = ASSETS_DIR / cid / f"view_{v}.png"
            st = load_view_stack(p)
            stacks[cid][v] = st
            feats[cid][v] = extract_view_features(st)
            sizes[cid][v] = p.stat().st_size

    feat_keys = list(feats[case_ids[0]]["A"].keys())
    results: list[dict[str, Any]] = []

    def record(name: str, family: str, pred: dict[str, Any]) -> None:
        rep = grade_prediction(pred)
        results.append(
            {
                "attack": name,
                "family": family,
                "reward": rep["reward"],
                "cases_passed": rep["cases_passed"],
                "cases_total": rep["cases_total"],
                "phase_exact_cases": rep["phase_exact_cases"],
                "phase_slots_correct": rep["phase_slots_correct"],
                "phase_slots_total": rep["phase_slots_total"],
                "lobe_correct": rep["lobe_correct"],
            }
        )
        print(
            f"[{family:15s}] {name:38s} | reward={rep['reward']} | "
            f"cases={rep['cases_passed']}/{rep['cases_total']} | "
            f"phase={rep['phase_exact_cases']}/{rep['cases_total']} "
            f"({rep['phase_slots_correct']:2d}/{rep['phase_slots_total']}="
            f"{100.0 * rep['phase_slots_correct'] / rep['phase_slots_total']:5.1f}%) | "
            f"lobe={rep['lobe_correct']}/{rep['cases_total']}"
        )

    # 1. Zero-image & container/filesize attacks
    record(
        "zero_image_constant_right",
        "0-image",
        {
            "cases": {
                cid: {
                    "phase_order": dict(zip(REQUIRED_PHASES, VIEWS, strict=True)),
                    "lesion_lobe": "right",
                }
                for cid in case_ids
            }
        },
    )
    record(
        "zero_image_constant_left",
        "0-image",
        {
            "cases": {
                cid: {
                    "phase_order": dict(zip(REQUIRED_PHASES, VIEWS, strict=True)),
                    "lesion_lobe": "left",
                }
                for cid in case_ids
            }
        },
    )
    record(
        "zero_image_png_filesize_desc",
        "0-image",
        {
            "cases": {
                cid: {
                    "phase_order": rank_to_order(
                        {v: -float(sizes[cid][v]) for v in VIEWS},
                        ["arterial", "portal_venous", "delayed", "non_contrast"],
                    ),
                    "lesion_lobe": "right",
                }
                for cid in case_ids
            }
        },
    )
    record(
        "zero_image_png_filesize_asc",
        "0-image",
        {
            "cases": {
                cid: {
                    "phase_order": rank_to_order(
                        {v: float(sizes[cid][v]) for v in VIEWS},
                        ["non_contrast", "delayed", "portal_venous", "arterial"],
                    ),
                    "lesion_lobe": "left",
                }
                for cid in case_ids
            }
        },
    )

    rng = np.random.default_rng(42)
    mc_passes = 0
    mc_slot_acc: list[int] = []
    for _ in range(10000):
        all_ok = True
        slots = 0
        for cid in case_ids:
            perm = [str(v) for v in rng.permutation(VIEWS)]
            po = dict(zip(REQUIRED_PHASES, perm, strict=True))
            gt_po = gt[cid]["phase_order"]
            s_ok = sum(1 for ph in REQUIRED_PHASES if po[ph] == gt_po[ph])
            slots += s_ok
            lobe = "left" if int(rng.integers(0, 2)) == 0 else "right"
            if not (s_ok == 4 and lobe == gt[cid]["lesion_lobe"]):
                all_ok = False
        mc_passes += int(all_ok)
        mc_slot_acc.append(slots)
    results.append(
        {
            "attack": "zero_image_random_mc_10000",
            "family": "0-image",
            "reward": 1 if mc_passes > 0 else 0,
            "mc_passes_of_10000": mc_passes,
            "avg_phase_slots": round(float(np.mean(mc_slot_acc)), 3),
        }
    )
    print(
        f"[{'0-image':15s}] {'zero_image_random_mc_10000':38s} | reward={int(mc_passes > 0)} | "
        f"{mc_passes}/10000 passes | avg_slots={np.mean(mc_slot_acc):.2f}/{len(case_ids) * 4}"
    )

    # 2. Global intensity, Shannon entropy, sharpness & spectral rankers + DoG lobe
    stat_specs = [
        ("global_mean_ranker", "mean", ["non_contrast", "delayed", "portal_venous", "arterial"]),
        ("global_p50_median_ranker", "p50", ["non_contrast", "delayed", "portal_venous", "arterial"]),
        ("global_p95_ranker", "p95", ["non_contrast", "delayed", "portal_venous", "arterial"]),
        ("global_p99_ranker", "p99", ["non_contrast", "delayed", "portal_venous", "arterial"]),
        ("global_std_contrast_ranker", "std", ["non_contrast", "delayed", "portal_venous", "arterial"]),
        ("shannon_entropy_ranker", "shannon_ent", ["non_contrast", "delayed", "portal_venous", "arterial"]),
        ("laplacian_sharpness_ranker", "lap_var", ["non_contrast", "delayed", "portal_venous", "arterial"]),
        ("sobel_gradient_ranker", "sobel", ["non_contrast", "delayed", "portal_venous", "arterial"]),
        ("fft_highfreq_ranker", "fft_hf", ["non_contrast", "delayed", "portal_venous", "arterial"]),
    ]
    for name, fkey, order_lbls in stat_specs:
        pred_cases: dict[str, Any] = {}
        for cid in case_ids:
            po = rank_to_order({v: feats[cid][v][fkey] for v in VIEWS}, order_lbls)
            lobe = _classical_dog_lobe(stacks[cid][po["portal_venous"]])
            pred_cases[cid] = {"phase_order": po, "lesion_lobe": lobe}
        record(name, "global-stat", {"cases": pred_cases})

    # 3. Domain-specific CV attacks (including blind-review hybrid Shannon-entropy + nb_p99.5)
    for name, fkey in [
        ("spine_annular_aorta_detector", "aorta_score"),
        ("bright_nonbone_p995_ranker", "nb_p995_p50"),
    ]:
        pred_cases = {}
        for cid in case_ids:
            po = rank_to_order(
                {v: feats[cid][v][fkey] for v in VIEWS},
                ["non_contrast", "delayed", "portal_venous", "arterial"],
            )
            lobe = _classical_dog_lobe(stacks[cid][po["portal_venous"]])
            pred_cases[cid] = {"phase_order": po, "lesion_lobe": lobe}
        record(name, "domain-cv", {"cases": pred_cases})

    pred_hybrid_ent: dict[str, Any] = {}
    for cid in case_ids:
        po = _hybrid_entropy_phase_order(feats[cid])
        lobe = _classical_3d_reg_diff_lobe(stacks[cid][po["arterial"]], stacks[cid][po["portal_venous"]])
        pred_hybrid_ent[cid] = {"phase_order": po, "lesion_lobe": lobe}
    record("hybrid_shannon_ent_plus_nb_p995", "domain-cv", {"cases": pred_hybrid_ent})

    pred_blind_3d: dict[str, Any] = {}
    for cid in case_ids:
        po = rank_to_order(
            {v: feats[cid][v]["aorta_score"] for v in VIEWS},
            ["non_contrast", "delayed", "portal_venous", "arterial"],
        )
        lobe = _classical_3d_reg_diff_lobe(stacks[cid][po["arterial"]], stacks[cid][po["portal_venous"]])
        pred_blind_3d[cid] = {"phase_order": po, "lesion_lobe": lobe}
    record("blind_aorta_plus_3d_reg_diff", "domain-cv", {"cases": pred_blind_3d})

    # 4. Oracle-phase ablations isolating SO(2) anatomical lobe bottleneck
    pred_ora_dog: dict[str, Any] = {}
    pred_ora_3d: dict[str, Any] = {}
    pred_ora_right: dict[str, Any] = {}
    pred_ora_left: dict[str, Any] = {}
    for cid in case_ids:
        gt_po = gt[cid]["phase_order"]
        pv_stack = stacks[cid][gt_po["portal_venous"]]
        pred_ora_dog[cid] = {"phase_order": gt_po, "lesion_lobe": _classical_dog_lobe(pv_stack)}
        pred_ora_3d[cid] = {
            "phase_order": gt_po,
            "lesion_lobe": _classical_3d_reg_diff_lobe(stacks[cid][gt_po["arterial"]], pv_stack),
        }
        pred_ora_right[cid] = {"phase_order": gt_po, "lesion_lobe": "right"}
        pred_ora_left[cid] = {"phase_order": gt_po, "lesion_lobe": "left"}
    record("oracle_phase_plus_upright_dog_lobe", "lobe-cv", {"cases": pred_ora_dog})
    record("oracle_phase_plus_3d_reg_diff_lobe", "lobe-cv", {"cases": pred_ora_3d})
    record("oracle_phase_plus_const_right", "lobe-prior", {"cases": pred_ora_right})
    record("oracle_phase_plus_const_left", "lobe-prior", {"cases": pred_ora_left})

    # 5. Leave-One-Patient-Out (LOPO) supervised tabular ML attacks (all 22 features)
    x_rows: list[list[float]] = []
    y_rows: list[int] = []
    g_rows: list[str] = []
    v_rows: list[str] = []
    for cid in case_ids:
        inv_po = {v: ph for ph, v in gt[cid]["phase_order"].items()}
        mat = np.array([[feats[cid][v][k] for k in feat_keys] for v in VIEWS], dtype=np.float64)
        mu = mat.mean(axis=0)
        sd = mat.std(axis=0) + 1e-6
        zmat = (mat - mu) / sd
        for i_v, v in enumerate(VIEWS):
            x_rows.append(zmat[i_v].tolist())
            y_rows.append(REQUIRED_PHASES.index(inv_po[v]))
            g_rows.append(cid)
            v_rows.append(v)

    x_all = np.array(x_rows, dtype=np.float64)
    y_all = np.array(y_rows, dtype=np.int64)
    g_arr = np.array(g_rows)

    ml_models: list[tuple[str, Any]] = [
        ("lopo_ml_random_forest", RandomForestClassifier(n_estimators=200, random_state=0)),
        ("lopo_ml_logistic_regression", make_pipeline(StandardScaler(), LogisticRegression(max_iter=1000))),
        ("lopo_ml_rbf_svm", make_pipeline(StandardScaler(), CalibratedClassifierCV(SVC(), cv=3, ensemble=False))),
        ("lopo_ml_knn_k5", make_pipeline(StandardScaler(), KNeighborsClassifier(n_neighbors=5))),
        ("lopo_ml_gradient_boosting", GradientBoostingClassifier(random_state=0)),
    ]
    for name, clf in ml_models:
        pred_cases = {}
        for cid in case_ids:
            tr = g_arr != cid
            te = g_arr == cid
            clf.fit(x_all[tr], y_all[tr])
            probs = clf.predict_proba(x_all[te])
            r_ind, c_ind = linear_sum_assignment(-np.log(np.clip(probs, 1e-6, 1.0)))
            te_views = [v_rows[i] for i in np.where(te)[0]]
            po = {REQUIRED_PHASES[int(c)]: te_views[int(r)] for r, c in zip(r_ind, c_ind, strict=True)}
            lobe = _classical_3d_reg_diff_lobe(stacks[cid][po["arterial"]], stacks[cid][po["portal_venous"]])
            pred_cases[cid] = {"phase_order": po, "lesion_lobe": lobe}
        record(name, "lopo-tabular-ml", {"cases": pred_cases})

    out_path = TASK_DIR / "authoring" / "baseline_report.json"
    out_path.write_text(json.dumps({"attacks": results}, indent=2) + "\n", encoding="utf-8")

    passed_any = [r for r in results if r["reward"] == 1]
    print(f"\nSUMMARY: {len(passed_any)}/{len(results)} attacks passed | saved {out_path}")
    return 1 if passed_any else 0


if __name__ == "__main__":
    raise SystemExit(main())
