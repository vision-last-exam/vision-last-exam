# The stalled lantern

## Ground truth and rebuild

This is a designed optical simulation. The clock and plate stacks are recorded independently of the inverse solution. The physical log in build.json specifies directed vertex strokes, per-window stacks in light order, delay leads and the three failure flags. A 0 or 1 in a stack denotes the fast axis along 0 or 45 degrees. The ground truth writer simply copies the stalled field to its own object. No rendered result or inferred value determines that field.

To regenerate, point A at the absolute authoring directory, work in an empty directory, then run the following with Python 3.11, NumPy, SciPy, OpenCV, FFmpeg with libx264 and a C++17 compiler. Only the standard Python image environment is used at solve time.

```bash
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1
c++ -std=c++17 -O3 -shared -fPIC "$A/carve.cpp" -o carve.so
for case_id in A B T
do
  python3 "$A/bench.py" seal "$case_id"
  python3 "$A/movie.py" "$case_id"
  python3 "$A/check.py" "$case_id"
done
cmp T/build.json "$A/build.json"
```

A and B are disjoint control builds. T is the only scored build. Never reroll on a failed comparison. The physical log is sufficient to rerender T directly by copying build.json into an empty T directory and running the movie command. Byte-identical compression may depend on platform. The original environment used NumPy 2.4.6, SciPy 1.17.1, OpenCV 5.1.0, Apple clang 21 and FFmpeg 8.0.1.

## Apparatus and assumptions

The master is an ideal indexed drive with two concentric ornaments seen by an orthographic camera. Carved relief, cut-outs, material and light are rendered procedurally by intersection with spheres. Their radiation has no optical role in the experiment. The decorative inner ornament exaggerates counter-motion and opens sight lines through the outer lattice. At the index stops both decorations have exact icosahedral symmetry. The renderer caches poses using that symmetry. The concealed optical head has twelve individually driven thin concentric shells and a separate fixed detector sphere. Servo commands are exact and delayed. There is no assumption that an actual carved historical ball has those optics. Supports, motors, manufacturing errors, leakage and finite settling times are outside this ideal kinematic experiment.

A narrow monochromatic beam reaches every indexed window at normal incidence. Take a plate's transverse eigenmodes to differ by a quarter wavelength. Jones propagation in bench.py performs complex field products. The coded sensor gain profile represents expansion and vignetting over a 0.168 rad cap. Detectors have distinct orientations and dark levels. The fixed-bias radial analyzer mosaic acts like a spatially varying Malus analyzer. The ideal switch to parallel analysis on the last exposure is part of the design. We assume the relay preserves each local input polarization and its calibration while making that switch. The RGB image is a linear-response instrument rendering followed by quantization and video compression. It does not model a camera's automatic exposure or tone curve. Control verification and the scored inverse use actual decoded pixels.

## Why the measurements close

* For a port ray r and an accumulated drive rotation P, the local socket is the one with direction Pᵀr. The socket frame returns to the canonical lab frame at stops because each ray corresponds to exactly one proper icosahedral rotation. Offsets 1–5 constrain the input motion. In particular the half-stroke alone cannot distinguish opposite poles.
* In offset 7, average each calibration state per pixel. Their opposite-state midpoint is the intercept. Subtracting it from the +Q and +U reference images gives two response vectors. Fit the later detector interiors against both. The final uniform analyzer needs only the pointwise Euclidean norm of that vector pair. Full column rank is tested numerically and the fits are independently checked against the Jones build.
* A 0° plate maps (Q,U,V) to (Q,−V,U). A 45° plate maps it to (V,U,−Q). Both are proper signed coordinate permutations, and their products give all 24. The three absolute launch components in sound beats are distinct. The first two signed outputs identify the two source indices and their signs. The absent one follows from determinant +1. Nearest levels are 2/√35 apart, so an error of 0.10 leaves them distinct. The final Q has magnitude 1/√3.
* There is a real physical ambiguity. Insert any constant signed rotation and its inverse on opposite sides of a layer interface across every beam. All complete products, even under counterfactual stalls, are unchanged. Use this freedom successively to set one reference port to identity in each of the first eleven layers. This leaves 709 free window actions. Any alternative has such a representative. Actual plate words and hidden states are not claimed unique.

### Exhausting the optics and crossed leads

A permutation of the three *unsigned* axes acts as i ↦ di+b modulo 3, for d equal to 1 or −1. For each sound observation the accumulated sign of d is a product independent of the order within a pair. Write these equations in bits. The design has one chosen socket per delay in each row. Normalize the reference signs in delay order. This works for either lead order because the parity changes realizable by gauge transformations are exactly the per-layer sign changes with product +1.

For a pair in light order A then B, its offset contribution is b(B) + d(B)b(A), multiplied by the product of d in the subsequent pairs. This subsequent product does not depend on their wiring. Include columns for *both* orders of every pair, plus a global offset. The latter is sufficient because we can apply translation changes at interfaces without altering any d, setting each reference translation except the last to zero. The last reference translation propagates directly to the output. The resulting larger ternary system has 1417 columns. Its affine solution space contains every physically feasible solution in this convention. In each pair ask whether that space intersects the subspace with the other order's columns all zero. Infeasibility even in this relaxation proves a wiring impossible. Each pair admits just one order. Re-solving for the joint order verifies existence and gives rank 709 for offsets.

Finally re-establish the gauge in physical order. Each port can negate outputs Q and U independently. The third negation bit is their sum plus the parity of the unsigned permutation modulo two. For every recorded Q and U, trace that component backwards through the already known permutations and add the corresponding sign bits. The binary system on 1418 independent bits has full rank. Thus every permitted stack fitting the camera data predicts the same composite action for any given three clutches. The remaining 220 physical hypotheses are compared exhaustively. The blind code in solution/ reads only the video.

The independent check in check.py verifies each pulse, the crossed leads, the decoded projections and all 220 predicted final sign patterns against complex Jones propagation using the original physical log. All evidence is conditional on this ideal optics and drive model. The observables alone cannot establish the actual identities of equivalent physical stacks.

## Checks run

|Build|SHA-256 of physical log|Closest alternative disagreements|Worst error against Jones with standard aperture|
|---|---|---:|---:|
|A|3352c2a2df89a3e6f7506975fa2f049d7980e2e19f06e0f575634ed235a5f9cc|20|0.03966|
|B|e6eb43615ba03551571d995bd56ac4459c6b05437c8954ea5e16428e0f321f22|19|0.02914|
|T|5f49bc445d1e7c71cf0476c38884688ae6f0f15f3059e0dc4cbf22237c009c7b|19|0.03216|

The scored movie SHA-256 is 9c53acb0c2a28dc209d38a339c1b3b7d3e143428c7e2c686befd3716b4e726ba. The sensor settings were selected before T, then held fixed. The two control builds exposed a storage issue in an initial high bitrate encoder setting and a duplicated analyzer indexing error seen on the first control. Both were addressed before T without replacing the underlying observations.

All 40 master strokes in each build gave 100% agreement with the resolved core test, and alternate directions gave at most 32.70%. Halfway-only frames tied the two candidate directions along an axis. On T the minimum normalized small singular value of the radiometric basis was 52.36 green units. Repeated extractions on all three builds at 0.105 and 0.145 rad yield the same decisions and residuals below 0.044. At (203,926) in the left bottom head view, the direct calibration frames 7, 15, 23 and the final frame 319 permit checking a representative contradiction. The measured final Q is +0.56772. The closest alternative predicts −0.57735. The expanded offset rank on T was 1408. The counterpart ranks on A and B were 1411 and 1410.

Run `python3 "$A/ablate.py" A B T` after the rebuild. Without the final analyzer all 220 triples have the same optical power in each build. With only absolute earlier Q and U, all 220 triples can be made consistent even with the final analyzer present. This is verified by changing the diagonally oriented half-wave element in selected outer ports. It negates Q without changing earlier magnitudes. A nearest sign-map heuristic with nominal uncrossed assignment chose one correct clutch on each control and none on T. A fixed lexicographic first triple gets zero correct clutches on T. A uniform guess has probability 1/220 of full reward. No model or human difficulty claims follow from these controls.

### Sampling advisory

The VLE validator aliases this regularly indexed apparatus by resampling at 0.25 Hz and 16 by 16 pixels. FFmpeg selects frames 31, 95, 159, 223 and 287, each on offset 7. The symmetric ornament is stationary in all five. The thumbnail mean differences peak at 0.27. Inspect offsets 1 through 5, such as frames 113–117, to see the motion. Across the 240 moving adjacent-frame transitions the median full-resolution absolute RGB difference is 14.11 levels per channel, or 44.31 in the 812 by 812 master crop. Timing and sampling are preserved.
