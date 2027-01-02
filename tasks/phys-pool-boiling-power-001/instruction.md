# Pool-Boiling Electrical Heater Power & Post-CHF Regime Inversion

You are given two silent high-speed pool-boiling video sequences recorded from two independent laboratory boiling facilities (`UARK-NED3/PoolBoiling-HighSpeedVideo`, Dryad DOI `10.5061/dryad.kh18932mw`), along with a clip manifest in `/workspace/`:

- `/workspace/rig_a.mp4` (`600 x 864`, 30 fps playback, 7 clips x 150 frames): **Rig A** — saturated pool boiling of dielectric fluid **HFE-7100** on a **structured silicon heater** (`SSi-HFE`).
- `/workspace/rig_b.mp4` (`832 x 632`, 30 fps playback, 7 clips x 150 frames): **Rig B** — saturated pool boiling of **deionized water** on a **copper foam heater** (`FCu-H2O`).
- `/workspace/clip_manifest.csv`: exact frame ranges (`start_frame`, `end_frame`, 0-indexed inclusive), clip roles (`calibration` vs `test`), and known laboratory DC heater power in Watts (`known_power_w`) for the calibration clips only.

Each clip contains **150 uniformly temporally strided frames** extracted from a steady-state Phantom high-speed camera recording under fixed camera geometry, optics, illumination, and temporal stride within its rig. The bottom `32 px` of each frame is a dark status strip displaying only the rig ID, clip ID, calibration power (for calibration clips), and frame index; all boiling pixels lie strictly above the bottom strip.

## Physical Setup

Within each rig, **3 calibration clips** anchor the boiling curve across the steady-state nucleate-boiling regime:

- **Rig A (`rig_a.mp4`)**: `A_CAL_1` (`6.0 W`), `A_CAL_2` (`18.0 W`), `A_CAL_3` (`42.0 W`), followed by **4 shuffled unseen test clips** (`A_TEST_01` .. `A_TEST_04`) spanning steady-state nucleate boiling strictly between `6.0 W` and `42.0 W`.
- **Rig B (`rig_b.mp4`)**: `B_CAL_1` (`15.0 W`), `B_CAL_2` (`100.0 W`), `B_CAL_3` (`200.0 W`), followed by **4 shuffled unseen test clips** (`B_TEST_01` .. `B_TEST_04`). **Exactly one** of the 8 unseen test clips across the two rigs has crossed the Critical Heat Flux (CHF) into **post-CHF film boiling** (heater power strictly exceeding the highest calibration anchor of its rig); the remaining **7 unseen test clips** operate in steady-state nucleate boiling strictly within their respective rig's calibration range.

At moderate-to-high nucleate-boiling heat loads, individual bubbles coalesce into large vapor columns and mushroom cavities whose refractive interiors saturate simple frame brightness, raw vapor area fraction, and frame-to-frame pixel difference. Recovering exact heater power and ranking requires distinguishing coalesced two-phase morphology and spatiotemporal vapor dynamics from post-CHF vapor blanketing.

## Required Output

Write your final answer as valid JSON to `/workspace/answer.json` with the exact schema:

- `rig_a_ascending_order`: list of all 4 `A_TEST_*` clip IDs sorted from **lowest to highest** steady-state heater power.
- `rig_b_ascending_order`: list of all 4 `B_TEST_*` clip IDs sorted from **lowest to highest** heater power (with the post-CHF film-boiling clip placed strictly last / highest if it belongs to Rig B).
- `film_boiling_clip`: string naming the single unseen test clip ID (among `A_TEST_01..04`, `B_TEST_01..04`) operating in the post-CHF film-boiling regime.
- `heater_power_w`: JSON object mapping each of the **7** unseen **nucleate-boiling** test clip IDs (all 8 unseen clips excluding `film_boiling_clip`) to its estimated steady-state DC electrical heater power in Watts (finite positive float).

### Format Example (synthetic placeholder values only)

```json
{
  "rig_a_ascending_order": ["A_TEST_01", "A_TEST_02", "A_TEST_03", "A_TEST_04"],
  "rig_b_ascending_order": ["B_TEST_01", "B_TEST_02", "B_TEST_03", "B_TEST_04"],
  "film_boiling_clip": "B_TEST_04",
  "heater_power_w": {
    "A_TEST_01": 9.5,
    "A_TEST_02": 15.5,
    "A_TEST_03": 27.5,
    "A_TEST_04": 39.5,
    "B_TEST_01": 45.5,
    "B_TEST_02": 82.5,
    "B_TEST_03": 175.5
  }
}
```

## Evaluation Criteria

Your submission earns reward `1` if and only if **all** of the following hold simultaneously:

1. `rig_a_ascending_order` matches the exact ascending heater-power order of all 4 Rig A test clips.
2. `rig_b_ascending_order` matches the exact ascending heater-power order of all 4 Rig B test clips.
3. `film_boiling_clip` exactly identifies the single post-CHF film-boiling clip.
4. Across all 7 unseen nucleate-boiling test clips in `heater_power_w`, the Mean Relative Error satisfies `MRE <= 12.0%` **and** every individual clip satisfies `relative_error <= 20.0%`.
