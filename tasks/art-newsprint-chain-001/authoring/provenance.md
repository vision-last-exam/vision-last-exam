# Provenance — art-newsprint-chain-001

- **Source dataset:** Labusch, Baierer, Bubula, Götze, Lehmann, Neudecker, Rezanezhad (2026), *Reading Order Article Coherence Dataset*, Staatsbibliothek zu Berlin – Preußischer Kulturbesitz, Zenodo DOI `10.5281/zenodo.20265989`, license **CC-BY-4.0**.
- **Source files used:** the W3C Web Annotation JSON (`article-separation-annotations-2026-05-19-19-19-07.839805-anonym.json`) and the three corresponding IIIF page scans from ZEFYS for issue `SNP27646518-19000123`:
  - `SNP27646518-19000123-2-1-0-0` → `page_01.png` (2400×3542)
  - `SNP27646518-19000123-2-2-0-0` → `page_02.png` (2400×3562)
  - `SNP27646518-19000123-2-3-0-0` → `page_03.png` (2400×3528)
- **Human annotation basis:** Each source annotation is a human-drawn polygon (W3C `SvgSelector`) or box (`FragmentSelector`) tagged `article`, `article_head`, or `article_tail`; split articles carry reciprocal `next_part:<uuid>` / `prev_part:<uuid>` tags created by the Staatsbibliothek annotators. Those reciprocal links define the ground-truth ordered pairs. The polygons were anonymized to shuffled region IDs `R01..R31`; all tags and link fields were removed from `environment/assets/regions.json`.
- **Omitted link:** The annotated link from page-2 annotation `427b4447-4362-413b-85f6-e8a62f05fa69` to page-3 annotation `aa06601b-ad04-4e5f-aa43-a451ed8450a9` was omitted (both regions excluded), because that pair continues a theater-news rubric rather than an explicit running-text sentence/column continuation. All seven remaining links were visually verified; see `continuation_evidence.md` and `evidence/`.
- **No synthetic imagery, no LLM pseudo-labels:** page pixels are the digitized real newspaper scans (decoded to PNG); polygons and links are the institution's human annotations. Only the anonymization and the omission above were applied.
- **Mapping:** full source-annotation UUID ↔ region ID and source page/tag/link records are in `gt_source_map.json`. `build_task.py` reproduces the asset and GT generation from the downloaded source files.

## Review fix (2026-12-29): remove geometry shortcut

- Reviewer feedback reported that the earlier `page_01..03.png` + `regions.json` input allowed a geometry-only baseline to recover all seven pairs from polygon/page layout without reading the newspaper.
- The solver workspace now contains only 31 lossless cropped real-pixel PNGs under `environment/assets/regions/R01.png`..`R31.png` (tight polygon-bounding-box crops, no resampling/masking). Page scans and `regions.json` were removed; IDs remain the shuffled source IDs; no page/order/coordinate metadata is supplied. Pairing therefore requires reading the Fraktur text across fragments. Ground-truth pairs are unchanged and remain derived from the dataset's reciprocal head/tail annotations.
