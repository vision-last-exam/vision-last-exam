## Cross-check

Run `python checkdiff.py PATH_TO_nsd_images_annotations TASK_ROOT` on the matched images and masks from annotations.tar.zst. See the accompanying README.md for class IDs. Reconstruct each displayed plane, identify by exact pixel digest without depending on the shuffle, and use separate binary masks with countNonZero instead of the generator's single histogram. All 42 images match. The area counts refer to the original 2560 by 2560 lattice. Only the four designated classes contribute. A value 255 present in the files is outside these classes. We do not infer its anatomy.

The final statistic is 100 × [5/(5+6) − 7/(7+4)], with numbers standing for class areas. The two tissue compartments have their own denominators. Section 17 has no annotated gas in the xylem, but its pith has much less air than in 30. Comparing only the xylem gives a different result.

| Measurement | #30 (points) | #27 (points) |
|---|---:|---:|
| Native masks | 57.036 | 38.011 |
| Erode each class by one pixel | 58.861 | 38.878 |
| Dilate each class by one pixel | 55.304 | 37.169 |
| Nearest-neighbor masks at displayed size | 57.004 | 38.104 |

These perturbations preserve the top two among all 42. The individual class dilations are a sensitivity check and do not define a new annotation. A blind first-ID answer and the largest total gas-filled xylem area (#28) both fail. As a limited image baseline, threshold the displayed intensity at 40,45,...,120. Rank by total dark area, by summed areas of dark components with 15–1300 pixels, or by count of such components. Two of 51 settings select #30 uniquely. Those settings illustrate the limits of this screening procedure. This is an image-area comparison, not a direct measurement of conductivity.

| Rank | File | Air pith | Water pith | Gas xylem | Water xylem | Difference (points) |
|---|---|---:|---:|---:|---:|---:|
| 1 | 30 | 740067 | 162732 | 240651 | 724313 | 57.0359 |
| 2 | 27 | 147798 | 201249 | 10503 | 231937 | 38.0111 |
| 3 | 39 | 518871 | 891561 | 0 | 736121 | 36.7881 |
| 4 | 17 | 525054 | 925537 | 0 | 695417 | 36.1959 |
| 5 | 35 | 531616 | 970839 | 0 | 663125 | 35.3832 |
| 6 | 34 | 505510 | 932239 | 0 | 686094 | 35.1598 |
| 7 | 12 | 496904 | 932638 | 0 | 682063 | 34.7597 |
| 8 | 16 | 328715 | 615767 | 1555 | 519346 | 34.5052 |
| 9 | 11 | 311719 | 609454 | 1868 | 520368 | 33.4817 |
| 10 | 23 | 305303 | 610251 | 2104 | 515333 | 32.9396 |
| 11 | 07 | 299861 | 642297 | 1969 | 483260 | 31.4213 |
| 12 | 20 | 795016 | 1899845 | 0 | 711460 | 29.5012 |
| 13 | 42 | 271714 | 648863 | 1861 | 523201 | 29.1612 |
| 14 | 15 | 1001944 | 2080213 | 80353 | 660786 | 21.6661 |
| 15 | 01 | 827046 | 1651357 | 177299 | 778223 | 14.8149 |
| 16 | 28 | 992559 | 1183265 | 328491 | 630572 | 11.3664 |
| 17 | 03 | 488949 | 1108359 | 164431 | 618459 | 9.6077 |
| 18 | 18 | 898491 | 1639553 | 280407 | 694485 | 6.6380 |
| 19 | 36 | 422279 | 2233729 | 138142 | 803729 | 1.2322 |
| 20 | 40 | 0 | 2016083 | 0 | 723355 | 0.0000 |
| 21 | 32 | 0 | 1973242 | 0 | 788311 | 0.0000 |
| 22 | 14 | 0 | 2028505 | 0 | 743719 | 0.0000 |
| 23 | 21 | 0 | 2037157 | 0 | 704357 | 0.0000 |
| 24 | 13 | 0 | 1995827 | 0 | 718850 | 0.0000 |
| 25 | 37 | 0 | 2275622 | 21390 | 1129677 | -1.8583 |
| 26 | 33 | 117568 | 925238 | 67531 | 406341 | -2.9767 |
| 27 | 10 | 0 | 809138 | 24265 | 425586 | -5.3940 |
| 28 | 04 | 94680 | 915006 | 75972 | 415158 | -6.0916 |
| 29 | 09 | 106376 | 931138 | 76330 | 345212 | -7.8544 |
| 30 | 06 | 0 | 262843 | 19301 | 212264 | -8.3350 |
| 31 | 02 | 76982 | 923391 | 83588 | 408002 | -9.3083 |
| 32 | 38 | 90244 | 906148 | 81358 | 358455 | -9.4412 |
| 33 | 05 | 0 | 1767797 | 120005 | 1035588 | -10.3847 |
| 34 | 29 | 0 | 1922758 | 103039 | 760053 | -11.9384 |
| 35 | 31 | 0 | 2791766 | 112460 | 809554 | -12.1972 |
| 36 | 19 | 0 | 2223193 | 216627 | 952017 | -18.5366 |
| 37 | 24 | 0 | 525237 | 43772 | 161298 | -21.3449 |
| 38 | 08 | 0 | 436233 | 40946 | 144477 | -22.0825 |
| 39 | 26 | 0 | 1627599 | 234002 | 739638 | -24.0337 |
| 40 | 41 | 0 | 2111764 | 284476 | 875814 | -24.5177 |
| 41 | 25 | 0 | 1343031 | 282229 | 854976 | -24.8178 |
| 42 | 22 | 0 | 82617 | 277109 | 511398 | -35.1435 |
