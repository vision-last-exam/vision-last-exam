## Key and its independence from the matching calculation

Use the [release](https://doi.org/10.5281/zenodo.4587091) accompanying the [observational study](https://doi.org/10.1029/2020JD033774), especially Figures 8–14. These are six events from one flash, with the same field station and camera. Figures 9–14 cover return strokes (RS) 1, 2, 3, 4, 7 and 8. Use all six records in this correspondence. The continuous field record also includes RS5 and RS6, for which the sequence does not include separate corresponding bursts in this set. The paper groups their precursor behavior with RS7.

| Burst | Source figure | Original frame interval | RS | Field file | Sample of the return transition |
|---|---:|---|---:|---|---:|
| V1 | 9 | 6166–6186 | 1 | C | 3718110 |
| V2 | 10 | 6411–6417 | 2 | B | 3775770 |
| V3 | 13 | 13134–13158 | 7 | F | 5461070 |
| V4 | 11 | 8752–8766 | 3 | E | 4363210 |
| V5 | 12 | 10360–10382 | 4 | A | 4767150 |
| V6 | 14 | 13693–13724 | 8 | D | 5602510 |

The table is in challenge order with zero-based field indices. The field excerpts end well after the rapid transition. Do not try to read the order of the flash from the challenge labels.

The builder uses the publication's figure-to-stroke identities and a ten-sample block derivative for the field transition. Separately, `confirm.py` uses a sliding five-sample average, detects the eight transients, searches for the complete waveform of each CSV and verifies the pixels of every optical burst against the release. With the original camera frame numbers, the unknown clock origin cancels in the differences. Test all 28 order-preserving choices of six out of eight peaks. The only choice consistent within one camera period is 1, 2, 3, 4, 7, 8. Its offsets range over 200 field samples (40 µs) compared with 158,758 samples (31.75 ms) for the runner-up. Peak framewise reconstruction RMS is below 1.60 on the 8-bit scale. The physical labels come from the published analysis of RS4 and RS8. Brightness correlation does not define any of these labels.

## Working from the six anonymous bursts

First inspect the paths. A difference between spatial blurs with standard deviations 0.65 and 7 pixels brings out narrow luminous channels. Retain the original frames too, since broad saturation can vanish from this display. Follow a brightening in both directions along an existing path, distinguishing it from a new descending front separated from an older front. Numbers below are the **within-burst** suffixes, not the source frames.

* **Catch in V6.** Follow the descending front toward the left bend in 04–10 and then right and down across 12–20. The upper portion fades. A lower segment remains active in 23–26 while a new front starts above it. From 26 to 29 the upper front runs down the old channel, catching up and connecting to ground. For a check, take the 99.75th percentile of local contrast in the upper path (x 54–170, y 45–134) and lower path (x 150–379, y 295–490). At 25 the two readings are about 5 and 15. At 26 they are 56 and 27. The upper channel has reappeared long after the lower front first entered the lower window at 19.
* **Restart in V5.** Compare 04, 05 and 08. At the elbow the lower end advances and the old upper segment brightens back up the channel. The front next travels down and right. A dim arm near the middle reactivates at 16, and a second two-way development begins at 17. In the same upper region the contrast peak falls to 47 at 04, recovers to 56 at 07, drops to 22 at 16 and rebounds to 50 at 17. The lower reach does not show the early separate active segment of V6. V4 has a single such episode near 10. The right arm lighting up in V1 or V2 alone would not count.

These are optical readings, with the study's interpretations withheld during testing. The reference calculation uses the two stated frame readings. It is not an automatic leader classifier.

## Matching the sensor records

There are 250 samples per camera period. Compare the field **before** the return surge with total light in the preceding frames, allowing for the unknown subframe origin. A monotone comparison is more useful than an amplitude conversion because of saturation and changes in discharge geometry. For every candidate link take the rank correlation between mean frame level and negative mean field per exposure period. Average the score over shifts −175, −100, −25, 0 and +50 samples relative to the nominal edge and over exclusion of the last zero to three pre-transition frames. Those frames can contain intense local light or the start of the return. Maximize the sum with one use of each record.

The solution is **CBFEAD**, with **D** for the catch and **A** for the restart. V2 is a fast bright descent with little time before return, matching the steep fall in B. V6 shows two stages and the pre-return drop in D has two parts. The weak intermittent portions in A and E call for care. In A the renewed downward change several periods before return supports V5. In E the field is recovering for much of the short V4 record, followed by a late change. Local scores alone would put both V4 and V5 on A.

The total is 4.60827. The closest alternative, FBCEAD at 4.58216, exchanges V1 and V3. V1 brightens and fades substantially before the last pre-stroke frame. Its mean level falls from about 160 at 13 to 146.5 at 18. The broad trough in C has already developed several periods before the return. V3 brightens more gradually and the deepest part of F is later. This is a narrow comparison. All 20 leave-one-setting-out means preserve the assignment. Only 10 individual settings out of 20 succeed, and neither the ordinary correlation of mean levels nor counting saturated pixels gives the key with the same averaging. These diagnostics were developed on these data. No performance on new flashes is claimed.

## Reproduction

Use Python 3.11 with NumPy, SciPy and Pillow. Place the six original ZIPs and Data_for_Fig_03.mat in SOURCE. The source identifiers, table and readings are not supplied to the solving agent.

    python authoring/build.py SOURCE rebuilt
    python authoring/confirm.py SOURCE
    python authoring/audit.py environment/assets
    python authoring/contrast.py environment/assets
    python solution/infer.py environment/assets
