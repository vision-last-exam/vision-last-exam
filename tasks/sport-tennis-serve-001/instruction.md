## Task

Using the server's body mechanics, racket-face angle, initial launch trajectory, and the synchronized acoustic strike signature (which encodes impact speed and flat vs. slice/kick spin), predict the **exact pixel coordinates `[x, y]`** (`0 <= x < 1920`, `0 <= y < 980`, origin at top-left, `x` rightward, `y` downward) on the `1920×980` video frame where the tennis ball **first bounces on the far court** for each of the 8 serves.

## Inputs

The video `/workspace/input.mp4` (`1920×980`, `30 fps`, with native `48 kHz` indoor court audio, zero background music or commentary) contains 8 consecutive real indoor tennis serves (`Serve 1` through `Serve 8`) filmed from a fixed rear-baseline camera.

- Input video (with audio): `/workspace/input.mp4`

## Requirements

Each serve is preceded by a `0.7 s` silent title card (`Serve 1`..`Serve 8`) followed by `1.5 s` of real serve footage (showing the server's ball toss, trophy position, racket swing, racket-ball contact with full native strike audio, and only ~3 frames of initial post-impact flight). **Every clip is truncated early — BEFORE the ball descends and bounces on the far side of the court.**

## Output Format

- Output file: `/workspace/answer.json`

Write `/workspace/answer.json` with this exact JSON schema:

```json
{
  "serves": {
    "serve_1": [x, y],
    "serve_2": [x, y],
    "serve_3": [x, y],
    "serve_4": [x, y],
    "serve_5": [x, y],
    "serve_6": [x, y],
    "serve_7": [x, y],
    "serve_8": [x, y]
  }
}
```

## Scoring

All eight serves must pass. For each serve the Euclidean distance between the predicted and reference bounce points must be at most 40 pixels in the supplied frame.
