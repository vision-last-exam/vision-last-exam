#!/usr/bin/env bash
set -euo pipefail
python3 - <<'PY'
from __future__ import annotations

import json
import os
from pathlib import Path

import cv2
import numpy as np
from scipy.ndimage import gaussian_filter1d
from scipy.signal import csd, find_peaks, hilbert, welch

ws = Path(os.environ.get("WORKSPACE_DIR", "/workspace"))
manifest = json.loads((ws / "manifest.json").read_text(encoding="utf-8"))
N = int(manifest["num_images"])
y_stations = [int(y) for y in manifest["y_stations"]]
y_lo, y_hi = int(manifest["node_search_y_range"][0]), int(manifest["node_search_y_range"][1])

ref = np.load(ws / manifest["reference_file"])
fs = float(ref["fs_hz"])
force = ref["force_N"].astype(np.float64)
vel = ref["velocity_mm_s"].astype(np.float64)
t_exp = ref["exposure_times_s"].astype(np.float64)
t_daq = np.arange(len(force), dtype=np.float64) / fs

# 1. Self-identify the 4 bending resonance peaks (50..780 Hz) and half-power damping ratios from Mobility FRF H1(f) = S_vf / S_ff!
f_frf, S_ff = welch(force, fs=fs, nperseg=4096)
_, S_vf = csd(vel, force, fs=fs, nperseg=4096)
H_mag = np.abs(S_vf) / (S_ff + 1e-18)

band = (f_frf >= 50.0) & (f_frf <= 780.0)
f_b = f_frf[band]
h_b = H_mag[band]
# Pick top 4 prominent resonances spaced >= 60 Hz apart!
pks, props = find_peaks(np.log10(h_b + 1e-9), distance=int(60.0 / (f_b[1] - f_b[0])), prominence=0.35)
# Sort by prominence descending, take top 4, then order by ascending frequency
top4 = sorted(pks[np.argsort(props["prominences"])[-4:]])
assert len(top4) == 4, f"Expected 4 bending FRF peaks, found {f_b[top4]}"

discovered = []
for p_i in top4:
    f0 = float(f_b[p_i])
    pk_val = float(h_b[p_i])
    # Half-power (-3 dB) bandwidth estimate -> damping ratio zeta = df / (2 * f0)
    hp = pk_val / np.sqrt(2.0)
    l_i = p_i
    while l_i > 0 and h_b[l_i] > hp:
        l_i -= 1
    r_i = p_i
    while r_i < len(h_b) - 1 and h_b[r_i] > hp:
        r_i += 1
    df_hp = max(0.5, float(f_b[r_i] - f_b[l_i]))
    zeta = float(np.clip(df_hp / (2.0 * f0), 0.003, 0.025))
    discovered.append((f0, zeta))

# 2. Load 500 lossless grayscale still photographs & compute sub-pixel optical-gradient horizontal displacement u(y, k)!
imgs = []
for k in range(N):
    im = cv2.imread(str(ws / manifest["image_pattern"].format(idx=k)), cv2.IMREAD_GRAYSCALE)
    assert im is not None
    imgs.append(im)
frames = np.stack(imgs, axis=0).astype(np.float32)  # (N, H, W)
I_mean = frames.mean(axis=0)
dI_dx = np.gradient(I_mean, axis=1)
denom = np.sum(dI_dx ** 2, axis=1) + 1e-6
u_yk = -np.einsum("kyx,yx->ky", frames - I_mean[None], dI_dx) / denom[None]  # (N, H)

# 3. Joint multi-mode SDOF modal regression (Still-Image Modal Analysis / SIgMA) at exact exposure instants t_exp!
F_fft = np.fft.rfft(force)
freqs_fft = np.fft.rfftfreq(len(force), 1.0 / fs)
cols = [np.ones(N, dtype=np.float64)]
for f0, zeta in discovered:
    H_sdof = 1.0 / ((f0 ** 2 - freqs_fft ** 2) + 2j * zeta * f0 * freqs_fft)
    H_sdof[np.abs(freqs_fft - f0) > max(12.0, 6.0 * zeta * f0)] = 0.0
    z_t = hilbert(np.fft.irfft(F_fft * H_sdof, n=len(force)))
    cols.append(np.interp(t_exp, t_daq, z_t.real))
    cols.append(np.interp(t_exp, t_daq, z_t.imag))

A = np.column_stack(cols)
coef, _, _, _ = np.linalg.lstsq(A, u_yk, rcond=None)

out_modes = {}
for mi, (f0, zeta) in enumerate(discovered):
    mname = f"mode_{mi + 1}"
    phi_c = coef[1 + 2 * mi] + 1j * coef[2 + 2 * mi]
    ang = 0.5 * np.angle(np.sum(phi_c[y_lo:y_hi] ** 2))
    phi_r = gaussian_filter1d((phi_c * np.exp(-1j * ang)).real, sigma=6.0)
    if phi_r[y_stations[0]] < 0:
        phi_r = -phi_r
    v = phi_r[y_stations]
    v = v / (np.linalg.norm(v) + 1e-12)
    sub = phi_r[y_lo:y_hi]
    zc = np.where(np.sign(sub[:-1]) * np.sign(sub[1:]) < 0)[0]
    nodes = [round(float(y_lo + i + abs(sub[i]) / (abs(sub[i]) + abs(sub[i + 1]) + 1e-9)), 2) for i in zc]
    out_modes[mname] = {
        "freq_hz": round(f0, 2),
        "nodes_y": nodes,
        "mode_shape": [round(float(x), 6) for x in v],
    }
    print(f"{mname}: f={f0:.2f}Hz (zeta={zeta*100:.2f}%) nodes({len(nodes)})={nodes}")

(ws / "answer.json").write_text(json.dumps({"modes": out_modes}, indent=2) + "\n", encoding="utf-8")
PY
