# Production-line timber inspection

Pavel Kodytek, Alexandra Bodzas and Petr Bilik released the [camera scans and annotations](https://doi.org/10.5281/zenodo.4694695) on Zenodo on 15 April 2021. The [record metadata](https://zenodo.org/api/records/4694695) identifies the license as `cc-by-4.0`. See the task's NOTICE for attribution and changes. The [data paper](https://f1000research.com/articles/10-581/v2) describes the acquisition and manual annotation by a trained person. These are the authors' inspection labels. The bounding boxes and painted zones derive from the same annotation process and therefore do not constitute independent measurements.

## Source files and selection

| Source file | MD5 reported by Zenodo |
|---|---|
| Images1.zip | cba808d221d78c46e79958efd4785bca |
| Semantic Maps.zip | b06ab6c11b82eb906f64e8bc032cbc66 |
| Bouding_Boxes.zip | 9b9e9745bc220188faeb4065e4bcd101 |

The spelling of the third filename is original. The publisher's `Semantic Map Specification.txt` defines the RGB colors. Source ZIPs were read by byte range. ZIP CRCs and the source bytes were checked for all 48 selected BMPs. The complete box archive matched the published MD5.

Each of the 24 source records contributes one contiguous 2304 × 1024 full-height field from its 2800 × 1024 scan, at native pixel scale. Record IDs do not establish individual board or tree identity. Each field was reviewed at native resolution, including the wood outside the annotated areas. Selection excluded visible unlabelled siblings, doubtful classifications and cut annotations. Observations, source offsets and SHA-256 digests are recorded in `fields.json`. The review checks visual consistency and cannot certify that the original annotations are exhaustive.

The scans show timber and parts of the conveyor, with no people, sound or identifying text. JPEGs use quality 91, 4:4:4 sampling and only standard JFIF headers. No resizing, photometric edits, composites or generated marks were used. Only the 24 JPEGs enter the agent environment.

## Ground truth

Each foreground color is split into 8-connected components on the full semantic map. Each retained component must lie entirely within the field and have one corresponding object box of the same grade. The build allows at most four pixels of discrepancy per box edge for annotation rounding. Foreground pixels are preserved exactly. The grayscale PNGs under `tests/masks` use zero for background and consecutive instance numbers starting at one. The entry at index `k-1` of that frame's array in `tests/gt.json` gives the grade for instance `k`.

There are 79 instances across 22 positive scans and two clear controls. The five grades cover 61 intact knots, seven cracked knots, three missing knots, three cracks and five resin pockets. The publisher distinguishes 33 live and 28 dead knots. At line-scan resolution, small pin knots can have indistinct boundaries. Version 0.3.0 maps both retained, unsplit grades to `intact_knot` after checking the original class of each component against the object boxes. This preserves all image pixels, instance IDs and mask boundaries.

A second native-scale review covered all 68 retained knots. Open dark fissures extend across the interiors of the seven cracked knots in scans 02, 05, 06, 12 (two), 17 and 18. In scan 18 the left knot has an angular fissure, while the larger right knot has rough fibers and concentric rings with no visible split across its interior. The two retained-knot grades describe visible surface features at the supplied resolution.

The oracle provides a visible point inside each original component. Per scan, the grader finds a maximum one-to-one matching using grade and Euclidean distance to individual mask pixels. Every prediction and every instance must match.

## Reproduction and checks

Use Python 3.11 with Pillow, NumPy, SciPy and OpenCV. The release used Pillow 13.0.0 for JPEG encoding. From the task root, set `SOURCE_DIR` to the directory containing the three source ZIPs and `OUT` to a fresh directory.

```bash
python authoring/build_assets.py "$SOURCE_DIR" "$OUT"
diff -rq environment/assets "$OUT/environment/assets"
diff -rq tests/masks "$OUT/tests/masks"
cmp tests/gt.json "$OUT/tests/gt.json"
python authoring/check_verifier.py
python authoring/audit.py
```

All 49 rebuilt files matched byte for byte. The boundary checks use an independent Euclidean distance transform. Every component accepted a point 16 pixels away and rejected a point at the square root of 257 pixels. The smallest oracle distance to the nearest background pixel was 10.77 pixels, before the additional scoring tolerance.

The audit gives each localization baseline the correct number of objects in each scan. It also assigns the true grades to the proposed positions in the order that maximizes possible matches. Image methods select peaks on the estimated timber surface with a 110-pixel suppression radius. The template is the per-pixel median of the two clear scans. Uniform sampling draws across the whole image. All nine methods received reward 0 under the release verifier. The strongest located 60 of 79 instances. See `uniqueness_audit.json` for the scores, interior margins and hashes. These checks do not measure blind model performance.
