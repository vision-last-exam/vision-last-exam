## Task

**Match and calibrate ten spatial recordings**

Match each silent video to a different WAV from the same recording and find where the video starts in that WAV. Recover the camera window for each video and the 3D microphone orientation for each room. For each match, report the first bell onset and the directions of both the bell and the concurrent fan in the **room panorama frame**, including the source outside the video frame.

## Inputs

### Recordings

Use the files in `/workspace/assets/`:

- `video_01.mp4` through `video_10.mp4`: silent, 320 × 192 pixels, 90 frames each at 29.97 fps.
- `audio_01.wav` through `audio_16.wav`: 4.5 seconds each, 24 kHz, 16-bit PCM, four-channel first-order Ambisonics (FOA). The audio and video filenames are numbered independently. Six WAVs have no matching video.
- `room_1_ref.png` and `room_2_ref.png`: unmirrored, full-width horizontal strips from the two room panoramas. Each strip starts at panorama column 0 and row `ref_y0` for that room in `room_calibration.json`. The strips show separate moments; objects may have moved between recordings.

During concurrent bell and fan activity, one of these two sources is in the video window. The other is off-screen: its tracked center is at least 25° beyond a horizontal or vertical boundary in panorama coordinates. The visible center of an object need not coincide with its tracked sound source. Other sounds may overlap the targets.

## Requirements

### Timing and source directions

Both times are in seconds from the **start of the matched WAV**:

- `audio_offset_sec` is the time of video frame 0, in `[0.20, 1.40]`. Frame `k` occurs at `audio_offset_sec + k / 29.97`.
- `bell_onset_sec` is the start of the first 100 ms annotation tick with bell activity, in `[0, 4.5)`. It is not necessarily the loudest ring or the first visible motion.

For each of `bell` and `fan`, report the direction of the mean of that source's optically tracked unit vectors over all 100 ms ticks in the **entire matched WAV** when both sources are active. Directions point toward the source. The panorama axes are +X forward, +Y left and +Z up. Azimuth increases from +X toward +Y; elevation is positive above the horizontal. Report `azimuth_deg` in `(−180, 180]` (use +180 at the seam) and `elevation_deg` in `[−90, 90]`.

### Camera window

Each room has a 1920 × 960 equirectangular panorama. Coordinates start at the upper-left edge, increase rightward and downward, and wrap horizontally every 1920 pixels. Panorama pixel `(i, j)` has center `(i + 0.5, j + 0.5)`. At panorama coordinates `(x, y)`, azimuth is `180 − 360x/1920` and elevation is `90 − 180y/960`, in degrees.

Each video uses one fixed rectangular window, rescaled equally on both axes and optionally mirrored left to right **after** rescaling. Report:

- `scale_factor` = `s`, the number of video pixels per panorama pixel, in `[0.78, 1.26]`. The window spans `320/s` by `192/s` panorama pixels.
- `crop_x0` and `crop_y0`, the upper-left edge of the unmirrored window in the **full panorama**, not the reference strip. Require `0 ≤ crop_x0 < 1920` and `0 ≤ crop_y0 ≤ 960 − 192/s` using the submitted scale. The center of pixel `(u, v)` in the unmirrored video maps to `(crop_x0 + (u + 0.5)/s, crop_y0 + (v + 0.5)/s)` in the panorama.
- `video_hflipped`, a JSON boolean that is `true` if the delivered video was mirrored.

### Microphone orientation

The WAV channel order is ACN/SN3D `[W, Y_obs, Z_obs, X_obs]`. Each room has one fixed, unknown proper 3D rotation `R`, shared by all recordings in that room. Report `R` under `room_mic_rotation_matrix` as an array of three rows of three numbers each. It maps **microphone to panorama** coordinates, with Cartesian components in **X, Y, Z** order and vectors treated as columns:

```text
[X, Y, Z]ᵀ = R [X_obs, Y_obs, Z_obs]ᵀ
```

This relation applies to the first-order components before dither and PCM requantization. The omnidirectional channel `W` is unchanged.

## Output Format

Write one UTF-8 JSON object to `/workspace/answer.json` as a regular file, not a symlink, at most 1 MiB (1,048,576 bytes). Replace the placeholders below. Include both rooms and **all ten** video basenames, each with exactly the fields shown. Use distinct WAV basenames and omit unused WAVs. Do not include extra, blank, duplicate or whitespace-padded keys. All numbers must be finite JSON numbers, not strings or booleans.

```text
{
  "room_mic_rotation_matrix": {
    "room_1": <3-by-3 array of numbers>,
    "room_2": <3-by-3 array of numbers>
  },
  "videos": {
    "video_<NN>.mp4": {
      "audio": "audio_<MM>.wav",
      "audio_offset_sec": <number>,
      "room_id": "<room_1 or room_2>",
      "video_hflipped": <boolean>,
      "scale_factor": <number>,
      "crop_x0": <number>,
      "crop_y0": <number>,
      "bell_onset_sec": <number>,
      "bell": {"azimuth_deg": <number>, "elevation_deg": <number>},
      "fan": {"azimuth_deg": <number>, "elevation_deg": <number>}
    }
  }
}
```

## Scoring

Reward is **1 only if every requirement passes**, otherwise 0. Error limits are inclusive and apply separately to every item, not to averages.

| Per-video check | Maximum error |
| --- | --- |
| WAV basename, room ID and mirror flag | Exact match for all three |
| Video start in WAV | 0.08 s |
| Bell onset in WAV | 0.15 s |
| Scale factor | 0.025 absolute error |
| Crop origin | 4 panorama pixels on each axis, using the shorter wrapped distance horizontally |
| Bell and fan directions | 10° great-circle separation from the tracked direction for each source, all 20 directions |

For **each room**, every matrix entry must lie in `[−1.001, 1.001]`, `det(R) > 0`, and the Frobenius norm `‖RᵀR − I‖_F` must be at most `0.001`. The rotation error relative to the reference rotation `R_ref` must be at most **5.5°**. This error is `acos((trace(Rᵀ R_ref) − 1)/2)` in degrees, with the argument clamped to `[−1, 1]`.
