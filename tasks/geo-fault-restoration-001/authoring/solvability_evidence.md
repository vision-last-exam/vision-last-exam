# Restoring the Cholame channel

## Solvability Reason

The DEM resolves the floor and banks of the anchored reach and a sequence of competing incisions across the scarp. Fit thalweg direction and longitudinal grade on each side, then compare the projected bed heights and translate the opposite block along strike to close the lateral gap. One sustained reach minimizes the joint mismatch and gives 57.78 m of right-lateral slip, consistent with the independent 57.8 m restoration in [Zielke et al., Table S1, measurement 16](https://www.seismosoc.org/Publications/BSSA_html/bssa_102-3/2011230-esupp/Lk35b/index.html). Its section minimum varies by at most 2.24 pixels in the perturbation test, and the nearest other minimum is 63 pixels away, leaving ample room for the inclusive 18-pixel radius.

![Observed relief, backslip, section and lateral closure](evidence_crops.png)

## External measurement and calibration

The task uses a public-domain [USGS 3DEP 1 m bare-earth DEM](https://catalog.data.gov/dataset/1-meter-digital-elevation-models-dems-usgs-national-map-3dep-downloadable-data-collection), project CA_FEMAR9Estrella_2019_D20. The reference measurements used earlier topography. Neither the archival figures nor the site identifiers enter the workspace.

| Source | Marker | Reported displacement and quality |
|---|---|---|
| [Zielke et al. 2012, BSSA 102, 1135–1154](https://doi.org/10.1785/0120110230), [Table S1](https://www.seismosoc.org/Publications/BSSA_html/bssa_102-3/2011230-esupp/), #16 | Lk35b, 35.71487° N, 120.27111° W | 57.8 m, 55–60 m, High-Moderate |
| [Lienkaemper 2001, BSSA 91, Table 2, p. 1664](https://www.resolutionmineeis.us/sites/default/files/references/lienkaemper-2001.pdf#page=6) | 35b | 54 ± 5 m, medium, interaction with 35a |
| Same table | 35c and 35a2 | 82 ± 5 m and 70 ± 10 m |
| [Zielke et al., #17](https://www.seismosoc.org/Publications/BSSA_html/bssa_102-3/2011230-esupp/Sieh3/index.html) | Sieh3 / Lk35a | 4.4 m, 3.8–5 m, High-Moderate |

The catalog gives **one WGS84 site coordinate** for Lk35b. The two crossings appear graphically in the [UTM profile-location figure](https://www.seismosoc.org/Publications/BSSA_html/bssa_102-3/2011230-esupp/Lk35b/images/Lk35b_PrfLoc.jpg). Their tabulated coordinates below are derived measurements. The article does not print separate coordinate tuples. The [profile fit](https://www.seismosoc.org/Publications/BSSA_html/bssa_102-3/2011230-esupp/Lk35b/images/Lk35b_Prof.jpg) supplies an independent optimum. The 57.8 m measures accumulated displacement, not the slip of one earthquake.

| Crossing | Published figure x,y | Registered UTM 10N easting, northing (m) | Task pixel x,y |
|---|---|---|---|
| Blue section with upstream yellow line | 507.54, 348.82 | 746820.46, 3955766.02 | 1142.49, 1168.56 |
| Red section with downstream yellow line | 860.34, 472.75 | 746894.71, 3955744.94 | 1071.15, 1139.09 |

Run `python register.py <USGS.tif> <Lk35b_PrfLoc.jpg>` in this directory. It intersects fitted colored lines, fixes the map scale from tick spacing and the zone rotation from grid convergence, and fits translation and illumination to the terrain around the published site. At 1 m smoothing the normalized correlation is 0.963. Smoothing from 0.5 to 2 m moves the downstream registration by under 0.1 px. The table's decimals show computation precision. They do not establish centimetre survey accuracy.

The upstream anchor samples the DEM floor within 0.7 px of the mapped crossing. The downstream figure position rounds to [1071, 1139] independently of the solver. The mapped fault lies near h = 20 m in the local coordinates U + sT + hN. The survey section h = 32 m follows the published downstream profile. At s = 71 m, P = (1071.12, 1139.02). No candidate positions are supplied.

## What distinguishes the older connection

The term *beheaded* refers to separation from the original upstream drainage. An abandoned reach can acquire a new feeder. Present runoff from U winds into s = 8. Another head near s = 59 now competes for the s = 71 reach. A criterion requiring every old downstream reach to have no feeder today can therefore reject the correct pairing.

The oracle follows local minima on consecutive 1 m sections. It fits the upstream reach over h = −12 through +4 and downstream reaches over h = 26 through 42, leaving out their seed rows. These windows reduce the influence of bends at the break. Of the full section's troughs, 20 pass persistence, edge and downhill checks. At the midway plane h = 16 compare the two strike slopes, the two grades and the projected bed-height difference divided by 32 m. The Euclidean norm of those three dimensionless residuals ranks the matches. No offset prior or article values enter this code.

| s (m) | Strike slope | Grade | Projected height (m relative) | Joint residual |
|---|---:|---:|---:|---:|
| U | +0.426 | −0.279 | 60.99 | — |
| 71 | +0.343 | −0.254 | 62.52 | 0.099 |
| 553, next lowest cost | +0.265 | −0.333 | 65.86 | 0.228 |
| 138, next local trough | +0.172 | −0.250 | 69.03 | 0.359 |
| 8, modern route | −0.258 | −0.259 | 58.67 | 0.688 |

The projected centre lines differ by 65.533 − 7.748 = 57.785 m before rounding the components. Facing N, the right-hand direction is T, and the downstream centre is displaced toward positive T. Applying −57.8 T leaves about 0.02 m lateral misfit at the midway plane and 0.35 m at the mapped cut. The projected height difference at the midway plane is 1.54 m. The plot shows a lateral fit with post-offset erosion. A perfect elevation seam or certainty at exactly one slip value would exceed the evidence. All 12 combinations of fit spans 7–10 and smoothing scales 0.75, 1, 1.5 px recover the same channel, with fitted offsets 57.54–58.09 m.

A second check in `neighbors.py` includes the seed rows. The old pairings (−145, −60), (0, 71) and (59, 138) preserve ordering with projected right offsets 78.82, 58.02 and 75.79 m. The flanking values agree with the scale of the 35c and 35a2 field estimates. These are candidate correlations, not surveyed identifications of every surrounding trough. Bank relief 6 m either side of U is 2.55 and 1.22 m, compared with 3.26 and 2.74 m at the match and only 0.80 and 0.76 m at s = 138. Assigning U to 138 requires 127.45 m of slip and an 8.05 m projected bed step.

## Measurement checks and shortcut tests

* With 0.10 m minimum prominence and 8 m minimum separation, the full h = 0, 20 and 32 sections have 42, 40 and 40 troughs. These are reproducible relief counts. Some are minor rills or other lows. There is no claim of 40 independently mapped offset channels.
* Without a prominence threshold the immediate neighboring minima on the prescribed section are s = 8 and 138. Distances are 63 and 67 px. The radius 18 is below half of either. At h = 30…34 and smoothing 0.5, 1, 1.5 and 2 px, the minimum stays within s = 70…72. The largest continuous shift from the nominal pick is √5 px, below 4 px even allowing an additional √2 px for two rounding operations.
* The section has 2,803 integer positions. An uninformed uniform draw over these and both senses succeeds with probability at most 39 / (2 × 2,803), or 0.70%. A zero-displacement projection based on the instructions or file headers misses by 71.45 px. All three PNGs contain only IHDR, IDAT and IEND.
* Run `python -B cv_baselines_fail.py`. The NCC searches use both signs over ±1,000 m. Even granting the correct slip sign, the D8, profile and hillshade predictions miss by 62.97, 364.36 and 215.81 px respectively. The 1D method averages elevation and first-difference correlations. Radii of 8, 16, 24, 32, 48, 64, 96 and 128 m all fail. The 2D method averages both lights and three patch sizes. These tests cover the stated shortcuts only.

## Reproduction and review

Use the raw URLs and hashes in `provenance.json`. Run `python render.py <USGS.tif>` with rasterio, NumPy, SciPy and Pillow, then `python -B evidence.py` with Matplotlib for the figure and perturbations. Run `python -B check_gates.py` for the asset, file and distance checks. The full original GeoTIFF remains outside the task.

The official geo prefix maps to D05 Civil & Earth Sciences. The single inference is a historical drainage restoration from measured relief. Its data and matching constraints are independent of gravitational lensing, laboratory imaging and coin attribution. The requested shorthand D04 designates Industrial Engineering in the supplied guide and validator.

See `frontier_test.json` for the single blind xhigh run. It chose s = 138 and earned 0. The run used local code execution with web search disabled and the workspace sandbox configured to deny network access. Remote inference used HTTPS. This result does not predict every future run. Codex assisted with design, implementation and testing. Human review of the science, prompt, evidence and AI disclosure is required before submission.
