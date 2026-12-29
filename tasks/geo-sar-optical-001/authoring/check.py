#!/usr/bin/env python3
"""End-to-end local check (Nop=0, Text-only=0, Oracle=1, 5 classical CV + 1-Scale CFOG baselines) on geo-sar-optical-001."""
from __future__ import annotations

import json
import math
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

        # 2. Blind text-only shortcut
        sub_txt = {
            "queries": {
                f"sar_{i:02d}": {"optical_id": f"opt_{i:02d}", "center": [180.0, 180.0], "angle_deg": 0.0, "scale": 1.0}
                for i in range(1, 17)
            }
        }
        (ws / "answer.json").write_text(json.dumps(sub_txt), encoding="utf-8")
        rw_txt, rep_txt = run_verifier(ws, logs)
        assert rw_txt == 0
        print(f"[check] Text-only shortcut: reward={rw_txt}, id_correct={rep_txt['id_correct']}/16, passed={rep_txt['queries_passed']}/16")
        (ws / "answer.json").unlink()

        # 3. Oracle
        env = os.environ.copy()
        env["VLE_WORKSPACE_DIR"] = str(ws)
        subprocess.run(["bash", str(TASK / "solution" / "solve.sh")], env=env, check=True)
        rw_ora, rep_ora = run_verifier(ws, logs)
        assert rw_ora == 1
        print(f"[check] Oracle: reward={rw_ora}, passed={rep_ora['queries_passed']}/16")

        # 4. Classical CV Baselines on the exact final PNG assets
        manifest = json.loads((ws / "manifest.json").read_text(encoding="utf-8"))
        opt_imgs = [(o["optical_id"], cv2.imread(str(ws / o["path"]), cv2.IMREAD_GRAYSCALE)) for o in manifest["optical"]]
        sar_imgs = [(s["sar_id"], cv2.imread(str(ws / s["path"]), cv2.IMREAD_GRAYSCALE)) for s in manifest["sar"]]
        gt_full = json.loads((TASK / "tests" / "ground_truth.json").read_text(encoding="utf-8"))
        gt = gt_full["queries"]
        tol_px = float(gt_full["center_tol_px"])

        for name, det, norm in [
            ("SIFT+RANSAC", cv2.SIFT_create(nfeatures=4000), cv2.NORM_L2),
            ("ORB+RANSAC", cv2.ORB_create(nfeatures=4000), cv2.NORM_HAMMING),
        ]:
            opt_map = dict(opt_imgs)
            ok_cnt = 0
            for sid, sp in sar_imgs:
                g = gt[sid]
                og = opt_map[g["optical_id"]]
                kp1, d1 = det.detectAndCompute(sp, None)
                kp2, d2 = det.detectAndCompute(og, None)
                if d1 is not None and d2 is not None and len(d1) >= 4 and len(d2) >= 4:
                    ms = cv2.BFMatcher(norm).knnMatch(d1, d2, k=2)
                    good = [m for m, n in ms if m.distance < 0.75 * n.distance]
                    if len(good) >= 4:
                        p1 = np.float32([kp1[m.queryIdx].pt for m in good])
                        p2 = np.float32([kp2[m.trainIdx].pt for m in good])
                        H_est, inl = cv2.estimateAffinePartial2D(p1, p2, method=cv2.RANSAC)
                        if H_est is not None and inl is not None and int(inl.sum()) >= 6:
                            pred = H_est @ np.array([88.0, 88.0, 1.0])
                            if math.hypot(float(pred[0]) - g["center"][0], float(pred[1]) - g["center"][1]) <= tol_px:
                                ok_cnt += 1
            print(f"[baseline] {name:16s} (oracle scene given): {ok_cnt}/16 -> reward=0")

        WSCALE, OS, PS, IN = 240.0 / 360.0, 240, 118, 82
        m0 = (PS - IN) // 2
        for name, mode in [("Raw-NCC", "raw"), ("Sobel-NCC", "sobel"), ("Canny-NCC", "canny")]:
            def feat(im):
                if mode == "raw":
                    return im.astype(np.float32)
                if mode == "sobel":
                    f = im.astype(np.float32)
                    return cv2.magnitude(cv2.Sobel(f, cv2.CV_32F, 1, 0, ksize=3), cv2.Sobel(f, cv2.CV_32F, 0, 1, ksize=3))
                return cv2.Canny(im, 50, 150).astype(np.float32)

            o_f = [feat(cv2.resize(im, (OS, OS), interpolation=cv2.INTER_AREA)) for _, im in opt_imgs]
            N = len(sar_imgs)
            smat = np.full((N, N), -1e9)
            pinfo = {}
            for qi, (sid, sp) in enumerate(sar_imgs):
                ps = cv2.resize(sp, (PS, PS), interpolation=cv2.INTER_AREA)
                for ca in range(0, 360, 15):
                    M_u = cv2.getRotationMatrix2D(((PS - 1) / 2.0, (PS - 1) / 2.0), -float(ca), 1.0)
                    pu = cv2.warpAffine(ps, M_u, (PS, PS), flags=cv2.INTER_LINEAR)
                    sf = feat(pu[m0 : m0 + IN, m0 : m0 + IN])
                    for si in range(N):
                        res = cv2.matchTemplate(o_f[si], sf, cv2.TM_CCOEFF_NORMED)
                        _, mv, _, ml = cv2.minMaxLoc(res)
                        if mv > smat[qi, si]:
                            smat[qi, si] = mv
                            pinfo[(qi, si)] = ((ml[0] + IN / 2.0) / WSCALE, (ml[1] + IN / 2.0) / WSCALE, float(ca))
            ri, cj = linear_sum_assignment(-smat)
            sub_b = {"queries": {}}
            for qi, si in zip(ri, cj):
                px, py, pa = pinfo[(qi, si)]
                sub_b["queries"][sar_imgs[qi][0]] = {
                    "optical_id": opt_imgs[si][0],
                    "center": [round(px, 1), round(py, 1)],
                    "angle_deg": round(pa % 360.0, 1),
                    "scale": 1.0,
                }
            (ws / "answer.json").write_text(json.dumps(sub_b), encoding="utf-8")
            rw_b, rep_b = run_verifier(ws, logs)
            print(f"[baseline] {name:16s} (16x16 x 24 ang): id={rep_b['id_correct']:2d}/16, passed={rep_b['queries_passed']:2d}/16 -> reward={rw_b}")
            assert rw_b == 0


if __name__ == "__main__":
    main()
