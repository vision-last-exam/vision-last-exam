# Dual-Station 7-DOF Sky-Camera Self-Calibration, Mass 3D-Perspective Mode-A Airspace Reconstruction, Contrail Attribution & Late-Hour Jet-Stream Wind Metrology

## Context

Commercial aircraft transiting cold, ice-supersaturated upper-tropospheric air generate visible linear condensation trails (contrails) that subsequently advect horizontally with the ambient upper-level wind field, whereas aircraft cruising through drier air masses leave no trail. You are given a 2-hour cropped whole-sky time-lapse recording from an **uncalibrated** fixed zenith-pointing ground camera (with an **unknown off-center optical zenith principal point**) together with two anonymized radar trajectory files containing **no pixel coordinates**:

1. **Dual-station unsynchronized anchored ADS-B radar tracks** (`adsb_tracks.csv`): **24** flights (`FL-01` through `FL-24`) logged by **two independent unsynchronized radar receiver stations (`STN-A` and `STN-B`)**, each having its own distinct unknown constant clock offset relative to the video timeline (`clock_offset_stn_a_sec` and `clock_offset_stn_b_sec`), reporting full 3D viewing geometry (`radar_azimuth_deg`, `zenith_deg`, `altitude_ft`).
2. **Mass unanchored Mode-A primary-radar tracks** (`unanchored_tracks.csv`): **35** anonymous high-altitude flights (`ANON-01` through `ANON-35`) that are **distinct from all 24 flights in `adsb_tracks.csv`**, whose absolute timestamps **and barometric altitudes (`Mode-C`) were both lost** during logging — only elapsed seconds since radar sector entry (`rel_time_sec`, starting at `0.0`), radar azimuth (`radar_azimuth_deg`), and **2D horizontal ground range** (`horiz_range_m`, with **no `zenith_deg` and no `altitude_ft`**) are available. Multiple flights traverse congested parallel airways minutes apart across altitudes from `32,000 ft` to `39,000 ft`, and **some** of these 35 unanchored tracks formed visible contrails during the 2-hour recording while **others were dry non-forming decoys** that produced no contrail in the video.

## Input Files

1. `/workspace/assets/sky_timelapse.mp4`
   - Silent `900 x 900` RGB H.264 time-lapse video containing **240 frames** (`frame_idx = 0..239`), encoded at **10 fps** (`24.0 s`).
   - Each consecutive frame represents a real atmospheric observation interval of **30.0 seconds** (`t_video_sec = 30.0 * frame_idx`, spanning `0.0 s` to `7170.0 s`).
   - The video is an **off-center crop** of a zenith-pointing sky camera; the true zenith optical principal point `(c_x, c_y)` is **not** at the image center `(450, 450)` and must be jointly calibrated from the imagery (guaranteed within `±100 px` of image center).
   - Sky directions `(radar_azimuth_deg, zenith_deg)` project into `900 x 900` image coordinates via:
     $$x = c_x + r(\theta_{\text{zenith}}) \sin(\phi_{\text{radar}} + \phi_0), \qquad y = c_y - r(\theta_{\text{zenith}}) \cos(\phi_{\text{radar}} + \phi_0)$$
     where $\theta_{\text{zenith}}$ is zenith angle in radians, $\phi_{\text{radar}}$ is radar azimuth in radians, $\phi_0 \in [0^\circ, 360^\circ)$ is the unknown camera mounting azimuth offset (`camera_azimuth_offset_deg`), `(c_x, c_y)` is the unknown optical zenith principal point (`camera_principal_point_xy`), and the radial lens projection $r(\theta)$ belongs to one of the four standard zenith-pointing lens conventions (`"rectilinear"`, `"equidistant"`, `"equisolid"`, or `"stereographic"`) with unknown effective focal length $f > 0$ in pixels.

2. `/workspace/assets/adsb_tracks.csv`
   - Unsynchronized ADS-B radar observations for **24** anonymized commercial flights (`FL-01` through `FL-24`) split across two independent radar stations (`STN-A` and `STN-B`).
   - Columns: `flight_id`, `station_id` (`"STN-A"` or `"STN-B"`), `radar_time_sec`, `radar_azimuth_deg` (`[0, 360)`), `zenith_deg`, `altitude_ft`, `ground_speed_kt`.
   - Each radar station has its own unknown constant clock offset relative to the video timeline (both guaranteed within `[-1800, +1800]` s):
     $$t_{\text{video\_sec}} = \text{radar\_time\_sec} + \begin{cases} \text{clock\_offset\_stn\_a\_sec} & \text{if station\_id = STN-A} \\ \text{clock\_offset\_stn\_b\_sec} & \text{if station\_id = STN-B} \end{cases}$$

3. `/workspace/assets/unanchored_tracks.csv`
   - Timestamp-stripped, **altitude-stripped (Mode-A)** primary-radar ground tracks for **35** distinct high-altitude flights (`ANON-01` through `ANON-35`, none of which appear in `adsb_tracks.csv`).
   - Columns: `track_id`, `rel_time_sec` (starting at `0.0`), `radar_azimuth_deg`, `horiz_range_m`, `ground_speed_kt`.
   - Horizontal ground range `horiz_range_m` relates to aircraft cruise altitude $H_{\text{m}} = 0.3048 \times \text{altitude\_ft}$ via $\tan(\theta_{\text{zenith}}) = \text{horiz\_range\_m} / H_{\text{m}}$. Thus, for each contrail-forming Mode-A track, **both** its absolute video entry timestamp $\text{entry\_time\_sec} \in [0.0, 7170.0]$ **and** its true cruise altitude `altitude_ft` (typically `28,000–43,000 ft`) are uniquely observable from the contrail's 3D perspective geometry, sky displacement, angular ground speed, and wind-advected wake in the video, subject to global 1-to-1 contrail exclusivity across all anchored and unanchored flights.
   - If a track is a **dry non-forming decoy** (no matching unattributed freshly formed contrail exists anywhere in the video), both its entry timestamp and inferred altitude must be reported as `null`.

## Task Requirements

Jointly analyze `/workspace/assets/sky_timelapse.mp4`, `/workspace/assets/adsb_tracks.csv`, and `/workspace/assets/unanchored_tracks.csv` to solve the full **7-DOF** dual-station camera-and-clock self-calibration, classify all 24 anchored flights, reconstruct entry time and 3D cruise altitude across all **35** Mode-A unanchored tracks via globally exclusive contrail attribution while rejecting all dry decoys, and measure the **late-hour** (`frame_idx >= 175`) upper-level jet-stream wind velocity.

Compute and report:

1. `camera_projection_model`: the true radial projection family (`"rectilinear"`, `"equidistant"`, `"equisolid"`, or `"stereographic"`).
2. `camera_focal_length_px`: calibrated effective focal length $f$ in pixels under the identified projection model.
3. `camera_azimuth_offset_deg`: calibrated camera mounting azimuth offset $\phi_0 \in [0, 360)$ in degrees.
4. `camera_principal_point_xy`: `[c_x, c_y]` calibrated zenith optical principal point in `900 x 900` video pixel coordinates.
5. `clock_offset_stn_a_sec`: calibrated radar-to-video clock offset for station `"STN-A"` in seconds.
6. `clock_offset_stn_b_sec`: calibrated radar-to-video clock offset for station `"STN-B"` in seconds.
7. `anchored_contrail_forming_flights`: sorted list of all `flight_id` values in `adsb_tracks.csv` that visibly generate a freshly formed linear contrail along their wake during transit.
8. `anchored_non_forming_high_altitude_flights`: sorted list of all `flight_id` values in `adsb_tracks.csv` whose median `altitude_ft` (across their rows in `adsb_tracks.csv`) is `>= 30000` ft, yet visibly produce **no** contrail.
9. `anchored_contrail_peak_frames`: JSON object mapping each `flight_id` in `anchored_contrail_forming_flights` to the integer video frame index (`0..239`) where that flight's own freshly formed contrail wake immediately behind the aircraft reaches peak visibility during transit.
10. `anchored_contrail_forming_mean_altitude_ft`: arithmetic mean of per-flight median `altitude_ft` (in feet, rounded to 1 decimal place) across all flights in `anchored_contrail_forming_flights`.
11. `unanchored_entry_time_sec`: JSON object mapping every `track_id` (`"ANON-01"` through `"ANON-35"`) to either its recovered absolute video entry timestamp (`entry_time_sec` in seconds, corresponding to `rel_time_sec = 0.0`) if that track visibly formed a contrail during the recording, OR `null` if it is a dry decoy.
12. `unanchored_inferred_altitude_ft`: JSON object mapping every `track_id` (`"ANON-01"` through `"ANON-35"`) to either its 3D-perspective-inverted cruise altitude in feet (`altitude_ft`) if that track visibly formed a contrail during the recording, OR `null` if it is a dry decoy.
13. `late_jet_stream_wind_speed_mps`: ambient upper-level horizontal wind speed (in **meters per second**, `m/s`) specifically during the **late-hour surge (`frame_idx >= 175`, i.e., `t_video_sec >= 5250 s`)** at cruise altitude (`FL320–FL400`), measured from the multi-frame horizontal advection of persistent contrails across consecutive 30-second frames using the calibrated lens geometry and aircraft altitudes (`1 ft = 0.3048 m`). (Note: upper-level winds accelerate substantially over the 2-hour recording; measure specifically on `frame_idx >= 175` rather than pooling earlier frames.)
14. `late_jet_stream_wind_from_radar_azimuth_deg`: ambient upper-level meteorological **"wind FROM" compass azimuth** in degrees in `[0, 360)` specifically during the **late-hour surge (`frame_idx >= 175`)**, expressed in the **`radar_azimuth_deg` coordinate frame** (i.e., if persistent contrails drift *toward* radar azimuth $\alpha_{\text{toward}}$, the wind blows *from* $(\alpha_{\text{toward}} + 180^\circ) \bmod 360^\circ$).

## Output Format

Write valid JSON to `/workspace/answer.json` matching this exact schema (placeholder values only):

```json
{
  "camera_projection_model": "equidistant",
  "camera_focal_length_px": 180.0,
  "camera_azimuth_offset_deg": 45.0,
  "camera_principal_point_xy": [430.0, 470.0],
  "clock_offset_stn_a_sec": -100.0,
  "clock_offset_stn_b_sec": 400.0,
  "anchored_contrail_forming_flights": ["FL-00", "FL-99"],
  "anchored_non_forming_high_altitude_flights": ["FL-98"],
  "anchored_contrail_peak_frames": {
    "FL-00": 100,
    "FL-99": 150
  },
  "anchored_contrail_forming_mean_altitude_ft": 35000.0,
  "unanchored_entry_time_sec": {
    "ANON-01": 1000.0,
    "ANON-02": null,
    "ANON-03": 3000.0
  },
  "unanchored_inferred_altitude_ft": {
    "ANON-01": 36000.0,
    "ANON-02": null,
    "ANON-03": 38000.0
  },
  "late_jet_stream_wind_speed_mps": 60.0,
  "late_jet_stream_wind_from_radar_azimuth_deg": 270.0
}
```

## Evaluation Rules

Passing all criteria yields strictly binary reward `1`; failing any criterion (or producing missing, malformed, or duplicate-key JSON) yields `0`:

- `camera_projection_model`: exact string match (`"rectilinear"`, `"equidistant"`, `"equisolid"`, or `"stereographic"`).
- `camera_focal_length_px`: within **<= 3.5 pixels** absolute error.
- `camera_azimuth_offset_deg`: within **<= 1.5 degrees** circular angular error modulo `360°`.
- `camera_principal_point_xy`: within **<= 5.0 pixels** Euclidean error from the true off-center zenith principal point.
- `clock_offset_stn_a_sec` and `clock_offset_stn_b_sec`: each within **<= 12.0 seconds** absolute error.
- `anchored_contrail_forming_flights` and `anchored_non_forming_high_altitude_flights`: disjoint sets of valid flight IDs (`"FL-01"`..`"FL-24"`, no duplicates) with **exact `F1 = 1.0`** on both sets.
- `anchored_contrail_peak_frames`: exact key match with `anchored_contrail_forming_flights`; every integer frame index must lie within `[transit_start - 1, transit_end + 2]` and the median absolute frame error across all forming flights must be **<= 3.0 frames**.
- `anchored_contrail_forming_mean_altitude_ft`: within **<= 200.0 ft** absolute error.
- `unanchored_entry_time_sec`: exact key set `"ANON-01"`..`"ANON-35"`; every dry decoy must be strictly `null`, and every contrail-forming track must be within **<= 20.0 seconds** of ground truth.
- `unanchored_inferred_altitude_ft`: exact key set `"ANON-01"`..`"ANON-35"`; every dry decoy must be strictly `null`, and every contrail-forming track must be within **<= 2500.0 ft** of ground truth.
- `late_jet_stream_wind_speed_mps`: within **<= 7.0 m/s** absolute error (measured on `frame_idx >= 175`).
- `late_jet_stream_wind_from_radar_azimuth_deg`: within **<= 12.0 degrees** circular angular error modulo `360°` (measured on `frame_idx >= 175`).
