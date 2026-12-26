You are given **8 silent stationary-camera indoor video clips** (`/workspace/clips/clip_01.mp4` through `/workspace/clips/clip_08.mp4`, each `512×720` preserving all 720 native vertical rolling-shutter scanlines, `30.0 fps`, `240` frames = `8.0 s` duration, 0-indexed frames `0, 1, ..., 239`) recorded under ~50 Hz AC mains illumination.

Because AC-powered indoor lamps modulate optical intensity at twice the mains frequency ($2 f_{\text{ENF}} \approx 100\text{ Hz}$), sequential row-by-row CMOS rolling-shutter readout samples a faint, human-invisible vertical illumination wave that aliases against $3 f_s = 90.0\text{ Hz}$ to an aliased temporal frequency

$$f_{\text{alias}} = |2 f_{\text{ENF}} - 3 f_s| \approx 10.0\text{ Hz}$$

advancing by approximately $+120^\circ$ ($+2\pi/3\text{ rad}$) per frame.

Among the 8 shuffled clips:
- **4 clips are authentic, continuous uncut recordings.**
- **4 clips have undergone temporal frame-excision tampering**: a short contiguous span of $3m + 1$ frames was excised from the middle of a motionless recording, joining the segment before the cut directly to the segment after the cut. Because the camera and scene are completely stationary and $|-120^\circ| = |+120^\circ|$ in real illumination amplitude, frame-to-frame pixel differences (MAD / MSE / SSIM) exhibit no visible spike at the cut, whereas the directional spatiotemporal rolling-shutter optical ENF phase exhibits a sharp phase discontinuity.

### Definitions & Output Format

For each clip (`"clip_01"` through `"clip_08"`):
1. `"splice_frame"`:
   - `null` if the clip is an authentic continuous uncut recording; or
   - an integer `t` (`1 <= t <= 239`, 0-indexed output frame index) if frames were excised immediately **before** output frame `t` (i.e., the phase discontinuity occurs across the transition from frame `t - 1` to frame `t`).
2. `"alias_freq_hz"`: the clip's dominant aliased rolling-shutter optical flicker frequency $f_{\text{alias}}$ in **Hz** (within `[9.5, 10.5] Hz`, measured at nominal playback frame rate $f_s = 30.0\text{ fps}$).

Write `/workspace/answer.json` with the exact JSON schema:

```json
{
  "clips": {
    "clip_01": { "splice_frame": 120, "alias_freq_hz": 10.0 },
    "clip_02": { "splice_frame": null, "alias_freq_hz": 10.0 },
    "clip_03": { "splice_frame": 150, "alias_freq_hz": 10.0 },
    "clip_04": { "splice_frame": null, "alias_freq_hz": 10.0 },
    "clip_05": { "splice_frame": 100, "alias_freq_hz": 10.0 },
    "clip_06": { "splice_frame": null, "alias_freq_hz": 10.0 },
    "clip_07": { "splice_frame": 170, "alias_freq_hz": 10.0 },
    "clip_08": { "splice_frame": null, "alias_freq_hz": 10.0 }
  }
}
```

### Grading Requirements

Reward is strict binary `{0, 1}`:
- `"clips"` must contain exact keys `"clip_01"` through `"clip_08"`.
- For every authentic uncut clip, `"splice_frame"` must be `null`.
- For every tampered clip, `"splice_frame"` must be an exact JSON integer satisfying `|pred_frame - gt_frame| <= 2` (inclusive).
- For every clip (`8/8`), `"alias_freq_hz"` must be a finite number satisfying `|pred_hz - gt_hz| <= 0.03` Hz (inclusive, evaluated directly on unrounded floating-point values).
- **Reward = 1** if and only if all 8 clips satisfy both the splice authentication/localization rule and the aliased frequency tolerance; **0** otherwise.
