# Sub-Pixel Still-Image Structural Modal Analysis (Flexural Eigenmode Recovery)

## Workspace

In `/workspace/frames/`, you are given **500 ordinary, arbitrarily timed lossless grayscale still photographs** (`frames/img_000.png` through `frames/img_499.png`, `65 x 905` pixels, average capture rate `~4.8` images/second) capturing the vertical printed-stripe edge of a real vibrating aluminium structural beam under continuous broadband random shaker excitation.

The beam's horizontal flexural bending amplitude is strictly **sub-pixel** (`~0.008` to `0.021` pixels RMS — completely invisible to naked-eye inspection of single frames), and its bending resonances occur well above the irregular camera sampling rate.

In `/workspace/reference.npz` (described in `/workspace/manifest.json`), you are given the synchronized single-point structural reference record sampled at `fs_hz = 2560.0 Hz`:
- `force_N`: broadband shaker excitation force `[N]`,
- `velocity_mm_s`: single-point laser-vibrometer velocity `[mm/s]`,
- `exposure_times_s`: exact exposure midpoint timestamp `[s]` on the reference clock for each of the 500 photographs (`img_000` .. `img_499`).

## Task

Identify the beam's **first four flexural bending modes** (`mode_1`, `mode_2`, `mode_3`, `mode_4`, ordered by ascending natural frequency between `50 Hz` and `780 Hz` — note that higher-frequency out-of-plane / torsional resonances above `780 Hz` are not flexural bending modes of the imaged plane).

Because a real physical shaker stinger and sensor are attached asymmetrically to the beam, the true experimental bending modes and nodal positions deviate substantially from symmetric textbook Euler–Bernoulli formulas and **must** be decoded directly from the 500 photographs and synchronized reference signals.

For each mode (`mode_1` through `mode_4`), report:
1. `freq_hz`: natural resonance frequency in Hz.
2. `nodes_y`: sorted list of exact pixel row coordinates (`y` in `[40, 860]`, where `y = 0` is the top row of the `65 x 905` frame) of all flexural bending **nodal points** (zero-crossings of the bending deflection shape along the beam): `2` nodes for `mode_1`, `3` nodes for `mode_2`, `4` nodes for `mode_3`, and `5` nodes for `mode_4`.
3. `mode_shape`: 40-element numeric vector giving the relative horizontal bending deflection shape evaluated at the 40 beam stations `y = 60, 80, 100, ..., 840` (listed in `manifest.json["y_stations"]`). Overall sign and positive scale are invariant under the Modal Assurance Criterion (MAC).

## Output Format

Write `/workspace/answer.json` with the exact structure:

```json
{
  "modes": {
    "mode_1": {
      "freq_hz": 100.0,
      "nodes_y": [200.0, 650.0],
      "mode_shape": [0.25, 0.21, "... (40 finite numbers total)"]
    },
    "mode_2": {
      "freq_hz": 250.0,
      "nodes_y": [150.0, 450.0, 750.0],
      "mode_shape": ["... (40 finite numbers)"]
    },
    "mode_3": {
      "freq_hz": 450.0,
      "nodes_y": [100.0, 320.0, 560.0, 780.0],
      "mode_shape": ["... (40 finite numbers)"]
    },
    "mode_4": {
      "freq_hz": 700.0,
      "nodes_y": [90.0, 270.0, 450.0, 630.0, 810.0],
      "mode_shape": ["... (40 finite numbers)"]
    }
  }
}
```

Rules:
- Top-level JSON object must contain only the key `"modes"`, mapping exact keys `"mode_1"`, `"mode_2"`, `"mode_3"`, `"mode_4"`.
- Each mode object must contain exact keys `"freq_hz"`, `"nodes_y"`, and `"mode_shape"`.
- `nodes_y` must be strictly increasing finite numbers inside `[40, 860]` with exact lengths `2, 3, 4, 5` for `mode_1..mode_4`.
- `mode_shape` must be a list of exact `40` finite non-boolean numbers with non-zero Euclidean norm.
- Standard JSON only (no `NaN`/`Infinity`, no duplicate keys).

## Verification Criteria

Your submission receives reward `1` if and only if for **every** mode (`mode_1` through `mode_4`):
1. `|freq_hz - freq_gt| <= 3.0` Hz,
2. Every predicted nodal row in `nodes_y` matches the corresponding experimental nodal row within `<= 16.0` pixels, and
3. The Modal Assurance Criterion `MAC = (v_pred · v_gt)^2 / (||v_pred||^2 ||v_gt||^2)` over the 40 beam stations satisfies `MAC >= 0.88`.
