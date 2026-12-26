# How this task was made: `comm-knob-drawing-001`

**The video is computer-rendered, not filmed.** This folder contains the answer and is not part of the solver's environment.

| File | Purpose |
| :--- | :--- |
| `plan.py`, `plan.json` | Draws the random five-character answer and the path of the stylus |
| `reference.svg` | The planned drawing |
| `render.py` | Renders the video from the plan |
| `screen.png` | What the covered screen would show, from the knob angles in the video |
| `recover.py` | Recovers the characters from the video alone |
| `recovered.png` | The drawing that `recover.py` reconstructed |

## How the video is built

- One grid unit of drawing is 120 degrees of knob rotation. The knobs have no slack.
- Each hand grips, turns up to about 70 degrees, lets go and grips again. Small random errors are added to every turn.
- On diagonals, both knobs turn together.
- Each knob has one mark: a shallow notch in the knob's own color. It is about 7% darker than its surroundings.
- Among several comfortable grips, the hand takes the one that hides the notch most. It lifts clear between grips.
- The camera drifts slightly, as if handheld.

## Measured on the final render

| Measurement | Left knob | Right knob |
| :--- | ---: | ---: |
| Notch at least half covered, share of frames while that knob turns | 67% | 77% |
| Notch at least half covered, share of all frames | 14% | 36% |
| Longest time the notch is not fully visible | 0.37 s | 0.37 s |
| Fastest rotation, in turns per second | 0.94 | 1.08 |

These come from the renderer's own record of the scene. With one mark, a rotation is unambiguous if the knob turns less than half a turn between sightings. At these speeds and gaps the most it could turn is about 0.4 of a turn, so the full rotation can be counted.

## Is it solvable?

`python3 recover.py ../environment/assets/input.mp4` steadies the camera, masks the hands, finds the notch by its faint contrast, adds up the rotation, and compares each drawn shape with the 21 allowed characters. It reads the character shapes from `plan.py`, but not the plan or the answer. It returns the correct string. The mean error per character is 0.05 to 0.08 grid units, against 0.17 or more for the next-best character.

The script skips frames where a hand is close to the notch, so its own sightings can be further apart than the table shows. This happens while the knob is at rest.

`python3 plan.py --check` confirms that all 21 characters draw different shapes and that the plan matches `tests/gt.json`.

## Blind attempt by a model

One attempt with Claude Sonnet 5.6, given only the video and the prompt, on 2026-12-26: **solved**, after about 20 short scripts. It could run Python with OpenCV. It was told not to look outside its folder, and its log shows no access to the answer, but the machine was not sealed off. This is not a benchmark run.

It combined the notch, seen in the pauses between turns, with the ridges around the rim, which give the rotation within each 12-degree step.

## Known limits

- **A solver that writes code can do it.** The rendered scene is clean enough for precise tracking.

- **The hands are simplified.** They do not reproduce real skin, lighting or finger motion.
- **No person has attempted the task blind.**

## Rebuilding

`render.py` needs `numpy`, `opencv-python-headless` and `ffmpeg`. A different version of any of them may change the file's bytes.
