## Task

Reconstruct the readings of a lost Greek epigraphic register. A.jpg, B.jpg and C.jpg each have nine horizontal rows. A is from one site and B and C are from a second site. In every row the left photograph shows the original writing. The right repeats it with a thin outline around each group of letters to be read. Read only those outlined groups, from left to right. Their outlines alternate red and blue, starting with red. Ignore anything outside the outlines. The two copies have identical scale.

## Inputs

`/workspace/A.jpg`, `/workspace/B.jpg`, and `/workspace/C.jpg`

The numbers of groups per row, from top down, are
A   4 3 3 6 4 2 8 6 11
B   6 4 7 7 3 3 7 7 8
C   6 10 5 7 7 8 6 4 5

Here is the total number of occurrences of each letter over all 27 rows together. This is a reading aid, not a separate scoring condition.
Α23 Β4 Γ5 Δ3 Ε13 Ζ1 Η10 Θ4 Ι15 Κ5 Λ4 Μ5 Ν18 Ξ2 Ο26 Π12 Ρ16 Σ16 Τ7 Υ15 Φ1 Χ3 Ω1

## Requirements

Give the one to four letters represented by each group in their order in the word. Watch for shared strokes, inserted or superscript letters, conventional scribal signs and cursive forms. Some excerpts contain shortened words. Do not supply missing letters from the full word. Preserve the actual spelling, even for homophones and names. Ignore accents, breathings, abbreviation bars and punctuation. Use uppercase Greek ΑΒΓΔΕΖΗΘΙΚΛΜΝΞΟΠΡΣΤΥΦΧΨΩ with Σ for lunate and final sigma. Separate adjacent groups with one ASCII period. For example, a row containing a single Κ, a combined ΑΙ and a final Σ would read "Κ.ΑΙ.Σ".

## Output Format

Write /workspace/answer.json as a JSON object with exactly the keys "A", "B", "C". Each value must be an array of nine strings in top-to-bottom order. Use one string per row with periods as shown and no spaces.

Submit a single UTF-8 JSON file (at most 1 MiB) with unique object keys and finite numbers. Use exactly the stated schema. Object key order and whitespace do not matter.

## Scoring

All 27 rows must match exactly, including each letter and every group boundary.
