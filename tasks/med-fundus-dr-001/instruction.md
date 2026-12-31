## Task

Grade each retina on the standard **International Clinical Diabetic Retinopathy (ICDR) 5-level scale** (`0` through `4`):
- `0`: **No DR** — normal retina, no microaneurysms or hemorrhages
- `1`: **Mild NPDR** — microaneurysms only
- `2`: **Moderate NPDR** — more than microaneurysms (dot/blot hemorrhages, hard exudates, cotton-wool spots), less than severe NPDR
- `3`: **Severe NPDR** — extensive intraretinal hemorrhages, venous beading, or prominent intraretinal microvascular abnormalities (IRMA), without neovascularization
- `4`: **Proliferative DR (PDR)** — neovascularization, fibrous proliferation, vitreous/preretinal hemorrhage, or laser panretinal photocoagulation scars

## Inputs

You are performing blind clinical ophthalmology staging of Diabetic Retinopathy (DR) on 10 anonymized color retinal fundus photographs in `/workspace/images/`:
- `/workspace/images/case_01.jpg` through `/workspace/images/case_10.jpg` (each `1024×683` pixels).

## Requirements

The 10 cases are balanced across all 5 severity grades (2 cases per grade `0`..`4`).

## Output Format

Write `/workspace/answer.json` with this exact JSON schema (integer grade `0`..`4` per case):

```json
{
  "grades": {
    "case_01": 0,
    "case_02": 0,
    ...
    "case_10": 0
  }
}
```

## Scoring

The reward is `1` if every requested entry is correct and `0` otherwise.
