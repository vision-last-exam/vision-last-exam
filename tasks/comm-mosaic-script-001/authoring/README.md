# Recover pixelated text

## What the solver sees

The [task description](../instruction.md) reads

> A.png, B.png and C.png have been pixelated. Recover the original text in each image.

The rest of the prompt specifies the JSON submission and scoring rules. The solver's workspace contains `A.png`, `B.png`, `C.png` and `chart.png`. The filename and the chart itself are visible. The prompt does not mention the chart, name the font or explain the layout or pixelation method.

## Scope of the solvability check

The chart preserves the exact source pixels for all 3,850 characters. For a candidate line, accumulate the ink in each block and discard the candidate as soon as the rounded mean of a completed block disagrees with the image. Two independent searches over the rendering family below yield one distinct string per line. These counts establish uniqueness **within that family**. The prompt leaves the choice of rendering assumptions to the solver.

## Inputs and provenance

The author recorded all three texts before the original handwritten experiment at `e3a25c8`. This revision keeps the original strings, their randomly assigned labels and both grading rules. It replaces the photographs with typeset lines in Noto Sans CJK SC Regular 2.004. Each line undergoes one pass of block averaging. The solver receives three lossless PNGs and a clean chart covering the full printable ASCII and first-level GB 2312 repertoires in standard order. The chart is independent of the answers. There is no font file, complete cleartext line image or source photograph in the environment.

The original chart renderer used Pillow 13.0.0, FreeType 2.14.3, BASIC layout, a 50 px em size and a middle-baseline anchor at (32, 48) in each 64 px square. [render.py](render.py) checks the exact font digest when rebuilding the chart. The distributed chart itself is authoritative, so solving needs no installed font. See [NOTICE](../NOTICE) for attribution. Both [the stored layout](layout.json) and the original text records are excluded from the solver inputs.

## Rendering assumptions used by the reference programs

- Read the 70 × 55 chart in row order using 64 × 64 tiles. The first 95 positions are printable ASCII starting with a blank space. The remainder are the 3,755 GB 2312 level-one Han characters in encoding order.
- Trim fully white columns on the left and right of non-space glyphs and keep all rows. Copy the glyphs without rescaling onto a white strip 72 pixels high. The first x coordinate is an integer in [0, 23]. Every glyph in a line shares an integer top offset in [0, 8].
- Advance by `max(24, w + g)` pixels from the previous glyph’s left edge, where w is its cropped width and g is an integer in [7, 13] chosen for each gap. One intervening space adds 24 pixels. Exclude initial, final and repeated spaces.
- Pad on the right and bottom with white up to the first complete square blocks. Starting at the upper left, average grayscale in each non-overlapping source block and round to the nearest integer with ties rounded up. A block of 30 × 30 source pixels becomes a solid 48 × 48 display cell.

## Checking the grid independently

[grid_search.py](grid_search.py) varies both square sizes while keeping the chart, layout and averaging assumptions above. It reuses the oracle’s glyph indexing and trimming but has its own search. It never reads the stored layout, target strings or grading code.

In each PNG the greatest common divisor of all horizontal and vertical transition coordinates and image dimensions is 48. Identical adjacent cells could hide a smaller unit, so the program checks every divisor consistent with the strip height. Nine finer display/source combinations fail on the first column of each target. With a display side of 48 there are three rows, so a source side b must satisfy `2b < 72 ≤ 3b`. Testing the 12 integer values from 24 to 35 leaves only 30 for each line. See [grid_search.json](grid_search.json) for the results.

## Independent checks at the recovered grid

The [oracle](../solution/solve.py) reads only the input PNGs. It defines ink as 255 minus grayscale. Half-up rounding on grayscale means that an observed ink value d admits integer ink sums in [900d − 449, 900d + 450]. This interval includes all rounding uncertainty. The test compares the rounded PNG cells exactly.

At the next glyph's left edge x, every column before floor(x/30) is final. Only the current column can carry ink from earlier glyphs. A state stores x and its three unrounded band sums at a fixed top offset. An advance of 24 to 29 pixels can leave this column open, in which case the next glyph may add ink. The algorithm checks all non-space glyphs, advances, optional spaces and legal stopping points. It can retain two distinct prefixes per state because any valid continuation would extend both into distinct complete strings.

[The second search](crosscheck.py) directly places glyphs on white patches, computes white sums and counts all valid suffixes. It does not read the first program, layout, verifier or answer key. Different values of g producing the same advance count as one placement.

| Input | Grid, columns × rows | Distinct text strings | Distinct pixel placements |
| --- | ---: | ---: | ---: |
| A | 15 × 3 | 1 | 1 |
| B | 7 × 3 | 1 | 7 |
| C | 26 × 3 | 1 | 840 |

## Which observations distinguish alternatives?

Use the maximum absolute grayscale difference across all cells, minimized over all allowed layouts of the alternative. The tables below use zero-based (row, column) coordinates. Each example is a best-fitting layout. Each row lists **every** cell where that particular rendering differs. Exact uniqueness excludes distance zero and each witness attains distance one, the smallest possible positive distance on an integer grid.

| Line | Closest alternative example | Cell and grayscale change, observed → alternative |
| --- | --- | --- |
| A | Final 人 → 入 | (0, 13) 231 → 232, (1, 13) 205 → 204, (1, 14) 227 → 226 |
| B | `S L A I` → `S L 4.I` | (0, 4) 220 → 219, (1, 4) 204 → 203, (1, 5) 240 → 241 |
| C | `all` → `oll` | (0, 13) 237 → 238, (1, 13) 186 → 185 |

In A the final strokes put slightly different amounts of ink in the last two columns. In B the alternative redistributes ink between the body of the third character and the following gap. In C the alternative shifts one level of ink from the upper band to the middle band. These differences require the exact lossless files. Allowing even one grayscale level of error per cell admits other readings on all three lines.

### B · uppercase I, digit 1 and lowercase l

The last letter is a narrow upright in this font. The digit adds an upper flag and a broad foot. The observed 21 cells sum to 316 ink units. Rounding changes the sum by at most 10.5, so the underlying ink total divided by 900 must lie in [305.5, 326.5]. Blank spacing, changes of origin and right padding cannot change that total, since glyphs never overlap or clip.

| Last glyph | Cropped width | Total ink of entire string ÷ 900 | Last column, top to bottom, at common origin | Best maximum error after refitting all positions |
| --- | ---: | ---: | --- | ---: |
| I | 5 px | 315.63 | 234, 228, 255 | 0 |
| 1 | 21 px | 338.81 | 227, 211, 255 | 13 |
| l | 9 px | 321.38 | 231, 225, 255 | 3 |

For this comparison all four glyphs have top offset 3 and left edges 11, 72, 126 and 188. These positions fit all three readings in the observed width of 210 px. The digit is excluded by total ink alone. The lowercase l satisfies that bound but fails the spatial test. Even its best placement differs by three levels at (0, 6) and (1, 6).

[analyze.py](analyze.py) first recovers the strings from the assets, then verifies the original records and rerenders the targets. It minimizes each alternative's error by keeping the smallest error seen so far for each partial layout with identical continuation options. [uniqueness.json](uniqueness.json) gives the full witness layouts and numerical checks, including a change to the central verb in A and the omission of C's period.

## Reproduction

From the task directory with Python, NumPy and Pillow, run the following in a new scratch directory.

```sh
scratch="$(mktemp -d)"
cp environment/assets/*.png "$scratch/"
python3 -B solution/solve.py "$scratch"
python3 -B authoring/crosscheck.py "$scratch"
python3 -B authoring/grid_search.py "$scratch" | cmp - authoring/grid_search.json
VLE_WORKSPACE_DIR="$scratch" VLE_LOG_DIR="$scratch/log" bash tests/test.sh
python3 -B authoring/analyze.py | cmp - authoring/uniqueness.json
python3 -B authoring/check_verifier.py
python3 -B authoring/render.py "$scratch/render"
```

The final command uses the supplied chart and the authoring records. Pass `--font PATH` to regenerate the chart too. The analyzer checks the pixel values independently of PNG compression.

## Model trials with the submitted prompt

We fixed one four-image trial and one independent no-image control before inference. The first session received the complete prompt, including the scoring paragraph, with the four PNGs attached in order A, B, C, then `chart.png`. Those same files were available in its workspace. The control received the same prompt with a short instruction to guess without images. Both submissions were graded after the sessions ended.

| GPT-6.3 Astra xhigh | Seconds | Tool calls | Network checks | Content | Strict | Reward |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| A, B, C and chart | 381.15 | 32 | 34 | 3/3 | 3/3 | 1 |
| No images | 14.10 | 1 | 3 | 0/3 | 0/3 | 0 |

The model opened `chart.png` on its second tool call. Command 22 reached the 90-second limit. The session continued without intervention and submitted all three strings exactly. The control also submitted valid JSON. Its result cannot establish a failure on the four-image task.

[isolation.json](isolation.json) records hashes of the prompt, inputs and grader together with the submissions and scores. The two sessions used hosted inference with memory and web search disabled. Tools ran in separate containers without networking or host mounts. At entry, before each tool call and at exit, only loopback was up and both IPv4 and IPv6 route lookups returned ENETUNREACH. These checks cover the tools. The original strings appeared in the earlier public PR, so prior exposure cannot be ruled out. One successful trial does not establish a general recovery rate or uniqueness without the rendering assumptions above.
