#!/usr/bin/env python3
"""
Comprehensive 32-baseline classical CV, ultrasound-physics, bitstream/file-size forensics,
two-stage motion pipelines, unsupervised clustering, and supervised leave-one-out (LOO) ML
audit run directly on the shipped dual-view MP4 files in environment/assets/cases/.
Graded strictly via tests/evaluate.py.
"""
from __future__ import annotations

import itertools
import json
import os
import subprocess
import sys
import tempfile
import warnings
from pathlib import Path

sys.dont_write_bytecode = True
warnings.filterwarnings("ignore")

import cv2
import numpy as np
from scipy import ndimage, stats
from skimage.feature import graycomatrix, graycoprops, hog, local_binary_pattern
from sklearn.cluster import AgglomerativeClustering, KMeans
from sklearn.decomposition import PCA
from sklearn.discriminant_analysis import LinearDiscriminantAnalysis
from sklearn.ensemble import ExtraTreesClassifier, GradientBoostingClassifier, RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.mixture import GaussianMixture
from sklearn.naive_bayes import GaussianNB
from sklearn.neighbors import KNeighborsClassifier
from sklearn.neural_network import MLPClassifier
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.svm import SVC

TASK_DIR = Path(__file__).resolve().parents[1]
ASSETS_DIR = TASK_DIR / "environment" / "assets"
GT_PATH = TASK_DIR / "tests" / "gt.json"
OUT_JSON = Path(__file__).resolve().parent / "classical_baselines.json"

sys.path.insert(0, str(TASK_DIR / "tests"))
from evaluate import evaluate  # noqa: E402

STATES = ["fasted", "clear_fluid", "solid_meal"]


def read_dual_panels(mp4_path: Path, n_frames: int = 12) -> tuple[np.ndarray, np.ndarray]:
    cap = cv2.VideoCapture(str(mp4_path))
    total = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    idxs = np.linspace(0, max(0, total - 1), n_frames).astype(int)
    lefts, rights = [], []
    for idx in idxs:
        cap.set(cv2.CAP_PROP_POS_FRAMES, int(idx))
        ok, fr = cap.read()
        if ok:
            gray = cv2.cvtColor(fr, cv2.COLOR_BGR2GRAY)
            w = gray.shape[1] // 2
            lefts.append(gray[:, :w])
            rights.append(gray[:, w:])
    cap.release()
    return np.stack(lefts, axis=0), np.stack(rights, axis=0)


def to_polar(mean_im: np.ndarray, med_im: np.ndarray, std_im: np.ndarray, sector: np.ndarray):
    ys, xs = np.where(sector)
    ymin, ymax = int(ys.min()), int(ys.max())
    left_pts, right_pts = [], []
    for y in range(ymin + 8, ymin + int(0.65 * (ymax - ymin)), 3):
        row_x = np.where(sector[y])[0]
        if len(row_x) > 10:
            left_pts.append((y, row_x[0]))
            right_pts.append((y, row_x[-1]))
    ly, lx = zip(*left_pts)
    ry, rx = zip(*right_pts)
    ml, bl = np.polyfit(ly, lx, 1)
    mr, br = np.polyfit(ry, rx, 1)
    y_apex = (br - bl) / (ml - mr + 1e-6)
    x_apex = ml * y_apex + bl
    r_all = np.hypot(ys - y_apex, xs - x_apex)
    th_all = np.arctan2(xs - x_apex, ys - y_apex)
    rs = np.linspace(np.percentile(r_all, 1), np.percentile(r_all, 99), 64)
    ths = np.linspace(np.percentile(th_all, 2), np.percentile(th_all, 98), 64)
    R, TH = np.meshgrid(rs, ths, indexing="ij")
    mx = (x_apex + R * np.sin(TH)).astype(np.float32)
    my = (y_apex + R * np.cos(TH)).astype(np.float32)
    return (
        cv2.remap(mean_im, mx, my, cv2.INTER_LINEAR),
        cv2.remap(med_im, mx, my, cv2.INTER_LINEAR),
        cv2.remap(std_im, mx, my, cv2.INTER_LINEAR),
    )


def extract_panel_features(frames: np.ndarray) -> dict[str, np.ndarray | float]:
    F = np.stack([cv2.resize(f, (224, 184), interpolation=cv2.INTER_AREA) for f in frames], axis=0).astype(np.float32)
    T = F.shape[0]
    mean_im = F.mean(axis=0)
    med_im = np.median(F, axis=0)
    std_im = F.std(axis=0)
    sector = F.max(axis=0) > 3.0
    p_mean, p_med, p_std = to_polar(mean_im, med_im, std_im, sector)

    # 1. Polar acoustic shadow + posterior acoustic enhancement physics
    peak_r = np.argmax(p_med[6:36, :], axis=0) + 6
    peak_v = np.max(p_med[6:36, :], axis=0)
    below_means = np.array([p_med[min(60, pr + 6):63, c].mean() for c, pr in enumerate(peak_r)])
    deep_means = p_med[40:63, :].mean(axis=0)
    sh_strict = (peak_v > 70) & (below_means < 12)
    sh_med = (peak_v > 55) & (below_means < 18)
    Ls, ns = ndimage.label(sh_strict)
    max_sh_w = float(max([(Ls == i).sum() for i in range(1, ns + 1)], default=0)) / 64.0
    Ls2, ns2 = ndimage.label(sh_med)
    max_sh_w2 = float(max([(Ls2 == i).sum() for i in range(1, ns2 + 1)], default=0)) / 64.0

    ant = p_med[8:36, 12:60]
    Lf, nf = ndimage.label(ant < 22)
    best_fluid_score, best_fluid_area, best_enhance = 0.0, 0.0, 0.0
    for i in range(1, nf + 1):
        ry, rx = np.where(Lf == i)
        area = len(ry)
        if area < 12:
            continue
        r_bot = int(ry.max()) + 8
        c0, c1 = int(rx.min()) + 12, int(rx.max()) + 13
        if r_bot + 14 < 64:
            post_echo = float(p_med[r_bot + 2:min(64, r_bot + 18), c0:c1].mean())
            in_echo = float(ant[ry, rx].mean())
            enh = post_echo - in_echo
            sc = (area / 100.0) * max(0.0, enh / 40.0)
            if sc > best_fluid_score:
                best_fluid_score, best_fluid_area, best_enhance = sc, float(area) / ant.size, enh

    phys = np.array([
        float(sh_strict.mean()), max_sh_w, float(sh_med.mean()), max_sh_w2,
        float(below_means.mean()), float(np.percentile(below_means, 20)), float(deep_means.mean()),
        float((deep_means < 10).mean()), float((deep_means < 18).mean()),
        float((peak_v - below_means).mean()), float(np.percentile(peak_v - below_means, 85)),
        best_fluid_score, best_fluid_area, best_enhance,
        float(p_med[38:62, 12:60].mean()), float(p_med[12:36, 12:60].mean()),
        float(p_med[38:62, 12:60].mean() / (p_med[12:36, 12:60].mean() + 1.0)),
    ], dtype=np.float64)

    # 2. Polar grid + global histogram
    p_grid_m = p_med.reshape(8, 8, 4, 16).mean(axis=(1, 3)).ravel()
    p_grid_s = p_std.reshape(8, 8, 4, 16).mean(axis=(1, 3)).ravel()
    vals = mean_im[sector]
    glob = np.array(
        [float(vals.mean()), float(vals.std()), float(stats.skew(vals)), float(stats.kurtosis(vals))]
        + [float(q) for q in np.percentile(vals, [5, 15, 30, 50, 70, 85, 95])],
        dtype=np.float64,
    )

    # 3. Speckle texture (GLCM, LBP, 2D-FFT, HOG)
    pu8 = np.clip(p_med, 0, 255).astype(np.uint8)
    glcm = graycomatrix(pu8 // 16, distances=[1, 3], angles=[0, np.pi / 2], levels=16, symmetric=True, normed=True)
    tex = np.array([float(graycoprops(glcm, pr).mean()) for pr in ["contrast", "homogeneity", "energy", "correlation"]])
    lbp = local_binary_pattern(pu8, P=8, R=2, method="uniform")
    lbp_hist, _ = np.histogram(lbp.ravel(), bins=10, range=(0, 10), density=True)
    fft_mag = np.log1p(np.abs(np.fft.fftshift(np.fft.fft2(p_med - p_med.mean()))))
    fy, fx = np.ogrid[:64, :64]
    frad = np.hypot(fy - 32, fx - 32)
    fft_f = np.array([float(fft_mag[(frad >= r0) & (frad < r1)].mean()) for r0, r1 in [(1, 4), (4, 8), (8, 14), (14, 22), (22, 32)]])
    hog_f = hog(pu8, orientations=6, pixels_per_cell=(16, 16), cells_per_block=(2, 2), feature_vector=True)

    # 4. Temporal peristalsis / microbubble motion (frame diff + Farneback optical flow)
    diffs = np.abs(np.diff(F, axis=0))
    mags = []
    for t in range(min(5, T - 1)):
        fl = cv2.calcOpticalFlowFarneback(F[t].astype(np.uint8), F[t + 1].astype(np.uint8), None, 0.5, 2, 13, 2, 5, 1.1, 0)
        mags.append(float(np.hypot(fl[..., 0], fl[..., 1])[sector].mean()))
    mot = np.array([
        float(diffs[:, sector].mean()), float(np.percentile(diffs[:, sector], 90)),
        float(p_std.mean()), float(np.percentile(p_std, 90)), float(np.mean(mags)), float(np.std(mags)),
    ])

    return {
        "phys": phys,
        "tex": np.concatenate([glob, tex, lbp_hist, fft_f]),
        "mot": mot,
        "hog": hog_f.astype(np.float64),
        "full": np.concatenate([phys, p_grid_m, p_grid_s, glob, tex, lbp_hist, fft_f, mot]),
        "shadow_score": max_sh_w * 2.0 + float(sh_strict.mean()) + max_sh_w2 - float(deep_means.mean()) / 80.0,
        "fluid_score": best_fluid_score + best_fluid_area * 3.0,
        "mean_intensity": float(vals.mean()),
        "deep_intensity": float(deep_means.mean()),
        "pstd_ant": float(p_std[8:36, 12:60].mean()),
        "cart_ant_std": float(frames.astype(np.float32).std(axis=0)[45:190, 170:340].mean()),
        "frame_entropy": float(stats.entropy(np.histogram(med_im[sector], bins=32, range=(0, 255))[0] + 1e-9)),
    }


def extract_bitstream_features(mp4_path: Path) -> np.ndarray:
    """Extract 12 ffprobe per-frame packet-size statistics (non-visual bitstream attack)."""
    out = subprocess.check_output(
        [
            "ffprobe", "-v", "error", "-select_streams", "v:0",
            "-show_entries", "packet=size", "-of", "csv=p=0", str(mp4_path),
        ],
        text=True,
    )
    pkts = np.array([int(x) for x in out.strip().splitlines() if x.strip()], dtype=np.float64)
    return np.array([
        float(mp4_path.stat().st_size),
        float(pkts[0]),
        float(pkts.mean()),
        float(pkts.std()),
        float(pkts.min()),
        float(pkts.max()),
        float(np.percentile(pkts, 10)),
        float(np.percentile(pkts, 25)),
        float(np.percentile(pkts, 50)),
        float(np.percentile(pkts, 75)),
        float(np.percentile(pkts, 90)),
        float(pkts[1:].mean()) if len(pkts) > 1 else float(pkts[0]),
    ], dtype=np.float64)


def grade_predictions(case_ids: list[str], pred_labels: list[str]) -> tuple[int, dict]:
    payload = {"cases": {cid: lbl for cid, lbl in zip(case_ids, pred_labels)}}
    with tempfile.TemporaryDirectory() as tmp:
        p = Path(tmp) / "answer.json"
        p.write_text(json.dumps(payload), encoding="utf-8")
        return evaluate(GT_PATH, p)


def best_cluster_labels(y_true: np.ndarray, cluster_ids: np.ndarray) -> list[str]:
    """Upper-bound cluster evaluation via oracle 3! permutation mapping."""
    best_acc = -1
    best_mapped = None
    for perm in itertools.permutations([0, 1, 2]):
        mapped = np.array([perm[c] for c in cluster_ids])
        acc = int((mapped == y_true).sum())
        if acc > best_acc:
            best_acc = acc
            best_mapped = mapped
    return [STATES[i] for i in best_mapped]


def main() -> int:
    gt_data = json.loads(GT_PATH.read_text(encoding="utf-8"))
    case_ids = sorted(gt_data["cases"].keys())
    y = np.array([STATES.index(gt_data["cases"][cid]) for cid in case_ids])
    N = len(case_ids)

    raw_feats = []
    file_sizes = []
    bitstream_feats = []
    for cid in case_ids:
        mp4 = ASSETS_DIR / "cases" / f"{cid}.mp4"
        file_sizes.append(mp4.stat().st_size)
        bitstream_feats.append(extract_bitstream_features(mp4))
        l_fr, r_fr = read_dual_panels(mp4, n_frames=12)
        p1 = extract_panel_features(l_fr)
        p2 = extract_panel_features(r_fr)
        raw_feats.append((p1, p2))

    X_size = np.array(file_sizes, dtype=np.float64).reshape(-1, 1)
    X_bit = np.stack(bitstream_feats)
    X_phys = np.stack([np.concatenate([p1["phys"], p2["phys"], p2["phys"] - p1["phys"]]) for p1, p2 in raw_feats])
    X_tex = np.stack([np.concatenate([p1["tex"], p2["tex"], p2["tex"] - p1["tex"]]) for p1, p2 in raw_feats])
    X_mot = np.stack([np.concatenate([p1["mot"], p2["mot"], p2["mot"] - p1["mot"]]) for p1, p2 in raw_feats])
    X_full = np.stack([np.concatenate([p1["full"], p2["full"], p2["full"] - p1["full"]]) for p1, p2 in raw_feats])
    X_all = np.stack([np.concatenate([p1["full"], p2["full"], p2["full"] - p1["full"], p1["hog"], p2["hog"]]) for p1, p2 in raw_feats])

    results = []

    def record(name: str, category: str, pred_labels: list[str], note: str = ""):
        reward, rep = grade_predictions(case_ids, pred_labels)
        entry = {
            "baseline": name,
            "category": category,
            "correct": rep["correct_cases"],
            "total": rep["total_cases"],
            "accuracy": round(rep["accuracy"], 4),
            "reward": reward,
            "note": note,
        }
        results.append(entry)
        print(f"{name:44s} | {category:18s} | {rep['correct_cases']:2d}/{rep['total_cases']} ({100*rep['accuracy']:5.1f}%) | reward={reward}")

    # --- Group A: Blind Prior / Metadata / Non-Visual Shortcuts (5) ---
    record("01_blind_majority_clear_fluid", "blind_prior", ["clear_fluid"] * N)
    record("02_blind_all_fasted", "blind_prior", ["fasted"] * N)
    record("03_blind_all_solid_meal", "blind_prior", ["solid_meal"] * N)
    record("04_blind_cyclic_pattern", "blind_prior", [STATES[i % 3] for i in range(N)])
    rng = np.random.default_rng(42)
    record("05_blind_uniform_random", "blind_prior", [STATES[i] for i in rng.integers(0, 3, size=N)])

    # --- Group B: File-Size & Domain Ultrasound Physics Heuristics (5) ---
    # 06: File-size LOO linear classifier
    preds_sz = []
    for i in range(N):
        m = np.arange(N) != i
        clf = make_pipeline(StandardScaler(), LogisticRegression(max_iter=500))
        clf.fit(X_size[m], y[m])
        preds_sz.append(STATES[int(clf.predict(X_size[i:i + 1])[0])])
    record("06_cbr_filesize_loo_logreg", "metadata_shortcut", preds_sz, f"byte range [{min(file_sizes)}, {max(file_sizes)}]")

    # 07: Blind Polar Shadow + Fluid Enhancement Heuristic
    sh = np.array([p2["shadow_score"] + 0.5 * p1["shadow_score"] for p1, p2 in raw_feats])
    fl = np.array([p2["fluid_score"] for p1, p2 in raw_feats])
    pq = np.zeros(N, dtype=int)
    s3m = sh >= np.percentile(sh, 66.7)
    pq[s3m] = 2
    rem = np.where(~s3m)[0]
    pq[rem[fl[rem] >= np.median(fl[rem])]] = 1
    record("07_blind_polar_shadow_fluid_physics", "ultrasound_physics", [STATES[i] for i in pq])

    # 08: Blind Deep-Intensity Attenuation Ranking
    di = np.array([p2["deep_intensity"] for _, p2 in raw_feats])
    pdi = np.zeros(N, dtype=int)
    pdi[di <= np.percentile(di, 33.3)] = 2
    pdi[di >= np.percentile(di, 66.7)] = 1
    record("08_blind_deep_shadow_quantile", "ultrasound_physics", [STATES[i] for i in pdi])

    # 09: Blind Mean-Intensity Quantile
    mi = np.array([p2["mean_intensity"] for _, p2 in raw_feats])
    pmi = np.zeros(N, dtype=int)
    pmi[mi <= np.percentile(mi, 33.3)] = 2
    pmi[mi >= np.percentile(mi, 66.7)] = 1
    record("09_blind_mean_intensity_quantile", "ultrasound_physics", [STATES[i] for i in pmi])

    # 10: Blind RLD-minus-Supine Fluid Gain Heuristic
    fg = np.array([p2["fluid_score"] - p1["fluid_score"] for p1, p2 in raw_feats])
    pfg = np.zeros(N, dtype=int)
    pfg[sh >= np.percentile(sh, 66.7)] = 2
    rem2 = np.where(pfg != 2)[0]
    pfg[rem2[fg[rem2] >= np.median(fg[rem2])]] = 1
    record("10_blind_rld_supine_fluid_shift", "ultrasound_physics", [STATES[i] for i in pfg])

    # --- Group C: Unsupervised Clustering (Oracle 3! Permutation Upper Bound) (5) ---
    for idx_c, (cname, X_mat, algo) in enumerate([
        ("11_unsupervised_kmeans_polar_physics", X_phys, lambda Xp: KMeans(n_clusters=3, n_init=20, random_state=42).fit_predict(Xp)),
        ("12_unsupervised_kmeans_full_features", X_full, lambda Xp: KMeans(n_clusters=3, n_init=20, random_state=42).fit_predict(Xp)),
        ("13_unsupervised_agglom_full_features", X_full, lambda Xp: AgglomerativeClustering(n_clusters=3).fit_predict(Xp)),
        ("14_unsupervised_gmm_polar_physics", X_phys, lambda Xp: GaussianMixture(n_components=3, n_init=10, reg_covar=1e-2, random_state=42).fit_predict(Xp)),
        ("15_unsupervised_kmeans_super_hog", X_all, lambda Xp: KMeans(n_clusters=3, n_init=20, random_state=42).fit_predict(Xp)),
    ]):
        Xs = StandardScaler().fit_transform(X_mat)
        Xp = PCA(n_components=min(8, N - 3), random_state=42).fit_transform(Xs)
        cids = algo(Xp)
        record(cname, "unsupervised_ub", best_cluster_labels(y, cids), "oracle 3! label permutation upper bound")

    # --- Group D: Supervised Leave-One-Out (LOO) ML Attacks Across Feature Families (10) ---
    loo_specs = [
        ("16_loo_logreg_polar_physics", X_phys, make_pipeline(StandardScaler(), LogisticRegression(max_iter=2000, C=0.3))),
        ("17_loo_rf_polar_physics", X_phys, RandomForestClassifier(n_estimators=250, max_depth=6, random_state=42)),
        ("18_loo_gnb_polar_physics", X_phys, make_pipeline(StandardScaler(), GaussianNB())),
        ("19_loo_rbfsvm_speckle_texture", X_tex, make_pipeline(StandardScaler(), SVC(kernel="rbf", C=1.5))),
        ("20_loo_rf_optical_flow_motion", X_mot, RandomForestClassifier(n_estimators=250, max_depth=6, random_state=42)),
        ("21_loo_logreg_full_paired", X_full, make_pipeline(StandardScaler(), LogisticRegression(max_iter=2000, C=0.3))),
        ("22_loo_rbfsvm_full_paired", X_full, make_pipeline(StandardScaler(), SVC(kernel="rbf", C=1.5))),
        ("23_loo_rf_full_paired", X_full, RandomForestClassifier(n_estimators=250, max_depth=6, random_state=42)),
        ("24_loo_gbdt_super_all_hog", X_all, GradientBoostingClassifier(n_estimators=100, max_depth=3, random_state=42)),
        ("25_loo_extratrees_super_all_hog", X_all, ExtraTreesClassifier(n_estimators=250, max_depth=6, random_state=42)),
        ("26_loo_mlp_full_paired", X_full, make_pipeline(StandardScaler(), MLPClassifier(hidden_layer_sizes=(64, 32), max_iter=500, random_state=42))),
        ("27_loo_pca_lda_super_all_hog", X_all, make_pipeline(StandardScaler(), PCA(n_components=8, random_state=42), LinearDiscriminantAnalysis())),
        ("28_loo_knn5_full_paired", X_full, make_pipeline(StandardScaler(), KNeighborsClassifier(n_neighbors=5))),
    ]
    for bname, X_mat, clf in loo_specs:
        preds = []
        for i in range(N):
            m = np.arange(N) != i
            clf.fit(X_mat[m], y[m])
            preds.append(STATES[int(clf.predict(X_mat[i:i + 1])[0])])
        record(bname, "supervised_loo_ml", preds)

    # --- Group E: Bitstream Packet-Size Forensics & Two-Stage Motion Attacks (4) ---
    # 29: LOO GBDT on 12 ffprobe packet-size statistics (constant under all-intra 1-frame-VBV CBR)
    preds_bit = []
    for i in range(N):
        m = np.arange(N) != i
        clf = GradientBoostingClassifier(n_estimators=50, max_depth=2, random_state=42)
        clf.fit(X_bit[m], y[m])
        preds_bit.append(STATES[int(clf.predict(X_bit[i:i + 1])[0])])
    record("29_bitstream_pkt_size_loo_gbdt", "bitstream_forensics", preds_bit,
           f"unique_bytes={len(set(file_sizes))}, unique_pkt_std={len(set(np.round(X_bit[:,3], 3)))}")

    # Helper for 2-stage unsupervised KMeans(2) -> KMeans(2) pipeline (lower s1 -> solid, higher s2 -> clear_fluid)
    def run_two_stage(s1_vals: np.ndarray, s2_vals: np.ndarray, low_is_solid: bool = True) -> list[str]:
        if np.std(s1_vals) < 1e-9:
            # Degenerate constant Stage-1 signal cannot isolate solid_meal; fallback to 1D KMeans on s2 only
            c = KMeans(n_clusters=2, n_init=20, random_state=42).fit_predict(s2_vals.reshape(-1, 1))
            hi = int(np.argmax([s2_vals[c == k].mean() for k in (0, 1)]))
            return ["clear_fluid" if ci == hi else "fasted" for ci in c]
        c1 = KMeans(n_clusters=2, n_init=20, random_state=42).fit_predict(s1_vals.reshape(-1, 1))
        m0, m1 = s1_vals[c1 == 0].mean(), s1_vals[c1 == 1].mean()
        solid_c = (0 if m0 < m1 else 1) if low_is_solid else (0 if m0 > m1 else 1)
        out_lbls = ["solid_meal" if ci == solid_c else "" for ci in c1]
        rem_idx = np.where(c1 != solid_c)[0]
        if len(rem_idx) >= 2:
            c2 = KMeans(n_clusters=2, n_init=20, random_state=42).fit_predict(s2_vals[rem_idx].reshape(-1, 1))
            hi2 = int(np.argmax([s2_vals[rem_idx][c2 == k].mean() for k in (0, 1)]))
            for idx_r, ci2 in zip(rem_idx, c2):
                out_lbls[idx_r] = "clear_fluid" if ci2 == hi2 else "fasted"
        else:
            for idx_r in rem_idx:
                out_lbls[idx_r] = "fasted"
        return out_lbls

    r_cart_std = np.array([p2["cart_ant_std"] for _, p2 in raw_feats])
    r_pstd_ant = np.array([p2["pstd_ant"] for _, p2 in raw_feats])
    r_ent = np.array([p2["frame_entropy"] for _, p2 in raw_feats])
    record("30_bitstream_pkt_std_plus_rld_motion_2stage", "two_stage_attack",
           run_two_stage(X_bit[:, 3], r_cart_std, low_is_solid=True),
           "reproduces inter-frame CBR bitstream + Cartesian ant_std attack (neutralized by all-intra CBR)")
    record("31_pixel_shadow_plus_rld_cart_std_2stage", "two_stage_attack",
           run_two_stage(sh, r_cart_std, low_is_solid=False),
           "pure pixel polar-shadow KMeans(2) + RLD Cartesian ant_std KMeans(2)")
    record("32_pixel_entropy_plus_polar_std_2stage", "two_stage_attack",
           run_two_stage(r_ent, r_pstd_ant, low_is_solid=True),
           "pure pixel frame-entropy KMeans(2) + RLD polar anterior temporal-std KMeans(2)")

    summary = {
        "task_id": "med-gastric-pocus-001",
        "num_baselines": len(results),
        "num_passing_reward_1": sum(r["reward"] for r in results),
        "max_accuracy": max(r["accuracy"] for r in results),
        "max_correct": max(r["correct"] for r in results),
        "total_cases": N,
        "baselines": results,
    }
    OUT_JSON.write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    print(f"\nSUMMARY: {summary['num_baselines']} baselines tested | "
          f"reward=1 count: {summary['num_passing_reward_1']} | "
          f"max accuracy: {summary['max_correct']}/{N} ({100*summary['max_accuracy']:.1f}%)")
    assert summary["num_passing_reward_1"] == 0, "A classical baseline solved the task!"
    return 0


if __name__ == "__main__":
    sys.exit(main())
