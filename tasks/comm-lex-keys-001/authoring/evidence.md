## Indexing audit

Use the version 2 ZIP cited in NOTICE. Run `python altextract.py ARCHIVE.zip TASK_ROOT`. This checks the four JPEG files byte for byte, then reads ALTO strings and coordinates separately from the PAGE parser in the builder. The exports share a transcription and are not independent human judgments. The table gives the ALTO line origin in image pixels as page@x,y. Red strokes sometimes extend above or to the left of that origin.

One normalization needs care. The first token before Moyses is encoded as a lower-case l. Compare its single short red stroke with the next two headings II and III on page 1 and with the footed L before De adulteris and LI on page 2. The task uses I for a single unit stroke. Mechanical uppercasing of the initial token without that rule would add L to the output. Run `python lexraw.py ARCHIVE.zip > strokes.jpg` for those comparisons. No other key is recoded and this convention preceded the blind trial.

The image readings are archival. A cluster of short strokes such as the second XLII can admit a different visual reading. Both exports give XLII. Even omitting that key and adding L in a sensitivity check leaves 15 missed keys and 10 false positives. No answer was changed for this check.

| Key | Entry origins | Blind |
|---|---|---|
| CXII | 3@2294,1381 · 3@2288,1675 | found |
| CXVI | 3@2273,2956 · 3@2263,3127 | found |
| CXVIII | 3@2234,3436 · 3@2283,3981 | missed |
| CXXIII | 3@2221,4567 · 3@2229,4712 | missed |
| CXXVIII | 4@1310,837 · 4@1276,1116 | missed |
| LVIII | 2@2948,1163 · 2@2971,1246 | missed |
| LXXI | 2@2949,2582 · 2@2840,3622 | found |
| LXXII | 2@2936,1790 · 2@2920,2162 · 2@2896,2747 · 2@2865,3133 · 2@2857,3731 | found |
| LXXXII | 2@2792,4670 · 3@482,946 | missed |
| LXXXIII | 2@2809,4784 · 3@447,1134 | missed |
| LXXXIIII | 2@2806,4898 · 3@437,1268 | missed |
| LXXXVII | 3@418,1731 · 3@380,1914 | missed |
| XCV | 3@412,2475 · 3@435,3540 | missed |
| XCVI | 3@432,2581 · 3@388,3670 | missed |
| XCVII | 3@433,3090 · 3@381,3820 | missed |
| XCVIII | 3@432,3343 · 3@361,3952 | missed |
| XL | 2@1192,1222 · 2@1144,1664 | found |
| XLII | 2@1117,2077 · 2@1064,2267 | missed |
| XVIII | 1@2294,1235 · 1@2281,1508 | missed |
| XX | 1@2212,1705 · 1@2203,1801 | missed |
| XXVII | 1@2260,3684 · 2@1262,850 | missed |
| XXVIII | 1@2234,3832 · 2@1220,972 | found |

False positives were CVIII, CXXII, CXXIIII, LXX, LXXIII, LXXIIII, LXXVI, LXXVIII, LXXVIIII, XCIII.
