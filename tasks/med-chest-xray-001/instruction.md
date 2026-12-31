## Task

Evaluate pulmonary parenchyma transparency, focal lobar consolidation / air bronchograms (classic for bacterial pneumonia), diffuse bilateral interstitial/perihilar infiltrates (classic for viral pneumonia), and clear costophrenic angles (normal) to classify each radiograph into exactly one of the **3 clinical classes** (balanced: 4 cases per class):

- `"bacterial_pneumonia"`
- `"viral_pneumonia"`
- `"normal"`

## Inputs

You are given **12 anonymized anterior-posterior clinical chest X-ray radiographs** (`/workspace/cxr_01.png` through `/workspace/cxr_12.png`, each standardized to `768×640`).

## Requirements

Use one of the three listed labels for each image.

## Output Format

Write `/workspace/answer.json` with the exact schema:

```json
{
  "diagnoses": {
    "cxr_01": "<diagnosis>",
    "cxr_02": "<diagnosis>",
    "...": "...",
    "cxr_12": "<diagnosis>"
  }
}
```

## Scoring

- **Reward = 1** if **all 12/12** cases match ground truth; **0** otherwise.
