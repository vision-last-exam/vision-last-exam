# Comparing two continuations of the inscription

The evidence below uses X and upright F from v0.2.0. It assumes the mate and rotation are known. The column readings are retrospective. [Side-by-side comparison](../compare.html) and [reproduction notes](../README.md). Neither the original E nor a published join is read by these three scripts.

The right placement has real visual support. The long, nearly straight part of the break fits better there, and the upper graph in F’s right column resembles the vessel-like sign ending X. But the pieces are being joined in sequence. Aligning two similar graphs across the break reads them twice. If both are 貞 and the column continues, the right placement gives 貞 → 貞 → 王. On the left, the worn upright and the following curl admit the reading 貞 → [王] → 旬. Two independent examples, Heji 36487 and 36493, attest 貞 followed by 王旬 in this class of inscriptions ([textual parallels](https://wxs.swu.edu.cn/info/1024/1413.htm)). Neither is the target inscription.

There is limited room below the right-hand 王. Its bottom bar is near y=198–200 in upright F. The local support extends at most to y=227 across five thresholds, leaving at most about 29 px, versus roughly 60 px for the curled form on the left. Continuing at that size in the same surviving column would be difficult. A column change, a missing continuation or a different segmentation is still possible.

The corner favors the left in 28/30 settings, the flatter segment favors the right in 30/30, and the combined span favors the left in 18/30. These are sensitivity settings on one pair, not accuracy estimates. Three fresh offline Astra xhigh runs chose the right third. This explains the ambiguity and what the removed cue used to supply. It does not by itself establish a trained-human difficulty threshold or exclude every alternative reading.


Run `python3 -B reading.py`, `python3 -B stress.py` and `python3 -B joint.py` here with the versions in the parent README. The first two print the attached JSON tables. The third prints the full profile sweep. Coordinates are in pixels of the supplied rubbings. The assessment of space concerns the surviving support only.
