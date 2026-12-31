# Provenance and rights: Mahler et al. chick-embryo LSCI sexing dataset (checked 2026-12-27 12:13 UTC)

## Released dataset (the only material used here)
- Zenodo record https://zenodo.org/records/20316359. DOI **10.5281/zenodo.20316359** (concept DOI 10.5281/zenodo.20316358). Version **v1**, published 2026-05-20, access_right **open**.
- Title: "Dataset for Detection of non-invasive sexing of early chick embryos in intact eggs using laser speckle contrast imaging and deep neural networks".
- Zenodo creator: Simon Mahler (Stevens Institute of Technology, ORCID 0000-0002-9761-445X). The description lists the article authors: Simon Mahler, Anika Arora, Carol Readhead, Siyuan Yin, Surya Narayanan Hari, Ellie Wang, Cecilia I. Moxley, Abdullahi A. Adeboye, Zhenyu Dong, Haowen Zhou, Xi Chen, Marianne Bronner, Changhuei Yang.
- **Licence: `cc-by-4.0`** (Zenodo metadata `license.id`; raw API JSON saved as `zenodo_20316359.json`, md5 b470400f…).
- Files, with the md5 values Zenodo publishes. These were also verified on the 12-14 full download.
  | file | bytes | md5 |
  |---|---|---|
  | HH19.zip | 16,945,729,185 | d163f355aa4c98a67851177fa7d61d29 |
  | HH25.zip | 13,445,316,719 | e10567e7719df63f2d34b2b966c0ecf3 |
  | Readme.txt | 1,667 | 5b07a2aa5ac66b1c0ac07ebfb2659bab (re-downloaded; matches) |
- Readme.txt (copy in this folder) says: "Dataset belong to BioPhotonics Lab, California Institute of Technology". Contact: Simon Mahler. It cites the bioRxiv preprint 10.1101/2025.04.17.649355.
  - It defines the columns `Img_ID, GT (0: Male, 1: Female), Egg, Grade (0–5), Real_ID, Stage`.
  - Typo in the Readme: the last line says "GT for Male=0 - GT for Female=0". The column definition and the 12-14 analysis use 1 = Female.
- **The sex labels are in the public release.** They are inside each zip as `HH19/GT_labels_eggs.csv|.mat` and `HH19/Lower_quality/lowQ_GT_labels_eggs.csv|.mat`, with the same layout for HH25. I extracted the CSVs today by HTTP range reads; copies are in `labels/`:
  | CSV | rows | female rows | eggs | md5 |
  |---|---|---|---|---|
  | HH19 main | 1,287 | 627 | 970 | d022d94352c1e1f2f2170dcdcb5ca294 |
  | HH19 Lower_quality | 266 | 132 | 248 | f144e8d706308c59097ba42c7e3daa18 |
  | HH25 main | 1,048 | 502 | 787 | 8a15cf4b531b90d1507fcc856e4c2324 |
  | HH25 Lower_quality | 172 | 87 | 171 | 79a787bf65d3899cf9b8e6fc4bb155ab |
  - Total: 2,773 images, 1,251 eggs (599 female), 0 eggs with conflicting labels.
  - Per stage, one image per egg: HH19 1,141 eggs (543 F / 598 M); HH25 919 eggs (440 F / 479 M); 809 eggs have both stages.
  - Zip member counts: HH19 1,553 PNG; HH25 1,220 PNG. Images are 16-bit grayscale PNG, 4096×3000, with no text chunks. Names are neutral (`img_<Img_ID>.png`, `lowQ_img_<Img_ID>.png`).
- Each image was CRC-checked against the zip directory when fetched. The sha256 of every decoded PNG used here is stored in its cache npz.

## Article
- Mahler S. et al. (2026), *PLoS One* 21(6): e0323847, doi 10.1371/journal.pone.0323847. JATS XML saved as `plos_e0323847.xml`.
- Licence: "This is an open access article distributed under the terms of the Creative Commons Attribution License, which permits unrestricted use, distribution, and reproduction in any medium, provided the original author and source are credited."
- Data availability statement: "The data that support the findings of this study are publicly available from the following Zenodo repository dataset … DOI: 10.5281/zenodo.20316359." Code: GitHub `anika24/lsci-egg-s…`. That code was not used here.
- **Ground truth:** "The eggs were then re-incubated until day 11, at which point the sex was confirmed by breaking the eggs to directly examine the gonads and confirm the sex genetically by PCR." The PCR used W-chromosome repeat primers against an 18S control. This is an objective biological label, not a human judgement.
- Ethics: procedures approved by the Caltech Office of Laboratory Animal Resources. Embryos were not incubated beyond day 12. Disposal followed Caltech IACUC policy.

## Privacy and human subjects
- Subjects are avian embryos imaged through the eggshell, so there are no human subjects. The images show only the egg interior under near-infrared LSCI.
- I visually checked sample full frames (`/tmp/hshen14_sexing_vle/look/grid.png`): no people, no faces, no text, and no visible marker digits. The article says egg numbers were written on the shell in black marker, but they are not visible in the frames I inspected.
- Every frame has the same fixed elliptical zero mask. Under VLE rules this is `face_policy = "strict_zero_face"`.

## What "released data only" means here
- I used only the two public zips and the Readme from Zenodo v1. I did not use private or unreleased material: no Henry/LG time-lapse eggs, no Mahler lab internals, and nothing from the 12-14 PC folders except our own reports.
- CC-BY-4.0 already allows redistributing derivatives (crops, downsampling) with attribution. Mahler's agreement is consistent with the licence but not strictly needed for it.
- Courtesy and attribution should still name all 13 authors and the Caltech BioPhotonics Lab, which the Readme names as the data owner. Henry may want Mahler to confirm that the Yang lab is also fine with a public benchmark use.
