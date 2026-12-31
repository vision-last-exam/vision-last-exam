## Task

For the five subsequent passes, estimate the masked trackside radar speed reading (km/h) for the approaching train at file times 12, 17, 22, 27 and 32 seconds, respectively. Do not submit values for the reference shots. Each target is the radar reading at that instant, not the train's route speed limit or its average speed over the shot.

## Inputs

The silent video contains seven independent train approaches. It runs at 60000/1001 frames per second. Each shot contains 300 frames. Use elapsed time from the beginning of the file.

- Input video: `/workspace/input.mp4`

## Requirements

Physical references:
- The nominal track gauge is 1.676 m, measured between the inner faces of the two rails of a single track. This is a transverse distance, not the spacing between sleepers or between tracks.
- The first two shots provide examples with visible radar displays. Reference A shows a GEU-40 at 51 km/h at 2 s. Reference B shows an HGMU-30 at 110 km/h at 7 s. The camera position may differ between shots. The locomotive class is shown at the top of each shot.

## Output Format

- Output file: `/workspace/answer.json`

Write one JSON object with the following structure. Replace each placeholder with a finite non-negative number.

```json
{
  "speeds_kmh": {
    "12": <number>,
    "17": <number>,
    "22": <number>,
    "27": <number>,
    "32": <number>
  }
}
```

## Scoring

All five estimates must be within 5% of their corresponding recorded readings.
