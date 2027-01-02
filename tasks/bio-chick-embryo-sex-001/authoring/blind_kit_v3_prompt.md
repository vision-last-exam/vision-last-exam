# Blind visual probe: which chick-embryo cohort is female?

The files under `query/` are laser speckle contrast imaging (LSCI) blood-flow images of extra-embryonic vasculature of living chicken embryos in intact eggs, recorded at Hamburger–Hamilton stage HH19 (~day 3) and, where present, HH25 (~day 4). Each egg's sex was later determined objectively by gonad inspection at dissection and confirmed genetically by PCR.

For each egg there are up to several JPEG images: for each available stage there are two 256×256 views, plus a two-digit serial number distinguishing multiple released frames of that egg-stage: filenames look like `<egg_id>_<stage>_<serial>_<view>.jpg`, e.g. `E0137_HH19_01_heart.jpg`.
- `..._heart.jpg`: heart-centred vessel-field crop;
- `..._wide.jpg`: wider heart-centred field.
Egg identifiers are anonymized. Not every egg has HH25 images or multiple frames per stage.

The 300 query eggs are arranged in five independent pairs of cohorts:

- `query/pair_1/A/` and `query/pair_1/B/`
- ...
- `query/pair_5/A/` and `query/pair_5/B/`

Each cohort contains exactly 30 distinct eggs. In each pair, one entire cohort is female and the other entire cohort is male. For each pair, decide whether cohort **A** or cohort **B** is the female cohort.

Answer with ONLY one JSON object, exactly this schema (the letters below are placeholders only):

{"female_cohort": {"pair_1": "A", "pair_2": "A", "pair_3": "A", "pair_4": "A", "pair_5": "A"}}

The task passes only if all five answers are correct. Use the exact uppercase strings "A" or "B".
