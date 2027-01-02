# Locate the longest overlap of transparent beads in a moving bed

[PR #317](https://github.com/vision-last-exam/vision-last-exam/pull/317) asks about identity in a dense swarm. The difficulty here is discriminating a sustained two-bead overlap from spurious fusion of two tracks in a refracting bed. The output identifies and locates one encounter.

[Frey and Ducottet](https://doi.org/10.5281/zenodo.14624102) published the low-rate camera sequence and a separate expert-corrected trajectory archive. The answer is calculated from those tracks. They share the same camera and lack independent stereoscopic verification of identity through each occlusion.

The gate positions fix each tracked identity at six separated locations. Transparent rims produce superimposed annular responses, so a tracker following one local maximum can mistake a third bead for a neighbour. Estimate the residual response after subtracting a typical ring, then follow smooth trajectories through all six checkpoints while penalising use of the same peak. The primary encounter separates from the next longest by 19 frames in the corrected archive.

## Reproducing the decision

Run `python3 authoring/recompute.py LFRtrackData-05-19_fr0-865_GT.mat` on the published LFR trajectory file. It checks all 72 endpoint and checkpoint coordinates for the released beads before ranking all 66 pairs at radii 8 through 12 pixels. The source uses one-based coordinates. Use frames 0 through 340, in numerical order, with the last column replicated to make an even video width.

Of the paths that start beyond x=950 and later pass x=65, select the first twelve to pass x=950, breaking ties by archive ID. The letters are anonymized. The two endpoint indices for each bead in gates.json are inherited from development when isolated views near the edges were preferred. Select the four extra checkpoints at the frames closest to x=816, 612, 408 and 204 within the transit. Round image coordinates only for the gates. All subsequent scoring uses full precision until rounding the average to 0.001 pixel.

The corrected archive gives CE at 151–194 (44 frames, mean x=257.216). GI at 172–196 lasts 25 frames. The repeat at a different location matters. An earlier two-gate trial selected CE near x=159 after following an unlabelled bead. Two further trials supplied with an optical hint both found GI. The new question adds four checkpoints for every bead and explains the possible collapse of peaks. All local versions share the same answer. Only one is a submission candidate. No earlier trials count for this version.

## Checks on the public input

A uniform unordered-pair guess has probability 1/66 before considering position. The gates leak some motion information. Four gate-interpolation methods tested in 1D and 2D scored 0/8. Using local peaks in a velocity-change graph yielded 4/8. Including the residual responses gave 6/8. The largest acceleration penalty switched to BE in both pass orders. The default public solver estimated CE at x=260.298, frames 148–194. Development had access to the reference tracks. The solver sees only the movie and the gates. The 20-pixel tolerance is about one large bead diameter. It absorbs uncertain run endpoints while distinguishing a later overlap with a different bead.

The result survives thresholds from 8 through 12 pixels. Independent Gaussian perturbations of measured locations retained a passing answer in 200/200 trials with 0.5 pixel per axis and 198/200 with 1 pixel. See tracking.json. These are sensitivity checks on one experiment. They cannot exclude a systematic swap of two paths.

## How much does the result depend on inherited identities?

Run `python3 authoring/check_swaps.py LFRtrackData-05-19_fr0-865_GT.mat`. Independently permute the centre cloud at every frame, including both endpoints. Use the nearest point to the first and last gate of each bead (the four extra checkpoints are ignored here) and minimize the sum of costs on second differences, allowing moves of up to 16 pixels per frame. This upper bound covers the observed displacements. A quadratic cost and two pseudo-Huber costs (scales 0.5 and 1) all recovered CE for 44 frames at x = 257.216, then GI for 25. No intermediate identity was supplied.

For each frame, also find the least expensive pair of full routes that reverses the overlap decision in that frame. Require different points there and allow each track to take its cheapest route elsewhere. All three costs increase strictly on every frame in 151–194 and 209–250. The latter interval featured in a wrong answer near x = 159. At frame 226 a third bead is close to C while E lies farther to the left. The test challenges identity assignments conditional on the measured centres. It cannot rule out missing centres or systematic localization errors in this same view.

## Why DI can appear to win

In one independent attempt the initial tracked E was closer to unlabelled bead 48 than to E for every frame of the 44-frame interval. That participant subsequently refined the estimate of DI, so the preliminary path is not a record of the final fit. In a separate attempt, 17 of 24 tracking variants returned CE and seven returned DI. All seven DI variants followed bead 48 instead of E over all 44 frames. Their median errors for E were 19.66–19.75 pixels. The variants giving CE had median errors between 1.23 and 3.81 pixels. These are variants within one attempt and count as one trial.

Run `python3 authoring/check_alternative.py LFRtrackData-05-19_fr0-865_GT.mat`. It compares the 24 saved E paths in paths_E.json against both measured centres. It also uses the two gates at frames 118 and 199 and the unordered intervening positions to compute the best path through each candidate centre. The correct path minimizes all three acceleration penalties. Requiring a visit to 48 during that interval increases all three. This checks an assignment given measured centres, without testing whether the images alone yield those centres.


## Frontier model self-evaluation

Separate Codex sessions received only the task instructions and assets. Each had a network-denied shell with Python, OpenCV, NumPy, SciPy and FFmpeg. Web search was disabled by instruction (web_search = 0). All attempts were graded after submission. Both models belong to the same family.

- GPT-6 Astra, run 1, reward 0. Tracked all twelve beads through checkpoints and fitted overlapping circular rims with neighbours. Estimated DI across 254–293 at x 154.619. Boundary shifts affected the mean by about two pixels.
- GPT-6.2 Astra, run 1, reward 1. Fitted overlapping circular rims and tracked centres through the gates. Reported CE in 17 of 24 variants for 43–47 frames centred at x 254–259. Seven variants chose DI after assigning a weak rim differently.
- GPT-6 Astra, run 2, reward 0. Fitted residual arcs after rim detection and applied checkpoint constraints. Inferred a continued DI overlap from estimated centres of I in frames 264 to 274, with uncertainty about the endpoints and identities.
- GPT-6.2 Astra, run 2, reward 1. Jointly fitted both outer rims and estimated 46 consecutive frames at x = 259.51 pixels on average. The two boundary frames remained uncertain where the rims merge.
