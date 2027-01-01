# The Midnight Club · reviewer notes

The only visual input is one procedural 7296 × 6850 JPEG. The VLE still-image category is `multi_image`, with one file. No camera footage, game screenshots or human subjects were used. The station and its history are fictional. All pixels are rendered from seeded geometry, simple materials and locally installed fonts. No learned visual model supplied labels. The original artwork is licensed under CC BY 4.0. See `NOTICE` for attribution.

## What the observer has to infer

1. **Identity.** Each nameplate contains two competing signals. The displacement of the stripes carries a distractor. Local dark-line coverage reveals the founder's name. Averaging over several periods attenuates displacement. The nine 704 × 188 plate centres in pixels are at each combination of x = 1278, 3648, 6018 and y = 2302, 4152, 6002, using a top-left origin. Each founder appears once on each shelf.
2. **Addresses.** Each interrupted stick passes below the uninterrupted stick. A strict order of fixed heights requires an acyclic directed graph. Testing every single edge reversal gives one possible repair per table. Only this edge and its orientation must be unique. Several height assignments could implement the corrected order.
3. **Depth.** The three projected 4 × 4 × 4 racks admit two competing interpretations as line drawings. The bars and balls break this ambiguity. Follow the horizontal bar that crosses the yellow ball near (1223, 3271), (3607, 3265) or (6066, 3258) to its grid. The layer drawn over the ball is closer. Test the 76 winning lines independently per colour. Each position has exactly one winning empty cell per colour.
4. **Reserve.** Each unused rack removes 12 of the 28 unordered domino types. The remaining 16 must be used once. Enumerating all paths consistent with visible halves gives 32, 14 and 28 candidate paths in alphabetical founder order. The two addressed joins select one path apiece. Removing either constraint permits multiple distinct strips. Reversing the rack still selects a unique, different path, so finding a consistent path cannot by itself diagnose a depth error.
5. **Combination.** Remove both addressed and all visible joins. The three eight-digit strips have different weights according to founder order. Sum per wheel modulo seven. All operations on the recovered states are discrete, with one result and no rounding or tolerance.

## Reproduction and tests

The frozen JPEG is authoritative. From the task directory run the following in a scratch copy. Generation overwrites the generated files. For the original render use Python 3.11, Pillow 10.4.0, NumPy 1.26.4 and macOS Arial Bold.ttf and Georgia.ttf. The render and audit commands also accept a font-directory argument. No font files are distributed.

```bash
(cd authoring && python3 -B search.py)
python3 -B authoring/render.py
python3 -B authoring/certificate.py
python3 -B authoring/audit.py
python3 -B authoring/dependencies.py
```

The seeded search retains layouts by game constraints, without fitting to model outputs. The oracle uses the exact construction records in `solution/states.json`. Its certificate is independently checked against the JPEG by comparing the projected junctions, the dark fraction of the plate markings, the rod intersections, the occlusion orders and the domino halves. The image audit is a consistency check with known geometry and candidate labels. It does not measure observer performance. The authored visual effects deliberately conflict with a globally consistent physical interpretation in the first row only.

The dependency analysis tests all eight depth reversals and all six name orders. Their product gives 48 distinct codes. With addresses free, it enumerates ordered pairs of hidden joins numbered 1 through 10. With depths free, it enumerates pairs from 1 through 4. In each exercise the other inputs stay fixed, and the analysis retains only assignments selecting one domino chain for each founder. The respective sets contain 144 and 72 different codes, versus 1 with all cues. These are counts of consistent downstream alternatives, not estimates of observer success. They make no assumption that every hypothetical clue pair has been drawn on a new wall.

## Assessment

The primary score is exact equality on all eight wheels. A uniform random guess succeeds with probability 1/7^8. The digit count diagnoses error propagation. It is not a second reward. Keep `authoring/`, `tests/`, `solution/`, any viewer and model logs outside the participant workspace. Only the instruction and the JPEG are participant inputs. A Docker build uses only the environment directory.
