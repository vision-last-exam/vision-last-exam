# Blind evaluation

## Protocol

Six independent Codex sessions received only the final `instruction.md`, `receiver.mp4` and `calibration.mp4` as task data. File comparisons confirmed identical inputs. Each session began without the authoring conversation, had up to 30 minutes, could use code and frame inspection, and returned one prediction before receiving any score. Web search and external data were prohibited (`web_search = 0`). All sessions reported local-only analysis. This was a software-level blind test in separate working directories on a shared machine, without a network-isolated container.

The first three runs used the default Codex model, identified in-session as GPT-6. No more specific build was exposed. The second group explicitly selected `gpt-6.1-terra` in the launcher. Some sessions reported only the family name. These are observed attempts on one recording. The numbers do not estimate population accuracy or establish a human ceiling.

## Results on the submitted files

| Run | Direction | Timing within ±2 | All local tests | Joint relative error | Reward | Failed local IDs |
| --- | ---: | ---: | ---: | ---: | ---: | --- |
| [GPT-6 A](trials/gpt6-a.json) | 16/16 | 16/16 | 16/16 | 17.77% | 1 | None |
| [GPT-6 B](trials/gpt6-b.json) | 16/16 | 16/16 | 16/16 | 18.01% | 1 | None |
| [GPT-6 C](trials/gpt6-c.json) | 16/16 | 16/16 | 16/16 | 17.14% | 1 | None |
| [Terra A](trials/terra-a.json) | 13/16 | 16/16 | 13/16 | 54.23% | 0 | 03, 06, 11 |
| [Terra B](trials/terra-b.json) | 13/16 | 16/16 | 13/16 | 45.92% | 0 | 03, 07, 11 |
| [Terra C](trials/terra-c.json) | 15/16 | 16/16 | 12/16 | 46.67% | 0 | 07, 08, 11, 14 |

Every submission parsed. Each includes 768 waveform values. The Terra A and B misses reversed the inferred direction and exceeded the local waveform limit. Terra C reversed 11 and also missed the waveform bound on 07, 08 and 14 with the right direction. All three exceeded the global 40% bound. All six runs placed all crossings within the time tolerance. Thus timestamp detection alone is much easier than reconstruction of the separate light losses.

In the successful runs, inspection of the shoulder reflection helped disambiguate direction. Solvers modeled the moving occluder and the lit contour, combining a fit to the visible signal with calibration templates or simulated occlusion. Terra's simpler transfer estimates confused the two lobes on weak or moving-arm passes. The default model's three full passes are a real saturation concern. The reason to consider the task is the separation of two measured waveforms from nonoverlapping pixels and the difference in observed results under the same code-enabled protocol.

## Recheck

Run `python3 authoring/replay.py` from the task folder. It grades the locked JSON files through the unmodified shell entry point. Each text file alongside a prediction records the solver's own notes. Names of scratch scripts in those notes refer to the original sessions. The trial archive preserves the predictions and notes for scoring. The exploratory code stays in the local scratch directories. Use `solution/decode.py` for the separate, fully executable reference.

`python3 authoring/controls.py` checks the prompt and container controls, a shared-trace ablation and nine independent-frame regressors. All receive zero reward, including the tests given the reference direction and time estimates. The best joint error of the framewise regressors is about 65.8%. The two-zone fit gives 24.38%. Repeating the calibration fit with any one reference omitted still passed all 16 queries, with joint errors between 23.5% and 25.3%.

## Development history

An earlier direction-and-time-only pilot obtained 16/16 using cabinet color asymmetry. Three further trials on a wider view including that cabinet obtained 16/16 each with the two-zone requirement. The final view removes the cabinet and retains the moving shoulder and chassis. All 16 test passages and all four calibrations were retained, with unchanged direction and time labels. The two-zone error budgets stayed fixed when the field of view changed. Pilot results are separate from the six final runs.

## Flagship xhigh airgapped recheck

A fresh `GPT-6.3 Astra` run at `xhigh` used only the two submitted videos in an airgapped container with mediated shell/image tools. Web search, MCP, host files, browsers, memory, skills and other built-in tools were disabled; only a mediated shell and image viewer were available. It ran for 776.19 seconds, made 145 shell calls and 6 image inspections, then timed out before writing `answer.json`. There was no score or partial prediction, so this is recorded as a frontier failure rather than a pass. The exact isolation manifest and input hashes are in `authoring/xhigh_eval.md`.
