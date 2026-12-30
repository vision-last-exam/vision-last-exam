# Replaying the concordance

Run `cd /workspace && python solve.py --check` with the result present. In a clean replay directory containing solve.py, index.json, stock.txt, sales.txt and totals.txt, run `python solve.py --write`. It creates the result exclusively and checks it against the in-memory serialization.

The source readings are manual. The optional viewer uses Pillow. For example `python view.py 173 1250 | base64 -d > detail.jpg` renders the journal with the panel markers from index.json. Page arguments below 100 select the stock book. Optional arguments following the width are left, top, right and bottom in original image pixels.

* stock.txt records candidate number, rough journal locator, dollar amount and a short visual cue. These cues are approximate, especially cursive names. The decisive evidence was the combination of position, money, date and customer. A dash in this table repeats an allocation over every number in an inclusive range. A plus connects numbers sharing a single amount.
* sales.txt records the matched lines in journal order. The first column is physical folio.panel, each subsequent field is one lot. Both plus signs and inclusive ranges group numbers inside a lot.
* totals.txt records the review totals for the covered portions of each panel. The script checks these, the index bounds, positive integer amounts, exclusive use of each selected number and full use of shared allocations. The checks establish consistency of the transcription. They cannot independently test the handwriting.

## Audit notes

* The numbered inventory starts on spread 11. On spread 19 the older run ends at 377 and the overwritten purchase numbers begin at 478. The title of the Baron at 505a matches the positive entry in 184.3. The earlier receipt of this picture in 171.1 is a credit.
* For the early pages, charges are matched to both the stock page written in red and the stock disposition. In 144.4 the first three charges match, with 237 the checked second interior. In 146.4 the two Haags share a sales line. The $500 in stock 211 is next to Oliver Ames and corresponds to 150.1 despite the copied 149. The Tapiro for Henry Field is in 151.1.
* The undollarized entry for Myers & Hedian in 150.4 refers to charging by Goupil. It supplies no positive amount for 356. The shipping note for 99 has no linked charge. The separate dispatches to Paris in 182.2 and 182.3 are actual charges.
* The ten dollar equivalents for Goupil in 154.2 sum to $9,371.25. The $170 replacement on the Maris line supersedes the crossed amount, and the stock figures for 234 and 287 are $554.75 and $1,060.25. The additional Maris entry in 172.4 is void.
* The dozen net auction postings in 160.2 sum to $5,591.62. The preceding auction belongs to another account. At 173.2 the written $146.79 for 319 reconciles the $4,048.39 total including the out-of-range $230. At 174.2 the excluded $60, $335 and $55 leave $2,139. The two Leclaires have separate sales lines.
* In 163.4 numbers 154 and 155 occupy one stock line with a shared $30. Stock 153 and 176 have the same April 4 disposition, together $60 at 167.3. The April 7 sale at 167.5 separately prices three at $15 each and one at $20.
* In 185.1 the correction by the Calix identifies 484. The remaining eligible painting total after omitting the $250 on another register is $1,220. In 188.3 only three of four unframed pictures on the second line are covered, $37.50. The $12.50 outside the stock range is separately annotated in red.
* The return of 321 appears in 179.1, the return of 503 in 181.1 and the return of 210 in 194.6. The original positive entries remain. Seiler 869 is on 197.3. The $350 on 183.3 involves the old inventory number 679 and a different title.
