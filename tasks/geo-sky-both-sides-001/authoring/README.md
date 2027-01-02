# geo-sky-both-sides-001: provenance, checks and limits

## Source and truth
- Sky: ASI-16 all-sky imager on the roof of the Solar Radiation Research Laboratory, Golden, Colorado, frame of 10:40 local standard time.
- Satellite: Landsat 8/9 surface reflectance around the camera. The pass is 138 to 223 s before or after the photograph.
- Truth: both pictures of a pair have the same date in two independent archives. Nothing was judged by eye.

## Selection rule (`build.py`)
All Landsat 8/9 passes of May to September, 2018 to 2026 (253 dates), for which
1. the picture has no swath edge,
2. the Landsat cloud flag covers 25 to 80 % of the 16 km x 16 km around the camera, and 10 to 80 % of it is brighter than 0.4 in the red band, so that there are clouds dense enough to see from above,
3. the sky archive has a 10:40 frame.
38 dates meet 1 and 2; 28 of them have the frame. All 28 are used. The brightness condition was added after the author saw that days with only thin cirrus show almost nothing from above, and before any model run. Months are limited so that snow, vegetation and sun height say little.

## Baselines (`baselines.py`, on the task files)
See `baselines.txt`. The first one unwraps the fisheye onto a level cloud deck at eight heights, correlates with each satellite picture within 4 km of the centre and assigns one to one.

## Model runs (`model_runs.json`)
| Files | Model | Correct | Minutes | Reward |
|---|---|---|---|---|
| satellite pictures 30 km wide, some with a black swath edge | Claude Opus 5.6, high | 28/28 | 4.1 | 1 |
| submitted (24 km, no swath edge) | Claude Opus 5.6, high | 26/28 | 18.1 | 0 |
| submitted | Claude Sonnet 5.5, high | 21/28 | 9.4 | 0 |

In the first run the model noticed that the black edges told which passes came before and which after the photograph, so the edges were removed. In the second run it swapped `sky_12` and `sky_18`. The author checked that pair on the submitted files with the truth known: `sky_12` has thick separate cells with dark bases, clear sky to the north-east and a lone cloud to the east, as in `sat_05`; `sky_18` is a thin broken sheet with a clear edge to the east, as in `sat_24`.

## Limits
- Opus 5.6 is close to solving the task, and did solve the first version. No blind run has solved the submitted files completely.
- The reference `solve.sh` writes the key; it is not an image-based solver.
- The sun is in the sky photographs and cloud shadows are in the satellite pictures, so sun direction is a weak legitimate cue.
- Clouds change during the two to four minutes between the pictures, and satellite pictures show cloud tops while photographs show their undersides.
- The camera site and city can be recognised. That does not help with the pairing.
