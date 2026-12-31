# Reproducing the evidence

The current task is V6.1. The V6 pilot and V6.1 use the same JPEG, layout, 28 queries and expert-derived line references. Only the pilot required a perfect index. The submitted task retains the two-association transcription allowance from the original PR. Both versions require exact placement.

## Does the second face help?

In the original task a reader could make two lists and concatenate them. Here every fragment has two photographs mixed into a single contact sheet. A candidate next to the right edge of a front photograph must also agree with the opposite edge on the back, after reflection. Each photograph can be used only once. For example, in front coordinates the right neighbor of pair 46/350 is 431/8. The true join ranks eighth using only the front edge and fourth using only the back edge, but first when the two scores are added.

The following diagnostic gives the matcher the true pairs and orientation in advance. It compares each internal join against all 255 possible neighbors, using the correlation of three-pixel edge bands on the raw photographs. The candidate set is identical in the three conditions. A tie is not counted as a first-place match.

| True joins ranked first | Front only | Back only | Both | First only after combining |
|---|---:|---:|---:|---:|
| Horizontal, 240 | 120 | 105 | 185 | 31 |
| Vertical, 240 | 80 | 80 | 115 | 20 |
| All, 480 | 200 | 185 | 300 | 51 |

This is a local test with privileged alignment. It measures complementary visual information, not full puzzle accuracy or a lower bound on human performance. Full reconstruction uses the separate [image-only solver](../orient.py), including uncertainty about pairing and rotation. Neither test proves that no alternative arrangement is possible. Looking up entries on each face separately is still possible after reconstruction.

## Local blind tests

Each new run used a fresh Docker workspace with no network, a Codex CLI agent, terminal and local image inspection, and web search disabled. The solver received the prompt and public input only. It had no reference, source scans, annotation files, verifier, other answers or scoring feedback. The xhigh runs below are separate from the Harbor oracle and nop checks.

| GPT-6.3 Astra xhigh | IDs | Exact queries | True hits | Missing | Extra | Reward as run |
|---|---:|---:|---:|---:|---:|---:|
| [v6](./v6/run.json) | 512/512 | 24/28 | 98/104 | 6 | 4 | 0 |
| [v6.1](./v6.1/run.json) | 512/512 | 23/28 | 100/104 | 4 | 3 | 0 |

### v6 · [answer](v6/answer.json) · [original score](v6/report.json) · [differences](v6/metrics.json)

50/56 query-face lists were exact. The solver supplied 102 associations. F and B denote the upright front and back. A wrong line costs both an omission and an addition.

| Entry | Missing | Extra |
|---|---|---|
| Q8 `الطلاق` | B22, F19 | B12, B21 |
| Q19 `المجيب` | — | F24 |
| Q20 `المدونه` | B4, B6, B32 | — |
| Q28 `بينهما` | B23 | F15 |

### v6.1 · [answer](v6.1/answer.json) · [original score](v6.1/report.json) · [differences](v6.1/metrics.json)

50/56 query-face lists were exact. The solver supplied 103 associations. F and B denote the upright front and back. A wrong line costs both an omission and an addition.

| Entry | Missing | Extra |
|---|---|---|
| Q5 `احتمال` | B6 | — |
| Q16 `البناء` | — | F29 |
| Q20 `المدونه` | B6, B32, F29 | — |
| Q22 `النساء` | — | F32 |
| Q28 `بينهما` | — | F15 |

The original V6 report counts 12 mismatched list positions because omissions shift later elements. Comparing sets gives six missing and four extra associations. That same saved answer also scores zero with the original allowance restored. Its replay is not another trial.

## Check the lines

[Full-width lines](lines.jpg) · [Source transcriptions and normalized strings](lines.json). Each strip comes from the actual JPEG put back into reading order. Vertical bounds come from the RASAM MainZone polygons with six pixels of surrounding context. Adjacent lines can be partly visible. The transcription record for each entry identifies the line tested.

- Q5. B6 contains the requested string `احتمال` inside `احتمالات`. The matching rule includes embedded occurrences.
- Q8. F19 and B22 contain `الطلاق`. B21 contains `طالق` twice, which lacks the requested spelling. B12 also lacks the normalized target.
- Q16. The source gives `البقاء` on F29, with no occurrence of `البناء`.
- Q19. F24 does not contain `المجيب`. The matching lines are F26, F27, B3 and B8.
- Q20. `المدونة` on F29, B4, B6 and B32 becomes `المدونه` by the stated letter fold.
- Q22. The original PAGE transcription has `السماء` on F32, which does not yield the query `النساء`. No scholarly reading was changed.
- Q28. F15 has `بينها`, missing the mīm in `بينهما`. B23 has the requested form.

Even removing all three additions as a sensitivity check would leave four V6.1 omissions, above the two-association allowance. This check changes no labels or grades. These are observable discrepancies. An answer alone cannot establish whether a misread, line-number shift or copying error caused them.

## Reproduce from the task root

```
python3 -B authoring/replay.py
python3 -B authoring/seams.py
python3 -B authoring/inspect_lines.py INPUT NEW_DIRECTORY
```

The first command checks the submitted grading boundaries and replays both answers with their original verifiers and the current one. The second reproduces [the controlled comparison](../seams.json). The last needs the two external XML files described in [source instructions](../README.md). Those instructions also cover image-only reconstruction, a separate check against the two source scans, and two implementations of the line lookup.

## Previous versions

The [original task and verifier](https://github.com/cdb342/vision-last-exam/tree/f48e887daab91f8e6400fd2363e8247560eea8fe/tasks/comm-arabic-concordance-001) remain in Git history. Its three [xhigh runs](../astra-xhigh/) scored 1, 0, 1. Earlier High trials scored 0, 0, 0. See the PR for their complete error lists. The following reconstruction-only pilots did not ask for the index. Each includes the separate prompt, answer, input hashes and report. Their images are not part of the current task.

| Pilot | Task | xhigh |
|---|---|---:|
| [V2](v2/) | 12 × 12, aligned duplex exposures | 1/1 |
| [V3](v3/) | 12 × 12, camera placement variation | 1/1 |
| [V4](v4/) | 16 × 16, fragments with missing exposures | 1/1 |
| [V5](v5/) | 400 mixed photographs, some single-sided | 1/1 |
