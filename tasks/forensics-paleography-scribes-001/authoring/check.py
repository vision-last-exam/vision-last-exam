#!/usr/bin/env python3
"""End-to-end local check (Nop=0, Blind=0, Oracle=1, metadata-only=0, and 24+ classical CV/paleography clustering baselines) for forensics-paleography-scribes-001 v4."""
from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

import cv2
import numpy as np
from scipy.cluster.hierarchy import fcluster, linkage
from scipy.linalg import eigh
from scipy.spatial.distance import squareform

TASK = Path(__file__).resolve().parents[1]


def run_verifier(ws: Path, logs: Path) -> tuple[int, dict]:
    env = os.environ.copy()
    env["VLE_WORKSPACE_DIR"] = str(ws)
    env["VLE_LOG_DIR"] = str(logs)
    env["VLE_PYTHON"] = sys.executable
    subprocess.run(["bash", str(TASK / "tests" / "test.sh")], env=env, check=True)
    return int((logs / "reward.txt").read_text().strip()), json.loads((logs / "report.json").read_text())


def silhouette_precomputed(D: np.ndarray, labels: np.ndarray) -> float:
    uniq = np.unique(labels)
    if len(uniq) < 2 or len(uniq) >= len(labels):
        return -1.0
    s_vals = np.zeros(len(labels), dtype=np.float64)
    for i in range(len(labels)):
        same = (labels == labels[i])
        same[i] = False
        if not np.any(same):
            s_vals[i] = 0.0
            continue
        a = float(D[i, same].mean())
        b = min(float(D[i, labels == c].mean()) for c in uniq if c != labels[i])
        s_vals[i] = (b - a) / max(a, b, 1e-12)
    return float(s_vals.mean())


def spectral_cluster(S: np.ndarray, k: int) -> np.ndarray:
    iu = np.triu_indices(len(S), 1)
    sd = float(S[iu].std()) + 1e-12
    W = np.exp((S - S.max()) / sd)
    np.fill_diagonal(W, 0.0)
    deg = np.maximum(W.sum(axis=1), 1e-12)
    d_inv_sqrt = 1.0 / np.sqrt(deg)
    L_sym = np.eye(len(S)) - (W * d_inv_sqrt[:, None]) * d_inv_sqrt[None, :]
    _, vecs = eigh(L_sym, subset_by_index=[0, k - 1])
    U = vecs / (np.linalg.norm(vecs, axis=1, keepdims=True) + 1e-12)
    _, labels, _ = cv2.kmeans(
        U.astype(np.float32),
        k,
        None,
        (cv2.TERM_CRITERIA_EPS + cv2.TERM_CRITERIA_MAX_ITER, 40, 1e-4),
        5,
        cv2.KMEANS_PP_CENTERS,
    )
    return labels.ravel()


def labels_to_groups(fids: list[str], labels: np.ndarray) -> list[list[str]]:
    buckets: dict[int, list[str]] = {}
    for fid, lb in zip(fids, labels):
        buckets.setdefault(int(lb), []).append(fid)
    return sorted([sorted(g) for g in buckets.values()], key=lambda g: g[0])


def main() -> None:
    with tempfile.TemporaryDirectory() as td:
        td_p = Path(td)
        ws = td_p / "workspace"
        logs = td_p / "logs"
        shutil.copytree(TASK / "environment" / "assets", ws)

        manifest = json.loads((ws / "manifest.json").read_text(encoding="utf-8"))
        fids = [f["folio_id"] for f in manifest["folios"]]
        M = len(fids)
        assert M == 72

        # 1. Nop
        rw_nop, rep_nop = run_verifier(ws, logs)
        assert rw_nop == 0
        print(f"[check] NOP: reward={rw_nop} ({rep_nop.get('error')})")

        # 2. Blind structural baselines (no image inspection)
        for bname, grps in [
            ("Blind all-singletons", [[fid] for fid in fids]),
            ("Blind single-cluster", [fids]),
            ("Blind sequential pairs", [fids[i : i + 2] for i in range(0, M, 2)]),
        ]:
            (ws / "answer.json").write_text(json.dumps({"groups": grps}), encoding="utf-8")
            rw_b, rep_b = run_verifier(ws, logs)
            assert rw_b == 0
            print(f"[check] {bname:24s}: exact={rep_b['exact_groups_matched']:2d}/36 ARI={rep_b['adjusted_rand_index']:.3f} -> reward={rw_b}")
        (ws / "answer.json").unlink()

        # 3. Oracle
        env = os.environ.copy()
        env["VLE_WORKSPACE_DIR"] = str(ws)
        subprocess.run(["bash", str(TASK / "solution" / "solve.sh")], env=env, check=True)
        rw_ora, rep_ora = run_verifier(ws, logs)
        assert rw_ora == 1 and rep_ora["exact_groups_matched"] == 36
        print(f"[check] Oracle: reward={rw_ora}, exact={rep_ora['exact_groups_matched']}/36, ARI={rep_ora['adjusted_rand_index']:.3f}")
        (ws / "answer.json").unlink()

        # 4. Metadata / file-size-only clustering shortcut check (0 pixel reads)
        sizes = np.array([(ws / f["path"]).stat().st_size for f in manifest["folios"]], dtype=np.float64)
        D_sz = np.abs(sizes[:, None] - sizes[None, :])
        Z_sz = linkage(squareform(D_sz, checks=False), method="average")
        pred_sz = fcluster(Z_sz, t=36, criterion="maxclust")
        (ws / "answer.json").write_text(json.dumps({"groups": labels_to_groups(fids, pred_sz)}), encoding="utf-8")
        rw_sz, rep_sz = run_verifier(ws, logs)
        assert rw_sz == 0
        print(f"[shortcut] FileSize-only (OracleK=36): exact={rep_sz['exact_groups_matched']:2d}/36 ARI={rep_sz['adjusted_rand_index']:.3f} -> reward={rw_sz}")

        # 5. Classical CV & specialized forensic paleography clustering baselines on all 72 PNGs
        imgs = [cv2.imread(str(ws / f["path"]), cv2.IMREAD_GRAYSCALE) for f in manifest["folios"]]

        def norm(A: np.ndarray) -> np.ndarray:
            return A / (np.linalg.norm(A, axis=1, keepdims=True) + 1e-12)

        def f_stats(im: np.ndarray) -> np.ndarray:
            ink = (im < 128).astype(np.uint8)
            dt = cv2.distanceTransform(ink, cv2.DIST_L2, 3)
            num, _, stats, _ = cv2.connectedComponentsWithStats(ink)
            areas = stats[1:, cv2.CC_STAT_AREA] if num > 1 else np.array([1.0])
            return np.array([ink.mean(), dt[ink > 0].mean(), dt[ink > 0].std(), np.median(areas), np.percentile(areas, 90), num / 1000.0])

        def f_hog(im: np.ndarray) -> np.ndarray:
            gx = cv2.Sobel(im.astype(np.float32), cv2.CV_32F, 1, 0, ksize=3)
            gy = cv2.Sobel(im.astype(np.float32), cv2.CV_32F, 0, 1, ksize=3)
            h, _ = np.histogram(np.arctan2(gy, gx) % np.pi, bins=36, range=(0, np.pi), weights=np.hypot(gx, gy))
            return h

        def f_gabor(im: np.ndarray) -> np.ndarray:
            f = (im < 128).astype(np.float32)
            out = []
            for th in np.linspace(0, np.pi, 12, endpoint=False):
                for lam in (5.0, 10.0, 18.0):
                    r = cv2.filter2D(f, cv2.CV_32F, cv2.getGaborKernel((17, 17), 3.0, th, lam, 0.5, 0))
                    out.extend([r.mean(), r.std()])
            return np.array(out)

        def f_fft(im: np.ndarray) -> np.ndarray:
            f = (im < 128).astype(np.float32)
            f -= f.mean()
            P = np.abs(np.fft.fftshift(np.fft.fft2(f)))
            H, W = P.shape
            yy, xx = np.ogrid[:H, :W]
            ang = np.arctan2(yy - H / 2, xx - W / 2) % np.pi
            rad = np.hypot(xx - W / 2, yy - H / 2)
            m = (rad >= 8) & (rad <= 120)
            h, _ = np.histogram(ang[m], bins=36, range=(0, np.pi), weights=P[m])
            return h

        def f_quill_hinge(im: np.ndarray) -> np.ndarray:
            ink = (im < 128).astype(np.uint8)
            dt = cv2.distanceTransform(ink, cv2.DIST_L2, 5)
            cnts, _ = cv2.findContours(ink, cv2.RETR_LIST, cv2.CHAIN_APPROX_NONE)
            n_ang = 24
            hinge = np.zeros((n_ang, n_ang), dtype=np.float64)
            quill = np.zeros((n_ang, 12), dtype=np.float64)
            for step in (5, 9):
                for cnt in cnts:
                    pts = cnt[:, 0, :]
                    if len(pts) < 2 * step + 1:
                        continue
                    v1, v2 = pts[: -2 * step] - pts[step:-step], pts[2 * step :] - pts[step:-step]
                    b1 = np.floor((np.arctan2(v1[:, 1], v1[:, 0]) % (2 * np.pi)) * (n_ang / (2 * np.pi))).astype(int) % n_ang
                    b2 = np.floor((np.arctan2(v2[:, 1], v2[:, 0]) % (2 * np.pi)) * (n_ang / (2 * np.pi))).astype(int) % n_ang
                    np.add.at(hinge, (np.minimum(b1, b2), np.maximum(b1, b2)), 1.0)
                    vt = pts[2 * step :] - pts[: -2 * step]
                    bt = np.floor((np.arctan2(vt[:, 1], vt[:, 0]) % np.pi) * (n_ang / np.pi)).astype(int) % n_ang
                    w = np.clip(np.floor(dt[pts[step:-step, 1], pts[step:-step, 0]] * 2.0).astype(int), 0, 11)
                    np.add.at(quill, (bt, w), 1.0)
            tri = np.sqrt(hinge[np.triu_indices(n_ang)] / (hinge.sum() + 1e-12))
            q = np.sqrt(quill.ravel() / (quill.sum() + 1e-12))
            return np.concatenate([tri / (np.linalg.norm(tri) + 1e-12), q / (np.linalg.norm(q) + 1e-12)])

        feats = {
            "Ink+Stroke+CC": norm(np.array([f_stats(im) for im in imgs], dtype=np.float64)),
            "HOG-36": norm(np.array([f_hog(im) for im in imgs], dtype=np.float64)),
            "Gabor-36": norm(np.array([f_gabor(im) for im in imgs], dtype=np.float64)),
            "2D-FFT-Ang": norm(np.array([f_fft(im) for im in imgs], dtype=np.float64)),
            "Quill+Hinge": norm(np.array([f_quill_hinge(im) for im in imgs], dtype=np.float64)),
        }

        # Dense RootSIFT BoVW & VLAD (K=96)
        sift = cv2.SIFT_create()
        kps = [cv2.KeyPoint(float(x), float(y), float(sz)) for sz in (12, 20, 32) for y in range(12, 500, 12) for x in range(12, 500, 12)]
        all_des = []
        for im in imgs:
            _, d = sift.compute(((im < 128) * 255).astype(np.uint8), kps)
            d = np.sqrt(d / (d.sum(axis=1, keepdims=True) + 1e-9))
            d /= np.linalg.norm(d, axis=1, keepdims=True) + 1e-9
            all_des.append(d.astype(np.float32))
        rng = np.random.default_rng(0)
        samp = np.concatenate([d[rng.choice(len(d), 800, replace=False)] for d in all_des]).astype(np.float32)
        K = 96
        _, _, C = cv2.kmeans(samp, K, None, (cv2.TERM_CRITERIA_EPS + cv2.TERM_CRITERIA_MAX_ITER, 20, 0.005), 1, cv2.KMEANS_PP_CENTERS)
        bows, vlads = [], []
        for d in all_des:
            lab = np.argmax(d @ C.T, axis=1)
            b = np.sqrt(np.bincount(lab, minlength=K).astype(np.float32))
            bows.append(b / (np.linalg.norm(b) + 1e-9))
            V = np.zeros((K, 128), dtype=np.float32)
            np.add.at(V, lab, d - C[lab])
            V = (np.sign(V) * np.sqrt(np.abs(V))).ravel()
            vlads.append(V / (np.linalg.norm(V) + 1e-9))
        feats["RootSIFT-BoVW"] = np.array(bows, dtype=np.float64)
        feats["RootSIFT-VLAD"] = np.array(vlads, dtype=np.float64)

        def znorm(S: np.ndarray) -> np.ndarray:
            iu = np.triu_indices(len(S), 1)
            return (S - S[iu].mean()) / (S[iu].std() + 1e-12)

        def csls(S: np.ndarray, k: int = 5) -> np.ndarray:
            S2 = S.copy()
            np.fill_diagonal(S2, -1e9)
            r = np.sort(S2, axis=1)[:, -k:].mean(axis=1)
            out = 2 * S - r[:, None] - r[None, :]
            np.fill_diagonal(out, out.max() + 1.0)
            return out

        sims = {k: v @ v.T for k, v in feats.items()}
        sims["5-Feat Ensemble"] = (
            1.5 * znorm(sims["Quill+Hinge"])
            + 1.5 * znorm(sims["RootSIFT-VLAD"])
            + 0.7 * znorm(sims["HOG-36"])
            + 0.7 * znorm(sims["Gabor-36"])
            + 0.7 * znorm(sims["2D-FFT-Ang"])
        )
        sims["5-Feat Ensemble+CSLS"] = csls(sims["5-Feat Ensemble"], k=5)

        def eval_labels(tag: str, labels: np.ndarray) -> None:
            grps = labels_to_groups(fids, labels)
            (ws / "answer.json").write_text(json.dumps({"groups": grps}), encoding="utf-8")
            rw, rep = run_verifier(ws, logs)
            print(
                f"[baseline] {tag:40s} | predK={rep['predicted_num_groups']:2d} | "
                f"exact={rep['exact_groups_matched']:2d}/36 | ARI={rep['adjusted_rand_index']:.3f} | "
                f"F1={rep['pairwise_f1']:.3f} | reward={rw}"
            )
            assert rw == 0, f"Baseline {tag} unexpectedly passed!"

        for name, S in sims.items():
            D = np.maximum(0.0, S.max() - S)
            np.fill_diagonal(D, 0.0)
            Z_avg = linkage(squareform(D, checks=False), method="average")
            # Non-oracle Auto-K via Silhouette
            best_sil, best_pk = -1.0, None
            for kk in range(10, 60):
                pk = fcluster(Z_avg, t=kk, criterion="maxclust")
                sil = silhouette_precomputed(D, pk)
                if sil > best_sil:
                    best_sil, best_pk = sil, pk
            assert best_pk is not None
            eval_labels(f"{name} [AutoK-Sil Avg]", best_pk)
            # Oracle-K (K=36) average, complete, single, spectral
            if name in ("Quill+Hinge", "RootSIFT-VLAD", "5-Feat Ensemble", "5-Feat Ensemble+CSLS"):
                for meth in ("average", "complete", "single"):
                    Z = linkage(squareform(D, checks=False), method=meth)
                    eval_labels(f"{name} [OracleK=36 {meth}]", fcluster(Z, t=36, criterion="maxclust"))
                eval_labels(f"{name} [OracleK=36 Spectral]", spectral_cluster(S, 36))

        print("[check] ALL CLASSICAL BASELINES FAILED (reward=0) AND ORACLE PASSED (reward=1)!")


if __name__ == "__main__":
    main()
