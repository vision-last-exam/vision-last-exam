# Review notes for med-ct-nodule-001

## Solvability Reason

In the raw axial sequence at z = 19–25 a bright vessel keeps moving left, while a faint, short opacity beside it expands at z = 21–22 and then recedes. Smooth across the horizontal streaks, compare coronal and sagittal projections at physical scale and check for continuing vessel arms on both sides of each candidate. The short opacity near (297, 150, 22) has a broader transverse core than the nearby vessel cross-sections and lacks their sustained through-path, giving the highest score among seven candidates in the supplied pixel-only reconstruction. Only this site has a contour in each of the four reading sessions, and the inclusive 8-pixel and 2-section limits cover the majority region and all four individual centroids.

## Independent clinical reference

[Armato et al., Data From LIDC-IDRI (2015)](https://doi.org/10.7937/K9/TCIA.2015.LO9QL9SX), case LIDC-IDRI-0850. [TCIA](https://www.cancerimagingarchive.net/collection/lidc-idri/) distributes both CT and XML under [CC BY 3.0](https://creativecommons.org/licenses/by/3.0/). See NOTICE for attribution and the license. The [reader protocol](https://doi.org/10.1118/1.3528204) uses a final unblinded review. Agreement here means four final marks, with no claim of independent blinded votes, malignancy or biopsy confirmation.

The XML member is `tcia-lidc-xml/188/255.xml`. Match each ROI to its actual slice by SOP UID and check physical z. The audit covers every nodule mark, including single-point small findings, and every explicit non-nodule in the series. There is one nodule per session in the crop, all overlapping at the same site. There are eight non-nodule marks at five locations. All other nodule marks lie outside the slab.

| Session | Mark | Output z | Texture score | Subtlety score | Center (x, y, z) |
|---|---|---|---|---|---|
| 1 | 5418 | 22–23 | 1 | 1 | 297.61, 148.67, 22.00 |
| 2 | 20120 | 21–22 | 5 | 3 | 296.71, 149.22, 21.57 |
| 3 | IL057_201243 | 21–22 | 5 | 1 | 295.61, 149.64, 21.71 |
| 4 | Nodule 007 | 21–22 | 5 | 3 | 297.80, 150.66, 21.58 |

Three readers rated the target solid. The remaining reader rated it non-solid. The consensus concerns localization. Excluding the traced boundary pixels gives 50 voxels shared by all four readers and 101 in a single connected three-or-more-reader region. Its largest within-section distance between included centers is 6.7525 mm. Its voxel centroid is (296.9406, 149.5446, 21.6634). Rounding once places the reference in the four-way intersection. Scoring uses an inclusive cylinder centered there, with a 5.016 mm in-plane radius and 2.5 mm axial half-width. There are 197 lattice points per accepted plane, giving 985/4,718,592 = 0.020875% for a uniform voxel guess.

## What the images show

![Native sections, orthogonal projections and comparison details](evidence_crops.png)

The top two rows preserve the native CT values up to display windowing, projection and zoom. The strong horizontal streaks come from the source scan. The lower panels apply only a display Gaussian with standard deviations of 1.35 rows and 0.75 columns and no smoothing across z. The bottom groups run left to right, then top to bottom, ending with a maximum-intensity projection (MIP).

* At the target, the larger adjacent vessel runs obliquely through the slab. A short lateral extension beside it ends in a compact focus. The coronal view shows the vessel and the extension, and the sagittal view through the focus shows a local peak. Isolation means the absence of a comparable vessel continuing through the core. The focus touches a vascular structure in projection.
* The second-ranked candidate at (48, 149, 15) falls on a branching structure marked as a non-nodule by three readers near (46, 149, 15). In the last group a smaller round focus near (275, 223, 17) has no nodule mark. Its filtered core at −350 HU is about 2.5 mm across. It merits review because on a single section it looks unusually round.
* The catalog establishes a unique annotated target, including against lower-agreement marks. It cannot exclude an unreported lesion missed by every reader. The CT has no independent pathology survey. A clinical reviewer should confirm the interpretation of the competing opacities before submission.

## Reproduction and limitations

Run `python authoring/build.py RAW` with the TCIA XML archive at `RAW/XML.zip` and all 240 IDC objects at `RAW/0850/*.dcm`. The listing URL, 32 source file hashes, output hashes, rotation and complete mark inventory are in `provenance.json`. The build needs Python, pydicom, NumPy, Pillow and SciPy. It checks that the decoded PNGs equal the cropped and rotated source HU arrays. The original headers never enter the assets. The 32 axial levels show mid-thoracic anatomy with no visible head, face or text.

Run `python -B authoring/evidence.py` to regenerate the sheet and `python -B authoring/measure.py` to reproduce `measurements.json`. The latter counts 474 small bright profiles with adjacent-section support at −200 HU. This measures clutter and includes repeated views of the same structures. For a second check, run `python -B authoring/branches.py` with scikit-image 0.26. Skeletonize only connected structures of at least 200 voxels, break them at 26-neighbor junctions and retain segments touching a junction that span at least two slices and have a bounding-box diagonal of at least 3 mm. This gives 323, 249 and 210 separate segments at ?400, ?350 and ?300 HU respectively. These are structural proxies that can include airway walls and noise. There is no vessel-level ground truth to count anatomically distinct branches.

The oracle uses one coupled 3-D field. It segments lung air, bridges small holes, reduces streaks in plane and forms tentative cores. In millimeters it samples 256 axes in both directions and compares the inner 1–2 mm with the strongest pair of approximately opposing paths at 4–7 mm. It weights the drop by transverse spread. The target scores 143.46 versus 121.39 and 118.72 for the next two. The score is a case-specific reconstruction developed with access to the label. It reads only the pixels at runtime. Its success does not establish general clinical detection accuracy.

Run `python -B authoring/cv_baselines_fail.py` for the three top-one baselines and two center guesses. The predictions are computed before loading the verifier. See `baseline_results.json` for coordinates. These are specific controls. They do not prove that every choice of thresholds fails. Run `python -B authoring/check_gates.py` for the PNG and grading boundary audit.

D02 and Micro-Perception reflect the need to resolve a small attenuation change in noisy clinical CT and distinguish its depth profile from a curving vessel. This asks for one point from a contiguous volume. It shares neither the measurements nor the labels of the astronomical, terrain or microscopy tracks. No trained-human ceiling has been measured. Adaptive selection and model outcomes are disclosed in `frontier_test.json`. The contributor must review the design, answerability and wording personally and disclose AI assistance before submitting.
