You are given **12 anonymized clinical brain MRI slices** (`/workspace/mri_01.png` through `/workspace/mri_12.png`, each standardized to `512×512`) spanning axial, sagittal, and coronal planes.

Evaluate intracranial lesion location (intra-axial parenchymal vs. extra-axial dural-based vs. sellar/suprasellar pituitary fossa), contrast enhancement pattern, mass effect, perilesional edema, and midline shift to classify each MRI case into exactly one of the **4 clinical diagnostic classes** (balanced: 3 cases per class):

- `"glioma_tumor"`
- `"meningioma_tumor"`
- `"no_tumor"`
- `"pituitary_tumor"`

Write `/workspace/answer.json` with the exact schema:

```json
{
  "diagnoses": {
    "mri_01": "<diagnosis>",
    "mri_02": "<diagnosis>",
    "...": "...",
    "mri_12": "<diagnosis>"
  }
}
```

Requirements:

- **Reward = 1** if **all 12/12** cases match the exact ground-truth diagnosis; **0** otherwise.
