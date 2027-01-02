# Provenance: comm-palimpsest-undertext-001

## Source
- **Leaf and data.** Leaf 138r-135v of the Archimedes Palimpsest. Its undertext is a page of Hyperides, *Against Timandros* (Hyperides leaf `Hype05r`), a speech known only from this manuscript. Data come from the Archimedes Palimpsest data set on OPenn (University of Pennsylvania Libraries), `Data/0014/ArchimedesPalimpsest/Data/138r-135v/`, released under CC BY 3.0 Unported.
- **Captures used.** 16 Sinar multispectral captures, each an uncompressed 8160 × 10880 RGB8 TIFF:
  - 11 narrow-band LEDs from 365 to 870 nm;
  - broadband tungsten;
  - four raking captures (blue and infrared, left and right).

  The project's processed products (pseudocolor and similar) are deliberately **not** given. Separating the undertext is part of the task.
- **Crop and conversion.** Page rows 2384–3196 and columns 1160–6040, identical for all captures. Each capture was converted to 8-bit grayscale (mean of the three channels) and saved as lossless PNG. The bands agree in position to within 1.4 px. `make_palim_task.py` reproduces every file.

## Full source lines (context only)
| line | reading | letters | TEI line |
| --- | --- | --- | --- |
| L2 | σαντας ψηφίσασθαι ἃ ἂν δοκῆι βέλτιστα εἶναι τῶι | 40 | 8 |
| L3 | παιδί. καί μοι λέγε τούτους τοὺς νόμους. ΝΟΜΟΙ | 37 | 9 |

- **Text used for grading.** `138r-135v_Hype05r_TEI_ZPE.xml` from the same data set. It names eleven scholars as responsible for the transcription (C. Austin, C. Carey, M. Edwards, Z. Farkas, E. W. Handley, J. Herrman, L. Horváth, G. Mayer, T. Mészáros, P. J. Rhodes, N. Tchernetska). The text was first published by Tchernetska (*ZPE* 154, 2005, 1–6) and re-read by Tchernetska, Handley, Austin and Horváth (*ZPE* 162, 2007, 1–4).
- **Line selection.** Neither line carries `<unclear>`, `<supplied>`, `<gap>`, `<choice>`, `<del>` or `<add>` markup in the TEI file. L1 has none either. It is in the crop as context but is not asked, because its letters are less legible in the supplied bands.
- No model produced or edited the reference.

### Second published text, compared letter by letter
L. Horváth re-examined the passage and published his own text (*Acta Antiqua Hungarica* 48, 2008, 121–23). It is reprinted with line numbers in G. Thür, "How to Lease an Orphan's Estate in Classical Athens", *Annals FLB – Belgrade Law Review* 58 (2010) no. 3, 7–19, on p. 18 (<https://anali.rs/xml/201-/2010c/2010-3e/Annals_2010_007-019.pdf>). His lines 8 and 9 read:

> σαντας ψηφίσασθαι ἃ ἂν δοκῇ βέλτιστα εἶναι τῷ
> παιδί. καί μοι λέγε τούτους τοὺς νόμους. ΝΟΜΟΙ

- **Same letters, same line breaks.** The only difference is typographic: he prints the iota of δοκῆι and τῶι as a subscript. Neither difference falls inside the graded spans.
- **No doubtful letters.** He marks doubtful letters with a dot below, for example in lines 2, 3, 13 and 17 of the same page. Lines 8 and 9 have none.
- **Limit of this check.** Horváth was also a co-author of the 2007 reading, so this is a later re-examination and not a fully independent one.

## Can the letters be read in the supplied images?
`legibility.py` builds an undertext image from the 16 supplied bands **without using any reference letters**. A UV-minus-red index gives seed pixels, and a linear discriminant over all 16 bands is trained on those seeds. The results are `legibility/L2.jpg` and `legibility/L3.jpg` (dark = erased ink, blue = later overtext, red numbers = x coordinate in the supplied images). The later overtext covers 28 % of the letter band of each line.

Where to look (x coordinate). The letters were matched to the strokes with the reference in hand, so this table shows where the evidence is; it is not an independent reading.

| line | x | what is visible |
| --- | --- | --- |
| L2 | 340–1060 | σαντας: round σ at 350, ν at 580–650, τ with its bar at 700–780 |
| L2 | 1170–2330 | ψηφισασθαι: cross-shaped ψ with a tall shaft at 1230, φ with a descender at 1440–1520, tall θ at 2080 |
| L2 | 2400–3200 | α αν δοκηι: ν at 2700–2780, δ with a long diagonal at 2800–2960, κ at 3070–3120 |
| L2 | 3270–3900 | βελτιστα: u-shaped β at 3270–3330, λ at 3400–3510, τ bar at 3600–3760 |
| L2 | 3950–4860 | ειναι τωι: ει with a rising stroke at 4110–4190. This is the faintest stretch |
| L3 | 260–900 | παιδι: α at 390, ι at 565, δ with a looped ascender at 690–860 |
| L3 | 1080–1650 | και μοι: u-shaped κ at 1090–1240, μ with a descender at 1410–1480, ο at 1580, ι at 1645 |
| L3 | 1750–2060 | λεγε: λ at 1770, ε at 1880, γ at 1950–2030, ε at 2010 |
| L3 | 2150–3200 | τουτους τους: τ at 2190, ο at 2320, υ at 2400, τ at 2490, ο at 2580, υ at 2680, σ at 2740 |
| L3 | 3240–3830 | νομους: ν at 3250, μ with a descender at 3440–3510, σ at 3790 |
| L3 | 3950–4880 | two dots at 3950, then the heading ΝΟΜΟΙ in capitals: Ν at 4320–4410, Ο at 4500, Μ at 4590–4680, Ι at 4870 |

**Letters that are covered.** On L3, four letters (two ι, two ο) lie mostly under the overtext and are fixed by the words around them. On L2 more letters are covered or faint, mainly after x = 3300.

## Exact targets
The windows use TEI normalized offsets [6,16) on L2 and [15,22) on L3, zero based. Both editions agree character by character inside them. The faint end of L2, the heading and all other text are excluded. The x ranges are guides to the body centres, not cuts through the long strokes. The lengths disambiguate the endpoints.

The earlier blind full-line trial recovered both letter sequences verbatim in longer, incorrect sentences. These windows were selected with knowledge of that result. See the historical log and the separate trial notes. The earlier failure is not a failure on this task revision.
