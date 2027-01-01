You are given twelve silent `6.0`-second (`150` frames at `25 fps`, `640x512`) aerial Long-Wave Infrared (LWIR) thermal drone videos patrolling parallel to multi-lane US interstate highways (`highway_01` through `highway_12`):

- Silent thermal clips: `/workspace/clips/highway_01.mp4` through `/workspace/clips/highway_12.mp4`
- Per-clip carriageway ROI and metric ground scale: `/workspace/roadway_calibration.json`
- Required output file: `/workspace/answer.json`

### Physical & Kinematic Definitions

1. **Coordinate Frame & Calibration (`/workspace/roadway_calibration.json`):**
   - Pixel coordinates `(x, y)` have origin `(0, 0)` at the top-left corner, `+x` increasing rightwards (`0..639`) and `+y` increasing downwards (`0..511`), aligned horizontally with the highway axis.
   - For each clip `highway_01`..`highway_12`, `/workspace/roadway_calibration.json` provides:
     - `meters_per_pixel`: calibrated ground-plane scale factor `s` (in `m/px`) at the target carriageway centerline `y_mid = 0.5 * (y1 + y2)`;
     - `roadway_roi_xyxy = [x1, y1, x2, y2]`: the active target multi-lane carriageway bounding box to analyze.
   - Note: pre-segmented static background masks are **not** provided; regions outside `roadway_roi_xyxy` may contain static roadside shoulders/medians/guardrails as well as adjacent or opposing active travel lanes, parked breakdown-shoulder vehicles, or elevated overhead sign-bridge trusses and overhanging streetlamp arms exhibiting altitude parallax.

2. **Perspective-Consistent Airborne Drone Ground-Track Ego-Velocity (`drone_speed_kmh`):**
   - Each clip was captured from a patrolling UAV cruising horizontally along the highway. Because aerial LWIR cameras can exhibit oblique pitch tilt across image rows `y`, stationary ground-plane features drift horizontally at row-dependent image velocity `dx_bg(y)` (`px/frame`).
   - Evaluate the stationary ground-plane drift `dx_bg = dx_bg(y_mid)` at the calibrated target carriageway centerline `y_mid = 0.5 * (y1 + y2)` (accounting for vertical perspective gradient across `y` rather than averaging uncompensated foreground/background shoulders).
   - Define the **signed** drone ground-track ego-velocity `drone_speed_kmh` (in `km/h`) as:
     `drone_speed_kmh = -dx_bg * fps * meters_per_pixel * 3.6`
     - Positive (`> 0`): the drone flies left-to-right over the ground (stationary ground features drift leftward in the image, `dx_bg < 0`).
     - Negative (`< 0`): the drone flies right-to-left over the ground (stationary ground features drift rightward in the image, `dx_bg > 0`).

3. **Physical-Vehicle Count (`vehicle_count`), Edie Space-Mean (`traffic_ground_speed_kmh`), Extremes (`fastest_vehicle_speed_kmh`, `slowest_vehicle_speed_kmh`), & Direction (`traffic_direction`):**
   - Define the **active full-traversal physical vehicle set** $\mathcal{V}$ of a clip as all distinct moving physical vehicles inside `roadway_roi_xyxy` whose observed horizontal centroid inside `roadway_roi_xyxy` traverses at least `50%` of the ROI width (`|x_end - x_start| >= 0.5 * (x2 - x1)` in raw image pixels).
     - Each rigid vehicle chassis or coupled multi-unit combination (tractor-trailer, pickup-utility/boat trailer) counts as **one** physical vehicle (do not double-count separate hot engine/exhaust/bumper sub-features on the same vehicle, do not merge staggered vehicles in adjacent lanes, and do not miss low-contrast cool-roofed dark vehicles).
   - For each distinct physical vehicle $i \in \mathcal{V}$ observed inside `roadway_roi_xyxy` from frame $t_{\text{start}, i}$ to $t_{\text{end}, i}$ (residence duration $\tau_i = t_{\text{end}, i} - t_{\text{start}, i} + 1$ frames) with mean apparent horizontal image-plane velocity $v_{\text{img}, i}$ (`px/frame`), subtracting the target-carriageway ground-plane background drift $dx_{\text{bg}}$ gives its ground-referenced signed horizontal velocity $v_{\text{gnd}, i} = v_{\text{img}, i} - dx_{\text{bg}}$ (`px/frame`) and non-negative ground speed:
     $$s_i = |v_{\text{gnd}, i}| \cdot \text{fps} \cdot \text{meters\_per\_pixel} \cdot 3.6 \quad (\text{in km/h}).$$
   - Report for each clip:
     - `vehicle_count`: exact integer cardinality $|\mathcal{V}|$ of distinct active full-traversal physical vehicles inside `roadway_roi_xyxy`;
     - `traffic_ground_speed_kmh`: **Edie's generalized physical-vehicle duration-weighted space-mean speed** across $\mathcal{V}$:
       $$\text{traffic\_ground\_speed\_kmh} = \frac{\sum_{i \in \mathcal{V}} s_i\,\tau_i}{\sum_{i \in \mathcal{V}} \tau_i}$$
       (note that thermal-intensity-weighted bulk cross-correlation over-weights bright slow vehicles relative to cool-roofed fast vehicles and does not equal the physical-vehicle space-mean speed);
     - `fastest_vehicle_speed_kmh`: $\max_{i \in \mathcal{V}} s_i$, the ground-referenced speed (in `km/h`) of the fastest distinct physical vehicle in $\mathcal{V}$;
     - `slowest_vehicle_speed_kmh`: $\min_{i \in \mathcal{V}} s_i$, the ground-referenced speed (in `km/h`) of the slowest distinct physical vehicle in $\mathcal{V}$;
     - `traffic_direction`: `"left_to_right"` if $v_{\text{gnd}} > 0$, or `"right_to_left"` if $v_{\text{gnd}} < 0$.

4. **Traffic Flow Regime (`regime`) & Fastest Clip (`fastest_clip`):**
   - Classify each clip's `traffic_ground_speed_kmh` into one of three regimes:
     - `"queued_jam"` if `traffic_ground_speed_kmh < 26.95`
     - `"moderate_flow"` if `26.95 <= traffic_ground_speed_kmh < 80.5`
     - `"free_flow"` if `traffic_ground_speed_kmh >= 80.5`
   - Report `fastest_clip` as the clip ID (`"highway_01"`..`"highway_12"`) with the highest `traffic_ground_speed_kmh`.

### Output Schema & Binary Pass Criteria

Write UTF-8 JSON (without duplicate or whitespace-colliding keys, `<= 256 KiB`) to `/workspace/answer.json` matching this exact schema (synthetic placeholder values shown):

```json
{
  "clips": {
    "highway_01": {
      "vehicle_count": 5,
      "drone_speed_kmh": 10.0,
      "traffic_ground_speed_kmh": 45.0,
      "fastest_vehicle_speed_kmh": 52.0,
      "slowest_vehicle_speed_kmh": 39.0,
      "traffic_direction": "left_to_right",
      "regime": "moderate_flow"
    },
    "highway_02": { "...": "..." },
    "highway_03": { "...": "..." },
    "highway_04": { "...": "..." },
    "highway_05": { "...": "..." },
    "highway_06": { "...": "..." },
    "highway_07": { "...": "..." },
    "highway_08": { "...": "..." },
    "highway_09": { "...": "..." },
    "highway_10": { "...": "..." },
    "highway_11": { "...": "..." },
    "highway_12": { "...": "..." }
  },
  "fastest_clip": "highway_01"
}
```

Scoring is strictly binary (`{0, 1}`). Your submission scores `1` if and only if **all** of the following `85` checks hold simultaneously (evaluated via exact decimal arithmetic with inclusive boundaries):
- For every clip `highway_01`..`highway_12`:
  - `vehicle_count == gt_vehicle_count` (exact non-negative integer, `12 / 12`);
  - `|drone_speed_kmh - gt_drone_speed_kmh| <= 1.6` km/h;
  - `|traffic_ground_speed_kmh - gt_traffic_ground_speed_kmh| <= 2.4` km/h;
  - `|fastest_vehicle_speed_kmh - gt_fastest_vehicle_speed_kmh| <= 3.0` km/h;
  - `|slowest_vehicle_speed_kmh - gt_slowest_vehicle_speed_kmh| <= 3.0` km/h;
  - `traffic_direction` matches ground truth (`12 / 12` exact);
  - `regime` matches ground truth (`12 / 12` exact);
- `fastest_clip` matches the exact ground-truth highest-speed clip ID.
