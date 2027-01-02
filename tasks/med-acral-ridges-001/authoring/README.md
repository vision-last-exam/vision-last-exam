# Interrupted dermatoglyphics

BALD acquisition identities and recorded transformations determine the tile assignment and pose. The labels measure votes on the full dermoscopy image. Clinical case diagnosis is verified separately. The ten image IDs do not overlap the first pilot. No claim of patient independence is made. Use sole melanomas with 33 or more readings, excluding prior image IDs, and the consensus criteria in the prompt. Draw five per stratum using Random(7198), shuffle, shuffle the tile indices, then draw quarter-turn counts. The 448-square source crop starts at (76,1). Context is colour and the inner detail has independent tone normalization. Angular continuity in pigmentation and skin ridges constrains pose. Test colour and boundary shortcuts and assess the risk of removing relevant features in the occluded annulus.

## Source checks

Use Python 3.12, Pillow, NumPy and SciPy. Use the ISIC image ZIP with images/ and the semicolon-delimited BALD table.

```sh
python authoring/replay.py /path/to/bald.zip /path/to/reader_counts.csv
```
