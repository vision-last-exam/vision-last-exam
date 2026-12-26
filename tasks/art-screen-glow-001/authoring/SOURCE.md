# Screen glow identification and localization

This task pairs two public experiments. The solver sees the silent captures
only. Each question requires both a film title and an offset. The first
question uses the feature clock and the second uses the teaser clock.
No reference film, trailer, title list or feature bank is supplied.

## q1 — light on paper

- [Creator's demonstration](https://www.bilibili.com/video/BV1tcUuz5Emt/),
  by 子时以后. The pinned comment links the
  [actual input](https://eco.tftgamer.com/#share/X_q2NSr5djh1vivYMB_k6p8G0OqxnWiiKTyXZsoG29Y).
  The edited 58-second demonstration contains the answer and is excluded.
- The [published alignment](https://i0.hdslb.com/bfs/new_dyn/048d0df0c5b63ec97aec08e11c29a53e2484174.png)
  and [result](https://i0.hdslb.com/bfs/new_dyn/6c158fbb0aaac7528ae4251d0a7d54392484174.png)
  give *A Chinese Odyssey Part One: Pandora's Box* (1995), starting at
  01:17:32.58 (4,652.58 s). They identify the fourth time jump. The two
  reported endpoints are 35.98 seconds apart, consistent with the capture.
- In the recording, the ten white flashes split into four before
  and six after the two red flashes. The first and last white onsets are
  6.949 seconds apart. The published comparison gives 6.96 s for the fourth
  jump and 4.46 s for the third.
- The timestamp comes from the creator's published
  model alignment. The flash pattern supports the scene, but cannot establish
  an absolute time origin. We have not verified the offset against a separately
  acquired copy of that exact feature cut. Please confirm the edition and
  time anchor before treating this as release-grade ground truth.

## q2 — light on an eggshell

- [Creator's demonstration](https://www.bilibili.com/video/BV1U9ULzwE35/?t=115),
  AI崽崽打工记. The
  [reproduction package](https://github.com/janiezhang52-lab/egg-light-match/tree/eb0557247e753bb45d627d68846874207459c11e)
  identifies `part1.mp4` as the entire 15-second input.
- The source is [Avengers: Doomsday, Teaser – In Theaters December 18](https://www.rottentomatoes.com/m/avengers_doomsday/videos/OeLj7vehNNrq).
  The demonstration places the start of the recording 1.25 s into this
  teaser. Use the film title as the answer.
- A separate check over the author's 1,000 arrays (792 films) found this
  version at sample 15 of a 12 Hz clock. Across 1,279,367 windows it scored
  0.91674, ahead of the best different trailer at 0.60997. This checks the
  published answer in a finite library and does not prove open-world uniqueness.

## Reproduction

Build with access to both public hosts. The first build stage obtains the
same temporary download link as the creator's public share page. SHA-256
and byte counts in `environment/assets/recordings.json` pin each input.
If either source disappears or changes, the build fails closed. The final
stage copies only the two verified MP4s. No source manifest, network client
script or solution is placed in the solver's working directory. Both files
have one H.264 stream, no audio, no subtitles and no visible faces.

To check the source files outside Harbor, from this task directory run

```sh
python3 environment/assets/fetch.py /tmp/glow-inputs
python3 authoring/check_signals.py /tmp/glow-inputs
python3 authoring/test_verifier.py
```

The optional second argument to `check_signals.py` is the path to
[egg-original-1000.zip](https://github.com/janiezhang52-lab/egg-light-match/releases/tag/v1.0).
This check needs NumPy and FFmpeg and reads arrays only. Keep this archive
outside the task. It is excluded from both the build context and evaluation.

The solution is a reference submission, following the convention in
`music-ripple-song-001`. Its score checks the verifier contract. Neither
oracle success nor an unsuccessful pilot proves that a unique film and
absolute timestamp can be inferred from illumination alone.
