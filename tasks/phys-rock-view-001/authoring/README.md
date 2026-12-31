# Source alignment and grading

Zenodo record 3685912 describes Dataset S2 as two recordings per test. Match the shared experiment ID before shuffling views. Each 100-frame passage samples original frames 40 through 337 at stride three. Each view has its own time origin. Look for the initial slab arrangement, separation and fragment motion, allowing the two cameras to show different amounts of travel. The test identity is unique even when several slides look alike.


See evidence.csv for the exact input-to-reference mapping. Frame numbers start at zero. Image correlations compare downsampled frames before and after re-encoding and are only integrity checks.

## Handwriting check

The original TOP views exposed handwriting. In SIDE F a fragment turns face-up and exposes lettering (e.g. local footage frames 19–35). We therefore removed the TOP side of the potential lookup in all six pairs. We kept the same trials, order, sampling, slates and ground truth. Only the overhead views received local smoothing. Some fine texture near the writing is lost. The side views were re-encoded without masks.

To reproduce from the prior media at 083e485, run `python authoring/apply.py original.mp4 revised.mp4` with OpenCV, NumPy and FFmpeg. Each regions.json row is [zero-based video frame, center x, center y, half width, half height]. The 517 tracked regions intersect 410 frames and cover at most 1.22% of any frame, before excluding dark pixels. Inspection of the decoded region crops found no legible TOP identifier to match to a SIDE label. This checks direct transcription, not whether all texture cues are absent. For a quick check, compare TOP 4 at absolute frame 366 with SIDE F at 1305. The first footage frame in each segment is local frame zero.

The correlations in evidence.csv describe the original encode. Comparing the revision to that encode over all 1,200 footage frames, the minimum same-frame Pearson correlation was 0.9979 (green channel below the 40-pixel header, area-resampled to 160 × 120). This is an integrity check, not a solvability test.

## Flagship rerun

GPT-6.3 Astra at xhigh got 4/6 on the revised video (reward 0). TOP 1, 4, 5 and 6 were correct. TOP 2 and 3 were transposed. Both have a large surviving block. In C a long leading piece stays low, whereas D shows separated blocks tilting up. Associating those side profiles with the overhead break patterns is the observed point of confusion. This interpretation is based on the predictions, not a claim about the model's internal reasoning.

The two model-written Python calls inspected all 12 segments, including time-position projections. Both exited 0. All three inference requests including the final answer used xhigh without retry or fallback. The original unredacted control scored 6/6 with five Python calls. The inspection budgets differ, so the score difference cannot be attributed solely to masking. See evaluation.json for individual predictions and request records.

A separate five-inspection run on the revision matched only TOP 2 (1/6). It exchanged 3 and 6 and cycled 1, 4 and 5. Its fourth inspection failed while drawing text and its fifth succeeded. We report this separately because of the tool error. Both revised runs missed TOP 3, but they selected different side profiles.
