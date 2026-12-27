# Provenance, license and privacy — final F task

## Source and rights
- **Imagery:** U.S. Geological Survey (USGS) CoastCam, Unalakleet, Alaska, camera c1, from the public **CoastCam-SeaState v1** release (train exemplars and test queries). Original service: USGS Remote Sensing Coastal Change Simple Data Distribution Service, DOI **10.5066/P9M3NYWI**. The USGS RSCC metadata FAQ (accessed2026-12-27; excerpt in `evidence/USGS_RSCC_LICENSE_FAQ.md`) states USGS-authored data are in the U.S. public domain and freely redistributable with attribution. `source_license="CC0-1.0"`; `NOTICE` gives attribution and non-endorsement/non-navigation notice. No non-USGS site used.
- **Ground truth:** released CoastCam-SeaState v1 WMO classes2/3/4 from nearby USGS wave-buoy significant wave height (`Waves_unk_nc` / `Waves_unk_26_nc`). WMO2=SMOOTH:0.10<Hs≤0.50m; WMO3=SLIGHT:0.50<Hs≤1.25; WMO4=MODERATE:1.25<Hs≤2.50. Objective physical measurement, not subjective/LLM labels. WMO1 excluded from final because every reachable trained seed failed it; WMO5–6 do not occur at this site.
- **Public data status:** all33 assets are already released public CoastCam-SeaState v1 frames; they are not fresh prospective captures. VLE current main accepts open scientific/public datasets with exact license and attribution. Evaluation is airgapped, filenames are neutral, timestamps/EXIF/GPS are stripped, and query order is hash-shuffled. As with public datasets generally, prior exposure in model training cannot be ruled out; this is stated in the PR and does not provide web-search access to the solver.
- **Authors:** six Stevens Institute of Technology authors and AI disclosure in `AUTHORS.md`; optional author metadata in `task.toml`; PR description records the post-merge attribution list as requested by `docs/CONTRIBUTING.md` §4.

## Selection and preprocessing
- Eligibility: `site=unalakleet`, `camera=c1`, `local_solar_hour∈[9,15]`, released brightness∈[40,230], nonmissing Hs, WMO∈{2,3,4}. Released `train` for exemplars only, `test` for queries; `val` unused. Seed `20261227C`, sorted SHA-256 keys.
- 24 queries:8 per grade. SMOOTH/SLIGHT max1 per UTC date; MODERATE max2 per date. 9 exemplars:3/grade, distinct week blocks, each exemplar date≥14 days from every query date.
- Preprocessing: deterministic label-blind crop of burned timestamp/technical strips (top32px+bottom40px of2048×1536; proportional otherwise); LANCZOS to1024px wide (1024×732); JPEG q88; no EXIF/GPS; neutral IDs E01–E09 and Q01–Q24 with no query labels in filenames. Exemplar labels are disclosed in instruction (3 per class). Hashes/source fields: `evidence/answer_key_and_provenance.csv`; task checksums: `evidence/SHA256SUMS.txt`.
- Labels:8/8/8 queries — SMOOTH Q02,Q03,Q05,Q07,Q09,Q10,Q19,Q24; SLIGHT Q12,Q14,Q15,Q16,Q18,Q21,Q22,Q23; MODERATE Q01,Q04,Q06,Q08,Q11,Q13,Q17,Q20. Exemplars E01–E03 SMOOTH, E04–E06 SLIGHT, E07–E09 MODERATE. `tests/gt.json`.

## Privacy audit
See `PRIVACY_AUDIT_F.md` and `evidence/privacy/`.
- One early draft SLIGHT query showed a human-like shoreline silhouette (~25px full-res); a pre-set privacy replacement excluded it before any C/D/E/F reader and re-derived IDs. Record: `evidence/AMENDMENTS_C.md`.
- Final33 images were screened at full resolution with YOLO11x person detection (originals, delivered JPEGs and6 overlapping native tiles;264 passes) and YuNet face detection (231 passes). Candidate person/face hits were low-confidence and, on zoomed manual inspection, were floating birds, driftwood, wave texture, or rocks. No identifiable person, face, or license plate was found. Contact sheets and all detector-hit zooms were manually reviewed. Raw settings/detections: `evidence/privacy/`.

## Finalization record
- Prior final packet commit2ceefcc9 was prepared on main2ec26f6. Current main advanced to81a66303 with docs/tooling/AI-pre-screen updates; the task was rebased there, the new required Ground Truth Provenance PR bullet added, author/AI metadata added, and tone/readme finalization applied. Runtime task assets, instruction, scorer, ground truth, and results are unchanged.
- Current upstream snapshots are in `evidence/upstream_docs/`. Prior review branch/commit26dfa25 is preserved in the earlier outbox history. No external upload/push/PR/comment/contact was performed.
