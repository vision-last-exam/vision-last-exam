# Which cohort of chick embryos is female?

The images are laser speckle contrast images (LSCI) of blood flow in the extra-embryonic vasculature of living chicken embryos, recorded non-invasively through the shell of intact eggs at Hamburger–Hamilton stage HH19 (about day 3 of incubation) and, where available, stage HH25 (about day 4). Each egg's sex was later determined objectively by examining the gonads after dissection and confirming genetically by PCR.

For every acquisition image two 8-bit grayscale views are provided (256 × 256 JPEG):
- `*_heart.jpg`: a heart-centred crop of the embryo's blood-vessel field;
- `*_wide.jpg`: a wider heart-centred field of the same egg.

Images are named `<egg_id>_<stage>_<serial>_<view>.jpg`, where `<stage>` is `HH19` or `HH25`, `<serial>` is a two-digit serial number distinguishing multiple released frames of that egg and stage (for example `E0137_HH19_01_heart.jpg`), and `<view>` is `heart` or `wide`. Serial numbers are acquisition order within an egg and carry no sex label. Egg identifiers are anonymized labels. Not every egg has an HH25 image or more than one frame per stage.

## Labelled reference eggs

`/workspace/reference/labels.csv` gives the sex (`male` or `female`) of each of the 951 reference eggs. Their images are in `/workspace/reference/images/`, named by the same `<egg_id>_<stage>_<serial>_<view>.jpg` convention. The reference eggs are not part of any query cohort.

## Unlabelled query cohorts

The 300 query eggs are arranged as five independent pairs of cohorts:

```
/workspace/query/pair_1/A/    /workspace/query/pair_1/B/
/workspace/query/pair_2/A/    /workspace/query/pair_2/B/
...
/workspace/query/pair_5/A/    /workspace/query/pair_5/B/
```

Each cohort contains exactly 30 distinct eggs. In each pair, **one entire cohort is female and the other entire cohort is male**. Which letter is female is assigned independently for each pair.

Your task is to determine, for each of the five pairs, whether cohort **A** or cohort **B** is the female cohort. You may use the labelled reference eggs in any way you wish.

Write your answer to `/workspace/answer.json` as exactly one JSON object with this structure (JSON strings `"A"` or `"B"`, lowercase key names, no extra keys):

```json
{"female_cohort": {"pair_1": "A", "pair_2": "A", "pair_3": "A", "pair_4": "A", "pair_5": "A"}}
```

The example uses `"A"` for every pair only as a schema placeholder; it does not indicate the answers.

Scoring is binary: the task is passed only if **all five** answers are exactly correct. A missing, empty, malformed, duplicate-key, extra-key, missing-key or larger-than-8-KiB answer scores 0. Values must be the exact uppercase strings `"A"` or `"B"`.
