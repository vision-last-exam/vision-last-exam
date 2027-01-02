# Dual-Polarization Doppler Radar Nyquist Dealiasing & Tornadic Debris Vortex Inversion

## Meteorological & Radar Physics Context

`/workspace/videos/` contains **12 silent dual-polarization weather radar loops** (`S01.mp4` through `S12.mp4`, each `4` frames at `2 fps`, `1152 x 384` grayscale triptych) derived from `0.5°`-elevation NOAA WSR-88D Level-II scans of severe convective windstorms (`0.35 km/px` = `350 m/px` spatial resolution on each `384 x 384` panel; radar gates begin at radial range $r_0 = 2.50\text{ km}$ from the WSR-88D antenna). To prevent geographic/station lookup, each storm sequence has undergone a fixed unknown dihedral $D_4$ transformation (`flip` + `90°` rotation) shared across its 4 frames and 3 panels, and the pixel coordinates of the radar station are unlabeled.

Each `1152 x 384` video frame consists of **three synchronized `384 x 384` horizontal panels**:

1. **Left Panel (`x = 0 .. 383`) — Equivalent Reflectivity Factor $Z_H$**:
   - Pixel `0` (`DN < 5`): no echo.
   - Pixel `10 .. 250`: linear mapping of $Z_H \in [-10.0,\; +70.0]\text{ dBZ}$:
     $$Z_H = -10.0 + \frac{\text{DN} - 10}{240} \times 80.0\text{ dBZ}.$$

2. **Center Panel (`x = 384 .. 767`, local `x_panel = x - 384`) — Raw Nyquist-Folded Radial Velocity $V_{\text{folded}}$**:
   - Pixel `0` (`DN < 2.5`): no echo.
   - Pixel `4` (`2.5 <= DN < 13.5`): **range-folded ("purple haze") ambiguous gate** — velocity is invalid here.
   - Pixel `16 .. 240`: linear mapping of **Nyquist-aliased** Doppler radial velocity $V_{\text{folded}} \in [-V_{\text{Nyq}},\; +V_{\text{Nyq}}]$:
     $$V_{\text{folded}} = -V_{\text{Nyq}} + \frac{\text{DN} - 16}{224} \times (2 V_{\text{Nyq}}),$$
     where each storm's unambiguous Nyquist velocity $V_{\text{Nyq}}$ (`20.9` to `35.4 m/s`) is listed in `/workspace/radar_queries.json`.
   - **Nyquist Velocity Folding**: True radial velocity $V_{\text{true}}$ (positive = outbound away from the radar antenna, negative = inbound toward the radar antenna) wraps modulo $2 V_{\text{Nyq}}$:
     $$V_{\text{true}}(x, y) = V_{\text{folded}}(x, y) + 2 k(x, y) V_{\text{Nyq}}, \qquad k(x, y) \in \{-2, -1, 0, +1, +2\}.$$

3. **Right Panel (`x = 768 .. 1151`, local `x_panel = x - 768`) — Copolar Correlation Coefficient $\rho_{hv}$**:
   - Pixel `0` (`DN < 5`): no echo.
   - Pixel `10 .. 250`: linear mapping of $\rho_{hv} \in [0.20,\; 1.05]$:
     $$\rho_{hv} = 0.20 + \frac{\text{DN} - 10}{240} \times 0.85.$$
   - Pure rain/snow exhibits high copolar correlation ($\rho_{hv} \ge 0.95$). A **Tornadic Debris Signature (TDS)** occurs when an intense vortex lofts non-meteorological debris, producing a localized $\rho_{hv}$ depression co-located with a high-reflectivity hook/debris ball **and** a strong compact de-aliased rotational velocity couplet outside the near-radar ground-clutter zone. Stationary ground clutter near the radar antenna and hail/melting-layer cores near un-unwrapped Nyquist fold boundaries act as non-tornadic confounders.

---

## Task Objective

Analyze `/workspace/videos/S01.mp4`–`S12.mp4` and `/workspace/radar_queries.json`, and write `/workspace/answer.json` with two top-level sections:

1. **`storms`** (`"S01"` through `"S12"`):
   - **`radar_origin_xy`** (`[float, float]`): `[x, y]` panel coordinates (`0 <= x, y < 384`, `x` = column, `y` = row) of the WSR-88D radar station.
   - **`has_tornadic_debris_signature`** (`bool`): `true` if the final scan (`frame_idx = 3`) contains an active Tornadic Debris Signature; `false` otherwise.
   - **`tds_vortex_last_xy`** (`[float, float]` or `null`): `[x, y]` panel coordinates of the TDS debris/vortex centroid on `frame_idx = 3` if `has_tornadic_debris_signature` is `true`, else `null`.
   - **`p99_precip_speed_mps`** (`float`): The **99th percentile** of $|V_{\text{true}}(x, y)|$ (in $\text{m/s}$) on `frame_idx = 3` evaluated strictly over all valid velocity gates satisfying $Z_H(x, y) \ge 30.0\text{ dBZ}$, $\rho_{hv}(x, y) \ge 0.90$, and radial distance $\ge 10.0\text{ km}$ (`>= 28.57 px`) from `radar_origin_xy`.

2. **`velocity_probes`** (`"P01"` through `"P36"`, defined in `/workspace/radar_queries.json` on `frame_idx = 3` at panel coordinates `(pixel_x, pixel_y)`):
   - **`nyquist_fold_k`** (`int` in `{-2, -1, 0, 1, 2}`): Exact integer Nyquist fold order $k$ at `(pixel_x, pixel_y)` on `frame_idx = 3`.
   - **`dealiased_vel_mps`** (`float`): De-aliased radial velocity $V_{\text{true}}$ (in $\text{m/s}$) at `(pixel_x, pixel_y)` on `frame_idx = 3`.

---

## Output Format (`/workspace/answer.json`)

```json
{
  "storms": {
    "S01": {
      "radar_origin_xy": [184.9, 69.5],
      "has_tornadic_debris_signature": true,
      "tds_vortex_last_xy": [169.4, 192.6],
      "p99_precip_speed_mps": 33.6
    },
    "S02": {
      "radar_origin_xy": [223.2, 164.1],
      "has_tornadic_debris_signature": false,
      "tds_vortex_last_xy": null,
      "p99_precip_speed_mps": 43.2
    }
  },
  "velocity_probes": {
    "P01": {
      "nyquist_fold_k": 1,
      "dealiased_vel_mps": 38.4
    }
  }
}
```

## Evaluation Criteria

- A storm `S01`–`S12` passes iff:
  1. Euclidean distance between `radar_origin_xy` and ground truth is `<= 4.5` $\text{px}$;
  2. `has_tornadic_debris_signature` matches ground truth exactly;
  3. When `false`, `tds_vortex_last_xy` is `null`; when `true`, Euclidean distance to ground truth is `<= 6.5` $\text{px}$;
  4. `|p99_precip_speed_mps - gt| <= 3.5` $\text{m/s}$.
- A velocity probe `P01`–`P36` passes iff `nyquist_fold_k` matches the exact integer ground truth **and** `|dealiased_vel_mps - gt| <= 2.2` $\text{m/s}$.

The task passes (**reward `1`**) iff at least **`10 / 12`** `storms` pass **and** at least **`33 / 36`** `velocity_probes` pass; otherwise **reward `0`**.
