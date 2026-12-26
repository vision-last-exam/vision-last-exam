# Provenance & Solvability Audit: `phys-bos-plume-001`

## 1. Source, License & Zero-Face Audit

- **Dataset**: Data for *"Schlieren and BOS velocimetry of a round turbulent helium jet in air"*
- **DOI**: [`10.5281/zenodo.6136052`](https://doi.org/10.5281/zenodo.6136052) (**CC BY 4.0**)
- **Authors & Companion Paper**: Gary S. Settles and Alex Liberzon, *"Schlieren and BOS velocimetry of a round turbulent helium jet in air,"* *Optics and Lasers in Engineering*, vol. 156, 107104, 2022 (`10.1016/j.optlaseng.2022.107104`).
- **Benchmark Quadrant**: `D01 Physical Sciences` × `I. Micro-Perception` × `multi_image` (fills a `0`-task blank cell in VLE `v0.1`).
- **Privacy (`strict_zero_face`)**: All `200` lossless `208×208` 8-bit grayscale PNG exposures are interior crops of a laboratory BOS dot screen (`x in [440, 984]`, with the right-edge nozzle silhouette at `x >= 992` completely excluded). Visual contact-sheet audit of all frames confirmed `0` human faces or identifying lab text, and every PNG was freshly encoded from raw arrays with zero EXIF/tEXt metadata.

## 2. Physics, Ground-Truth Anchoring & Anti-Shortcut Verification

A transparent round turbulent helium jet ($d = 1.4\text{ mm}$) discharging at $U_j = 436\text{ m/s}$ ($Re_d = 5890$, `20210419-Run1`) or $U_j = 682\text{ m/s}$ ($Re_d = 11300$, `20210420-Run1`) produces refractive-index gradients ($\propto \int \nabla n\,dz$) that deflect background pattern rays by `< 0.12 px` RMS at `6,000 fps` (`0.26 mm/px`):

1. **Hardware-anchored objective ground truth**:
   - `flow_direction`: exact experimental downstream axis (`-x` in raw sensor coordinates) transformed through the deterministic D4 orientation (`"left"`, `"right"`, `"up"`, `"down"`) applied to each active burst, and `null` for the 2 authentic `6,000 fps` quiescent ambient crops outside the near-nozzle jet cone (`burst_02`, `burst_06`).
   - `reynolds_number`: exact experimental run regime (`5890` vs `11300`, or `null`).
   - `plume_axis_px`: exact physical nozzle barrel centerline (`y_nozzle = 254.5 px` measured on the uncropped right-edge nozzle silhouette `x >= 992`) mapped through each burst's exact crop offset and transverse flip (`±14.0 px` tolerance).
2. **Anti-shortcut verification**:
   - Per-burst joint linear standardization (`mean = 128.0, std = 26.0` on `tare`) removes raw brightness/contrast differences between the two experimental runs, and the periodic BOS background screen produces uniform `> 0.92` self-periodicity NCC across unrelated locations so `tare.png` matching leaks zero run or station identity.
   - Raw pixel intensity spatio-temporal correlation without `tare.png` BOS refractive demodulation locks onto stationary background grid periodicity (`dx = 0` or grid period) and fails (`reward = 0`).
   - Blind unsupervised BOS demodulation + rigid camera drift subtraction + lag-1 2D eddy advection velocimetry (`authoring/reference_solver.py`) recovers **8 / 8** flow directions, **8 / 8** Reynolds numbers, and **6 / 6** plume centerlines (`reward = 1`).
