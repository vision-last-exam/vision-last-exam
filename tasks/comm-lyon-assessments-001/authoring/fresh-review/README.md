# Fresh trial and manuscript checks

The answer and verifier report here come from one new tool-assisted trial on v0.10.0. The old v0.9.0 answers are separate. See run.json for input hashes and a diagnostic per-row comparison. To replay from the task root, use a new output directory.

```sh
out=$(mktemp -d)
python3 tests/evaluate.py authoring/fresh-review/answer.json "$out"
cat "$out/report.json"
```

## Where to look

These are DReMAR ALTO line rectangles (x, y, width, height) on the original scans, followed by approximate centers in the released JPEGs. The archive provides line-level readings. The observations below are a visual comparison assisted by Codex, without independent expert adjudication of individual strokes.

* **C2** · mss2_23v-24r, eSc_line_3ec5a815 (3313,1050,956,81) and eSc_line_f2fe9a6a (3321,1108,930,100). Follow the end of one line (1090,677) back to the left edge of the next (140,734). In `Tenouin` a rounded space enclosed by ink follows the initial cluster, before a run of short connected strokes. Compare the round form near the end of `neyrout`. In the second line, the long descending stroke of y anchors the comparison. The compact stroke immediately **after** y is where the archive puts r. The initial joined form is different. The recurrent `Reynout` effectively swaps those n/r positions. The long stroke from the line above intrudes near the initial, making that initial alone a poor test.
* **C3** · same scan, eSc_line_113257d1 (3304,1261,979,110), right end (1115,860). In `clericout`, compare the small open curve before the round o with the opening c, and the strokes between o and the extended terminal t with the ending of `neyrout` above. Reading `Clermont` groups the short strokes before o into m and reads the exit strokes as n. The repeated ending is a useful comparison, though individual joins are faint.
* **D4** · AC069123_CC0001_047, eSc_line_47595e2b (3230,1214,1126,144), around (630,710). Between the two e forms in `treue` the connected low strokes resemble the u at the end of the preceding `du`. This comparison supports following the archival spelling. It does not uniquely exclude a transcription convention using v. The old grader folded u/v. Treat this as a spelling-sensitive case.

A trained reader can zoom and compare these forms. The visual burden is maintaining the same reading of compressed strokes across line breaks and different contexts while aligning entries to the correct amounts. There is no timed human baseline or evidence that each isolated form exceeds specialist reading. The spelling control folds u/v only and makes no change to the submitted evaluator.
