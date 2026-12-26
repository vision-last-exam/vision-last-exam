# Data attribution and licensing

**Benjamin Blonder, Sabine Both, Miguel Jodra, Noreen Majalap, David Burslem, Yit Arn Teh, and Yadvinder Malhi. (2019). Leaf venation networks of Bornean trees: images and hand-traced segmentations. Ecology 100(11), e02844.** [doi:10.1002/ecy.2844](https://doi.org/10.1002/ecy.2844). [Oxford Research Archive data record](https://ora.ox.ac.uk/objects/uuid:de65fc07-4b8f-4277-a6c4-82836afbdeb3).

The authors and archive publish the dataset under the [Open Data Commons Attribution License](https://opendatacommons.org/licenses/by/1-0/) (ODC-BY). The [open-access article](https://pmc.ncbi.nlm.nih.gov/articles/PMC6899953/) expressly permits redistribution and derivative works from this dataset with attribution and the original license notice. All derived image crops, the ROI masks, gold masks and reference masks remain attributed to the original dataset and retain its license. The benchmark instruction and evaluator are original task contributions.

Three consecutive complete leaf samples from the start of the official `Blonder_B_2018_Leaf_venation_networks_Data.zip` file were selected. Each includes a real raw grayscale microscope image, an expert-traced region-of-interest mask, and an expert-traced presence/absence vein mask. The [authors' supporting metadata](https://benjaminblonder.org/papers/2019_ECOL_SI.pdf), data-file format section, identifies `_img.png` as raw grayscale, `_roi.png` as the hand-traced ROI mask, and `_seg.png` as the hand-traced presence/absence of veins within that region.

| Neutral image | Original sample | Crop bounds in original native pixels [x0,y0,x1,y1), no rescaling |
|---|---|---|
| leaf_01 | BEL-T100-BSH | [1899,3634,2962,4689] |
| leaf_02 | BEL-T101-BS | [4998,3586,6078,4502] |
| leaf_03 | BEL-T102-BS | [3996,5634,5139,6969] |

The archive's original members were retrieved directly from Oxford and decompressed with their recorded ZIP CRC32 verified. Source member names, offsets, CRCs, SHA-256 digests and crop coordinates are in tests/source_manifest.json. All crops preserve every native pixel (no resizing, interpolation, intensity enhancement, additions or removals). Removing source identifiers from filenames does not change image content. The photographs are leaf tissue only, without faces. The solver receives only the raw-image crops and region-of-interest masks. The hand-traced vein masks and source identifiers are outside the solver environment.

## Scientific criterion and source validation

The three gold vascular masks are unmodified native crops of the original expert tracings, not outputs of a segmentation model. The task measures the agreement of both segmentation area and fine-network reconstruction. Area Dice >= 0.90 is a high-quality area-overlap criterion, and the 3-pixel-tolerant clDice >= 0.95 ensures accurate fine branch coverage even when thick vessels dominate the segmented pixels. All three distinct leaf regions must meet both criteria. Before any blind trials, controlled alternative tracings shifted 1–2 pixels, dilated by 2 pixels, or eroded by 1 pixel retained Dice >= 0.925 and clDice >= 0.9998 throughout. This establishes that slight boundary/annotation differences are accepted. Blank, overfilled ROI, major-vein-only and simple global-threshold masks fail. True mask crops, ROI mask crops, and raw image crops were independently validated against the source images by direct array slicing; their visual alignment was also checked against the photographs.
