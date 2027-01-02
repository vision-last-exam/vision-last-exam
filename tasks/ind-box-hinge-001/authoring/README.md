# Wall identity through assembly and teardown

## Source and scope

Jiayun Zhang, Petr Byvshev and Yu Xiao (2020), [A video dataset for wooden box assembly](https://zenodo.org/records/4047982), [doi:10.5281/zenodo.4047982](https://doi.org/10.5281/zenodo.4047982), [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Both original recordings cover the same operation. Their published checksums were checked before extracting frames.

| Source file | Use | Zenodo MD5 |
| --- | --- | --- |
| [03_noglove_cam1_720.mp4](https://zenodo.org/records/4047982/files/03_noglove_cam1_720.mp4) | Only view supplied to the solver | `852f661e86e343e9f0d65617382a3468` |
| [03_noglove_cam2_720.mp4](https://zenodo.org/records/4047982/files/03_noglove_cam2_720.mp4) | Independent view for checking the turns and tool contacts | `0f594fe9cebc2e45f454aa9bc65b7aff` |

The source [event file](https://zenodo.org/records/4047982/files/03_noglove.csv) and [step definitions](https://zenodo.org/records/4047982/files/steps_ids.csv) identify the later assembly and dismantling operations. They contain no wall identities. The evidence for those identities is the uncut two-camera record. The lettering and the interpretation of the visible contacts are specific to this task. There is no motion sensor or official per-panel annotation.

## Film and labels

This revision begins with loose pieces. Camera 1 covers [51.0,460.5) source seconds in order. The first crop is x [480,1056), y [285,585) with a 39-pixel upper mask, resized and letterboxed. The view tightens at 163.6 seconds to x [496,896), y [300,546), enlarged by two. An opaque strip covers the top 90 source pixels in five intervals when the worker leans in. No decisive turn falls inside those masks.

The silent H.264 movie has 5,521 frames at 30 fps. Five 36-frame labeled holds identify the piece under the abrasive. The first assembly sequence from 125 to 163.6 seconds retains every 60 Hz source frame. Later sampling strides are in [rebuild.py](rebuild.py). The assembled frame carries no labels. The separate review sheets have two camera clocks with a small offset. Compare nearby source frames on fast turns. Camera 2 stays outside the solver workspace.

## Identity checks

Frame ranges below are zero-based in the **delivered movie**. Sheet captions instead show source times and indices. Near means toward camera 1, far means toward the worker.

| Task frames | What to follow |
|---|---|
| 90–998 | [Sanding and stack](stack.jpg). Read A, B, C, E, D in order. Each is put on the preceding piece in the middle-right pile. The top piece D is the square notched base and goes aside. The plain lid remains separate. |
| 1,082–1,694 | E leaves the top, then C. Follow them into the first L. The long-edge tabs point to the side that will receive the base. |
| 1,694–2,432 | [Joins](joins.jpg). B comes off the pile next. It goes on the free end of C, opposite E. Watch B above C during the blows, then the turn just after frame 2,432. |
| 2,432–2,696 | C comes up, B goes to the far side and E faces the camera. The U rests with its open end to camera right. The worker then tips it back up with C below and the same two arms facing far and near. |
| 2,696–3,030 | The last wall A closes the U from above. A lies opposite C and B opposite E. A and C have central tongues that fit recesses in B and E. |
| 3,030–3,116 | [First turn](turns.jpg). A tips toward the camera. E goes underneath and B comes up. A is now the near wall. |
| 3,116–3,236 | [Second turn](#the-two-turns-in-the-supplied-view). Follow the lower end of A. E rises from underneath and A moves left. C ends on the right and B below. The opening reads E, C, B, A from the top clockwise. |
| 3,236–3,527 | [Assembly](assembly.jpg). The top tips away and the base goes on. It then turns underneath while left and right stay fixed. The near face is E. |
| 3,590–3,758 | The near tab goes right while the lid moves separately. The order far, right, near, left becomes C, E, A, B. |
| 3,806–4,345 | The taped lid tips toward the camera. Its far edge rises to the top. The screwdriver first engages on the right of that seam. The hinge-bearing wall is C and the end neighbor is E. |
| 5,021–5,172 | [Teardown](teardown.jpg). With the lid gone the hinge wall swings toward the camera. C faces the viewer during the first mallet bout. |
| 5,247–5,302 | Between bouts the right wall E comes forward. The order far, right, near, left is now B, A, E, C. |
| 5,380–5,443 | The near wall E becomes the left jamb. The right side A rises to the top. Read the square opening before the last tilt. Top, right, bottom, left are **A, B, C, E**. The first hinge site in the required order is **CE**. |

## The two turns in the supplied view

[Single-camera frame sequence](turns.jpg) · [Reproduction script](turn_audit.py) · [Review question](https://github.com/vision-last-exam/vision-last-exam/pull/478#pullrequestreview-6581950683)

Start at frame 3030 (1:41.0). A is on top and E is facing the camera. **The near wall at 3116 is already A.** The earlier account compressed two motions into one. It gave the correct net rotation but skipped the intermediate pose.

1. From 3030 to 3064, follow the projecting tab on the left edge of E. Its broad face turns under the frame. At 3048 the large face is A. The A–E joint is now at its lower end. The wall coming over the upper end is B. Top, near, bottom, far change from A, E, C, B to B, A, E, C.
2. At 3116 the mallet overlaps the upper joint of A with B. Watch the **lower** end of A instead. At 3134–3146 the wall coming up from underneath is E. Its joint with A runs diagonally as A narrows to the upper left. By 3156 E fills most of the visible square. Its projecting tab is on the lower-left edge. At 3180 that tab faces the camera on the top wall. Read E, C, B, A clockwise from the top.

Zoom helps locate the fingers of the joint. It cannot expose the underside while E faces the bench. On reacquisition the opposite walls have matching joint types. If one keeps the direction around the opening and the joint types but loses which end is which, a half-turn leaves **B, A, E, C** as an alternative. Applying the same later motions would give `CEAB` and `AB` instead of `ABCE` and `CE`. Following the lower end of A through the transition disambiguates them. The script checks that the two observed pose changes compose to the rotation used in the reference.

### Tracking the same tab before and through the turn

Run `python3 -B authoring/turn_audit.py` from the task folder. Add `--sheet /tmp/turns.jpg` to recreate the crops. All measurements use the packaged movie at native resolution. Only the illustration is cropped. The tracker processes every frame.

The starting and ending points are manual estimates, independent of the tracking output. The four points are the middle and two outer corners of E's projecting tab and the finger joint at its C end. The tab middle is near (279, 245), (236, 245) and (300, 184) at 2880, 3030 and 3180. The first interval covers hammering with the wall facing the viewer. The second covers the linked turns. Both span 150 frame steps. Pyramidal Lucas–Kanade flow uses five square window widths (11, 15, 21, 31, 41 px), each nominal point and its eight neighbors on a 2 px grid. Reverse runs start afresh at the other endpoint.

| Frames | Tracks reporting success on every step | Median endpoint error among those tracks | Within 10 px of the manual point |
| --- | ---: | ---: | ---: |
| 2880 → 3030 | 169/180 | 3.3 px | 157/180 |
| 3030 → 2880 | 170/180 | 3.4 px | 153/180 |
| 3030 → 3180 | 156/180 | 78.3 px | 0/180 |
| 3180 → 3030 | 145/180 | 74.1 px | 1/180 |

These are related settings on one event (OpenCV 4.12.0). The script also reports 5 and 20 px cutoffs. Even at 20 px, 161 forward tracks finish close to the landmark during hammering and three during the turns. A success flag alone can mask a change of identity. The control involves less movement and does not separate occlusion from viewpoint change. This tests a local tracking strategy. It measures neither human accuracy nor whole-task model performance. A viewer who switches to the adjoining joint can still follow the transition frame by frame.

## Controls and limits

The sanding labels were assigned with one draw from `random.SystemRandom().sample("ABCDE",5)` and fixed in the rebuild. The final wall order happens to be alphabetical once the base is excluded. This coincidence does not identify which ordered pair marks the first hinge. With no video, uniform relabeling gives 120 distinct responses. Even knowing just the base leaves 24 possible orders (1/24, about 4.17%). These calculations describe blind guesses. A solver who sees the tags and joint types has more information.

The reference reads the five tags against a font raster and replays a transcription of the joins and rotations. [check.py](check.py) uses four-wall cycles to check the six-position replay for all 120 relabelings. It tries exchanging the arms, exchanging the two crosspieces and omitting each of two turns. Omitting the second turn changes the final map even when the hinge is right. Both calculations rely on the observed motions. The second view and the shape of the joints support the transcription. Neither calculation implements general video understanding.

D04 Industrial Engineering, III. Super-Decoding. The unknown is a mapping between independently handled pieces and an oriented hinge site after reassembly and rotation. The earlier version began with the rigid frame already labeled. [game-rubik-blind-001](https://github.com/vision-last-exam/vision-last-exam/tree/main/tasks/game-rubik-blind-001) follows internal puzzle moves and [PR 266](https://github.com/vision-last-exam/vision-last-exam/pull/266) follows tumbling dice. This task needs the formation of the joints as well as the subsequent turns.

## Reproduction

Use Python 3, OpenCV and NumPy. The optional rebuild needs FFmpeg with libx264 and both original videos in the source directory under their published names. It checks the source MD5s and generates the movie and four review sheets. Codec versions can affect output bytes.

```sh
python3 -B authoring/check.py
python3 -B authoring/rebuild.py SOURCE_DIR OUTPUT_DIR
```

[Blind trials, answers and input hashes](pilot/README.md). The incorrect map puts B opposite C, in conflict with the joint sequence, and reverses the hinge roles.
