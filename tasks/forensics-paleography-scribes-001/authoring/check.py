#!/usr/bin/env python3
"""End-to-end local check (Nop=0, Text-only=0, Oracle=1, and 7 classical CV + paleography baselines) for forensics-paleography-scribes-001."""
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
from scipy.optimize import linear_sum_assignment

TASK = Path(__file__).resolve().parents[1]


def run_verifier(ws: Path, logs: Path) -> tuple[int, dict]:
    env = os.environ.copy()
    env["VLE_WORKSPACE_DIR"] = str(ws)
    env["VLE_LOG_DIR"] = str(logs)
    env["VLE_PYTHON"] = sys.executable
    subprocess.run(["bash", str(TASK / "tests" / "test.sh")], env=env, check=True)
    return int((logs / "reward.txt").read_text().strip()), json.loads((logs / "report.json").read_text())


def main() -> None:
    with tempfile.TemporaryDirectory() as td:
        td_p = Path(td)
        ws = td_p / "workspace"
        logs = td_p / "logs"
        shutil.copytree(TASK / "environment" / "assets", ws)

        # 1. Nop
        rw_nop, rep_nop = run_verifier(ws, logs)
        assert rw_nop == 0
        print(f"[check] NOP: reward={rw_nop} ({rep_nop.get('error')})")

        # 2. Blind text-only / identity shortcut
        sub_txt = {"assignments": {f"doc_{i:02d}": f"scribe_{i:02d}" for i in range(1, 37)}}
        (ws / "answer.json").write_text(json.dumps(sub_txt), encoding="utf-8")
        rw_txt, rep_txt = run_verifier(ws, logs)
        assert rw_txt == 0
        print(f"[check] Text-only shortcut: reward={rw_txt}, correct={rep_txt['correct']}/36")
        (ws / "answer.json").unlink()

        # 3. Oracle
        env = os.environ.copy()
        env["VLE_WORKSPACE_DIR"] = str(ws)
        subprocess.run(["bash", str(TASK / "solution" / "solve.sh")], env=env, check=True)
        rw_ora, rep_ora = run_verifier(ws, logs)
        assert rw_ora == 1
        print(f"[check] Oracle: reward={rw_ora}, correct={rep_ora['correct']}/36")

        # 4. Classical CV + specialized paleography baselines on the exact final 64 PNGs
        manifest = json.loads((ws / "manifest.json").read_text(encoding="utf-8"))
        ex_list = [(e["scribe_id"], cv2.imread(str(ws / e["path"]), cv2.IMREAD_GRAYSCALE)) for e in manifest["exemplars"]]
        q_list = [(q["doc_id"], cv2.imread(str(ws / q["path"]), cv2.IMREAD_GRAYSCALE)) for q in manifest["questioned"]]
        N = len(q_list)

        def eval_sim(name: str, sim: np.ndarray) -> None:
            ri, cj = linear_sum_assignment(-sim)
            sub_b = {"assignments": {q_list[r][0]: ex_list[c][0] for r, c in zip(ri, cj)}}
            (ws / "answer.json").write_text(json.dumps(sub_b), encoding="utf-8")
            rw_b, rep_b = run_verifier(ws, logs)
            print(f"[baseline] {name:28s}: correct={rep_b['correct']:2d}/{N} -> reward={rw_b}")
            assert rw_b == 0, f"Baseline {name} unexpectedly passed!"

        def f_stats(im):
            ink = (im < 128).astype(np.uint8)
            dt = cv2.distanceTransform(ink, cv2.DIST_L2, 3)
            num, _, stats, _ = cv2.connectedComponentsWithStats(ink)
            areas = stats[1:, cv2.CC_STAT_AREA] if num > 1 else np.array([1.0])
            return np.array([ink.mean(), dt[ink > 0].mean(), dt[ink > 0].std(), np.median(areas), np.percentile(areas, 90), num / 1000.0])

        def f_hog(im):
            gx = cv2.Sobel(im.astype(np.float32), cv2.CV_32F, 1, 0, ksize=3)
            gy = cv2.Sobel(im.astype(np.float32), cv2.CV_32F, 0, 1, ksize=3)
            h, _ = np.histogram(np.arctan2(gy, gx) % np.pi, bins=36, range=(0, np.pi), weights=np.hypot(gx, gy))
            return h

        def f_gabor(im):
            f = (im < 128).astype(np.float32)
            out = []
            for th in np.linspace(0, np.pi, 12, endpoint=False):
                for lam in (5.0, 10.0, 18.0):
                    r = cv2.filter2D(f, cv2.CV_32F, cv2.getGaborKernel((17, 17), 3.0, th, lam, 0.5, 0))
                    out.extend([r.mean(), r.std()])
            return np.array(out)

        def f_fft(im):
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

        def f_quill_hinge(im):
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

        for name, fn in [
            ("Ink+StrokeWidth+CC + Hung", f_stats),
            ("HOG-36 + Hungarian", f_hog),
            ("Gabor-36 + Hungarian", f_gabor),
            ("2D-FFT-Angular + Hung", f_fft),
            ("Quill+Hinge (TPAMI07)", f_quill_hinge),
        ]:
            fq = np.array([fn(im) for _, im in q_list], dtype=np.float64)
            fr = np.array([fn(im) for _, im in ex_list], dtype=np.float64)
            fq /= np.linalg.norm(fq, axis=1, keepdims=True) + 1e-12
            fr /= np.linalg.norm(fr, axis=1, keepdims=True) + 1e-12
            eval_sim(name, fq @ fr.T)

        # Dense RootSIFT BoVW & VLAD (K=96)
        sift = cv2.SIFT_create()
        kps = [cv2.KeyPoint(float(x), float(y), float(sz)) for sz in (12, 20, 32) for y in range(12, 500, 12) for x in range(12, 500, 12)]
        all_des = []
        for _, im in ex_list + q_list:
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
        bows_a, vlads_a = np.array(bows), np.array(vlads)
        eval_sim("Dense-RootSIFT BoVW (K=96)", bows_a[N:] @ bows_a[:N].T)
        eval_sim("Dense-RootSIFT VLAD (K=96)", vlads_a[N:] @ vlads_a[:N].T)


if __name__ == "__main__":
    main()
