## Task

Classify each lesion into its exact histopathological diagnosis from the following 6 clinical categories (balanced: 2 cases per category):
- `melanoma` (malignant melanoma)
- `basal_cell_carcinoma` (BCC)
- `actinic_keratosis` (actinic keratosis / intraepithelial carcinoma)
- `benign_keratosis` (benign keratosis-like lesions: seborrheic keratosis / solar lentigo / lichen-planus-like keratosis)
- `dermatofibroma`
- `melanocytic_nevus` (benign melanocytic nevus)

## Inputs

You are performing blind clinical dermoscopy diagnosis on 12 anonymized dermatoscopic skin lesion images in `/workspace/images/`:
- `/workspace/images/lesion_01.jpg` through `/workspace/images/lesion_12.jpg` (all standardized to `600×450` pixels).

## Requirements

Choose one diagnosis per lesion.

## Output Format

Write `/workspace/answer.json` with this exact JSON schema:

```json
{
  "diagnoses": {
    "lesion_01": "<category>",
    "lesion_02": "<category>",
    ...
    "lesion_12": "<category>"
  }
}
```

## Scoring

The reward is `1` if every requested entry is correct and `0` otherwise.
