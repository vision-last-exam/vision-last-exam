# Continuation evidence — art-newsprint-chain-001

All seven graded pairs were checked against the source page scans at 2400 px width. The boundary text below is transcribed from the crops in `evidence/`; each link is reciprocal in the Staatsbibliothek annotations (`next_part`/`prev_part`).

| Chain (region IDs) | Source annotations | Page(s) | Continuation evidence |
|---|---|---|---|
| `R27` → `R09` | `cfd7b290…` → `20e9464d…` | 1 → 1 | Head ends mid-clause `… daß`; tail begins `Publikum gegen ungeeignete und unzuverlässige Geschäftsleute zu schützen …` |
| `R10` → `R19` | `c76c7d3d…` → `361b95fa…` | 1 → 2 | Head ends `… nach Quarantäneanstalten und`; tail begins `Schlachthäusern gestattet; …` |
| `R16` → `R29` | `03e95193…` → `cf75a92f…` | 1 → 2 | Head (`Aus dem Berliner Musikleben`) ends `… verleugnet sich`; tail begins `auch nicht in der Auffassung. …` |
| `R01` → `R04` | `5157ba2b…` → `d6fe1be9…` | 2 → 2 | Head (`Die Affäre Castellane`) ends a paragraph in column 2; the next column begins at the top with no headline `Der Schwiegersohn des Herrn Gould richtet dann ein anderes Telegramm …`, continuing the same Castellane/Gould story |
| `R13` → `R07` | `7d05c56a…` → `1e360c07…` | 2 → 2 | Head (`Das Stocken der englischen Entsatzarmee`) ends column text `… am 6. Januar verwundet worden war.`; next column top carries the closing note `An der hiesigen Börse war heute das Gerücht verbreitet … General Buller …` with no new headline |
| `R28` → `R26` | `8559a334…` → `dcbc169e…` | 2 → 2 | Head (`Der Intendant!`) ends mid-sentence `… Wenn mit dieser Personaländerung dem Hoftheater`; tail begins `in Gotha ein Dienst geschah, so kann man ihr nur zustimmen …` |
| `R08` → `R11` | `8f4c0301…` → `b53ecbc6…` | 3 → 3 | Head (`Erforschung der Südpolargegenden`) ends `… Ende März 1902 soll das Schiff`; tail begins `Station auf den Süd-Shetlands-Inseln zurückkehren …` |

The remaining 17 candidate regions are complete articles within a single annotated polygon (`article` tag), have no `next_part`/`prev_part` partner, and are therefore not in the answer.

## Complete 31-region accounting (exclusion audit)

All 31 regions in `environment/assets/regions.json` are accounted for below: 7 `article_head` + 7 `article_tail` form the 7 reciprocal pairs, and the remaining 17 are standalone `article` regions with no `next_part`/`prev_part` link. `authoring/evidence/standalone_tops.jpg` shows the top of every standalone region; they are self-contained items with their own leading heading/lead and complete text, not continuation-tail fragments. In particular, the two non-mid-sentence pairs remain unique: `R01 -> R04` continues the named Castellane/Gould report in the next column with no new headline (and no other candidate tail matches its prose), and `R13 -> R07` continues the Boer-war report at the top of the next column with no new headline (its General Buller content does not fit any other head). No standalone region supplies a competing continuation seam.

| Region | Page | Source tag | Role / exclusion reason |
|---|---|---|---|
| `R01` | page_02.png | `article_head` | head of pair `R01` -> `R04` |
| `R02` | page_02.png | `article` | standalone (`article`; not in answer) |
| `R03` | page_03.png | `article` | standalone (`article`; not in answer) |
| `R04` | page_02.png | `article_tail` | tail of pair `R01` -> `R04` |
| `R05` | page_03.png | `article` | standalone (`article`; not in answer) |
| `R06` | page_01.png | `article` | standalone (`article`; not in answer) |
| `R07` | page_02.png | `article_tail` | tail of pair `R13` -> `R07` |
| `R08` | page_03.png | `article_head` | head of pair `R08` -> `R11` |
| `R09` | page_01.png | `article_tail` | tail of pair `R27` -> `R09` |
| `R10` | page_01.png | `article_head` | head of pair `R10` -> `R19` |
| `R11` | page_03.png | `article_tail` | tail of pair `R08` -> `R11` |
| `R12` | page_02.png | `article` | standalone (`article`; not in answer) |
| `R13` | page_02.png | `article_head` | head of pair `R13` -> `R07` |
| `R14` | page_03.png | `article` | standalone (`article`; not in answer) |
| `R15` | page_01.png | `article` | standalone (`article`; not in answer) |
| `R16` | page_01.png | `article_head` | head of pair `R16` -> `R29` |
| `R17` | page_02.png | `article` | standalone (`article`; not in answer) |
| `R18` | page_02.png | `article` | standalone (`article`; not in answer) |
| `R19` | page_02.png | `article_tail` | tail of pair `R10` -> `R19` |
| `R20` | page_03.png | `article` | standalone (`article`; not in answer) |
| `R21` | page_01.png | `article` | standalone (`article`; not in answer) |
| `R22` | page_03.png | `article` | standalone (`article`; not in answer) |
| `R23` | page_03.png | `article` | standalone (`article`; not in answer) |
| `R24` | page_03.png | `article` | standalone (`article`; not in answer) |
| `R25` | page_02.png | `article` | standalone (`article`; not in answer) |
| `R26` | page_02.png | `article_tail` | tail of pair `R28` -> `R26` |
| `R27` | page_01.png | `article_head` | head of pair `R27` -> `R09` |
| `R28` | page_02.png | `article_head` | head of pair `R28` -> `R26` |
| `R29` | page_02.png | `article_tail` | tail of pair `R16` -> `R29` |
| `R30` | page_02.png | `article` | standalone (`article`; not in answer) |
| `R31` | page_02.png | `article` | standalone (`article`; not in answer) |
