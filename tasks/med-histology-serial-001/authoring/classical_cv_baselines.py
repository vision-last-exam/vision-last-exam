#!/usr/bin/env python3
"""Comprehensive 50-attack classical CV, corrected cross-stain Beer-Lambert
deconvolution (Ruifrok HER-H & skimage HED-H vs IHC inverse-red / blue-excess /
K-means / Otsu / DoG nuclei, plus symmetric InvRed & ODRed), 144-orientation
all-shift dense registration (jointly outputting ihc_id, chirality, and ccw_deg),
keypoint matching, mutual-information, texture/tabular ML, and 0-image metadata
red-team benchmark for med-histology-serial-001.

Every attack writes a schema-valid /workspace/answer.json and is graded by
tests/evaluate.py under the exact task rule (5/5 exact bijection + chirality +
ccw_deg within +-30.0 deg).
"""

from __future__ import annotations

import json
import subprocess
import sys
import tempfile
from collections.abc import Callable
from pathlib import Path

import cv2
import numpy as np
from PIL import Image
from scipy.optimize import linear_sum_assignment
from sklearn.linear_model import LogisticRegression
from sklearn.neighbors import NearestNeighbors
from sklearn.preprocessing import StandardScaler

TASK_DIR = Path(__file__).resolve().parent.parent
ASSETS_DIR = TASK_DIR / "environment" / "assets"
GT_PATH = TASK_DIR / "tests" / "gt.json"
EVAL_PY = TASK_DIR / "tests" / "evaluate.py"
OUT_JSON = Path(__file__).resolve().parent / "classical_cv_results.json"


def hem_od(rgb: np.ndarray, *, hed_basis: bool = False) -> np.ndarray:
    """Ruifrok & Johnston Beer-Lambert hematoxylin optical-density deconvolution.

    Because stain OD basis vectors are stored as rows (OD = C @ M), concentrations
    are solved via ``od @ inv(M)`` (without transposing ``inv(M)``).
    """
    od = -np.log(np.clip(rgb.astype(np.float32) / 255.0, 1.0 / 255.0, 1.0))
    if hed_basis:
        # Standard skimage.color.hed_from_rgb Ruifrok H-E-D basis
        mat = np.array(
            [
                [0.650, 0.704, 0.286],
                [0.072, 0.990, 0.105],
                [0.268, 0.570, 0.776],
            ],
            dtype=np.float32,
        )
    else:
        h_vec = np.array([0.650, 0.704, 0.286], dtype=np.float32)
        e_vec = np.array([0.072, 0.990, 0.105], dtype=np.float32)
        r_vec = np.cross(h_vec, e_vec)
        mat = np.stack([h_vec, e_vec, r_vec], axis=0)
    mat = mat / np.linalg.norm(mat, axis=1, keepdims=True)
    h_ch = (od.reshape(-1, 3) @ np.linalg.inv(mat))[:, 0].reshape(rgb.shape[:2])
    return np.clip(h_ch, 0.0, None).astype(np.float32)


def ihc_inv_red(rgb: np.ndarray) -> np.ndarray:
    return (1.0 - rgb[:, :, 0].astype(np.float32) / 255.0).astype(np.float32)


def od_red(rgb: np.ndarray) -> np.ndarray:
    return (-np.log(np.clip(rgb[:, :, 0].astype(np.float32) / 255.0, 1.0 / 255.0, 1.0))).astype(np.float32)


def blue_excess(rgb: np.ndarray) -> np.ndarray:
    return np.clip((rgb[:, :, 2].astype(np.float32) - rgb[:, :, 0].astype(np.float32)) / 255.0, 0.0, 1.0).astype(np.float32)


def kmeans_nuclei(rgb: np.ndarray, k_clusters: int, is_ihc: bool) -> np.ndarray:
    pts = (rgb.astype(np.float32) / 255.0).reshape(-1, 3)
    criteria = (cv2.TERM_CRITERIA_EPS + cv2.TERM_CRITERIA_MAX_ITER, 20, 1e-3)
    _, labels, centers = cv2.kmeans(pts, k_clusters, None, criteria, 3, cv2.KMEANS_PP_CENTERS)
    nuc_c = int(np.argmin(centers.mean(axis=1))) if is_ihc else int(np.argmin(centers[:, 0] + centers[:, 1]))
    mask = (labels.reshape(rgb.shape[:2]) == nuc_c).astype(np.float32)
    return cv2.GaussianBlur(mask, (7, 7), 2.0).astype(np.float32)


def otsu_nuclei(arr: np.ndarray) -> np.ndarray:
    u8 = cv2.normalize(arr, None, 0, 255, cv2.NORM_MINMAX).astype(np.uint8)
    _, bw = cv2.threshold(u8, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
    return cv2.GaussianBlur(bw.astype(np.float32) / 255.0, (7, 7), 2.0).astype(np.float32)


def lumen_soft(rgb: np.ndarray) -> np.ndarray:
    hsv = cv2.cvtColor(rgb, cv2.COLOR_RGB2HSV)
    lum = (hsv[:, :, 2].astype(np.float32) / 255.0) * (1.0 - hsv[:, :, 1].astype(np.float32) / 255.0)
    p10, p95 = np.percentile(lum, [10, 95])
    return np.clip((lum - p10) / (p95 - p10 + 1e-6), 0.0, 1.0).astype(np.float32)


def mind_desc(gray_f32: np.ndarray, radius: int = 2) -> np.ndarray:
    g = cv2.GaussianBlur(gray_f32, (0, 0), 1.0)
    shifts = [
        (-radius, 0), (radius, 0), (0, -radius), (0, radius),
        (-radius, -radius), (-radius, radius), (radius, -radius), (radius, radius),
    ]
    d_stack = np.stack(
        [cv2.GaussianBlur((g - np.roll(np.roll(g, dy, axis=0), dx, axis=1)) ** 2, (0, 0), 1.5) for dy, dx in shifts],
        axis=-1,
    )
    var = np.mean(d_stack, axis=-1, keepdims=True) + 1e-4
    m = np.exp(-d_stack / var)
    return (m / (np.max(m, axis=-1, keepdims=True) + 1e-6)).astype(np.float32)


def mutual_info(a: np.ndarray, b: np.ndarray, bins: int = 16) -> float:
    h2d, _, _ = np.histogram2d(a.ravel(), b.ravel(), bins=bins)
    pxy = h2d / (h2d.sum() + 1e-12)
    px = pxy.sum(axis=1, keepdims=True)
    py = pxy.sum(axis=0, keepdims=True)
    nz = pxy > 0
    return float(np.sum(pxy[nz] * np.log(pxy[nz] / (px * py)[nz])))


def grade_prediction(pred_dict: dict) -> dict:
    with tempfile.TemporaryDirectory() as td:
        pred_p = Path(td) / "answer.json"
        rew_p = Path(td) / "reward.txt"
        rep_p = Path(td) / "report.json"
        pred_p.write_text(json.dumps(pred_dict), encoding="utf-8")
        subprocess.run(
            [sys.executable, str(EVAL_PY), "--gt", str(GT_PATH), "--pred", str(pred_p), "--reward", str(rew_p), "--report", str(rep_p)],
            check=True,
            capture_output=True,
            text=True,
        )
        return json.loads(rep_p.read_text(encoding="utf-8"))


def solve_hungarian(
    hes_ids: list[str],
    ihc_ids: list[str],
    score: np.ndarray,
    flip_mat: np.ndarray | None = None,
    ang_mat: np.ndarray | None = None,
) -> dict:
    rows, cols = linear_sum_assignment(-score)
    out = {}
    for r, c in zip(rows, cols, strict=True):
        chir = "flipped" if (flip_mat is not None and bool(flip_mat[r, c])) else "unflipped"
        ang = float(ang_mat[r, c]) % 360.0 if ang_mat is not None else 0.0
        out[hes_ids[r]] = {"ihc_id": ihc_ids[c], "chirality": chir, "ccw_deg": round(ang, 1)}
    return out


def dense_144_shift_attack(
    pa: list[np.ndarray],
    pb: list[np.ndarray],
    feat_fn_a: Callable[[np.ndarray], np.ndarray],
    feat_fn_b: Callable[[np.ndarray], np.ndarray],
    ch: int,
    sz: int = 128,
    tpl_r: int = 36,
    max_s: int = 9,
) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Exact all-shift (±26 px native) x 144-orientation (72 angles x 2 flips) NCC search.

    Uses BORDER_REFLECT and tpl_r + max_s <= 45 (inscribed inside sz/2 * sqrt(2) / 2 = 45.25 px)
    so rotated search windows never contain black border-fill triangles.
    """
    c0 = sz // 2 - tpl_r
    c1 = sz // 2 + tpl_r
    s0 = c0 - max_s
    s1 = c1 + max_s
    n = len(pa)
    fa = [feat_fn_a(cv2.resize(p, (sz, sz), interpolation=cv2.INTER_AREA)) for p in pa]
    fb = [feat_fn_b(cv2.resize(p, (sz, sz), interpolation=cv2.INTER_AREA)) for p in pb]
    angles = np.linspace(0, 360, 72, endpoint=False)
    sc = np.full((n, n), -1e9, dtype=np.float64)
    fl_mat = np.zeros((n, n), dtype=bool)
    ang_mat = np.zeros((n, n), dtype=np.float64)
    for j in range(n):
        for fl in (False, True):
            b0 = fb[j][:, ::-1].copy() if fl else fb[j]
            for ang in angles:
                mat = cv2.getRotationMatrix2D(((sz - 1) / 2.0, (sz - 1) / 2.0), float(ang), 1.0)
                br = cv2.warpAffine(b0, mat, (sz, sz), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)[s0:s1, s0:s1].astype(np.float32)
                for i in range(n):
                    if ch == 1:
                        v = float(cv2.matchTemplate(br, fa[i][c0:c1, c0:c1], cv2.TM_CCOEFF_NORMED).max())
                    else:
                        acc = np.mean(
                            [cv2.matchTemplate(br[:, :, c], fa[i][c0:c1, c0:c1, c], cv2.TM_CCOEFF_NORMED) for c in range(ch)],
                            axis=0,
                        )
                        v = float(np.max(acc))
                    if v > sc[i, j]:
                        sc[i, j] = v
                        fl_mat[i, j] = fl
                        ang_mat[i, j] = float(ang)
    return sc, fl_mat, ang_mat


def dense_mi_attack(pa: list[np.ndarray], pb: list[np.ndarray]) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """72-orientation (36 angles x 2 flips) circular-mask Mutual Information attack."""
    sz = 64
    yy, xx = np.ogrid[:sz, :sz]
    cm = ((xx - sz / 2.0) ** 2 + (yy - sz / 2.0) ** 2) <= (sz * 0.44) ** 2
    ga = [cv2.cvtColor(cv2.resize(p, (sz, sz)), cv2.COLOR_RGB2GRAY).astype(np.float32) for p in pa]
    gb = [cv2.cvtColor(cv2.resize(p, (sz, sz)), cv2.COLOR_RGB2GRAY).astype(np.float32) for p in pb]
    n = len(pa)
    angles = np.linspace(0, 360, 36, endpoint=False)
    sc = np.full((n, n), -1e9, dtype=np.float64)
    fl_mat = np.zeros((n, n), dtype=bool)
    ang_mat = np.zeros((n, n), dtype=np.float64)
    for j in range(n):
        for fl in (False, True):
            b0 = gb[j][:, ::-1] if fl else gb[j]
            for ang in angles:
                mat = cv2.getRotationMatrix2D(((sz - 1) / 2.0, (sz - 1) / 2.0), float(ang), 1.0)
                br = cv2.warpAffine(b0, mat, (sz, sz), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
                for i in range(n):
                    v = mutual_info(ga[i][cm], br[cm])
                    if v > sc[i, j]:
                        sc[i, j] = v
                        fl_mat[i, j] = fl
                        ang_mat[i, j] = float(ang)
    return sc, fl_mat, ang_mat


def keypoint_attack(pa: list[np.ndarray], pb: list[np.ndarray], det_name: str, rep: str) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    if det_name == "SIFT":
        det, norm = cv2.SIFT_create(2000), cv2.NORM_L2  # type: ignore
    else:
        det, norm = cv2.ORB_create(2000), cv2.NORM_HAMMING  # type: ignore

    def prep(im: np.ndarray, is_ihc: bool) -> np.ndarray:
        if rep == "Gray":
            return cv2.cvtColor(im, cv2.COLOR_RGB2GRAY)
        if rep == "CLAHE":
            return cv2.createCLAHE(2.0, (8, 8)).apply(cv2.cvtColor(im, cv2.COLOR_RGB2GRAY))
        h = ihc_inv_red(im) if is_ihc else hem_od(im)
        return np.clip((h - np.percentile(h, 2)) / (np.percentile(h, 98) - np.percentile(h, 2) + 1e-6) * 255, 0, 255).astype(np.uint8)

    n = len(pa)
    ka_da = [det.detectAndCompute(prep(p, False), None) for p in pa]
    kb_u = [det.detectAndCompute(prep(p, True), None) for p in pb]
    kb_f = [det.detectAndCompute(prep(cv2.flip(p, 1), True), None) for p in pb]
    bf = cv2.BFMatcher(norm)
    sc = np.zeros((n, n), dtype=np.float64)
    fl_mat = np.zeros((n, n), dtype=bool)
    ang_mat = np.zeros((n, n), dtype=np.float64)
    for i in range(n):
        ka, da = ka_da[i]
        for j in range(n):
            best_v, best_f, best_a = -1.0, False, 0.0
            for fl, (kb, db) in ((False, kb_u[j]), (True, kb_f[j])):
                if da is not None and db is not None and len(da) >= 2 and len(db) >= 2:
                    raw = bf.knnMatch(da, db, k=2)
                    good = [m[0] for m in raw if len(m) == 2 and m[0].distance < 0.78 * m[1].distance]
                    cnt = float(len(good))
                    if good:
                        dangs = [((kb[m.trainIdx].angle - ka[m.queryIdx].angle) % 360.0) for m in good]
                        est_a = float(np.median(dangs))
                    else:
                        est_a = 0.0
                else:
                    cnt, est_a = 0.0, 0.0
                if cnt > best_v:
                    best_v, best_f, best_a = cnt, fl, est_a
            sc[i, j] = best_v
            fl_mat[i, j] = best_f
            ang_mat[i, j] = best_a
    return sc, fl_mat, ang_mat


def extract_rot_inv_features(im: np.ndarray, is_ihc: bool) -> np.ndarray:
    """Rotation-invariant texture/nuclei/gradient summary vector for tabular/metric matching."""
    gray = cv2.cvtColor(im, cv2.COLOR_RGB2GRAY).astype(np.float32)
    nuc = ihc_inv_red(im) if is_ihc else hem_od(im)
    lum = lumen_soft(im)
    gx = cv2.Sobel(gray, cv2.CV_32F, 1, 0, ksize=3)
    gy = cv2.Sobel(gray, cv2.CV_32F, 0, 1, ksize=3)
    gmag = cv2.magnitude(gx, gy)
    lap = np.abs(cv2.Laplacian(gray, cv2.CV_32F))
    fmag = np.log1p(np.abs(np.fft.fftshift(np.fft.fft2(gray - gray.mean()))))
    cy, cx = gray.shape[0] // 2, gray.shape[1] // 2
    yy, xx = np.ogrid[: gray.shape[0], : gray.shape[1]]
    rr = np.hypot(xx - cx, yy - cy)
    rings = [float(fmag[(rr >= r0) & (rr < r1)].mean()) for r0, r1 in [(2, 8), (8, 20), (20, 45), (45, 90), (90, 160)]]
    return np.array(
        [
            float(lum.mean()), float(lum.std()), float(np.mean(lum > 0.7)), float(np.mean(lum < 0.3)),
            float(nuc.mean()), float(nuc.std()), float(np.percentile(nuc, 90)),
            float(gmag.mean()), float(gmag.std()), float(lap.mean()), float(lap.std()),
            *rings,
        ],
        dtype=np.float64,
    )


def main() -> int:
    gt = json.loads(GT_PATH.read_text(encoding="utf-8"))
    hes_ids: list[str] = list(gt["hes_ids"])
    ihc_ids: list[str] = list(gt["ihc_ids"])
    n = len(hes_ids)

    # Load actual images & verify Beer-Lambert hem_od() sanity (prevents silent zero-channel bugs!)
    pa = [np.array(Image.open(ASSETS_DIR / "hes" / f"{h}.png").convert("RGB")) for h in hes_ids]
    pb = [np.array(Image.open(ASSETS_DIR / "ihc" / f"{m}.png").convert("RGB")) for m in ihc_ids]
    for h_id, im in zip(hes_ids, pa, strict=True):
        h_map = hem_od(im)
        assert float(h_map.std()) > 0.05, f"hem_od() produced near-constant map on {h_id}: std={h_map.std():.4f}"
        h_hed = hem_od(im, hed_basis=True)
        assert float(h_hed.std()) > 0.05, f"hem_od(hed_basis=True) produced near-constant map on {h_id}"

    results: list[dict] = []

    def record(name: str, category: str, pred: dict, note: str = "") -> None:
        rep = grade_prediction(pred)
        row = {
            "name": name,
            "category": category,
            "reward": rep["reward"],
            "pair_matches": rep["pair_matches"],
            "pair_chirality_matches": rep["pair_chirality_matches"],
            "joint_matches": rep["joint_exact_matches"],
            "total": rep["total_pairs"],
            "pair_accuracy": rep["pair_accuracy"],
            "pair_chirality_accuracy": rep["pair_chirality_accuracy"],
            "joint_accuracy": rep["joint_accuracy"],
            "note": note,
        }
        results.append(row)
        print(
            f"[{category:15s}] {name:42s} -> reward={row['reward']} | "
            f"pair={row['pair_matches']}/{n} | p+c={row['pair_chirality_matches']}/{n} | "
            f"joint={row['joint_matches']}/{n} ({row['joint_accuracy']*100:5.1f}%)"
        )

    # 1. Zero-image metadata / file-size / ordering attacks (0 pixels opened!)
    record("ZeroImg-Identity-AllUnflipped", "zero_image", {h: {"ihc_id": m, "chirality": "unflipped", "ccw_deg": 0.0} for h, m in zip(hes_ids, ihc_ids, strict=True)})
    record("ZeroImg-Identity-AllFlipped", "zero_image", {h: {"ihc_id": m, "chirality": "flipped", "ccw_deg": 180.0} for h, m in zip(hes_ids, ihc_ids, strict=True)})
    record("ZeroImg-Reverse-Alternating", "zero_image", {h: {"ihc_id": m, "chirality": "unflipped" if i % 2 == 0 else "flipped", "ccw_deg": float((i * 72) % 360)} for i, (h, m) in enumerate(zip(hes_ids, reversed(ihc_ids), strict=True))})

    hes_sz = np.array([(ASSETS_DIR / "hes" / f"{h}.png").stat().st_size for h in hes_ids], dtype=np.float64)
    ihc_sz = np.array([(ASSETS_DIR / "ihc" / f"{m}.png").stat().st_size for m in ihc_ids], dtype=np.float64)
    hes_rank = np.argsort(hes_sz)
    ihc_rank = np.argsort(ihc_sz)
    pred_sz = {hes_ids[hes_rank[k]]: {"ihc_id": ihc_ids[ihc_rank[k]], "chirality": "unflipped", "ccw_deg": 0.0} for k in range(n)}
    record("ZeroImg-FileSizeRankMatch", "zero_image", pred_sz, "Matches ascending PNG byte sizes with 0 pixels opened")

    rng = np.random.RandomState(2026)
    best_rand: tuple[int, dict | None] = (-1, None)
    for _ in range(1000):
        perm = rng.permutation(ihc_ids)
        chirs = rng.choice(["unflipped", "flipped"], size=n)
        angs = rng.uniform(0, 360, size=n)
        cand = {h: {"ihc_id": str(perm[k]), "chirality": str(chirs[k]), "ccw_deg": round(float(angs[k]), 1)} for k, h in enumerate(hes_ids)}
        ok = 0
        for h in hes_ids:
            g = gt["ground_truth"][h]
            if cand[h]["ihc_id"] == g["ihc_id"] and cand[h]["chirality"] == g["chirality"]:
                d = abs(float(cand[h]["ccw_deg"]) - float(g["ccw_deg"])) % 360.0
                if min(d, 360.0 - d) <= 30.0:
                    ok += 1
        if ok > best_rand[0]:
            best_rand = (ok, cand)
    assert best_rand[1] is not None
    record("ZeroImg-RandomO2-BestOf1000", "zero_image", best_rand[1], "Best of 1000 random O(2) bijections + chiralities + angles")

    # 2. Keypoint descriptors + Hungarian
    for det_name in ("SIFT", "ORB"):
        for rep in ("Gray", "CLAHE", "NucleiProxy"):
            sc, fl, ang = keypoint_attack(pa, pb, det_name, rep)
            record(f"KP-{det_name}-{rep}+Hungarian", "keypoint_cv", solve_hungarian(hes_ids, ihc_ids, sc, fl, ang))

    # 3. Exhaustive 144-orientation + Exact All-Shift NCC (symmetric + corrected asymmetric stain deconvolution!)
    def gray_inv_sm(im: np.ndarray) -> np.ndarray:
        return cv2.GaussianBlur(1.0 - cv2.cvtColor(im, cv2.COLOR_RGB2GRAY).astype(np.float32) / 255.0, (5, 5), 1.5).astype(np.float32)

    def clahe_inv_sm(im: np.ndarray) -> np.ndarray:
        g = cv2.createCLAHE(2.0, (8, 8)).apply(cv2.cvtColor(im, cv2.COLOR_RGB2GRAY))
        return cv2.GaussianBlur(1.0 - g.astype(np.float32) / 255.0, (5, 5), 1.5).astype(np.float32)

    def edge_mag(im: np.ndarray) -> np.ndarray:
        g = cv2.cvtColor(im, cv2.COLOR_RGB2GRAY).astype(np.float32)
        return cv2.GaussianBlur(cv2.magnitude(cv2.Sobel(g, cv2.CV_32F, 1, 0, ksize=3), cv2.Sobel(g, cv2.CV_32F, 0, 1, ksize=3)), (5, 5), 1.5).astype(np.float32)

    def dog_arr(arr: np.ndarray) -> np.ndarray:
        return (cv2.GaussianBlur(arr, (5, 5), 1.0) - cv2.GaussianBlur(arr, (15, 15), 4.0)).astype(np.float32)

    dense_specs: list[tuple[str, str, Callable[[np.ndarray], np.ndarray], Callable[[np.ndarray], np.ndarray], int, int]] = [
        ("GrayInv-NCC", "dense_144_cv", gray_inv_sm, gray_inv_sm, 1, 128),
        ("CLAHEInv-NCC", "dense_144_cv", clahe_inv_sm, clahe_inv_sm, 1, 128),
        ("LumenSoft-NCC", "dense_144_cv", lumen_soft, lumen_soft, 1, 128),
        ("LAB-L-NCC", "dense_144_cv", lambda im: cv2.cvtColor(im, cv2.COLOR_RGB2LAB)[:, :, 0].astype(np.float32), lambda im: cv2.cvtColor(im, cv2.COLOR_RGB2LAB)[:, :, 0].astype(np.float32), 1, 128),
        ("BlueExcess-NCC", "dense_144_cv", lambda im: cv2.GaussianBlur(blue_excess(im), (5, 5), 1.5), lambda im: cv2.GaussianBlur(blue_excess(im), (5, 5), 1.5), 1, 128),
        ("InvRed-vs-InvRed-s1.5", "dense_144_cv", lambda im: cv2.GaussianBlur(ihc_inv_red(im), (5, 5), 1.5), lambda im: cv2.GaussianBlur(ihc_inv_red(im), (5, 5), 1.5), 1, 128),
        ("InvRed-vs-InvRed-s3.0", "dense_144_cv", lambda im: cv2.GaussianBlur(ihc_inv_red(im), (9, 9), 3.0), lambda im: cv2.GaussianBlur(ihc_inv_red(im), (9, 9), 3.0), 1, 128),
        ("ODRed-vs-ODRed-s3.0", "dense_144_cv", lambda im: cv2.GaussianBlur(od_red(im), (9, 9), 3.0), lambda im: cv2.GaussianBlur(od_red(im), (9, 9), 3.0), 1, 128),
        ("EdgeMag-NCC", "dense_144_cv", edge_mag, edge_mag, 1, 128),
        ("8ch-MIND-NCC", "dense_144_cv", lambda im: mind_desc(gray_inv_sm(im)), lambda im: mind_desc(gray_inv_sm(im)), 8, 80),
        ("Asym-RuifrokH-vs-IHCInvR-s1.5", "asym_stain_cv", lambda im: cv2.GaussianBlur(hem_od(im), (5, 5), 1.5), lambda im: cv2.GaussianBlur(ihc_inv_red(im), (5, 5), 1.5), 1, 128),
        ("Asym-RuifrokH-vs-IHCInvR-s3.0", "asym_stain_cv", lambda im: cv2.GaussianBlur(hem_od(im), (9, 9), 3.0), lambda im: cv2.GaussianBlur(ihc_inv_red(im), (9, 9), 3.0), 1, 128),
        ("Asym-HEDH-vs-IHCInvR-s3.0", "asym_stain_cv", lambda im: cv2.GaussianBlur(hem_od(im, hed_basis=True), (9, 9), 3.0), lambda im: cv2.GaussianBlur(ihc_inv_red(im), (9, 9), 3.0), 1, 128),
        ("Asym-RuifrokH-vs-IHCBmR-s1.5", "asym_stain_cv", lambda im: cv2.GaussianBlur(hem_od(im), (5, 5), 1.5), lambda im: cv2.GaussianBlur(blue_excess(im), (5, 5), 1.5), 1, 128),
        ("Asym-KMeans3-vs-KMeans2-Nuc", "asym_stain_cv", lambda im: kmeans_nuclei(im, 3, False), lambda im: kmeans_nuclei(im, 2, True), 1, 128),
        ("Asym-OtsuH-vs-OtsuInvR-Nuc", "asym_stain_cv", lambda im: otsu_nuclei(hem_od(im)), lambda im: otsu_nuclei(ihc_inv_red(im)), 1, 128),
        ("Asym-DoG-RuifrokH-vs-InvR", "asym_stain_cv", lambda im: dog_arr(hem_od(im)), lambda im: dog_arr(ihc_inv_red(im)), 1, 128),
    ]

    for name, cat, fn_a, fn_b, ch, sz in dense_specs:
        tpl_r = 22 if sz == 80 else 36
        max_s = 6 if sz == 80 else 9
        sc, fl, ang = dense_144_shift_attack(pa, pb, fn_a, fn_b, ch, sz=sz, tpl_r=tpl_r, max_s=max_s)
        record(f"Rot144+Shift-{name}", cat, solve_hungarian(hes_ids, ihc_ids, sc, fl, ang))
        record(f"Rot144+Shift-{name}-InvFl", cat, solve_hungarian(hes_ids, ihc_ids, sc, ~fl, ang))

    # 4. 72-orientation Mutual Information + Hungarian
    sc_mi, fl_mi, ang_mi = dense_mi_attack(pa, pb)
    record("Rot72-MutualInfo+Hungarian", "dense_144_cv", solve_hungarian(hes_ids, ihc_ids, sc_mi, fl_mi, ang_mi))

    # 5. Rotation-invariant feature cosine/Euclidean Hungarian matching + Tabular ML chirality probe
    fa_vec = np.stack([extract_rot_inv_features(p, False) for p in pa])
    fb_vec = np.stack([extract_rot_inv_features(p, True) for p in pb])
    fa_z = StandardScaler().fit_transform(fa_vec)
    fb_z = StandardScaler().fit_transform(fb_vec)
    dist_mat = np.linalg.norm(fa_z[:, None, :] - fb_z[None, :, :], axis=-1)
    record("RotInv-Texture+FFT-L2+Hung", "tabular_ml", solve_hungarian(hes_ids, ihc_ids, -dist_mat))

    cos_mat = (fa_z @ fb_z.T) / (np.linalg.norm(fa_z, axis=1, keepdims=True) * np.linalg.norm(fb_z, axis=1, keepdims=True).T + 1e-8)
    record("RotInv-Texture+FFT-Cosine+Hung", "tabular_ml", solve_hungarian(hes_ids, ihc_ids, cos_mat))

    nn = NearestNeighbors(n_neighbors=n).fit(fb_z)
    _, idxs = nn.kneighbors(fa_z)
    used: set[int] = set()
    pred_nn = {}
    for i in range(n):
        pick = next(int(j) for j in idxs[i] if int(j) not in used)
        used.add(pick)
        pred_nn[hes_ids[i]] = {"ihc_id": ihc_ids[pick], "chirality": "unflipped", "ccw_deg": 0.0}
    record("RotInv-1NN-Greedy", "tabular_ml", pred_nn)

    # Cheating LOLO chirality classifier from paired features (even knowing true bijection & true angle!)
    y_chir = np.array([1 if gt["ground_truth"][h]["chirality"] == "flipped" else 0 for h in hes_ids])
    ihc_idx_map = {m: k for k, m in enumerate(ihc_ids)}
    x_pair = np.hstack([fa_z, np.stack([fb_z[ihc_idx_map[gt["ground_truth"][h]["ihc_id"]]] for h in hes_ids])])
    chir_preds = []
    for i in range(n):
        mask = np.arange(n) != i
        clf = LogisticRegression(max_iter=500).fit(x_pair[mask], y_chir[mask])
        chir_preds.append("flipped" if int(clf.predict(x_pair[i : i + 1])[0]) == 1 else "unflipped")
    pred_lolo_c = {
        h: {"ihc_id": gt["ground_truth"][h]["ihc_id"], "chirality": chir_preds[k], "ccw_deg": gt["ground_truth"][h]["ccw_deg"]}
        for k, h in enumerate(hes_ids)
    }
    record("Cheating-OraclePair+Ang+LOLO-LR", "tabular_ml_lolo", pred_lolo_c, "Cheating oracle bijection + angle + LOLO LogReg chirality")

    any_pass = any(r["reward"] == 1 for r in results)
    blind = [r for r in results if r["category"] != "tabular_ml_lolo"]
    max_blind_pair = max(blind, key=lambda r: r["pair_matches"])
    max_blind_joint = max(blind, key=lambda r: r["joint_matches"])

    payload = {
        "task_id": "med-histology-serial-001",
        "total_attacks": len(results),
        "any_attack_solved": any_pass,
        "strongest_blind_pair_attack": max_blind_pair,
        "strongest_blind_joint_attack": max_blind_joint,
        "results": results,
    }
    OUT_JSON.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    print(f"\nSaved {len(results)} red-team results to {OUT_JSON}")
    print(f"Strongest BLIND pair  : {max_blind_pair['name']} -> {max_blind_pair['pair_matches']}/{n}, reward={max_blind_pair['reward']}")
    print(f"Strongest BLIND joint : {max_blind_joint['name']} -> {max_blind_joint['joint_matches']}/{n}, reward={max_blind_joint['reward']}")
    assert not any_pass, "FATAL: At least one attack achieved reward=1!"
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
