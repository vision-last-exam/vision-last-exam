# Provenance: `trans-contrail-adsb-attribution-001` (v9)

## Source Dataset
- **Dataset**: EUROCONTROL Ground-based Visible Contrail Camera System (GVCCS)
- **Source Identifier**: `zenodo:16612390` (published 2025-07-30, `arXiv:2507.18330`)
- **License**: `CC-BY-4.0`
- **Human Subject Policy**: `strict_zero_face` (upward-looking whole-sky hemispheric atmospheric imagery and anonymized radar spherical viewing angles only; zero people or faces).

## Asset Construction & De-Identification
1. **Video (`environment/assets/sky_timelapse.mp4`)**:
   - Full 2-hour 240-frame clear winter daylight test sequence (`video_id = 6`, 30 s native cadence), cropped off-center to `900 x 900` (`X0 = 96, Y0 = 28`, shifting the true optical zenith principal point to `[416.0, 484.0]`).
   - Encoded as standard silent `900 x 900` H.264 `yuv420p` MP4 at `10 fps` (`24.0 s`, `-an -map_metadata -1`), stripping all container/EXIF metadata and audio streams.
2. **Dual-Station Unsynchronized Anchored Radar Trajectories (`environment/assets/adsb_tracks.csv`)**:
   - 24 real commercial flights (`FL-01`..`FL-24`: 16 contrail-forming, 4 dry high-altitude `>= 30,000 ft`, 4 low-altitude `< 28,000 ft`) split across two independent unsynchronized radar receiver stations (`STN-A`: `clock_offset = -512.0 s`; `STN-B`: `clock_offset = +837.0 s`, 22.5 minutes apart).
   - Stripped all pixel coordinates (`PIXEL_X`, `PIXEL_Y`), source flight IDs, absolute UTC timestamps, and geographic coordinates; applied camera mounting azimuth offset `237.4 deg`.
3. **Mass Mode-A Unanchored Primary-Radar Trajectories (`environment/assets/unanchored_tracks.csv`)**:
   - 35 distinct high-altitude real flights (`ANON-01`..`ANON-35`, deterministically shuffled: 20 contrail-forming spanning `32,000–39,000 ft` across congested parallel airways + 15 verified dry high-altitude decoys) stripped of both absolute timestamps (`rel_time_sec` starts at `0.0`) and barometric altitudes (`Mode-C`, providing only 2D horizontal ground range `horiz_range_m` and `radar_azimuth_deg`).

## Verification Summary
- Harbor Docker `Oracle = 1.000` (`1m 27s`, 7-DOF dual-station calibration `pp_err = 0.37 px`, `STN-A = 2.4 s`, `STN-B = 2.0 s`, `35/35` Mode-A tracks exact via global 1-to-1 Hungarian assignment, late-hour `frame >= 175` jet-stream wind `err = 0.74 m/s`), `Nop = 0.000` (`5s`).
- `uv run python3 scripts/validate_tasks.py --pr-base origin/main`: PASSED (0 warnings).
- Strictly isolated blind evaluation (`Gemini-4-Neon`): `Reward = 0.000` (failed `ANON-02` by `+29.4 s` / `+2,357 ft`, caught in a 3D-perspective time–altitude–wind degeneracy trap one full 30 s frame late during crowded rush hour Frames 226–227).
