#!/usr/bin/env bash
set -euo pipefail

python3 - <<'PY'
import json
import math
import os
from pathlib import Path
import cv2
import numpy as np
from scipy.ndimage import gaussian_filter, map_coordinates
from scipy.optimize import minimize

WS = Path(os.environ.get("VLE_WORKSPACE_DIR", "/workspace"))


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


def load_vol(mp4: Path) -> np.ndarray:
    cap = cv2.VideoCapture(str(mp4))
    fs = []
    while True:
        ok, fr = cap.read()
        if not ok:
            break
        fs.append(cv2.cvtColor(fr, cv2.COLOR_BGR2GRAY))
    cap.release()
    return np.stack(fs, axis=0).astype(np.float32)


def basis_from_normal(n: np.ndarray):
    n = n / np.linalg.norm(n)
    ref = np.array([0.0, 0.0, 1.0]) if abs(n[2]) < 0.9 else np.array([1.0, 0.0, 0.0])
    u0 = np.cross(ref, n)
    u0 /= np.linalg.norm(u0)
    v0 = np.cross(n, u0)
    return u0, v0


def solve() -> None:
    vols = {p.stem: load_vol(p) for p in sorted((WS / "volumes").glob("P*.mp4"))}
    pids = sorted(vols.keys())
    vols_s, vols_hp, vols_grad, ctrs = {}, {}, {}, {}
    for pid in pids:
        v = vols[pid]
        vs = gaussian_filter(v, sigma=1.5)
        vhp = (vs - gaussian_filter(vs, sigma=6.0)).astype(np.float32)
        gz, gy, gx = np.gradient(vs)
        vg = np.sqrt(gx * gx + gy * gy + gz * gz).astype(np.float32)
        zz, yy, xx = np.where(v > 20.0)
        ctrs[pid] = np.array([0.5 * (xx.min() + xx.max()), 0.5 * (yy.min() + yy.max()), 0.5 * (zz.min() + zz.max())], dtype=np.float64)
        vols_s[pid], vols_hp[pid], vols_grad[pid] = vs, vhp, vg

    golden = (1.0 + math.sqrt(5.0)) / 2.0
    n_sph = 800
    normals = np.array([
        [math.sqrt(max(0.0, 1.0 - (1.0 - 2.0 * (i + 0.5) / n_sph) ** 2)) * math.cos(2.0 * math.pi * i / golden),
         math.sqrt(max(0.0, 1.0 - (1.0 - 2.0 * (i + 0.5) / n_sph) ** 2)) * math.sin(2.0 * math.pi * i / golden),
         1.0 - 2.0 * (i + 0.5) / n_sph]
        for i in range(n_sph)
    ], dtype=np.float64)
    d_grid = np.array([-12.0, -8.0, -4.0, 0.0, 4.0, 8.0, 12.0])
    nr, nt = 12, 36
    radii_mm = np.linspace(5.0, 30.0, nr, dtype=np.float32)
    thetas = np.linspace(0.0, 2.0 * np.pi, nt, endpoint=False, dtype=np.float32)
    rr, tt = np.meshgrid(radii_mm, thetas, indexing="ij")
    pu_mm, pv_mm = (rr * np.cos(tt)).ravel(), (rr * np.sin(tt)).ravel()

    bank_meta, bank_g_fft, bank_i_fft = [], [], []
    for pid in pids:
        Z, Y, X = vols[pid].shape
        ctr0, vg, vhp = ctrs[pid], vols_grad[pid], vols_hp[pid]
        for n in normals:
            u0, v0 = basis_from_normal(n)
            ox, oy, oz = pu_mm * u0[0] + pv_mm * v0[0], pu_mm * u0[1] + pv_mm * v0[1], pu_mm * u0[2] + pv_mm * v0[2]
            for d in d_grid:
                c = ctr0 + d * n
                if not (35 <= c[0] <= X - 36 and 40 <= c[1] <= Y - 41 and 18 <= c[2] <= Z - 19):
                    continue
                g = map_coordinates(vg, [c[2] + oz, c[1] + oy, c[0] + ox], order=1, mode="constant", cval=0.0).reshape(nr, nt)
                im = map_coordinates(vhp, [c[2] + oz, c[1] + oy, c[0] + ox], order=1, mode="constant", cval=0.0).reshape(nr, nt)
                g = (g - g.mean()) / (np.linalg.norm(g) + 1e-6)
                im = (im - im.mean()) / (np.linalg.norm(im) + 1e-6)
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

    for qpath in sorted((WS / "queries").glob("Q*.png")):
        qid = qpath.stem
        q_img = cv2.imread(str(qpath), cv2.IMREAD_GRAYSCALE).astype(np.float32)
        q_s = gaussian_filter(q_img, sigma=1.5)
        q_hp = (q_s - gaussian_filter(q_s, sigma=6.0)).astype(np.float32)
        q_hp[rr_q > 41.0] = 0.0
        qgy, qgx = np.gradient(q_s)
        q_grad = np.sqrt(qgx * qgx + qgy * qgy)
        q_grad[rr_q > 41.0] = 0.0

        best_scores = np.full(n_bank, -1e9, dtype=np.float32)
        best_rolls = np.zeros(n_bank, dtype=np.int32)
        best_cfg = np.zeros(n_bank, dtype=np.int32)
        cfgs = []
        for mirrored in (False, True):
            qg_use = q_grad[:, ::-1] if mirrored else q_grad
            qh_use = q_hp[:, ::-1] if mirrored else q_hp
            for sc_try in scale_grid:
                pu_px, pv_px = pu_mm / sc_try, pv_mm / sc_try
                for spx_mm, spy_mm in shift_grid:
                    cfg_id = len(cfgs)
                    cfgs.append((mirrored, sc_try, spx_mm, spy_mm))
                    qx_p, qy_p = half + spx_mm / sc_try + pu_px, half + spy_mm / sc_try + pv_px
                    qg = map_coordinates(qg_use, [qy_p, qx_p], order=1, mode="constant", cval=0.0).reshape(nr, nt)
                    qi_ = map_coordinates(qh_use, [qy_p, qx_p], order=1, mode="constant", cval=0.0).reshape(nr, nt)
                    qg = (qg - qg.mean()) / (np.linalg.norm(qg) + 1e-6)
                    qi_ = (qi_ - qi_.mean()) / (np.linalg.norm(qi_) + 1e-6)
                    cc_g = np.fft.irfft(np.sum(bank_g_fft * np.conj(np.fft.rfft(qg, axis=1).astype(np.complex64))[None, :, :], axis=1), n=nt, axis=1)
                    cc_i = np.fft.irfft(np.sum(bank_i_fft * np.conj(np.fft.rfft(qi_, axis=1).astype(np.complex64))[None, :, :], axis=1), n=nt, axis=1)
                    comb = 0.35 * cc_g - 1.0 * cc_i
                    idx_max = np.argmax(comb, axis=1)
                    val_max = comb[np.arange(n_bank), idx_max]
                    better = val_max > best_scores
                    best_scores[better], best_rolls[better], best_cfg[better] = val_max[better], idx_max[better], cfg_id

        q_eval, q_full = q_s[2:96:2, 2:96:2][em], q_img[fm]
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
                u_f, v_f = ca * u0 + sa * v0, -sa * u0 + ca * v0
                c1 = c0 - spx_mm * u_f - spy_mm * v_f
                u1, v1 = (-u_f if mirrored else u_f), v_f
                vs = map_coordinates(vols_s[pid], [c1[2] + sc_try * (ex_pts * u1[2] + ey_pts * v1[2]), c1[1] + sc_try * (ex_pts * u1[1] + ey_pts * v1[1]), c1[0] + sc_try * (ex_pts * u1[0] + ey_pts * v1[0])], order=1, mode="constant", cval=0.0)
                cands.append((nmi_fast(vs, q_eval, bins=20), pid, c1, u1, v1, sc_try, n0, mirrored))
            cands.sort(key=lambda x: x[0], reverse=True)
            p_dist = []
            for item in cands:
                _, pid1, c1, u1, v1, sc1, n1, mir1 = item
                if any(mir1 == mir2 and float(np.dot(n1, n2)) > 0.96 and float(np.linalg.norm(c1 - c2)) < 10.0 and float(np.dot(u1, u2)) > 0.95 for _, _, c2, u2, v2, sc2, n2, mir2 in p_dist):
                    continue
                p_dist.append(item)
                if len(p_dist) >= 8:
                    break
            distinct.extend(p_dist)

        def refine_7dof(pid_in, c_init, u_init, v_init, sc_init, stage):
            n_init = np.cross(u_init, v_init)
            n_init /= np.linalg.norm(n_init)
            R0 = np.column_stack([u_init, v_init, n_init])
            full = stage != "coarse"
            pts_x, pts_y = (fx_pts, fy_pts) if full else (ex_pts, ey_pts)
            q_ref, v_ref = (q_full, vols[pid_in]) if full else (q_eval, vols_s[pid_in])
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
                R = R0 @ (np.array([[cz_, -sz_, 0], [sz_, cz_, 0], [0, 0, 1]]) @ np.array([[cy_, 0, sy_], [0, 1, 0], [-sy_, 0, cy_]]) @ np.array([[1, 0, 0], [0, cx_, -sx_], [0, sx_, cx_]]))
                u_, v_ = R[:, 0], R[:, 1]
                c_ = c_init + du * u_init + dv * v_init + dn * n_init
                vs = map_coordinates(v_ref, [c_[2] + sc_ * (pts_x * u_[2] + pts_y * v_[2]), c_[1] + sc_ * (pts_x * u_[1] + pts_y * v_[1]), c_[0] + sc_ * (pts_x * u_[0] + pts_y * v_[0])], order=1, mode="constant", cval=0.0)
                return -nmi_fast(vs, q_ref, bins=nbins)

            simp = np.zeros((8, 7), dtype=np.float64)
            for k, sc_step in enumerate([step_t, step_t, step_t, step_r, step_r, step_r, step_s]):
                simp[k + 1, k] = sc_step
            res = minimize(obj, np.zeros(7), method="Nelder-Mead", options={"initial_simplex": simp, "xatol": 1e-3, "fatol": 1e-4, "maxiter": maxit})
            du, dv, dn, rx, ry, rz, ds = res.x
            cx_, sx_ = math.cos(rx), math.sin(rx)
            cy_, sy_ = math.cos(ry), math.sin(ry)
            cz_, sz_ = math.cos(rz), math.sin(rz)
            R = R0 @ (np.array([[cz_, -sz_, 0], [sz_, cz_, 0], [0, 0, 1]]) @ np.array([[cy_, 0, sy_], [0, 1, 0], [-sy_, 0, cy_]]) @ np.array([[1, 0, 0], [0, cx_, -sx_], [0, sx_, cx_]]))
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

    (WS / "answer.json").write_text(json.dumps({"slices": out_slices}, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    solve()
PY
