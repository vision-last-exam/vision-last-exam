## Task

Compare the microscopic breech-face striation geometry, machining marks, and firing-pin/aperture-shear morphology (invariant to in-plane rotation, primer metal finish, and oblique lighting shadow direction) to attribute each of the 12 blind test cartridge cases (`case_01` .. `case_12`) to its exact source firearm (`firearm_A`, `firearm_B`, `firearm_C`, or `firearm_D`).

## Inputs

You are given **20 real high-resolution reflectance microscopy images** of fired 9mm cartridge case primers from 4 distinct same-model firearms (NIST Ballistics Toolmark Research Database, `DeKinder/Tulleners` study). All outer brass headstamp markings have been circularly masked out strictly inside the primer pocket ring so that only the primer breech-face impression, firing-pin crater, and aperture shear micro-toolmarks remain visible.

1. **Reference Firearms (2 fired cartridge cases per firearm — 1 ring-lit, 1 oblique side-lit)**:
   - `firearm_A`: `/workspace/references/firearm_A_ref_1_ring.png`, `/workspace/references/firearm_A_ref_2_side.png`
   - `firearm_B`: `/workspace/references/firearm_B_ref_1_ring.png`, `/workspace/references/firearm_B_ref_2_side.png`
   - `firearm_C`: `/workspace/references/firearm_C_ref_1_ring.png`, `/workspace/references/firearm_C_ref_2_side.png`
   - `firearm_D`: `/workspace/references/firearm_D_ref_1_ring.png`, `/workspace/references/firearm_D_ref_2_side.png`

2. **Blind Test Cartridge Cases (12 distinct fired rounds across varying ammunition brands, random in-plane rotations `25°–335°`, and mixed ring/side microscopy lighting)**:
   - `/workspace/test/case_01.png` .. `/workspace/test/case_12.png`

## Requirements

- `"assignments"` must contain exact keys `case_01` through `case_12`.
- Each value must be one of `["firearm_A", "firearm_B", "firearm_C", "firearm_D"]`.

## Output Format

Write your final answer to `/workspace/answer.json` in the following JSON format:

```json
{
  "assignments": {
    "case_01": "firearm_A",
    "case_02": "firearm_B",
    "case_03": "firearm_C"
  }
}
```

## Scoring

Reward is strict binary `{0, 1}`:
- `1` if and only if **all 12 out of 12** blind cartridge cases are attributed to their exact ground-truth source firearm.
- `0` otherwise.
