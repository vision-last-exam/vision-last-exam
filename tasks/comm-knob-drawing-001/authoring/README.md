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
- The hands cover the marks while gripping. They lift clear between grips.

## Measured on the final render

| Measurement | Left knob | Right knob |
| :--- | ---: | ---: |
| Share of frames with the mark at least half covered | 13% | 35% |
| Longest time between full sightings of the mark, as detected in the video | 0.37 s | 0.37 s |
| Fastest rotation, in turns per second | 0.98 | 1.08 |

With one mark, a rotation is unambiguous if the knob turns less than half a turn between sightings. At these speeds and gaps the most it could turn is about 0.4 of a turn, so the full rotation can be counted.

## Is it solvable?

`python3 recover.py ../environment/assets/input.mp4` finds the marks by color, adds up the rotation, and compares each drawn shape with the 21 allowed characters. It reads the character shapes from `plan.py`, but not the plan or the answer. It returns the correct string. The mean error per character is 0.05 to 0.06 grid units, against 0.18 or more for the next-best character.

`python3 plan.py --check` confirms that all 21 characters draw different shapes and that the plan matches `tests/gt.json`.

## Known limits

- **It may be too easy for a solver that writes code.** The marks are bright red, so simple color tracking is enough for `recover.py`.
- **The hands are simplified.** They do not reproduce real skin, lighting or finger motion.
- **Not tested yet:** no person or model has attempted the task blind.

## Rebuilding

`render.py` needs `numpy`, `opencv-python-headless` and `ffmpeg`. A different version of any of them may change the file's bytes.
