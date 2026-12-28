# Provenance — art-optical-soundtrack-001

- **Source:** Cleveland Museum of Art Open Access, accession 1929.346, *Lyre (ndongo, endongo, entongoli, or kissar)*, by 1928, wood, reptile skin, pelt, cloth, and natural fiber, CC0. Public print JPEG 2860 x 3400.
- **Asset:** `environment/assets/lyre_strings.png` is a lossless 1600 x 1600 pixel crop (x=700..2300, y=300..1900) of the real museum photograph; metadata stripped; no resampling, overlay, or synthetic content. Replaces the earlier synthetic optical-soundtrack draft; no synthetic media remain.
- **GT:** at scanline y=900 in the 1600 x 1600 crop, eight light-colored strings cross the dark background at x ≈ 370, 501, 608, 661, 767, 846, 929, 1001 pixels (left to right). Measured from row-intensity peaks and verified in `authoring/evidence/string_row_overlay.jpg` (red scanline, green circles). The wooden side frames at the extreme left/right are excluded; the minimum adjacent-string spacing is ~53 px, so ±18 px tolerance yields unique one-to-one matching.
- **Solvability check:** `authoring/solvability_check.py` reads row y=900 and verifies the eight bright string peaks and their proximity to GT.
