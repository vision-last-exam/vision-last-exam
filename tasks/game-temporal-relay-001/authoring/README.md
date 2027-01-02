# Two silent outages · Fewer orientation references

## Source and frozen design

[Original sequence](https://webshare.cvg.cit.tum.de/g/rgbd/dataset/freiburg1/rgbd_dataset_freiburg1_desk2.tgz) · [Original silent AVI](https://webshare.cvg.cit.tum.de/g/rgbd/dataset/freiburg1/rgbd_dataset_freiburg1_desk2-rgb.avi) · [Attribution](../NOTICE)

The same 640-frame TUM freiburg1_desk2 RGB recording is used throughout. The optical motion-capture system measures the camera trajectory independently of the RGB feature tracks used here. The world is metric. We simulate the locations, rotating tips and exchange protocol. There are no real communication devices in the scene. The movie is unchanged, including its 30 fps container rate. Use acquisition timestamps for synchronization.

We wrote the [development protocol](protocol.md) before testing this schedule, then chose the first qualifying layout and draw of the full Python enumeration in [schedule.py](schedule.py). It reads only rgb.txt and mocap.txt. This is an independent schedule on a familiar scene, not a new dataset or external preregistration. The earlier layout used a pilot tracker's recoverability when screening frames. That dependency is removed. One exploratory acceleration of the enumeration skipped eligible cases. We discarded it and used the full search, which yielded seed 3912032 and zero-based draw 630. No frames were replaced after testing. The frozen [schedule](schedule.json) has SHA-256 `9aa197c76bce8cd9e6d3a0170f1e034a275739fb65e8bea10d015b5dcc21cbac`.

The old public geometry gave 12 complete poses and 12 registered depth images. We now expose only centre telemetry for frames 0–638 and camera-to-world rotations at four non-pulse frames (15, 178, 393, 627), evenly subsampled by ordinal position from the old surveys. Position samples use linear interpolation of the measured translations. Each pulse orientation comes from quaternion SLERP at that RGB timestamp. The last frame is outside the motion-capture span. Centres inside gaps are interpolated, and no pulse is enclosed by a measurement gap above 20 ms within timestamp precision.

## Reviewer control

[Review](https://github.com/vision-last-exam/vision-last-exam/pull/391#pullrequestreview-6572674580) · [Old task](https://github.com/Gdw040199/vision-last-exam/tree/c6aa0b6d98ba102c4c08d624b0c405f59c08a8ee/tasks/game-temporal-relay-001)

[reviewer.py](reviewer.py) implements our reading of the reviewer's description. From each of the old surveys, take up to 800 valid-depth corners with quality 0.01, spacing 8 px, one-way pyramidal LK for up to 59 frames in either direction, then keep the largest-inlier PnP-RANSAC result. The same old RGB-D surveys and the same outage optimizer were used for both schedules.

| LK window | Old schedule | New schedule with old survey information |
|---|---|---|
| 15 | 104/104, reward 1 | 104/104, reward 1 |
| 21 | 104/104, reward 1 | 103/104, reward 0 (pulse 60) |
| 29 | 104/104, reward 1 | 104/104, reward 1 |

That control still passes twice on the new schedule. Its depth back-projection cannot be used in the submitted setting, so we separately tested RGB-only methods using the new telemetry.

## Current input-only methods

| Method | Correct links out of 104 | Correct counts out of 44 | Reward |
|---|---:|---:|---:|
| First rotation held fixed | 11 | 17 | 0 |
| Nearest rotation survey | 18 | 14 | 0 |
| SLERP between surveys | 22 | 17 | 0 |
| Bearing rotation chain, windows 15 / 21 / 29 | 29 / 29 / 29 | 16 / 16 / 16 | 0 / 0 / 0 |
| Essential matrix chain, same windows | 62 / 76 / 89 | 18 / 21 / 28 | 0 / 0 / 0 |
| Joint reconstruction, same windows | 104 / 104 / 104 | 44 / 44 / 44 | 1 / 1 / 1 |

All reduced estimators were given the actual centre sequence. The two chains include corrections at the four known rotations. Neither chain recovered the outage solution. With only the twelve original centre samples and no orientations, an exploratory reconstruction missed 73 contacts. We provided more centre observations and four rotation anchors to keep the inverse problem recoverable. The observation design and solver evolved together. No generalization claim is made beyond this recording.

The oracle follows features through adjacent images and rejects poor forward/backward matches. Calibrated two-view motion initializes the rotations. It then optimizes the rotations, camera centres and unknown static points together, using robust angular residuals and strong sensor priors. It eliminates the point blocks before solving for camera updates. The final nearest-cache step uses the supplied centres exactly. The primary 21-pixel run had median/max orientation errors of 1.51° and 3.51° against the independent poses. Its recovered links were all correct. This is a numerical reconstruction. We do not assert that a monocular fit has a mathematically unique continuous optimum.

## Discrete uniqueness and witness

The smallest tip-to-bisector distance across all 208 tips is 60.27 mm. A 20 mm centre perturbation together with a one-degree rotation shifts a tip by at most 20 mm + 2 max‖tip‖ sin(0.5°) = 36.80 mm. This sufficient bound concerns perturbations of the measured reference. It is separate from the observed image errors. At ±10 and ±20 ms uniform timing offsets all 104 links also stay unchanged.

An independent set replay examines all 5,356 pairs. Of 2,351 eligible pairs only two lose any deliveries. Pulses 67 and 88 cost nine memberships, while 67 and 89 cost one. The two canceled links touch four different caches and all 44 distinct links survive. There are 457 intact memberships across 44 caches, 27 of which participate in at least one exchange.

Record 41 can reach cache 24 via 41 → 20 → 30 → 24 at pulses 59, 77 and 88. If 88 is canceled it instead travels 41 → 20 → 8 → 36 → 32 → 24 at pulses 59, 64, 67, 76 and 89. Both paths disappear under joint cancellation. The full replay checks that no other temporal path restores this membership, even though static connectivity is unchanged.

## Reproduction

Run from the task directory. The local development environment used Python 3.12, OpenCV 4.13, NumPy 2.4.6 and SciPy 1.17.1. The pinned Harbor environment is specified separately in the Dockerfile. The original full search used the development environment. Use the frozen schedule for cross-version reproduction.

```sh
python3 authoring/build.py
python3 authoring/check.py
python3 authoring/test_grader.py
python3 authoring/baselines.py
python3 authoring/trial/replay.py
# Optional, rerun the full selection process from the recorded sensor data
python3 authoring/schedule.py
# Optional, requires the old task directory with its depth and authoring files
python3 authoring/reviewer.py /path/to/old/game-temporal-relay-001
```

The [new trial](trial/trial.json) has separate inputs and scoring from the [previous runs](https://github.com/Gdw040199/vision-last-exam/tree/c6aa0b6d98ba102c4c08d624b0c405f59c08a8ee/tasks/game-temporal-relay-001/authoring/trials). The earlier Opus interruption produced no answer and is excluded from reasoning-failure evidence.
