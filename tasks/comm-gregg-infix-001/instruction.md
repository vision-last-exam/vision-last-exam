## Task

**Reconstruct two intersecting shorthand indexes**

A concordance links 2,876 different English headwords in two print editions of the Gregg Shorthand Dictionary. The old file is organized by how an outline begins. The new file is organized by how it ends. Restore the link between the two printed forms of every word. There is no master list in alphabetic order.

## Inputs

### The two card files

Each grayscale sheet in /workspace/assets/ has eight columns of 192 by 144 pixel cells. Read left to right, then top to bottom starting at the upper left. Cell numbers start at 1 on each sheet. The final row can have unused white cells on the right. The scanned outlines retain their original scale.

- E sheets show the 1916 edition. Entries are grouped by **first stroke token** in the normalized archival spelling.
- L sheets show the 1930 edition. Entries are grouped by **last stroke token**.
- On each side, tokens with fewer than twenty-four entries are pooled into one miscellaneous sheet. Sheet names are arbitrary and independent between the two sides.
- Every individual sheet follows the same English alphabetical convention. Thus the entries shared by an E sheet and an L sheet occur in the same relative order on both. A sequence of links must be consistent with a single alphabetical order across all sheets.
- inventory.json gives the number of occupied cells on each sheet. No pairwise counts are recorded. There are no missing entries.

## Requirements

A pair shares both its English headword and its normalized shorthand spelling, each unique within the collection. The spelling and English text are omitted from the cards. Every entry has another headword with the same first and last stroke tokens and the same number of tokens. The two spellings differ at exactly one internal position. Thus the distinctive part of a form can be a tiny loop, a change of curvature inside a join or a short stroke surrounded by longer ones. The same two files can contain many such competing forms. Stroke weight, joins, slant and proportions vary between impressions.

## Output Format

Write /workspace/answer.json as a single UTF-8 JSON object with exactly the L sheet names in inventory.json. Give one array per L sheet in cell reading order. Each element must be the corresponding E sheet ID, a hyphen and its three-digit cell number, padded with leading zeros (Enn-ccc). Each occupied E cell must occur exactly once. The links must be consistent with the alphabetical order on every sheet. No duplicate keys, extra fields or prose.

## Scoring

Reward is 1 for the exact archival concordance and 0 otherwise.
