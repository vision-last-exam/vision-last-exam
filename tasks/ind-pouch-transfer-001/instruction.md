# Recover five interrupted pouch transfers

A gripper moves a flexible snack pouch from a green mat to a wooden tray. The robot repeats the job five times using the same pouch design. The film buckles under the jaws, tilts in transit and relaxes on the tray. Some creases survive occlusion. Some loud sounds in the room have no visible cause.

Reassemble the **pickup, flight, placement and sound record** of each transfer. Locate the first exposures of the pickup and placement clips on the corresponding microphone record.

## Inputs

`/workspace/bench.mp4` is a silent 288 × 128 video at 30 fps. It consists of three separately shuffled queues of fixed crops. Each clip runs forward in time. Low-variation pixels are held at their temporal median within each clip to suppress background codec noise. There are no title frames or separators. All frame and sample indices start at zero.

| Stage | IDs in file order | Frames in file, inclusive | Frames per clip |
| --- | --- | --- | --- |
| Pickup | P1 through P5 | 0–299 | 60 |
| Placement | D1 through D5 | 300–599 | 60 |
| Flight | F1 through F5 | 600–689 | 18 |

`/workspace/microphone.wav` contains five separately shuffled 10-second sound records, S1 through S5, concatenated without gaps. It is mono 24,000 Hz PCM with exactly 240,000 samples per record. To suppress speech, the original 14–19 kHz band was shifted to 1–6 kHz, preserving timing. Each record covers one whole transfer.

## Locating the clips

For every pickup report two times in **integer milliseconds from the start of its own sound record**. Use the time of frame zero, even if the jaws have not yet touched the material.

- `pickup_ms` is the time of the first pickup exposure.
- `placement_ms` is the time of the first placement exposure.

The camera runs continuously at about 30 frames per second. Local frame j falls about `1000 × j / 30` ms after the start of its clip. The first placement exposure comes about 4.6 to 5.4 seconds after the first pickup exposure. The 18 flight frames are centered in the missing interval between the two clips. All clips are contained in the 10-second record. The gap length varies. No common offset or one-use rule applies to the times.

## Submission

Write `/workspace/answer.json` as a regular UTF-8 JSON file of at most 65,536 bytes. The example shows the structure of one record. Replace the placeholders and supply all five pickup IDs.

```json
{
  "cycles": {
    "<pickup ID>": {
      "flight": "<flight ID>",
      "place": "<placement ID>",
      "sound": "<sound ID>",
      "pickup_ms": <integer>,
      "placement_ms": <integer>
    }
  }
}
```

Use each pickup, flight, placement and sound ID exactly once. Use exactly the fields shown with case-sensitive keys and IDs. Both times must be JSON integers in 0–8000 ms inclusive. Duplicate, missing, extra or whitespace-padded keys, booleans, floats, nonstandard constants and malformed answers score 0.

Reward is 1 only if all five transfers have the correct flight, placement and sound IDs, and each of the ten times is within **70 ms inclusive** of the source exposure time on its sound record. Times are compared without rounding the reference. Otherwise the reward is 0.
