You are given **24 silent, label-free quantitative phase imaging (QPI) holographic time-lapse microscopy videos** (`/workspace/cells/C01.mp4` through `/workspace/cells/C24.mp4`, each `168x168` upscaled `3x` nearest-neighbor from unpadded `56x56` native sensor crops at `1.258 um` pixel pitch, `16 fps`, `200` frames `t = 0..199` captured at `6.0 min` biological intervals spanning `20.0 hours`, `12.5 s`, zero audio).

In each sequence, pixel intensity in `[0, 255]` linearly encodes interferometric cellular dry-mass surface density over `[0.0, 2.50] pg/um^2` (`sigma = (gray / 255.0) * 2.50 pg/um^2`). Each video follows a **target human prostate cell (`DU145` or `PNT1A`) located at the center `(84, 84)` at `t = 0`** under one of three distinct cytotoxic stress mechanisms (staurosporine, doxorubicin, or black phosphorus) amidst motile or dividing **neighboring cells** entering the peripheral field of view. No fluorescent dyes are visible in these label-free QPI videos; ground-truth cell fate and exact death-onset frame of the central target cell were objectively calibrated in the original wet-lab experiment using simultaneous Caspase-3/7 and propidium iodide fluorescence microscopy.

### Target-Cell Biophysical Signatures & Task
Track the designated central cell (occupying `(84, 84)` at `t = 0`, separating it from neighboring cells that enter or collide at the periphery and distinguishing non-lethal mitotic rounding from terminal cell death). For each sequence (`C01` through `C24`), infer both its cell-death mechanism (`fate`) and its 0-indexed death-onset frame (`death_frame`):
1. **`"apoptosis"`** (Caspase-3/7-dependent programmed cell death): characterized at `death_frame` by rapid arborized retraction/rounding, sustained hyper-condensed high-phase-density cytoplasmic compaction, and dynamic surface membrane blebbing / apoptotic body formation without immediate lytic dry-mass washout.
2. **`"necrosis"`** (lytic / oncotic cell death, including secondary necrosis): characterized by pre-lytic osmotic swelling or G2 arrest followed at `death_frame` by abrupt plasma-membrane rupture and rapid efflux of soluble intracellular dry mass, leaving a low-phase-density residual cell ghost without vigorous apoptotic blebbing.
3. **`"survival"`**: the tracked central cell remains viable throughout all `200` frames (`t = 0..199`) without undergoing apoptosis or lytic membrane rupture (note: viable cells may migrate, remodel lamellipodia, or undergo transient high-phase mitotic rounding and cytokinesis).

### Scoring Criteria (Binary `{0, 1}`)
A cell sequence `C01`–`C24` is counted as matched if and only if:
- Exact `fate` matches ground truth (`"apoptosis"`, `"necrosis"`, or `"survival"`), **and**
- When `fate == "survival"`, `death_frame` is `null`; when `fate` is `"apoptosis"` or `"necrosis"`, `death_frame` is a finite number in `[0, 199]` satisfying `|death_frame_pred - death_frame_gt| <= 6` frames (`<= 36 min`).

*(Schema rule: records where `fate == "survival"` has non-`null` `death_frame`, or where `"apoptosis"`/`"necrosis"` has `death_frame = null` or outside `[0, 199]`, are schema-invalid and receive `reward = 0`.)*

A submission passes (**`reward = 1`**) if and only if **all `24` cell records (`C01`–`C24`) are schema-valid** and **at least `19` of the `24` sequences** (`>= 19 / 24`) are simultaneously matched (`reward = 0` otherwise).

### Output Schema (`/workspace/answer.json`)
Write `/workspace/answer.json` as UTF-8 JSON containing only `"predictions"` mapping all `24` keys `"C01"` through `"C24"` (synthetic placeholder values shown below):

```json
{
  "predictions": {
    "C01": {
      "fate": "apoptosis",
      "death_frame": 110
    },
    "C02": {
      "fate": "necrosis",
      "death_frame": 85
    },
    "C03": {
      "fate": "survival",
      "death_frame": null
    }
  }
}
```
*(Include all 24 keys `"C01"` through `"C24"`; do not include duplicate keys, extra fields, `NaN`, or `Infinity`.)*
