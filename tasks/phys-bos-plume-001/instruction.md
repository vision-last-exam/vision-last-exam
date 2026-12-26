You are given **8 high-speed Background-Oriented Schlieren (BOS) image bursts** (`/workspace/bursts/burst_01` through `/workspace/bursts/burst_08`, totaling `200` lossless `208×208` 8-bit grayscale PNGs) together with `/workspace/metadata.json`.

Each burst directory `/workspace/bursts/burst_XX/` contains:
- `tare.png`: a flow-off reference exposure of the background pattern (`208×208` grayscale).
- `frame_01.png` through `frame_24.png`: `24` consecutive high-speed exposures acquired at **`6,000 fps`** ($\Delta t = 166.67\,\mu\text{s}$, nozzle diameter $d = 1.4\text{ mm}$, nozzle-plane optical scale `0.26 mm/px`) while either an invisible round turbulent **helium jet** discharges into room air in front of the background screen, or the field of view remains in quiescent ambient air outside the jet cone.

All nozzle hardware lies outside the cropped field of view, every burst has been linearly standardized to identical background mean/contrast, and each burst has been independently oriented into one of the four cardinal image axes. Because helium is transparent and induces only `< 0.12 px` RMS refractive-index optical deflections of the background pattern (alongside small rigid camera vibration across frames), every frame appears visually identical to `tare.png`.

### Experimental Composition & Coordinate Convention

As recorded in `/workspace/metadata.json`, the 8 bursts span three downstream axial stations (`"S1"` at `38.2 mm`, `"S2"` at `77.7 mm`, and `"S3"` at `117.3 mm` from the nozzle exit) across two experimental Reynolds-number regimes ($Re_d = 5890$ at $U_j = 436\text{ m/s}$, and $Re_d = 11300$ at $U_j = 682\text{ m/s}$):
- **2 quiescent no-flow bursts** (`1` labeled under `"S1"` and `1` under `"S3"`): authentic `6,000 fps` exposures containing camera vibration and sensor noise without a gas plume.
- **6 active helium-jet bursts**: at **each** station (`"S1"`, `"S2"`, `"S3"`), one burst was recorded at $Re_d = 5890$ and one burst was recorded at $Re_d = 11300$.

Use standard 0-indexed image coordinates `(x, y)` where `x in [0, 208)` is the horizontal pixel column (increasing left to right) and `y in [0, 208)` is the vertical pixel row (increasing top to bottom):
1. **`flow_direction`**: downstream cardinal direction toward which the turbulent helium structures convect from `frame_t` to `frame_{t+1}`:
   - `"left"` (decreasing `x`), `"right"` (increasing `x`), `"up"` (decreasing `y`), `"down"` (increasing `y`), or `null` if no jet plume is present.
2. **`reynolds_number`**: exact integer `5890` or `11300` for active helium-jet bursts (at any fixed axial station, turbulent eddy convection velocity scales monotonically with $Re_d$), or `null` if no jet plume is present.
3. **`plume_axis_px`**: transverse pixel coordinate (floating-point in `[0.0, 208.0)`) of the jet centerline perpendicular to `flow_direction` — i.e., vertical row coordinate `y` when `flow_direction` is `"left"` or `"right"`, and horizontal column coordinate `x` when `flow_direction` is `"up"` or `"down"` — or `null` if no jet plume is present.

### Output Format

Write `/workspace/answer.json` with the exact JSON schema:

```json
{
  "bursts": {
    "burst_01": {
      "flow_direction": "up",
      "reynolds_number": 11300,
      "plume_axis_px": 104.0
    },
    "burst_02": {
      "flow_direction": null,
      "reynolds_number": null,
      "plume_axis_px": null
    }
  }
}
```
Include all 8 keys `"burst_01"` through `"burst_08"` under `"bursts"`.

### Grading Requirements

Reward is strict binary `{0, 1}`:
- `"bursts"` must contain exact keys `"burst_01"` through `"burst_08"`.
- For the **2 quiescent bursts**, `"flow_direction"`, `"reynolds_number"`, and `"plume_axis_px"` must all be `null`.
- For all **6 active bursts**:
  - `"flow_direction"` must exactly match the ground-truth cardinal propagation direction (`"left"`, `"right"`, `"up"`, or `"down"`).
  - `"reynolds_number"` must be an exact integer (`5890` or `11300`) matching the experimental run.
  - `"plume_axis_px"` must be a finite numeric value satisfying `|pred - gt| <= 14.0` pixels (inclusive, evaluated directly on unrounded floating-point values against the transformed physical nozzle axis).
- **Reward = 1** if and only if all 8 bursts pass every field; **0** otherwise.
