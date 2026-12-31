## Task

Diagnose the exact clinical pathology class for all 10 cases (`case_01` through `case_10`).

## Inputs

The silent video `/workspace/input.mp4` (`35.0 s`) presents 10 anonymized clinical short-axis **Cardiac Cine MRI** studies (`case_01` through `case_10`), each preceded by a `0.5 s` title slate followed by `3.0 s` showing **2 complete synchronized cardiac cycles** across 6 short-axis slices spanning from base (`Slice 1/6`) to apex (`Slice 6/6`). The in-plane physical pixel spacing (`mm/px`) and inter-slice spacing (`mm`) are shown in the header of each study.

- Input video: `/workspace/input.mp4`

## Requirements

Each study belongs to exactly one of the 5 standard clinical cardiac pathology groups (with **2 studies per class** across the 10 cases):
- `"NOR"`: Normal cardiac function and anatomy
- `"MINF"`: Previous myocardial infarction (regional wall-motion abnormality / akinesia or dyskinesia with reduced LVEF)
- `"DCM"`: Dilated cardiomyopathy (globally dilated left ventricle with markedly reduced LVEF, without focal infarct thinning)
- `"HCM"`: Hypertrophic cardiomyopathy (markedly thickened left ventricular myocardium with normal/high LVEF)
- `"RV"`: Abnormal right ventricle (markedly dilated right ventricle and/or reduced right-ventricular ejection fraction)

## Output Format

- Output file: `/workspace/answer.json`

Write a JSON object to `/workspace/answer.json` with the following exact schema:

```json
{
  "diagnoses": {
    "case_01": "<NOR|MINF|DCM|HCM|RV>",
    "case_02": "<NOR|MINF|DCM|HCM|RV>",
    "case_03": "<NOR|MINF|DCM|HCM|RV>",
    "case_04": "<NOR|MINF|DCM|HCM|RV>",
    "case_05": "<NOR|MINF|DCM|HCM|RV>",
    "case_06": "<NOR|MINF|DCM|HCM|RV>",
    "case_07": "<NOR|MINF|DCM|HCM|RV>",
    "case_08": "<NOR|MINF|DCM|HCM|RV>",
    "case_09": "<NOR|MINF|DCM|HCM|RV>",
    "case_10": "<NOR|MINF|DCM|HCM|RV>"
  }
}
```

## Scoring

The reward is `1` if every requested entry is correct and `0` otherwise.
