### How to read the evidence

Find the two-syllable formula on each leaf. Read several syllables on both sides. Reconnect this passage to an entry of the public concordance. Count the vowel in the middle column, once per occurrence. The local contexts are critical when judging a faded hook or a joined stack by eye. Compare the part below the first cluster with that below the following ha. For a compact example on F02, look within columns 520–695 around row 300, then columns 2220–2415 around row 325. The second group has a longer first stack. Check the other occurrences to distinguish mixed and uniform usage. F21 contains nine long forms. F29 has one long followed by eight short forms. Both have the same number of endings, with different outcomes.

For example, on F17 match `bar ma gyurd cig` and `de nas gsang ba` to the slip for the long form. Two more matches, `smras kis dri T+hi` … `bcom ldan 'das bdag` and `Sh+pa sang sta re` … `bcom ldan 'das 'di`, give short forms. F27 starts with three shorts. The slip with `b+han d+ha b+han d+ha` … `bcom ldan 'das kyis` gives the long form.

All 125 slips have a unique vowel reading conditional on their two flanks. There are 122 different pairs of flanks. The context `pa'i bar du bgyi'o` … `de nas de'i tshe` occurs four times across F01 and F31. Every one of these slips is short. Permuting the identical slips cannot change the answer. This checks the editorial mapping given the surrounding words. Reading those words from the photographs still requires Tibetan paleography.

The following lists give the full reading order L (swA) or S (swa) for the mixed plates. Inspect `authoring/forms.json` for each occurrence, including homogeneous leaves. Boxes use original scan coordinates. Subtract the first number of the page's `box` from the vertical coordinates to locate a row in the released image. Some text rows are split at a hole, and a formula can cross a row end.

| Plate | Forms | Plate | Forms |
| --- | --- | --- | --- |
| F02 | SLLLL | F05 | LLSSLLLSLL |
| F10 | SLL | F15 | LS |
| F17 | LSS | F18 | LSLLLLLLL |
| F22 | SLLLSLLLL | F25 | SSLS |
| F27 | SSSL | F28 | LS |
| F29 | LSSSSSSSS | F30 | SL |
| F32 | LSLLLLL | | |

The answer is the complete set of those thirteen positions, without the sequences. In F22 the extra o on the second syllable leaves the first vowel long. A short ha without the long mark on the second syllable does not count.

### Corpus and independent checks

Scan all 508 PAGE records. Enrollment uses at least two occurrences, pooling both spellings. It does not test for a mixed answer. Among 43 eligible images, ten have another exposure of the same writing. Merge if more than 80% of the smaller set of 10-character text shingles occurs on the other. Keep the lexicographically later image identifier. This also matches 590191 with 600193, which a last-four-digit join would miss. Check the photographs independently using local-feature registration. The ten pairs have 947 or more homography inliers each, spread across at least 2,500 columns of a 3,000-column scan. The resulting 33 images have 125 occurrences.

The second extraction reads the Wylie PAGE files. Both encodings agree on enrollment and all 43 spelling sequences. They are two representations of the same editorial data, not two separate scholarly editions. Of the repeat images, the pair for page F05 disagrees at the **eighth** formula (L on 590033, S on 600033). Either reading leaves several L and S instances. Substituting any or all alternate exposures therefore preserves the full mixed set. No images were removed based on solver output.

Ten image-statistic rankings and twelve normalized correlation rankings were given the correct set size. The latter also got two location hints on F02. None retrieved more than 8/13. This is evidence against those shortcuts, not a general limit on handwriting recognition.

### Reproduce

Use the two manuscript annotation ZIPs in SOURCE, Pillow, NumPy and OpenCV. Both the public slips and the worked solution use the Wylie layer. The full ordered transcripts are private to the worked solution.

    python authoring/build.py SOURCE rebuilt
    python authoring/confirm.py SOURCE rebuilt
    python authoring/confirm.py SOURCE
    python authoring/duplicates.py SOURCE
    python authoring/audit.py environment/assets
    python solution/infer.py environment/assets

The build already makes the slips. The second command re-exports the full Wylie lines for the worked solution. The solver uses the surrounding words in those line readings in place of manual reading. It masks the central vowel of each occurrence during lookup, consumes all 125 public entries exactly once and does not claim automatic transcription.
