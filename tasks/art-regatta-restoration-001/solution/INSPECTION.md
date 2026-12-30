# Reconstructing the cabinet from the film

The reference uses a recorded **manual visual reading** for iconography, then automatic motion measurement, registration, exhaustive assembly and minimization. The manual reading was made by the task-authoring agent from decoded contact sheets before reading the workshop answers. This is an auditable transcription for this film, not a trained recognizer. No human trial is implied.

From the task directory run

```sh
OPENCV_FFMPEG_THREADS=1 python solution/inspect_film.py environment/assets/theatre.mp4 inspection
```

The top of each contact sheet starts with visit zero. Inspect each row left to right. Each thumbnail is a square 258-pixel crop at the role's opening-frame location, reduced for display. Frame numbers are zero based. More than one cloth can cover a window. To read a partly hidden subject, follow its yard (horizontal crossbar) as the layers cross in the complete frame. The tall cloth is behind both smaller ones. The aft cloth is the higher and shorter of the two smaller ones, behind the fore cloth.

## Surveying the indexing run

The opening ship gives approximate patch centres for the prow, instrument, aft, main and fore cloths at (1110,598), (440,578), (471,354), (717,351) and (953,373). Neighbouring like supports visible at the sides during passage suggest roughly 1000 pixels per station. The main and side sails have slightly larger orbits than the prow. The participant needs no exact lens model. The short shifts near dead centre are nearly horizontal for each patch, even though the full path curves.

For crank angle a from the starting dead centre the slider's axial coordinate in radius units is cos(a) plus the axial projection of the rod, sqrt(2.4² − sin²(a)). Subtract from the starting coordinate and divide by the full stroke of two radii. On the other half of the turn the rod correction changes sign. Thus for elapsed fraction u, a = πu and travel fraction is

    (1 − cos(a) + r (2.4 − sqrt(2.4² − sin²(a)))) / 2

where r alternates between 1 and −1. For a proposed throw in signed pitches, multiply by this fraction and the local image pitch to predict the small horizontal shift. From the end of a stroke, measuring back toward its start negates **both** the signed throw and r.

At 6, 7 and 8 frames from both ends, measure grayscale normalized correlation with the corresponding dwell patch. The horizontal search half-width is 0.35 pitch times the small fraction plus two pixels for projection and pose variation. Permit vertical movement up to 39 pixels. For each wheel there are 90 orders of throws times two travel directions times two initial dead centres. Maximize the mean over those 360 schedules, constraining the whole wheel. This avoids mistaking one moving foreground patch for a different object's motion.

The measured signed traversals in film order are

|Wheel|Stroke 1|2|3|4|5|6|
|---|---:|---:|---:|---:|---:|---:|
|Hull|5|5|4|3|4|3|
|Pavilion|−3|−4|−5|−5|−3|−4|
|Aft|−4|−3|−3|−4|−5|−5|
|Main|−4|−4|−5|−5|−3|−3|
|Fore|−3|−4|−5|−5|−4|−3|

All start here with the faster initial takeoff. Each direction is obvious at the first passage, with the figurehead going right and the instrument and sails going left. Absolute pitch scale is also unnecessary for a cross-check. See the paired-end displacement test and its limitations in the authoring notes.

## Reading the motifs

Invert the fraction by bisection at each integer pitch and inspect the nearest frame, counting shared endpoints once. The 120 workshop rows of `inspection.tsv` are timestamped landmark observations at these crossings. The landmark names indicate the diagnostic family. For a crane look for the curved neck, fan of pointed long quills, trailing legs and narrow bill. A carp has nested scallops, broad fins, a tail split into two lobes and a round eye. The two figurehead carvings are distinguished by a long bill versus three gill incisions. A bell flares out over a ball clapper, a drum has a circular rim and crossed beaters. Color has no identifying authority.

Several entries need attention beyond the centre pixel. Visit numbers below count from zero on the specified wheel.

* At main visit 3, frame 47, a carp is in front. Back up to frames 44–46. On the tall, red-flagged cloth behind that carp the feather tips extend to the right and the long bill is visible above the nearer yard.
* At main visit 11, frame 189, the centered green crane is on the shorter sail. Follow the high red pennant forward to frames 192–193. On its left a pale-faced, orange scaled fish emerges. Simply interchanging the apparent centre subjects at these two crossings gives a different feasible restoration.
* At main visit 14, frame 254, the shorter orange crane obscures almost all of the picture. Follow the red pennant back to 247–249 to see the fin and lower tail. At 259 the eye and scales appear to the left of the passing crane. Both outer sails carry cranes here.
* At main visits 19 and 22, frames 326 and 409, foreground carp cross the tall sail. At 324 the pointed orange and navy feathers protrude between the lower flags. At 407 a green body, legs and long lifted wing show to the left of the two smaller fish panels.
* At aft visit 5, frame 113, the bird toward the right is on the nearest cloth. At 111 the red-flagged intermediate sail shows a red-headed fish with a white fin and scales. At aft visit 23 the similar foreground bird at 427 moves away from the middle panel, revealing the latter's golden scales by 429.
* At pavilion visits 5 and 16, frames 119 and 279, the prows cover part of the instruments. Follow the pavilion one frame either way. The banded circular rim and crossing sticks distinguish them from the flared bell at 189.

For the last 24 rows in the transcription the reference is a quadrant on the printed sheet, NW, NE, SW or SE. Read the figurehead and instrument first, then the sails **left to right on the page**. C and F mean crane and fish, B and D bell and drum. Reverse the three page sail entries to put the aft sail first. For instance, frame 508 at upper right has a carp bow, drum and a fish on the middle cloth. The adjacent rightmost cloth has a long-billed bird. The apparently similar ship in the lower left of frame 592 has a crane bow, bell and a bird in the middle, with a fish over the stern.

## From observations to settings

Give each wheel's current crown support coordinate 0 and increase coordinate along the wheel toward the right. For service sign s, visit j thus observes station −sj modulo 24. Enter those readings on a static ring, using each wheel's measured sign. A show collar p and direction d put the support at coordinate −p−td at the crown after t changes.

A partial assignment of controls must reproduce the target multiset projected onto the assigned roles. Equality follows by dropping the unassigned columns of any complete match. The recursion in `search.py` tries both clutch directions at every offset for every wheel, discarding only assignments violating this necessary condition. At full depth the condition is sufficient. Sort all exact results by the sum of offsets, require a single minimum and report its four physical controls. A separate full enumeration in authoring tests this pruning and the setup objective.
