#!/usr/bin/env python3
"""@WangRongsheng-style 36-setting mirror-disambiguation uniqueness audit for
med-histology-stack-001, run directly on the delivered PNGs.

For every ground-truth pair (ref_k, mid_gt) and (ref_k, ihc_gt):
  - Grid: 6 channels x 3 proper (0,0)-kernel Gaussian scales x 2 metrics = 36 settings.
    Channels: GrayInv, LAB-L, LumenSoft, InvRed, RuifH-InvR, GradMag
    Scales (sigma at ref=120 / 96 px): (0.5, 1.5, 3.0)
    Metrics: MaskedNCC (inscribed circular mask, ZERO skipped angles, 72 angles x full sliding)
             NMI-24 (percentile-robust 24-bin no-wrap sliding disk, 72 angles)
  - Compares best valid score S_true (true chirality, |theta - gt_theta| <= 25 deg)
    against best opposite-mirror score S_opp (opposite chirality, UNCONSTRAINED
    over all 0-360 deg and all valid translations inside ref).
  - Also evaluates:
    * Alternate 36-setting IHC grid replacing RuifH-InvR with RuifH-BmR.
    * noGrad_30 and NCC_noGrad_15 subsets (excluding GradMag).
    * 18-setting zero-bleed overlap-masked MaskedNCC on (mid_gt_aligned, ihc_gt).
    * 18-setting scale-normalized conditional disambiguation ihc | (ref + mid),
      holding ref and mid at ground truth and testing flipping ihc alone
      (using z-normalized 0.5*z(ref->ihc) + 0.5*z(mid_gt_aligned->ihc) scores
      across all 72 angles x 2 chiralities per setting, never summing raw
      NCC/NMI scales or testing double-flips).
"""

from __future__ import annotations

import json
import math
from pathlib import Path
from typing import Any

import cv2
import numpy as np
from PIL import Image

TASK_DIR = Path(__file__).resolve().parent.parent
ASSETS_DIR = TASK_DIR / "environment" / "assets"
GT_PATH = TASK_DIR / "tests" / "gt.json"
OUT_JSON = Path(__file__).resolve().parent / "mirror_uniqueness_results.json"

CHANNELS = ("GrayInv", "LAB-L", "LumenSoft", "InvRed", "RuifH-InvR", "GradMag")
CHANNELS_ALT_BMR = ("GrayInv", "LAB-L", "LumenSoft", "InvRed", "RuifH-BmR", "GradMag")
SIGMAS = (0.5, 1.5, 3.0)
TOL_DEG = 25.0


def hem_od(rgb: np.ndarray) -> np.ndarray:
    od = -np.log(np.clip(rgb.astype(np.float32) / 255.0, 1.0 / 255.0, 1.0))
    h_vec = np.array([0.650, 0.704, 0.286], dtype=np.float32)
    e_vec = np.array([0.072, 0.990, 0.105], dtype=np.float32)
    mat = np.stack([h_vec, e_vec, np.cross(h_vec, e_vec)], axis=0)
    mat = mat / np.linalg.norm(mat, axis=1, keepdims=True)
    return np.clip((od.reshape(-1, 3) @ np.linalg.inv(mat))[:, 0].reshape(rgb.shape[:2]), 0.0, None).astype(np.float32)


def make_chan(rgb: np.ndarray, ch: str, is_ihc: bool, sigma: float) -> np.ndarray:
    if ch == "GrayInv":
        x = 1.0 - cv2.cvtColor(rgb, cv2.COLOR_RGB2GRAY).astype(np.float32) / 255.0
    elif ch == "LAB-L":
        x = 1.0 - cv2.cvtColor(rgb, cv2.COLOR_RGB2LAB)[:, :, 0].astype(np.float32) / 255.0
    elif ch == "LumenSoft":
        hsv = cv2.cvtColor(rgb, cv2.COLOR_RGB2HSV)
        lum = (hsv[:, :, 2].astype(np.float32) / 255.0) * (1.0 - hsv[:, :, 1].astype(np.float32) / 255.0)
        p10, p95 = np.percentile(lum, [10, 95])
        x = np.clip((lum - p10) / (p95 - p10 + 1e-6), 0.0, 1.0).astype(np.float32)
    elif ch == "InvRed":
        x = 1.0 - rgb[:, :, 0].astype(np.float32) / 255.0
    elif ch == "RuifH-InvR":
        x = (1.0 - rgb[:, :, 0].astype(np.float32) / 255.0) if is_ihc else hem_od(rgb)
    elif ch == "RuifH-BmR":
        x = ((rgb[:, :, 2].astype(np.float32) - rgb[:, :, 0].astype(np.float32)) / 255.0) if is_ihc else hem_od(rgb)
    elif ch == "GradMag":
        g = cv2.cvtColor(rgb, cv2.COLOR_RGB2GRAY).astype(np.float32)
        x = cv2.magnitude(cv2.Sobel(g, cv2.CV_32F, 1, 0, ksize=3), cv2.Sobel(g, cv2.CV_32F, 0, 1, ksize=3))
    else:
        raise ValueError(f"Unknown channel: {ch}")
    if sigma > 0.0:
        x = cv2.GaussianBlur(x, (0, 0), sigma)
    return x.astype(np.float32)


def ang_err(a: float, b: float) -> float:
    d = abs(a - b) % 360.0
    return min(d, 360.0 - d)


def q24(x: np.ndarray) -> np.ndarray:
    lo, hi = np.percentile(x, [1, 99])
    return np.clip(((x - lo) / (hi - lo + 1e-9) * 24.0).astype(np.int32), 0, 23)


def masked_ncc_disk_slide(
    fa: np.ndarray,
    fb: np.ndarray,
    gt_fl: bool,
    gt_ang: float,
) -> tuple[float, float, float]:
    """Inscribed circular-mask sliding NCC over all 72 orientations x 2 chiralities."""
    ha, wa = fa.shape
    hb, wb = fb.shape
    r_m = int(math.floor(min(hb, wb) * 0.48))
    d_m = 2 * r_m
    assert d_m < ha and d_m < wa, f"template {d_m} >= ref {ha}"
    yy, xx = np.ogrid[:d_m, :d_m]
    cm = ((xx - r_m + 0.5) ** 2 + (yy - r_m + 0.5) ** 2 <= (r_m - 0.5) ** 2).astype(np.uint8)
    s_true = -1e9
    s_opp = -1e9
    ang_opp = 0.0
    for fl in (False, True):
        b0 = fb[:, ::-1].copy() if fl else fb
        for a in np.linspace(0.0, 360.0, 72, endpoint=False):
            mat = cv2.getRotationMatrix2D(((wb - 1) / 2.0, (hb - 1) / 2.0), float(a), 1.0)
            br = cv2.warpAffine(b0, mat, (wb, hb), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
            cy, cx = hb // 2, wb // 2
            bt = br[cy - r_m : cy + r_m, cx - r_m : cx + r_m]
            res = np.nan_to_num(
                cv2.matchTemplate(fa, bt, cv2.TM_CCOEFF_NORMED, mask=cm),
                nan=-1.0,
                posinf=-1.0,
                neginf=-1.0,
            )
            mx = float(res.max())
            if fl == gt_fl:
                if ang_err(float(a), gt_ang) <= TOL_DEG and mx > s_true:
                    s_true = mx
            elif mx > s_opp:
                s_opp = mx
                ang_opp = float(a)
    return s_true, s_opp, ang_opp


def masked_ncc_pose_vec(fa: np.ndarray, fb: np.ndarray) -> np.ndarray:
    """Return max-over-shift MaskedNCC for all (2 chiralities x 72 angles) = 144 poses."""
    ha, wa = fa.shape
    hb, wb = fb.shape
    r_m = int(math.floor(min(hb, wb) * 0.48))
    d_m = 2 * r_m
    yy, xx = np.ogrid[:d_m, :d_m]
    cm = ((xx - r_m + 0.5) ** 2 + (yy - r_m + 0.5) ** 2 <= (r_m - 0.5) ** 2).astype(np.uint8)
    out = np.full((2, 72), -1.0, dtype=np.float32)
    for fi, fl in enumerate((False, True)):
        b0 = fb[:, ::-1].copy() if fl else fb
        for ai, a in enumerate(np.linspace(0.0, 360.0, 72, endpoint=False)):
            mat = cv2.getRotationMatrix2D(((wb - 1) / 2.0, (hb - 1) / 2.0), float(a), 1.0)
            br = cv2.warpAffine(b0, mat, (wb, hb), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
            cy, cx = hb // 2, wb // 2
            bt = br[cy - r_m : cy + r_m, cx - r_m : cx + r_m]
            res = np.nan_to_num(
                cv2.matchTemplate(fa, bt, cv2.TM_CCOEFF_NORMED, mask=cm),
                nan=-1.0,
                posinf=-1.0,
                neginf=-1.0,
            )
            out[fi, ai] = float(res.max())
    return out


def overlap_ncc_pose_vec(fa_al: np.ndarray, ma_al: np.ndarray, fb: np.ndarray) -> np.ndarray:
    """Return max-over-shift zero-bleed overlap NCC for all (2 x 72) poses."""
    ha, wa = fa_al.shape
    hb, wb = fb.shape
    max_sh = max(2, int(round(hb * 0.30)))
    step = max(2, hb // 16)
    shifts = [(sy, sx) for sy in range(-max_sh, max_sh + 1, step) for sx in range(-max_sh, max_sh + 1, step)]
    min_ov = 0.40 * float(hb * wb)
    out = np.full((2, 72), -1.0, dtype=np.float32)
    for fi, fl in enumerate((False, True)):
        b0 = fb[:, ::-1].copy() if fl else fb
        for ai, a in enumerate(np.linspace(0.0, 360.0, 72, endpoint=False)):
            mat = cv2.getRotationMatrix2D(((wb - 1) / 2.0, (hb - 1) / 2.0), float(a), 1.0)
            br = cv2.warpAffine(b0, mat, (wb, hb), flags=cv2.INTER_LINEAR, borderValue=0)
            mr = cv2.warpAffine(np.ones((hb, wb), np.uint8), mat, (wb, hb), flags=cv2.INTER_NEAREST, borderValue=0) > 0
            mx = -1.0
            for sy, sx in shifts:
                y0a, y1a = max(0, sy), min(ha, hb + sy)
                x0a, x1a = max(0, sx), min(wa, wb + sx)
                y0b, y1b = max(0, -sy), min(hb, ha - sy)
                x0b, x1b = max(0, -sx), min(wb, wa - sx)
                m = ma_al[y0a:y1a, x0a:x1a] & mr[y0b:y1b, x0b:x1b]
                if float(m.sum()) < min_ov:
                    continue
                va = fa_al[y0a:y1a, x0a:x1a][m]
                vb = br[y0b:y1b, x0b:x1b][m]
                va = va - va.mean()
                vb = vb - vb.mean()
                c = float(np.dot(va, vb) / (float(np.linalg.norm(va)) * float(np.linalg.norm(vb)) + 1e-9))
                if c > mx:
                    mx = c
            out[fi, ai] = mx
    return out


def nmi24_disk_slide(
    fa: np.ndarray,
    fb: np.ndarray,
    gt_fl: bool,
    gt_ang: float,
    step: int = 2,
) -> tuple[float, float, float]:
    """No-wrap sliding 24-bin NMI over all 72 orientations x 2 chiralities."""
    ha, wa = fa.shape
    hb, wb = fb.shape
    r_m = int(math.floor(min(hb, wb) * 0.45))
    d_m = 2 * r_m
    yy, xx = np.ogrid[:d_m, :d_m]
    cm = (xx - r_m + 0.5) ** 2 + (yy - r_m + 0.5) ** 2 <= (r_m - 0.5) ** 2
    qa = q24(fa)
    wins: list[np.ndarray] = []
    w_ents: list[float] = []
    for y0 in range(0, ha - d_m + 1, step):
        for x0 in range(0, wa - d_m + 1, step):
            w = qa[y0 : y0 + d_m, x0 : x0 + d_m][cm]
            h = np.bincount(w, minlength=24)
            p = h[h > 0] / float(w.size)
            wins.append(w * 24)
            w_ents.append(float(-np.sum(p * np.log(p))))
    inv_n = 1.0 / float(wins[0].size)

    s_true = -1e9
    s_opp = -1e9
    ang_opp = 0.0
    for fl in (False, True):
        b0 = fb[:, ::-1].copy() if fl else fb
        is_opp = fl != gt_fl
        for a in np.linspace(0.0, 360.0, 72, endpoint=False):
            if not is_opp and ang_err(float(a), gt_ang) > TOL_DEG:
                continue
            mat = cv2.getRotationMatrix2D(((wb - 1) / 2.0, (hb - 1) / 2.0), float(a), 1.0)
            br = cv2.warpAffine(b0, mat, (wb, hb), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
            qb = q24(br[hb // 2 - r_m : hb // 2 + r_m, wb // 2 - r_m : wb // 2 + r_m][cm])
            hb_c = np.bincount(qb, minlength=24)
            pb = hb_c[hb_c > 0] * inv_n
            hb_ent = float(-np.sum(pb * np.log(pb)))
            bv = -1e9
            for wi, wq in enumerate(wins):
                h = np.bincount(wq + qb, minlength=576)
                p = h[h > 0] * inv_n
                v = (w_ents[wi] + hb_ent) / (float(-np.sum(p * np.log(p))) + 1e-12)
                if v > bv:
                    bv = v
            if is_opp:
                if bv > s_opp:
                    s_opp = bv
                    ang_opp = float(a)
            elif bv > s_true:
                s_true = bv
    return s_true, s_opp, ang_opp


def overlap_masked_ncc(
    fa_al: np.ndarray,
    ma_al: np.ndarray,
    fb: np.ndarray,
    gt_fl: bool,
    gt_ang: float,
) -> tuple[float, float]:
    """Zero-bleed valid-overlap Pearson NCC between aligned mid and ihc across +-35% shifts."""
    ha, wa = fa_al.shape
    hb, wb = fb.shape
    max_sh = max(2, int(round(hb * 0.30)))
    step = max(2, hb // 16)
    shifts = [(sy, sx) for sy in range(-max_sh, max_sh + 1, step) for sx in range(-max_sh, max_sh + 1, step)]
    min_ov = 0.40 * float(hb * wb)
    s_true = -1e9
    s_opp = -1e9
    for fl in (False, True):
        b0 = fb[:, ::-1].copy() if fl else fb
        is_opp = fl != gt_fl
        for a in np.linspace(0.0, 360.0, 72, endpoint=False):
            if not is_opp and ang_err(float(a), gt_ang) > TOL_DEG:
                continue
            mat = cv2.getRotationMatrix2D(((wb - 1) / 2.0, (hb - 1) / 2.0), float(a), 1.0)
            br = cv2.warpAffine(b0, mat, (wb, hb), flags=cv2.INTER_LINEAR, borderValue=0)
            mr = cv2.warpAffine(np.ones((hb, wb), np.uint8), mat, (wb, hb), flags=cv2.INTER_NEAREST, borderValue=0) > 0
            mx = -1e9
            for sy, sx in shifts:
                y0a, y1a = max(0, sy), min(ha, hb + sy)
                x0a, x1a = max(0, sx), min(wa, wb + sx)
                y0b, y1b = max(0, -sy), min(hb, ha - sy)
                x0b, x1b = max(0, -sx), min(wb, wa - sx)
                m = ma_al[y0a:y1a, x0a:x1a] & mr[y0b:y1b, x0b:x1b]
                if float(m.sum()) < min_ov:
                    continue
                va = fa_al[y0a:y1a, x0a:x1a][m]
                vb = br[y0b:y1b, x0b:x1b][m]
                va = va - va.mean()
                vb = vb - vb.mean()
                c = float(np.dot(va, vb) / (float(np.linalg.norm(va)) * float(np.linalg.norm(vb)) + 1e-9))
                if c > mx:
                    mx = c
            if is_opp:
                s_opp = max(s_opp, mx)
            else:
                s_true = max(s_true, mx)
    return s_true, s_opp


def main() -> int:
    gt = json.loads(GT_PATH.read_text(encoding="utf-8"))
    ref_ids: list[str] = list(gt["ref_ids"])
    gmap: dict[str, dict[str, Any]] = gt["ground_truth"]
    angles = np.linspace(0.0, 360.0, 72, endpoint=False)

    results: dict[str, Any] = {
        "task_id": gt["task_id"],
        "protocol": {
            "channels": list(CHANNELS),
            "channels_alt_bmr": list(CHANNELS_ALT_BMR),
            "sigmas_gaussian_0_0": list(SIGMAS),
            "metrics": ["MaskedNCC_inscribed_disk_72ang_full_slide", "NMI24_disk_72ang_step2_full_slide"],
            "settings_per_pair": 36,
            "true_valid_angle_tol_deg": TOL_DEG,
            "opposite_mirror_search": "unconstrained 0-360 deg x all valid translations inside ref",
            "conditional_3sec_note": "Independent chirality check: holds ref & mid at GT and flips ihc alone using z-normalized 0.5*z(ref->ihc)+0.5*z(mid_gt_aligned->ihc) across 18 MaskedNCC settings (no raw NCC/NMI summation, no double-flip test).",
        },
        "mid_ref": {},
        "ihc_ref": {},
        "ihc_ref_alt_bmr": {},
        "ihc_from_mid_18_ncc": {},
        "ihc_given_ref_plus_mid_18_ncc": {},
    }

    for rid in ref_ids:
        e = gmap[rid]
        ref_im = np.array(Image.open(ASSETS_DIR / "ref" / f"{rid}.png").convert("RGB"))
        mid_im = np.array(Image.open(ASSETS_DIR / "mid" / f"{e['mid_id']}.png").convert("RGB"))
        ihc_im = np.array(Image.open(ASSETS_DIR / "ihc" / f"{e['ihc_id']}.png").convert("RGB"))

        m_fl = str(e["mid_chirality"]) == "flipped"
        m_ang = float(e["mid_ccw_deg"])
        i_fl = str(e["ihc_chirality"]) == "flipped"
        i_ang = float(e["ihc_ccw_deg"])
        i_fi = 1 if i_fl else 0
        valid_i = np.array([ang_err(float(a), i_ang) <= TOL_DEG for a in angles], dtype=bool)

        sub_ncc_sz = int(round(120 * mid_im.shape[0] / float(ref_im.shape[0])))
        sub_nmi_sz = int(round(96 * mid_im.shape[0] / float(ref_im.shape[0])))
        r120 = cv2.resize(ref_im, (120, 120), interpolation=cv2.INTER_AREA)
        m80 = cv2.resize(mid_im, (sub_ncc_sz, sub_ncc_sz), interpolation=cv2.INTER_AREA)
        i80 = cv2.resize(ihc_im, (sub_ncc_sz, sub_ncc_sz), interpolation=cv2.INTER_AREA)
        r96 = cv2.resize(ref_im, (96, 96), interpolation=cv2.INTER_AREA)
        m64 = cv2.resize(mid_im, (sub_nmi_sz, sub_nmi_sz), interpolation=cv2.INTER_AREA)
        i64 = cv2.resize(ihc_im, (sub_nmi_sz, sub_nmi_sz), interpolation=cv2.INTER_AREA)

        pair_details: dict[str, dict[str, Any]] = {}
        for mode, ch_list, tb_ncc, tb_nmi, gt_fl, gt_ang, is_ihc in (
            ("mid_ref", CHANNELS, m80, m64, m_fl, m_ang, False),
            ("ihc_ref", CHANNELS, i80, i64, i_fl, i_ang, True),
            ("ihc_ref_alt_bmr", CHANNELS_ALT_BMR, i80, i64, i_fl, i_ang, True),
        ):
            opp_ncc = 0
            opp_nmi = 0
            opp_no_grad = 0
            opp_ncc_no_grad = 0
            m_ncc: list[float] = []
            m_nmi: list[float] = []
            rows: list[dict[str, Any]] = []
            for ch in ch_list:
                for sig in SIGMAS:
                    tv_n, op_n, ao_n = masked_ncc_disk_slide(
                        make_chan(r120, ch, False, sig),
                        make_chan(tb_ncc, ch, is_ihc, sig),
                        gt_fl,
                        gt_ang,
                    )
                    wn = op_n > tv_n
                    if wn:
                        opp_ncc += 1
                        if ch != "GradMag":
                            opp_no_grad += 1
                            opp_ncc_no_grad += 1
                    m_ncc.append(tv_n - op_n)
                    rows.append(
                        {
                            "metric": "MaskedNCC",
                            "channel": ch,
                            "sigma": sig,
                            "s_true_valid": round(tv_n, 4),
                            "s_opp_max": round(op_n, 4),
                            "margin": round(tv_n - op_n, 4),
                            "opp_wins": wn,
                            "opp_angle_deg": round(ao_n, 1),
                        }
                    )

                    tv_m, op_m, ao_m = nmi24_disk_slide(
                        make_chan(r96, ch, False, sig * 0.8),
                        make_chan(tb_nmi, ch, is_ihc, sig * 0.8),
                        gt_fl,
                        gt_ang,
                        step=2,
                    )
                    wm = op_m > tv_m
                    if wm:
                        opp_nmi += 1
                        if ch != "GradMag":
                            opp_no_grad += 1
                    m_nmi.append(tv_m - op_m)
                    rows.append(
                        {
                            "metric": "NMI24",
                            "channel": ch,
                            "sigma": sig,
                            "s_true_valid": round(tv_m, 4),
                            "s_opp_max": round(op_m, 4),
                            "margin": round(tv_m - op_m, 4),
                            "opp_wins": wm,
                            "opp_angle_deg": round(ao_m, 1),
                        }
                    )
            all_m = m_ncc + m_nmi
            pair_details[mode] = {
                "opp_wins_total": opp_ncc + opp_nmi,
                "opp_wins_str": f"{opp_ncc + opp_nmi}/36",
                "opp_wins_no_grad": f"{opp_no_grad}/30",
                "opp_wins_ncc_no_grad": f"{opp_ncc_no_grad}/15",
                "per_metric_opp_wins": {"MaskedNCC": opp_ncc, "NMI24": opp_nmi},
                "mean_margin": round(float(np.mean(all_m)), 4),
                "mean_margin_ncc": round(float(np.mean(m_ncc)), 4),
                "mean_margin_nmi": round(float(np.mean(m_nmi)), 4),
                "min_margin": round(float(np.min(all_m)), 4),
                "settings": rows,
            }
            results[mode][rid] = pair_details[mode]

        # Zero-bleed overlap-masked mid_gt_aligned -> ihc_gt AND conditional ihc | (ref + mid) (18 MaskedNCC settings)
        m64_u = m64[:, ::-1].copy() if m_fl else m64
        ctr_m = (sub_nmi_sz - 1) / 2.0
        rot_m = cv2.getRotationMatrix2D((ctr_m, ctr_m), m_ang, 1.0)
        m64_al = cv2.warpAffine(m64_u, rot_m, (sub_nmi_sz, sub_nmi_sz), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
        mask_m = cv2.warpAffine(np.ones((sub_nmi_sz, sub_nmi_sz), np.uint8), rot_m, (sub_nmi_sz, sub_nmi_sz), flags=cv2.INTER_NEAREST, borderValue=0) > 0
        mi_opp = 0
        rm_opp = 0
        mi_margins: list[float] = []
        rm_margins: list[float] = []
        for ch in CHANNELS:
            for sig in SIGMAS:
                pv_r = masked_ncc_pose_vec(make_chan(r120, ch, False, sig), make_chan(i80, ch, True, sig))
                pv_m = overlap_ncc_pose_vec(make_chan(m64_al, ch, False, sig * 0.55), mask_m, make_chan(i64, ch, True, sig * 0.55))
                tv_mi = float(pv_m[i_fi, valid_i].max())
                op_mi = float(pv_m[1 - i_fi].max())
                if op_mi > tv_mi:
                    mi_opp += 1
                mi_margins.append(tv_mi - op_mi)

                zr = (pv_r - pv_r.mean()) / (pv_r.std() + 1e-8)
                zm = (pv_m - pv_m.mean()) / (pv_m.std() + 1e-8)
                comb = 0.5 * zr + 0.5 * zm
                tv_rm = float(comb[i_fi, valid_i].max())
                op_rm = float(comb[1 - i_fi].max())
                if op_rm > tv_rm:
                    rm_opp += 1
                rm_margins.append(tv_rm - op_rm)

        results["ihc_from_mid_18_ncc"][rid] = {
            "opp_wins_total": mi_opp,
            "opp_wins_str": f"{mi_opp}/18",
            "mean_margin": round(float(np.mean(mi_margins)), 4),
        }
        results["ihc_given_ref_plus_mid_18_ncc"][rid] = {
            "opp_wins_total": rm_opp,
            "opp_wins_str": f"{rm_opp}/18",
            "mean_margin_z": round(float(np.mean(rm_margins)), 4),
        }

        print(
            f"{rid}: mid_ref={pair_details['mid_ref']['opp_wins_str']} (ng={pair_details['mid_ref']['opp_wins_no_grad']}, m={pair_details['mid_ref']['mean_margin']:+.4f}) | "
            f"ihc_ref={pair_details['ihc_ref']['opp_wins_str']} (bmr={pair_details['ihc_ref_alt_bmr']['opp_wins_str']}, ng={pair_details['ihc_ref']['opp_wins_no_grad']}, m={pair_details['ihc_ref']['mean_margin']:+.4f}) | "
            f"ihc<-mid={mi_opp}/18 ({float(np.mean(mi_margins)):+.4f}) | ihc|(r+m)={rm_opp}/18 ({float(np.mean(rm_margins)):+.3f}z)",
            flush=True,
        )

    OUT_JSON.write_text(json.dumps(results, indent=2) + "\n", encoding="utf-8")
    print(f"Saved {OUT_JSON}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
