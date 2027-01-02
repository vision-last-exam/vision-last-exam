# trans-hidden-weave-001: provenance, checks and limits

## Source
- NGSIM US-101 (Hollywood Freeway, Los Angeles), 15 June 2005, 08:20-08:35. Eight synchronised roof cameras, 10 fps, 640x480. Raw files `sb-camera7-0820am-0835am.avi` and `sb-camera2-0820am-0835am.avi` from https://data.transportation.gov/d/4qzi-thur, not the "processed" files, which have vehicle numbers drawn on them.
- Truth: `trajectories-0820am-0835am.txt` (https://data.transportation.gov/d/8ect-6jqj), position and lane of every vehicle each 0.1 s over 640 m. The survey team made it with all eight cameras, including the ones hidden here.
- Licence: the record pages say Creative Commons BY-SA. An older metadata PDF in the record still has terms of the former Research Data Exchange portal, which asked users not to redistribute. The current record page is taken as governing.

## Construction (`build.py`)
- Line A is at road coordinate 540 ft (camera 7), line B at 1680 ft (camera 2), 347 m apart. Of all line pairs on a 10 ft grid these give the longest stretch of traffic in which no through vehicle is doubtful: at both lines the surveyed lane agrees with the surveyed position and the middle of the vehicle is at least 1.5 ft from a lane boundary.
- The window is that stretch, with both ends moved into traffic gaps of 1.4 s and 1.7 s. 589 vehicles pass line A in it, 572 of them reach line B in lanes 1 to 5, and 62 of those changed lane. All are used.
- Crossing times are the median of three readings: the survey, the front edge tracked on the video, and the moment the lane becomes occupied at the line. The second closest reading is within 0.15 s of the median for 99 % of crossings. This was needed because the survey alone is off by more than 0.5 s for 4 of 572 vehicles at each line. Two vehicles (791, 798) were off by more than 2 s at line A, and their times were read from the video.
- The tolerance is 0.5 s. The shortest headway between two cars in one lane is 0.84 s, so a neighbour cannot be accepted in place of the right vehicle. One motorcycle rides beside a car at line A (57.1 s); it does not change lane.
- `calib.py` fits image to road coordinates, `front.py` fits the drawn lines to front bumpers. `all_vehicles.json` lists all 572 vehicles.

## Evidence
- All 62 lane changers were compared at both lines by eye with the truth known: each pair is the same vehicle.
- Line crossings found from the video alone agree with the survey one to one, except for low-contrast or touching vehicles, which were checked by eye.
- A model run from the task files alone listed all 62 true lane changers, with every time within 0.2 s of the truth, plus one wrong entry. So the truth can be recovered from the videos.
- `baselines.py` / `baselines.txt`: matching by colour, size and lane order, with perfect detections handed to it and settings chosen on the truth, finds 26 to 29 of the 62.

## Model runs
See `model_runs.json`. Two shorter versions were tried first. With 80 vehicles and 15 changers Claude Opus 5.6 passed (15/15). With 244 vehicles and 33 changers it was marked 30/33, but that was the fault of the truth of that version: two survey times were off and one vehicle was on a lane boundary at line A. All its identifications were right. The line and time rules above were introduced after that run.

## Limits
- The task is close to solved by Claude Opus 5.6: one wrong entry in 63.
- The reference `solve.sh` writes the surveyed answer; it is not an image-based solver.
- The freeway and the data set are well known. The prompt does not name them, and only the trajectory table itself would help.
