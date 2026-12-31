## Task

**What did the dispatcher say?**

## Inputs

One speaker read the same twenty English commands twice, once in quiet (A) and once against noise (B). Each list was shuffled independently. Match the readings and recover every spoken command in A order from the silent video `/workspace/input.mp4` and the records below.

Each numbered screen shows one A reading on the left and one B reading on the right. They need not be the same command. Each column shows the face head-on above and in profile below. The takes can differ in speed, emphasis and pronunciation. The two cameras can differ slightly in timing. Each screen lasts 84 frames at 24 fps, starting with screen 01 at frame 0. Short clips hold their last frame.

### Surviving logs

A retained only the preposition. B retained only the letter. Each B reading corresponds to exactly one A reading and vice versa. A letter may recur.

| Screen | A preposition | B letter |
| --- | --- | --- |
| 01 | with | Q |
| 02 | at | V |
| 03 | with | P |
| 04 | with | N |
| 05 | by | D |
| 06 | in | R |
| 07 | in | Z |
| 08 | in | B |
| 09 | at | L |
| 10 | in | B |
| 11 | with | X |
| 12 | at | R |
| 13 | in | I |
| 14 | by | C |
| 15 | by | Z |
| 16 | at | H |
| 17 | with | E |
| 18 | at | G |
| 19 | in | A |
| 20 | at | T |

### Dispatch totals

For each digit, the first four counts give the numbers of commands with each action. The next four count the colors separately. Both sets of counts describe the same twenty commands, counted once each. The totals do not specify which action goes with which color. The logs and totals are accurate. Endings may repeat and were never logged.

| Digit | bin | lay | place | set | blue | green | red | white |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 0 | 1 | 0 | 0 | 1 | 0 | 0 | 2 | 0 |
| 1 | 0 | 0 | 1 | 1 | 0 | 0 | 1 | 1 |
| 2 | 0 | 0 | 3 | 0 | 2 | 1 | 0 | 0 |
| 3 | 0 | 1 | 0 | 0 | 0 | 0 | 0 | 1 |
| 4 | 0 | 0 | 0 | 1 | 0 | 0 | 0 | 1 |
| 5 | 0 | 0 | 0 | 2 | 1 | 0 | 0 | 1 |
| 6 | 0 | 1 | 0 | 0 | 0 | 0 | 1 | 0 |
| 7 | 2 | 1 | 0 | 0 | 0 | 1 | 0 | 2 |
| 8 | 1 | 1 | 0 | 0 | 1 | 1 | 0 | 0 |
| 9 | 2 | 0 | 1 | 0 | 1 | 1 | 0 | 1 |

## Requirements

Every command has six words in this order.

1. Action — `bin`, `lay`, `place` or `set`
2. Color — `blue`, `green`, `red` or `white`
3. Preposition — `at`, `by`, `in` or `with`
4. Spoken letter name — Z is pronounced "zed"
5. Spoken digit — zero through nine
6. Ending — `again`, `now`, `please` or `soon`

## Output Format

Write `/workspace/answer.json` as one UTF-8 JSON object of at most 4096 bytes with the single key `"commands"`. Its value must be an array of exactly 20 strings in order from A01 to A20. Each string has the form `"<action> <color> <preposition> <letter> <digit> <ending>"`. Use one uppercase letter and one numeral for the digit. Keep the listed lowercase spelling of every other word. Join the six tokens with exactly one ASCII space between neighbors, no surrounding whitespace or punctuation.

Do not include screen labels. No duplicate keys, extra fields, nonstandard numbers, BOM or extra text.

## Scoring

All 20 strings must match exactly for score 1. Every other submission scores 0.
