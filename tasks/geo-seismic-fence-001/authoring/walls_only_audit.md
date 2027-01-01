# Walls-Only 3D Solvability Audit (`geo-seismic-fence-001`)

This audit directly addresses review feedback under `TASK_DESIGN.md §§3.1–3.2` requiring a **100% walls-only** proof of solvability (using ONLY the released PNG walls and candidate slices, with zero access to the hidden 3D interior volume or `tests/gt.json`).

---

## 1. Honest Forensic Audit of Initial `L=128, G=36, dt=±20` Geometry

Before rebuilding, we ran strictly walls-only 3D geophysical inversion across three distinct physical families and 19+ parameter configurations on the original `128x128x128` (`G = 36`, `dt = ±20`) assets:
1. Closed-loop & fault-masked **Periodic Relative Geological Time (RGT) + 2D Coons / Harmonic / Biharmonic / Robust-Polynomial** surface interpolation;
2. Coupled-transport **3D Plane-Wave Destruction (PWD) Elliptic BVP PDE** (Fomel 2002 / Hale 2009);
3. Coherence-weighted **2nd-Order Midpoint (`RK2`)** dip tracing with mutual-coherence consensus.

**Findings (confirming the reviewer's concern):**
- No un-cherry-picked walls-only 3D solver recovered `12/12` on the original `L=128, G=36, dt=±20` assets (max stable score: **`10/12`** Joint24 / **`9/12`** Direct12).
- Even given **exact oracle boundary curves** `H_true|_walls` on the `128x128` outer walls, unobservable interior curvature ("bubble modes" `sin(pi x/L) sin(pi y/L)` that vanish identically on all four walls) and corner-fault drag induced vertical elevation errors comparable to the vertical seismic half-wavelength `lambda_t / 2 = 3..4` voxels (`180°` polarity inversion):
  - **Old `fence_08` (`B` vs `C`, `ac = +0.780`, `lambda_t/2 = 3`):** A steep SW corner fault down-threw the `W` wall by ~10 voxels relative to `[36:92, 36:92]`, producing **`+3.11` voxels 4-wall Coons bias (`> lambda_t/2 = 3` -> `180°` polarity flip)** and `+2.23` Biharmonic MAE. Even after excluding the faulted `W` wall (`NSE`-only), hidden interior `y`-curvature left `+0.96` voxels bias (`max 4.41`), causing negative `r64(B)` across 6/6 fault-masked `tau`-Coons configs and `C > B` across 3/3 3D PWD configs.
  - **Old `fence_02` (`Q` vs `F`, `lambda_t/2 = 3`):** An unobservable interior dome/basin bow (`-1.11` voxels Coons bias, `-0.93` Poly2, `-2.18` Biharmonic) equaled `~67°` phase error, causing **19/19** walls-only runs across all three families to score decoy `F` above true `Q` at `t* = 64`.
  - **Old `fence_05` (`S` vs `L`, `ac = +0.746`, `lambda_t/2 = 4`):** `Coons_Bias = -0.59` voxels; walls-only RGT+Coons visibly recovered the curved NE–SW ridge (`t=64`) vs straight vertical N–S column (`t=44`, positive 2x2 joint margin `+0.04..+0.18`), but because `dt = -20` aliased near `~2` seismic wavelengths, direct `r64` margins were thin and both 3D PWD (3/3) and RK2 (10/10) favored decoy `L`.

---

## 2. Pre-Registered Rebuild (`B2_L96_G20_dt28`)

To eliminate both physical underdetermination modes without any block cherry-picking or fault-specific heuristics, we applied a single pre-registered geometric update on the **exact same 12 non-adjacent Parihaka checkerboard centers** (`128`-voxel coarse stride, parity `(r + c) % 2 == 0`, `0` dropped blocks, same `56x56` interior slices):
- **Centered lateral enclosing box `B_XY = 96` (`offset = +16` inside each `128x128` cell, `G = 20`-voxel blind margin on all four sides, zero shared wall/slice pixels):** Reduces $O(L^2)$ interior bubble-mode curvature error by `(96/128)^2 = 0.56` and steps past the outer SW corner fault of `fence_08` while preserving `>= 160`-voxel axial (`>= 32`-voxel diagonal) rock separation between blocks.
- **Non-aliased off-depth decoy shift `dt = ±28` voxels (`t = 36` or `t = 92`):** Breaks the `dt ≈ 2 * lambda_t` vertical wavelet periodicity alias (`max ac(T, D)` drops from `+0.780` to `+0.431`, `mean = -0.076`).

---

## 3. 100% Walls-Only Reference Oracle (`solution/solve.py`) & Parameter-Stability Proof

`solution/solve.py` (invoked by `solution/solve.sh` during Harbor `--agent oracle`) reads **ONLY** `/workspace/fence_01.png`..`fence_12.png` and `/workspace/slice_A.png`..`slice_X.png` (zero hidden interior cube, zero `gt.json`, zero hardcoded decoy shift `dt`):
1. Unwraps the four native `96x128` walls (`N, S, W, E`) into a closed periodic `380x128` perimeter cylinder;
2. Computes periodic 2D structure-tensor dip `p = dt/ds` and coherence, solving the sparse closed-loop **Relative Geological Time (RGT)** linear system for strictly monotonic `tau(s, t)`;
3. Inverts `tau(s, t)` to closed horizon elevation curves `t(s; tau_k)` and amplitudes `A(s; tau_k)`, interpolates 3D surfaces `t(x, y; tau_k)` across `[20:76, 20:76]` via transfinite Coons patch and amplitudes via inverse-distance weighting, and inverts monotonically in depth to reconstruct the full interior volume `V_hat[56, 56, 128]`;
4. Correlates all 24 candidates against `V_hat[:, :, t]` at target depth `t* = 64` and across off-depths (`|t - 64| >= 10`) and solves the exact 24-slot joint assignment (`12` target slots + `12` same-block off-depth decoy slots per `instruction.md`).

### 3.1 Parameter-Stability Sweep (`7/7` Configs Pass `12/12`, `reward = 1`)

| Walls-Only RGT Configuration | `(sg, st, lam_t, lam_s2)` | Joint24 True | Joint24 Decoy | Direct64 Hung | Pairwise `T > D` | Min `mDir` | Min `mJ2` | Reward |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `RGT_default` (`solution/solve.py`) | `(1.5, (6,3), 0.12, 0.03)` | **`12/12`** | `10/12` | `11/12` | **`12/12`** | `+0.243` | `+0.244` | **`1`** |
| `RGT_fine` | `(1.0, (4,2), 0.08, 0.02)` | **`12/12`** | `10/12` | `11/12` | **`12/12`** | `+0.291` | `+0.356` | **`1`** |
| `RGT_medfine` | `(1.2, (5,2.5), 0.10, 0.02)` | **`12/12`** | `10/12` | `11/12` | **`12/12`** | `+0.339` | `+0.364` | **`1`** |
| `RGT_coarse` | `(2.0, (8,4), 0.18, 0.05)` | **`12/12`** | `10/12` | `11/12` | **`12/12`** | `+0.099` | `+0.082` | **`1`** |
| `RGT_iso` | `(1.5, (5,5), 0.12, 0.03)` | **`12/12`** | `10/12` | `11/12` | **`12/12`** | `+0.325` | `+0.350` | **`1`** |
| `RGT_stiff` | `(1.5, (6,3), 0.25, 0.06)` | **`12/12`** | **`12/12`** | `11/12` | **`12/12`** | `+0.260` | `+0.263` | **`1`** |
| `RGT_loose` | `(1.5, (6,3), 0.06, 0.01)` | **`12/12`** | `10/12` | `11/12` | **`12/12`** | `+0.226` | `+0.225` | **`1`** |

### 3.2 Per-Block Walls-Only Breakdown (`RGT_default`, Zero Hidden Interior Data)

| Fence | Grid | Raw Clip | Decoy `dt` | `ac(T, D)` | Walls-Only `r64(T)` | Walls-Only `r64(D)` | Best Other `r64(O)` | Direct Margin `r(T)-r(D)` | Joint 2x2 Margin `mJ2` | Matched |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `fence_01` | `[0, 2]` | 0.147 | `+28` | `-0.242` | `+0.513` | `-0.507` | `+0.442` | `+1.020` | `+1.119` | Exact |
| `fence_02` | `[2, 4]` | 0.088 | `-28` | `+0.157` | `+0.608` | `+0.365` | `+0.583` | `+0.243` | `+0.244` | Exact |
| `fence_03` | `[0, 4]` | 0.114 | `+28` | `-0.477` | `+0.729` | `-0.510` | `+0.537` | `+1.239` | `+1.349` | Exact |
| `fence_04` | `[2, 0]` | 0.130 | `+28` | `+0.296` | `+0.168` | `-0.325` | `+0.408` | `+0.493` | `+0.576` | Exact |
| `fence_05` | `[2, 2]` | 0.108 | `-28` | `-0.395` | `+0.717` | `-0.746` | `+0.444` | `+1.463` | `+1.672` | Exact |
| `fence_06` | `[1, 5]` | 0.122 | `-28` | `+0.151` | `+0.827` | `+0.488` | `+0.454` | `+0.339` | `+0.430` | Exact |
| `fence_07` | `[1, 3]` | 0.121 | `-28` | `+0.336` | `+0.891` | `+0.397` | `+0.406` | `+0.495` | `+0.420` | Exact |
| `fence_08` | `[3, 1]` | 0.137 | `-28` | `-0.330` | `+0.791` | `-0.427` | `+0.166` | `+1.218` | `+1.281` | Exact |
| `fence_09` | `[0, 0]` | 0.183 | `-28` | `-0.404` | `+0.829` | `-0.452` | `+0.537` | `+1.281` | `+1.491` | Exact |
| `fence_10` | `[3, 5]` | 0.136 | `+28` | `+0.431` | `+0.703` | `+0.291` | `+0.290` | `+0.411` | `+0.473` | Exact |
| `fence_11` | `[1, 1]` | 0.201 | `+28` | `-0.233` | `+0.879` | `-0.000` | `+0.467` | `+0.880` | `+1.081` | Exact |
| `fence_12` | `[3, 3]` | 0.035 | `-28` | `-0.206` | `+0.721` | `-0.088` | `+0.379` | `+0.809` | `+0.815` | Exact |

### 3.3 Anti-Shortcut Verification (`TASK_DESIGN.md §2.1 #5`)
- **29 non-RGT baselines** (classical 2D CV, boundary matching, shift-max, texture, spectral, keypoints, azimuth, 0-media metadata, AND planar/linear-dip extrapolations): **ALL `29/29` score `reward = 0`** (pure 2D/metadata max `6/12 = 50.0%`; `Border1D_lin_dip` max `8/12 = 66.7%` direct / `9/12 = 75.0%` under `Joint24` across 1,064 tested variants; `Coons_planar_dip` max `9/12 = 75.0%` constant-median / `11/12 = 91.7%` bilinear-dip across 1,330 tested variants; quadratic dip LSQ max `11/12` direct / `10/12` `Joint24`).
- **Open-loop `Euler` and `RK2` midpoint 3D dip-field tracing:** All `8/8` `Direct64` configs (`9/12`–`11/12`) and all `6/6` `pow_w = 2.0` `Joint24` configs (`9/12`–`11/12`) score `reward = 0`. In an independent pre-Astra adversarial sweep, `1/13` isolated single `RK2` config (`sg=1.5, st=5.0, pow_w=1.0`, `min_mJ2 = +0.221`) and a raw-averaged 4-model `RK2` ensemble (`RK2_ENS4_mean`, raw only) reached `12/12` with full `Joint24` depth sweeps (`t in [16..112]`).
- By contrast, the closed-loop 3D stratigraphic RGT flattening + transfinite Coons surface solver (`solution/solve.py`) recovers **`12/12` (`reward = 1`)** across `7/7` baseline configs and **`18/20`** extended perturbations (`11/11` `min_off_dt` values in `{1..30}`).
