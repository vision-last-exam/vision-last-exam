# A recast miniature theatre

## Ground truth channel

The company is the full Cartesian product of the two repertoires listed in `instruction.md`. The independent recording pass in `logbook.py` first shuffles each cast separately. It draws 1–5 equal captive plates per new sculpture. Each old sculpture has eight fair binary detents and returns to its first. The log records each old animal, object, height history, signed displacement history and signed contribution and each new animal, object and number engaged. It sums the contributions at each stroke before imaging. `seed`, `ledger.json` and `gt.json` were fixed before imaging. The log's zero-based naming order appears in `check.py`. No hidden annotations are carried in the film.

One actuator drives 1,024 ideal, bilateral cam followers. One height unit is 32 mm. Within a moving interval of normalized duration u from zero to one the displacement fraction is (1 − cos(πu))/2. Static frames round projected lift to the nearest pixel. An enclosed cam groove supplies advance and return. The mass at each follower is its two-unit adjusted tare plus the picked-up washers. A common shaft can recover the gravitational work of descending carriages. Thus the signed net height-weight change is the work in units of one washer weight times 32 mm. The maximum absolute change is the requested drive rating. This is a work calculation, not a measurement of instantaneous motor power. A separate pick-up check shows a collar taking the top part of a stack, exactly the load retained during performance. The appearance of the discs models rounded rims around smaller hubs. Travel is guided.

The scene is an original kinematic and optical simulation. `workshop.py` separately sculpts the profile reliefs and solid masks, their emblems, rods, weights, clothing, alcoves and spindle. Each has its own workmanship, scale, lean, metallic finish or lacquer and pose. The head and emblem turn in three dimensions on the lift. `light.cpp` solves the ray intersection quadratic in each ellipsoid's local coordinates and uses the nearest visible surface with directional diffuse light, gloss, short-range depth shadows and wood grain. The camera uses parallel projection at 1 pixel/mm after filtering. Shallow reliefs and solid ornaments are modeled differently. The forward pass reuses seven physically sampled poses in each bank. Rounded contact surfaces, approximate highlights, balanced decorative subassemblies and thin attachments are artistic simplifications. It does not model detailed gear teeth, cam routing or bearing dynamics. No real antiquities, historical recording or mechanical prototype are claimed.

## Reproduction

Use a new scratch directory on a CPU, Python 3.11 with NumPy and OpenCV, a C++17 compiler and FFmpeg with libx264. For shell variables A and S pointing at this authoring directory and the sibling solution directory, run

```sh
export OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 OMP_NUM_THREADS=1
c++ -O3 -std=c++17 -shared -fPIC "$A/light.cpp" -o light.so
python3 "$A/logbook.py" "$(cat "$A/seed")" repro
cmp repro/ledger.json "$A/ledger.json"
python3 "$A/rehearsal.py" repro "$(python3 -c "print(int(open('$A/seed').read())^230419)")" 25
```

The renderer keeps one uncompressed bank temporarily on disk. Different libx264 builds can change encoded bytes. Use the delivered movie for auditing pixel correspondences. To reproduce disjoint development and transfer controls, use log seeds 2022 and 2023 with rendering seeds 34711 and 27994 respectively. Run `python3 "$A/controls.py" repro` in each reproduction. This diagnostic uses the separate source record to score observations and alternatives. It is never loaded by the solution.

## Evidence and alternatives

For the actual film put a copy in a writable directory W. Set VLE_WORKSPACE_DIR to its absolute path. Run from a separate directory

```sh
python3 "$S/restore.py" atlas
python3 "$A/check.py" atlas
python3 "$A/stability.py" "$W/rehearsal.mp4" atlas
```

Only the second script looks at the source ledger. It verifies all 9,216 shelf readings including repeated endpoints, 1,024 pickups and 4,096 visual motif calls, with zero observed discrepancies. A second assessment uses the final static costs from the solution. Assigning role j's pair to role i adds an edge cost equal to that replacement cost less i's original cost. Every different bijection changes one or more disjoint cycles. Floyd–Warshall on these edge costs yields the minimum cost of any single such cycle by completing one edge with the cheapest return path. Positive minimum margins on both casts rule out another as-good assignment for these costs. This statement is conditional on the visual model. The atlas is required to independently check the semantic associations. The gravitational rating is uniquely determined by those associations, the measured shelf states and the gap between the moving and resting parts of each stack.

In the acting cast the nearest rival swaps the two violin players, tiles 49 and 403. The measured margin was 0.113 in summed negative log score. Look at the extended whiskers against the dark recess at frame 0, row 7 column 2. Contrast the light cheek with no projecting whiskers at frame 294, row 3 column 4. The rebuilt roles occupy row 4 column 7 at frame 940 and row 8 column 3 at frame 812. Only the former leaves one plate behind. The rivals change the resulting peak by a unit. Rows and columns start at one. In the replacement cast the nearest rival swaps a hippo and frog holding fish skeletons, tiles 833 and 1017. The cost gap was 1.490.

The minimum absolute difference in mean shelf brightness was 81.92 and the closest washer patch lay 55.21 grey levels from the 110 threshold. The registration algorithm is less robust. One-level pixel jitter and a vertical one-pixel offset to both sheets caused no identity changes. A horizontal one-pixel offset caused six profile errors in the automatic labels and a five-unit peak error. Check the paired whiskered cats and smooth-cheeked foxes with violins, cacti and flowers by direct inspection, especially when adopting a different alignment. The solution's visual anchors were named from the unshifted film before examining the ledger. No post hoc corrections were made.

A direct cross-cast thumbnail match found 22 correct links and missed the rating. Assigning the mean weight or copying positions also missed. The position guess did hit the rating by accident on the first development rehearsal and missed on the disjoint transfer. Across both calibration rehearsals, the main assignment algorithm recovered all links given correct visual names for the initial samples. No independent human assessment is implied. A single exact aggregate can be insensitive to incorrect links. The event of a successful fixed prior guess implies matching the absolute work on one specific guessed stroke. Convolving the independent per-role signed load distributions for that stroke and doubling the largest bin gives a 0.679% upper bound under the sampling model. This bound is for guesses without observation.

Background on mechanical work only — OpenStax, University Physics Volume 1, section 7.1, https://openstax.org/books/university-physics-volume-1/pages/7-1-work . No art, footage or quantitative inputs were borrowed.
