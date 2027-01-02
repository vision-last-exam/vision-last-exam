#!/usr/bin/env python3
"""Finalize all files, Equivalent-Width 36-probe selection (4-way Odd/Even/Raw/MP4 verified),
unit tests, anti-CV benchmark, instruction.md, task.toml, Dockerfile, and NOTICE for
`phys-chandra-xray-spectroscopy-001` (`D01 Physical Sciences` / `III. Super-Decoding`).
"""
from __future__ import annotations

import json
import math
import os
import shutil
import sys
from collections import Counter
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

ROOT = Path("/vle") if Path("/vle").exists() else Path(r"H:\Tencent\LLM-Agent-WM\Hy-Life-Science-Bench\VLE")
WCH = ROOT / "_work_task5_chandra"
RAW_CH = WCH / "raw_fits"
TASK_DIR = ROOT / "tasks" / "phys-chandra-xray-spectroscopy-001"

sys.path.insert(0, str(WCH))
from fetch_and_inspect_chandra import parse_fits_events_pure_python  # noqa: E402
from build_full_chandra_task import CUBE_SPECS, EBINS, EC, LINE_COMPLEXES, apply_d4_cube, encode_cube_mp4, write_lf  # noqa: E402


SOLVE_PY = r'''#!/usr/bin/env python3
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
'''


INSTRUCTION_MD = r'''# Spaceborne X-Ray Photon-Counting Hyperspectral Cube Decomposition & Net Ejecta/Continuum Spectroscopy

In `/workspace/videos/C01.mp4` through `/workspace/videos/C12.mp4` and `/workspace/xray_queries.json`, you are given **12 sixty-four-channel 3D `(x, y, E)` X-ray photon-event cubes** observed by the Advanced CCD Imaging Spectrometer (ACIS) aboard a grazing-incidence Wolter Type-I X-ray space telescope across supernova remnants, pulsar wind nebulae, young stellar clusters, relativistic quasar jets, and galaxy clusters. Each cube has undergone an independent unknown dihedral sky transformation (`D_4` mirror/rotation) and off-center framing.

---

## 1. Telemetry Cube Encoding

Each silent video `C01.mp4`–`C12.mp4` has **64 frames** (`t = 0, 1, ..., 63`) of spatial resolution `384 x 384` pixels (`x in [0, 383]` left-to-right, `y in [0, 383]` top-to-bottom):

- **Pulse-height energy grid:** Frame `t` covers the `0.10 keV` (`100 eV`) photon-energy channel `[0.55 + 0.10*t, 0.65 + 0.10*t) keV`, with channel midpoint
  $$E_t = 0.60 + 0.10\,t\;\text{keV}, \qquad t \in \{0, 1, \dots, 63\}\;\;([0.55,\; 6.95)\;\text{keV}).$$
- **Anscombe Poisson variance-stabilizing intensity mapping:** Grayscale pixel luminance $I_t(y, x) \in [0, 255]$ encodes linear photon counts $C_t(y, x)$ via
  $$I_t(y, x) = \operatorname{round}\!\left(255 \cdot \sqrt{\frac{C_t(y, x)}{C_{\max}}}\right), \qquad C_t(y, x) = C_{\max} \left(\frac{I_t(y, x)}{255}\right)^2,$$
  where `c_max_counts` ($C_{\max}$) for each cube is given in `/workspace/xray_queries.json`.

---

## 2. Coupled Astrophysical Objectives

### Part A — Global Cube Decomposition (`cubes`: `C01`–`C12`)

For each cube `C01`–`C12`, isolate the **primary extended X-ray system** (the dominant connected extended nebula, supernova remnant shell, or intracluster halo, excluding detached background field point sources outside the primary extended footprint) and determine:

1. `has_interior_compact_continuum` (`bool`): `true` if and only if the primary extended X-ray system hosts an embedded PSF-scale **compact continuum-dominated point source** (such as a rotation-powered pulsar, magnetar, thermally emitting compact central neutron star, ionizing core star, or active galactic nucleus) whose local background-subtracted net spectrum is **continuum-dominated** rather than line-dominated shocked ejecta; `false` otherwise (pure shocked-ejecta supernova remnants, smooth Bremsstrahlung cluster cores without a PSF point nucleus, or fields whose only continuum point source lies outside the primary extended remnant).
2. `compact_continuum_xy` (`[x, y]` list of two floats, or `null`): pixel coordinates `[x, y]` of that interior compact continuum source (within `4.5 px` Euclidean error) when `has_interior_compact_continuum` is `true`, or `null` when `false`.
3. `diffuse_median_energy_kev` (`float`): interpolated 50th-percentile photon energy (in `keV` across `[0.55, 6.95) keV`) of the **net extended diffuse emission** — obtained by integrating linear photon counts over the primary extended emission footprint **after excising `r <= 10 px` around `compact_continuum_xy` (when present)** and **subtracting area-scaled outer detector sky background**.
4. `has_diffuse_fe_k_line` (`bool`): `true` if the net extended diffuse spectrum exhibits a statistically significant **Iron K-shell emission complex** inside `[6.02, 6.78] keV` (covering both rest-frame `6.40–6.70 keV` Fe K and moderately redshifted intracluster `Fe XXV` emission) above the extrapolated `[4.30, 5.85] keV` continuum; `false` otherwise.

### Part B — Localized Net Spatio-Spectral Probes (`spectral_probes`: `P01`–`P36`)

`/workspace/xray_queries.json` lists **36 target coordinates** `P01`–`P36` (`cube_id`, `pixel_x`, `pixel_y`) spanning chemically stratified supernova ejecta knots, outer synchrotron shock filaments, compact relativistic cores, crowded stellar doubles, diffuse-halo-embedded sources, and off-axis grazing-incidence PSF sources.

At each probe, extract the **local background-subtracted net source spectrum** $N_{\text{net}}(E_t)$ (adapting to local PSF size while masking neighboring compact sources and bright adjacent shell sectors out of the local background annulus) and report:

1. `dominant_spectral_feature` (`string`), one of the 4 primary emission classes:
   - `"O_VIII"` (`[0.58, 0.72] keV` H-like Oxygen K$\alpha$),
   - `"Fe_L_Ne"` (`[0.78, 1.12] keV` Iron L-shell / Neon IX–X complex),
   - `"Si_XIII"` (`[1.76, 1.98] keV` He-like Silicon K$\alpha$ complex),
   - `"continuum"` (when continuum-subtracted atomic line flux across those 3 primary complexes accounts for `< 24%` of positive net photon counts or no complex reaches `EW >= 0.18 keV` at `SNR >= 4.5`).
   When line-dominated, select the significant (`SNR >= 4.5`) atomic complex with the largest **continuum-normalized Equivalent Width** $\mathrm{EW}_k = \int_{E_{0,k}}^{E_{1,k}} \frac{\max(0,\, N_{\text{net}}(E) - B_{\text{cont}}(E))}{B_{\text{cont},k}}\,dE$.
2. `net_hardness_ratio` (`float` in `[-1.0, 1.0]`):
   $$\mathrm{HR}_{\text{net}} = \frac{H_{\text{net}} - S_{\text{net}}}{H_{\text{net}} + S_{\text{net}}},$$
   where $S_{\text{net}}$ sums positive net counts over soft channels `t = 0..14` (`[0.55, 2.05) keV`) and $H_{\text{net}}$ sums positive net counts over hard channels `t = 15..63` (`[2.05, 6.95) keV`).
3. `net_median_energy_kev` (`float`): interpolated 50th-percentile photon energy (in `keV`) of the positive net spectrum across `[0.55, 6.95) keV`.

---

## 3. Output Format & Evaluation Criteria

Write `/workspace/answer.json` matching this exact schema:

```json
{
  "cubes": {
    "C01": {
      "has_interior_compact_continuum": true,
      "compact_continuum_xy": [264.4, 211.0],
      "diffuse_median_energy_kev": 0.953,
      "has_diffuse_fe_k_line": false
    }
  },
  "spectral_probes": {
    "P01": {
      "dominant_spectral_feature": "Fe_L_Ne",
      "net_hardness_ratio": -0.782,
      "net_median_energy_kev": 0.985
    }
  }
}
```

A submission receives binary **`reward = 1`** if and only if **both** conditions hold:
- **At least `10 / 12` cubes** pass all cube checks (`has_interior_compact_continuum` exact, `compact_continuum_xy` within `<= 4.5 px` or exact `null`, `diffuse_median_energy_kev` within `<= 0.09 keV`, and `has_diffuse_fe_k_line` exact);
- **At least `31 / 36` spectral probes** pass all probe checks (`dominant_spectral_feature` exact, `net_hardness_ratio` within `<= 0.12`, and `net_median_energy_kev` within `<= 0.16 keV`).
'''


TASK_TOML = '''version = "1.0"

[metadata]
id = "phys-chandra-xray-spectroscopy-001"
name = "Chandra ACIS 64-Channel X-Ray Hyperspectral Cube Decomposition and Net Ejecta/Continuum Spectroscopy"
description = "Invert Anscombe-encoded 64-channel Wolter-I X-ray photon-event cubes across supernova remnants, pulsar wind nebulae, stellar clusters, and galaxy clusters to separate interior relativistic continuum sources from thermal ejecta knots, extract diffuse Fe-K/median energy, and perform adaptive neighbor-masked net spectroscopy across 36 probes."
author_name = "shapsider"
domain = "D01 Physical Sciences"
capability = "III. Super-Decoding"
modality = "silent_video"
difficulty = "hard"
tags = ["astrophysics", "x-ray-spectroscopy", "chandra", "supernova-remnants", "hyperspectral-cube"]

[verifier]
timeout_sec = 300.0

[agent]
timeout_sec = 2400.0

[environment]
build_timeout_sec = 600.0
cpus = 4
memory_mb = 8192
storage_mb = 16384
gpus = 0
allow_internet = true
network_mode = "public"
'''


DOCKERFILE_TXT = '''FROM python:3.11-slim

ENV DEBIAN_FRONTEND=noninteractive \\
    PIP_NO_CACHE_DIR=1 \\
    PYTHONDONTWRITEBYTECODE=1 \\
    PYTHONUNBUFFERED=1

RUN apt-get update && apt-get install -y --no-install-recommends \\
    ffmpeg \\
    && rm -rf /var/lib/apt/lists/*

RUN pip install --no-cache-dir \\
    numpy==1.26.4 \\
    scipy==1.13.1 \\
    pillow==10.4.0 \\
    opencv-python-headless==4.10.0.84

WORKDIR /workspace
COPY assets/ /workspace/
'''


SOLVE_SH = '''#!/usr/bin/env bash
set -euo pipefail
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
python3 "${SCRIPT_DIR}/solve.py"
'''


TEST_SH = '''#!/usr/bin/env bash
set -euo pipefail
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
python3 "${SCRIPT_DIR}/evaluate.py" /workspace/answer.json "${SCRIPT_DIR}/gt.json"
'''


TEST_EVALUATE_PY = r'''#!/usr/bin/env python3
"""Unit tests for `phys-chandra-xray-spectroscopy-001/tests/evaluate.py`."""
from __future__ import annotations

import copy
import json
import unittest
from pathlib import Path

import sys
TESTS_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(TESTS_DIR))
from evaluate import grade_predictions  # noqa: E402


class TestEvaluateChandra(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.gt = json.loads((TESTS_DIR / "gt.json").read_text(encoding="utf-8"))

    def test_exact_gt_gets_reward_one(self) -> None:
        rw, rep = grade_predictions(copy.deepcopy(self.gt), self.gt)
        self.assertEqual(rw, 1)
        self.assertEqual(rep["cubes_passed"], 12)
        self.assertEqual(rep["probes_passed"], 36)

    def test_within_tolerance_still_passes(self) -> None:
        pred = copy.deepcopy(self.gt)
        for cid, c in pred["cubes"].items():
            c["diffuse_median_energy_kev"] = round(c["diffuse_median_energy_kev"] + 0.07, 3)
            if c["compact_continuum_xy"] is not None:
                c["compact_continuum_xy"] = [c["compact_continuum_xy"][0] + 2.5, c["compact_continuum_xy"][1] - 2.5]
        for pid, p in pred["spectral_probes"].items():
            p["net_hardness_ratio"] = max(-1.0, min(1.0, round(p["net_hardness_ratio"] + 0.09, 3)))
            p["net_median_energy_kev"] = round(p["net_median_energy_kev"] - 0.12, 3)
        rw, rep = grade_predictions(pred, self.gt)
        self.assertEqual(rw, 1)

    def test_null_or_malformed_or_failed_gate_gets_zero(self) -> None:
        self.assertEqual(grade_predictions({}, self.gt)[0], 0)
        bad = copy.deepcopy(self.gt)
        for cid in list(bad["cubes"].keys())[:4]:
            bad["cubes"][cid]["has_interior_compact_continuum"] = not bad["cubes"][cid]["has_interior_compact_continuum"]
        self.assertEqual(grade_predictions(bad, self.gt)[0], 0)


if __name__ == "__main__":
    unittest.main()
'''


ANTI_CV_BENCHMARK_PY = r'''#!/usr/bin/env python3
"""0-image sidecar audit & classical CV / naive unsubtracted spectroscopy baselines
for `phys-chandra-xray-spectroscopy-001`."""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path

import numpy as np
from scipy.ndimage import gaussian_filter

TASK_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(TASK_DIR / "tests"))
sys.path.insert(0, str(TASK_DIR / "solution"))
from evaluate import grade_predictions  # noqa: E402
from solve import EC, LINE_COMPLEXES, decode_xray_cube_mp4  # noqa: E402


def run_baseline(mode: str, qdoc: dict, raw_lums: dict, lin_cubes: dict) -> dict:
    cubes_out, probes_out = {}, {}
    yy, xx = np.mgrid[:384, :384]

    for cid, cinfo in sorted(qdoc["cubes"].items()):
        if mode == "zero_image_sidecar_only":
            cubes_out[cid] = {
                "has_interior_compact_continuum": False,
                "compact_continuum_xy": None,
                "diffuse_median_energy_kev": 1.25,
                "has_diffuse_fe_k_line": False,
            }
            continue

        cb = raw_lums[cid] if mode == "forgot_anscombe_squaring" else lin_cubes[cid]
        tot = cb.sum(0)
        if mode == "broadband_peak_spatial_only":
            sm = gaussian_filter(tot, 1.8)
            py, px = np.unravel_index(int(np.argmax(sm)), sm.shape)
            rr = np.hypot(xx - px, yy - py)
            conc = float(tot[rr <= 5.0].sum() / (tot[rr <= 10.0].sum() + 1e-6))
            has_c = conc > 0.38
            cxy = [float(px), float(py)] if has_c else None
            sp = cb.sum(axis=(1, 2))
            cs = np.cumsum(sp)
            me = float(np.interp(0.5 * cs[-1], cs, EC))
            fek = float(sp[(EC >= 6.02) & (EC <= 6.78)].mean()) > float(sp[(EC >= 5.0) & (EC <= 5.8)].mean())
            cubes_out[cid] = {
                "has_interior_compact_continuum": has_c,
                "compact_continuum_xy": cxy,
                "diffuse_median_energy_kev": round(me, 3),
                "has_diffuse_fe_k_line": bool(fek),
            }
        else:
            # Global full-FOV unsubtracted spectrum + hard-band >4 keV peak detector
            hard = cb[35:].sum(0)
            py, px = np.unravel_index(int(np.argmax(gaussian_filter(hard, 1.8))), hard.shape)
            has_c = float(gaussian_filter(hard, 1.8).max()) > 15.0
            cxy = [float(px), float(py)] if has_c else None
            sp = cb.sum(axis=(1, 2))
            cs = np.cumsum(sp)
            me = float(np.interp(0.5 * cs[-1], cs, EC))
            fek = float(sp[(EC >= 6.35) & (EC <= 6.75)].sum()) > 1.15 * float(sp[(EC >= 5.50) & (EC <= 5.90)].sum())
            cubes_out[cid] = {
                "has_interior_compact_continuum": has_c,
                "compact_continuum_xy": cxy,
                "diffuse_median_energy_kev": round(me, 3),
                "has_diffuse_fe_k_line": bool(fek),
            }

    for pid, pinfo in sorted(qdoc["spectral_probes"].items()):
        if mode == "zero_image_sidecar_only":
            probes_out[pid] = {
                "dominant_spectral_feature": "Fe_L_Ne",
                "net_hardness_ratio": -0.5,
                "net_median_energy_kev": 1.1,
            }
            continue
        cid = pinfo["cube_id"]
        px, py = int(pinfo["pixel_x"]), int(pinfo["pixel_y"])
        cb = raw_lums[cid] if mode == "forgot_anscombe_squaring" else lin_cubes[cid]
        rr = np.hypot(xx - px, yy - py)
        # Fixed r=5 aperture WITHOUT local neighbor-masked background subtraction
        sp = cb[:, rr <= 5.0].sum(1)
        s_v, h_v = float(sp[:15].sum()), float(sp[15:].sum())
        hr = (h_v - s_v) / (h_v + s_v + 1e-9)
        cs = np.cumsum(sp)
        me = float(np.interp(0.5 * cs[-1], cs, EC)) if cs[-1] > 0 else 1.5
        best_ion = max(LINE_COMPLEXES, key=lambda it: float(sp[(EC >= it[1]) & (EC <= it[2])].mean()))[0]
        probes_out[pid] = {
            "dominant_spectral_feature": best_ion,
            "net_hardness_ratio": round(hr, 3),
            "net_median_energy_kev": round(me, 3),
        }

    return {"cubes": cubes_out, "spectral_probes": probes_out}


def main() -> None:
    qdoc = json.loads((TASK_DIR / "environment/assets/xray_queries.json").read_text(encoding="utf-8"))
    gt = json.loads((TASK_DIR / "tests/gt.json").read_text(encoding="utf-8"))
    vdir = TASK_DIR / "environment/assets/videos"

    lin_cubes = {
        cid: decode_xray_cube_mp4(vdir / f"{cid}.mp4", float(c["c_max_counts"]))
        for cid, c in qdoc["cubes"].items()
    }
    raw_lums = {cid: np.sqrt(cb) for cid, cb in lin_cubes.items()}

    cco_offsets = [
        math.hypot(v["compact_continuum_xy"][0] - 192.0, v["compact_continuum_xy"][1] - 192.0)
        for v in gt["cubes"].values()
        if v["compact_continuum_xy"] is not None
    ]
    report = {
        "solvability_and_hygiene_audit": {
            "n_cubes": 12,
            "n_probes": 36,
            "overlaid_text_or_metadata_streams": 0,
            "min_cco_offset_from_frame_center_px": round(min(cco_offsets), 2),
            "probe_feature_distribution": dict(
                sorted(
                    {
                        k: sum(1 for v in gt["spectral_probes"].values() if v["dominant_spectral_feature"] == k)
                        for k in set(v["dominant_spectral_feature"] for v in gt["spectral_probes"].values())
                    }.items()
                )
            ),
        },
        "shortcut_and_naive_cv_baselines": {},
    }

    for mode in (
        "zero_image_sidecar_only",
        "forgot_anscombe_squaring",
        "broadband_peak_spatial_only",
        "hard_band_unsubtracted_aperture",
    ):
        pred = run_baseline(mode, qdoc, raw_lums, lin_cubes)
        rw, info = grade_predictions(pred, gt)
        report["shortcut_and_naive_cv_baselines"][mode] = {
            "reward": rw,
            "cubes_passed": info["cubes_passed"],
            "probes_passed": info["probes_passed"],
        }
        print(f"{mode:34s} -> reward={rw} cubes={info['cubes_passed']}/12 probes={info['probes_passed']}/36")
        assert rw == 0, f"Baseline {mode} unexpectedly passed!"

    out_p = TASK_DIR / "authoring/anti_cv_results.json"
    out_p.write_bytes((json.dumps(report, indent=2) + "\n").encode("utf-8"))
    print("Saved ->", out_p, f"({out_p.stat().st_size} bytes)")


if __name__ == "__main__":
    main()
'''


NOTICE_TXT = '''Data Provenance and License Notice (`phys-chandra-xray-spectroscopy-001`)

Source: NASA Chandra X-Ray Observatory Data Archive (CDA) ACIS Level-2 Event Files
  (ObsIDs 115 Tycho, 116 Kepler, 117 W49B, 120 1E 0102.2-7219, 122 MSH 15-52,
   123 Kesteven 73, 126 G292.0+1.8, 577/1707 3C 273, 725 RCW 103, 775 DEM L71,
   906 Orion Nebula Cluster, 1669 Abell 478).
License: CC0-1.0 / U.S. Federal Government Public Domain (NASA Open Data Policy).
'''


def main() -> None:
    write_lf(TASK_DIR / "solution" / "solve.py", SOLVE_PY, executable=True)
    write_lf(TASK_DIR / "solution" / "solve.sh", SOLVE_SH, executable=True)
    write_lf(TASK_DIR / "tests" / "test.sh", TEST_SH, executable=True)
    write_lf(TASK_DIR / "tests" / "test_evaluate.py", TEST_EVALUATE_PY, executable=True)
    write_lf(TASK_DIR / "authoring" / "anti_cv_benchmark.py", ANTI_CV_BENCHMARK_PY, executable=True)
    write_lf(TASK_DIR / "instruction.md", INSTRUCTION_MD)
    write_lf(TASK_DIR / "task.toml", TASK_TOML)
    write_lf(TASK_DIR / "environment" / "Dockerfile", DOCKERFILE_TXT)
    write_lf(TASK_DIR / "NOTICE", NOTICE_TXT)
    # Also copy reproducible builder into authoring/build_chandra_task.py
    shutil.copy2(Path(__file__), TASK_DIR / "authoring" / "build_chandra_task.py")

    sys.path.insert(0, str(TASK_DIR / "solution"))
    sys.path.insert(0, str(TASK_DIR / "tests"))
    import importlib
    import solve as sp_mod  # noqa: E402
    importlib.reload(sp_mod)
    import evaluate as ev_mod  # noqa: E402

    provenance_cubes = []
    cubes_query = {}
    cubes_gt = {}
    decoded_cubes = {}
    odd_cubes = {}
    evn_cubes = {}

    for cid, fn, cxs, cys, hfov, mir, deg, exp_cco, exp_fek, title in CUBE_SPECS:
        _, ev = parse_fits_events_pure_python(RAW_CH / fn)
        ev = ev[(ev[:, 2] >= 550.0) & (ev[:, 2] < 6950.0)]
        if cxs is None or cys is None:
            H, ye, xe = np.histogram2d(ev[:, 1], ev[:, 0], bins=256)
            py, px = np.unravel_index(int(np.argmax(gaussian_filter(H, 1.5))), H.shape)
            cy0, cx0 = 0.5 * (ye[py] + ye[py + 1]), 0.5 * (xe[px] + xe[px + 1])
            ev_c = ev[np.hypot(ev[:, 0] - cx0, ev[:, 1] - cy0) <= 450.0]
            idx_n = int(cid[1:])
            cxs = float(np.median(ev_c[:, 0])) + (34.0 if idx_n % 2 == 1 else -36.0)
            cys = float(np.median(ev_c[:, 1])) + (-30.0 if idx_n % 3 == 0 else 28.0)

        xb = np.linspace(cxs - hfov, cxs + hfov, 385)
        yb = np.linspace(cys - hfov, cys + hfov, 385)
        m = (ev[:, 0] >= xb[0]) & (ev[:, 0] < xb[-1]) & (ev[:, 1] >= yb[0]) & (ev[:, 1] < yb[-1])
        ev_b = ev[m]
        cb_raw = apply_d4_cube(np.histogramdd((ev_b[:, 2], ev_b[:, 1], ev_b[:, 0]), bins=(EBINS, yb, xb))[0], mir, deg)
        cb_odd = apply_d4_cube(np.histogramdd((ev_b[0::2, 2], ev_b[0::2, 1], ev_b[0::2, 0]), bins=(EBINS, yb, xb))[0], mir, deg)
        cb_evn = apply_d4_cube(np.histogramdd((ev_b[1::2, 2], ev_b[1::2, 1], ev_b[1::2, 0]), bins=(EBINS, yb, xb))[0], mir, deg)

        mp4_p = TASK_DIR / "environment" / "assets" / "videos" / f"{cid}.mp4"
        if mp4_p.exists() and mp4_p.stat().st_size > 20_000:
            c_max = round(float(max(float(cb_raw.max()), 1.0)), 2)
        else:
            c_max = encode_cube_mp4(cb_raw, mp4_p)
        cb_dec = sp_mod.decode_xray_cube_mp4(mp4_p, c_max)

        r_raw = sp_mod.solve_cube(cb_raw)
        r_dec = sp_mod.solve_cube(cb_dec)
        r_odd = sp_mod.solve_cube(cb_odd)
        r_evn = sp_mod.solve_cube(cb_evn)

        assert r_raw["has_interior_compact_continuum"] == exp_cco == r_dec["has_interior_compact_continuum"], f"{cid} CCO"
        assert r_raw["has_diffuse_fe_k_line"] == exp_fek == r_dec["has_diffuse_fe_k_line"], f"{cid} FeK"
        assert abs(r_raw["diffuse_median_energy_kev"] - r_dec["diffuse_median_energy_kev"]) <= 0.030
        assert abs(r_odd["diffuse_median_energy_kev"] - r_evn["diffuse_median_energy_kev"]) <= 0.035

        cubes_query[cid] = {"c_max_counts": c_max}
        cubes_gt[cid] = r_raw
        decoded_cubes[cid] = cb_dec
        odd_cubes[cid] = cb_odd
        evn_cubes[cid] = cb_evn
        provenance_cubes.append({
            "cube_id": cid,
            "source_observation": title,
            "fits_file": fn,
            "n_events": int(len(ev_b)),
            "d4_mirror_x": mir,
            "d4_cw_deg": deg,
        })

    # Mine 4-way-verified Equivalent-Width probes across all 7 spectral classes!
    pool_by_class: dict[str, list] = {k: [] for k in [n for n, _, _ in LINE_COMPLEXES] + ["continuum"]}
    for cid in sorted(decoded_cubes):
        cb_d, cb_o, cb_e = decoded_cubes[cid], odd_cubes[cid], evn_cubes[cid]
        pks_d, _ = sp_mod.detect_compact_peaks(cb_d)
        pks_o, _ = sp_mod.detect_compact_peaks(cb_o)
        pks_e, _ = sp_mod.detect_compact_peaks(cb_e)

        sites = set()
        ys, xs = np.nonzero(pks_d)
        for ry, rx in zip(ys, xs):
            if 22 <= rx < 362 and 22 <= ry < 362:
                sites.add((int(rx), int(ry)))

        # EW ratio maps for each complex!
        for _, e0, e1 in LINE_COMPLEXES:
            w = (EC >= e0) & (EC <= e1)
            cw = ((EC >= max(0.55, e0 - 0.25)) & (EC < e0)) | ((EC > e1) & (EC <= min(6.95, e1 + 0.25)))
            b_img = gaussian_filter(cb_d[w].sum(0), 2.5)
            c_img = gaussian_filter(cb_d[cw].sum(0), 2.5) * (w.sum() / max(1, cw.sum()))
            ew_map = np.maximum(0.0, b_img - c_img) / (c_img + 4.0)
            lm = (ew_map == maximum_filter(ew_map, size=11)) & (b_img > 10.0)
            by, bx = np.nonzero(lm)
            for idx in np.argsort(ew_map[by, bx])[::-1][:22]:
                ry, rx = int(by[idx]), int(bx[idx])
                if 22 <= rx < 362 and 22 <= ry < 362:
                    sites.add((rx, ry))

        hc_map = gaussian_filter(cb_d[(EC >= 3.0) & (EC <= 5.8)].sum(0), 2.5)
        lm_hc = (hc_map == maximum_filter(hc_map, size=13)) & (hc_map > np.percentile(hc_map, 95))
        hy, hx = np.nonzero(lm_hc)
        for ry, rx in zip(hy[:20], hx[:20]):
            if 22 <= rx < 362 and 22 <= ry < 362:
                sites.add((int(rx), int(ry)))

        yy, xx = np.mgrid[:384, :384]
        for px, py in sorted(sites):
            pd = sp_mod.solve_probe(cb_d, px, py, pks_d)
            po = sp_mod.solve_probe(cb_o, px, py, pks_o)
            pe = sp_mod.solve_probe(cb_e, px, py, pks_e)
            if not (pd["dominant_spectral_feature"] == po["dominant_spectral_feature"] == pe["dominant_spectral_feature"]):
                continue
            if abs(po["net_hardness_ratio"] - pe["net_hardness_ratio"]) > 0.048:
                continue
            if abs(po["net_median_energy_kev"] - pe["net_median_energy_kev"]) > 0.058:
                continue

            rr = np.hypot(xx - px, yy - py)
            tot_ap = float(cb_d[:, rr <= 5.0].sum())
            if tot_ap < 130.0:
                continue

            unsub = cb_d[:, rr <= 5.0].sum(1)
            su, hu = float(unsub[:15].sum()), float(unsub[15:].sum())
            hr_u = (hu - su) / (hu + su + 1e-9)
            cs_u = np.cumsum(unsub)
            me_u = float(np.interp(0.5 * cs_u[-1], cs_u, EC))
            raw_dom = max(LINE_COMPLEXES, key=lambda it: float(unsub[(EC >= it[1]) & (EC <= it[2])].mean()))[0]
            fails_naive = int(
                (raw_dom != pd["dominant_spectral_feature"])
                + (abs(hr_u - pd["net_hardness_ratio"]) > 0.12)
                + (abs(me_u - pd["net_median_energy_kev"]) > 0.16)
            )
            pool_by_class[pd["dominant_spectral_feature"]].append((fails_naive, tot_ap, cid, px, py, pd))

    print("EW 4-way verified pool by class:", {k: len(v) for k, v in pool_by_class.items()})

    selected = []
    for k in pool_by_class:
        pool_by_class[k].sort(key=lambda r: (r[0], r[1]), reverse=True)

    quotas = {
        "continuum": 11,
        "Si_XIII": 11,
        "Fe_L_Ne": 10,
        "O_VIII": 4,
    }

    def can_add(cid: str, px: int, py: int) -> bool:
        for _, _, ocid, opx, opy, _ in selected:
            if ocid == cid and math.hypot(px - opx, py - opy) < 13.0:
                return False
        return True

    for cls_name, q in quotas.items():
        cnt = 0
        for pass_cap in (1, 2, 3, 5, 7):
            for item in pool_by_class.get(cls_name, []):
                if cnt >= q or len(selected) >= 36:
                    break
                if item in selected:
                    continue
                _, _, cid, px, py, _ = item
                if sum(1 for x in selected if x[2] == cid) >= pass_cap:
                    continue
                if can_add(cid, px, py):
                    selected.append(item)
                    cnt += 1

    all_rem = sorted([it for v in pool_by_class.values() for it in v], key=lambda r: (r[0], r[1]), reverse=True)
    for cap_c in (4, 6, 8):
        for item in all_rem:
            if len(selected) >= 36:
                break
            if item not in selected and can_add(item[2], item[3], item[4]) and sum(1 for x in selected if x[2] == item[2]) < cap_c:
                selected.append(item)

    assert len(selected) == 36, f"Expected 36 probes, got {len(selected)}"
    selected.sort(key=lambda r: (r[2], r[3], r[4]))

    probes_query = {}
    probes_gt = {}
    for idx, (_, _, cid, px, py, pd) in enumerate(selected, start=1):
        pid = f"P{idx:02d}"
        probes_query[pid] = {"cube_id": cid, "pixel_x": int(px), "pixel_y": int(py)}
        probes_gt[pid] = pd

    print("Selected 36 probes class counts:", dict(Counter(v["dominant_spectral_feature"] for v in probes_gt.values())))
    print("Selected 36 probes cube counts :", dict(Counter(v["cube_id"] for v in probes_query.values())))

    qdoc = {"cubes": cubes_query, "spectral_probes": probes_query}
    gt_doc = {"cubes": cubes_gt, "spectral_probes": probes_gt}
    write_lf(TASK_DIR / "environment" / "assets" / "xray_queries.json", json.dumps(qdoc, indent=2) + "\n")
    write_lf(TASK_DIR / "tests" / "gt.json", json.dumps(gt_doc, indent=2) + "\n")
    write_lf(
        TASK_DIR / "authoring" / "provenance.json",
        json.dumps(
            {
                "source": "NASA Chandra X-Ray Observatory Data Archive (CDA) ACIS Level-2 Event Files",
                "license": "CC0-1.0 (US Government Public Domain)",
                "cubes": provenance_cubes,
            },
            indent=2,
        )
        + "\n",
    )

    tmp_ans = WCH / "_tmp_verify_ans.json"
    pred_ans = sp_mod.solve_workspace(TASK_DIR / "environment" / "assets", tmp_ans)
    rw, rep = ev_mod.grade_predictions(pred_ans, gt_doc)
    print(f"[SOLVE VERIFY] reward={rw} cubes={rep['cubes_passed']}/12 probes={rep['probes_passed']}/36")
    assert rw == 1 and rep["cubes_passed"] == 12 and rep["probes_passed"] == 36, f"Solver mismatch: {rep}"


if __name__ == "__main__":
    main()
