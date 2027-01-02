A marmoset reaches for food while an ordinary camera and an X-ray camera record it at the same time from different directions. Small metal beads implanted in its arm are visible only in the X-ray images.

**Test material** in `/workspace/`:

- `clip_A.mp4`, `clip_B.mp4`, `clip_C.mp4`: three silent recordings from the ordinary camera.
- `still_01.jpg` … `still_12.jpg`: twelve X-ray images. Each was taken during one of the three clips. A clip can have any number of stills.

**Calibration material** in `/workspace/calibration/`: four other recordings (`cal_1` … `cal_4`) of the same animal with the same fixed cameras.

- `cal_N_video.mp4`, `cal_N_xray.mp4`: the ordinary video and the full X-ray movie.
- `sync.json`: the clock relation, `xray_frame = offset + rate * video_frame`.

All videos were recorded at about 200 frames per second and are stored for playback at 50, so they appear four times slower than real time. Use frame numbers, not seconds. Frame numbers start at 0.

For every still, find the clip it belongs to and the video frame recorded at the same instant.

Write `/workspace/answer.json` with exactly these twelve keys (the values below are placeholders):

```json
{
  "still_01": {"clip": "clip_A", "frame": 0},
  "still_02": {"clip": "clip_A", "frame": 0},
  "still_03": {"clip": "clip_A", "frame": 0},
  "still_04": {"clip": "clip_A", "frame": 0},
  "still_05": {"clip": "clip_A", "frame": 0},
  "still_06": {"clip": "clip_A", "frame": 0},
  "still_07": {"clip": "clip_A", "frame": 0},
  "still_08": {"clip": "clip_A", "frame": 0},
  "still_09": {"clip": "clip_A", "frame": 0},
  "still_10": {"clip": "clip_A", "frame": 0},
  "still_11": {"clip": "clip_A", "frame": 0},
  "still_12": {"clip": "clip_A", "frame": 0}
}
```

`frame` is a number. The answer passes only if all twelve clips are correct and every frame is within 8 video frames of the true instant. Eight frames are 0.04 s of real time, or 0.16 s of playback.
