# Evidence for the eight manuscript lines

**Result.** Three saved GPT-6.3 Astra High answers failed the submitted verifier.
Giving full credit for any one entire line still leaves all three above the
13.5-point limit. Multiple concessions across lines can change that result.

Run `python3 -B authoring/replay.py` from the task root. It reads the three
[answer arrays](trials.json), compares an independent alignment with the
submitted judge and prints the counterfactual scores below. The Docker build
copies only the two photographs. The reviewer files stay outside the agent workspace.

## Source checks

[A](../environment/assets/A.jpg) contains lines 13–16 of scan 0010.
[B](../environment/assets/B.jpg) contains lines 1–4 of scan 0012.
The [derivation table](../solution/derivation.md) gives the ALTO line IDs,
transcriptions, base letters and each ordered entry. The [source guide](README.md)
gives crop coordinates, hashes and regeneration commands.

All eight ALTO baseline endpoint pairs matched the prompt after subtracting the crop offsets.
The eight selected ALTO strings and the corresponding TXT lines agree code point by
code point. Rebuilding the entries gave 31 M, 15 S, 13 V, 7 E, 6 C, 4 D, 4 U and 1 R.
Every allowed attachment matched the judge. For example, B1 #9 is `mpMsi`.
Moving the mark one base letter left or right also accepts `tmMps` or `psMic`.

**Limits of the evidence.** Both exports come from one transcription project.
A broader check of scans 0010–0012 found 14 differences at line level outside
the requested lines. None affected the cited comparison lines. The
[project paper, pp. 7–10](https://malamatenia.github.io/pdfs/cremma-medii-aevi.pdf#page=7)
explains how the transcribers represented extended strokes, contractions and
superscripts. The eight scoring classes are a task-specific reduction.
No second independent palaeographer has adjudicated these readings.

## Seven visual comparisons

A1–A4 and B1–B4 are numbered within the two excerpts. Entry numbers start at 1.
For the coordinates below, open [A.jpg](../environment/assets/A.jpg) or
[B.jpg](../environment/assets/B.jpg) at full size. The x ranges are approximate
pixel locations measured from the left edge. Comparison locations on
[scan 0010](https://github.com/HTR-United/CREMMA-Medieval-LAT/blob/292525969ad98380b398e6606a9c2a36d51913ae/data/Phi_10a135/6025_0010-0.jpg)
and [scan 0011](https://github.com/HTR-United/CREMMA-Medieval-LAT/blob/292525969ad98380b398e6606a9c2a36d51913ae/data/Phi_10a135/6025_0011-0.jpg)
use the uncropped source images. These examples come from the same volume.
The comparison does not assume that every page was written by one hand.

| Target | Compare with | What to inspect |
|---|---|---|
| B1 #9, x 2010–2430 | Scan 0011, line 7, x 2890–3310, y 1429–1628 | Both transcriptions put U+033E above a p. The target curl is rounder. The source supports M but shape alone is inconclusive. |
| B1 #11, x 2227–2638 | B2 opening p, x 125–536 | Distinguish the raised U sign on p from the preceding curl on c. The nearby marks #9–11 have separate hosts. |
| A1 #12–14, x 2400–2800 | Scan 0010, line 8, x 2805–3205, y 1905–2096 | The source places U+0303 on o and on the following hooked q. Are these two marks, or one continuous stroke? The prompt counts a continuous stroke once. All three answers gave S,V here in place of M,S,M. |
| A1 #7–8, x 1110–1502 | Scan 0010, line 6, x 1160–1552, y 1537–1736 | The diagonal on the comparison s is clearer. In the target it touches a descending tail. The reference records S and D. All three answers retained only D here. |
| A3 #4 and #6, x 516–885 | A2 #1, x 178–547 | Two small strokes over a and q are assigned separately. A single superscript can also have a two-part shape, as in A2. All three answers omitted the first M. |
| B2 #8–9, x 1987–2675 | B3, x 1519–2207 | Compare the long s and raised vowels with the more crowded B2 strokes. All three answers included extra S codes near the overlapping letters. |
| B2 #10, x 2640–3005 | A2 #5, x 1410–1775 | Compare the final 7-like et with the curved con sign. All three answers ended B2 with `isCde` in place of `nsEde`. Both the initial context letter and the sign differed. |

## Deductions by line

Each missing or extra sign costs 1. A wrong sign class costs 1. With the
correct sign, one wrong context letter costs 0.5 and two or more cost 1.
The verifier minimizes cost independently for each line. Multiple optimal
alignments are possible. A mismatch in one base letter can affect several entries.

| Line | Signs | Trial 1 | Trial 2 | Trial 3 |
|---|---:|---:|---:|---:|
| A1 | 14 | 5.5 | 4 | 4 |
| A2 | 12 | 1 | 1 | 1 |
| A3 | 9 | 1 | 2 | 1 |
| A4 | 6 | 1 | 1 | 1 |
| B1 | 15 | 7.5 | 8 | 8 |
| B2 | 10 | 6 | 6.5 | 7.5 |
| B3 | 9 | 0 | 0 | 0 |
| B4 | 6 | 0.5 | 1 | 1 |
| **Total** | **81** | **22.5** | **23.5** | **23.5** |

## Sensitivity to alternative readings

These are retrospective diagnostics on the same answers. The submitted judge
uses only the original rule. The threshold is 17% of 81, or 13.77. Scores move
in half-point steps, so 13.5 passes and 14 fails. All scenarios keep the original
denominator and re-optimize each affected line.

| Assumption | Trial 1 | Trial 2 | Trial 3 |
|---|---:|---:|---:|
| Ignore a missing B1 #9 | 21.5 | 22.5 | 22.5 |
| Give full credit for the highest-cost line in each trial (B1) | 15 | 15.5 | 15.5 |
| Waive five specified entries | 17.5 | 18.5 | 18.5 |
| Waive six specified entries | 16.5 | 17.5 | 17.5 |
| Waive nine specified entries | **13.5** | 14.5 | 14.5 |
| Ignore all context letters and compare sign sequences only | 14 | 15 | 18 |
| Treat M and U as interchangeable | 22 | 22 | 22 |
| Treat M and V as interchangeable | 20.5 | 21.5 | 20.5 |
| Combined relaxations plus four omissions | 14.5 | 16 | 14 |
| Combined relaxations plus five omissions | **13.5** | 15 | **13** |

- A waiver allows a deletion or any single replacement at zero cost. Insertions
  still cost 1. The five locations are A1 #7 and #12, A3 #4, B1 #9 and #11.
  The sixth is A1 #14. The nine-entry case adds B2 #8–10.
- The combined test allows floating marks within two positions, merges M/V and
  C/E, and accepts u/n, c/t and e/o interchangeably. It first waives only the
  deletion cost for the five locations except B1 #9, then includes B1 #9.
- The highlighted passes require several assumptions at once. The scenarios
  illustrate sensitivity and do not establish that the reference is wrong at
  those locations. The most useful further review would independently count
  the overmarks at the end of A1 and distinguish the adjacent marks in B1 and B2.
