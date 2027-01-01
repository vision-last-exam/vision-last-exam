## Reconstruct the single-stroke register

Read the actual enclosures in the [Hannover manuscript](https://digitale-sammlungen.gwlb.de/iiif/00068196/ptif/00000596.ptif/0,0,2658,4280/full/0/default.jpg), LH 35 XIII 1, Bl. 300v. The following are the capital-I tallies (one stroke) in the [HME-Leibniz transcription](https://doi.org/10.5281/zenodo.18804566). This is an operational index of the marks on the page. It does not assume a chronology or a particular reason Leibniz marked a term.

| Power | Upper brace | Lower brace | Upper reading | Lower reading | Formula IDs |
| ---: | ---: | ---: | --- | --- | --- |
| 3 | 2 | 1 | −c³e | +c³e | 16 / 21 |
| 2 | 2 | 2 | −ae³ | +ae³ | 28 / 32 |
| 2 | 2 | 2 | +bc³ | −bc³ | 28 / 32 |
| 1 | 1 | 2 | +b²ce | −b²ce | 36 / 42 |
| 1 | 2 | 1 | −a²ce | +a²ce | 38 / 40 |
| 0 | 1 | 1 | −ab²e | +ab²e | 46 / 47 |
| 0 | 1 | 1 | +a²bc | −a²bc | 46 / 47 |

The cubic band makes a useful visual check. Its upper left +ce³ has **two** marks at the lower left of the enclosure, as does its lower right partner −ce³. The other two corner terms have one mark each. The lower left c³e has the 3 on the c and a single angled stroke below. In the quadratic band +bc³ has its single mark **above** the loop. In the linear band the active line runs below a long diagonal cancellation. Ignore partial loops enclosing only a coefficient. The single notch on −b²ce is at the bottom of its loop. In the constant band each row has just one long brace and two matching strokes.

## Why the literal caption fails

The discrepancy is in the **lower row of the linear band**. The small title is −tψ, where −vω is required. The analysis concerns the written symbols, without assuming that the author made a particular mental error.

1. In the lower part of `work.png`, the two products have cubic terms with coefficient sequences (cce,r,t,w) and (cee,s,v,μ) from the highest power down. The respective linear factors are cez−ψ and cez−ω. The displayed long products themselves show −tψz and −vωz. The left factors are also registered in the source transcription as expressions 12 and 13.
2. In `table.png`, compare the negative titles just above the braces. For powers 3, 2, 1 and 0 the upper series is −cceψ, −rψ, −tψ, −wψ. The lower is −ceeω, −sω, **−tψ**, −μω. The six positive titles are cer, ces, ect, cev, cew and ceμ. The second negative title of the quadratic band is faint and is read directly here. It is not needed to infer the aberrant letter pair.
3. At image coordinates x=1090–1187, y=534–592 and x=1050–1159, y=685–730 the downstroke and crossbar of t and descending ψ repeat, despite the lower register belonging to the other product. The released formula labels 37 and 41 independently record the same literal expression. These are two observations in one edition, not two independent editions.
4. Test the emendation against the expansion itself. From the earlier definitions, v=b²c+2abe−2ac and ω=bc+e. Multiplying gives a leading −b³c² and final terms −2abe²+2ace in the lower row. The upper −tψ cannot supply those terms. This checks even the direction of correction without relying on a disputed interior overwritten numeral.

There is a second way to see why the emendation matters. The positive upper brace of the linear band gives cew with w = b² − a²b, hence the single-marked +b²ce. Its counterpart is produced by the b²c in v times the e in −ω. With the written −tψ there is no b²ce at all, since t = a²e + 2abc − 2be and ψ = ae + c. The repair recovers that missing counterpart.

Across the four bands, symbolic multiplication using the literal captions gives seven pairs with opposite unit coefficients. This is the correct **number** but includes the double-marked cubic pair and omits the b²ce pair. Repairing the caption gives eight candidate pairs. Reading the actual strokes gives the seven in the table. This is why neither guessing by count nor using only formal cancellation is sufficient.

## Reproduce the checks

Use the source release directory containing source_images.zip, annotations.txt and annotations.zip. The two panels retain native sampling. Formula IDs here are indices within the source image. The first check uses named formula groups and parses the recorded enclosures. A separate check reconstructs rows and columns from polygon geometry and reads all balanced tally macro arguments. Both use the same editorial source. The algebra check expands the two products from the manuscript definitions without consulting the answer. The worked solution records the visual readings explicitly, then derives the pairs and caption. It is a worked transcription, not an automatic handwriting recognizer.

    python authoring/build.py SOURCE rebuilt
    python authoring/confirm.py SOURCE
    python authoring/audit.py environment/assets
    python solution/infer.py environment/assets --show
