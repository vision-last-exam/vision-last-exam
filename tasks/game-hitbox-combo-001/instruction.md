## Task

Each of the 8 clips contains the complete execution of **one distinct** combo trial from the **12 candidate combo recipes (`R01`–`R12`)** listed below (**8 recipes match one clip each bijectively, and 4 recipes are distractors not present in the 8 clips**).

## Inputs

You are given **1 reference button-layout map** and **8 silent, fixed-camera 60 fps overhead handcam clips** (`710×310`, uniform duration `3.60 s` each, audio removed, gameplay and HUD cropped out) of a fighting-game player executing official combo trials on an all-button **HitBox** leverless arcade controller (no button LEDs):

- **Reference button map**: `/workspace/hitbox_button_map.png`
  - Left directional cluster: `←`, `↓`, `→` (top arc) and bottom thumb jump button `↑`, plus the lower-right `DASH` thumb button.
  - Right action cluster (2×4): Top row left-to-right `L`, `M`, `H`, `[unassigned]`; bottom row left-to-right `S1`, `S2`, `T`, `[unassigned]`.
- **8 blind silent handcam clips**: `/workspace/combo_01.mp4` through `/workspace/combo_08.mp4`

## Requirements

**Notation:**

- `L`, `M`, `H`, `S1`, `S2`, `T`: the labeled right-hand action buttons on `hitbox_button_map.png`.
- `←`, `↓`, `→`: directional buttons held simultaneously with an attack (e.g., `↓ + L` holds `↓` while pressing `L`).
- `(AIR)` / `IN AIR`: executed airborne after jumping with the thumb `↑` button.
- `↳`: chained follow-up press after the preceding special move.
- `ATTACK`: follow-up attack press (`L`, `M`, or `H`).
- `SUPER 1`: simultaneous `S1 + L/M/H` super input.

**Candidate Combo Recipes (`R01`–`R12`):**

- **`R01`**: `L` → `M` → `H` → `S1` → `↳ S1`
- **`R02`**: `L` → `M` → `H` → `↓ + H` → `L (AIR)` → `M (AIR)` → `H (AIR)` → `S2 (AIR)`
- **`R03`**: `L` → `L` → `M` → `H` → `↓ + T`
- **`R04`**: `L` → `M` → `H` → `→ + S1` → `↳ ATTACK`
- **`R05`**: `↓ + L` → `↓ + L` → `↓ + M` → `↓ + S2` → `→ + S1` → `↳ ATTACK` → `↓ + S2`
- **`R06`**: `← + H` → `→ + S1` → `↳ S1` → `↳ S1`
- **`R07`**: `→ + S1` → `↳ ATTACK` → `→ + S2` → `S1 (AIR)` → `S2 (AIR)`
- **`R08`**: `↓ + H` → `H (AIR)` → `S1 (AIR)` → `S2 (AIR)`
- **`R09`**: `↓ + L` → `↓ + L` → `↓ + M` → `↓ + S2`
- **`R10`**: `L` → `M` → `H` → `S1` → `↳ → + S1`
- **`R11`**: `IN AIR:` `M` → `H` → `S1` → `S2`
- **`R12`**: `M` → `H` → `↓ + H` → `M (AIR)` → `H (AIR)` → `S1 (AIR)` → `SUPER 1 (AIR)`

- Every key `combo_01` through `combo_08` must be present and map to a **distinct** recipe ID in `R01`–`R12` (no duplicate recipe IDs).

## Output Format

Write a JSON file to `/workspace/answer.json` mapping each clip `combo_01` through `combo_08` to its unique recipe ID (`R01`–`R12`):

```json
{
  "matches": {
    "combo_01": "R01",
    "combo_02": "R02",
    "combo_03": "R03",
    "combo_04": "R04",
    "combo_05": "R05",
    "combo_06": "R06",
    "combo_07": "R07",
    "combo_08": "R08"
  }
}
```

## Scoring

- Binary pass/fail (`1` or `0`): reward is `1` if and only if **all 8 out of 8** clips match the exact ground-truth recipe ID verified from the source combo-trial HUD.
