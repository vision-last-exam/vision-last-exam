# Measurements on the released MP4s

The two-pass audiovisual reader recovered 240 of 240 words and all 40 speaker assignments. Rotating the four visual inputs with audio fixed moved all 40 transcripts with their corresponding mouths. With the same audio but only each middle frame repeated, it recovered 66 of 240 words and 0 of 40 complete instructions.

The overlap counts the intersection of non-pause word intervals on the four alignment tiers. It is an annotation measure, not a claim about individual waveform samples. The two SI-SDR columns give the best and next best mean values over all 24 assignments of estimated to withheld original tracks. The intended order was the unique winner in every clip. Correlation compares the decoded mono track with the sum reconstructed from the four source recordings.

| Clip | Overlap (ms) | Exact words | Cycled | Still | Best (dB) | Next (dB) | Mix correlation | Min log gap |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| clip01 | 1620 | 24 | 24 | 5 | 9.98 | -5.46 | 0.999937 | 2.030 |
| clip02 | 1430 | 24 | 24 | 6 | 10.09 | -3.43 | 0.999906 | 2.474 |
| clip03 | 1530 | 24 | 24 | 4 | 11.02 | -6.22 | 0.999929 | 1.947 |
| clip04 | 1130 | 24 | 24 | 7 | 9.28 | -3.63 | 0.999929 | 1.447 |
| clip05 | 1480 | 24 | 24 | 5 | 12.03 | -6.67 | 0.999971 | 3.206 |
| clip06 | 1740 | 24 | 24 | 8 | 10.07 | -7.25 | 0.999935 | 2.136 |
| clip07 | 1350 | 24 | 24 | 10 | 8.93 | -7.53 | 0.999916 | 1.497 |
| clip08 | 1040 | 24 | 24 | 5 | 9.70 | -3.52 | 0.999915 | 1.350 |
| clip09 | 1400 | 24 | 24 | 8 | 10.86 | -5.75 | 0.999966 | 5.286 |
| clip10 | 1370 | 24 | 24 | 8 | 9.14 | -4.33 | 0.999951 | 2.061 |

The last column is the smallest top-two log marginal difference across the 24 word positions in that clip. The final screen required a gap of at least 1.0 natural log unit for each position on the construction reader, in addition to an exact match and a non-repeated layout. These values are model-specific and uncalibrated. They describe the selected material and have no effect on the binary grader. Re-encoding can change model predictions, so rerun on the distributed MP4s identified by their SHA-256 values.
