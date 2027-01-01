## Collate by use, then compare the witnesses

For each indexed form, locate the occurrences by the surrounding Latin and check their number against the index. Keep the line on which a word begins, including words split across two lines. Mark each occurrence a for abbreviated or f for full. For example, both a Tironian et and an ampersand abbreviate et. Long s is a letter. A superscript 9-like ending for us or a bar supplying n or m is a contraction.

A bar over d can supply the e in de. Compare D line 8 at the far left where one witness writes the separate e before the next word darceio. A raised i on q abbreviates qui. The distinction is the missing letter, not the shape of the q. In C the name osmundus spans lines 11–12. In one witness the nasal consonant is supplied by an abbreviation mark, in the other by an ordinary n. Neither the line break nor the long s counts as an abbreviation.

## Pairing and direction

The line and short/full status of every occurrence are in `readings.json`, grouped by spelling in occurrence order in the two editorial records. Compare the two lists at the same ordinal. For example, in A the six occurrences of ejus in one record all end with a sign for us. The other writes out the second and fourth on lines 11 and 16. That contributes four to both abbreviated and two to one direction. The second lucennaci on line 14 contributes in the opposite direction. Therefore one must not put the two discordance counts into sorted order for each individual spelling before adding.

These are the complete one-sided occurrence lists. A number is counted from one within the indicated spelling. The left and right lists use the order of the two records in the edition. The answer is symmetric in that order.

| Pair | Short in the first only | Short in the second only |
| --- | --- | --- |
| A | chiminum 3, cognatus 2, ejus 2 and 4, qui 1 | lucennaci 2 |
| B | totum 1 | none |
| C | inter 2, osmundus 3 | et 3, 5, 6, 7, 8 and 9, fratres 1 and 2, injuriam 1, vel 2 |
| D | pro 2 | de 4, quicquid 1 and 2, sunt 2, tullionis 1 |

Count agreements separately. The resulting comparison tables are as follows.

| Pair | Spellings | Matched occurrences | Both abbreviated | Both full | Sorted discordances |
| --- | ---: | ---: | ---: | ---: | --- |
| A | 42 | 136 | 69 | 61 | 1, 5 |
| B | 23 | 69 | 35 | 33 | 0, 1 |
| C | 22 | 62 | 9 | 41 | 2, 10 |
| D | 10 | 26 | 9 | 11 | 1, 5 |

A cyclic shift by one position in the second copy of each spelling changes A, B and C. It leaves D invariant. In this collection the number of agreements on abbreviations happens also to reach the upper bound obtained by taking the smaller count of abbreviations per spelling. That upper bound still requires resolving both witnesses word by word. Merely comparing the two *page totals* loses all evidence of opposite-direction differences. A single change to any of the 586 states changes its table. These are discrete statistics of the edition, not estimates of a probability.

## Provenance and limits

The four parallel pairs are 15 H 130 (0002 and 0004), 199 (0010 and 0014), 77 (0003 and 0005) and 190 (0018 and 0020). Every expanded spelling meeting the count rule in these pairs is retained. The edition's word-level abbreviation tags and its expanded ALTO line records determine the result. The case-folded keys map ſ, δ, ꝛ and ę to s, d, r and e and strip nonletters. The character encoding and a separate TEI expansion path check all 586 in-scope tokens. These encodings are from one edition, not independent transcriptions. The extra reading tarras in the word file is outside the index.

The readings in `readings.json` retain the order of the **edition's records** in each pair. A has an apparent witness reversal between image names and textual labels. Compare the signs in the lines above. The shortened signs in the first textual record generally appear on the second photograph, and vice versa. The printed number on a file is not used to attribute a hand. The task is defined on unordered pairs. Even swapping every record in any subset of the four pairs cannot change an answer. No expert mark has been altered.

The solution contains a worked collation of the 586 occurrences including their lines. The aggregation program is not an automatic image reader. The visual work is to find and classify these occurrences and distinguish repeated names, common contractions and line breaks in all eight witnesses. The reported answer contains just the four matched frequency tables.

## Reproduce

Place Fontenay_oriflamms.zip and the eight original TIFFs listed in `authoring/sources.json` in SOURCE. Use Python 3.11, Pillow 11.3 and the same WebP encoder for byte-identical conversion.

    python authoring/build.py SOURCE new_build
    python authoring/confirm.py SOURCE
    python authoring/audit.py environment/assets
    python solution/infer.py environment/assets
