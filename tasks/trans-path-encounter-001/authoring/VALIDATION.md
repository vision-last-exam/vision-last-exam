# Reproducing the bearing-only traffic benchmark

This is a successive prototype of a single task using eight previously selected traffic windows. Each snapshot now requires associating three simultaneous bearing measurements per visible participant. The active posts, display orientation, visibility masks and chronology are authored for this reconstruction. Coordinates are measured. Use a clean agent context when comparing versions.

The data come from [UCI 536](https://doi.org/10.24432/C5189C), *Pedestrians in Traffic* (2019), [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Keep the source table, generation code, traces, reference answers and verification scripts outside the agent workspace. Agents receive only the task instructions and the silent traffic.mp4 input.

## Run the media-only solution

Run from this authoring directory. The development environment used Python 3.9.6, NumPy 2.0.2 and OpenCV 4.13.0. The pinned task environment uses Python 3.11 and OpenCV 4.12.0.

- `python3 ../solution/solve.py ../environment/assets` decodes the MP4 and prints the result as JSON. The solver classifies visible post shapes and fits directions from the radial strokes. It searches one-to-one assignments across three stations, minimizing squared perpendicular distances to unit-normalized bearing lines. A separate search jointly optimizes chronology, orientation and identity. Nonnegative future costs permit pruning by a running cost bound. The initial bound doubles until a feasible result exists. The solver uses no answer file, source data, recorded poses, random seeds or generator.
- `python3 cadence_check.py` solves the video four times, using one fixed offset at a time within the four-frame display hold.
- `python3 control.py` checks the decoded result, then repeats the complete inference after perturbing each stroke independently along the tangent at its midpoint. Uniform perturbations have half-widths of 0.5 and 1 pixel. Each level has 25 trials with one continuous random stream seeded at 831.
- `python3 shortcuts.py` compares centroid and Chamfer baselines using nearest neighbors or a shortest open path. It also tests greedy association by immediate cost. All five baselines are given the actual first and last snapshot IDs.

## Verify the answer from original records

Obtain the [public CSV](https://archive.ics.uci.edu/static/public/536/data.csv) as `motion.csv` in this directory. The development and public files have identical parsed fields and two accepted byte hashes in ground.py. These checks require the source data along with records.csv, views.json and visible.json.

- `python3 certify.py` runs a standalone integer check of the source positions, visibility schedule and identity assignments. Each track's displacement spans one or two time steps. Centering in doubled position units and using doubled velocities makes every cost comparison integral. The search examines all valid prefixes with cost at most 1.22 times the true cost. Each scene admits exactly one complete assignment in that range. The script also verifies initial and final horizontal order and all 32 answers about path, encounter, precedence and reacquisition from exact source coordinates.
- `python3 bearing_check.py` checks decoded post sites and bearings against the original positions, every correct and mixed line triplet, and ambiguity if one of the three stations is omitted. For two stations, a pairing is counted only if every ray intersection lies forward of each station inside the map and pink strokes correspond.
- `python3 tracking_check.py` compares every visible decoded position and identity against the centered source sequence. It also checks that no second full solution lies within 122% of the pixel optimum, verifies the chronology and exit order against the key, and reports the best and second-best grouping residuals.

The `.log` files contain the checks from the candidate bitstream. Definitions, selected records and principal results are in `SOURCE.md`.

## Regenerate

Use a fresh copy. Running `python3 generate.py` overwrites records.csv, visible.json, views.json, ready/input/traffic.mp4 and ready/answer.json. It imports ground.py, design.py, optimize.py, experiment.py, choose.py and select_sites.py. OpenCV must have an AVC encoder. Encoded bytes can vary across builds, so rerun the checks on a replacement video.

The chosen source windows and visibility seeds are fixed in choose.py and select_sites.py. Pilot searches are optional. Visibility schedules were selected for clear response margins and ambiguity under local heuristics. Station selection evaluates angular separation, conditioning of the true three-line fits and a lower bound on the residual of mixed triplets. Three distinct active posts are selected for each snapshot from a 24-site ring and assigned to panel shapes. The random stream uses seed 7120 plus the one-based scene number. Endpoint axes are adjusted to separate horizontal orders. The first view of scenes 2 and 6 also receives a half-turn, including all three active posts, to vary the label distribution. The timestamp-to-display permutation is independent of the station selection and is recorded in SOURCE.md.

## Scoring controls

The verifier accepts regular UTF-8 JSON files up to 4 MiB. Key order does not affect results. Array order, value types and case are significant. Duplicate, extra and missing keys fail. Run `python3 authoring/regression.py` at the task root to exercise these rules. A record or field count helps diagnose a failure and never awards partial credit.

AI tools assisted with design and programming. The included generator, scoring tests and evidence are provided for independent review.
