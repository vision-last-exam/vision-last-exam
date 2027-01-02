- `/workspace/scan.mkv` — one silent, lossless grayscale video assembled from a single airborne imaging spectroscopy cube. Frame `i` corresponds to band `i` in ascending center wavelength order; each frame is independently normalized to a common grayscale distribution, so band-to-band brightness differences are suppressed and diagnostic absorption features appear only as subtle local reflectance depressions. The video has no audio track, no burned-in text, and no geolocation, scene ID, or acquisition timestamp metadata. Pixel `x` increases to the right and `y` increases downward. The frame size is the scene size.
- `/workspace/wavelengths.csv` — frame index to center wavelength in nanometers, with header `frame_index,wavelength_nm`; `frame_index` starts at 0 and increases by 1 with frame order. The wavelengths may step backwards at spectrometer overlap channels; that order is intentional and must be preserved.
- `/workspace/landcover_classes.json` — the closed list of six land-cover classes (`C1`..`C6`), each with its class name and qualitative VNIR/SWIR spectral-shape and diagnostic absorption-interval description, plus the 14 fixed `continuum_anchors_nm` used for piecewise-linear continuum removal (`R(lambda) / continuum(lambda)`, local maximum within +/-2 bands at each anchor). Because each frame is independently gain-normalized, absolute brightness is not meaningful; diagnostic information lies in the continuum-removed absorption shape. No calibration samples, no reference spectra, no class map, and no true-color overview are provided.
- `/workspace/blind_units.json` — a list of 12 blind units. Each entry has a `unit_id` and a pixel `bbox` `[x, y, width, height]` with top-left origin (`x` rightward, `y` downward). Every unit is a 3x3 window whose nine pixels lie entirely within one of the six classes (no mixed pixels). Unit ids are anonymized and carry no class-order information.

For each blind unit, determine which of the six classes (`C1`..`C6`) it belongs to.

Scoring rules:
- The answer is strictly binary: `reward = 1` if and only if every unit label in `units` matches the reference class exactly; any wrong label, missing unit, or extra unit gives `reward = 0`.
- The top-level object has exactly one key, `units`, mapping every `unit_id` from `blind_units.json` to exactly one class-id string (`C1`..`C6`). Values must be strings, not numbers, booleans, `null`, arrays, or objects. Duplicate keys and whitespace-colliding keys are rejected.

Write your predictions to `/workspace/answer.json` using this exact JSON structure (the labels below are placeholders, not the scene):

```json
{
  "units": {
    "unit_01": "<C1..C6>",
    "unit_02": "<C1..C6>",
    "unit_03": "<C1..C6>",
    "unit_04": "<C1..C6>",
    "unit_05": "<C1..C6>",
    "unit_06": "<C1..C6>",
    "unit_07": "<C1..C6>",
    "unit_08": "<C1..C6>",
    "unit_09": "<C1..C6>",
    "unit_10": "<C1..C6>",
    "unit_11": "<C1..C6>",
    "unit_12": "<C1..C6>"
  }
}
```
