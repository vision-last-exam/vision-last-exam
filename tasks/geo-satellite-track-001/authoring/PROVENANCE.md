# Satellite traffic survey: provenance and checks (0.2.0)

## Source and scope

D05 × Micro-Perception × silent video. The task is maintaining identity at the scale of individual few-pixel signatures. Distances and headings test whether the same moving core was located in both image and ground coordinates. This is not real-world geolocation.

Source: 苏晓雪 and 王万里, *Jilin-1 Satellite Video Single-Object Tracking Dataset*, v1.0.0, CC BY 4.0, [Zenodo 24377322](https://doi.org/10.5281/zenodo.24377322). See NOTICE. The four record MD5s, both archive SHA-256 values from the build report and all 28 entries of `SHA256SUMS.txt` were verified. The archived manifest matches the separate download byte for byte.

- Full ZIP SHA-256: `768af4292580d6b72ca60f3fcfff55ce01fd5f04c737d8601f4258eb089f1b22`
- Annotations ZIP SHA-256: `664d275e823333f42377ffa6399d992edf03e5c9a2a85a3fea501c5e27c676e3`

The four source AVIs cover three source scenes. The restored variant shares a scene and is excluded. The 1,174 official single-object records include ten partial and no complete occlusions. They do not label these platoons. All forty targets use the same independently measured photometric definition, not the release's box centers, hand-entered answers or predictions from the blind solution. The eight windows are not eight independent passes. The blackout corridors, survey north and GSD are exercise conditions, not natural bridge events or geodetic claims. No vehicle was moved relative to the road or copied into another scene.

| Clip | Source stem | Native frames inclusive | Stride | Targets |
|---|---|---:|---:|---:|
| 01 | Stabilization | 123–323 | 2 | 5 |
| 02 | Durango_Mexico_2015.11_02 | 16–216 | 2 | 5 |
| 03 | Stabilization | 8–208 | 2 | 6 |
| 04 | Durango_Mexico_2015.11_02 | 45–245 | 2 | 4 |
| 05 | Durango_Mexico_2015.11_01 | 136–236 | 1 | 5 |
| 06 | Stabilization | 119–219 | 1 | 5 |
| 07 | Durango_Mexico_2015.11_02 | 22–222 | 2 | 5 |
| 08 | Stabilization | 256–456 | 2 | 5 |

## Independent metrology

Run `python3 -I /path/to/authoring/replay.py /path/to/extracted-release` outside the release directory with NumPy and OpenCV. The script reconstructs all scored fields using only the original AVIs and `controls.json`. The controls contain zero-based source indices, median static-feature shifts measured every fourth native frame and interpolated to the 25 Hz clock, grid geometry, aperture hints, the six sensor projections and the two moving gap definitions. The apertures identify components on unmasked source tracks traced from residual peaks at four-frame intervals. They are not the scored centers. Registered temporal medians use every fourth source frame. At each fix, subtract that median in the native grid and recenter a 4.5-pixel circular aperture three times using positive excess above 40% of local peak. These measurements precede synthetic cover, haze and camera projection. Replay recovered every discrete field exactly and all numerical values within 5e-13 of the stored reference.

The map grids use 90-degree rotation increments without changing sampling pitch. Region C has a linear display adjustment (0.6 times luma plus 44). Camera rendering uses cubic sampling, smooth pointing motion, a 0.74–1.32 magnification sweep, over 65 degrees of roll, variable foreshortening, projective division, optional reflection and drifting spatial gain and additive haze. The same transform applies to each entire source frame. Sensor loss is the union of two moving strips in ground coordinates. Each `gaps` entry gives the unit normal, projected offset at the reference time, signed rate, half-width and reference frame. `hidden` gives the two inclusive intervals per target in aperture order where the full measurement disk is within dropout. Every target had 40–47 fully covered frames. The decoded pixels inside each projected disk were checked for zero in these intervals and for complete exposure at the 40 seeds and 200 queries. All targets stayed in frame. The closest and next closest pairs differ by at least 1.7 ground pixels in every clip.

All 808 full-range monochrome Y planes were verified pixel-for-pixel after QP 0 H.264 encoding. Only neutral chroma is added. No audio, source name or descriptive tags are present. YuNet 2023mar, threshold 0.50, on all frames and three maps at native size and 2× linear enlargement: 1,622 evaluations, zero detections.

## Solvability reason and shortcut checks

Static structures remain visible at the measurement epochs. Compare both parities against all maps, then recover full homographies from static correspondences and refine jointly with a spatial brightness model. Extract compact positive residuals in map coordinates. Fit local tracklets around observations, compare integrated endpoint velocities, previous displacement and radiance, and enforce one-to-one assignment across the gaps. This separates turning and braking traffic from adjacent followers. The solver uses only the public survey, PNGs and MP4s, not the source controls or fixed visibility schedules.

In a four-CPU, network-disabled Docker run with only solution and public inputs supplied, the solver took 18.336 s. All discrete fields matched. Maximum errors were below 0.686 px, 0.355 m sampled path, 0.209 m net, 0.558° heading and 0.0443 m/s speed. Minimum adjacent speed gaps in A, B and C were respectively 0.2059, 0.5980 and 0.3438 m/s (rounded); even the smallest exceeds four times the global maximum speed error.

Fitting the exact ground-to-sensor correspondences on a uniform four-pixel sensor lattice with the correct parity, a least-squares similarity gave mean frame RMS errors of 12.2–13.5 px across clips; full affine gave 10.4–11.4 px. On exposed pixels the 75th percentile absolute difference against the geometrically aligned, unadjusted source composite ranged from 25 to 34 DN across clips.

At the 2.5 px gate, holding seeds fixed passed 1/200 fixes, raw LK 42/200, CSRT 48/200, KCF 1/200, and nearest-neighbor on registered residual peaks 68/200. None recovered all five fixes of even one target. LK used 11×11 windows and max pyramid level 3; CSRT/KCF used 9×9 initial boxes and held on loss (OpenCV contrib 4.12). Nearest-neighbor used the solution's sampled frames and retained its last ground point when no observation was available. These are algorithmic baselines, not an independent model evaluation.
