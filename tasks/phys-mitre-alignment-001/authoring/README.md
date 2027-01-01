# Mitre · reviewer notes

[Watch the 79-second walkthrough](./mitre.mp4) · [Read the question](../instruction.md) · [Inspect the blind answer](./blind/answer.json)

The far edge of a table appears to turn as the camera moves. What angle would a straightedge mounted along its width make in the survey frame?

## Start at B

In the first frame the two far corners are visible, but the near corners fall outside the image. In the final frames even one far corner has left the crop. A single long line can be a seam, an object or a wall. The useful test is whether many short lines agree on the boundary of one rectangle after projection.

1. Detect segments longer than 30 pixels. For an endpoint `p = (x+0.5, y+0.5, 1)`, form `r = R K⁻¹ p`, where `T = [R | t]` maps camera to survey coordinates. Intersect its ray with the plane at `t − (t_z / r_z) r`.
2. Fold the two edge families into the allowed orientation range. Reject lines far from either expected boundary. Vote for a dominant angle and fit both center coordinates and the angle jointly. The robust residual scale falls from 20 to 5 mm. Above-plane clutter generally moves in the projected view.
3. The animation shows 153 fragments near the fitted boundary of B in the macOS run. [fragments.py](fragments.py) reproduces the **display filter** from the image fit alone. The solver uses the full weighted candidate set. The opening direction and corner markers illustrate the source geometry and never enter the fit.
4. The macOS fit for B is −0.21517°. The blind estimate was −0.347°. The source gives −0.24508679°, so the blind error was **0.10191321°**. Even a favorable change of half the last reported decimal place leaves it over 0.10°.

## One target per scene, a range of accepted measurements

The Blender record has the physical width parallel to world X. Each survey uses the horizontal projection of the first camera's right vector as its X axis. Coarse recentering changes the translation only. [generate.py](generate.py) reconstructs that frame and key. As an independent check on this calculation, [verify.py](verify.py) forms the world-to-survey transform from each pair of camera poses and maps the two width endpoints. All 480 recovered directions agree with the source key to within 0.000002°. The allowed ±12° range removes both the 180° line ambiguity and the 90° choice of edge family.

The source defines one physical angle per room. Finite, compressed pixels support an estimate within a tolerance. Multiple submissions can pass. We make no claim of recovering an arbitrary real number exactly.

| Measurement in degrees | RMS | Maximum |
| --- | ---: | ---: |
| Fixed limits, inclusive | 0.05000 | 0.10000 |
| Blind answer, 9/10 within the per-room limit | 0.03663 | 0.10191 |
| Reference, macOS | 0.03984 | 0.06400 |
| Reference, Linux Docker | 0.04161 | 0.07238 |
| Linux, even frames only | 0.04064 | 0.06510 |
| Linux, odd frames only | 0.04282 | 0.07816 |
| Linux, worst values across eight six-frame omissions | 0.04339 | 0.08140 |

The parity fits use disjoint images. The omission fits overlap. Each removes the same six consecutive indices from every room. All ten fits pass on each platform. Astra achieved **lower RMS** than the reference. Only B failed the peak rule, by 0.00191321°. The small miss deserves caution when assessing difficulty.

The ten original compressed camera sweeps, dimensions, intrinsics, camera poses and source hashes are linked by the records in `source.json`. The withheld geometry supplied the labels independently of the image estimator.

## Reproduce from this task folder

Run `bash authoring/reproduce.sh` with Python 3, NumPy, OpenCV and Bash. For the pinned environment on Linux, run

```bash
docker build -t vle-mitre environment
docker run --rm --network none --cpus 4 --memory 8g \
  -v "$PWD:/task:ro" vle-mitre bash /task/authoring/reproduce.sh
```

The script works in a temporary directory. The solver reads only the public assets and its own code. The script runs sensitivity tests, brings in the source records, checks the trial hashes, regenerates the task data and runs the shipped grader on both answers. Expect rewards **1** and **0**, in that order. The normal Harbor solver has no access to the reviewer files. The package reproduces the measurements and scoring from the supplied movies. It does not rerender the original scenes.

## What the blind run measures

One fresh Astra 6.3 High session used Codex with local code execution in a network-disabled sandbox (`web_search=0`). It received only the trial prompt and public files, with no feedback from the grader. [Prompt](blind/instruction.md) · [Method summary](blind/method.txt) · [Invocation digests](blind/invocations.tsv). These local hashes support file comparison, not independent provider attestation.

The task was selected after looking at outcomes. Of 33 exploratory designs tested in fresh sessions, 31 passed. Several shared assets. This is one of the two misses. Each design had one recorded submission. Neither this result nor the selection ratio estimates a general model failure rate. The video shows the macOS run. The Linux image gives slightly different measurements with the same verdict.

The original prompt and the shipped prompt use the same inputs, units and scoring thresholds. The Harbor version adds paths and explicit JSON validation rules. The recorded submission is well formed under both.
