# Stratified Thermal Convection Breakthrough & Terrace Reconstruction

## Background and Workspace Files

`/workspace/beakers/` contains thirteen silent time-lapse recordings (`run_01.mp4` through `run_13.mp4`) of laboratory fluid-dynamics experiments conducted in a graduated `1000 mL` borosilicate glass beaker heated from below.

- Each experiment begins with a dense, red-dyed sucrose-syrup bottom layer stably stratified beneath clear cold water.
- Each video frame `k` (`0`-indexed) corresponds to exactly `t = 5 * k` seconds of elapsed laboratory time (encoded at `5 fps` playback, so `1 s` of video equals `25 s` of real laboratory time).
- Camera framing and crop dimensions vary across runs (`366x296` to `636x532`), and each beaker carries its own printed volume graduation markings (`200`, `400`, `600`, `800`, `1000 mL`) along the left wall, alongside a vertical four-probe thermocouple rod.
- As the bottom layer absorbs heat from the hotplate, its thermal buoyancy builds until the stagnant lower layer abruptly destabilizes and erupts upward (**convective breakthrough / overturn**). In most regimes, the erupting plume mixes with overlying cold water and arrests at a sharp intermediate double-diffusive **convective terrace** that persists for at least `120 s` before slowly entraining upward; in a low-density trapped regime, the bottom layer remains flat near its initial level without forming an intermediate terrace until late end-of-run rollover.

## Task

Purely from the silent videos in `/workspace/beakers/`, measure the following four physical quantities for each run (`run_01` through `run_13`):

1. **`initial_ml`** (integer): The initial volume reading (in `mL`) of the top of the dense dyed bottom layer at `t = 0 s`, read directly against **that beaker's own printed `200–1000 mL` graduation scale** (linearly extrapolated below `200 mL` when shallower than `200 mL`).
2. **`overturn_s`** (integer): The laboratory time `t` (in seconds, `t = 5 * frame`) when the bottom stratified layer destabilizes and erupts upward (verified independently by the abrupt temperature plunge of the bottom immersed thermocouple).
3. **`terrace_formed`** (boolean): `true` if the breakthrough forms a distinct arrested intermediate convective mixed-layer terrace well above `initial_ml` that persists for at least `120 s` before recording ends; `false` if the layer stays trapped near `initial_ml` until final end-of-run rollover.
4. **`terrace_ml`** (integer or `null`): If `terrace_formed` is `true`, the volume reading (in `mL`, on that beaker's printed graduation scale) of the **sharp top interface of the arrested first-stage convective mixed layer** immediately after initial eruption stabilizes (ignoring faint diffuse yellow-orange halos rising above the sharp density interface). If `terrace_formed` is `false`, must be `null`.

## Output Format

Write a single UTF-8 JSON file to `/workspace/answer.json`:

```json
{
  "runs": {
    "run_01": {
      "initial_ml": 250,
      "overturn_s": 700,
      "terrace_formed": true,
      "terrace_ml": 540
    },
    "run_02": {
      "initial_ml": 200,
      "overturn_s": 1350,
      "terrace_formed": false,
      "terrace_ml": null
    }
  }
}
```

### Schema and Grading Rules

- Top-level JSON must contain only the key `"runs"`, mapping every run ID `"run_01"` through `"run_13"` (exact set of 13 keys, no missing, extra, or duplicate keys).
- Each run entry must contain exact keys `"initial_ml"`, `"overturn_s"`, `"terrace_formed"`, and `"terrace_ml"`:
  - `"initial_ml"` and `"overturn_s"` must be non-negative integers (not floats or booleans).
  - `"terrace_formed"` must be a JSON boolean (`true` or `false`).
  - `"terrace_ml"` must be a non-negative integer when `"terrace_formed"` is `true`, and `null` when `"terrace_formed"` is `false`.
- **Exact binary reward (`1` or `0`):** Every one of the 13 runs must simultaneously satisfy all inclusive bounds:
  - `|pred.initial_ml - ref.initial_ml| <= 35` mL,
  - `|pred.overturn_s - ref.overturn_s| <= 40` s,
  - `pred.terrace_formed == ref.terrace_formed`, and
  - if `terrace_formed` is `true`, `|pred.terrace_ml - ref.terrace_ml| <= 55` mL.
- Any missing run, wrong boolean, out-of-tolerance measurement, or malformed JSON scores `0`.
