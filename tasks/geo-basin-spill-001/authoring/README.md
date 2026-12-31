# Nonlocal shadow inversion on a prairie grid

The USGS elevations are real. The films, buffer offsets, orientation-only field note and earthwork question are controlled benchmark constructions. They are not observational photographs or an actual flood forecast.

## Rebuild and truth

Use the fixed 20241024 source tile linked in NOTICE, Python 3.12 with NumPy, Rasterio, Pillow, SciPy and a C++17 compiler available as c++. Run from the task root.

```sh
python authoring/build.py /data/USGS_13_n48w100_20241024.tif /tmp/survey-rebuild
python authoring/controls.py
python authoring/rounding.py
```

The MD5-checked raster has 10,812 by 10,812 samples. Take the middle 1,920 rows and 2,880 columns and read rows at local offset 4, step 10, and columns at offset 7, step 15. Ground spacing is approximately 100 m near latitude 47.5°. The square equal-area convention is part of the problem. Round to decimetres before computing either shadows or drainage. The peak horizon below 192 and its corner ranking are checked directly on the full fixed grid. No intervention sites are deleted or selected by model error. A simpler pilot provided known line beginnings and two elevation differences. Both pilot models passed. The final test hides the circular starts and keeps only the four-corner rank.

The independent gold engine ground.cpp performs a priority flood from the boundary to record the least spill level and one escape tree per site. Raising an interior vertex cannot improve an escape path. Any site outside its descendant subtree has an unaffected optimal route. Re-flood that subtree from all bordering outside levels. The change in spill levels over the subtree minus 15 gives the net gain. This evaluates all 36,100 interventions. Seven sites, including the three leaders, were independently checked by whole-grid priority floods. The top two gains differ by 10 decimetre-cells.

## Why there is one answer

- Let h be height and s the largest nonnegative rise per station. Summing the blocked fractions in a column gives round(256 s). At distance d ≤ 191 the inferred height difference errs by at most d/512, strictly below half a decimetre. Rounding the implied difference to the nearest integer gives a valid upper bound on every rise, with equality for an actual horizon donor.
- A nonmaximum point has a tight edge to a higher point. Following these edges terminates at a line maximum. Set every maximum to zero and propagate the lower bounds on each other elevation back through these edges. The inequalities bound the result in one direction and a chain of actual tight edges attains the bound. Reject a putative circular start unless regeneration agrees everywhere. The fast prefilter is necessary because any intermediate point between an observer and its horizon donor sees that donor at least as steeply. A smaller measured slope on that interval precludes the hypothesized donor.
- The 384 films have 1,798 possible oriented profiles after this test. For paired north and south boundaries, the unknown west-side rise must place every implied column contrast in the set of observed endpoint differences. The rank of the corners determines the signs. Filtering leaves 1,241 opposing-edge and rise hypotheses. Applying the same check on the two other sides leaves one four-edge frame. Consuming singly forced line IDs and enforcing exact heights at every crossing completes all 384 placements. The recovered 36,864 heights agree with the source up to a constant.
- The reference solver counts storage one integer level at a time. Below a raised site's new height the change is the number of other sites losing their connection to the exterior, or minus one if that site was already wet. A depth-first low-link computation calculates the disconnected subtrees for all candidate obstructions together. This algorithm uses neither the source raster nor the gold flood engine.

## Shortcut limits

Only five of the 384 films are admissible if column zero is assumed to be the start. A privileged control gives the correct family, orientation, unrolling and starting line. It guesses order by greedy similarity and is even allowed the original absolute profiles in that guessed order for final evaluation. None of 18 signal-based variants earns 1. If the similarity step is also given all true relative heights, three of six variants succeed, including two with some rows in the wrong places. Do not interpret layout error alone as task failure. The image inversion is essential to the claimed difficulty. A uniform single-site guess has probability 1/36,100 before checking gain.

## Quantization control

A late-rounding shortcut can lose the correct candidate before any global placement step. The additional control grants the correct line registrations and performs a real-valued fixed-point iteration with the measured slopes. Subtracting the first height and only then rounding corrupts 64 of 384 profiles in canonical direction and 31 of 384 in reverse. Rounding relative to the line maximum instead leaves three incorrect profiles in either direction. Rounding the pairwise bounds before relaxation recovers all 384 in both directions. These counts concern a separate diagnostic, not the individual outputs of any blind trial.
