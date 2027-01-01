# Forensic Attribution of Deliberately Disguised Handwriting

Eight distinct writers (`writer_1` through `writer_8`, selected from a tightly matched pen-width and ink-intensity cohort) each produced four handwritten Dutch passages under controlled forensic collection protocols. All 32 uniform `1440 x 1152` metadata-stripped PNGs are provided in `/workspace/`:

1. **Known Multi-Style Reference Exemplars (`writer_i_a.png`, `writer_i_b.png`, `writer_i_c.png` for `i = 1..8`)**:
   - **`writer_i_a.png`**: natural copied passage containing shared target names, words, and monetary numerals (`Bob`, `David`, `postzegels`, `vijfhonderd (f 500,-)`, `tweehonderd (f 200,-)`, `driehonderd (f 300,-)`).
   - **`writer_i_b.png`**: natural spontaneous free-text passage describing a cartoon scene.
   - **`writer_i_c.png`**: natural **all-uppercase / block-letter** reference passage (`BOB`, `DAVID`, `DE`, `DUBLIN`, `R3`, `F 100,-`), supplied as a known forensic standard so examiners can compare canonical capital-letter and numeral allographs even when a suspect switches from cursive to upright print (or vice versa) during disguise.
   - All three images (`a`, `b`, `c`) for a given index `i` belong to the same known writer `writer_i`.

2. **Questioned Deliberately Disguised Passages (`disguised_1.png` through `disguised_8.png`)**:
   - Each of the same 8 writers copied a forensic test passage (`Nog dezelfde avond reden ze naar hun vrienden... Bob driehonderd (300) en David tweehonderd (200)... De reis was de moeite waard geweest.`) while **deliberately attempting to disguise their handwriting** (for example by flipping slant, switching between connected cursive and disconnected upright print, compressing/expanding scale, or exaggerating loops).
   - The mapping from `disguised_1`..`disguised_8` to `writer_1`..`writer_8` is an unknown **one-to-one bijection**.

## Objective

Perform forensic document examination across all 32 images in `/workspace/` — matching persistent individual micro-allograph constructions across natural cursive, spontaneous prose, and known block-capital exemplars (`writer_i_{a,b,c}`) rather than surface slant or global text density (focusing on invariant capital-letter forms `D`, `B`, `H`, `G`, `M`, `S`, numeral forms `2`, `3`, `5`, `0`, idiosyncratic lowercase letterforms such as split `d`, `h`-shaped `k`, open `n`/`a`, and pen-lift/loop habits) — to recover the exact one-to-one bijection mapping `disguised_1`..`disguised_8` to `writer_1`..`writer_8`.

## Output Format

Write a single JSON file to `/workspace/answer.json` with the exact top-level key `"disguised_to_writer"` (extra or duplicate keys are rejected), mapping `"disguised_1"`..`"disguised_8"` bijectively onto `"writer_1"`..`"writer_8"` (replace `"writer_X"` with the attributed writer ID):

```json
{
  "disguised_to_writer": {
    "disguised_1": "writer_X",
    "disguised_2": "writer_X",
    "disguised_3": "writer_X",
    "disguised_4": "writer_X",
    "disguised_5": "writer_X",
    "disguised_6": "writer_X",
    "disguised_7": "writer_X",
    "disguised_8": "writer_X"
  }
}
```

## Verification

Reward is strictly binary (`1` or `0`). `"disguised_to_writer"` must be a valid 1-to-1 bijection onto `{"writer_1", ..., "writer_8"}`, and **all 8 / 8** disguised attributions must match ground truth (`reward = 1`; uniform random bijection chance `1 / 8! = 0.00248%`).
