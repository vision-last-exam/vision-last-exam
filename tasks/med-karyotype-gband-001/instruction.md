# Clinical Prenatal G-Banded Metaphase Chromosome Karyotyping

## Objective

You are given **10** brightfield clinical prenatal human G-banded metaphase spreads under `/workspace/spreads/`:

- `/workspace/spreads/spread_01.png` through `/workspace/spreads/spread_10.png`

Each image captures a complete **46-chromosome** normal human diploid metaphase spread (`46,XX` or `46,XY`; chromosomal sex is not disclosed for any spread). Chromosomes appear at arbitrary in-plane orientations, natural curvatures, and cell-specific mitotic condensation levels; some spreads also contain background interphase nuclei or debris.

For each spread, `/workspace/queries.json` lists **6** queried chromosome probes (`P01` through `P06`; **60** probes total). Each probe specifies an integer pixel coordinate `{"x": <int>, "y": <int>}` in image pixel coordinates (origin `(0, 0)` at top-left, `+x` rightward, `+y` downward) that lies strictly on the chromatin body of a single isolated, non-overlapping metaphase chromosome.

For every probe, determine the exact **24-class ISCN human chromosome identity** by combining:
1. High-resolution Giemsa (G-band) dark/light landmark patterns along the short (`p`) and long (`q`) arms and centromeric constriction ratio (centromeric index);
2. Relative chromosome length calibrated against the full 46-chromosome spread in the same image (mitotic condensation varies across spreads);
3. Homologous-pair matching and global diploid conservation (`2` copies of each autosome `1`–`22`, plus either `XX` or `XY`).

Note that two probes within the same spread may occasionally query both homologs of the same chromosome pair.

## Allowed Chromosome Labels (24 Classes)

Each predicted value must be an exact **JSON string** from the following 24-class ISCN set (Denver group reference included for clarity):

- **Group A** (large metacentrics / submetacentric): `"1"`, `"2"`, `"3"`
- **Group B** (large submetacentrics): `"4"`, `"5"`
- **Group C** (medium submetacentrics): `"6"`, `"7"`, `"8"`, `"9"`, `"10"`, `"11"`, `"12"`
- **Group D** (medium acrocentrics): `"13"`, `"14"`, `"15"`
- **Group E** (short metacentric / submetacentrics): `"16"`, `"17"`, `"18"`
- **Group F** (short metacentrics): `"19"`, `"20"`
- **Group G** (very short acrocentrics): `"21"`, `"22"`
- **Sex chromosomes**: `"X"`, `"Y"`

Do **not** use integers (e.g., `7`), Denver prefixes (e.g., `"C7"`), `"chr"` prefixes (e.g., `"chr7"`), lowercase sex letters (`"x"`, `"y"`), or extra whitespace.

## Required Output Format

Write your predictions to `/workspace/answer.json` as strict UTF-8 JSON with the exact structure below (placeholders shown):

```json
{
  "spreads": {
    "spread_01": {
      "P01": "<chromosome_label>",
      "P02": "<chromosome_label>",
      "P03": "<chromosome_label>",
      "P04": "<chromosome_label>",
      "P05": "<chromosome_label>",
      "P06": "<chromosome_label>"
    },
    "spread_02": {
      "P01": "<chromosome_label>",
      "P02": "<chromosome_label>",
      "P03": "<chromosome_label>",
      "P04": "<chromosome_label>",
      "P05": "<chromosome_label>",
      "P06": "<chromosome_label>"
    }
  }
}
```

Include all 10 spreads (`spread_01` through `spread_10`) and all 6 probes (`P01` through `P06`) per spread.

## Grading & Strict JSON Rules

- **Binary scoring `{0, 1}`**: `reward = 1` if and only if **all 60 of 60** queried chromosomes across all 10 spreads exactly match the clinical cytogenetics ground truth; otherwise `reward = 0`.
- **Strict JSON validation**: The verifier rejects missing or extra top-level/spread/probe keys, duplicate JSON object keys, whitespace-colliding object keys (e.g. `"P01"` and `" P01 "`), non-standard numeric constants (`NaN`, `Infinity`, `-Infinity`), non-string label values, and any label outside the exact 24 allowed strings above.
