# Evidence for the nested cup order

## Capture and reproducibility

[Galafinger Labs, Galafinger Factory Egocentric (sample), 2026](https://huggingface.co/datasets/galafinger/factory-egocentric-sample/tree/f242f19cd53d63b6ea8eb161780d7d1887f179e5). See the [release notes and license](https://huggingface.co/datasets/galafinger/factory-egocentric-sample/blob/f242f19cd53d63b6ea8eb161780d7d1887f179e5/README.md) and NOTICE. Episode 4 is an uninterrupted packing run recorded on two head-mounted RGB sensors with a 120.49 mm baseline. It has no sound. Only the left sensor goes to the solver. No hand landmarks, AI subtask annotations, or model-generated identity labels were used as truth.

Run `bash /path/to/authoring/rebuild.sh` in an empty scratch directory, then run `python3 /path/to/authoring/audit.py` there with OpenCV, SciPy and NumPy. The rebuild script specifies exact URLs, partial-file hashes and encoding. Both indexed originals were read from the beginning through at least frame 434, using only their first 30,000,000 bytes for replication. The published full-object SHA-256 values below are the repository LFS OIDs. They are distinct from the locally verified byte-range digests in rebuild.sh.

| Source | Full bytes | Published SHA-256 |
| --- | ---: | --- |
| head_left file-004.mp4 | 139767326 | fd8d12344e0e8fde0b543747972ec4323e32c91dc8ff03bd304b40d6aa5a01c5 |
| head_right file-004.mp4 | 129629248 | 134c8337aa65b908f5e675f2357fade8f7621914d08f00474705a1a9cb1e1fd3 |

The public movie keeps zero-based frames 45 through 434 at 30 Hz. Subtract 45 from any source frame to get the public index. A single 1040 × 800 crop at (260,0) removes bystanders at the edges and keeps both hands, the entire working batch and the join. There are no overlays or temporal edits. The source itself contains some blur and a brief horizontal color discontinuity around source frame 162. Neither is needed for the decisive reads. The delivered H.264 file's SHA-256 is `63105dcc31a5e02e9451c047d50875afcb9efc2ea1bfcb9ff90baff00a4df46c`. Re-encoding on another FFmpeg build may change the file hash.

## Reconstructing the public view

Rim centers in public frame 25 give a reference before the first lift. Letters A through X were assigned to the far-to-near scan by Python's random.Random(780443).shuffle, then serialized alphabetically. Sort by increasing y and read each depth band left to right. Bands have sizes 1,3,4,4,4,4,3,1. From far to near these are G, RNM, XPLD, HJEA, QSCO, VUWI, BFK and T. The back openings are faint. Their positions are given explicitly. The table stops for the collection, and adjacent bases in a band stay in left-to-right order. This can be checked against the taped rear wall and the surviving cups. The worker's hands do not cross.

The unit tracked is one initial short stack. A tower goes into a new opening bottom-first and comes up with that entire short stack on its **outside**. Count the unit once when its base leaves the table, including cases where the first push wobbles or needs a second push. Look low, where the two feet leave their shadows. The upper edges of the moving hands can be misleading. Time windows below are public frame numbers, zero-based.

| Frames | Visible evidence | Left and right acquisitions |
| --- | --- | --- |
| 25–48 | The left fingers close on the leftmost of the near three. Right fingers hold the projecting tip. The two nearer remaining mouths are side by side. | B T |
| 49–73 | Both original stacks dip, rise with new bases and clear those two mouths. All four in the next band still stand. | F K |
| 74–112 | At frame 84, the right stack is on the outside right. Frame 95 shows feet in columns 1 and 3. These go next. | U I, then V W |
| 113–165 | The two towers come together at frame 123, then separate. At 136 only the outer pair of the rank remains. The left tower wobbles at 141–150 over the same opening. | S C, then Q O |
| 166–207 | The towers are separated by a standing middle base at 178. Feet remain in columns 1 and 3 at 188. Check that the left sleeve moves clear as the tower settles into the leftmost survivor around frame 195. | J A, then H E |
| 208–259 | The left tower goes to the far left, the right tower skips the rightmost opening. At 239 the surviving bases are now in columns 2 and 4. | X L, then P D |
| 260–309 | The projecting back tip stays behind the row of three. At 268–279 the two towers seat in the leftmost two of the three. The parked rightmost and back tip appear together to the right at 303–309, then again at 378. | R N |
| 310–389 | At 320 the narrow base on the right is above the still open mouth on the left. At 327 they overlap axially. The right hand now holds the mouth end of the single stack as it turns horizontal. | Right tower inside left |

Thus unpacking starts at the right hand's first unit and continues in that hand's acquisition order. Then it follows the left hand's acquisition order. No reversal occurs inside either tower. The first contacts, the final pair, and the join are visual checkpoints in the reference program. The four interior choices come from pixels.

## Independent camera audit

The right sensor shows the same actions with different occlusions. Look at source frames 70, 90, 111 for the front two pairs. At 313–324 the last pair covers the two leftmost feet of the far three. At 348 the two left-behind units are visible next to the far wall. At 365–372 the right tower inserts into the left. The two views independently resolve the following middle ranks. Each value is median blue in a 19 × 13 patch just inside the base line, where cup plastic appears brighter than the green belt. The four patches are equally spaced on a line anchored to the local row. The end locations are approximate visual readings from the pre/post views, with motion of the head taken into account, not an automatic tracker. Compare the two brighter bases with each hand's previous descent and next uptake. This distinction is only valid in these short windows between lifts.

| Raw frame | Public frame | Left movie | Right original | Remaining columns from left |
| --- | --- | --- | --- | --- |
| 140 | 95 | 136 43 164 25 | 124 37 153 37 | 1 3 |
| 181 | 136 | 114 41 49 173 | 105 27 39 164 | 1 4 |
| 233 | 188 | 77 27 149 29 | 102 24 153 41 | 1 3 |
| 284 | 239 | 12 142 53 162 | 8 147 32 158 | 2 4 |

The two-highest ranking was stress-tested over 225 combinations per row per sensor. Translate the four sites together by each combination of −10, −5, 0, 5, 10 pixels horizontally and vertically and vary the half-width among 5, 9, 13 and half-height among 4, 6, 8. The right camera agreed in all 900 settings. On the public camera 882/900 agreed. The 18 exceptions were all in public frame 188 where the left foot is shadowed near the sleeve. Its central reading beats both empty sites by at least 48 blue levels. A rival that puts the second hand on column 3 instead of 4 at this dip contradicts the bright base at column 3 and bare belt at column 4, then the visible seat on column 3.

As a geometry sanity check, audit.py uses the two lens calibrations, approximate right rim abscissas and a robust plane fit. The median absolute depth residual is about 16 mm and the range of nearest rim-center pitches on the plane is about 77–101 mm. These coarse estimates check band registration. They do not establish individual identities. The independent evidence is the second physical camera and the uninterrupted reveal of disappearing and surviving units. There are no serial numbers or separate inventory records. No conclusion is needed about the number of cups per unit.

## Controls

Alphabetical order from the prompt or the JSON keys fails even given the correct subset. The MP4 has no audio track, labels or timecodes naming the units. Knowing which units to use and the starting pair, minimizing successive two-hand distances on the initial layout gives 4/22 positions. A near-to-far scan gives 3/22. Chronological left-right interleaving and swapping whole towers both give 0/22 despite using the true acquisitions. Reusing any fixed pair of initial columns across all four central ranks, even granting every other choice, gives at most 16/22. Choosing both outer columns first gives 12/22. With the same sample locations but rounding the four read frames to whole seconds, only two of four survival masks agree. These are controls on this capture only. Uniform guessing even with the subset known has probability 1/22! of perfect order, around 8.9 × 10⁻²². The string represents a single coupled packing permutation.
