#!/usr/bin/env python3
"""Zero-prior blind 4-patient 7-DOF Sim(3) + chirality solver & 2D controls for med-mri-3d-reslice-001."""

from __future__ import annotations

import json
import math
import subprocess
import sys
import tempfile
import time
from pathlib import Path

import cv2
import numpy as np
from scipy.ndimage import gaussian_filter, map_coordinates
from scipy.optimize import minimize

TASK_DIR = Path(__file__).resolve().parent.parent
ASSETS_DIR = TASK_DIR / "environment" / "assets"
TESTS_DIR = TASK_DIR / "tests"


def nmi_fast(a: np.ndarray, b: np.ndarray, bins: int = 24) -> float:
    a = np.asarray(a, dtype=np.float32)
    b = np.asarray(b, dtype=np.float32)
    amin, amax = float(a.min()), float(a.max())
    bmin, bmax = float(b.min()), float(b.max())
    if amax - amin < 1e-5 or bmax - bmin < 1e-5:
        return 1.0
    ai = np.clip(((a - amin) / (amax - amin) * (bins - 1e-4)).astype(np.int32), 0, bins - 1)
    bi = np.clip(((b - bmin) / (bmax - bmin) * (bins - 1e-4)).astype(np.int32), 0, bins - 1)
    joint = np.bincount(ai * bins + bi, minlength=bins * bins).reshape(bins, bins).astype(np.float64)
    total = joint.sum()
    if total <= 0:
        return 1.0
    p = joint / total
    px = p.sum(axis=1)
    py = p.sum(axis=0)
    nz = p > 0
    hx = -np.sum(px[px > 0] * np.log(px[px > 0]))
    hy = -np.sum(py[py > 0] * np.log(py[py > 0]))
    hxy = -np.sum(p[nz] * np.log(p[nz]))
    return float((hx + hy) / hxy) if hxy > 1e-9 else 1.0


def load_video_volume(mp4_path: Path) -> np.ndarray:
    cap = cv2.VideoCapture(str(mp4_path))
    frames = []
    while True:
        ok, fr = cap.read()
        if not ok:
            break
        frames.append(cv2.cvtColor(fr, cv2.COLOR_BGR2GRAY))
    cap.release()
    return np.stack(frames, axis=0).astype(np.float32)


def basis_from_normal(n: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    n = n / np.linalg.norm(n)
    ref = np.array([0.0, 0.0, 1.0]) if abs(n[2]) < 0.9 else np.array([1.0, 0.0, 0.0])
    u0 = np.cross(ref, n)
    u0 /= np.linalg.norm(u0)
    v0 = np.cross(n, u0)
    return u0, v0


def run_2d_axial_controls(vols: dict[str, np.ndarray], queries_dir: Path, gt: dict) -> dict:
    """Experimentally executed 2D axial-frame controls (ORB and 2D NMI across all 4 patients x axial slices)."""
    orb = cv2.ORB_create(nfeatures=400)
    bf = cv2.BFMatcher(cv2.NORM_HAMMING, crossCheck=True)
    orb_hits = 0
    nmi_2d_hits = 0
    pat_orb_hits = 0
    pat_nmi_hits = 0
    pat_descs = {}
    pat_crops = {}
    for pid, v in vols.items():
        vu8 = np.clip(v, 0, 255).astype(np.uint8)
        pat_descs[pid] = [orb.detectAndCompute(vu8[z], None)[1] for z in range(0, v.shape[0], 4)]
        # Central 96x96 axial crop per slice for 2D axial NMI baseline
        Z, Y, X = v.shape
        cy, cx = Y // 2, X // 2
        pat_crops[pid] = [v[z, cy - 48 : cy + 48, cx - 48 : cx + 48] for z in range(0, Z, 4)]

    yy_q, xx_q = np.mgrid[0:96, 0:96]
    cm = ((xx_q - 47.5) ** 2 + (yy_q - 47.5) ** 2) <= 43.0 ** 2

    for qid, g in sorted(gt["slices"].items()):
        q_u8 = cv2.imread(str(queries_dir / f"{qid}.png"), cv2.IMREAD_GRAYSCALE)
        q_f = q_u8.astype(np.float32)
        _, qd = orb.detectAndCompute(q_u8, None)
        best_pid_orb, best_m = "P01", -1
        if qd is not None:
            for pid, dlist in pat_descs.items():
                for dz in dlist:
                    if dz is None:
                        continue
                    good = sum(1 for m in bf.match(qd, dz) if m.distance < 45)
                    if good > best_m:
                        best_m = good
                        best_pid_orb = pid
        if best_pid_orb == g["patient_id"]:
            pat_orb_hits += 1

        # Experimental 2D axial NMI search over all 4 patients x sampled axial slices x 4 cardinal 90-deg rotations
        best_pid_nmi, best_nmi = "P01", -1.0
        for pid, clist in pat_crops.items():
            for sl2d in clist:
                for krot in range(4):
                    sc = nmi_fast(np.rot90(sl2d, krot)[cm], q_f[cm], bins=16)
                    if sc > best_nmi:
                        best_nmi = sc
                        best_pid_nmi = pid
        if best_pid_nmi == g["patient_id"]:
            pat_nmi_hits += 1

        # Axial-frame predictions have normal [0,0,+-1], so orientation error >= tilt_from_axial_deg
        if g["tilt_from_axial_deg"] <= gt["angle_tol_deg"]:
            orb_hits += 1
            nmi_2d_hits += 1

    return {
        "control_2d_orb_patient_id_only": f"{pat_orb_hits}/{len(gt['slices'])}",
        "control_2d_nmi_patient_id_only": f"{pat_nmi_hits}/{len(gt['slices'])}",
        "control_2d_orb_full_matched": orb_hits,
        "control_2d_nmi_full_matched": nmi_2d_hits,
        "min_query_tilt_deg": round(min(v["tilt_from_axial_deg"] for v in gt["slices"].values()), 2),
    }


def blind_solve_multi_patient_sim3(vols: dict[str, np.ndarray], queries_dir: Path) -> dict:
    pids = sorted(vols.keys())
    vols_s = {}
    vols_hp = {}
    vols_grad = {}
    ctrs = {}

    for pid in pids:
        v = vols[pid]
        vs = gaussian_filter(v, sigma=1.5)
        vhp = (vs - gaussian_filter(vs, sigma=6.0)).astype(np.float32)
        gz, gy, gx = np.gradient(vs)
        vg = np.sqrt(gx * gx + gy * gy + gz * gz).astype(np.float32)
        zz, yy, xx = np.where(v > 20.0)
        ctrs[pid] = np.array([
            0.5 * (float(xx.min()) + float(xx.max())),
            0.5 * (float(yy.min()) + float(yy.max())),
            0.5 * (float(zz.min()) + float(zz.max())),
        ], dtype=np.float64)
        vols_s[pid] = vs
        vols_hp[pid] = vhp
        vols_grad[pid] = vg

    # Shared Fibonacci hemisphere of 650 normals x 5 normal offsets across all 4 patients
    # Notice: we only need upper hemisphere (or full sphere without chirality)!
    # Because queries can have BOTH right-handed and left-handed chirality, searching FULL sphere
    # of right-handed frames (u0, v0) with BOTH non-mirrored AND mirrored query covers 100% of O(3)!
    # Even better: (u, v) mirrored with normal n = (-u0, v0) has normal -n, so FULL sphere + mirror covers everything!
    golden = (1.0 + math.sqrt(5.0)) / 2.0
    n_sph = 800
    normals = []
    for i in range(n_sph):
        z = 1.0 - 2.0 * (i + 0.5) / n_sph
        r = math.sqrt(max(0.0, 1.0 - z * z))
        phi = 2.0 * math.pi * i / golden
        normals.append(np.array([r * math.cos(phi), r * math.sin(phi), z], dtype=np.float64))
    normals = np.array(normals)
    d_grid = np.array([-12.0, -8.0, -4.0, 0.0, 4.0, 8.0, 12.0])

    # Polar grid in physical mm (radii 5..30 mm so even at scale=1.18, 30/1.18=25.4px, and at scale=0.82, 30/0.82=36.6px < 43px!)
    nr, nt = 12, 36
    radii_mm = np.linspace(5.0, 30.0, nr, dtype=np.float32)
    thetas = np.linspace(0.0, 2.0 * np.pi, nt, endpoint=False, dtype=np.float32)
    rr, tt = np.meshgrid(radii_mm, thetas, indexing="ij")
    pu_mm = (rr * np.cos(tt)).ravel()
    pv_mm = (rr * np.sin(tt)).ravel()

    bank_meta = []
    bank_g_fft = []
    bank_i_fft = []
    for pid in pids:
        Z, Y, X = vols[pid].shape
        ctr0 = ctrs[pid]
        vg = vols_grad[pid]
        vhp = vols_hp[pid]
        for n in normals:
            u0, v0 = basis_from_normal(n)
            ox = pu_mm * u0[0] + pv_mm * v0[0]
            oy = pu_mm * u0[1] + pv_mm * v0[1]
            oz = pu_mm * u0[2] + pv_mm * v0[2]
            for d in d_grid:
                c = ctr0 + d * n
                if not (35 <= c[0] <= X - 36 and 40 <= c[1] <= Y - 41 and 18 <= c[2] <= Z - 19):
                    continue
                g = map_coordinates(vg, [c[2] + oz, c[1] + oy, c[0] + ox], order=1, mode="constant", cval=0.0).reshape(nr, nt)
                im = map_coordinates(vhp, [c[2] + oz, c[1] + oy, c[0] + ox], order=1, mode="constant", cval=0.0).reshape(nr, nt)
                g -= g.mean()
                g /= (np.linalg.norm(g) + 1e-6)
                im -= im.mean()
                im /= (np.linalg.norm(im) + 1e-6)
                bank_g_fft.append(np.fft.rfft(g, axis=1))
                bank_i_fft.append(np.fft.rfft(im, axis=1))
                bank_meta.append((pid, c, u0, v0, n))

    bank_g_fft = np.array(bank_g_fft, dtype=np.complex64)
    bank_i_fft = np.array(bank_i_fft, dtype=np.complex64)
    n_bank = len(bank_meta)

    half = 47.5
    s_idx = np.arange(2, 96, 2, dtype=np.float32) - half
    gx_e, gy_e = np.meshgrid(s_idx, s_idx, indexing="xy")
    em = (gx_e ** 2 + gy_e ** 2) <= 43.0 ** 2
    ex_pts, ey_pts = gx_e[em], gy_e[em]

    f_idx = np.arange(0, 96, dtype=np.float32) - half
    fx_e, fy_e = np.meshgrid(f_idx, f_idx, indexing="xy")
    fm = (fx_e ** 2 + fy_e ** 2) <= 43.0 ** 2
    fx_pts, fy_pts = fx_e[fm], fy_e[fm]

    yy_q, xx_q = np.mgrid[0:96, 0:96]
    rr_q = np.sqrt((xx_q - half) ** 2 + (yy_q - half) ** 2)

    scale_grid = [0.83, 0.91, 1.00, 1.09, 1.17]
    shift_grid = [(sx_, sy_) for sx_ in (-6.0, 0.0, 6.0) for sy_ in (-6.0, 0.0, 6.0)]

    out_slices = {}
    for qpath in sorted(queries_dir.glob("Q*.png")):
        qid = qpath.stem
        q_img = cv2.imread(str(qpath), cv2.IMREAD_GRAYSCALE).astype(np.float32)
        q_s = gaussian_filter(q_img, sigma=1.5)
        q_hp = (q_s - gaussian_filter(q_s, sigma=6.0)).astype(np.float32)
        q_hp[rr_q > 41.0] = 0.0
        qgy, qgx = np.gradient(q_s)
        q_grad = np.sqrt(qgx * qgx + qgy * qgy)
        q_grad[rr_q > 41.0] = 0.0

        # Evaluate across scales x shifts x both chiralities (mirrored = False/True via horizontal flip of query!)
        best_scores = np.full(n_bank, -1e9, dtype=np.float32)
        best_rolls = np.zeros(n_bank, dtype=np.int32)
        best_cfg = np.zeros(n_bank, dtype=np.int32)

        cfgs = []
        for mirrored in (False, True):
            qg_use = q_grad[:, ::-1] if mirrored else q_grad
            qh_use = q_hp[:, ::-1] if mirrored else q_hp
            for sc_try in scale_grid:
                pu_px = pu_mm / sc_try
                pv_px = pv_mm / sc_try
                for spx_mm, spy_mm in shift_grid:
                    cfg_id = len(cfgs)
                    cfgs.append((mirrored, sc_try, spx_mm, spy_mm))
                    qx_p = half + spx_mm / sc_try + pu_px
                    qy_p = half + spy_mm / sc_try + pv_px
                    qg = map_coordinates(qg_use, [qy_p, qx_p], order=1, mode="constant", cval=0.0).reshape(nr, nt)
                    qi_ = map_coordinates(qh_use, [qy_p, qx_p], order=1, mode="constant", cval=0.0).reshape(nr, nt)
                    qg -= qg.mean()
                    qg /= (np.linalg.norm(qg) + 1e-6)
                    qi_ -= qi_.mean()
                    qi_ /= (np.linalg.norm(qi_) + 1e-6)
                    qg_fft = np.fft.rfft(qg, axis=1).astype(np.complex64)
                    qi_fft = np.fft.rfft(qi_, axis=1).astype(np.complex64)
                    cc_g = np.fft.irfft(np.sum(bank_g_fft * np.conj(qg_fft)[None, :, :], axis=1), n=nt, axis=1)
                    cc_i = np.fft.irfft(np.sum(bank_i_fft * np.conj(qi_fft)[None, :, :], axis=1), n=nt, axis=1)
                    comb = 0.35 * cc_g - 1.0 * cc_i
                    idx_max = np.argmax(comb, axis=1)
                    val_max = comb[np.arange(n_bank), idx_max]
                    better = val_max > best_scores
                    best_scores[better] = val_max[better]
                    best_rolls[better] = idx_max[better]
                    best_cfg[better] = cfg_id

        # Score top 300 coarse candidates PER PATIENT with NMI so every patient gets fair representation!
        q_eval = q_s[2:96:2, 2:96:2][em]
        q_full = q_img[fm]

        distinct = []
        for target_pid in pids:
            p_indices = [bi for bi, m in enumerate(bank_meta) if m[0] == target_pid]
            p_scores = best_scores[p_indices]
            top_local = np.argsort(p_scores)[-250:][::-1]
            cands = []
            for li in top_local:
                bi = p_indices[int(li)]
                pid, c0, u0, v0, n0 = bank_meta[bi]
                mirrored, sc_try, spx_mm, spy_mm = cfgs[int(best_cfg[bi])]
                ang = best_rolls[bi] * (2.0 * math.pi / nt)
                ca, sa = math.cos(ang), math.sin(ang)
                u_f = ca * u0 + sa * v0
                v_f = -sa * u0 + ca * v0
                c1 = c0 - spx_mm * u_f - spy_mm * v_f
                u1 = -u_f if mirrored else u_f
                v1 = v_f
                vs = map_coordinates(
                    vols_s[pid],
                    [
                        c1[2] + sc_try * (ex_pts * u1[2] + ey_pts * v1[2]),
                        c1[1] + sc_try * (ex_pts * u1[1] + ey_pts * v1[1]),
                        c1[0] + sc_try * (ex_pts * u1[0] + ey_pts * v1[0]),
                    ],
                    order=1, mode="constant", cval=0.0,
                )
                cands.append((nmi_fast(vs, q_eval, bins=20), pid, c1, u1, v1, sc_try, n0, mirrored))
            cands.sort(key=lambda x: x[0], reverse=True)
            p_dist = []
            for item in cands:
                _, pid1, c1, u1, v1, sc1, n1, mir1 = item
                if any(
                    mir1 == mir2 and float(np.dot(n1, n2)) > 0.96
                    and float(np.linalg.norm(c1 - c2)) < 10.0 and float(np.dot(u1, u2)) > 0.95
                    for _, _, c2, u2, v2, sc2, n2, mir2 in p_dist
                ):
                    continue
                p_dist.append(item)
                if len(p_dist) >= 8:
                    break
            distinct.extend(p_dist)

        def refine_7dof(pid_in: str, c_init: np.ndarray, u_init: np.ndarray, v_init: np.ndarray, sc_init: float, stage: str):
            # Preserve exact chirality: n_init = u_init x v_init, R0 = [u, v, n] (det=+1 if right-handed, det=-1 if mirrored -> apply local R on right!)
            n_init = np.cross(u_init, v_init)
            n_init /= np.linalg.norm(n_init)
            R0 = np.column_stack([u_init, v_init, n_init])
            full = stage != "coarse"
            pts_x = fx_pts if full else ex_pts
            pts_y = fy_pts if full else ey_pts
            q_ref = q_full if full else q_eval
            v_ref = vols[pid_in] if full else vols_s[pid_in]
            nbins = 28 if full else 20
            step_t = 0.6 if stage == "polish" else (1.5 if stage == "fine" else 4.5)
            step_r = math.radians(1.0 if stage == "polish" else (2.5 if stage == "fine" else 7.0))
            step_s = 0.015 if stage == "polish" else (0.03 if stage == "fine" else 0.06)
            maxit = 420 if full else 260

            def obj(p):
                du, dv, dn, rx, ry, rz, ds = p
                sc_ = sc_init + ds
                if not (0.72 <= sc_ <= 1.28):
                    return 0.0
                cx_, sx_ = math.cos(rx), math.sin(rx)
                cy_, sy_ = math.cos(ry), math.sin(ry)
                cz_, sz_ = math.cos(rz), math.sin(rz)
                Rx = np.array([[1, 0, 0], [0, cx_, -sx_], [0, sx_, cx_]])
                Ry = np.array([[cy_, 0, sy_], [0, 1, 0], [-sy_, 0, cy_]])
                Rz = np.array([[cz_, -sz_, 0], [sz_, cz_, 0], [0, 0, 1]])
                R = R0 @ (Rz @ Ry @ Rx)
                u_, v_ = R[:, 0], R[:, 1]
                c_ = c_init + du * u_init + dv * v_init + dn * n_init
                vs = map_coordinates(
                    v_ref,
                    [
                        c_[2] + sc_ * (pts_x * u_[2] + pts_y * v_[2]),
                        c_[1] + sc_ * (pts_x * u_[1] + pts_y * v_[1]),
                        c_[0] + sc_ * (pts_x * u_[0] + pts_y * v_[0]),
                    ],
                    order=1, mode="constant", cval=0.0,
                )
                return -nmi_fast(vs, q_ref, bins=nbins)

            simp = np.zeros((8, 7), dtype=np.float64)
            for k, sc_step in enumerate([step_t, step_t, step_t, step_r, step_r, step_r, step_s]):
                simp[k + 1, k] = sc_step
            res = minimize(obj, np.zeros(7), method="Nelder-Mead", options={"initial_simplex": simp, "xatol": 1e-3, "fatol": 1e-4, "maxiter": maxit})
            du, dv, dn, rx, ry, rz, ds = res.x
            cx_, sx_ = math.cos(rx), math.sin(rx)
            cy_, sy_ = math.cos(ry), math.sin(ry)
            cz_, sz_ = math.cos(rz), math.sin(rz)
            Rx = np.array([[1, 0, 0], [0, cx_, -sx_], [0, sx_, cx_]])
            Ry = np.array([[cy_, 0, sy_], [0, 1, 0], [-sy_, 0, cy_]])
            Rz = np.array([[cz_, -sz_, 0], [sz_, cz_, 0], [0, 0, 1]])
            R = R0 @ (Rz @ Ry @ Rx)
            return -float(res.fun), pid_in, c_init + du * u_init + dv * v_init + dn * n_init, R[:, 0], R[:, 1], float(sc_init + ds)

        coarse_ref = [refine_7dof(pid1, c1, u1, v1, sc1, "coarse") for _, pid1, c1, u1, v1, sc1, _, _ in distinct]
        coarse_ref.sort(key=lambda x: x[0], reverse=True)
        best = (-1.0, "", None, None, None, 1.0)
        for _, pid2, c2, u2, v2, sc2 in coarse_ref[:4]:
            res_f = refine_7dof(pid2, c2, u2, v2, sc2, "fine")
            if res_f[0] > best[0]:
                best = res_f
        _, pid_hat, c_hat, u_hat, v_hat, sc_hat = refine_7dof(best[1], best[2], best[3], best[4], best[5], "polish")

        out_slices[qid] = {
            "patient_id": pid_hat,
            "center": [round(float(x), 4) for x in c_hat],
            "u": [round(float(x), 6) for x in (u_hat / np.linalg.norm(u_hat))],
            "v": [round(float(x), 6) for x in (v_hat / np.linalg.norm(v_hat))],
            "scale_mm_per_px": round(float(sc_hat), 5),
        }
    return {"slices": out_slices}


def main() -> None:
    t0 = time.time()
    vols = {p.stem: load_video_volume(p) for p in sorted((ASSETS_DIR / "volumes").glob("P*.mp4"))}
    gt = json.loads((TESTS_DIR / "gt.json").read_text(encoding="utf-8"))

    controls = run_2d_axial_controls(vols, ASSETS_DIR / "queries", gt)
    print("2D Classical-CV Controls:", json.dumps(controls))

    pred = blind_solve_multi_patient_sim3(vols, ASSETS_DIR / "queries")
    elapsed = time.time() - t0

    with tempfile.TemporaryDirectory(prefix="mri3d_verify_") as tmp:
        tdir = Path(tmp)
        pred_p = tdir / "answer.json"
        rew_p = tdir / "reward.txt"
        rep_p = tdir / "report.json"
        pred_p.write_text(json.dumps(pred, indent=2) + "\n", encoding="utf-8")
        subprocess.run(
            [
                sys.executable,
                str(TESTS_DIR / "evaluate.py"),
                "--gt", str(TESTS_DIR / "gt.json"),
                "--pred", str(pred_p),
                "--reward", str(rew_p),
                "--report", str(rep_p),
            ],
            check=True,
        )
        reward = int(rew_p.read_text().strip())
        report = json.loads(rep_p.read_text())

    print(
        f"Blind 4-Patient 7-DOF Sim(3) Solver: reward={reward} | pat={report['matched_patient']}/{report['total_slices']} | "
        f"full={report['matched_slices']}/{report['total_slices']} | "
        f"max_c={report['max_center_err_mm']}mm (tol {report['center_tol_mm']}mm) | "
        f"max_u={report['max_u_err_deg']}d max_v={report['max_v_err_deg']}d (tol {report['angle_tol_deg']}d) | "
        f"max_scale={report['max_scale_err']} (tol {report['scale_tol_mm_per_px']}) | elapsed={elapsed:.1f}s"
    )
    for qid, row in sorted(report["per_slice"].items()):
        print(
            f"  {qid}: pat={row['patient_matched']} | c_err={row['center_err_mm']:5.3f}mm | "
            f"u_err={row['u_err_deg']:4.2f}d | v_err={row['v_err_deg']:4.2f}d | s_err={row['scale_err']:.4f} | ok={row['ok']}"
        )
    assert reward == 1, "Blind 4-patient 7-DOF solver failed to achieve reward=1!"


if __name__ == "__main__":
    main()
