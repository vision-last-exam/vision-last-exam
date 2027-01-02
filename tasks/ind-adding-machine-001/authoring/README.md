# Inspection ledger

## Source and witnesses

The Commons file, revision, author, license, original URL and digest are in NOTICE. From a new scratch directory run `bash <task>/authoring/prepare.sh` then `python <task>/authoring/witness.py`. The first verifies the source and extracts a single continuous shot at the source rate. The second produces a three-phase inspection sheet from the original video. Each triplet shows the same physical number wheel before the stroke, held down, and after release. These views are at fixed source coordinates listed in the script. They do not depend on the answer, the reference thresholds, or running the solver.

The clip starts after the operator finishes with the red control. It covers all subsequent numbered strokes up to withdrawal. It retains all rows, columns, and the extra left wheel. The VP8 bitstream decodes to 1080 by 606 pixels. Public zero-based frame n is original frame n+326, for 390 frames at 30000/1001 Hz. Audio was trimmed on the same PTS timeline and decoded as PCM. It has quiet ambient voices behind the clicks. There are no faces or identifying screens. The source container title and date were removed. Public media SHA-256 values for this encode follow.

    7bb8236aadd9b988fad6576cc1419a06a66432c323eb35e9a55f018b05c6783f  bench.mp4
    9a6c7a8e6e86b7f47c4fe28017797d03d601a3dcf6993f4e952c39a3907ee61d  bench.wav

Ground truth is the physical readback of the uncut numeral bands after release, combined with contact locations in the original shot. This is an independent mechanical indication relative to the hand and transient motion diagnostic. It is visible in the supplied video and is not a separate sensor or external key log. It would be wrong to compute a decimal total here. One wheel even shows 14 and 15. The marks below an exposed numeral increase, so when the reading advances a fixed painted mark travels up. Check wrap by looking at adjacent marks rather than comparing integers. The fingers can overlap two rows and a key column can move as a bank. Check which fingertip is actually loading it. No claim is made about the reason for the lost motion or permanent damage.

## Decision audit

Times below are public frame indices. The active arms, left to right starting at one, are directly above the matching wheels. The extra wheel to the left does not have an arm and key column of its own. For each occupied column follow the surface patina and neighboring printed marks, including the held interval. The decisive observations below are on the source itself. The angles need not be exactly repeatable.

| Public frame | Column | Original readback and rival |
|---|---|---|
| 16 | 4 | The first tap moves 8 past 9 to 0. A smaller printed integer after a wrap is still an advance. |
| 34 | 4 | The next dip on the same 2 key leaves the 9, 0 and 1 strip in place. The linkage descends even though this second key travel is small. |
| 51, 73 | 6 | The first stroke retains the 8 region after slight settling. The second reaches the 0 region. Two fingers overlap at 73 but its exact row cannot change the answer. |
| 101, 206, 322 | 7 | Advances to the 14 region, across the wrap to the 2 region and on past 5. The neighboring gear is not a new stroke. |
| 128, 337 | 4 | The 0 region gives way to 3, then the worn band farther on. The later movement remains after release. |
| 156 | 6 | The 9 and 0 strip becomes the 2 and 3 strip. Partial return does not undo the advance. |
| 181, 260, 292, 353 | 3 | Follow the worn strip from around 5 through 8 and across the wrap, then past the 5 marking again. Each new patch survives release. |
| 226 | 8 | Contact on 3. The 5, 6 and 7 marks give way to 9 and 10, then reappear after the wheel turns back. There is no forward step left. |
| 244, 306 | 5 | The first motion retains the 8 region. The second crosses 9 and retains the 0 region. |
| 275 | 2 | Contact on 2. The 5 and 6 region moves out, the 8 becomes visible under load, then 5 and 6 return slightly lower in the image relative to the axle. No forward step survives. |
| 369 | 2 | This time the 8 stays in view as the finger leaves. |

A direct check on the registered public frames is to inspect the 6 on wheel 8 at frames 223 and 234. Its center shifts down from about y=137 to 144. At frames 268 and 284 the 5 on wheel 2 shifts down from about y=140 to 149 despite a large upward camera movement relative to the subject. Neither has moved up even one numeral. In contrast at frame 51 the small reverse slack is preceded by a large enough forward motion to retain different marks. Do not score every instance of backlash.

## Reconstructing the observation

The reference follows the frame of the machine, then tracks the narrow descending arms rather than the brighter gears that spin beside them. Consecutive intervals of at least two frames at 4 or 5 pixels below the common motion give the same 19 strokes. At 3 pixels a spurious first-column excursion appears near 296 during camera movement, with no corresponding fingertip. At 6 pixels the short excursion at 73 is missed. Finger contact heights in the solver are visual checkpoints for the entire sequence. For example, use its registered images at frames 37, 228 and 277. At 37 the nail is against the right side of 2 below the 3, at 228 it masks the cap directly below 4, and at 277 the 3 is still visible immediately above the loaded cap. The cap centers are about 55 pixels apart.

Early strokes in the excluded first bout put the sound peaks within a few frames after arm descent. In the public sequence every detected arm stroke has a peak within 1 to 4 frames after onset in a six-frame search, with RMS values from 982 to 2633 in 16-bit units. This corroborates even the dip without an advancing wheel. Release sounds can also be loud. The sound does not uniquely specify the key. The mic channels are identical and muting them still allows a full visual solution.

Two physical failure paths leave different signatures. First, near-identity of the central painted patch while the arm is down identifies a wheel that never steps. Correlation is 0.983 at frame 34 and at most 0.826 elsewhere. Second, rapid rollback smears a previously stationary held wheel a second time. For each stroke divide the lowest vertical gradient deviation around release by the mean held and settled deviation. Ratios of 0.191 and 0.228 stand apart from the other 17 ratios of at least 0.737. Verify the direction and amount of return by the original marks as above. This is a diagnostic for this shot, not a claim of general classification accuracy. Correlation above 0.90 or a ratio below 0.50 are reference heuristics, not scoring thresholds. These diagnostics were developed after examining raw footage. No independent generalization split or blind model result is claimed here.

## Controls

The same three strokes are selected under all 75 combinations of integer x and y offsets from -2 to 2 pixels and gradient half-widths of 7, 8 and 9 pixels. Pre/post central patch correlation alone above 0.90 catches only frame 34. Ignoring release also catches only that stroke. Sound-only peak detection at 300 RMS and minimum spacing three video frames gives 45 local maxima with no spatial key labels. Even granting the real stroke windows and selecting the three highest amplitude peaks gives frames 128, 306 and 16, all successful strokes. A no-failure answer using just the instructions, media metadata or mono click times earns zero. There are no packet statistics for individual compressed audio events in the PCM file. Among 39 printed positions a uniform three-key guess has probability 1/9139. Even restricting to the distinct loaded locations visible in the clear strokes gives at least eight positions and at most 1/56 for a uniform three-position guess.
