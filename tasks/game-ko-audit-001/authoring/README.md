# A check on what the first-play diagram determines

The source is Arthur Smith's 1908 account of an 1835 game, game VI of the Illustrative Games chapter. Page 113 (PDF sheet 137) shows all moves in a single print, with reoccupation notes underneath. Both input PNGs preserve one scan. Their 16-row boundary overlap protects the column letters and the tops of the notes. The challenge is intentionally about the ambiguity of a partially preserved score. The requested cardinalities and certificates have one answer even though the history with the notes removed is not unique.

## Separate paths to the answer

1. In the diagram, record the first printed number at each occupied intersection and sort by move. Supplement this with the separate register. The solution directory contains the literal grid transcription (top row first) and a parser with the register transcribed into a dictionary. The oracle starts from these readings, not a general OCR model. It verifies the complete move set.
2. The independent record is the running score on printed pages 111, 112 and 114–118 (PDF sheets 135, 136 and 138–142). The separate file score18.txt is ordered by move, ten per line except the last. Only numbered plays count. The unnumbered commentary variation on page 112 is not a continuation. Both readings were entered in the same AI-assisted authoring session. They agree at 256/256 entries and still warrant human review.
3. For the gold count, build.py generates both-colour board sets from the running score. At a repeat, try every formerly used, presently vacant point. Check captures, then survival of the new group and simple ko. Only a singleton capture can permit an immediate restoration. Compare entire board pairs when that is possible. Merge identical continuation states, adding multiplicities while retaining which register values differ from the original. The solution instead uses padded bitboards and records the one forbidden recapture point when applicable.
4. Group terminal histories by agreement with the authentic coloured board, ignoring the pending ko flag. A revealing set must intersect the mismatch set for every alternative ending on that board. Visit sets by increasing cardinality and retain every solution at the first feasible size. Dropping multiplicity when merging equal boards would change the answer.

## Reproduce from the Cornell PDF

Use Python 3.12, Pillow and Poppler for extraction. From this task directory run

```sh
bash authoring/extract.sh /path/to/cu31924029933714.pdf /tmp/plate18
python authoring/build.py /tmp/gold.json
python authoring/check.py
```

The first command checks the full source digest. The latter two need only the standard library. The retained stack includes 241 first plays and 15 reoccupations on seven points. After ply 255 there are 62,316 distinct states under the oracle representation. The full replay allows 11,205,622 histories, five meeting the final board constraint. Each of two distinct one-entry choices resolves the ambiguity. An actual replay alone, or assuming every note describes a ko recapture, does not answer the question. No score, subjective strength estimate or territory judgement enters the target.

## Limits

A simultaneous visual misreading of both score sources remains possible. The final answer is more sensitive to local crossings and repeated captures than to some isolated stones. A solver with a flawless transcription can use programming. The visual work is the recovery of a dense superimposed timeline on the genuine, partly defocused page. The branching state count alone is not a measure of visual difficulty. No claim is made of a human pass rate. With no images even selecting two singleton keys among the 15 register numbers, granting both their IDs and the cardinality pattern, gives 1/105 under uniform guessing before the two numerical counts.

## Causal check of a visual error

In an intermediate transcription from the gpt-5.6-luna trial, the move numbers still formed a complete permutation, but 21 positions were wrong. The actual game under that reading remained legal. The file sensitivity.py specifies these differences as six cycles of move numbers and runs the same solver on each altered reading. The eight-way cycle alone changes the count from 11,205,622 to 3,145,680. Retaining all five other cycles together without that cycle restores the original count. The smaller final-board count and key family survive all these variants. These are diagnostic counterfactuals, not additional test runs. To inspect the decisive glyphs, check the original score at printed pages 112 (20, 22), 114 (32), 117 (192, 199) and 118 (220, 222, 224). The separate witnesses.py enumerates the four alternatives to the printed line that preserve the final board.
