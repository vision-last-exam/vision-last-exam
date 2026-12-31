## Task

**Stereo measurements of two articulated surgical instruments**

For each of four independent endoscope recordings, measure the 3D separation of the two grippers, the closest projected approach of their tips and the opening of each jaw. A small gap in projection need not mean physical contact. Report measurements of the specified landmarks, not a clinical judgment or a robot joint command.

## Inputs

### Input and coordinates

Read `/workspace/assets/clip_01.mp4` through `/workspace/assets/clip_04.mp4` and `/workspace/assets/stereo_calibration.json`. Each silent 30 fps frame is a horizontal pair of synchronized, **unrectified** views: left camera first, then right. Split at `eye_width`. Use every decoded frame, numbered locally from 0 to `frame_count - 1` in presentation order. Clips have different dimensions and are not temporally continuous.

For each clip, `clips[clip_id].frame_0_anchors` gives the first-frame `[x,y]` pixel centers in each separate eye crop (`left`, `right`). The image origin is the top-left pixel center `[0,0]`; x increases rightward and y downward. In each eye, `tool_right` is the instrument entering from the right and `tool_left` the one entering from the left. Keep those identities throughout. Track the anchored hinge (jaw pivot) and two distal tip landmarks (`tip_a`, `tip_b`) of each tool. Match the same physical tip across eyes. Do not replace the pivot by a shaft joint or a tip by the nearest edge of a reflection.

For 3D reconstruction, add the corresponding `left_offset_xy` or `right_offset_xy` to each eye-local observation. The intrinsics `K_left`, `K_right` and distortion vectors `dist_left`, `dist_right` refer to the full sensor, not the crops. Use OpenCV's rational distortion ordering `[k1,k2,p1,p2,k3,k4,k5,k6]`. Undistort to normalized coordinates, then triangulate each corresponding landmark by homogeneous linear DLT using `[I | 0]` and `[R | T]` and divide by the homogeneous fourth coordinate. The convention is `X_right = R @ X_left + T`; use millimeters for the calibration scale (baseline approximately 5.97503 mm). Work in the left camera system.

## Requirements

### Measurements

Let `A`, `B` be the two reconstructed tip positions of one tool and `H` its reconstructed hinge. Form its midpoint `M = (A+B)/2` **after** triangulation. Define `C(t)` as the Euclidean distance between the two tools' midpoints at frame t. Separately, let `G(t)` be the smallest of the four cross-tool tip-to-tip Euclidean distances in the **original distorted left-eye pixels** at t. Let `t*` be the earliest frame attaining the minimum of G across the clip.

For each clip, return exactly these fields:

| Field | Definition | Inclusive absolute tolerance |
|---|---|---:|
| `median_3d_clearance_mm` | Median of all C(t); average the two middle values for even counts | 2.5 mm |
| `min_2d_left_tip_gap_px` | G(t*) | 8.0 px |
| `clearance_3d_at_min_2d_mm` | C(t*), not the minimum of C | 3.0 mm |
| `tool_right_jaw_angle_deg` | Angle between A−H and B−H on the right tool at this clip's `query_frame` | 8.0° |
| `tool_left_jaw_angle_deg` | Same angle on the left tool at that frame | 8.0° |

Use the non-reflex 3D angle in degrees. `query_frame` is in the calibration entry for each clip and is independent of t*. The reference is computed from stereo image annotations by the stated geometry, not measured encoder angles. Also return `ranking_by_median_3d_clearance`, a permutation of the four clip IDs in **increasing** order of median C. Rank before rounding.

## Output Format

Write one UTF-8 JSON object to `/workspace/answer.json` (regular file, at most 1 MiB). Its only keys must be `ranking_by_median_3d_clearance` (array of four strings) and `clips` (object keyed by `clip_01`, `clip_02`, `clip_03`, `clip_04`, without extensions). Each clip value must contain all five fields above as finite JSON numbers, not booleans or strings. Example of **one fictitious clip value only**:

```json
{
  "median_3d_clearance_mm": 51.2,
  "min_2d_left_tip_gap_px": 201.4,
  "clearance_3d_at_min_2d_mm": 44.1,
  "tool_right_jaw_angle_deg": 60.2,
  "tool_left_jaw_angle_deg": 55.4
}
```

No extra, repeated or whitespace-padded keys.

## Scoring

Reward is 1 only for an exact reference ranking **and** all 20 measurements within the stated closed intervals, without pre-rounding. Otherwise reward is 0.
