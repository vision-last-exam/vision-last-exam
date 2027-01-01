# Quartet interval census

## Solvability reason

The numbered systems, clefs, staff positions and accidentals give concert pitches, and note shapes, beams, dots, rests and the stated triplet convention give time intervals. Each player’s selected bar spans exactly four beats, so testing membership at the sixteen specified instants gives a unique multiset of simultaneous pitches. Taking all cross-staff products and folding semitone distances into bins 0–6 removes ordering and enharmonic spelling differences. The counts are integers fixed by the printed score and the sampling convention, so the verifier requires exact equality.

## Source and scope

The [OpenScore edition of Elfrida Andrée’s String Quartet in A major](https://github.com/OpenScore/StringQuartets/tree/2614b0b2958dd1ce3f52e172a43e5f4d0e29570f/scores/Andr%C3%A9e%2C_Elfrida/String_Quartet_in_A_major) provides both a typeset score and an independently distributed symbolic transcription of the same engraving. Both are from one edition. The [corpus citation and license](https://github.com/OpenScore/StringQuartets/blob/2614b0b2958dd1ce3f52e172a43e5f4d0e29570f/CITATION.cff) identify CC0 1.0. NOTICE contains the credit and license.

This D09 Music & Acoustics task targets II. Hyper-Capacity. The bottleneck is following simultaneous written parts with changing clefs and remembering the accidental state separately for each staff and octave. An inventory of isolated noteheads cannot determine which pitches coincide with sustained notes elsewhere. The seven outputs summarize 492 player-measures, 1,968 instants and 9,572 simultaneous pitch pairs. This differs from identifying performers, aligning a performance to a score or decoding finger motion in a silent video. There has been no human timing study.

Each source PDF page was rasterized as a single PNG, cropping running headers, footers and side margins. The seven 1044 × 1427 images contain no faces, audio, symbolic data files or title page. Measure numbers and page order carry necessary musical context. No sample-to-label assignment or answer choices are involved. The task selects ranges by printed measure number and omits, among other features, the first and second endings and tremolo passage. The names of the work and edition are absent from the problem. A recognisable public score could still be located by an outside search, so evaluation should use only the supplied materials.

## Reconstructing and checking the reference

The compressed MusicXML was read by printed measure number within the first movement. In each record of `solution/parts.json`, the outer list follows instrument order. A note has three integers giving its start, exclusive end and MIDI pitch. Each quarter is twelve time units so a sixteenth spans three units and a triplet eighth spans four. The transcription records individual tied segments, whose half-open spans concatenate exactly. The solution script replays this checked transcription at the 16 sample instants and sums all cross-staff pairs. This oracle uses the archived transcription and performs no optical music recognition.

The audit checks the transcription in three ways.

1. `audit.py` reads numeric MusicXML durations with explicit cursor movement, chord positions and chromatic pitches. It also reconstructs values from written note type, dots and triplet grouping, and reads accidentals from the signature, local spellings and ties. It requires equal timelines and exactly four visible beats per player. The second tally intersects each pair of note spans and counts sample boundaries in the overlap arithmetically. Both procedures yield the same 49 totals.
2. `engraving.py` finds the five-line staff segments in the published PDF. At every notehead the vertical ledger position and clef in force recover the expected diatonic pitch. It compares the ordered heads and their whole, half or filled shapes, allowing order within simultaneous chords. Per player and bar it checks all local accidental types at their pitch heights, the combined sign inventory including key signatures, the rest types and the number of dots. It projects every selected full-size notehead into the delivered image and requires visible ink there. This is a source-to-image audit. The flag and beam groupings are readable in the score and their durations are checked via the notation fields in MusicXML.
3. `render.py` rerenders the pinned PDF and compares each pixel to the supplied pages, guarding against a different edition, lost stave or changed crop.

The checks cover 1,836 full-size pitched heads, 219 rests, 157 augmentation dots, 85 tie continuations, 168 triplet notes and 382 local accidentals, including 11 double sharps. The PDF has 768 accidental and key-signature symbols in the selected bars, including courtesy key signatures and two grace-note sharps. All note positions and player-measure checks agreed. Counts summed over the seven bins give a separate check on timing and weighting.

| Page | Selected measures | Pair observations |
| --- | --- | ---: |
| 02 | 20–39 | 1,336 |
| 03 | 40–57 | 1,338 |
| 04 | 63–74 | 806 |
| 05 | 81–98 | 1,272 |
| 06 | 99–118 | 1,774 |
| 07 | 119–138 | 1,658 |
| 08 | 139–153 | 1,388 |

## Decisive checks on competing readings

- On page 02 at the start of bar 20, the four sounding pitches are A5, F♯4, D4 and A3. They contribute once to class 0, twice to 3, once to 4 and twice to 5. This checks the handling of octaves and compound intervals.
- On page 04 the cello changes to tenor clef in bar 65, keeps it throughout bar 66 and changes back to bass during bar 67. The first cello note in bar 67 is C♯5. Reading the whole system as bass would disagree with the printed C clef.
- On page 05 the final beat of bar 83 has one, three, three and one sounding pitches across the four staves. There are 22 pairs per sample. A rule taking just the top pitch of each chord would yield six. The tiny notes in bar 84 do not displace the main whole note. In bar 97 the three naturals cancel the previous key signature.
- On page 06 the three sharps at the end of bar 106 announce the next system. The new key governs bar 107. On page 07 the final viola beat in bar 131 has F double sharp and A sharp, sounding together. Both tones count against other players. Their internal interval is excluded.
- On page 08 bar 140 the first three viola notes are B3, D4 and B3. Sampling at times 0, 3, 6 and 9 in that beat gives B3, B3, D4 and B3. Rounding triplet boundaries to the nearest sixteenth would change that result.

## Reproduction

Use the two source files in the linked score folder at revision `2614b0b2958dd1ce3f52e172a43e5f4d0e29570f`. Their SHA-256 fingerprints are checked in the scripts. From this task directory run the following with Python 3, Pillow, PyMuPDF 1.26.5 and Poppler 26.11.0. Other renderers and versions can differ at antialiased edges.

```sh
python3 -B authoring/audit.py /path/to/sq7313978.mxl
python3 -B authoring/engraving.py /path/to/sq7313978.pdf
python3 -B authoring/render.py /path/to/sq7313978.pdf
```

To write a new transcription and reference instead of checking them, append `--write` to the first command. To render to another directory append `--out /path/to/images` to the third.

The repository validator passed with zero warnings. Direct execution of the reference solution and verifier gave 1. The verifier returned 0 with normal exit for 73 missing, malformed or wrong answers, including a separate one-count error at each of the 49 positions. A text-only all-zero response scores 0. As an illustrative random baseline, guessing just one bin uniformly among 0 through 100 while knowing all other values already gives at most 1/101 success. This bound is specific to that baseline.

## Frontier evaluation

GPT-6.3 Astra High received the complete instruction and all supplied images, with no web search (`web_search = 0`) and no access to the reference. A direct JSON answer matched 5/49 fields and scored 0. A separate request generated one Python program. It ran unchanged offline without model feedback, matched 1/49 fields and scored 0. The records in `authoring/model_eval.json` and `authoring/program_eval.json` include input digests and predictions.

The program recovered the total number of observed pitch pairs on each page. It matched just one of the 49 bins, class 5 on page 04. An additional diagnostic readout reproduced the same prediction. At the first sample of bar 20 it showed F-sharp, A, F-sharp, F-sharp instead of A, F-sharp, D, A in staff order, with octaves ignored. In each mode an initial request ended at the 24,000-token cap and was excluded. The complete runs used a 64,000-token limit and a reminder to reserve space for a complete answer.

These trials are a screening result from selected candidates. They do not measure repeated or interactive agent performance. Human solve time has not been measured.
