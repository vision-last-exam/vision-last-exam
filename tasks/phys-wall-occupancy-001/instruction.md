## Task

In /workspace/input.mp4, the marker below the wall shows the hidden walker’s horizontal position for frames 1–250. For each successive 60-frame block from frame 251 onward, report how many frames the walker is at or right of the midpoint. Frame numbers start at 1.

## Inputs

Video: `/workspace/input.mp4`

## Requirements

Report the eight counts in chronological order.

## Output Format

Write /workspace/answer.json as `{"counts": [<int>, ...]}`.

Give eight integer counts from 0 to 60 in chronological order.

## Scoring

All eight must be within 5 frames of their respective references.
