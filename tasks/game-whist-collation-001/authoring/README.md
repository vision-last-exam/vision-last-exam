# The case of the two tables

## Independent model record

See [the local GPT-6.3 Astra High evaluation](astra-high/README.md) for item-level performance, blind conditions, source limitations and replay instructions. The pretrial checks below refer to task development. Human review remains pending.

The Hamilton Club Trophy final was played in Chicago on June 24, 1893. The American Whist League published a schedule of this match, including the holdings, lead arrows, card pictures and trick tallies. In the unscored opener the sides already differed by one trick. The subsequent 35 deals produced 18 unequal table scores. Across those deals the two tables used different winning cards on 353 of the 455 corresponding trick numbers. Only 445 of 1,820 seat-card comparisons preserve the trick number. A reconstruction should track cards through changed lead and capture sequences even on a deal where the scores agree.

The reordering is an archival exercise. The event, diagrams, second plays, holdings and scores predate this exercise. The claim concerns the published record under disclosed editorial readings. It cannot establish whether a balanced error entered both original records at the time of play. The historical identifier of the trial is recorded in the evaluation manifest.

## Public-input proof

1. Each suit and rank has two public reference impressions in the opening deal. Inspect the court figures at the listed positions, count spot pips, and read suit shapes. Each diagram has four fixed compass positions even as the leader changes. In a 704 by 872 tile a useful approximate origin is (352,436), with displacement (0,±265) and (±203,0). The faces are roughly 186 by 266 pixels. Keep search space around the frames for registration. Some appearances are gray because of mixed-resolution inserts in the book scan.
2. For each table form the union of card sets from each possible quartet of sections. A full deck has 52 elements. Enumerating all 1,500,625 quartets per table on the verified optical reading gives exactly 35 complete decks on each side. These use every packet once. The numbers of alternatives missing only one card are two and zero. This identifies each table's runs without any reference to historical names or margin arithmetic.
3. Compare the four 13-card holdings of every first-table quartet with every second-table quartet. Each true counterpart shares all 52 seat-card identities. The strongest wrong one shares 23. The deck test plus this check eliminates all alternative packet links. A seat never repeats a card, so all 1,820 trick links are then single-valued.
4. At the start of each board, read the R strip. The dealer rotates E, S, W, N starting on index 1. A single leader and an ordered four-card trick give a unique winning card. Propagate the winning compass seat, verify following suit with the cards still available, and update the signed difference. This verifies all 910 captures and 35 balances without looking at printed totals. There is no continuous score tolerance.

The oracle uses the opener's Table 1 as an optical key. Its only manually entered observations are this unscored reference reading, example suit and seat words visible on the R lines, and the three substitutions in the prompt. The algorithm checks the rotation against the heading images. It computes local normalized cross correlations, uses the upper and lower central pip sites to separate 6, 7 and 8, finds minimally incomplete decks provisionally, matches hands, and enforces one of each card. It checks that both plays actually have the same hands and follow suit. The legend and optical decisions can be checked under enlargement. The other opening impressions provide a second reading.

## Record audit

All page numbers below are one-based **PDF** pages of the edition in NOTICE. The original PDF is available [from the Internet Archive](https://archive.org/download/proceedingsamer00leaggoog/proceedingsamer00leaggoog.pdf). See [the archive entry](https://archive.org/details/proceedingsamer00leaggoog) and the [independent 1895 report of the 1893 champion](https://dai.mun.ca/pdfs/eveherald/18950911vol06no222EveningHerald.pdf#page=2). The contemporary league volume is the primary authority. Its records are multiple witnesses within one publication, with shared provenance. No claim is made that the later news report confirms individual tricks.

* For exercise board d, the deal number in print is d+1. Consult pages 177+4d through 180+4d, left column then right. The exercise's zero index here means the reference deal. The top of each first page has an independent register of holdings followed by the turned card. Each trick's lower right tally is outside the supplied diagram. Page 321 gives a separately typeset recapitulation for every board. Page 168 gives the account of the final and round scores. The [US Copyright Office](https://www.copyright.gov/comp3/chap300/ch300-copyrightable-authorship.pdf) discusses mechanical reproductions in §313.4(A).
* The public reconstruction was recorded before opening the page map, hand registers, tallies or recap. See selection-plan.md for the scope, changes to crop registration, temporary mistaken court labels and pre-comparison digest. The provisional placements matched all 245 unknown original page associations. Its post-opener N–S counts were 221 and 218. Each of the 70 table subtotals agreed with page 321. Including the opener gives 228 versus 224. In rounds of twelve, the N–S counts were 62/56, 83/85 and 83/83 as on page 168.
* record.txt gives an auditable optical transcript of the two tables **before** the three editorial substitutions. Each line gives board index, table, turned card, the thirteen indicated leaders and thirteen groups of four two-character cards in NESW order. The impressions were read with computational and visual assistance during the public reconstruction. The transcript alone is not an independent authority. The source pages, counterpart card, pre-existing listings and totals are essential to the check. The opener is excluded.
* holdings.txt was read separately from the pre-play grids after the provisional reconstruction. Each line has four groups of four seat strings, one group per suit in H C D S order, seats NESW, '-' for void. Kn is J and 10 is T. Of 1,820 entries, 1,819 agree. On exercise board 2 the printed register has DJ twice, under North and West, omitting DK. Both diagram streams put DK in West. recap.txt transcribes the N–S columns from p321 in board order with the dash/dots for no tricks recorded as zero.
* The three disclosed corrections were identified by comparing the duplicated ranks and missing ranks across hands. On board 3 the South card in C11 tile 3 duplicates H5 in East, yet South holds S5 in the register and plays it in G29 tile 1. On that same board, H29 tile 2 West repeats North's HA, yet the register and D27 tile 3 show CA. Board 23 B07 tile 4 South repeats West's S4, yet the register gives South C4 and F25 tile 2 shows that card. The changed suits are explicit givens. The diagrams themselves are unretouched.
* The turned card on board 21 reads D9 East. D9 is held by West in both plays and the register. The suit and dealer are sufficient. Eight leader arrows disagree with winner-led recurrence, listed by audit.py. Applying each literal arrow solely to its own trick happens to leave all winning cards unchanged here. In a visual check of the 910 cumulative N–S tallies, the two discrepancies spotted are board 25 trick 13 at both tables, p280. The side tallies print seven N–S, whereas the trump king and p321 both give six at each table. The two errors cancel in the difference. No hidden correction to the winner rule is required.

## Tests and limitations

controls.py reproduces controls.txt. The board and seat coordinates in error lists are one-based.

| Method | Packet links out of 245 | Evidence |
|---|---:|---|
| Identity order, no media | 8 | No full board |
| Match PNG sizes by assignment | 12 | No full board |
| Paper, borders, compass letters and ink histogram | 14 | No full board. Even within a page the side-by-side pair counts are only 2,4,8,5 out of 35 by interval |
| Cross-interval deck assembly using ordinary optical nearest matches | 245 | 43 card differences from the editorial reading before deck assignment. Two wrong cards still after deck assignment |
| Same method with the second opener as optical key | 245 | 46 raw differences and ten remaining after enforcing complete decks |
| Central pip check, editorial givens and deck assignment | 245 | All 3,640 cards and all final fields with either optical key |

There are no sidecars, EXIF or PNG text. The nonvisual controls already lose on packet association even if given every other output. With the independent random permutations, guessing even one full unobserved packet section has probability 1/35!. Matching corresponding intervals in isolation even with perfect labels gives 35,35,31,30 of 35 paired columns. Knowing all physical pairings within pages would still leave three out-of-order page series. Deck reasoning is particularly powerful and should be reported as such. The conventional local classifier alone does not solve the task. The oracle's constrained match can be implemented with ordinary numerical libraries after reasoning about the record. An effective code-enabled solver could succeed.

The minimum change in summed correlation for any different full-deck assignment at the recovered grouping was 0.0420 with the pip rule and three givens. This is a diagnostic, not an image uncertainty bound or grading threshold. A second exemplar set gives identical final cards. A 9 by 9 Gaussian blur at sigma 2 and a hard threshold at 155 on the test diagrams each preserve all packets and cards. Moving their nominal registration 3 pixels right and 3 up without updating the reference causes three packet errors and two wrong symbols under the correct grouping. This tests sensitivity of the small fixed windows. The offset is absent in the released assets. A cue failure is detectable whenever the proposed counterpart holdings disagree. No input or threshold was selected to elicit model errors.

## Reproduction

Use Python 3.11 and the Dockerfile packages. The acquisition run used Poppler 26.02.0, Pillow 13.0.0, OpenCV 5.1.0, NumPy 2.4.6 and SciPy 1.17.1. From the task root, supply the original PDF and a new output directory.

```sh
python -B authoring/build.py /path/to/proceedingsamer00leaggoog.pdf /path/to/fresh-directory
diff -qr /path/to/fresh-directory environment/assets
python -B authoring/audit.py
python -B authoring/controls.py
```

build.py checks the source hash and reuses the measured coordinates. It recreated all 323 PNGs byte for byte locally. Other renderers or compression libraries might differ. coordinates.txt lists pixel coordinates in PDF rendering order at 600 dpi. At each new deal except the opener the first entry is the upper left of the 1868 by 124 heading. Each page then gives the diagram centers, left column top to bottom before right. Centers came from a common page grid, compass registration and card border alignment. The complete grayscale PDF rendering preserves the lighter inserts. White outside each cross merely excludes neighboring text and tally columns. The archival enumeration in audit.py regenerates packet numbers from the same seed and uses the two transcribed tables, registers, official subtotals and round account, with a separate set-based replay implementation. It also checks the digest of the pre-comparison packet, card, arrow, winner and score reconstruction. Pass an output path to that script to regenerate the expected answer. Neither authoring nor tests are supplied to the agent.

Development used Codex with GPT-6.3 Astra High requested. The independent offline evaluation is documented above. Human review is pending.
