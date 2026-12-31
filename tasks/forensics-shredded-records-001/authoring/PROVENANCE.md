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
| B | [Puzzle 1](http://johnculp.net/sc/dnloads/puzzle1.zip) | 1 | Transcribe the salutation, year and surname from the note. |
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
  For a given name followed by a single surname initial, one period
  immediately after the initial is optional. Initials alone are undotted.
- **B, page 2.** The first line above the body contains the salutation.
  Two consecutive lines lower down identify a four-digit year before
  the word "film" and a surname after "directed by". The grader checks
  these three visible fields directly. The original film-title question
  was removed because it required knowledge beyond the page.
- **C, pages 6–8.** Read the Team A entries at 12:49 PM, 2:37 PM and
  3:26 PM, respectively. Transcribe each slash-separated group of spoken
  dots and dashes as a single International Morse character, including
  double quotes. Retain each line's boundaries. The three strings in
  `tests/gt.json` are a transcription from the originals, not an official
  machine-readable key. Their ordering in the file follows those pages.
  The submitter personally verified the characters, punctuation and
  fragment boundaries against all three original pages.

This adaptation uses binary exact recovery of all three answers, unlike
the competition's partial-credit schedule. See `tests/gt.json` for the
reference strings. The deterministic oracle supplies a known correct
submission to check the grading contract. It is not an image solver.

## Solvability Reason

Match cut edges, ruling and pen strokes in A to recover the two black
signatures beside the upper-right corrections and the colored signatures
in the middle and lower margins. In B, the opening address, year before
"film" and surname following "directed by" are separate spans on the
note, each identified by its position or adjacent words. In C, follow
the ruled lines to the three transmission entries near the bottom of
page one, in the lower half of page two and near the top of page three,
then read the slash-separated groups as International Morse characters
without joining the entries. The targets are discrete readings checked
against the original pages, so small displacements at WebP edges do not
affect the score when the same letters and separators are legible.

## Combined offline self-evaluation (2026-12-30)

Two fresh Codex CLI 0.166.0 sessions used `gpt-6.3-astra` at `xhigh` with
the same revised `instruction.md` and a 10,800 s wall-clock budget per
session. Both ran all three cases together. Each used a separate local
directory in place of `/workspace`. Web search, outbound sandbox network
access, plugins, memory and delegation were disabled. The repository,
the answer key and the other run's directory were excluded. The model
received no feedback. The text-only control was explicitly told that
images were withheld and asked to make its best guesses.

| Run | Images | Elapsed | A | B | C | Reward |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Packaged inputs | 28 | 10,659 s | 0 | 0 | 0 | 0 |
| Text only | 0 | 172 s | 0 | 0 | 0 | 0 |

The CLI runs used local command sandboxes on macOS. The visual run used
all 28 WebPs byte-for-byte, with hashes checked before and after. Both
runs finished within the limit and wrote valid JSON, which was scored
afterward by `tests/test.sh`. Model service reconnects during the visual
run counted toward elapsed time. Separately, Harbor 0.31.0 with Docker
gave oracle 1 and nop 0 on the revised task.

- **A.** The visual run joined six red fragments to read George but
  mistook other annotations for Pat T and DHK, missing the remaining
  signers. Of the text-only guesses, only Dave matched a full entry.
- **B.** The visual run used ruling, pen strokes and the crossbar on the
  last digit to recover the salutation and year. It supplied Hitchcock
  for a split surname and acknowledged relying on familiarity with that
  name. The control guessed Dude, 1964 and Kubrick. All three spans must
  match, so the visual run's two correct spans do not earn a point.
- **C.** The visual run aligned the red margins and ruled lines and read
  repeated log labels, submitting Subject-X, Subject-Y and TEAM instead
  of the three transmissions. The control guessed historical messages.
  Neither submission matched any complete transmission.

Both runs recognized the likely public source. The control failed to
recover any full answer from the prompt, which does not rule out prior
exposure in other runs. These are single trials, not success-rate estimates.

| SHA-256 | Value |
| --- | --- |
| Revised instruction | `2187d288372b155bc3a8385882ae1d2753f0c8cbee19f23be40f907fbd2fd7f0` |
| Visual submission | `5559ce210ad373b094c46812c160c9fc40bdb10d087e92844a146a83979a3c35` |
| Text-only submission | `8f1fbec3f6c2134d04a5a4ff716508df78ebe18b9f6eb57bfd4a1e7f437f932c` |

## Earlier component pilots (before revision)

Three separate fresh Codex CLI sessions used GPT-6.3 Astra at high effort
on the original TIFFs, one case per session, with a 7,200 s limit each.
Web search, sandbox network access, memory, plugins and delegation were
disabled. The original scans retained competition labels. Each session
received its own question and no reference answers. B still asked for
the film title in that pilot.

| Case | Elapsed | Observation |
| --- | ---: | --- |
| A | 1,393 s | Found three colored annotations but missed both black signatures. |
| B | 3,012 s | Read an incomplete year and misidentified the director, leading to the wrong film. |
| C | 7,029 s | Recovered repeated headings but submitted an empty fragment list before timeout. |

These observations are component pilots only. The packaged task uses
anonymized WebPs and a single shared 10,800 s budget. The challenge is public,
so prior exposure remains possible even after removing the printed labels.

Codex assisted with packaging, inspection of the source documents,
transcription, grading code and tests. The pilots used the model named
above. Reviewers can independently check the readings against the linked
pages. The submitter verified case C as described above.
