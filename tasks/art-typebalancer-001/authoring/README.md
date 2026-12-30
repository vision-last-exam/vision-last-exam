# The inspection and the two-plane correction

This is a reconstruction in the printing arts. The primary capacity demand
is keeping a large collection coherent across two different ways of making
marks, with one coupled mechanical decision. The 576 letters have no
textual order. The observer is asked to return two parts of one repair.
No scoring of OCR, readings, per-item positions or intermediate quantities.
No claim is made about human performance.

## Independent record

See selection-plan.md and revision.md for chronology, including changes
before the blind freeze. build.py builds ledger.json and the verifier
target before any camera work. In shop coordinates the left datum is the
origin. Each insert carries a pre-existing randomly loaded symmetric
collar stack. Its physical record has an axial coordinate x and an
azimuthal index p. The lab frame has an independent starting offset. The
opposite flange is indexed from its own key. The hidden record is never
used by the solution. The key, filming orientation and two surface layouts
are absent from the mechanical answer.

Write u for the outward 2-vector of each load in g mm and b = 480 mm.
The record sums F = sum(u), M = sum((x-b/2) u). Trial trim vectors
v and w replace these by F+v+w and M+180(w-v). From force and moment
equilibrium the bearing loads after division by angular speed squared
are F/2 minus M/b and F/2 plus M/b, with F,M now including the trim.
Their squared-sum objective is |F|^2/2 + 2 |M/b|^2. This is why a
single static balance or two independent end corrections are insufficient.
The reference reconstruction instead works in the frame-zero gauge and
sums the individual complex loads, distributed at the bearings before
combining. Compare the general technique in the NPTEL link in NOTICE.

Physics approximations are a balanced rigid body under constant rotation,
ideal radial bearings, symmetric equal-mass engraving beds and an exact
stock of calibration cartridges specified by net added mass and centroid.
The hidden collars are pinned centrally along the axle, preserving the
nominal stack center regardless of length. For scale, an annulus of
brass at about 8.5 g/cm³ with 10 mm OD, 5 mm ID and thickness 2 mm
is about 1 g. On the bench the gray end stops show that these are counted
as collars, not individual printed bars. There is room inside the rotor
for the stated 100 mm loading radius beneath the 114.30 mm faces.
The 120 mm apothem trim flanges display flush socket covers. A cartridge
is an ideal net point load. Neither its casing nor the bearing internals
are modeled. The constrained camera run has no physical imbalance feedback.

render.py computes the near intersection of an orthographic ray and the
rotating regular 36-sided prisms. For a face inclined by t to the camera
and ordinate y, depth is (apothem - y sin t)/cos t. Among outward-facing
half-spaces the nearest boundary is the minimum upper bound. The finite
side limits remove rays outside the silhouette. The painted inlays and
inset covers use local face coordinates, edge shading, bevels and a
moving angular lighting response. Coaxial stepped journals are surfaces
of revolution. Illumination, shadows and materials are approximate.
The 1920 by 1080 film uses a common 4 pixels per mm telecentric scale
and 144 distinct poses. The ring tray pictures use a separate scale.

## Independent inspection procedure

Read only instruction.md and the six files in environment/assets.
Begin with the public specimen and the shape exceptions in reading-notes.
No rendering fonts need be present to compare shapes or read the notes.
All 1,152 regular specimens have distinct rasters. The two source hands
each had 576 distinct rasters and no missing glyph match. The text maps
each old character to one simplified partner. The sorted inventory gives
no information on placements. The ink readings require Chinese literacy
or careful comparison of stroke groups. There is no assertion that a
generic descriptor can identify an arbitrary rare cursive glyph.

1. Rows pass the horizontal diameter in ascending order, one every four
   frames. Check frames 0, 4, ..., 140. At y = 540 the column centers
   are x = 360 + 80 c with zero-based c. Read the red rings in the same
   way at x = 240 and 1680. One full revolution brings all 36 rows into
   view. Each datum fixes a separate local numbering origin. Rotation
   of the entire assembly changes neither trim index. Reversal is ruled
   out by the positive direction in the question and the upward motion.
2. bench images use 16 columns and 18 rows of 256 by 160 px cells each.
   The paper center is (72,80) and the pin center is around (193,80).
   Inspect a label in each cell and the corresponding traditional glyph
   independently. Each must occur once. Check the specimen's individual
   components and use the variant notes before resolving a repeated or
   missing reading. This is the expert visual step.
3. For automatic mechanical replay, use the solution's annotated
   alphabet. The atlas rows follow repertoire.txt in blocks of 24 pairs.
   Each 28 by 28 pair shows measured drum ink then measured brush ink.
   It contains **no locations, collar counts, angular markings or trim
   data**. The pixels are resampled from the trial. This is a transparent
   reusable encoding of the visual judgments for this instance. Zero
   self-distance is therefore expected and is not evidence of recognition
   ability. The solver remeasures both permuted layouts, the two datum
   passages and each collar count from the actual assets.
4. Within each local x range [153,233) and y range [52,108), count
   pixels with red minus blue above 45. The calibration width gives
   around 710 such pixels per collar. Round the estimate to a whole
   ring. The largest departure was 0.095 ring or less, below 0.194
   in the perturbations. One can instead count the gold cylinders.
5. Apply the two bearing fractions from the question and exhaust
   the 1,801 options per flange. See scored.log for the first two
   costs after removing the common radius and speed factors. The gap
   exceeds 0.544 in these units. Even a 1e-9 component error *per*
   collar and trim unit would change a reaction component by at
   most 3,656e-9 and either squared-sum score by less than 0.11.
   The two independent implementations agree to better than 1e-10
   after normalization. There is no continuous measurement tolerance.
   Uniform guessing gives 1 in 3,243,601.

## Reading evidence and limitations

The AI author's first pass at old forms, first_old.txt, differed in 165
of 576 places from the final reading. After checking membership and
duplicates and enlarging crops, pass2.txt still had 45 discrepancies
in the old set and 253 in the initial brush reading. No human data or
frontier trial result is represented by those figures. The author had
already inspected the source inventory. The readings were made from
the contact sheets before viewing the assembly ledger.

The separate audit_gallery.py then compared individual marks with the
unordered source font rasters by normalized image distance. This required
author resources outside the blind workspace. It supplied the correction
step for reviewed.txt. It saw no masses, matching locations from the
ledger or target. Maximum nominal same-source RMS distances were 11.85
and 3.26 gray levels, minimum other-source distances 55.33 and 66.60.
The final corrected glyph reading is consequently **source-audited**.
It is not a blind success. The author inspected the assembled four-ink
pages, added the third-hand public plate and wrote the public reading
notes to surface the nonstandard and closely confusable forms. There
was no redraw, load change or exclusion. This evidence supports skilled
visual recovery. It cannot certify the literacy of an unknown observer.
A human reviewer should verify the public clues before acceptance.

Run effects.py for a complete inspection atlas using the measured marks,
the public specimen and the annotated letter identities alone. Each entry
shows actual drum ink, standard traditional, standard simplified, and
actual brush ink, in that order. index.csv gives the source coordinates.
Frames are zero-based and columns, tray numbers and tray rows one-based.
See also pairs.log, which enumerates the 30 nearest pairs in each hand,
and effects.log. The latter testing scripts measure counterfactuals, not
exhaustive alternative language interpretations.

* Entries 261 and 262, frames 60 and 108 at columns 16 and 3, show
  繽 and 續. Look over the shell on the right for the slanting roof
  strokes of the first versus the broad divided box of the second.
  Compare bench2 row 6 col 9 and bench1 row 14 col 12. The former
  has the roof and long swinging lower stroke of 缤, the latter
  the stacked cross and spread lower part of 续. Exchanging the two
  changes both optimal masses.
* Entries 429 and 434, frame 96 col 5 and frame 12 col 2, are the
  鍼-like 針 with a small inner enclosure and the plainer 鉞. Those
  conventions are stated in the public notes. The extra enclosure
  distinguishes them even without knowledge of old spelling.
* Entries 96 and 127 use 拦 versus 栏. Inspect bench2 row 5 col 9
  and bench1 row 8 col 5. The open leftward flick and loop above
  兰 mark the first. The small loop at the left base and distinct
  upper marks over 兰 mark the second. Swapping changes the optimum.
* The closest same-hand pair of cuts, 責 and 貴, has equal loads.
  Likewise for the nearest brush pair, 绎 and 译. Even all four
  combinations of those two swaps leave every load unchanged. Other
  neighbours can matter. In particular 烏 and 鳥 are distinguished by
  the latter's internal upper bar. Check at full resolution.

## Diagnostics and reproducibility

Calibration used 288 disjoint pairs in 8 centered columns. Its matched
labels came from the control ledger only to transfer measurement settings.
All 288 counts, arm joins and datum readings were recovered with that
control alphabet. One frame later and with thresholds displaced by ten
gray levels in either direction the score was unchanged on control and
trial. In the trial the largest recapture distance for the shifted cuts
was under 7.64 with nearest wrong above 53.83. The corresponding paper
bounds were 3.07 and 66.79. These are robustness checks on already
annotated ink, separate from semantic recognition.

Direct intensity and gradient assignment across the two hands yield
21/576 and 40/576 correct joins. A global assignment through the regular
specimen using multiscale gradients and pixels recovered 391/576 cuts,
255/576 brush labels and 176/576 joins. All three guesses fail the
mechanical decision. These are selected simple baselines, not a bound
against better methods. Zero image information gives no load placement,
even given the entire textual repertoire. Empty sleeves, plain row order,
wrong registration and assuming both flange zeros agree all fail. See
calibration.log, scored.log and keytest.log. Ignoring the axial coordinates,
reversing the positive direction and exchanging the trays' mass fields
also fail. Filenames, container timing and the unpositioned roster supply
neither the shuffled mapping nor weights. The ring stacks are only in
the bench pictures, never encoded into the moving surface.

Use a separate temporary working directory for re-generation. On the host
used here the versions were Python 3.11, Pillow 13, OpenCV 5.1, NumPy 2.4.6,
SciPy 1.17.1 and FFmpeg 8.0.1 with libx264. Byte-level encoding can depend
on the build. Repeated generation on the same machine was byte-identical
for ledger, GT, film, both trays and both repertoire representations. In
the following commands A is the absolute path of this authoring directory.

    export PYTHONPATH="$A/../solution"
    export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1
    p="$A/../environment/assets"
    python "$A/make_atlas.py" "$p" sheets 16
    # Read both sets of sheets independently. Use two paragraphs of
    # 36 lines each, with 16 characters on each line, like reviewed.txt.
    python "$A/make_atlas.py" "$p" recut 16 "$A/reviewed.txt"
    python "$A/effects.py" "$p" recut/letters.png gallery

Only the following authoring commands need the original fonts and Unihan.
The Unicode license URL and notices can change upstream. Verify the hashes
or use archived copies with the stated hashes. No upstream code is needed.

    mkdir sources
    (cd sources && sh "$A/fetch.sh" && shasum -a 256 -c "$A/sources.sha256")
    python "$A/build.py" pilot pilot
    python "$A/render.py" pilot 21 144
    python "$A/specimen.py" pilot
    python "$A/checks.py" pilot
    python "$A/keytest.py" pilot
    python "$A/build.py" scored scored
    python "$A/render.py" scored 20 144
    python "$A/specimen.py" scored
    python "$A/audit_gallery.py" scored "$A/pass2.txt"
    cmp scored/source_check.txt "$A/reviewed.txt"
    python "$A/make_atlas.py" scored scored 16 "$A/reviewed.txt"
    python "$A/checks.py" scored
    python "$A/keytest.py" scored
    python "$A/paircheck.py" scored
    python "$A/effects.py" scored scored/letters.png gallery

Copy the renderings and two repertoire files plus the hand-written
reading-notes.txt into the workspace for replication. Keep all audit
files, tests, ledger and annotated atlas out of the blind input.
