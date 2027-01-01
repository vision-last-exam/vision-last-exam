# Collate column breaks in two copies of The Tale of Genji

A catalogue of quotations from a printed edition has lost its cross-references to a handwritten copy. Locate each quotation on the manuscript leaves and recover where its text breaks between columns. Use the supplied images only.

## Read the two sources

- `/workspace/quotes_1.png` through `/workspace/quotes_3.png` contain 24 continuous excerpts from the printed edition. The heading Q01–Q24 identifies each excerpt. Read its main text **downward**. The ten numbered ticks on the left indicate ten successive characters. Ignore smaller side glosses and any traces of neighboring characters beyond the numbered range.
- `/workspace/leaf_1.jpg` through `/workspace/leaf_8.jpg` each show a manuscript page with ten main text columns. Use the file number as the page number. Count columns from **1 at the right** to **10 at the left**. Read down each column, continuing at the top of the next column to the left. Small red marks and marginal notes are outside the text.

Each quotation has one matching ten-character sequence among these pages. It runs from the **bottom of one column** directly to the **top of the next** on that same page. Both parts contain at least three characters. There are no missing or inserted characters in a match. Do not assume that an excerpt is a complete word or sentence.

The two copies differ in handwriting, ligatures, and sometimes the historical forms of kana. Match the sequence of characters. Accept alternative letterforms of the same kana and disregard voicing marks. Keep a kanji distinct from its phonetic reading. A continuous brush stroke can span several characters. Count by the numbered positions in the printed excerpt. Unnumbered small glosses and diacritic dots do not take positions.

## Answer

Write one JSON object to `/workspace/answer.json` with exactly the decimal string keys "1" through "24" without leading zeros, corresponding to Q01 through Q24. Each value must be an array of three integers `[page, column, count]`.

- `page` is the manuscript file number, 1–8.
- `column` is the starting column, 1–9 from the right.
- `count` is the number of quotation characters in that starting column, 3–7. The character at tick `count` ends that column. The character at tick `count + 1` begins column `column + 1`.

Reward is 1 only if all 24 triples are correct. Missing, duplicate or extra keys, malformed answers and any incorrect entry give reward 0.
