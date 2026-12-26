# Low-Photon 16-Bit Monochrome Playing-Card Radiometric Inversion & Poker Hand Decoding

You are given **19 lossless 16-bit (`uint16`) single-channel monochrome scientific camera images** in `/workspace/assets/`:

1. **Radiometric Calibration Phantoms (`/workspace/assets/phantoms/`)**:
   - `phantom_reference.png` (`400 x 1125`, 16-bit `uint16`): Reference low-noise calibration acquisition of a 5-step vertical grayscale phantom (brightest step 1 at top to darkest step 5 at bottom).
   - `phantom_regime_A.png`, `phantom_regime_B.png`, `phantom_regime_C.png` (`400 x 1125`, 16-bit `uint16`): Co-registered acquisitions of the exact same 5-step grayscale phantom captured under three distinct degraded sensor exposure / ISO gain regimes (`regime_A`, `regime_B`, `regime_C`). Notice that two regimes are severely underexposed (occupying only the bottom ~12–15% of the 16-bit `[0, 65535]` dynamic range, appearing nearly black in unstretched 8-bit previews) and differ sharply in photon/electronic noise variance and nonlinear tone response.
   - `/workspace/assets/calibration_layout.json` specifies the exact canonical interior rectangle `[x0:x1, y0:y1]` of each of the 5 grayscale steps (`step_index` 1..5) and the exact piecewise-linear radiometric transfer definition $T_R(z)$ mapping raw `uint16` ADU under regime $R \in \{\text{regime\_A}, \text{regime\_B}, \text{regime\_C}\}$ back to the reference `phantom_reference.png` ADU scale.

2. **Three 5-Card Poker Hands (`/workspace/assets/hands/hand_{1,2,3}/card_{1..5}.png`)**:
   - 15 distinct number cards (drawn without replacement from a standard 52-card deck, ranks `2` through `10` or `A` — no court cards `J/Q/K` appear), organized into three 5-card poker hands (`hand_1`, `hand_2`, `hand_3`).
   - Each card tile was captured in **single-channel 16-bit monochrome** under one of `{regime_A, regime_B, regime_C}` and rotated counter-clockwise by an unknown multiple of $90^\circ$ (`0`, `90`, `180`, or `270` degrees; portrait tiles are `400 x 630`, landscape tiles are `630 x 400`).
   - Because all images are **single-channel monochrome**, red suits (`H` = Hearts, `D` = Diamonds) and black suits (`S` = Spades, `C` = Clubs) have **no RGB color channels**; they differ physically in monochrome pigment reflectance (red azo ink vs. black carbon ink on the calibrated reference ADU scale) and geometrically in pip silhouette morphology (`S` cordate with stem, `C` trefoil with stem, `H` cleft cordate without stem, `D` four-cusp diamond).

---

## Required Tasks

For every card tile `hand_i/card_j` (`i in 1..3`, `j in 1..5`):

1. **Sensor Regime Identification (`regime`)**:
   Identify which acquisition regime (`"regime_A"`, `"regime_B"`, or `"regime_C"`) produced that card tile by matching its raw card-stock ADU level and spatial noise statistics against `phantom_regime_{A,B,C}.png`.

2. **Nonlinear Radiometric Calibration (`calibrated_ink_ratio`)**:
   Using the piecewise-linear inverse transfer curve $T_R(z)$ calibrated from `phantom_<R>.png` $\to$ `phantom_reference.png` (defined in `/workspace/assets/calibration_layout.json`), compute the card's calibrated reference-scale ink-to-stock reflectance ratio:
   $$\text{calibrated\_ink\_ratio} = \frac{T_R(I_{\text{pip}})}{T_R(I_{\text{stock}})}$$
   where $I_{\text{pip}}$ is the mean raw `uint16` intensity over the interior core of the card's central pips (excluding anti-aliased edges and small corner index glyphs) and $I_{\text{stock}}$ is the mean raw `uint16` intensity over the unprinted white card-stock plateau.

3. **Exact Card Identity (`card_code`)**:
   Decode the card's rank (`"A"`, `"2"`, `"3"`, `"4"`, `"5"`, `"6"`, `"7"`, `"8"`, `"9"`, `"10"`) and suit (`"S"`, `"C"`, `"H"`, `"D"`), formatted as `<RANK><SUIT>` (for example `"10D"`, `"9H"`, `"6C"`, `"8S"`). Watch out for $180^\circ$/$90^\circ$/$270^\circ$ rotations on `"6"` vs. `"9"` — verify rank via actual central pip count!

4. **5-Card Poker Hand Classification & Strict Ranking**:
   - Classify each 5-card hand (`hand_1`, `hand_2`, `hand_3`) into its standard 5-card poker hand category from:
     `{"straight_flush", "four_of_a_kind", "full_house", "flush", "straight", "three_of_a_kind", "two_pair", "one_pair", "high_card"}`.
   - Order all three hands from **strongest (winner) to weakest** in `ranking_strongest_to_weakest` under standard poker rules.

---

## Output Format

Write `/workspace/answer.json` with the exact structure below (no duplicate JSON keys, all 15 card keys `"hand_1/card_1"` .. `"hand_3/card_5"` present):

```json
{
  "cards": {
    "hand_1/card_1": {
      "regime": "regime_C",
      "card_code": "5D",
      "calibrated_ink_ratio": 0.489
    },
    "hand_1/card_2": {
      "regime": "regime_A",
      "card_code": "10D",
      "calibrated_ink_ratio": 0.374
    }
  },
  "hands": {
    "hand_1": "flush",
    "hand_2": "full_house",
    "hand_3": "straight"
  },
  "ranking_strongest_to_weakest": ["hand_2", "hand_1", "hand_3"]
}
```

### Grading Rule (Binary `{0, 1}`)
Your submission receives `reward = 1` if and only if **all** of the following hold simultaneously:
- All **15 / 15** cards have the exact `regime` (`"regime_A"`, `"regime_B"`, or `"regime_C"`).
- All **15 / 15** cards have `calibrated_ink_ratio` within **$\\pm 0.030$** absolute tolerance of ground truth.
- All **15 / 15** cards have the exact `card_code` (`<RANK><SUIT>`).
- All **3 / 3** hands have the exact poker category and `ranking_strongest_to_weakest` matches the exact strongest-to-weakest hand order.
