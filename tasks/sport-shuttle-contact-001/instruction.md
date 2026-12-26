Find every ground contact of the tracked badminton shuttlecock in each of
`/workspace/A.png` through `/workspace/L.png`. Count a new contact after a
bounce, not every frame of a sustained contact. A racket strike is not a
ground contact. Report only events in the supplied windows.

Each grayscale image is a lossless sheet of 108 consecutive upright crops
from one flight, with 9 rows and 12 columns of 136 x 136 pixels, no gaps.
Read left to right, then top to bottom. Frame indices are local to each
sheet: `12 * row + column`, starting at 0 and ending at 107. Capture rates
in frames per second are listed in `/workspace/fps.json`.

Write `/workspace/answer.json` as one UTF-8 JSON object with exactly the
12 uppercase keys A through L. Each value must be a strictly increasing
array of integer frame indices in [0, 107], one per contact, or `[]` for
no contact. Use integer literals, not floats, strings or booleans. Duplicate
keys are invalid.

The score is 1 only if every sheet has the correct event count and each
reported index differs from the corresponding annotated index in time order
by at most one frame (inclusive). Otherwise the score is 0.
