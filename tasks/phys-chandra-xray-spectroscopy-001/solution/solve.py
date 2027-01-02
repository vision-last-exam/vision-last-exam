#!/usr/bin/env python3
"""Pure-pixel + X-ray astrophysics solver for `phys-chandra-xray-spectroscopy-001`.

Implements:
1. Anscombe Poisson variance-stabilizing root inversion (`C_t = c_max_counts * (I_t / 255)^2`)
   over 64 100-eV ACIS pulse-height channels (`E_t = 0.60 + 0.10*t keV`, `[0.55, 6.95) keV`).
2. Connected-component isolation of the primary extended X-ray nebula/remnant/cluster
   (rejecting detached external field AGNs), coupled PSF concentration (`r <= 5 px` vs `(5, 10] px`)
   and continuum-vs-line spectroscopy (`line_frac <= 0.28`) to localize interior relativistic
   continuum point sources (`compact_continuum_xy`) vs shocked thermal knots & cluster cores.
3. Compact-source-excised (`r > 10 px`), outer-sky-subtracted diffuse nebula spectroscopy
   recovering `diffuse_median_energy_kev` and log-continuum-subtracted Iron K-shell emission
   (`has_diffuse_fe_k_line` across `[6.02, 6.78] keV`, covering rest-frame & redshifted Fe XXV).
4. Adaptive-PSF (`3.6-6.8 px`), neighbor-peak-masked concentric-annulus background subtraction
   with upper-quartile sector trimming to recover `dominant_spectral_feature` (via continuum-
   normalized Equivalent Width across 6 K/L-shell complexes vs featureless continuum),
   `net_hardness_ratio`, and `net_median_energy_kev` at all 36 localized probes.
"""
from __future__ import annotations

import json
import math
import subprocess
from pathlib import Path

import numpy as np
from scipy.ndimage import (
    binary_fill_holes,
    gaussian_filter,
    gaussian_filter1d,
    grey_opening,
    label,
    maximum_filter,
)

EBINS = np.linspace(550.0, 6950.0, 65)
EC = 0.5 * (EBINS[:-1] + EBINS[1:]) / 1000.0  # 0.60 .. 6.90 keV

LINE_COMPLEXES = [
    ("O_VIII",  0.58, 0.72),
    ("Fe_L_Ne", 0.78, 1.12),
    ("Si_XIII", 1.76, 1.98),
]


def decode_xray_cube_mp4(mp4_path: Path, c_max_counts: float) -> np.ndarray:
    cmd = ["ffmpeg", "-v", "error", "-i", str(mp4_path), "-f", "rawvideo", "-pix_fmt", "rgb24", "-"]
    raw = subprocess.check_output(cmd)
    rgb = np.frombuffer(raw, dtype=np.uint8).reshape(64, 384, 384, 3)
    lum = rgb.mean(axis=3, dtype=np.float64) / 255.0
    return float(c_max_counts) * (lum * lum)


def detect_compact_peaks(cb: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    tot = cb.sum(0)
    hard = cb[20:].sum(0)
    dog_t = np.maximum(0.0, gaussian_filter(tot, 1.3) - gaussian_filter(tot, 5.2))
    dog_h = np.maximum(0.0, gaussian_filter(hard, 1.3) - gaussian_filter(hard, 5.2))
    smap = dog_t / np.sqrt(gaussian_filter(tot, 5.2) + 9.0) + 1.8 * dog_h / np.sqrt(gaussian_filter(hard, 5.2) + 4.0)
    pks = (smap == maximum_filter(smap, size=7)) & (smap > 5.0)
    return pks, smap


def solve_cube(cb: np.ndarray) -> dict:
    tot = cb.sum(0)
    hard = cb[25:].sum(0)
    sm_neb = gaussian_filter(tot, 9.0)
    bg25 = float(np.percentile(sm_neb, 25))
    raw_neb = binary_fill_holes(sm_neb >= bg25 + 0.05 * (sm_neb.max() - bg25))
    lbl, nlab = label(raw_neb)
    best_lb = max(range(1, nlab + 1), key=lambda k: float(tot[lbl == k].sum()))
    neb = gaussian_filter((lbl == best_lb).astype(float), 3.0) > 0.25

    dog_t = np.maximum(0.0, gaussian_filter(tot, 1.4) - gaussian_filter(tot, 5.5))
    dog_h = np.maximum(0.0, gaussian_filter(hard, 1.4) - gaussian_filter(hard, 5.5))
    smap = dog_t / np.sqrt(gaussian_filter(tot, 5.5) + 9.0) + 1.8 * dog_h / np.sqrt(gaussian_filter(hard, 5.5) + 4.0)
    yy, xx = np.mgrid[:384, :384]
    in_b = (xx >= 12) & (xx < 372) & (yy >= 12) & (yy < 372)
    lmax = (smap == maximum_filter(smap, size=11)) & neb & in_b & (smap > 8.5)
    ys, xs = np.nonzero(lmax)

    best_cco_xy = None
    for idx in np.argsort(smap[ys, xs])[::-1]:
        ry, rx = int(ys[idx]), int(xs[idx])
        rr = np.hypot(xx - rx, yy - ry)
        ap, ring, ann = rr <= 5.0, (rr > 5.0) & (rr <= 10.0), (rr >= 11.0) & (rr <= 18.0)
        net = cb[:, ap].sum(1) - cb[:, ann].sum(1) * (ap.sum() / ann.sum())
        sring = cb[:, ring].sum(1) - cb[:, ann].sum(1) * (ring.sum() / ann.sum())
        nsum = float(np.maximum(0.0, net).sum())
        conc = nsum / (nsum + max(0.0, float(sring.sum())) + 1.0)
        pnet = gaussian_filter1d(np.maximum(0.0, net), 0.9)
        cont = gaussian_filter1d(np.minimum(pnet, grey_opening(pnet, size=7)), 1.6)
        lf = float(np.maximum(0.0, pnet - cont).sum() / (pnet.sum() + 1.0))
        if conc >= 0.76 and lf <= 0.28 and nsum >= 380.0:
            wpatch = np.maximum(0.0, dog_t + 1.8 * dog_h) * (rr <= 3.5)
            ws = float(wpatch.sum())
            cx_f = float((wpatch * xx).sum() / ws) if ws > 0 else float(rx)
            cy_f = float((wpatch * yy).sum() / ws) if ws > 0 else float(ry)
            best_cco_xy = [round(cx_f, 2), round(cy_f, 2)]
            break

    diff_m = neb.copy()
    if best_cco_xy is not None:
        diff_m &= np.hypot(xx - best_cco_xy[0], yy - best_cco_xy[1]) > 10.0
    if int(diff_m.sum()) < 200:
        py0, px0 = np.unravel_index(int(np.argmax(sm_neb)), sm_neb.shape)
        rr0 = np.hypot(xx - px0, yy - py0)
        diff_m = (rr0 > 10.0) & (rr0 <= 80.0)
    out_sky = lbl == 0
    bg_m = out_sky & (sm_neb <= np.percentile(sm_neb[out_sky], 60))

    sp = np.maximum(0.0, cb[:, diff_m].sum(1) - cb[:, bg_m].sum(1) * (diff_m.sum() / max(1, bg_m.sum())))
    cs = np.cumsum(sp)
    med_e = float(np.interp(0.5 * cs[-1], cs, EC)) if cs[-1] > 0 else 1.5

    cw = (EC >= 4.30) & (EC <= 5.85) & (sp > 1.0)
    fw = (EC >= 6.02) & (EC <= 6.78)
    if int(cw.sum()) >= 5:
        p = np.polyfit(EC[cw], np.log(sp[cw]), 1)
        pred_f = np.exp(np.polyval(p, EC[fw]))
    else:
        pred_f = np.zeros(int(fw.sum()))
    snr_fek = float((sp[fw] - pred_f).sum()) / math.sqrt(
        max(float(pred_f.sum()) + float(cb[fw][:, bg_m].sum()) * (diff_m.sum() / max(1, bg_m.sum())), 4.0)
    )
    return {
        "has_interior_compact_continuum": best_cco_xy is not None,
        "compact_continuum_xy": best_cco_xy,
        "diffuse_median_energy_kev": round(med_e, 3),
        "has_diffuse_fe_k_line": bool(snr_fek >= 14.5),
    }


def solve_probe(cb: np.ndarray, px: int, py: int, peak_mask: np.ndarray | None = None) -> dict:
    yy, xx = np.mgrid[:384, :384]
    rr = np.hypot(xx - px, yy - py)
    tot = cb.sum(0)
    if peak_mask is None:
        peak_mask, _ = detect_compact_peaks(cb)

    other_pks = peak_mask & (rr > 4.5)
    excl_mask = gaussian_filter(other_pks.astype(float), 2.2) > 0.08

    clean_outer = (rr >= 11.0) & (rr <= 18.0) & (~excl_mask)
    bg_est = float(np.median(tot[clean_outer])) if np.any(clean_outer) else float(np.median(tot[(rr >= 11.0) & (rr <= 18.0)]))
    sub_loc = np.maximum(0.0, tot - bg_est)
    has_close_nbr = bool(np.any(other_pks & (rr <= 9.5)))
    f35 = float(sub_loc[rr <= 3.5].sum())
    f75 = float(sub_loc[rr <= 7.5].sum())
    if has_close_nbr:
        r_ap, r_in, r_out = 3.6, 8.5, 16.0
    elif f75 > 80.0 and (f35 / (f75 + 1e-6)) < 0.58:
        r_ap, r_in, r_out = 6.8, 10.5, 18.0
    else:
        r_ap, r_in, r_out = 4.8, 9.0, 16.5

    ap_m = rr <= r_ap
    ann_m = (rr >= r_in) & (rr <= r_out) & (~excl_mask)
    if int(ann_m.sum()) < 40:
        ann_m = (rr >= r_in) & (rr <= r_out)

    ann_vals = cb[:, ann_m]
    q75 = np.percentile(ann_vals, 75, axis=1, keepdims=True)
    keep_a = ann_vals <= np.maximum(q75, 1.0)
    bg_per_px = np.array([
        float(ann_vals[c, keep_a[c]].mean()) if np.any(keep_a[c]) else float(ann_vals[c].mean())
        for c in range(cb.shape[0])
    ])
    net = cb[:, ap_m].sum(1) - bg_per_px * float(ap_m.sum())
    pnet = np.maximum(0.0, net)
    tot_net = float(pnet.sum())
    if tot_net < 1e-6:
        return {
            "dominant_spectral_feature": "continuum",
            "net_hardness_ratio": 0.0,
            "net_median_energy_kev": 1.5,
        }

    p_sm = gaussian_filter1d(pnet, 0.9)
    cont = gaussian_filter1d(np.minimum(p_sm, grey_opening(p_sm, size=7)), 1.6)
    line_exc = np.maximum(0.0, p_sm - cont)

    # Compute continuum-normalized Equivalent Width (in keV, dE = 0.10 keV/bin) + Poisson SNR per complex!
    ew_scores = {}
    snr_scores = {}
    flux_scores = {}
    mean_bin_flux = tot_net / 64.0
    for cname, e0, e1 in LINE_COMPLEXES:
        w = (EC >= e0) & (EC <= e1)
        if cname == "Fe_K":
            cw = (EC >= 4.20) & (EC <= 5.85) & (pnet > 0.5)
            if int(cw.sum()) >= 4:
                pr = np.exp(np.polyval(np.polyfit(EC[cw], np.log(pnet[cw] + 0.2), 1), EC[w]))
                f_line = float(np.maximum(0.0, pnet[w] - pr).sum())
                c_dens = max(float(pr.mean()), 0.025 * mean_bin_flux)
            else:
                f_line = float(line_exc[w].sum())
                c_dens = max(float(cont[w].mean()), 0.025 * mean_bin_flux)
        else:
            f_line = float(line_exc[w].sum())
            c_dens = max(float(cont[w].mean()), 0.04 * mean_bin_flux)
        flux_scores[cname] = f_line
        snr_scores[cname] = f_line / math.sqrt(max(float(cb[w][:, ap_m].sum()), 4.0))
        ew_scores[cname] = 0.10 * f_line / (c_dens + 1e-6) if snr_scores[cname] >= 4.5 else 0.0

    line_frac = sum(flux_scores.values()) / tot_net
    ranked_ew = sorted(ew_scores.items(), key=lambda kv: kv[1], reverse=True)
    top_name, top_ew = ranked_ew[0]
    dom = "continuum" if (line_frac < 0.24 or top_ew < 0.18) else top_name

    s_net = float(pnet[:15].sum())
    h_net = float(pnet[15:].sum())
    hr = (h_net - s_net) / (h_net + s_net + 1e-9)
    cs = np.cumsum(pnet)
    med_e = float(np.interp(0.5 * cs[-1], cs, EC))
    return {
        "dominant_spectral_feature": dom,
        "net_hardness_ratio": round(float(hr), 3),
        "net_median_energy_kev": round(float(med_e), 3),
    }


def solve_workspace(workspace: Path = Path("/workspace"), out_json: Path = Path("/workspace/answer.json")) -> dict:
    qdoc = json.loads((workspace / "xray_queries.json").read_text(encoding="utf-8"))
    vdir = workspace / "videos" if (workspace / "videos").exists() else workspace

    cubes_out = {}
    loaded = {}
    pks_cache = {}
    for cid, cinfo in sorted(qdoc["cubes"].items()):
        cb = decode_xray_cube_mp4(vdir / f"{cid}.mp4", float(cinfo["c_max_counts"]))
        loaded[cid] = cb
        pks_cache[cid], _ = detect_compact_peaks(cb)
        cubes_out[cid] = solve_cube(cb)

    probes_out = {}
    for pid, pinfo in sorted(qdoc["spectral_probes"].items()):
        cid = pinfo["cube_id"]
        probes_out[pid] = solve_probe(loaded[cid], int(pinfo["pixel_x"]), int(pinfo["pixel_y"]), pks_cache[cid])

    ans = {"cubes": cubes_out, "spectral_probes": probes_out}
    out_json.write_text(json.dumps(ans, indent=2) + "\n", encoding="utf-8")
    return ans


if __name__ == "__main__":
    solve_workspace()
