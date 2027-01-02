# Locate a lunar eclipse observer using one unidentified reference star

[PR #683](https://github.com/vision-last-exam/vision-last-exam/pull/683) triangulates a moving target using two stations with known locations. Here there is one fixed observer and no calibrated camera attitude. The Moon’s changing position and Earth’s rotation constrain which of the stars is the single measured reference. [PR #422](https://github.com/vision-last-exam/vision-last-exam/pull/422) instead examines the lunar surface for a new crater.

[Artur Braun’s eclipse sequence](https://doi.org/10.5281/zenodo.18422678), CC BY 4.0. The reference position comes from the site latitude, longitude and approximate elevation recorded by the photographer. A third photograph supplies the direction of one star. Neither the image fit nor the stellar catalogue defines the answer.

Fit the lunar limb in each photograph and match the surrounding stars to put both images in a common frame. For each candidate reference star, rotate the two lunar bearings together about its measured direction and intersect each sight line with Earth at the appropriate exposure. On a 0.01° grid the best pair of intersections lies 105 km apart, compared with at least 3,009 km for the next star. Joint refinement gives 29.4 km position error and all 50 one-pixel perturbations of the lunar centres stay within the 250 km allowance.

## Measurement and source audit

Run `python3 authoring/recompute.py DIR hygdata_v41.csv` at the task root with NumPy, SciPy, Pillow, OpenCV and pyerfa. DIR must contain DSC_6635.JPG, DSC_6665.JPG and DSC_6667.JPG from Mondfinsternis Wangen.zip. Use [HYG v4.1](https://github.com/astronexus/HYG-Database/tree/main/hyg/CURRENT) with SHA-256 `d9f69fd86bbf90a4e4d52b4c5c53eacfa6dfc0bfdef85bfd94f095e0bebe4ebd` to calibrate the third exposure. No catalogue rows are distributed. Pixel comparisons check the two actual crops. The median residual of the 58 calibration spots in DSC_6665.JPG is 0.53 pixel.

Use the camera clock in Swiss summer time and add half the exposure time. The photographs correspond to 20:09:31.5 and 21:12:07.5 UTC on 27 July 2018. ERFA moon98 supplies the geocentric lunar positions and c2t06a gives Earth rotations. The calculation uses TT minus UTC of 69.184 seconds, zero polar motion and UTC in place of UT1. Clock accuracy, viewing geometry, atmospheric refraction and partial illumination limit the observations. The calibration search ranges reflect earlier inspection of this event.

The reference star was drawn uniformly from 15 calibration spots detected in both images within two pixels of their predicted locations, at least 70 pixels from the borders and more than 300 pixels from the lunar centre. The draw preceded the station fit. The file selection.json records the eligible indices and the draw. An earlier version supplied a chart of 58 spots. Both prior runs solved that version and are excluded from the evaluation below.

Convert latitude 47.409283° north, longitude 8.643662° east and approximate height 430 m with WGS84. Treating the quoted height as ellipsoidal is immaterial at the scoring precision. A uniform surface guess on a sphere of radius 6,371 km lands within a 250 km chord with probability (250 / 12,742)², below 0.04 percent. Even on the visible hemisphere that probability is below 0.08 percent. Neither is an empirical prior over photographers.

## What does the second observation resolve?

Run `python3 authoring/alternatives.py`. The default fit gives 20 common stellar detections. For each one, sample 36,000 possible rolls. The seventh match gives a closest separation of 105.2 km between the two inferred sites. The next best gives 3,009.7 km. Two matches never give two above-horizon intersections on this grid. Even for the winning star, independent fits to a single frame admit 1,524 and 2,996 roll samples respectively, with median station errors of 593 and 1,400 km. The separation between the two inferred sites is a consistency check, distinct from the final position error.

Run `python3 authoring/angle_only.py` to retain the same stellar associations but discard the common azimuth. Fitting only two Moon-to-star separations finds at least six above-horizon solutions with negligible separation residuals. Five miss by over 3,800 km. The nearest misses by 286.5 km. Restoring the relative orientation and refining both bearings together reduces the error to 29.4 km.

## Sensitivity

Save the recomputation output to a text file and supply its path to `python3 authoring/controls.py`. The 250 km allowance was carried over from the chart version, whose one-pixel perturbations had 95th percentile error of 226 km. In the new version the default fit stays within tolerance for 50 of 50 one-pixel perturbations of each lunar centre and 41 of 50 two-pixel perturbations. All six feature limits at red-channel thresholds 40, 60 and 80 pass. A threshold of 100 truncates the lunar disk and all six fail. Six of seven focal lengths pass, as do five of six radial settings. One setting in each sweep gives no valid fit. Substituting each of the 15 eligible reference stars gives 14 passes and one error over 3,000 km. These are sensitivity checks on the same photographs, with the authors aware of the recorded site during development.

## A simpler route

Run `python3 authoring/simple_fit.py` to replace the calibrated relative fit with a similarity between photographs. Keep the two lunar measurements, a nominal focal length and the joint Earth geometry. With a 12-pixel star association limit, the six feature caps give errors between 158.5 and 209 km. At 1.5, 3 or 6 pixels, the 18 remaining settings return no valid solution. The match limit affects which candidate identities reach the geometric solver. This comparison establishes that explicit distortion fitting is optional here.

## Offline inspection

From the task root, run `python3 authoring/inspect_stars.py > review.svg` and open the SVG in a browser. The circles indicate the two top candidate matches in each exposure. The site gap is the distance between the two inferred positions on Earth.

## Frontier model self-evaluation

4 of 4 independent attempts passed. Each Codex session received only the instructions and assets in its own network-denied workspace. Python code execution was enabled and web search was disabled by instruction (`web_search = 0`). The models belong to the same family.

- GPT-6 Astra, run 1, reward 1. Euclidean error 83.50 km. Jointly fitted 39 matched stars, two lunar centres, apparent lunar radii, atmospheric refraction, radial distortion and an ellipsoidal surface constraint. Alternative mappings shifted the solution by roughly 50 km, while omitting refraction could shift it by about 100 km.
- GPT-6.2 Astra, run 1, reward 1. Euclidean error 75.33 km. Matched 25 stars and tested candidate identities, then jointly fitted camera poses, focal lengths, distortion, refraction and a WGS84 site using lunar limb gradients. Varying the radii by a pixel and refraction strength by 30 percent shifted the solution by 93 to 140 km.
- GPT-6 Astra, run 2, reward 1. Euclidean error 67.48 km. Matched 37 stars. Under a fixed initial focal length without refraction, the leading candidate had 2.1 pixels residual versus 87 for the next. Jointly fitted lunar centres and radii, radial distortion and refraction. Scaling refraction from 0.7 to 1.3 shifted the site by less than 120 km.
- GPT-6.2 Astra, run 2, reward 1. Euclidean error 77.74 km. Registered the stars, identified the same point in both photographs and jointly fitted the lunar limbs, stellar directions, optical distortion and refraction. Reported 0.42 pixel RMS residual and changes of 24 to 79 km under different optical assumptions.

All four runs succeeded with explicit star matching and physical fitting. Their positions are within 36.6 km of one another, yet all miss the recorded site by 67 to 84 km. This clustering suggests a shared systematic error. Simpler relative registration with a two-dimensional similarity also passes at the widest association limit in all six feature settings. It still requires testing stellar identities against the two rotating Earth frames. The high observed success rate is a saturation risk.

### Why a solver can lose the reference star

All four successful runs matched stars across exposures and kept the two lunar bearings in a shared frame. These runs give little evidence about agents that reject apparent outliers before refining the camera model. Here the most tempting outlier is the one star the survey identifies.

With 70 detections allowed per image, the initial similarity fit places the reference pair 8.23 pixels apart, the largest residual among the 20 matches within 12 pixels. The next largest is 7.04 pixels. An 8-pixel cutoff therefore removes exactly one candidate. The remaining 19 give no solution in the same geometric search. Restoring that pair alone gives a 209 km error, inside the 250 km tolerance. After camera refinement the same pair has a 0.68-pixel residual. A solver that prunes early would have to revisit its rejected matches to recover that identity.

To reproduce this comparison, run the following from the task root. The seventh match is the one selected by the two-view Earth intersection test in `alternatives.py`. The recorded site enters only when measuring position error.

```sh
PYTHONPATH=authoring python3 - <<'PY'
from alternatives import X, A, d, idx, first, np
from simple_fit import fit

_, _, raw, pair = first(X, A)
i = np.flatnonzero(d < 3)[6]  # match 7 in alternatives.py
assert pair[i] == idx[i]
print(np.sort(raw[raw < 12])[-2:], raw[i], d[i])
for gate in (8, 12):
    print(gate, fit(70, gate))
PY
```

A second choice matters even with the correct star. Reducing each image to one Moon–star separation removes the relative bearing. For match 7, `angle_only.py` fits both separations to within a millionth of a pixel yet misses the site by 286.51 km. The same match with both bearings retained gives 29.4 km. A residual check on the two separations alone would give no warning.

These are controlled comparisons on the submitted photographs. The 8-pixel cutoff was chosen after inspecting the residuals to isolate one match. The blind result remains 4/4. How often other model families make either choice is unknown.
