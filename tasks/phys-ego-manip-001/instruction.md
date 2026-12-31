## Task

**Scale-Invariant Egocentric 3D Manipulation Tortuosity & Rigid Rotation Inversion**

You are given **eight shuffled 5-second silent first-person manipulation videos** (`clip_01` through `clip_08`) recorded from a head-mounted camera while a person interacts with everyday household objects on a cluttered tabletop. Throughout every clip, the wearer's head moves freely in 6-DoF while their hands pick up, translate, rotate, shake, or erase with objects—creating simultaneous ego-motion, heavy hand occlusion, and complex 3D object trajectories.

## Inputs

**No 2D pixel annotations, bounding boxes, physical object dimensions (`bbox_xyz`), camera poses, scale bars, or depth maps are provided.** Because global metric scale is not provided, every queried quantity below is **strictly scale-invariant** and uniquely determined by the calibrated camera intrinsics, static-background 3D ego-motion decoupling, and 3D visual tracking of the manipulated objects across the full 5-second clip.

- `/workspace/camera.json` — Undistorted upright pinhole camera intrinsics (`640x640`, `fx = fy = 340.0`, `cx = cy = 319.5`, zero distortion) shared across all 8 clips.
- `/workspace/objects.json` — Visual naming catalog mapping each household object name to a clean reference thumbnail (`references/<name>.jpg`) so object identities are unambiguous (no metric object sizes or pixel positions are provided).
- `/workspace/clips.json` — Per-clip metadata for `clip_01`..`clip_08`:
  - `video`: path to the silent `640x640` `15 FPS` (`75` frames, indices `0..74`, `0` audio streams) H.264 MP4 video.
  - `checkpoint_frames`: ordered list of `16` video frame indices `[0, 5, 10, 15, 20, 25, 30, 35, 40, 45, 50, 55, 60, 65, 70, 74]`.
  - `present_objects`: sorted list of the 6 named household objects physically present on the tabletop in that clip.
  - `primary_target`: the single asymmetric rigid object from `present_objects` whose full-trajectory 3D path tortuosity and net 3D rotation must be recovered.

## Requirements

### Scale-Invariant 3D Quantities to Compute

In each clip, let $\mathbf{p}_{\text{world}}(f) \in \mathbb{R}^3$ and $R_{\text{world}}(f) \in SO(3)$ denote the 3D centroid position (up to any arbitrary positive global scale factor) and orientation of an object in the stationary room world frame at video frame $f$:

1. `clips.<clip_id>.moved_objects`:
   - Sorted list of **all** object names from `present_objects` that physically moved in the stationary 3D world frame between frame `0` and frame `74` (strictly separated: moved objects underwent `>= 0.12 m` world displacement or `>= 35 deg` 3D rotation; stationary objects moved `<= 0.015 m` and rotated `<= 6 deg` despite apparent 2D optical flow from head motion).
2. `clips.<clip_id>.path_tortuosity_ratio`:
   - Scale-invariant **3D world-frame path tortuosity** of `primary_target` across the 16 `checkpoint_frames = [f_0, f_1, ..., f_15]`:
     $$\tau = \frac{\sum_{m=1}^{15} \|\mathbf{p}_{\text{world}}(f_m) - \mathbf{p}_{\text{world}}(f_{m-1})\|_2}{\|\mathbf{p}_{\text{world}}(74) - \mathbf{p}_{\text{world}}(0)\|_2} \ge 1.0$$
   - A straight rigid slide has $\tau \approx 1.0$; a lifted arc has $\tau \approx 1.3\text{–}2.0$; a back-and-forth or loop-and-return manipulation has $\tau \gg 2.5$.
3. `clips.<clip_id>.net_rotation_deg`:
   - True 3D geodesic rigid-body rotation angle (in degrees, `[0, 180]`) of `primary_target` in the stationary world frame between frame `0` and frame `74`:
     $$\theta = \arccos\!\left(\operatorname{clip}\!\left(\frac{\operatorname{tr}(R_{\text{world}}(74)\, R_{\text{world}}(0)^\top) - 1}{2},\,-1,\,1\right)\right) \cdot \frac{180}{\pi}$$
4. `tortuosity_ranking`:
   - List of all 8 clip IDs (`"clip_01"`..`"clip_08"`) sorted in ascending order from **smallest to largest** `path_tortuosity_ratio` of `primary_target`.

## Output Format

Write strict UTF-8 JSON to `/workspace/answer.json` matching the exact schema below (placeholder values shown for format only):

```json
{
  "clips": {
    "clip_01": {
      "moved_objects": ["keyboard"],
      "path_tortuosity_ratio": 1.45,
      "net_rotation_deg": 30.0
    },
    "clip_02": {
      "moved_objects": ["mug_white", "puzzle_toy"],
      "path_tortuosity_ratio": 2.80,
      "net_rotation_deg": 95.0
    }
  },
  "tortuosity_ranking": ["clip_01", "clip_02", "clip_03", "clip_04", "clip_05", "clip_06", "clip_07", "clip_08"]
}
```

*(Include all 8 keys `"clip_01"`..`"clip_08"`; numbers and lists above are format placeholders only.)*

## Scoring

Grading is 100% offline, deterministic, and strictly binary (`reward = 1` if and only if **all 25 checks** pass; otherwise `reward = 0`):

- Exact JSON schema: exact top-level keys `{"clips", "tortuosity_ranking"}`; exact clip keys `clip_01`..`clip_08`; exact per-clip keys `{"moved_objects", "path_tortuosity_ratio", "net_rotation_deg"}`; no duplicate/whitespace-padded/extra/missing keys; finite JSON numbers (no `NaN`/`Infinity`/booleans); `path_tortuosity_ratio >= 1.0`; `net_rotation_deg` in `[0, 180]`.
- Exact `moved_objects` set match for all 8 clips (8 checks).
- `path_tortuosity_ratio` tolerance (8 checks, inclusive `<=` with `1e-9` epsilon): $|\hat{\tau} - \tau| \le \max(0.15,\; 0.15 \cdot \tau)$ for all 8 clips.
- `net_rotation_deg` tolerance (8 checks, inclusive `<=` with `1e-9` epsilon): $|\hat{\theta} - \theta| \le 15.0^\circ$ for all 8 clips.
- Global ranking check (1 check): `tortuosity_ranking` must be an exact 1-to-1 permutation of `clip_01`..`clip_08` matching the true ascending order of `path_tortuosity_ratio`.
