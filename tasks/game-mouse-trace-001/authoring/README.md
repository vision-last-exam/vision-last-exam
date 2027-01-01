# Reconstructing mouse motion in first-person footage

This task measures time-resolved input recovery across different rounds. Tracking the centered reticle predicts a stationary mouse. Tracking a single nearby edge conflates strafing with rotation. Motion must be expressed in the units of the appropriate player's separate demonstration.

## Derivation of the reference

An [X-Ego-CS](https://huggingface.co/datasets/wangyz1999/X-EGO-CS) author confirmed that the data may be used in Vision's Last Exam. See [NOTICE](../NOTICE) for the paper and dataset citations, the exact dataset revision and the scope of permission. Public redistribution of the six excerpts remains unconfirmed. Please do not redistribute the clips or the built image while the request to ESL FACEIT Group is pending.

The build prepares the six silent crops locally from the pinned archive. It verifies the manifest and each source recording by SHA-256. Only the anonymous crops and the three files in `assets/` are copied into the final workspace. Evaluation runs offline.

The table below is for reviewers only. Row numbers are zero-based data rows of `clips.csv`, SHA-256 `a5485a683970cb03db021620a05cec960d67b59d12d9347dabf52dfc602e45ba`.

| Stem | Manifest row | Inclusive original frames | video_offset_sec |
|---|---:|---:|---:|
| ref1 | 821 | 240–359 | −0.933334 |
| m7 | 891 | 377–616 | −0.768042 |
| r3 | 941 | 401–640 | −0.768061 |
| ref2 | 21624 | 362–481 | −2.966848 |
| h6 | 21484 | 1057–1296 | −2.735167 |
| b9 | 21504 | 755–994 | −2.966863 |

1. Read original presentation timestamps in display order from the row's video. Take the indicated window, crop to 860 × 430 at (210, 146), preserve each frame once and play at 30 fps. Drop audio and source metadata.
2. For the same player's command table compute `game_sec + video_offset_sec`. Match each original frame to the nearest command. Matches increase strictly and the largest timestamp gap is under 7.82 ms. This bound is on timestamp matching, not the underlying demo synchronization.
3. Sum `usercmd_mouse_dx` and `usercmd_mouse_dy` over **all** intervening 64 Hz commands. Subtract the cumulative value at the first matched command. Retain each sixth frame's matched cumulative coordinates for tests. For demonstrations keep the dense trace, assign each command the nearest frame, and subtract the first command time from both clocks.

This defines one recorded target. Recoil, motion between frames and demo rendering preclude exact inversion of physical hand movement. We ask for a coarse trajectory at 5 Hz. With the origin fixed, replacing the remaining sample times with those one frame early or late gave mean position scores 0.998/0.997 and motion scores 0.961/0.953. Two frames early/late gave 0.992/0.989 and 0.860/0.785. A full six-frame delay fails the motion criterion despite high position agreement.

## Visual evidence and controls

Compare the fence with distant structures in m7 around frames 135–144 and the tunnel boundary with the view beyond it in b9 around 180–189. Local matches can also leave the field of view during the turns in r3 around 47, 122 and 175 and h6 around 83–90. The reference solution estimates angular gain per demonstration, fits image rotation while allowing depth-dependent motion, and retries unreliable fast turns by correlating spherical projections at several pitches. All clips use the same algorithm. The earlier local-only version scored 0.7943 on positions and 0.8081 on changes. The enhanced version scored 0.8248 and 0.8545 on the same four clips. This is development evidence, not an independent test of the enhancement.

Run `python3 authoring/check_grader.py` and `python3 authoring/audit.py` from this task directory. Zero motion, stretched demonstrations, a six-frame delay, a threefold gain error and 1,000 seeded random walks all fail. Exactly reproducing x while dropping y formerly scored 0.9986/0.9980 and passed. We therefore added the two positive mean vertical agreement checks after the trial, then rescored the saved answers. Neither the original two thresholds nor the four test clips changed. A positive mean does not imply accurate pitch in every clip. If a solver already has all four hidden paths, 2 of 24 assignments pass, including the correct one. These are continuous predictions with no candidate paths supplied.
