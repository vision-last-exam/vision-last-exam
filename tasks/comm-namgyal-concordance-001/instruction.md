The folio references have been lost from an editor's concordance of Tibetan spellings of the Sanskrit formula svāhā. Recover **which plates the edition records as containing both the long and short forms**.

* `F01.webp` through `F33.webp` are the 33 plate images in arbitrary order. Read across a line from left to right, continuing below it and across binding holes. Each plate contains multiple entries.
* `slips.csv` contains every one of the 125 entries in shuffled order. The middle column is the editor's reading in Wylie transliteration. The other columns give up to four immediately preceding and following text tokens on the same plate. Spaces and stroke separators in the transcription have been treated as breaks. The words may continue over a line end. Identical slips can occur more than once. Each slip represents one occurrence.
* The long form སྭཱ་ཧཱ is written `swA hA`. The short form སྭ་ཧཱ is `swa hA`. A final `+o` on the second syllable does not affect the first vowel. A plain short ha does not qualify.
* Reconnect the entries to the images by their surrounding text. If the lower mark is faint or you would transcribe a word differently, **follow the editor's reading for that context**. Do not normalize it to standard Sanskrit.

A mixed plate has at least one occurrence of each form. Write `/workspace/answer.json` as an object containing just `mixed`, the complete list of mixed plate numbers as distinct integers from 1 to 33. Order does not matter.
