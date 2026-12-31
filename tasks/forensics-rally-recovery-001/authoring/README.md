# Recovering the rally

A picture and the sound in the same B record refer to **opposite sides of a cut**. Identifying only which rally is on screen cannot place the seven picture blocks. Finding the other stereo channel cannot put the pictures in order. Each recovered bridge points from one A record to its successor. All 21 directed edges have to form one path through all 22 records.

[Results and failure cases](results.md) · [Harbor runs](harbor.json) · [Blind predictions](blind/runs.json) · [Media license](../NOTICE)

## Provenance and scope

[The former question 50](https://github.com/evolvent-ai/multimodal_inference_bench/blob/945523e47ad59e6c1ef21119794735ef55c12bdd/tasks/wyr-en-013/instruction.md) asked for three of five soundtrack excerpts. It was [removed upstream](https://github.com/evolvent-ai/multimodal_inference_bench/commit/c83b673011263e36841577c4ed389fc6a2d39739). This task uses the same independent Commons master. The prompt, two media files, damage model, target, solver and verifier are new. No previous question, key, packaged input or upstream code is redistributed.

[Table tennis game.webm](https://commons.wikimedia.org/wiki/File:Table_tennis_game.webm) by Anumodu favour Amarachi, CC BY-SA 4.0. Original SHA-256 `226250d5ff1234ecf235b462a6aa55f2de1b77f4d2565180e70bca6791dd34c6`. The crops retain the table, floor, hands and lower bodies. Both exclude faces. The table brand is part of the scene. The release has no title cards, source clocks, sidecars, audio tags containing the answer or original filenames.

The game is real. Loss, channel processing, buffer read positions and shuffling are controlled edits. The ground truth is the edit log, generated before decoding the result. No contact labels, guessed trajectories or fitted camera parameters are in the key. The source is a stereo WebM. “Microphone” in the prompt refers to a decoded stereo channel. Hardware separation and microphone geometry are unknown. High-frequency coherence may partly reflect the original Opus stereo encoding. This is a media forensics task tied to the released signals. It makes no claim about measuring physical acoustic propagation times.

## Exactly what was kept

- The source has 573 video frames at 313/12 fps. Window `i` starts at source frame `2 + 26*i` for every `i` from 0 through 21. A takes all 21 consecutive exposures from rows [720, 976). B takes two-frame blocks in the corresponding lower strip [1072, 1328) for the first 21 windows. The two pictures never share a pixel. The 96 missing rows are withheld even when the ball is absent.
- Each audio window starts on the nearest 48 kHz sample to the same nominal origin, accounting for the first decoded audio PTS. It contains 21 slots of 1,920 samples. A uses channel 0. The bridge out of window `i` uses channel 1 from window `i+1`. File playback is 25 fps. The slots are edit indices. The original visual and acoustic slot durations differ slightly, so the solver never equates a stroke in frame k with an acoustic impact in slot k.
- One frame at a time, scale luminance to a common mean and contrast before clipping and encoding. Use a fixed encoder schedule per record. High-pass the entire second audio channel at 2.5 kHz with a fourth-order Butterworth filter applied in both directions. Independently level nonoverlapping 60-sample cells in both channels to RMS 1,850. Start each retained B audio block at an independent uniform offset among its 3,840 samples and wrap. No added tones or other sound sources.
- The same source windows, picture blocks, audio blocks and labels survive the final hardening. For each group independently, draw seven positions without replacement from 14, sort, add the zero-based rank, then permute. Removing the second slot of each pair is the inverse map. There are C(14,7) × 7! = 17,297,280 equiprobable ordered placements for one set alone. Even granting every other answer, uniform guessing of that set has probability 5.78 × 10⁻⁸. This design calculation concerns random guessing, not learned solvers.

## Why the answer is observable

**Picture.** In the 112 rows nearest each gap, track corners and robustly fit small similarities. A camera roll has different horizontal displacement in the two strips. Transport the flows to a common row using a lever estimated from translation differences versus roll. A two-frame observation supplies a motion increment. Longer moves between the starts of B blocks constrain its placement relative to the other six. Score both effects, discount low-consensus moves and disallow overlapping placements. A relaxed linear assignment lower-bounds the remaining cost. Branch and bound retains the two best feasible hypotheses over all 22 parents per bridge.

**The difficult exception.** When the camera pauses, several increments are almost interchangeable. Slanted lines ending on opposite sides of the missing strip vote for its height. A straight-line fit to the moving silhouette on each side then projects the edge into the middle. The projection uses differences of consecutive frames. The illustration shows the first of each pair. The original middle rows appear only in the right-hand review panel.

![Moving leg across the missing strip. The recorded and alternative starts disagree by 12.8 and 122.0 pixels at the center.](geometry.png)

**Sound.** Find the shortest divisor of the slot length with near-constant cell energy on A. Scan the residual phase within a cell on B to recover the same grid. This estimates a nuisance read position modulo 60. It cannot identify the original parent or start. Retain normalized short-time complex phases in the upper third of the one-sided spectrum. Circularly correlate across the remaining 64 cell rotations and compare all 440 possible parent/start choices. All seven blocks independently select the same parent in each record.

**Assembly.** Picture and sound separately identify the tail and head. There is one source with no predecessor, one sink and no disconnected cycle. The chain is a consistency check. It does not break ties. Exact index scoring is appropriate because the targets are recorded digital edit decisions. The positive margins in the [audit](results.md) describe uniqueness under this reconstruction model, without claiming uniqueness of every conceivable camera or acoustic explanation.

## Reproduction

Use the packages in [the Dockerfile](../environment/Dockerfile) with Python 3.11. Run from the task root. The first command pair exercises the actual solver and verifier on a fresh copy.

```bash
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
d=$(mktemp -d)
mkdir "$d/ws"
cp environment/assets/* "$d/ws/"
VLE_WORKSPACE_DIR="$d/ws" bash solution/solve.sh
VLE_WORKSPACE_DIR="$d/ws" VLE_LOG_DIR="$d/log" bash tests/test.sh
cat "$d/log/reward.txt"
python authoring/audit.py
python authoring/stress.py
python authoring/reorder.py
python authoring/neighbor.py
python authoring/shallow.py .
python authoring/pcm_check.py .
python authoring/circle.py .
python authoring/circle.py . --blind
python authoring/regression.py .
python authoring/replay.py
```

Rebuilding additionally needs the original Commons file, named by the environment variable `SOURCE`, FFmpeg 7.0.2-static from johnvansickle.com with libx264, and DejaVu Sans for the review graphic. The reference host was Linux x86-64. Other encoder builds can change the video bytes. The oracle never opens the source or the files in this directory.

```bash
python authoring/build.py "$SOURCE" "$d/rebuilt"
cmp tests/gt.json "$d/rebuilt/gt.json"
for f in A.mov B.mov; do cmp "environment/assets/$f" "$d/rebuilt/$f"; done
python authoring/evidence.py "$SOURCE" "$d/geometry.png"
```
