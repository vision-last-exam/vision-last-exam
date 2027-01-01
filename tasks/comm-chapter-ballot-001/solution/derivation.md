## Align the voices with the roll

The names in the columns are in an oblique case. A declaration normally opens with the elector in the nominative, followed by the oath and a candidate in the accusative. The candidate can be a voter elsewhere. Read the abbreviation for the office, the start of the given name and the surname together. Match a name once across the packet. Do not count partial words from a neighbouring declaration as a second vote.

The long card (31) contains five declarations. The cantor at its head is Arturus de Vaudetar, identified by office on the roll. The first three electors also appear as the other scrutineers' witnesses. The witness mentions confer no extra votes. Louet names Gobaille in two capacities. He is B04 and represents the absent Rochechouart, B05. Louviers in card 33, A09, is a different person and represents Pompadour, A10. Their choices are P and p. Courcellis, A04, was examined at his house. His *postulavit* for Rely counts as his own choice. The two Cambrays are the chancellor Ambrosius and Guillermus. The two du Bellays are Ludovicus and Martinus.

Card 06 shows Poncher choosing Hacqueville. In another declaration Gobaille chooses Poncher. Consequently it would be wrong to assign candidates their own votes. These links, the proxies and the exceptional off-site declaration are particularly useful when checking that the whole roll has been accounted for.

## Reading ledger

A, B and C are the left, central and right columns. The last column below gives the page number in the register and one-based PAGE XML line range including the page numerals. Line numbers are an audit aid, not part of the problem. The packet preserves adjacent text when records run together and is independently ordered by a hash of the source spans.

| Seat | Identification | Vote | Page · lines |
| --- | --- | --- | --- |
| A01 | Luillier | G | 272 · 17–20 |
| A02 | Cantor Vaudetar | G | 272 · 6–9 |
| A03 | L du Belloy | G | 272 · 20–22 |
| A04 | Courcellis | R | 274 · 30–35 |
| A05 | Henry | G | 272 · 23–24 |
| A06 | A Cambray | G | 272 · 25–26 |
| A07 | Quentin | G | 272 · 27–28 |
| A08 | Meleun | G | 272 · 29–30 |
| A09 | Louviers | P | 272 · 31–33 |
| A10 | Pompadour | p | 272 · 31–33 |
| A11 | Picart | G | 272 · 10–12 |
| A12 | Cerisay | P | 272 · 34–35 |
| A13 | Samxon | P | 272 · 36–37 |
| A14 | Lenfant | G | 273 · 3–4 |
| A15 | Chasteaupers | G | 273 · 5–6 |
| A16 | Condurier | G | 273 · 7–8 |
| B01 | Compains | P | 273 · 9–10 |
| B02 | Simonis | P | 273 · 11–12 |
| B03 | G Cambray | P | 273 · 13–14 |
| B04 | Louet | G | 272 · 13–17 |
| B05 | Rochechouart | g | 272 · 13–17 |
| B06 | Bourcier | G | 273 · 15–16 |
| B07 | Hacqueville | P | 273 · 17–18 |
| B08 | Garin | G | 273 · 19–20 |
| B09 | Legay | G | 273 · 21–22 |
| B10 | Lailly | P | 273 · 23–24 |
| B11 | Saulay | P | 273 · 25–26 |
| B12 | M du Bellay | G | 273 · 27–28 |
| B13 | Reffuge | P | 273 · 29–30 |
| B14 | Fabry | G | 273 · 31–32 |
| B15 | Boucart | P | 273 · 33–34 |
| B16 | Michel | G | 273 · 35–36 |
| B17 | Ruzé | P | 273 · 37–38 |
| C01 | Gannay | P | 274 · 2–3 |
| C02 | Besançon | G | 274 · 4–5 |
| C03 | Parpas | P | 274 · 6–7 |
| C04 | Gaignon | G | 274 · 8–9 |
| C05 | Brissonnet | P | 274 · 10–11 |
| C06 | Poncher | H | 274 · 12–13 |
| C07 | Gobaille | P | 274 · 14–15 |
| C08 | Emery | P | 274 · 16–17 |
| C09 | Paris | P | 274 · 18–19 |
| C10 | Prevost | G | 274 · 20–21 |
| C11 | Chambon | P | 274 · 22–23 |
| C12 | Juvenel | G | 274 · 24–25 |
| C13 | Mesnart | P | 274 · 26–27 |
| C14 | Basin | G | 274 · 28–29 |

## Cross-check

The record for the election in August 1492 comes from the [e-NDP curated image and PAGE XML release](https://doi.org/10.5281/zenodo.7575693). Entry 0001_Left is the roster on register page 260. Images 0013_Left, 0014_Right and 0015_Left are the open reading of the scrutiny on pp. 272–274. **0016_Right, p. 275 is withheld**. Its independent comparison of numbers gives 47 voices, with 24 for Gobaille, 21 for Poncher, one for Hacqueville and one for Rely. That tally cannot recover the 47 positions. The key uses the individual declarations. The counts also agree after assigning the two represented voices to their principals. A later address on p. 278 has an untranscribed line in its XML. It is not used to supply, reject or correct any vote.

The worked solution contains a reading of each card and of the three name columns. It joins them offline. It does not claim automatic Latin handwriting recognition. The separate archive check in `authoring/confirm.py` recovers the three columns from baseline locations, parses grammatical subjects and choices in the continuous transcription without the clipping boundaries, resolves the two procurations, and verifies every link and both tallies. It also compares the supplied crops to the archive. The clipping rule preserves full page width and the neighboring ascenders and descenders. A partial line can be visible twice. Each complete declaration is assigned once.

## Reproduction

Use the unzipped e-NDP_dataset.zip as SOURCE. The relevant subfolders are HTR_Ground-Truth/images and HTR_Ground-Truth/page_xml. Use Python with Pillow and NumPy. The audit and solution also work without the source archive.

    python authoring/build.py SOURCE new_build
    python authoring/confirm.py SOURCE
    python solution/infer.py environment/assets
    python authoring/audit.py environment/assets
