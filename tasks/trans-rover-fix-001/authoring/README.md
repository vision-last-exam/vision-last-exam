# trans-rover-fix-001

## Sources
- Ground views: Mars 2020 Perseverance left Navcam frames from NASA's public raw image service, with their published camera models and rover attitude.
- Orbital image and terrain model: USGS Astrogeology HiRISE mosaics made for Mars 2020 landing navigation (25 cm and 1 m).
- Ground truth: NASA's `M20_waypoints.json`, the mission's own end-of-drive positions. No position was estimated by the task author or by a model.

`sources.json` lists every frame and position. `build.py` rebuilds all 13 images and `gt.json`; a clean run gave byte-identical files. Its header states how the stops were chosen.

## Evidence that the answer is in the images
`correlate.py` projects each panorama onto the terrain and compares it with the map (`correlate.txt`). Within 8 m of the surveyed point, the match peaks 0.7 to 2.5 m away for ten stops, 4.1 m for stop_07 and 7.4 m for stop_02. This is independent support for the survey positions and for the 10 m tolerance. stop_02 and stop_07 have weak peaks, so their support is mainly the model run below.
Searching the whole map with the same score finds only one stop of twelve. The script also uses a terrain model that solvers do not receive.

## Model runs
One run each, in Docker on an internal network whose proxy allowed only the model provider's API. Code execution was on and web search was off. Answers are in `model_runs.json`.

| Model | Within 10 m | Largest error | Reward |
|---|---|---|---|
| GPT-6.3 Astra, xhigh | 12/12 | 6.7 m | 1 |
| Claude Opus 5.6, high | 11/12 | 18.7 m (stop_10) | 0 |
| GPT-6.1 Sol, high | 0/12 | 132.9 m | 0 |

After these runs the prompt gained two clarifications: the exact key and number format, and that the 10 m limit is inclusive and straight-line. The images and ground truth did not change.

## Known limits
- Panoramas are joined from frames that NASA stretched one by one, so brightness steps remain.
- Some stops lack frames of the ground nearest the rover. Black pixels mark every missing area.
- The oracle writes the surveyed positions. It is not an image-based solver.
