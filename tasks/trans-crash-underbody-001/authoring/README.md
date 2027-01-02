# trans-crash-underbody-001

## Sources and truth
Films of the NHTSA Vehicle Crash Test Database (US Government, public domain). Each pair is two cameras of the same numbered test, so the truth is the test record, not a judgement. `sources.json` lists the 27 tests and film URLs. `build.py` states the selection rule and rebuilds all 108 pictures and `gt.json`; two runs gave identical files.

Camera panels (frame number, time) were cut off. Taped labels with test number, model and date were covered (`masks.py`). Pit pictures are grey so that body paint and lamp colour do not give the pair away. Three tests were filmed with the car going left in the pit; those pictures are turned by 180 degrees.

## Why the answer is in the pictures
1. The side picture gives wheelbase, both overhangs, body type and often the model. The pit pictures give front bumper shape and overhang, engine and gearbox layout, drive shafts, frame or unibody, fuel tank, exhaust, spare wheel, and often the rear axle and rear bumper.
2. Layout separates groups: solid front axle (two F-250s), ladder frame (Titan, Frontier, Armada, Expedition), flat battery floor (two Teslas), rear engine (Smart), boxer engine (three Subarus), longitudinal and transverse engines.
3. Inside a group, lengths and single parts decide. Each car is used once, so every decision limits the others.

There is no scripted image-based solver and no single complete blind solution. The evidence is this: three model runs without access to the truth got 20, 25 and 22 of 27, and 26 of the 27 underbodies were matched correctly in at least one of them (23 in two or more). The one that never was, `under_04`, follows by elimination once the rest are right. The author checked it with the truth known: `under_04_rear` shows a rear bumper close behind a spare-wheel well pressed into the boot floor, as in the sedan `car_05`, while `under_03_rear` shows a wheel hung under the floor behind the rear axle, as in the three-row SUV `car_15`.

## Shortcuts
`baselines.py` / `baselines.txt`: file size, brightness and sunlight rank matching give 0 to 2 of 27 correct (chance is 1). Random guessing passes with probability 1/27!.

## Model runs
| Run | Model | Correct | Minutes | Reward |
|---|---|---|---|---|
| crash_u1_opus (earlier crop) | Claude Opus 5.6, high | 20/27 | 8.2 | 0 |
| crash_u2_opus (current framing, before the last label was covered) | Claude Opus 5.6, high | 25/27 | 5.8 | 0 |
| crash_u3_opus (submitted files) | Claude Opus 5.6, high | 22/27 | 17.1 | 0 |
| crash_son55_1 (submitted files) | Claude Sonnet 5.5, high | 7/27 | 14.9 | 0 |

Opus errs inside look-alike families: the three Subarus in every run, and transverse-engine cars or the two Teslas in some. Details in `model_runs.json`.

## Known limits
- Opus 5.6 is at 74 to 93 percent per item. The best run is two items short.
- Knowing car models helps a lot. In run 2 the model also used sun or overcast light at the wall for one pair.
- 17 rear pit films are wide and 10 are nearly square. This follows the test date. Nothing in the side pictures states the date, but a solver that recognises model years could use it weakly.
- The oracle writes the true pairs. It is not an image-based solver.
