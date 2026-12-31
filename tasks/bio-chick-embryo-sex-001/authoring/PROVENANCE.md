# Provenance, rights and construction — bio-chick-embryo-sex-001

## Source release (public, CC-BY-4.0)

- Zenodo record **20316359**, DOI **10.5281/zenodo.20316359**, version **v1**, published 2026-05-20,
  licence **CC-BY-4.0**. Title: "Dataset for Detection of non-invasive sexing of early chick embryos in
  intact eggs using laser speckle contrast imaging and deep neural networks". Creator listed: Mahler, Simon;
  description lists the full author list; Readme: "Dataset belong to BioPhotonics Lab, California Institute of Technology".
- Public files and checksums at access (2026-12-27 UTC):
  - `HH19.zip` 16,945,729,185 B, md5 `d163f355aa4c98a67851177fa7d61d29`
  - `HH25.zip` 13,445,316,719 B, md5 `e10567e7719df63f2d34b2b966c0ecf3`
  - `Readme.txt` 1,667 B, md5 `5b07a2aa5ac66b1c0ac07ebfb2659bab`
- Published article: Mahler S, Arora A, Readhead C, Yin S, Hari SN, Wang E, et al. *Detection of non-invasive
  sexing of early chick embryos in intact eggs using laser speckle contrast imaging and deep neural networks.*
  PLoS One 21(6): e0323847 (2026). DOI 10.1371/journal.pone.0323847. CC-BY ("unrestricted use, distribution,
  and reproduction ... provided the original author and source are credited"). Its Data Availability statement
  points to the Zenodo DOI.
- The dataset Readme states the CSV column `GT` is ground-truth label (0: Male, 1: Female). It also contains the
  contradictory typo line "GT for Male=0 - GT for Female=0". The column definition and the authors' public
  GitHub repo `anika24/lsci-egg-sex-classification` README (0=male, 1=female) agree; label counts match the
  published dataset: HH19 1,141 eggs (543 F / 598 M), HH25 919 eggs (440 F / 479 M), 809 both stages, 1,251 eggs total,
  599 F. No egg has inconsistent sex across images/stages.
- Ground truth method (paper): after imaging, eggs were incubated to day 11, dissected, and gonads were examined;
  brain samples were also tested by PCR for the female-specific W chromosome. Ethics: Caltech OLAR / IACUC.
  Ground truth therefore is an independent biological measurement, not a visual or LLM label.

## Files fetched for this task (all released data)

- 2026-12-28 on DGX: all **2,773 released PNG rows** (HH19 1,553; HH25 1,220; main folders and released
  `Lower_quality` subfolder; every released Real_ID) were read from the public Zenodo zips with HTTP range
  requests. Each image CRC32 was checked against the zip central directory; raw sha256 recorded in cache npz.
  No private data, no internet-sourced extra images, no images with people.
- Label CSVs (all four: main + Lower_quality for each stage) were copied from the public zips on 2026-12-27
  and cross-checked against the authors' public GitHub copies (2,773 rows, 1,251 eggs, 599 F).
- Released images are 16-bit 3,000×4,096 LSCI blood-flow frames. For each raw frame the published-protocol
  pre-processing caches were rebuilt (s0_prep in the authors' analysis code, reproduced on DGX):
  - `h512`: centre square, 30×30 box-mean heart proxy maximum within the central 60%, 2,300×2,300 crop around
    it, cv2 INTER_AREA to 512×512 float16 (raw/65535).
  - `d256`: whole frame 4×4 block mean, area resize to 256 rows (width 349), centre 336 columns.
- Task assets: for every fetched image two 256×256 8-bit grayscale JPEGs at quality 85:
  - `heart`: `avg_pool2d(h512,2)` → 256×256, per-image q75-of-nonzero normalisation, clip [0,4]/4, ×255 round;
  - `wide`: heart-centred 256×256 crop of the zero-padded d256 (q_models9.load_wide recipe), same normalisation, ×255 round.
  This is exactly the input distribution on which the reference GoogLeNet ensemble was trained/evaluated.
- Anonymisation: all 1,251 egg IDs were replaced by a seeded random permutation (`E0001` ... `E1251`);
  original Egg IDs, Grade, Real_ID, file sizes, timestamps, ZIP names and all metadata are absent from the
  task environment. Only `reference/labels.csv` (951 labelled reference eggs: egg_id, sex) is given.
  The private mapping is in `authoring/private_mapping.json`, outside the solver environment.
- Task splits (fixed before looking at results, PREREG_FULL_V3.sha256):
  - 300 query eggs = V2 frozen draw 2 (150 F, 150 M). They form 5 pairs of cohorts of 30 eggs each; per pair one
    cohort is entirely F and the other entirely M; A/B letter assignment from RNG seed 20261228 (see PREREG).
  - 951 reference eggs = all other released eggs (841 HH19 + 110 HH25-only); their sex labels are provided.
  - All 2,773 images belong to exactly one egg; every query egg's images are in the query tree only.

## Licence / attribution obligation
CC-BY-4.0 permits redistribution and derivatives with attribution. `NOTICE` credits the dataset authors and
Caltech BioPhotonics Lab, cites the DOI and article, and describes the changes above. No endorsement is implied.
The benchmark's own non-commercial research framing does not restrict the CC-BY source rights.

## Privacy
Only avian embryo blood-flow images: no people, no face, no human subject. No text markers or shell numbers
visible in inspected frames; PNG/JPEG metadata stripped (Pillow save; validator scan clean). `strict_zero_face`.
