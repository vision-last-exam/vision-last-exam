- `/workspace/scan.mkv` — one silent, lossless grayscale video sweeping through 176 sampled pixels of a single airborne imaging spectroscopy scene. Each frame is the two-dimensional spectral curve of one homogeneous 3x3 pixel neighborhood: horizontal axis `x` (0..199) enumerates the 200 spectral bands in ascending order, vertical axis `y` encodes the per-band normalized brightness as a white curve on a black background (higher `y` = higher brightness). There are no axes, tick marks, burned-in numbers, labels, audio, or geolocation / scene-ID / timestamp metadata. Frames are played at 10 fps in a deterministic spatial sweep order.
- `/workspace/wavelengths.csv` — horizontal column index to center wavelength in nanometers, with header `band_index,wavelength_nm`; `band_index` starts at 0 and increases by 1 with the horizontal axis. The wavelengths may step backwards at spectrometer overlap channels; that order is intentional and must be preserved.
- `/workspace/candidate_classes.json` — the closed list of six candidate land-cover classes (`C1`..`C6`), each with its class name and qualitative VNIR/SWIR spectral-shape and diagnostic absorption-interval description, plus the 14 fixed `continuum_anchors_nm` used for piecewise-linear continuum removal (`R(lambda) / continuum(lambda)`, local maximum within +/-2 bands at each anchor). Because each band is independently gain-normalized, absolute brightness is not meaningful; diagnostic information lies in the continuum-removed absorption shape. No calibration samples, no reference spectra, and no true-color overview are provided.

Determine how many of the six candidate classes actually appear in the sweep, and the exact number of sampled pixels (curves) belonging to each appearing class.

Scoring rules:
- The answer is strictly binary: `reward = 1` if and only if both `num_classes` and every entry of `counts` match the reference exactly; any single mismatch gives `reward = 0`.
- `num_classes` must equal the number of keys in `counts`. Only classes that actually appear may be included; no zero-count entries, no extra top-level or class-level keys.
- Values must be integers (not booleans, floats, strings, `null`, `NaN`, `Infinity`); duplicate keys and whitespace-colliding keys are rejected.

Write your predictions to `/workspace/answer.json` using this exact JSON structure:

```json
{
  "num_classes": 2,
  "counts": {
    "C1": 10,
    "C2": 20
  }
}
```
