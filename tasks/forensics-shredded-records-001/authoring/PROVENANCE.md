# Sources and reference checks

This is one offline document-reassembly task with three independent questions.
The solver receives images only. A scan is one tray of fragments, not one
source page. No entire document needs to be rendered for scoring.

## Inputs

DARPA released the scans for the 2011 Shredder Challenge. See the
[organizer's report, Appendix C](https://www.esd.whs.mil/Portals/54/Documents/FOID/Reading%20Room/DARPA/15-F-0059_SHREDDER_CHALLENGE_FISCAL_YEAR_2012_RPT.pdf#page=8)
and the [competition file mirror](http://johnculp.net/sc/sc.html#Competition_Files_and_Winners).
The archive links below use HTTP. Verify hashes before opening the files.
The offline preparation script checks all three SHA-256 digests recorded
in `SETS`. Only the organizer's scan images are used. See `NOTICE`.

| Case | Competition input | Scans | Question |
| --- | --- | ---: | --- |
| A | [Puzzle 4](http://johnculp.net/sc/dnloads/puzzle4.zip) | 7 | Identify the collaborators from their edits. |
| B | [Puzzle 1](http://johnculp.net/sc/dnloads/puzzle1.zip) | 1 | Identify the title referenced in the note. |
| C | [Puzzle 5](http://johnculp.net/sc/dnloads/puzzle5.zip) | 20 | Read the three transmissions in the mixed pages. |

The 28 RGB originals are 400 dpi TIFFs. The only white inventory card in
each scan displays the source and puzzle number. We replace its bounding
box and a small margin with the backing color, flatten scanner noise inside
the magenta background, and pad the right and bottom as needed to 4676 ×
3609 without resampling the paper. We encode RGB WebP at quality 90
(lossy) and omit source metadata. File numbers follow scan indices within
each set, independent of document reading order. The resulting set is
29,511,222 bytes. No people or faces appear in these scans.

To reproduce, use Python 3.12, NumPy 2.5.4, SciPy 1.18.1, Pillow 10.4.0
and libwebp 1.4.0. From this task's root, with the three named ZIPs in
one directory, run the following into an empty output directory.

```sh
python3 authoring/prepare.py /path/to/archives /path/to/output
```

The files in `environment/assets` are the fixed evaluation inputs.
Preparation needs no network. The container does not include the archives,
preparation code, source references, answer key or verifier at solve time.

## Ground truth

The [winning submission booklet](http://johnculp.net/sc/dnloads/Winning%20Teams%20Submissions.pdf)
places the organizer's original page on the left and the winning team's
reconstruction on the right. The left pages are the source documents for
the labels. The winning reconstructions are partial. They do not establish
a unique placement of all paper pieces.

- **A, page 5.** The upper right correction and the replacement of
  “invisible” carry the two black signatures. The remaining annotations
  have a red name, diagonal green capitals and circled blue initials.
  Compare the original with [other submissions, pages 17–18](http://johnculp.net/sc/dnloads/Honorable%20Mentions.pdf#page=17).
  Incomplete guesses assembled by other entrants are not additional signers.
- **B, page 2.** The salutation disambiguates the title suggested by the
  handwritten year and director. The closing line alone is misleading.
  The [entrant's account, Puzzle 1](https://acastano.com/computer/darpa-shredder-challenge/)
  identifies the film. The title question involves film knowledge. No
  external lookup is available to solvers.
- **C, pages 6–8.** Read the Team A entries at 12:49 PM, 2:37 PM and
  3:26 PM, respectively. Transcribe each slash-separated group of spoken
  dots and dashes as a single International Morse character, including
  double quotes. Retain each line's boundaries. The three strings in
  `tests/gt.json` are a transcription from the originals, not an official
  machine-readable key. Their ordering in the file follows those pages.

This adaptation uses binary exact recovery of all three answers, unlike
the competition's partial-credit schedule. See `tests/gt.json` for the
reference strings. The deterministic oracle supplies a known correct
submission to check the grading contract. It is not an image solver.

## Pilot evidence and limitations

Three separate fresh Codex CLI sessions used GPT-6.3 Astra at high effort
on the original TIFFs, one case per session, with a 7,200 s limit each.
Web search, sandbox network access, memory, plugins and delegation were
disabled. The original scans retained competition labels. Each session
received its own question and no reference answers.

| Case | Elapsed | Observation |
| --- | ---: | --- |
| A | 1,393 s | Found three colored annotations but missed both black signatures. |
| B | 3,012 s | Read an incomplete year and misidentified the director, leading to the wrong film. |
| C | 7,029 s | Recovered repeated headings but submitted an empty fragment list before timeout. |

These observations are component pilots only. The packaged task uses
anonymized WebPs and a single shared 10,800 s budget. It has not been
blind-tested as a combined task. The challenge is public, so prior
exposure remains possible even after removing the printed labels.

Codex assisted with packaging, inspection of the source documents,
transcription, grading code and tests. The pilots used the model named
above. Reviewers can independently check the readings against the linked
pages. No independent human verification is claimed.
