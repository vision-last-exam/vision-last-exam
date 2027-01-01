### Reading the rolls

The [READ release](https://doi.org/10.5281/zenodo.1164045) contains PAGE transcriptions paired with photographs. In both supplied archives, find the stretches beginning with the meeting formula and ending in *Rat gehalten* or a variant. The builder's complete selection rule is a folded starting and ending string within 30 text lines, spanning at most two successive page numbers. This defines a set of excerpts, not a claim to have recovered every meeting. The task concerns the order of these written names, not civic rank or actual seating.

Look for the surname at the end of each name group. Commas, the dative and the list's final *vnd* can help separate neighbours. For Schgrafer and Waffner go back to the first name, sometimes on the preceding line. For example R01 starts with Pennzinger and Rottenbuecher, then David Waffner, Hans Schgrafer, Haim and Lacheman, then Cristoff Waffner and Jeronimus Schgrafer. Its ending contains a dotted-under Horwarter followed by Feichtner and Horwarter. Apply the last-mention rule in the question, yielding C before G. Taking the first would create a spurious extra exception. R02 has *Hannsen Wald*. The *Gerichtsanwald(en)* wording with Töpsl in R20–22 contributes no Waldner by itself.

Here is the complete working index. Each sequence follows the writing from start to finish, retaining repeated mentions before consolidation. Compare the lines in `authoring/register.json` or inspect each image directly.

| Rolls | Codes | Rolls | Codes |
|---|---|---|---|
| R01 | OPUQEMTRVAFBGCG | R22 | UEMTHAJC |
| R02 | OPUQMTV | R23 | DOUETVSNWAB |
| R03 | KDOPUQEMTRVIB | R24 | DOUQMTRVSWHBG |
| R04 | KLDOPUQEMRVWFBJCG | R25 | LOUQTVSNWHIBG |
| R05 | KOUQMTVSNWBCG | R26 | LDOPUQEMTRVSWIAG |
| R06 | DPUQEMTRVWHAFBJG | R27 | LDOPUQEMTRVA |
| R07 | KLOPUQMTRVFC | R28 | KLDOPQETRVSIFAJBC |
| R08 | KLOPUEMTRVSIJG | R29 | KLDOPQEMTRVFBC |
| R09 | KLOUEMTVHABC | R30 | DOUEVNAFBCG |
| R10 | PUQMTRNHBAC | R31 | KLDOPUEMTSABJCG |
| R11 | KOUQMTVWHIBJG | R32 | KLDOUQTRVSF |
| R12 | KLOPUQEMVAFBJ | R33 | KLDPUQEMTRVSFBCG |
| R13 | KOPQEMTVWAF | R34 | KLDPUQEMTRVNIAFBCG |
| R14 | LDOUQEMRVNBC | R35 | KPUQEM |
| R15 | KLOUQEMVABJCG | R36 | LDOMTVSNAFC |
| R16 | KLOPUEMTRVSNWHF | R37 | KLDOUMRVSNFJCG |
| R17 | OUQEVAJB | R38 | KLOPUQEMTVBJGC |
| R18 | DUEMTRSHI | R39 | LDOUMTVSFBCG |
| R19 | DUQEMTRWHJC | R40 | KPQMTVIFBJ |
| R20 | UMTRSNHJC | R41 | KLOPEMTRVIAFG |
| R21 | OUTRVAJ | R42 | KDOUQEMTVSAFBJCG |

### From the index to the exceptions

There are 522 written mentions, 521 roll–entry incidences and 3,139 pair observations. All 253 possible pairs occur. For each pair, split its common rolls by relative position, using the last occurrence. 249 pairs occur in one order only. There are no ties. The remaining four account for five exceptions in four rolls.

| Usual order | Rolls with that order | Reverse order |
|---|---|---|
| A before B | 1 6 9 12 15 17 23 28 30 31 34 42 | R10 has Azwannger before Achtmarckht |
| A before F | 1 6 12 13 30 34 36 41 42 | R28 has Hehl before Achtmarckht |
| B before J | 4 6 11 12 15 31 38 40 42 | R17 and R28 have Kazmayr or Kazmair before Azwannger |
| C before G | 1 4 5 15 30 31 33 34 37 39 42 | R38 has Horwarter before Feichtner |

Every reversal can be checked near the end of its roll. R17 breaks both Achtmarckht and Azwannger across lines. R28 supplies two reversals, so reporting one exceptional pair per unusual roll would fail.

### Checks

The builder matches character strings across whitespace. The second parser locates the full line sequences in the original 450 XML records, reconstructs divided words and reads names by token and alias. It confirms the complete index. Both checks use the same underlying transcription. They do not constitute two independent editions.

An attendance table cannot determine the answer. For each possible single adjacent transposition in a consolidated roll, keep every individual and pair attendance indicator fixed. 477 of 479 such changes alter the answer. Conversely, deleting one roll–entry incidence leaves the result unchanged in 443 out of 521 tests. The score depends on a small relational index rather than an exact transcription of every word.

### Reproduction

Place both original .tgz archives in SOURCE. Use Python and Pillow.

    python authoring/build.py SOURCE rebuilt
    python authoring/confirm.py SOURCE
    python authoring/audit.py environment/assets
    python solution/infer.py environment/assets
