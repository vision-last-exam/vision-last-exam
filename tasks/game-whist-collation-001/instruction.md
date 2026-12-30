# Two tables, one match

An American whist final was published with a diagram for **each trick at each table**. The clubs played the same deals on both sides of the room. Rebuild their duplicate record, trace where the same physical card identities entered different tricks, and audit the changing match lead.

This is a collation exercise using actual printed play. The pages were split and reordered for this exercise. All files are grayscale PNGs in `/workspace/`. You have all 35 deals following the opener, in the form below. Use only these materials.

## Finding the records

Each trick diagram occupies a 704-wide, 872-high tile. Files stack tiles top to bottom. A packet keeps its original table and consecutive tricks. No packet straddles deals.

| Tricks | Table 1 | Table 2 |
|---|---|---|
| 1–2 | A | E |
| 3–6 | B | F |
| 7–10 | C | G |
| 11–13 | D | H |

Each letter has files numbered 01 through 35, e.g. `B<nn>.png`. A's numbers are the chronological **board indices** for this exercise. The seven other letters have each been shuffled independently. Every board takes one file of each letter, every file is used once, and a packet's tiles stay in their given order. `R<nn>.png` belongs to A with the same number. Its line names the turned card and the dealer. Use the **suit** for trump and the **seat** for dealer. Ignore the turned rank for matching, as even a turned rank can be misprinted.

The eight lowercase files `k00.png` through `k03.png` and `k10.png` through `k13.png` are the unshuffled opener. The first digit selects Table 1 or 2 respectively (0 or 1), the second selects the four trick intervals in the order above (0 to 3). These files are reference material, excluded from the requested rows. Hearts were trump, North dealt, and Table 1 and Table 2 North–South won seven and six tricks respectively.

## Reading the game

* Each board starts afresh with the 52 distinct cards. A seat receives the same set of 13 cards at both tables. Each seat plays one of its remaining cards per trick. The position of a card in the cross is always its owner — North above, East right, South below, West left. The players go clockwise N, E, S, W, back to N.
* The first leader is the next seat clockwise from the dealer. Others must follow the led suit if they still have any. Otherwise they can play any remaining card. The highest trump played wins. If there is no trump played, the highest card of the led suit wins. The winner leads the next trick. This rule governs throughout. The small curved arrows generally run from the leader toward the second player, but some are printing errors. **Use the winner rule even where an arrow disagrees.**
* Cards have a one-letter suit followed by rank. Clubs C and spades S are solid, hearts H and diamonds D outlined. Ranks from low to high are `23456789TJQKA` (T = ten, J = knave, A = ace). Count the pips for 2–10. The ace has a single pip, with an ornamental wreath on the spade ace. Court figures have a suit in the upper left.
* To identify the figures, these are **Table 1 of the opener** locations as trick number and compass seat.

| Suit | J | Q | K |
|---|---|---|---|
| C | 1 W | 13 E | 12 S |
| D | 11 E | 2 N | 10 N |
| H | 8 E | 6 S | 6 W |
| S | 13 W | 4 W | 7 E |

Apply these three editorial corrections, supported by the original holdings registers and duplicate play. Tile numbers start at 1 within the named packet. In `C11.png` tile 3 South read S5 instead of H5. In `H29.png` tile 2 West read CA instead of HA. In `B07.png` tile 4 South read C4 instead of S4. No other changes to the pictured cards are needed.

Minneapolis played North–South at Table 1 and East–West at Table 2. Chicago played the other seats. The match credits the difference in tricks on identical hands. Begin at **+1 for Minneapolis** after the opener. Add the number of North–South tricks at Table 1 minus North–South tricks at Table 2 for each successive board. A negative balance favors Chicago.

## Deliverable

Write one regular UTF-8 JSON file `/workspace/answer.json`, at most 1 MiB. The only top-level key is `boards`, an array of 35 objects in A order. Each object has exactly these keys.

| Key | Required value |
|---|---|
| `packets` | Seven integers from 1 to 35 giving the file numbers in **B C D E F G H** order. |
| `links` | Four arrays in **N E S W** order. Each is a permutation of the integers 1 through 13. Entry number *j* gives the Table 2 trick in which that seat played the very card it played on trick *j* at Table 1. |
| `captures` | Two arrays, first Table 1 then Table 2. Each contains the 13 **winning card codes** in trick order, as uppercase two-character suit-rank strings. |
| `balance` | The signed integer match balance **after** this board, including the opener. |

All trick indices are one-based. Use JSON integers for numbers, without decimal points or exponents. Do not use duplicate keys or extra fields. Object key order and JSON whitespace are immaterial. Reward is 1 for an exact complete reconstruction and 0 otherwise.
