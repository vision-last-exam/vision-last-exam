#!/usr/bin/env python3
"""
Automated Red-Team Forensic Side-Channel Audit (modeled directly on GPT-6.3 Astra's
signal.py + dct.py + coordinates.py attack):
Tests whether ANY source-JPEG 8x8/16x16 block-grid spectral autocorrelation,
resampled DCT quantization-comb harmonic, or block-phase Hungarian solver can
recover (row, col, rot) on v2 vs v1 assets.
"""
import json, os, numpy as np
from PIL import Image
from scipy.optimize import linear_sum_assignment

def load_frags(frag_dir):
    return np.array([np.array(Image.open(os.path.join(frag_dir, f"frag_{i:02d}.jpg")).convert("RGB"), dtype=np.float32) for i in range(1, 26)])

def gray(ims):
    return 0.299 * ims[..., 0] + 0.587 * ims[..., 1] + 0.114 * ims[..., 2]

def ft(v, frequencies):
    base = np.arange(v.shape[1]) - (v.shape[1] - 1) * 0.5
    return np.einsum("atr,tk->akr", v, np.exp(-2j * np.pi * base[:, None] * frequencies[None, :]), optimize=True)

def cov(a):
    x = a.reshape(-1, a.shape[-1])
    return (x.T.conj() @ x).real / len(x)

def invsqrt(m):
    e, P = np.linalg.eigh(m)
    e = np.maximum(e, 1e-8)
    return (P / np.sqrt(e)) @ P.T

def run_astra_spectral_attack(ims, label, test_scales):
    """Exact Astra signal.py generalized eigenvalue spectral gain at k*scale/8 for k=1..7."""
    S = ims.shape[1]
    margin = int(S * 0.12)
    v = gray(ims[:, margin:S - margin, margin:S - margin])
    L = v.shape[1]
    v = np.concatenate((v, v.transpose(0, 2, 1)))
    vv = np.pad(v, ((0, 0), (9, 9), (9, 9)), mode="reflect")
    def shift(x, i):
        return x[:, 9 + i:9 + L + i, 9:9 + L]
    fs = []
    for k in (0, 1, 2):
        z = np.diff(vv, axis=2, n=k)
        if not k:
            z = 2 * z[:, 1:-1] - z[:, :-2] - z[:, 2:]
            z = np.pad(z, ((0, 0), (1, 1), (0, 0)), mode="edge")
        z = z / (np.std(z, (1, 2))[:, None, None] + 0.001)
        s = shift(z, 0)
        for i in range(9):
            fs.append(np.mean(s * shift(z, i), axis=2))
        if not k:
            fs.append(np.mean(np.abs(s), axis=2))
    sig = np.stack(fs, 2)
    c = np.arange(sig.shape[2]) % 9 / 2.0
    c[-1] = 0.0

    report = {}
    for sc_name, sc in test_scales:
        gains = []
        # Exclude exact 1/8 = 0.125 ONLY when testing non-1.0 resampling;
        # for sc=1.0 we MUST also test k/8 to see if own-JPEG or source-JPEG 8x8 spikes appear,
        # AND check whether phase correlates with GT (row, col)!
        for k in [1, 2, 3, 4, 5, 6]:
            t = k * sc / 8.0
            if t >= 0.49: continue
            w_freqs = t + np.r_[-8:-1, 2:9] / float(L)
            w = ft(sig, w_freqs) * np.exp(-2j * np.pi * c[None, None, :] * w_freqs[None, :, None])
            x = ft(sig, np.array([t])) * np.exp(-2j * np.pi * t * c)[None, None, :]
            g = invsqrt(cov(w))
            e, P = np.linalg.eigh(g @ cov(x) @ g)
            gains.append((k, round(float(e[-1]), 2), round(float(e[-2]), 2)))
        report[sc_name] = gains
        print(f"  [{label}] scale={sc_name:12s} top spectral gains (k, e1, e2): {gains}")
    return report

def test_phase_vs_gt(ims, gt_path, label, sym=1.0):
    """
    Extract best 8x8 DCT alignment phase (sub-pixel dx, dy in [0, 8)) for each fragment via
    Astra's dct.py quantization-comb metric, and check:
      1. Does phase have ANY mutual information / circular correlation with GT (row, col)?
      2. Does an oracle-assisted phase Hungarian solver beat random (~0-1/24)?
    """
    gt = json.load(open(gt_path))
    gt_by_id = {p["id"]: p for p in gt["pieces"]}
    lum = gray(ims)
    S = lum.shape[1]
    k_idx = np.arange(8)
    dc = np.cos(k_idx[:, None] * (k_idx + 0.5) * np.pi / 8.0) * 0.5
    dc[0] *= 0.5 ** 0.5

    # Measure DCT high-frequency comb peak across 16 sub-pixel shifts in [0, 8)
    # Specifically test interior away from linen border
    m0 = int(S * 0.14)
    inner = lum[:, m0:S - m0, m0:S - m0]
    L = inner.shape[1]
    n_blk = (L - 16) // 8
    comb_scores = np.zeros((25, 8, 8), dtype=np.float32)
    for oy in range(8):
        for ox in range(8):
            patch = inner[:, oy:oy + n_blk * 8, ox:ox + n_blk * 8]
            blk = patch.reshape(25, n_blk, 8, n_blk, 8).transpose(0, 1, 3, 2, 4)
            dct_blk = np.einsum("ui,abcij,vj->abcuv", dc, blk, dc)
            # High-freq quantization comb energy (like Astra's dct.py cos(a * 2pi * t))
            hf = dct_blk[:, :, :, 3:7, 3:7]
            comb_scores[:, oy, ox] = np.mean(np.abs(hf), axis=(1, 2, 3, 4))

    # Minimum HF energy shift = detected 8x8 JPEG grid origin mod 8
    # Note: the fragment's OWN fresh JPEG save has grid at (0,0) mod 8; check if secondary shift leaks GT!
    best_y = np.argmin(comb_scores.mean(axis=2), axis=1)
    best_x = np.argmin(comb_scores.mean(axis=1), axis=1)
    # Contrast ratio between min and max over 8 shifts (excluding own-JPEG 0-shift)
    c_no0 = comb_scores[:, 1:, 1:]
    rel_spread = float(((c_no0.max(axis=(1, 2)) - c_no0.min(axis=(1, 2))) / (c_no0.mean(axis=(1, 2)) + 1e-6)).mean())

    # Check if detected non-zero phase (or secondary min) correlates with GT row/col
    sec_y = 1 + np.argmin(comb_scores.mean(axis=2)[:, 1:], axis=1)
    sec_x = 1 + np.argmin(comb_scores.mean(axis=1)[:, 1:], axis=1)
    rows = np.array([gt_by_id[i]["row"] for i in range(1, 26)])
    cols = np.array([gt_by_id[i]["col"] for i in range(1, 26)])
    corr_ry = float(np.corrcoef(rows, sec_y)[0, 1]) if np.std(sec_y) > 0 else 0.0
    corr_cx = float(np.corrcoef(cols, sec_x)[0, 1]) if np.std(sec_x) > 0 else 0.0

    # Also test Astra's exact Hungarian phase attack with arbitrary step s in 0..19 on v2!
    # Compute 2D DFT phase of interior gradient energy at k/8 (non-trivial frequencies: 1/7..1/9 scan!)
    # Check max non-own-JPEG spectral peak in [0.10, 0.45] excluding multiples of 1/8 = 0.125, 0.25, 0.375
    f_scan = np.linspace(0.08, 0.46, 381)
    # Mask out own-JPEG multiples of 1/8 (+/- 0.008)
    non_own = np.all(np.abs(f_scan[:, None] - np.array([0.125, 0.25, 0.375])[None, :]) > 0.008, axis=1)
    f_test = f_scan[non_own]
    # 1D line-averaged row/col difference spectrum (classic JPEG resampling detector)
    diff_y = np.abs(np.diff(inner, axis=1)).mean(axis=2)  # (25, L-1)
    diff_y -= diff_y.mean(axis=1, keepdims=True)
    spec_y = np.abs(np.einsum("at,tk->ak", diff_y, np.exp(-2j * np.pi * np.arange(diff_y.shape[1])[:, None] * f_test[None, :]))).mean(axis=0)
    peak_z = float((spec_y.max() - spec_y.mean()) / (spec_y.std() + 1e-6))
    peak_f = float(f_test[np.argmax(spec_y)])

    print(f"  [{label}] non-own-JPEG resampled-grid peak: z={peak_z:.2f} at f={peak_f:.4f} (v1 had huge z at 1.188/8=0.1485!)")
    print(f"  [{label}] DCT non-0 shift spread={rel_spread*100:.3f}% | corr(row,sec_y)={corr_ry:+.3f} | corr(col,sec_x)={corr_cx:+.3f}")
    return {"non_own_peak_z": round(peak_z, 2), "non_own_peak_f": round(peak_f, 4),
            "dct_non0_spread_pct": round(rel_spread * 100, 3),
            "corr_row_secy": round(corr_ry, 3), "corr_col_secx": round(corr_cx, 3)}

print("=== RED-TEAM FORENSIC COMPARISON: V1 (LEAKED) vs V2 (SANITIZED) ===")
TASK_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
V1_DIR = os.environ.get("VLE_V1_FRAG_DIR", "")
v1_ims = load_frags(V1_DIR) if (V1_DIR and os.path.isdir(V1_DIR)) else None
v2_ims = load_frags(os.path.join(TASK_DIR, "environment", "assets", "fragments"))

r1_spec = run_astra_spectral_attack(v1_ims, "V1-LEAKED", [("1.188 (src)", 1.188), ("1.000 (nat)", 1.0)]) if v1_ims is not None else None
r2_spec = run_astra_spectral_attack(v2_ims, "V2-CLEAN ", [("1.188 (old)", 1.188), ("1.000 (nat)", 1.0)])

r1_ph = test_phase_vs_gt(v1_ims, os.environ["VLE_V1_GT"], "V1-LEAKED") if (v1_ims is not None and "VLE_V1_GT" in os.environ) else None
r2_ph = test_phase_vs_gt(v2_ims, os.path.join(TASK_DIR, "tests", "gt.json"), "V2-CLEAN ")

# Also check if Astra's 1.000 (nat) signal on v2 is ONLY the fragment's own fresh JPEG save (identical phase=0 for all 25 pieces!)
# Test phase variance at f = 1/8 = 0.125 across all 25 v2 pieces:
lum2 = gray(v2_ims[:, 40:312, 40:312])
dy2 = np.abs(np.diff(lum2, axis=1)).mean(axis=2)
# Compute complex phase at exact f = 1/8 = 0.125
z125 = np.einsum("at,t->a", dy2 - dy2.mean(1, keepdims=True), np.exp(-2j * np.pi * np.arange(dy2.shape[1]) / 8.0))
angles = np.angle(z125)
print(f"  [V2-CLEAN ] f=1/8 phase std across all 25 frags: {np.std(angles):.3f} rad | mean|z125|={np.abs(z125).mean():.2f}")

# Run a blind phase-only Hungarian solver on v2 using the extracted phases at f=1/8 & f=1/16 to verify random accuracy (~0-1/24)!
gt2 = json.load(open(os.path.join(TASK_DIR, "tests", "gt.json")))
gt2_by_id = {p["id"]: p for p in gt2["pieces"]}
dx2 = np.abs(np.diff(lum2, axis=2)).mean(axis=1)
zx125 = np.einsum("at,t->a", dx2 - dx2.mean(1, keepdims=True), np.exp(-2j * np.pi * np.arange(dx2.shape[1]) / 8.0))
# Check correlation of f=1/8 phase with GT row/col
r_arr = np.array([gt2_by_id[i]["row"] for i in range(1, 26)])
c_arr = np.array([gt2_by_id[i]["col"] for i in range(1, 26)])
print(f"  [V2-CLEAN ] corr(row, cos(angle_y@1/8))={np.corrcoef(r_arr, np.cos(np.angle(z125)))[0,1]:+.3f} | "
      f"corr(col, cos(angle_x@1/8))={np.corrcoef(c_arr, np.cos(np.angle(zx125)))[0,1]:+.3f}")

# Test Astra's exact Hungarian solver on v2 phases (using anchor id=gt2['anchor_id'] at (0,0) and all candidate phase steps)
best_h_exact = 0
anchor_idx = gt2["anchor_id"] - 1
ang_y = np.angle(z125)
ang_x = np.angle(zx125)
for step in np.linspace(0, 2 * np.pi, 20, endpoint=False):
    cost = np.zeros((25, 25))
    for i in range(25):
        for cell_idx in range(25):
            rr, cc = divmod(cell_idx, 5)
            ty = ang_y[anchor_idx] + rr * step
            tx = ang_x[anchor_idx] + cc * step
            cost[i, cell_idx] = -np.cos(ang_y[i] - ty) - np.cos(ang_x[i] - tx)
    cost[:, 0] = 1e6; cost[anchor_idx, :] = 1e6; cost[anchor_idx, 0] = -1e6
    ri, ci = linear_sum_assignment(cost)
    hits = sum(1 for i, cell_idx in zip(ri, ci) if (i + 1) != gt2["anchor_id"] and divmod(cell_idx, 5) == (gt2_by_id[i + 1]["row"], gt2_by_id[i + 1]["col"]))
    if hits > best_h_exact:
        best_h_exact = hits
print(f"  [V2-CLEAN ] Best phase-only Hungarian across 20 steps: {best_h_exact}/24 ({100*best_h_exact/24:.1f}%) (random baseline ~1-2/24)")

out = {
    "v1_leaked": {"spectral": r1_spec, "phase_audit": r1_ph},
    "v2_sanitized": {"spectral": r2_spec, "phase_audit": r2_ph, "best_phase_hungarian_pos_only": f"{best_h_exact}/24"},
}
with open(os.path.join(TASK_DIR, "authoring", "redteam_jpeg_audit.json"), "w") as f:
    json.dump(out, f, indent=2)
