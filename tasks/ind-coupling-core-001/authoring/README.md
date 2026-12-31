# Review: 3D pin and socket compatibility

The source is a published shale pore
volume; the task uses discrete connector drawings derived from it. These
are not photographs of finished parts. No claim about pressure, flow,
material strength, or feasibility of a real manufacturing process is made.

## Source and reproducibility

See ../NOTICE and [Zhang et al.](https://zenodo.org/records/10774446)
(CC BY 4.0). Use the original file named
`shale rock sample pore subdomain.tiff`, not the glass bead files.
Run from the task directory, with Python, tifffile, NumPy and Pillow:

```sh
python authoring/build.py "$TIFF" "$NEW_DIR"
python -m unittest discover -s authoring
python authoring/audit.py "$OUTPUT_DIR"
```

build.py checks the source SHA-256. Group four adjacent source sections
into one depth sample, making a 50 by 50 by 50 count array. A module
covers a 5 by 5 by 5 region in that array. Measure the two incident
5 by 5 sides separately at every interior joint. Their summed hit count
sets the gauge by the six intervals delimited by 1, 12, 42, 82 and 135;
the higher-count side gets the pin (lower-index module in a tie).
Unpaired exterior sides are capped. This creates a feasible network by
construction. The six gauges occur in 548, 310, 480, 444, 481 and
437 internal connections, respectively.

The reference uses the archived pairs of side counts to recover that
network, then matches the actual PNGs to it using all proper rotations.
It is an existence certificate, not a blind solve. The grader only
reads profiles equivalent to the public cards. A rotated whole assembly
also passes. There is no expected hidden permutation.

## Shortcut prevention

An earlier, rejected local experiment used different data (glass beads),
unsigned bores and a four-way keyed rotation. Its reproducible shuffle
leaked source order to a blind solver. None of those scores or materials
is used here. There is **no random generator** in this catalog: enumerate
all 24 proper rotations, choose the lexicographically least signed
six-tuple per module and sort the multiset. The inventory contains 905
distinct profiles for 1,000 entries. Even repeated profiles have exactly
the same appearance; copies are interchangeable. Original positions,
orientation and acquisition order are absent from the input.

A control assigning the displayed catalog order and identity rotations
has 2,430 bad joins and 543 open shell faces. An independent checker
decodes disk and ring pixel areas, uses signed unit vectors and cross
products, and enumerates adjacent pairs. The test verifier instead uses
a signed axis permutation and vectorized plane comparisons. Both verify
the reference and all four submissions. The reference uses all 24
orientations, matches all 2,700 joins and seals all 600 exterior faces.

## Blind evidence

Four fresh, isolated Codex CLI sessions with GPT-6.3 Astra xhigh saw
the same frozen instruction and ten plates. They had up to 3600 seconds,
offline Python and visual inspection, no installed project instructions,
no web searches and no feedback from the grader. A local controller
contacted the model. The answer containers ran without network or GPU,
and the grader started only after exit. The four counted answers were valid
and free of timeout or memory failures. Row 4 is an independent retest. One
interrupted attempt without an answer and a retest with a container OOM flag
(78 incompatible joints) are excluded. See blind/runs.json for timings and file hashes.

| Run | Correct joins | Wrong X / Y / Z | Like polarity | Opposite, wrong size | Modules incident to defects |
| --- | ---: | --- | ---: | ---: | ---: |
| 1 | 2493 | 62 / 78 / 67 | 110 | 97 | 359 |
| 2 | 2594 | 21 / 39 / 46 | 68 | 38 | 158 |
| 3 | 2476 | 82 / 75 / 67 | 120 | 104 | 393 |
| 4 | 2522 | 60 / 62 / 56 | 94 | 84 | 308 |

All runs used the exact inventory, legal rotations and 600 correct caps.
The bottleneck was satisfying the interior interfaces simultaneously,
not extracting IDs, interpreting the output format, or sealing the box.
Even run 2 leaves 106 incompatible interfaces. Of those, 34 lie within
the last layer and 27 connect the last two layers. Requiring perfect
compatibility is intentional: an open joint is not a valid mechanical
connection in this model. The experiments do not establish that no
solver can find one or that a human-only study has been completed.

For a single replay:

```sh
python tests/evaluate.py authoring/blind/answer-2.json "$OUT/report.json" "$OUT/reward.txt"
```

Compare the parsed report with authoring/blind/grading-2.json and repeat for 1,
3 and 4. The optional audit images mark any module touching a bad join
in orange and a shell leak in pink. A module may touch several errors.
