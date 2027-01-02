# Stereoscopic 3D Coronary Angiography Cross-Projection Patient Bijection

## Overview

You are given silent clinical X-ray coronary cine-angiography videos (`448x448`, `15 fps`, `18` frames = `1.20 s`) of human Left Coronary Artery (LCA) vascular trees acquired on a single-plane C-arm angiography system under `/workspace/`:

- `/workspace/references/`: Two labeled reference patient pairs (`ref1_rao.mp4` <-> `ref1_lao.mp4`, and `ref2_rao.mp4` <-> `ref2_lao.mp4`) showing how a 3D Left Coronary Artery tree projects across a roughly `40°-65°` horizontal C-arm swing from a Right Anterior Oblique Cranial (`RAO-Cranial`, ~`20°-45°` RAO, `15°-35°` Cranial) projection to a Left Anterior Oblique Cranial (`LAO-Cranial`, ~`5°-30°` LAO, `15°-35°` Cranial) projection.
- `/workspace/rao/`: Ten blind RAO-Cranial LCA cine videos (`rao_01.mp4` through `rao_10.mp4`), one per patient.
- `/workspace/lao/`: Ten independently shuffled LAO-Cranial LCA cine videos (`lao_A.mp4` through `lao_J.mp4`) of the exact same ten patients.

Each patient's RAO-Cranial and LAO-Cranial runs were captured during separate contrast injections roughly 1-3 minutes apart, so cardiac phase and contrast bolus arrival timing are not synchronized between views, and table pan shifts the 2D field of view between runs. All videos have been center-cropped to remove collimator borders, globally intensity-normalized, and stripped of DICOM/container metadata.

## Task

Recover the exact 1-to-1 bijection mapping every RAO-Cranial clip (`rao_01` through `rao_10`) to the LAO-Cranial clip (`lao_A` through `lao_J`) of the exact same patient's 3D Left Coronary Artery tree.

## Output Format

Write your final answer as valid JSON to `/workspace/answer.json` with a single top-level object `"mapping"` containing all 10 keys (`"rao_01"` through `"rao_10"`), each mapped to a distinct value in `{"lao_A", ..., "lao_J"}`:

```json
{
  "mapping": {
    "rao_01": "<lao_id>",
    "rao_02": "<lao_id>",
    "rao_03": "<lao_id>",
    "rao_04": "<lao_id>",
    "rao_05": "<lao_id>",
    "rao_06": "<lao_id>",
    "rao_07": "<lao_id>",
    "rao_08": "<lao_id>",
    "rao_09": "<lao_id>",
    "rao_10": "<lao_id>"
  }
}
```

## Evaluation Criteria

- `/workspace/answer.json` must be valid JSON with no duplicate keys and no extra top-level or nested keys.
- `"mapping"` must be a complete 10-to-10 bijection from `{"rao_01", ..., "rao_10"}` onto `{"lao_A", ..., "lao_J"}`.
- Scoring is strict binary (`1` if and only if all `10/10` patient pairings match ground truth exactly, otherwise `0`).
